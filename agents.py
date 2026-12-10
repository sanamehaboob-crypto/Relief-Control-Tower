"""Standalone six-agent architecture for Relief Control Tower.

Phase 2 defines five specialist agents and one orchestrator agent using the
standardized ``AgentMessage`` protocol from ``agent_messages.py``. This module is
strictly standalone: it performs deterministic in-memory evaluation of supplied
data dictionaries without connecting to ``server.py``, calling external APIs,
deducting stock, computing road-graph routes, or dispatching vehicles.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from agent_messages import (
    AgentMessage,
    MessageStatus,
    MessageType,
    create_agent_message,
)


WEATHER_AGENT_NAME = "Weather Agent"
FLEET_AGENT_NAME = "Fleet Agent"
INVENTORY_AGENT_NAME = "Inventory Agent"
DEMAND_AGENT_NAME = "Demand Agent"
ROUTING_AGENT_NAME = "Routing Agent"
ORCHESTRATOR_AGENT_NAME = "Orchestrator Agent"

SPECIALIST_AGENT_NAMES: tuple[str, ...] = (
    WEATHER_AGENT_NAME,
    FLEET_AGENT_NAME,
    INVENTORY_AGENT_NAME,
    DEMAND_AGENT_NAME,
    ROUTING_AGENT_NAME,
)

ALL_AGENT_NAMES: tuple[str, ...] = SPECIALIST_AGENT_NAMES + (ORCHESTRATOR_AGENT_NAME,)


def _as_dict_list(value: Any) -> list[dict[str, Any]]:
    """Return only valid dictionary entries from a sequence, or an empty list."""
    if not isinstance(value, list):
        return []
    return [item for item in value if isinstance(item, dict)]


def _to_float(value: Any, default: float = 0.0) -> float:
    """Safely convert numeric values to float without raising on invalid data."""
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


class BaseReliefAgent(ABC):
    """Shared base interface for all Relief Control Tower agents."""

    name: str
    responsibility: str

    def __init__(self, name: str, responsibility: str) -> None:
        self.name = name
        self.responsibility = responsibility

    def create_message(
        self,
        to_agent: str,
        event: str,
        payload: dict[str, Any] | None = None,
        *,
        message_type: MessageType = "event",
        status: MessageStatus = "ok",
        correlation_id: str | None = None,
    ) -> AgentMessage:
        """Create a validated ``AgentMessage`` sent by this agent."""
        return create_agent_message(
            from_agent=self.name,
            to_agent=to_agent,
            event=event,
            payload=payload,
            message_type=message_type,
            status=status,
            correlation_id=correlation_id,
        )

    def _build_result(
        self,
        *,
        data_available: bool,
        status: str,
        summary: str,
        findings: dict[str, Any],
        messages: list[AgentMessage],
    ) -> dict[str, Any]:
        """Return a consistent deterministic processing result."""
        return {
            "agent": self.name,
            "responsibility": self.responsibility,
            "data_available": data_available,
            "status": status,
            "summary": summary,
            "findings": findings,
            "messages": messages,
            "auto_dispatched": False,
        }

    def _unavailable_result(
        self,
        reason: str,
        *,
        event: str,
        to_agent: str = ORCHESTRATOR_AGENT_NAME,
        correlation_id: str | None = None,
        extra_findings: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Return a standardized result when required input data is missing."""
        findings = {"data_available": False, "reason": reason}
        if extra_findings:
            findings.update(extra_findings)
        msg = self.create_message(
            to_agent=to_agent,
            event=event,
            payload=findings,
            message_type="event",
            status="warning",
            correlation_id=correlation_id,
        )
        return self._build_result(
            data_available=False,
            status="unavailable",
            summary=reason,
            findings={},
            messages=[msg],
        )

    @abstractmethod
    def process(
        self,
        data: dict[str, Any] | None = None,
        *,
        correlation_id: str | None = None,
        to_agent: str = ORCHESTRATOR_AGENT_NAME,
    ) -> dict[str, Any]:
        """Process a supplied data dictionary and return findings and messages."""


class WeatherHazardAgent(BaseReliefAgent):
    """Monitors supplied weather and flood-hazard data without fabricating live feeds."""

    def __init__(self) -> None:
        super().__init__(
            name=WEATHER_AGENT_NAME,
            responsibility=(
                "Monitors supplied weather and flood-hazard information, identifies "
                "hazard changes, and produces hazard events and alerts without "
                "claiming live weather connectivity when none is provided."
            ),
        )

    def process(
        self,
        data: dict[str, Any] | None = None,
        *,
        correlation_id: str | None = None,
        to_agent: str = ORCHESTRATOR_AGENT_NAME,
    ) -> dict[str, Any]:
        if not isinstance(data, dict) or (
            "flood_zones" not in data
            and "hazards" not in data
            and "weather" not in data
        ):
            return self._unavailable_result(
                "Weather and flood-hazard input unavailable; no live weather provider connected.",
                event="weather_data_unavailable",
                to_agent=to_agent,
                correlation_id=correlation_id,
                extra_findings={"live_weather_connected": False},
            )

        zones = _as_dict_list(data.get("flood_zones")) or _as_dict_list(data.get("hazards"))
        weather_info = data.get("weather") if isinstance(data.get("weather"), dict) else {}
        live_connected = bool(data.get("weather_provider_connected", False))

        if not zones and not weather_info:
            return self._unavailable_result(
                "Supplied weather/hazard payload is empty; no live weather data fetched.",
                event="weather_data_unavailable",
                to_agent=to_agent,
                correlation_id=correlation_id,
                extra_findings={"live_weather_connected": live_connected},
            )

        active_zones = [
            zone for zone in zones
            if bool(zone.get("active", True))
            and str(zone.get("status", "Active")).strip().lower() not in {"inactive", "cleared", "resolved"}
        ]
        high_severity = [
            zone for zone in active_zones
            if str(zone.get("severity", "")).strip().lower() in {"high", "critical", "severe"}
        ]
        zone_ids = [str(z.get("id") or z.get("zone_id") or "UNKNOWN") for z in active_zones]

        findings = {
            "live_weather_connected": live_connected,
            "total_zones_evaluated": len(zones),
            "active_hazard_count": len(active_zones),
            "high_severity_count": len(high_severity),
            "active_zone_ids": zone_ids,
            "weather_summary_provided": bool(weather_info),
        }

        messages: list[AgentMessage] = [
            self.create_message(
                to_agent=to_agent,
                event="weather_hazards_assessed",
                payload=findings,
                message_type="event",
                status="warning" if active_zones else "ok",
                correlation_id=correlation_id,
            )
        ]

        if active_zones:
            messages.append(
                self.create_message(
                    to_agent=to_agent,
                    event="flood_hazard_alert",
                    payload={
                        "active_zone_ids": zone_ids,
                        "high_severity_count": len(high_severity),
                        "live_weather_connected": live_connected,
                    },
                    message_type="alert",
                    status="warning",
                    correlation_id=correlation_id,
                )
            )

        summary = (
            f"Evaluated {len(zones)} hazard zone(s): {len(active_zones)} active "
            f"({len(high_severity)} high/critical); live_weather_connected={live_connected}."
        )
        return self._build_result(
            data_available=True,
            status="alert" if active_zones else "ok",
            summary=summary,
            findings=findings,
            messages=messages,
        )


class FleetAgent(BaseReliefAgent):
    """Monitors supplied vehicle availability, capacity, location, and status."""

    def __init__(self) -> None:
        super().__init__(
            name=FLEET_AGENT_NAME,
            responsibility=(
                "Tracks vehicle availability, carrying capacity, location, and "
                "operational status changes, producing fleet events and alerts "
                "without automatically dispatching vehicles."
            ),
        )

    def process(
        self,
        data: dict[str, Any] | None = None,
        *,
        correlation_id: str | None = None,
        to_agent: str = ORCHESTRATOR_AGENT_NAME,
    ) -> dict[str, Any]:
        if not isinstance(data, dict) or "vehicles" not in data:
            return self._unavailable_result(
                "Vehicle fleet data unavailable; cannot inspect vehicle readiness.",
                event="fleet_data_unavailable",
                to_agent=to_agent,
                correlation_id=correlation_id,
            )

        vehicles = _as_dict_list(data.get("vehicles"))
        if not vehicles:
            return self._unavailable_result(
                "Supplied vehicle list is empty; no fleet records to assess.",
                event="fleet_data_unavailable",
                to_agent=to_agent,
                correlation_id=correlation_id,
            )

        status_counts: dict[str, int] = {}
        available_ids: list[str] = []
        maintenance_ids: list[str] = []
        total_capacity = 0.0
        available_capacity = 0.0

        for vehicle in vehicles:
            vid = str(vehicle.get("id") or vehicle.get("vehicle_id") or "UNKNOWN")
            raw_status = str(vehicle.get("status", "Unknown")).strip()
            normalized = raw_status.lower()
            status_counts[raw_status] = status_counts.get(raw_status, 0) + 1
            cap = max(0.0, _to_float(vehicle.get("capacity"), 0.0))
            total_capacity += cap
            if normalized == "available":
                available_ids.append(vid)
                available_capacity += cap
            elif normalized == "maintenance":
                maintenance_ids.append(vid)

        findings = {
            "total_vehicles": len(vehicles),
            "available_count": len(available_ids),
            "available_vehicle_ids": available_ids,
            "maintenance_vehicle_ids": maintenance_ids,
            "status_breakdown": status_counts,
            "total_capacity": total_capacity,
            "available_capacity": available_capacity,
        }

        has_alert = len(available_ids) == 0 or len(maintenance_ids) > 0
        messages: list[AgentMessage] = [
            self.create_message(
                to_agent=to_agent,
                event="fleet_status_assessed",
                payload=findings,
                message_type="event",
                status="warning" if has_alert else "ok",
                correlation_id=correlation_id,
            )
        ]

        if has_alert:
            messages.append(
                self.create_message(
                    to_agent=to_agent,
                    event="fleet_readiness_alert",
                    payload={
                        "available_count": len(available_ids),
                        "maintenance_vehicle_ids": maintenance_ids,
                    },
                    message_type="alert",
                    status="warning",
                    correlation_id=correlation_id,
                )
            )

        summary = (
            f"Assessed {len(vehicles)} vehicle(s): {len(available_ids)} available "
            f"(capacity {available_capacity:g}), {len(maintenance_ids)} in maintenance."
        )
        return self._build_result(
            data_available=True,
            status="alert" if has_alert else "ok",
            summary=summary,
            findings=findings,
            messages=messages,
        )


class InventoryAgent(BaseReliefAgent):
    """Monitors supplied warehouse inventory, shortages, and restocking updates."""

    def __init__(self) -> None:
        super().__init__(
            name=INVENTORY_AGENT_NAME,
            responsibility=(
                "Evaluates warehouse stock levels, item availability, shortages, "
                "and restocking records without modifying or deducting stock."
            ),
        )

    def process(
        self,
        data: dict[str, Any] | None = None,
        *,
        correlation_id: str | None = None,
        to_agent: str = ORCHESTRATOR_AGENT_NAME,
    ) -> dict[str, Any]:
        if not isinstance(data, dict) or (
            "inventory" not in data and "items" not in data
        ):
            return self._unavailable_result(
                "Warehouse inventory data unavailable; stock levels cannot be evaluated.",
                event="inventory_data_unavailable",
                to_agent=to_agent,
                correlation_id=correlation_id,
            )

        items = _as_dict_list(data.get("inventory")) or _as_dict_list(data.get("items"))
        if not items:
            return self._unavailable_result(
                "Supplied inventory list is empty; no stock records available.",
                event="inventory_data_unavailable",
                to_agent=to_agent,
                correlation_id=correlation_id,
            )

        low_stock_items: list[dict[str, Any]] = []
        out_of_stock_items: list[dict[str, Any]] = []
        total_units = 0.0
        warehouses_seen: set[str] = set()

        for entry in items:
            warehouse_id = str(entry.get("warehouse_id") or "UNKNOWN")
            item_name = str(entry.get("item") or entry.get("name") or "UNKNOWN")
            qty = max(0.0, _to_float(entry.get("quantity"), 0.0))
            threshold = max(0.0, _to_float(entry.get("low_stock_threshold"), 0.0))
            warehouses_seen.add(warehouse_id)
            total_units += qty

            summary_item = {
                "warehouse_id": warehouse_id,
                "item": item_name,
                "quantity": qty,
                "low_stock_threshold": threshold,
            }
            if qty <= 0:
                out_of_stock_items.append(summary_item)
            elif qty <= threshold:
                low_stock_items.append(summary_item)

        findings = {
            "warehouse_count": len(warehouses_seen),
            "total_items": len(items),
            "total_available_units": total_units,
            "low_stock_count": len(low_stock_items),
            "out_of_stock_count": len(out_of_stock_items),
            "low_stock_items": low_stock_items,
            "out_of_stock_items": out_of_stock_items,
        }

        has_shortage = bool(low_stock_items or out_of_stock_items)
        messages: list[AgentMessage] = [
            self.create_message(
                to_agent=to_agent,
                event="inventory_assessed",
                payload=findings,
                message_type="event",
                status="warning" if has_shortage else "ok",
                correlation_id=correlation_id,
            )
        ]

        if has_shortage:
            messages.append(
                self.create_message(
                    to_agent=to_agent,
                    event="inventory_shortage_alert",
                    payload={
                        "low_stock_count": len(low_stock_items),
                        "out_of_stock_count": len(out_of_stock_items),
                        "low_stock_items": low_stock_items,
                        "out_of_stock_items": out_of_stock_items,
                    },
                    message_type="alert",
                    status="warning",
                    correlation_id=correlation_id,
                )
            )

        summary = (
            f"Checked {len(items)} inventory record(s) across {len(warehouses_seen)} "
            f"warehouse(s): {total_units:g} total units, {len(low_stock_items)} low-stock, "
            f"{len(out_of_stock_items)} out-of-stock."
        )
        return self._build_result(
            data_available=True,
            status="alert" if has_shortage else "ok",
            summary=summary,
            findings=findings,
            messages=messages,
        )


class DemandTriageAgent(BaseReliefAgent):
    """Evaluates incoming relief requests, urgency, priority, and demand levels."""

    def __init__(self) -> None:
        super().__init__(
            name=DEMAND_AGENT_NAME,
            responsibility=(
                "Evaluates incoming relief requests, urgency, priority tiers, "
                "and camp demand without inventing synthetic request records."
            ),
        )

    def process(
        self,
        data: dict[str, Any] | None = None,
        *,
        correlation_id: str | None = None,
        to_agent: str = ORCHESTRATOR_AGENT_NAME,
    ) -> dict[str, Any]:
        if not isinstance(data, dict) or "requests" not in data:
            return self._unavailable_result(
                "Relief request data unavailable; demand triage skipped.",
                event="demand_data_unavailable",
                to_agent=to_agent,
                correlation_id=correlation_id,
            )

        requests = _as_dict_list(data.get("requests"))
        if not requests:
            return self._unavailable_result(
                "Supplied relief requests list is empty; no demand to triage.",
                event="demand_data_unavailable",
                to_agent=to_agent,
                correlation_id=correlation_id,
            )

        priority_counts = {"Critical": 0, "High": 0, "Normal": 0}
        pending_ids: list[str] = []
        critical_pending_ids: list[str] = []

        for req in requests:
            req_id = str(req.get("id") or req.get("request_id") or "UNKNOWN")
            priority = str(req.get("priority", "Normal")).strip().title()
            if priority not in priority_counts:
                priority = "Normal"
            status_val = str(req.get("status", "Pending")).strip().lower()
            priority_counts[priority] += 1
            if status_val == "pending":
                pending_ids.append(req_id)
                if priority == "Critical":
                    critical_pending_ids.append(req_id)

        findings = {
            "total_requests": len(requests),
            "pending_count": len(pending_ids),
            "pending_request_ids": pending_ids,
            "critical_pending_ids": critical_pending_ids,
            "priority_breakdown": priority_counts,
        }

        has_critical = len(critical_pending_ids) > 0
        messages: list[AgentMessage] = [
            self.create_message(
                to_agent=to_agent,
                event="demand_triaged",
                payload=findings,
                message_type="event",
                status="warning" if has_critical else "ok",
                correlation_id=correlation_id,
            )
        ]

        if has_critical:
            messages.append(
                self.create_message(
                    to_agent=to_agent,
                    event="critical_demand_alert",
                    payload={
                        "critical_pending_ids": critical_pending_ids,
                        "pending_count": len(pending_ids),
                    },
                    message_type="alert",
                    status="warning",
                    correlation_id=correlation_id,
                )
            )

        summary = (
            f"Triaged {len(requests)} request(s): {len(pending_ids)} pending "
            f"({len(critical_pending_ids)} Critical pending)."
        )
        return self._build_result(
            data_available=True,
            status="alert" if has_critical else "ok",
            summary=summary,
            findings=findings,
            messages=messages,
        )


class RoutingAgent(BaseReliefAgent):
    """Evaluates flood-related route risks and recommends alternative-route checks."""

    def __init__(self) -> None:
        super().__init__(
            name=ROUTING_AGENT_NAME,
            responsibility=(
                "Assesses flood-related corridor risks and recommends alternative "
                "route reviews without calculating real road-network routes."
            ),
        )

    def process(
        self,
        data: dict[str, Any] | None = None,
        *,
        correlation_id: str | None = None,
        to_agent: str = ORCHESTRATOR_AGENT_NAME,
    ) -> dict[str, Any]:
        if not isinstance(data, dict) or (
            "routes" not in data
            and "flood_zones" not in data
            and "dispatches" not in data
        ):
            return self._unavailable_result(
                "Route and hazard context unavailable; road-graph routing is not active in this phase.",
                event="route_data_unavailable",
                to_agent=to_agent,
                correlation_id=correlation_id,
                extra_findings={"road_graph_enabled": False},
            )

        routes = _as_dict_list(data.get("routes")) or _as_dict_list(data.get("dispatches"))
        zones = _as_dict_list(data.get("flood_zones"))
        active_zones = [
            z for z in zones
            if bool(z.get("active", True))
            and str(z.get("status", "Active")).strip().lower() not in {"inactive", "cleared", "resolved"}
        ]

        if not routes and not zones:
            return self._unavailable_result(
                "Supplied routing and flood-zone lists are empty; no corridors to assess.",
                event="route_data_unavailable",
                to_agent=to_agent,
                correlation_id=correlation_id,
                extra_findings={"road_graph_enabled": False},
            )

        flagged_corridors: list[str] = []
        for idx, route in enumerate(routes, start=1):
            label = str(
                route.get("route_id")
                or route.get("id")
                or route.get("dispatch_id")
                or f"ROUTE_{idx}"
            )
            flood_flagged = bool(
                route.get("intersects_flood_zone")
                or route.get("flood_risk")
                or route.get("avoided_zones")
            )
            if flood_flagged or active_zones:
                flagged_corridors.append(label)

        needs_replan_review = bool(active_zones) or bool(flagged_corridors)
        recommendations = (
            [
                "Review flood-exposed corridors and prefer flood-free detours when road-graph routing is enabled."
            ]
            if needs_replan_review
            else ["No active flood hazards flagged in supplied route context."]
        )

        findings = {
            "road_graph_enabled": False,
            "routes_evaluated": len(routes),
            "active_flood_zone_count": len(active_zones),
            "corridors_requiring_review": flagged_corridors,
            "alternative_route_recommended": needs_replan_review,
            "recommendations": recommendations,
        }

        messages: list[AgentMessage] = [
            self.create_message(
                to_agent=to_agent,
                event="route_risk_assessed",
                payload=findings,
                message_type="event",
                status="warning" if needs_replan_review else "ok",
                correlation_id=correlation_id,
            )
        ]

        if needs_replan_review:
            messages.append(
                self.create_message(
                    to_agent=to_agent,
                    event="route_hazard_warning",
                    payload={
                        "active_flood_zone_count": len(active_zones),
                        "corridors_requiring_review": flagged_corridors,
                        "road_graph_enabled": False,
                    },
                    message_type="alert",
                    status="warning",
                    correlation_id=correlation_id,
                )
            )

        summary = (
            f"Assessed {len(routes)} corridor(s) against {len(active_zones)} active flood zone(s); "
            f"alternative_route_recommended={needs_replan_review} (road_graph_enabled=False)."
        )
        return self._build_result(
            data_available=True,
            status="alert" if needs_replan_review else "ok",
            summary=summary,
            findings=findings,
            messages=messages,
        )


class OrchestratorAgent(BaseReliefAgent):
    """Coordinates the five specialist agents and maintains received messages and decisions."""

    def __init__(self) -> None:
        super().__init__(
            name=ORCHESTRATOR_AGENT_NAME,
            responsibility=(
                "Coordinates specialist agents, logs incoming structured messages "
                "and coordination decisions, and prepares specialist commands "
                "without inventing live data or auto-dispatching vehicles."
            ),
        )
        self.received_messages: list[AgentMessage] = []
        self.decisions: list[dict[str, Any]] = []

    def create_specialist_command(
        self,
        to_agent: str,
        event: str,
        payload: dict[str, Any] | None = None,
        *,
        correlation_id: str | None = None,
        status: MessageStatus = "pending",
    ) -> AgentMessage:
        """Create a structured command message addressed to a specialist agent."""
        if to_agent not in SPECIALIST_AGENT_NAMES:
            raise ValueError(
                f"Unknown specialist target '{to_agent}'. Expected one of {SPECIALIST_AGENT_NAMES}."
            )
        return self.create_message(
            to_agent=to_agent,
            event=event,
            payload=payload,
            message_type="command",
            status=status,
            correlation_id=correlation_id,
        )

    def receive_message(self, message: AgentMessage) -> dict[str, Any]:
        """Record a single specialist ``AgentMessage`` and log a coordination decision."""
        if not isinstance(message, AgentMessage):
            raise TypeError("message must be an AgentMessage instance.")

        self.received_messages.append(message)
        requires_attention = message.message_type in {"alert", "error"} or message.status in {
            "warning",
            "error",
        }
        decision = {
            "correlation_id": message.correlation_id,
            "message_id": message.message_id,
            "from_agent": message.from_agent,
            "event": message.event,
            "decision": (
                "Flagged for operator review (no automatic dispatch executed)."
                if requires_attention
                else "Acknowledged specialist update."
            ),
            "requires_operator_attention": requires_attention,
            "auto_dispatched": False,
        }
        self.decisions.append(decision)
        return decision

    def receive_messages(
        self,
        messages: list[AgentMessage],
        *,
        correlation_id: str | None = None,
        issue_followup_commands: bool = False,
    ) -> dict[str, Any]:
        """Receive a batch of specialist messages and record a unified coordination summary."""
        if not messages:
            return self._unavailable_result(
                "No specialist messages supplied to Orchestrator Agent.",
                event="coordination_no_messages",
                to_agent=ORCHESTRATOR_AGENT_NAME,
                correlation_id=correlation_id,
            )

        batch_decisions = [self.receive_message(msg) for msg in messages]
        attention_items = [d for d in batch_decisions if d["requires_operator_attention"]]
        effective_corr = correlation_id or messages[0].correlation_id

        outgoing_commands: list[AgentMessage] = []
        if issue_followup_commands and attention_items:
            seen_targets: set[str] = set()
            for item in attention_items:
                sender = item["from_agent"]
                if sender in SPECIALIST_AGENT_NAMES and sender not in seen_targets:
                    seen_targets.add(sender)
                    outgoing_commands.append(
                        self.create_specialist_command(
                            to_agent=sender,
                            event="confirm_specialist_assessment",
                            payload={
                                "source_event": item["event"],
                                "requires_operator_attention": True,
                            },
                            correlation_id=effective_corr,
                        )
                    )

        findings = {
            "correlation_id": effective_corr,
            "messages_received_in_batch": len(messages),
            "total_messages_recorded": len(self.received_messages),
            "total_decisions_recorded": len(self.decisions),
            "attention_required_count": len(attention_items),
            "decisions": batch_decisions,
            "followup_commands": [cmd.model_dump() for cmd in outgoing_commands],
        }

        ack_message = self.create_message(
            to_agent=ORCHESTRATOR_AGENT_NAME,
            event="coordination_round_recorded",
            payload={
                "messages_received": len(messages),
                "attention_required_count": len(attention_items),
                "auto_dispatched": False,
            },
            message_type="response",
            status="warning" if attention_items else "ok",
            correlation_id=effective_corr,
        )

        summary = (
            f"Recorded {len(messages)} specialist message(s); "
            f"{len(attention_items)} flagged for operator review; auto_dispatched=False."
        )
        return self._build_result(
            data_available=True,
            status="alert" if attention_items else "ok",
            summary=summary,
            findings=findings,
            messages=[ack_message, *outgoing_commands],
        )

    def process(
        self,
        data: dict[str, Any] | None = None,
        *,
        correlation_id: str | None = None,
        to_agent: str = ORCHESTRATOR_AGENT_NAME,
    ) -> dict[str, Any]:
        """Process a dictionary containing ``messages`` for orchestration."""
        if not isinstance(data, dict) or "messages" not in data:
            return self._unavailable_result(
                "No specialist messages supplied for orchestration.",
                event="coordination_data_unavailable",
                to_agent=to_agent,
                correlation_id=correlation_id,
            )

        raw_messages = data.get("messages")
        if not isinstance(raw_messages, list) or not all(
            isinstance(msg, AgentMessage) for msg in raw_messages
        ):
            raise TypeError("'messages' must be a list of AgentMessage instances.")

        return self.receive_messages(
            raw_messages,
            correlation_id=correlation_id,
            issue_followup_commands=bool(data.get("issue_followup_commands", False)),
        )


def create_agents() -> dict[str, BaseReliefAgent]:
    """Instantiate and return all six Relief Control Tower agents keyed by canonical name."""
    return {
        WEATHER_AGENT_NAME: WeatherHazardAgent(),
        FLEET_AGENT_NAME: FleetAgent(),
        INVENTORY_AGENT_NAME: InventoryAgent(),
        DEMAND_AGENT_NAME: DemandTriageAgent(),
        ROUTING_AGENT_NAME: RoutingAgent(),
        ORCHESTRATOR_AGENT_NAME: OrchestratorAgent(),
    }


def coordinate_with_orchestrator(
    orchestrator: OrchestratorAgent,
    messages: list[AgentMessage],
    *,
    correlation_id: str | None = None,
    issue_followup_commands: bool = False,
) -> dict[str, Any]:
    """Deliver specialist ``AgentMessage`` records to the orchestrator and return its summary."""
    return orchestrator.receive_messages(
        messages,
        correlation_id=correlation_id,
        issue_followup_commands=issue_followup_commands,
    )
