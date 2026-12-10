"""Standalone hazard response coordinator, route replanner, and human approval workflow.

Phase 5 connects the standalone ``road_network.py`` routing engine and
``agent_messages.py`` messaging protocol in an isolated coordination module.

IMPORTANT:
- Strictly standalone: does NOT modify or connect to ``server.py``, ``agents.py``,
  or frontend files.
- Never mutates caller dispatch records or deducts inventory / reserves vehicles.
- Only treats roads and intersections explicitly supplied as blocked as blocked;
  never converts rainfall values directly into confirmed road closures.
- Human approval records operator decisions only; actual dispatch execution is
  deferred to a later integration phase.
"""

from __future__ import annotations

import copy
import hashlib
import json
from typing import Any, Iterable
from uuid import uuid4

from agent_messages import AgentMessage, create_agent_message, utc_timestamp
from road_network import RoadGraph, build_demo_road_network, find_safe_route


INACTIVE_DISPATCH_STATUSES: frozenset[str] = frozenset(
    {
        "delivered",
        "fulfilled",
        "cancelled",
        "canceled",
        "rejected",
        "completed",
        "closed",
        "failed",
        "inactive",
    }
)


def _normalize_id_tuple(values: Any) -> tuple[str, ...]:
    """Normalize an iterable of identifiers into a sorted unique tuple of non-empty strings."""
    if values is None or isinstance(values, (str, bytes, dict)):
        return ()
    try:
        items = {str(v).strip() for v in values if str(v).strip()}
    except TypeError:
        return ()
    return tuple(sorted(items))


def _new_proposal_id() -> str:
    """Generate a unique human-approval proposal identifier."""
    return f"PROP_{uuid4().hex[:12].upper()}"


def _new_correlation_id() -> str:
    """Generate a workflow correlation identifier."""
    return f"CORR_{uuid4().hex[:12].upper()}"


def _compute_hazard_signature(
    *,
    hazard_id: str | None,
    intersecting_roads: Iterable[str],
    intersecting_nodes: Iterable[str],
) -> str:
    """Build a deterministic signature for deduplicating identical dispatch hazard proposals."""
    canonical = {
        "hazard_id": str(hazard_id).strip() if hazard_id else None,
        "roads": sorted(set(intersecting_roads)),
        "nodes": sorted(set(intersecting_nodes)),
    }
    digest = hashlib.sha256(json.dumps(canonical, sort_keys=True).encode("utf-8")).hexdigest()
    return digest[:16].upper()


def _extract_route_snapshot(dispatch: dict[str, Any]) -> dict[str, Any]:
    """Safely extract original route fields from a dispatch dict without mutation."""
    nested = dispatch.get("route") if isinstance(dispatch.get("route"), dict) else {}

    raw_nodes = nested.get("node_path", dispatch.get("node_path", []))
    node_path = [str(n).strip() for n in raw_nodes if str(n).strip()] if isinstance(raw_nodes, list) else []

    raw_roads = nested.get("road_ids", dispatch.get("road_ids", []))
    road_ids = [str(r).strip() for r in raw_roads if str(r).strip()] if isinstance(raw_roads, list) else []

    start_node = nested.get("start_node") or dispatch.get("start_node") or (node_path[0] if node_path else None)
    end_node = (
        nested.get("end_node")
        or dispatch.get("end_node")
        or dispatch.get("destination_node")
        or (node_path[-1] if node_path else None)
    )

    raw_dist = nested.get("total_distance_km", dispatch.get("total_distance_km"))
    original_distance_km: float | None = None
    if isinstance(raw_dist, (int, float)) and not isinstance(raw_dist, bool):
        original_distance_km = round(float(raw_dist), 6)

    return {
        "start_node": str(start_node).strip() if start_node else None,
        "end_node": str(end_node).strip() if end_node else None,
        "node_path": node_path,
        "road_ids": road_ids,
        "total_distance_km": original_distance_km,
        "units": "km",
    }


class HazardResponseCoordinator:
    """Evaluates supplied road/node hazards against active dispatches and manages human approvals."""

    def __init__(self, road_graph: RoadGraph | None = None) -> None:
        self.road_graph: RoadGraph = road_graph if road_graph is not None else build_demo_road_network()
        self._previous_blocked_roads: frozenset[str] = frozenset()
        self._previous_blocked_nodes: frozenset[str] = frozenset()
        self._proposals: dict[str, dict[str, Any]] = {}
        self._proposal_dedup_index: dict[tuple[str, str], str] = {}
        self._messages_log: list[AgentMessage] = []

    def _record_message(self, message: AgentMessage) -> AgentMessage:
        """Store a generated AgentMessage in the coordinator's internal log."""
        self._messages_log.append(message)
        return message

    def get_messages(self) -> list[AgentMessage]:
        """Return a copy of all structured AgentMessage events generated so far."""
        return list(self._messages_log)

    def create_proposal(
        self,
        *,
        dispatch_id: str,
        proposal_type: str,
        reason: str,
        original_route: dict[str, Any],
        proposed_route: dict[str, Any] | None,
        distance_comparison: dict[str, Any],
        hazard_info: dict[str, Any],
        correlation_id: str | None = None,
    ) -> tuple[dict[str, Any], bool]:
        """Create a pending approval proposal or return an existing duplicate-protected one.

        Returns:
            ``(proposal_copy, created_new)`` where ``created_new`` is ``False``
            when an identical ``(dispatch_id, hazard_signature)`` already exists.
        """
        signature = str(
            hazard_info.get("hazard_signature")
            or _compute_hazard_signature(
                hazard_id=hazard_info.get("hazard_id"),
                intersecting_roads=hazard_info.get("intersecting_roads", ()),
                intersecting_nodes=hazard_info.get("intersecting_nodes", ()),
            )
        )
        dedup_key = (dispatch_id, signature)
        existing_id = self._proposal_dedup_index.get(dedup_key)
        if existing_id is not None and existing_id in self._proposals:
            return copy.deepcopy(self._proposals[existing_id]), False

        proposal_id = _new_proposal_id()
        enriched_hazard = copy.deepcopy(hazard_info)
        enriched_hazard["hazard_signature"] = signature

        proposal = {
            "proposal_id": proposal_id,
            "dispatch_id": dispatch_id,
            "proposal_type": proposal_type,
            "reason": reason,
            "original_route": copy.deepcopy(original_route),
            "proposed_route": copy.deepcopy(proposed_route) if proposed_route is not None else None,
            "distance_comparison": copy.deepcopy(distance_comparison),
            "hazard_info": enriched_hazard,
            "created_at": utc_timestamp(),
            "status": "pending",
            "decided_at": None,
            "decision_reason": None,
            "correlation_id": correlation_id,
            "execution_applied": False,
        }
        self._proposals[proposal_id] = proposal
        self._proposal_dedup_index[dedup_key] = proposal_id
        return copy.deepcopy(proposal), True

    def list_pending_proposals(self) -> list[dict[str, Any]]:
        """Return deep copies of all proposals currently in ``pending`` status."""
        return [
            copy.deepcopy(prop)
            for prop in self._proposals.values()
            if prop["status"] == "pending"
        ]

    def list_all_proposals(self) -> list[dict[str, Any]]:
        """Return deep copies of all proposals regardless of decision status."""
        return [copy.deepcopy(prop) for prop in self._proposals.values()]

    def get_proposal(self, proposal_id: str) -> dict[str, Any]:
        """Look up a single approval proposal by ID without exposing internal references."""
        clean_id = str(proposal_id).strip() if proposal_id is not None else ""
        prop = self._proposals.get(clean_id)
        if prop is None:
            return {
                "found": False,
                "status": "not_found",
                "error": f"Proposal '{proposal_id}' was not found.",
                "proposal": None,
            }
        return {
            "found": True,
            "status": prop["status"],
            "error": None,
            "proposal": copy.deepcopy(prop),
        }

    def _decide_proposal(
        self,
        proposal_id: str,
        *,
        target_status: str,
        reason: str | None = None,
        correlation_id: str | None = None,
    ) -> dict[str, Any]:
        """Validate and record a human operator decision on a pending proposal."""
        clean_id = str(proposal_id).strip() if proposal_id is not None else ""
        prop = self._proposals.get(clean_id)
        if prop is None:
            return {
                "success": False,
                "status": "not_found",
                "error": f"Proposal '{proposal_id}' was not found.",
                "proposal": None,
                "messages": [],
                "execution_applied": False,
            }

        current_status = prop["status"]
        if current_status != "pending":
            return {
                "success": False,
                "status": "invalid_transition",
                "error": (
                    f"Proposal '{clean_id}' is already '{current_status}'; "
                    "only pending proposals can be approved or rejected."
                ),
                "proposal": copy.deepcopy(prop),
                "messages": [],
                "execution_applied": False,
            }

        prop["status"] = target_status
        prop["decided_at"] = utc_timestamp()
        prop["decision_reason"] = reason.strip() if isinstance(reason, str) and reason.strip() else None
        prop["execution_applied"] = False

        effective_corr = correlation_id or prop.get("correlation_id") or _new_correlation_id()
        decision_msg = self._record_message(
            create_agent_message(
                from_agent="Human Operator",
                to_agent="Orchestrator Agent",
                event="approval_decision_recorded",
                payload={
                    "proposal_id": clean_id,
                    "dispatch_id": prop["dispatch_id"],
                    "decision": target_status,
                    "reason": prop["decision_reason"],
                    "execution_applied": False,
                },
                message_type="response",
                status="ok" if target_status == "approved" else "warning",
                correlation_id=effective_corr,
            )
        )

        return {
            "success": True,
            "status": target_status,
            "error": None,
            "proposal": copy.deepcopy(prop),
            "messages": [decision_msg],
            "execution_applied": False,
        }

    def approve_proposal(
        self,
        proposal_id: str,
        *,
        reason: str | None = None,
        correlation_id: str | None = None,
    ) -> dict[str, Any]:
        """Record human approval for a pending proposal (does not execute dispatch)."""
        return self._decide_proposal(
            proposal_id,
            target_status="approved",
            reason=reason,
            correlation_id=correlation_id,
        )

    def reject_proposal(
        self,
        proposal_id: str,
        *,
        reason: str | None = None,
        correlation_id: str | None = None,
    ) -> dict[str, Any]:
        """Record human rejection for a pending proposal."""
        return self._decide_proposal(
            proposal_id,
            target_status="rejected",
            reason=reason,
            correlation_id=correlation_id,
        )

    def process_hazard_update(
        self,
        hazard_update: dict[str, Any] | None,
        dispatches: list[dict[str, Any]] | None,
        *,
        correlation_id: str | None = None,
    ) -> dict[str, Any]:
        """Assess supplied road/node closures against dispatches and queue safe proposals.

        Input structures are never mutated. Rainfall observations alone never
        count as blocked roads unless road/intersection IDs are explicitly listed
        under ``blocked_roads`` or ``blocked_nodes`` / ``blocked_intersections``.
        """
        effective_corr = correlation_id or _new_correlation_id()

        if not isinstance(hazard_update, dict) or not isinstance(dispatches, list):
            err_msg = self._record_message(
                create_agent_message(
                    from_agent="Orchestrator Agent",
                    to_agent="Routing Agent",
                    event="hazard_response_input_unavailable",
                    payload={
                        "data_available": False,
                        "reason": "hazard_update dict and dispatches list are required.",
                    },
                    message_type="event",
                    status="warning",
                    correlation_id=effective_corr,
                )
            )
            return {
                "data_available": False,
                "status": "unavailable",
                "reason": "Required hazard_update dictionary or dispatches list is missing.",
                "correlation_id": effective_corr,
                "hazard_assessment": None,
                "affected_dispatches": [],
                "skipped_inactive_dispatches": [],
                "recommendations": [],
                "created_proposals": [],
                "existing_proposals": [],
                "messages": [err_msg],
                "execution_applied": False,
            }

        blocked_roads = frozenset(_normalize_id_tuple(hazard_update.get("blocked_roads")))
        blocked_nodes = frozenset(
            _normalize_id_tuple(
                hazard_update.get("blocked_nodes")
                if "blocked_nodes" in hazard_update
                else hazard_update.get("blocked_intersections")
            )
        )

        prev_input = hazard_update.get("previous_hazards")
        if isinstance(prev_input, dict):
            prev_roads = frozenset(_normalize_id_tuple(prev_input.get("blocked_roads")))
            prev_nodes = frozenset(
                _normalize_id_tuple(
                    prev_input.get("blocked_nodes")
                    if "blocked_nodes" in prev_input
                    else prev_input.get("blocked_intersections")
                )
            )
        else:
            prev_roads = self._previous_blocked_roads
            prev_nodes = self._previous_blocked_nodes

        newly_blocked_roads = sorted(blocked_roads - prev_roads)
        newly_blocked_nodes = sorted(blocked_nodes - prev_nodes)
        cleared_roads = sorted(prev_roads - blocked_roads)
        cleared_nodes = sorted(prev_nodes - blocked_nodes)
        hazard_id = str(hazard_update.get("hazard_id")).strip() if hazard_update.get("hazard_id") else None

        # Update stored hazard state after comparing against baseline.
        self._previous_blocked_roads = blocked_roads
        self._previous_blocked_nodes = blocked_nodes

        hazard_assessment = {
            "hazard_id": hazard_id,
            "blocked_roads": sorted(blocked_roads),
            "blocked_nodes": sorted(blocked_nodes),
            "newly_blocked_roads": newly_blocked_roads,
            "newly_blocked_nodes": newly_blocked_nodes,
            "cleared_roads": cleared_roads,
            "cleared_nodes": cleared_nodes,
            "has_active_closures": bool(blocked_roads or blocked_nodes),
        }

        messages: list[AgentMessage] = [
            self._record_message(
                create_agent_message(
                    from_agent="Weather Agent",
                    to_agent="Orchestrator Agent",
                    event="road_hazard_update_detected",
                    payload=copy.deepcopy(hazard_assessment),
                    message_type="alert" if (newly_blocked_roads or newly_blocked_nodes) else "event",
                    status="warning" if (blocked_roads or blocked_nodes) else "ok",
                    correlation_id=effective_corr,
                )
            )
        ]

        affected_dispatches: list[dict[str, Any]] = []
        skipped_inactive: list[dict[str, Any]] = []
        recommendations: list[dict[str, Any]] = []
        created_proposals: list[dict[str, Any]] = []
        existing_proposals: list[dict[str, Any]] = []

        for raw_dispatch in dispatches:
            if not isinstance(raw_dispatch, dict):
                continue

            dispatch_id = str(raw_dispatch.get("dispatch_id") or raw_dispatch.get("id") or "").strip()
            if not dispatch_id:
                continue

            status_raw = str(raw_dispatch.get("status") or "").strip()
            status_norm = status_raw.lower()
            if status_norm in INACTIVE_DISPATCH_STATUSES:
                skipped_inactive.append(
                    {
                        "dispatch_id": dispatch_id,
                        "status": status_raw,
                        "reason": f"Dispatch is inactive ({status_raw}); not eligible for replanning.",
                    }
                )
                continue

            original_route = _extract_route_snapshot(raw_dispatch)
            intersecting_roads = sorted(set(original_route["road_ids"]) & blocked_roads)
            intersecting_nodes = sorted(set(original_route["node_path"]) & blocked_nodes)

            if not intersecting_roads and not intersecting_nodes:
                continue

            affected_entry = {
                "dispatch_id": dispatch_id,
                "status": status_raw or "Active",
                "intersecting_roads": intersecting_roads,
                "intersecting_nodes": intersecting_nodes,
                "original_route": copy.deepcopy(original_route),
            }
            affected_dispatches.append(affected_entry)

            messages.append(
                self._record_message(
                    create_agent_message(
                        from_agent="Orchestrator Agent",
                        to_agent="Routing Agent",
                        event="dispatch_route_impacted",
                        payload={
                            "dispatch_id": dispatch_id,
                            "intersecting_roads": intersecting_roads,
                            "intersecting_nodes": intersecting_nodes,
                        },
                        message_type="alert",
                        status="warning",
                        correlation_id=effective_corr,
                    )
                )
            )

            start_node = original_route["start_node"]
            end_node = original_route["end_node"]
            if start_node and end_node:
                safe_route = find_safe_route(
                    self.road_graph,
                    start_node,
                    end_node,
                    blocked_roads=blocked_roads,
                    blocked_nodes=blocked_nodes,
                )
            else:
                safe_route = {
                    "found": False,
                    "status": "missing_route_endpoints",
                    "reason": "Dispatch lacks start_node/end_node for route calculation.",
                    "node_path": [],
                    "road_ids": [],
                    "roads": [],
                    "total_distance_km": 0.0,
                }

            orig_dist = original_route["total_distance_km"]
            prop_dist = safe_route["total_distance_km"] if safe_route["found"] else None
            diff_km = (
                round(prop_dist - orig_dist, 6)
                if (orig_dist is not None and prop_dist is not None)
                else None
            )
            distance_comparison = {
                "original_distance_km": orig_dist,
                "proposed_distance_km": prop_dist,
                "distance_difference_km": diff_km,
                "units": "km",
            }
            routing_status = (
                "safe_route_available" if safe_route["found"] else "no_safe_route_available"
            )
            proposed_route_payload = copy.deepcopy(safe_route) if safe_route["found"] else None

            recommendation = {
                "dispatch_id": dispatch_id,
                "routing_status": routing_status,
                "solver_status": safe_route.get("status"),
                "reason": safe_route.get("reason"),
                "original_route": copy.deepcopy(original_route),
                "proposed_route": proposed_route_payload,
                "distance_comparison": copy.deepcopy(distance_comparison),
                "intersecting_roads": intersecting_roads,
                "intersecting_nodes": intersecting_nodes,
                "original_route_preserved": True,
                "execution_applied": False,
            }
            recommendations.append(recommendation)

            if safe_route["found"]:
                messages.append(
                    self._record_message(
                        create_agent_message(
                            from_agent="Routing Agent",
                            to_agent="Orchestrator Agent",
                            event="route_replan_recommended",
                            payload={
                                "dispatch_id": dispatch_id,
                                "proposed_node_path": safe_route["node_path"],
                                "proposed_road_ids": safe_route["road_ids"],
                                "distance_comparison": distance_comparison,
                            },
                            message_type="response",
                            status="ok",
                            correlation_id=effective_corr,
                        )
                    )
                )
            else:
                messages.append(
                    self._record_message(
                        create_agent_message(
                            from_agent="Routing Agent",
                            to_agent="Orchestrator Agent",
                            event="no_safe_route_available",
                            payload={
                                "dispatch_id": dispatch_id,
                                "reason": safe_route.get("reason"),
                                "intersecting_roads": intersecting_roads,
                                "intersecting_nodes": intersecting_nodes,
                            },
                            message_type="alert",
                            status="error",
                            correlation_id=effective_corr,
                        )
                    )
                )

            impact_parts: list[str] = []
            if intersecting_roads:
                impact_parts.append(f"blocked road(s) {', '.join(intersecting_roads)}")
            if intersecting_nodes:
                impact_parts.append(f"blocked intersection(s) {', '.join(intersecting_nodes)}")
            reason_text = (
                f"Active dispatch {dispatch_id} intersects {' and '.join(impact_parts)}."
            )

            hazard_sig = _compute_hazard_signature(
                hazard_id=hazard_id,
                intersecting_roads=intersecting_roads,
                intersecting_nodes=intersecting_nodes,
            )
            proposal_type = (
                "route_replan" if safe_route["found"] else "manual_hold_no_safe_route"
            )
            proposal, created_new = self.create_proposal(
                dispatch_id=dispatch_id,
                proposal_type=proposal_type,
                reason=reason_text,
                original_route=original_route,
                proposed_route=proposed_route_payload,
                distance_comparison=distance_comparison,
                hazard_info={
                    "hazard_id": hazard_id,
                    "hazard_signature": hazard_sig,
                    "intersecting_roads": intersecting_roads,
                    "intersecting_nodes": intersecting_nodes,
                    "blocked_roads": sorted(blocked_roads),
                    "blocked_nodes": sorted(blocked_nodes),
                },
                correlation_id=effective_corr,
            )

            if created_new:
                created_proposals.append(proposal)
                messages.append(
                    self._record_message(
                        create_agent_message(
                            from_agent="Orchestrator Agent",
                            to_agent="Human Operator",
                            event="approval_proposal_created",
                            payload={
                                "proposal_id": proposal["proposal_id"],
                                "dispatch_id": dispatch_id,
                                "proposal_type": proposal_type,
                                "routing_status": routing_status,
                                "execution_applied": False,
                            },
                            message_type="request",
                            status="pending",
                            correlation_id=effective_corr,
                        )
                    )
                )
            else:
                existing_proposals.append(proposal)

        return {
            "data_available": True,
            "status": "ok",
            "correlation_id": effective_corr,
            "hazard_assessment": hazard_assessment,
            "affected_dispatches": affected_dispatches,
            "skipped_inactive_dispatches": skipped_inactive,
            "recommendations": recommendations,
            "created_proposals": created_proposals,
            "existing_proposals": existing_proposals,
            "messages": messages,
            "execution_applied": False,
        }
