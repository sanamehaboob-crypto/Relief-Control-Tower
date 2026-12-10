"""Standalone deterministic local road-network routing engine.

Phase 3 provides a pure-Python demonstration road graph, deterministic Dijkstra
shortest-path routing, flood-aware road/intersection avoidance, and distinct
alternative-route comparison.

IMPORTANT:
- Uses a simulated local demonstration road graph in Nagpur Central, India.
- Does NOT download external map data, call external APIs, or claim to be a
  real-world commercial road network.
- Completely standalone: does not modify or connect to ``server.py``,
  ``agents.py``, ``agent_messages.py``, or frontend files.
"""

from __future__ import annotations

from dataclasses import dataclass
import heapq
import math
from typing import Any, Iterable


DEMO_REGION_NAME = "Nagpur Central Relief Corridor (Simulated Local Road Graph)"


@dataclass(frozen=True)
class RoadNode:
    """Represents a road intersection or hub node with WGS84 coordinates."""

    node_id: str
    name: str
    lat: float
    lng: float

    def __post_init__(self) -> None:
        if not self.node_id.strip():
            raise ValueError("node_id must be non-empty.")
        if not (-90.0 <= self.lat <= 90.0):
            raise ValueError(f"Invalid latitude {self.lat} for node {self.node_id}.")
        if not (-180.0 <= self.lng <= 180.0):
            raise ValueError(f"Invalid longitude {self.lng} for node {self.node_id}.")


@dataclass(frozen=True)
class RoadEdge:
    """Represents a road segment connecting two intersections with distance in km."""

    road_id: str
    from_node: str
    to_node: str
    distance_km: float
    road_name: str = ""
    bidirectional: bool = True

    def __post_init__(self) -> None:
        if not self.road_id.strip():
            raise ValueError("road_id must be non-empty.")
        if not self.from_node.strip() or not self.to_node.strip():
            raise ValueError(f"Edge {self.road_id} must connect two non-empty node IDs.")
        if self.from_node == self.to_node:
            raise ValueError(f"Self-loop edges are not supported ({self.road_id}).")
        if self.distance_km <= 0 or math.isnan(self.distance_km) or math.isinf(self.distance_km):
            raise ValueError(f"Edge {self.road_id} distance_km must be positive and finite.")


class RoadGraph:
    """Deterministic in-memory road graph with non-mutating routing reads."""

    def __init__(self, region: str = DEMO_REGION_NAME) -> None:
        self.region = region
        self.is_simulated_demo = True
        self._nodes: dict[str, RoadNode] = {}
        self._edges: list[RoadEdge] = []
        self._edges_by_id: dict[str, RoadEdge] = {}
        self._adjacency: dict[str, list[tuple[str, RoadEdge]]] = {}

    @property
    def nodes(self) -> dict[str, RoadNode]:
        """Return a shallow copy of graph nodes keyed by node_id."""
        return dict(self._nodes)

    @property
    def edges(self) -> tuple[RoadEdge, ...]:
        """Return an immutable tuple of all registered road edges."""
        return tuple(self._edges)

    def add_node(self, node: RoadNode) -> None:
        """Register an intersection node in the road graph."""
        if node.node_id in self._nodes:
            raise ValueError(f"Duplicate node_id: {node.node_id}")
        self._nodes[node.node_id] = node
        self._adjacency[node.node_id] = []

    def add_edge(self, edge: RoadEdge) -> None:
        """Register a road edge and update deterministic sorted adjacency lists."""
        if edge.road_id in self._edges_by_id:
            raise ValueError(f"Duplicate road_id: {edge.road_id}")
        if edge.from_node not in self._nodes or edge.to_node not in self._nodes:
            raise ValueError(
                f"Edge {edge.road_id} references unknown node(s): {edge.from_node} -> {edge.to_node}"
            )
        self._edges.append(edge)
        self._edges_by_id[edge.road_id] = edge

        self._adjacency[edge.from_node].append((edge.to_node, edge))
        self._adjacency[edge.from_node].sort(key=lambda item: (item[0], item[1].road_id))

        if edge.bidirectional:
            self._adjacency[edge.to_node].append((edge.from_node, edge))
            self._adjacency[edge.to_node].sort(key=lambda item: (item[0], item[1].road_id))

    def neighbors(self, node_id: str) -> tuple[tuple[str, RoadEdge], ...]:
        """Return deterministic sorted outgoing neighbors ``(neighbor_id, RoadEdge)``."""
        return tuple(self._adjacency.get(node_id, ()))

    def snapshot(self) -> tuple[tuple[RoadNode, ...], tuple[RoadEdge, ...]]:
        """Return an immutable structural snapshot for equality and integrity checks."""
        ordered_nodes = tuple(self._nodes[k] for k in sorted(self._nodes))
        ordered_edges = tuple(self._edges)
        return ordered_nodes, ordered_edges


def build_demo_road_network() -> RoadGraph:
    """Build the deterministic local demonstration road graph in Nagpur, India.

    Distances are in kilometres (`distance_km`). Coordinates lie within the
    Nagpur Central emergency corridor (~21.12 N - 21.17 N, ~79.06 E - 79.15 E)
    strictly for deterministic demonstration purposes.
    """
    graph = RoadGraph(region=DEMO_REGION_NAME)

    demo_nodes = [
        RoadNode("HUB_CENTRAL", "Nagpur Relief Hub", 21.1458, 79.0882),
        RoadNode("INT_NORTH", "Sitabuldi North Crossing", 21.1620, 79.0860),
        RoadNode("INT_RIVER", "Nag River Low Bridge", 21.1465, 79.1060),
        RoadNode("INT_HIGHWAY", "Ring Road East Junction", 21.1640, 79.1180),
        RoadNode("INT_SOUTH", "Ajni Chowk", 21.1260, 79.0920),
        RoadNode("INT_WEST", "Ambazari Elevated Bypass", 21.1320, 79.0640),
        RoadNode("INT_EAST", "Itwari Market Gate", 21.1480, 79.1260),
        RoadNode("CAMP_EAST", "Eastern Relief Camp Terminal", 21.1420, 79.1440),
    ]
    for node in demo_nodes:
        graph.add_node(node)

    demo_edges = [
        RoadEdge("RD_01", "HUB_CENTRAL", "INT_RIVER", 2.1, "Riverfront Direct Road"),
        RoadEdge("RD_02", "INT_RIVER", "INT_EAST", 2.2, "Old Canal Causeway"),
        RoadEdge("RD_03", "INT_EAST", "CAMP_EAST", 2.0, "Camp Terminal Link"),
        RoadEdge("RD_04", "HUB_CENTRAL", "INT_NORTH", 1.9, "Central Avenue"),
        RoadEdge("RD_05", "INT_NORTH", "INT_HIGHWAY", 3.5, "North Ring Highway"),
        RoadEdge("RD_06", "INT_HIGHWAY", "INT_EAST", 2.4, "Elevated East Flyover"),
        RoadEdge("RD_07", "HUB_CENTRAL", "INT_SOUTH", 2.3, "Ajni Station Road"),
        RoadEdge("RD_08", "INT_SOUTH", "INT_WEST", 3.1, "West Tank Bund Road"),
        RoadEdge("RD_09", "INT_WEST", "INT_NORTH", 3.6, "Dharampeth Ridge Road"),
        RoadEdge("RD_10", "INT_SOUTH", "CAMP_EAST", 5.9, "Outer Southern Bypass"),
        RoadEdge("RD_11", "INT_NORTH", "INT_RIVER", 2.5, "Civil Lines Connector"),
    ]
    for edge in demo_edges:
        graph.add_edge(edge)

    return graph


def _normalize_id_set(values: Iterable[str] | None) -> frozenset[str]:
    """Normalize an optional collection of identifiers into a clean frozenset."""
    if values is None:
        return frozenset()
    return frozenset(str(v).strip() for v in values if str(v).strip())


def _build_route_failure(
    *,
    status: str,
    reason: str,
    start_node: str,
    end_node: str,
    blocked_roads: frozenset[str],
    blocked_nodes: frozenset[str],
) -> dict[str, Any]:
    """Return a consistent failure payload when no safe route exists or input is invalid."""
    return {
        "found": False,
        "status": status,
        "reason": reason,
        "units": "km",
        "is_simulated_demo": True,
        "start_node": start_node,
        "end_node": end_node,
        "node_path": [],
        "road_ids": [],
        "roads": [],
        "total_distance_km": 0.0,
        "hop_count": 0,
        "blocked_roads": sorted(blocked_roads),
        "blocked_nodes": sorted(blocked_nodes),
    }


def _dijkstra_route(
    graph: RoadGraph,
    start_node: str,
    end_node: str,
    *,
    blocked_roads: frozenset[str],
    blocked_nodes: frozenset[str],
) -> dict[str, Any]:
    """Run deterministic Dijkstra shortest-path search without mutating the graph."""
    if start_node not in graph._nodes:
        return _build_route_failure(
            status="invalid_node",
            reason=f"Start node '{start_node}' does not exist in the road graph.",
            start_node=start_node,
            end_node=end_node,
            blocked_roads=blocked_roads,
            blocked_nodes=blocked_nodes,
        )
    if end_node not in graph._nodes:
        return _build_route_failure(
            status="invalid_node",
            reason=f"Destination node '{end_node}' does not exist in the road graph.",
            start_node=start_node,
            end_node=end_node,
            blocked_roads=blocked_roads,
            blocked_nodes=blocked_nodes,
        )
    if start_node in blocked_nodes:
        return _build_route_failure(
            status="blocked_terminal",
            reason=f"Start intersection '{start_node}' is blocked/flooded.",
            start_node=start_node,
            end_node=end_node,
            blocked_roads=blocked_roads,
            blocked_nodes=blocked_nodes,
        )
    if end_node in blocked_nodes:
        return _build_route_failure(
            status="blocked_terminal",
            reason=f"Destination intersection '{end_node}' is blocked/flooded.",
            start_node=start_node,
            end_node=end_node,
            blocked_roads=blocked_roads,
            blocked_nodes=blocked_nodes,
        )

    if start_node == end_node:
        return {
            "found": True,
            "status": "ok",
            "reason": "Start node equals destination node.",
            "units": "km",
            "is_simulated_demo": True,
            "start_node": start_node,
            "end_node": end_node,
            "node_path": [start_node],
            "road_ids": [],
            "roads": [],
            "total_distance_km": 0.0,
            "hop_count": 0,
            "blocked_roads": sorted(blocked_roads),
            "blocked_nodes": sorted(blocked_nodes),
        }

    # Heap items: (distance_km, hop_count, node_path_tuple, road_steps_tuple, current_node)
    # Full path tuples enforce deterministic tie-breaking across equal distances.
    initial_state = (0.0, 0, (start_node,), (), start_node)
    heap: list[tuple[float, int, tuple[str, ...], tuple[tuple[str, str, str, str, float], ...], str]] = [
        initial_state
    ]
    best_cost: dict[str, tuple[float, int, tuple[str, ...]]] = {
        start_node: (0.0, 0, (start_node,))
    }

    while heap:
        dist_so_far, hops, node_path, road_steps, current = heapq.heappop(heap)
        recorded = best_cost.get(current)
        if recorded is not None and (dist_so_far, hops, node_path) > recorded:
            continue

        if current == end_node:
            roads_detail = [
                {
                    "road_id": step[0],
                    "road_name": step[1],
                    "from_node": step[2],
                    "to_node": step[3],
                    "distance_km": step[4],
                }
                for step in road_steps
            ]
            exact_total = round(math.fsum(step[4] for step in road_steps), 6)
            return {
                "found": True,
                "status": "ok",
                "reason": "Shortest safe route found.",
                "units": "km",
                "is_simulated_demo": True,
                "start_node": start_node,
                "end_node": end_node,
                "node_path": list(node_path),
                "road_ids": [step[0] for step in road_steps],
                "roads": roads_detail,
                "total_distance_km": exact_total,
                "hop_count": len(road_steps),
                "blocked_roads": sorted(blocked_roads),
                "blocked_nodes": sorted(blocked_nodes),
            }

        for neighbor_id, edge in graph.neighbors(current):
            if edge.road_id in blocked_roads:
                continue
            if neighbor_id in blocked_nodes:
                continue

            next_dist = round(dist_so_far + edge.distance_km, 6)
            next_hops = hops + 1
            next_nodes = node_path + (neighbor_id,)
            next_key = (next_dist, next_hops, next_nodes)

            prev_best = best_cost.get(neighbor_id)
            if prev_best is None or next_key < prev_best:
                best_cost[neighbor_id] = next_key
                step = (edge.road_id, edge.road_name, current, neighbor_id, edge.distance_km)
                heapq.heappush(
                    heap,
                    (next_dist, next_hops, next_nodes, road_steps + (step,), neighbor_id),
                )

    return _build_route_failure(
        status="no_route",
        reason=(
            f"No safe route available from '{start_node}' to '{end_node}' "
            "with current blocked roads/intersections."
        ),
        start_node=start_node,
        end_node=end_node,
        blocked_roads=blocked_roads,
        blocked_nodes=blocked_nodes,
    )


def find_shortest_route(
    graph: RoadGraph,
    start_node: str,
    end_node: str,
) -> dict[str, Any]:
    """Find the deterministic Dijkstra shortest route (km) with no blocked roads."""
    return _dijkstra_route(
        graph,
        start_node,
        end_node,
        blocked_roads=frozenset(),
        blocked_nodes=frozenset(),
    )


def find_safe_route(
    graph: RoadGraph,
    start_node: str,
    end_node: str,
    *,
    blocked_roads: Iterable[str] | None = None,
    blocked_nodes: Iterable[str] | None = None,
) -> dict[str, Any]:
    """Find the shortest deterministic route avoiding blocked roads and intersections."""
    return _dijkstra_route(
        graph,
        start_node,
        end_node,
        blocked_roads=_normalize_id_set(blocked_roads),
        blocked_nodes=_normalize_id_set(blocked_nodes),
    )


def _assemble_combined_route(
    graph: RoadGraph,
    root_nodes: list[str],
    root_roads: list[dict[str, Any]],
    spur_route: dict[str, Any],
    *,
    blocked_roads: frozenset[str],
    blocked_nodes: frozenset[str],
) -> dict[str, Any]:
    """Join a fixed prefix root path with a spur Dijkstra route into one full route dict."""
    combined_nodes = root_nodes[:-1] + spur_route["node_path"]
    combined_roads = root_roads + spur_route["roads"]
    total_km = round(math.fsum(step["distance_km"] for step in combined_roads), 6)
    return {
        "found": True,
        "status": "ok",
        "reason": "Safe alternative route found.",
        "units": "km",
        "is_simulated_demo": True,
        "start_node": combined_nodes[0],
        "end_node": combined_nodes[-1],
        "node_path": combined_nodes,
        "road_ids": [step["road_id"] for step in combined_roads],
        "roads": combined_roads,
        "total_distance_km": total_km,
        "hop_count": len(combined_roads),
        "blocked_roads": sorted(blocked_roads),
        "blocked_nodes": sorted(blocked_nodes),
    }


def find_alternative_routes(
    graph: RoadGraph,
    start_node: str,
    end_node: str,
    *,
    blocked_roads: Iterable[str] | None = None,
    blocked_nodes: Iterable[str] | None = None,
    max_routes: int = 3,
) -> dict[str, Any]:
    """Compare the shortest safe route with distinct, distance-ranked alternatives.

    Uses a deterministic Yen-style k-shortest simple-path search over the
    non-mutating flood-aware Dijkstra solver. Never returns duplicate paths or
    invents non-existent alternatives.
    """
    if max_routes < 1:
        raise ValueError("max_routes must be at least 1.")

    blocked_road_set = _normalize_id_set(blocked_roads)
    blocked_node_set = _normalize_id_set(blocked_nodes)

    shortest = _dijkstra_route(
        graph,
        start_node,
        end_node,
        blocked_roads=blocked_road_set,
        blocked_nodes=blocked_node_set,
    )
    if not shortest["found"]:
        return {
            "found": False,
            "status": shortest["status"],
            "reason": shortest["reason"],
            "units": "km",
            "is_simulated_demo": True,
            "start_node": start_node,
            "end_node": end_node,
            "blocked_roads": sorted(blocked_road_set),
            "blocked_nodes": sorted(blocked_node_set),
            "shortest_route": None,
            "alternatives": [],
            "routes": [],
        }

    accepted: list[dict[str, Any]] = [shortest]
    seen_paths: set[tuple[str, ...]] = {tuple(shortest["node_path"])}
    candidate_pool: list[tuple[tuple[float, int, tuple[str, ...]], dict[str, Any]]] = []
    queued_paths: set[tuple[str, ...]] = set(seen_paths)

    if start_node != end_node and max_routes > 1:
        for _ in range(1, max_routes):
            prev = accepted[-1]
            prev_nodes = prev["node_path"]
            prev_roads = prev["roads"]

            for spur_idx in range(len(prev_nodes) - 1):
                spur_node = prev_nodes[spur_idx]
                root_nodes = prev_nodes[: spur_idx + 1]
                root_roads = prev_roads[:spur_idx]

                extra_blocked_edges = set(blocked_road_set)
                for existing in accepted:
                    if (
                        len(existing["node_path"]) > spur_idx + 1
                        and existing["node_path"][: spur_idx + 1] == root_nodes
                    ):
                        extra_blocked_edges.add(existing["road_ids"][spur_idx])

                # Keep routes simple (loopless) by blocking earlier root nodes.
                extra_blocked_nodes = set(blocked_node_set) | set(root_nodes[:-1])

                spur_route = _dijkstra_route(
                    graph,
                    spur_node,
                    end_node,
                    blocked_roads=frozenset(extra_blocked_edges),
                    blocked_nodes=frozenset(extra_blocked_nodes),
                )
                if not spur_route["found"]:
                    continue

                full_route = _assemble_combined_route(
                    graph,
                    root_nodes,
                    root_roads,
                    spur_route,
                    blocked_roads=blocked_road_set,
                    blocked_nodes=blocked_node_set,
                )
                path_key = tuple(full_route["node_path"])
                if path_key in seen_paths or path_key in queued_paths:
                    continue

                queued_paths.add(path_key)
                sort_key = (
                    full_route["total_distance_km"],
                    full_route["hop_count"],
                    path_key,
                )
                heapq.heappush(candidate_pool, (sort_key, full_route))

            next_best: dict[str, Any] | None = None
            while candidate_pool:
                _, candidate = heapq.heappop(candidate_pool)
                cand_key = tuple(candidate["node_path"])
                if cand_key not in seen_paths:
                    next_best = candidate
                    seen_paths.add(cand_key)
                    break

            if next_best is None:
                break
            accepted.append(next_best)

    best_distance = shortest["total_distance_km"]
    ranked_routes: list[dict[str, Any]] = []
    for idx, route in enumerate(accepted, start=1):
        enriched = dict(route)
        enriched["rank"] = idx
        enriched["distance_diff_km"] = round(route["total_distance_km"] - best_distance, 6)
        ranked_routes.append(enriched)

    return {
        "found": True,
        "status": "ok",
        "reason": f"Found {len(ranked_routes)} distinct safe route(s).",
        "units": "km",
        "is_simulated_demo": True,
        "start_node": start_node,
        "end_node": end_node,
        "blocked_roads": sorted(blocked_road_set),
        "blocked_nodes": sorted(blocked_node_set),
        "shortest_route": ranked_routes[0],
        "alternatives": ranked_routes[1:],
        "routes": ranked_routes,
    }
