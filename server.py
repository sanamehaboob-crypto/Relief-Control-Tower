"""Relief Control Tower — FastAPI Backend Foundation.

Serves the existing static frontend (index.html, style.css, script.js) and
exposes deterministic REST API endpoints backed by an in-memory demo state.
Configured to bind 0.0.0.0 and read PORT from the environment for Cloud Run.
"""

from __future__ import annotations

from copy import deepcopy
from datetime import datetime, timezone
import math
import os
from pathlib import Path
import re
from threading import Lock
from typing import Any
from uuid import uuid4

from fastapi import FastAPI, HTTPException, status
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field, field_validator
import uvicorn

from agent_messages import AgentMessage, create_agent_message
from agents import (
    ORCHESTRATOR_AGENT_NAME,
    SPECIALIST_AGENT_NAMES,
    WEATHER_AGENT_NAME,
    OrchestratorAgent,
    coordinate_with_orchestrator,
    create_agents,
)
from response_coordinator import INACTIVE_DISPATCH_STATUSES, HazardResponseCoordinator
from road_network import (
    RoadGraph,
    build_demo_road_network,
    find_alternative_routes,
    find_safe_route,
    find_shortest_route,
)
from weather_service import (
    WeatherService,
    detect_weather_hazards,
    get_weather_with_fallback,
)

ROOT_DIR = Path(__file__).resolve().parent
DATA_LABEL = "SIMULATED DEMO DATA"


def utc_timestamp() -> str:
    """Return a clean ISO-8601 UTC timestamp string."""
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def create_initial_state() -> dict[str, Any]:
    """Build a fresh copy of the baseline simulated demo state."""
    return {
        "data_label": DATA_LABEL,
        "flood_simulation_active": False,
        "last_updated": utc_timestamp(),
        "vehicles": [
            {
                "vehicle_id": "TRUCK_01",
                "vehicle_type": "Heavy Relief Truck",
                "location_name": "Guwahati Sector, Assam",
                "capacity": "5,000 units",
                "capacity_kg": 5000,
                "latitude": 26.1445,
                "longitude": 91.7362,
                "tracking_mode": "SIMULATED GPS",
                "last_updated": "2026-12-10T06:00:00Z",
                "status": "Available",
                "assigned_request_id": None,
                "assigned_dispatch_id": None,
            },
            {
                "vehicle_id": "TRUCK_02",
                "vehicle_type": "Medium Cargo Truck",
                "location_name": "Ara Maintenance Bay, Bihar",
                "capacity": "3,500 units",
                "capacity_kg": 3500,
                "latitude": 25.4,
                "longitude": 83.9,
                "tracking_mode": "SIMULATED GPS",
                "last_updated": "2026-12-10T06:00:00Z",
                "status": "Maintenance",
                "assigned_request_id": None,
                "assigned_dispatch_id": None,
            },
            {
                "vehicle_id": "TRUCK_03",
                "vehicle_type": "Heavy Relief Truck",
                "location_name": "Bhubaneswar Sector, Odisha",
                "capacity": "5,000 units",
                "capacity_kg": 5000,
                "latitude": 20.2961,
                "longitude": 85.8245,
                "tracking_mode": "SIMULATED GPS",
                "last_updated": "2026-12-10T06:00:00Z",
                "status": "Available",
                "assigned_request_id": None,
                "assigned_dispatch_id": None,
            },
            {
                "vehicle_id": "VAN_01",
                "vehicle_type": "Rapid Response Van",
                "location_name": "Chennai Sector, Tamil Nadu",
                "capacity": "1,200 units",
                "capacity_kg": 1200,
                "latitude": 13.0827,
                "longitude": 80.2707,
                "tracking_mode": "SIMULATED GPS",
                "last_updated": "2026-12-10T06:00:00Z",
                "status": "Available",
                "assigned_request_id": None,
                "assigned_dispatch_id": None,
            },
        ],
        "dispatches": [],
        "warehouses": [
            {
                "warehouse_id": "WAREHOUSE_A",
                "warehouse_name": "Nagpur Central Hub",
                "location_name": "Nagpur, Maharashtra",
                "latitude": 21.1458,
                "longitude": 79.0882,
                "stock_summary": "2,400 Water Packs, 1,500 Food Kits, 400 Medical Kits",
                "inventory": {
                    "water_packs": 2400,
                    "food_kits": 1500,
                    "medical_kits": 400,
                },
                "status": "Operational",
            },
            {
                "warehouse_id": "WAREHOUSE_B",
                "warehouse_name": "Delhi North Depot",
                "location_name": "New Delhi, Delhi",
                "latitude": 28.6139,
                "longitude": 77.209,
                "stock_summary": "1,800 Water Packs, 1,200 Blankets, 600 Tarpaulins",
                "inventory": {
                    "water_packs": 1800,
                    "blankets": 1200,
                    "tarpaulins": 600,
                },
                "status": "Operational",
            },
            {
                "warehouse_id": "WAREHOUSE_C",
                "warehouse_name": "Hyderabad South Depot",
                "location_name": "Hyderabad, Telangana",
                "latitude": 17.385,
                "longitude": 78.4867,
                "stock_summary": "3,000 Drinking Water Cans, 950 Food Packs, 300 Medical Kits",
                "inventory": {
                    "drinking_water_cans": 3000,
                    "food_packs": 950,
                    "medical_kits": 300,
                },
                "status": "Operational",
            },
        ],
        "camps": [
            {
                "camp_id": "CAMP_01",
                "location_name": "Jorhat Relief Camp, Assam",
                "latitude": 26.7509,
                "longitude": 94.2037,
                "supplies": "Water and food",
                "priority": "Critical",
            },
            {
                "camp_id": "CAMP_02",
                "location_name": "Darbhanga Relief Camp, Bihar",
                "latitude": 26.1542,
                "longitude": 85.8918,
                "supplies": "Medical kits",
                "priority": "High",
            },
            {
                "camp_id": "CAMP_03",
                "location_name": "Ernakulam Relief Camp, Kerala",
                "latitude": 9.9312,
                "longitude": 76.2673,
                "supplies": "Drinking water",
                "priority": "Normal",
            },
        ],
        "requests": [
            {
                "request_id": "REQ_001",
                "camp_id": "CAMP_01",
                "location_name": "Jorhat Relief Camp, Assam",
                "supply_type": "Water and food",
                "quantity": 600,
                "people_affected": 450,
                "priority": "Critical",
                "status": "Pending",
                "created_at": "2026-12-10T10:30:00Z",
                "is_simulated": True,
            },
            {
                "request_id": "REQ_002",
                "camp_id": "CAMP_02",
                "location_name": "Darbhanga Relief Camp, Bihar",
                "supply_type": "Medical kits",
                "quantity": 200,
                "people_affected": 180,
                "priority": "High",
                "status": "Pending",
                "created_at": "2026-12-10T10:35:00Z",
                "is_simulated": True,
            },
            {
                "request_id": "REQ_003",
                "camp_id": "CAMP_03",
                "location_name": "Ernakulam Relief Camp, Kerala",
                "supply_type": "Drinking water",
                "quantity": 120,
                "people_affected": 90,
                "priority": "Normal",
                "status": "Pending",
                "created_at": "2026-12-10T10:40:00Z",
                "is_simulated": True,
            },
        ],
        "flood_zones": [
            {
                "zone_id": "FLOOD_ZONE_A",
                "name": "Brahmaputra Valley Demo Area, Assam",
                "latitude": 26.55,
                "longitude": 93.1,
                "radius_meters": 75000,
                "severity": "High",
                "water_level_status": "Baseline Demo Watch",
                "active": True,
                "note": "This is a simulated flood zone for demonstration purposes only, not a real flood condition.",
            },
            {
                "zone_id": "FLOOD_ZONE_B",
                "name": "Kosi Basin Demo Area, Bihar",
                "latitude": 25.95,
                "longitude": 86.2,
                "radius_meters": 70000,
                "severity": "Moderate",
                "water_level_status": "Baseline Demo Watch",
                "active": True,
                "note": "This is a simulated flood zone for demonstration purposes only, not a real flood condition.",
            },
        ],
        "activity_log": [
            {
                "event_id": "EVT_001",
                "agent": "Weather Agent",
                "actor_type": "Automated Agent",
                "event_type": "Weather",
                "action": "Weather Monitoring Initialized",
                "message": "Simulated weather & hazard monitoring initialized for demo flood zones. (SIMULATED DEMO DATA)",
                "request_id": None,
                "vehicle_id": None,
                "dispatch_id": None,
                "warehouse_id": None,
                "status": "Success",
                "timestamp": "2026-12-10T10:25:00Z",
                "is_simulated": True,
            },
            {
                "event_id": "EVT_002",
                "agent": "Inventory Agent",
                "actor_type": "Automated Agent",
                "event_type": "Inventory",
                "action": "Sample Inventory Checked",
                "message": "Sample warehouse inventory verified across 3 regional hubs. (SIMULATED DEMO DATA)",
                "request_id": None,
                "vehicle_id": None,
                "dispatch_id": None,
                "warehouse_id": None,
                "status": "Success",
                "timestamp": "2026-12-10T10:26:00Z",
                "is_simulated": True,
            },
            {
                "event_id": "EVT_003",
                "agent": "Fleet Agent",
                "actor_type": "Automated Agent",
                "event_type": "Dispatch",
                "action": "Sample Fleet Registered",
                "message": "Four simulated relief vehicles registered (TRUCK_01, TRUCK_02, TRUCK_03, VAN_01). (SIMULATED DEMO DATA)",
                "request_id": None,
                "vehicle_id": None,
                "dispatch_id": None,
                "warehouse_id": None,
                "status": "Success",
                "timestamp": "2026-12-10T10:27:00Z",
                "is_simulated": True,
            },
            {
                "event_id": "EVT_004",
                "agent": "Orchestrator Agent",
                "actor_type": "Automated Agent",
                "event_type": "System",
                "action": "Emergency Monitoring Initialized",
                "message": "Relief Control Tower demo audit monitoring initialized. (SIMULATED DEMO DATA)",
                "request_id": None,
                "vehicle_id": None,
                "dispatch_id": None,
                "warehouse_id": None,
                "status": "Success",
                "timestamp": "2026-12-10T10:28:00Z",
                "is_simulated": True,
            },
        ],
        "inventory_items": [
            {
                "item_id": "INV_001",
                "warehouse_id": "WAREHOUSE_A",
                "warehouse_name": "Nagpur Central Hub",
                "item_name": "Water Packs",
                "quantity": 2400,
                "unit": "packs",
                "low_stock_threshold": 500,
                "status": "In Stock",
                "last_updated": "2026-12-10T10:26:00Z",
            },
            {
                "item_id": "INV_002",
                "warehouse_id": "WAREHOUSE_A",
                "warehouse_name": "Nagpur Central Hub",
                "item_name": "Food Kits",
                "quantity": 1500,
                "unit": "kits",
                "low_stock_threshold": 400,
                "status": "In Stock",
                "last_updated": "2026-12-10T10:26:00Z",
            },
            {
                "item_id": "INV_003",
                "warehouse_id": "WAREHOUSE_A",
                "warehouse_name": "Nagpur Central Hub",
                "item_name": "Medical Kits",
                "quantity": 400,
                "unit": "kits",
                "low_stock_threshold": 450,
                "status": "Low Stock",
                "last_updated": "2026-12-10T10:26:00Z",
            },
            {
                "item_id": "INV_004",
                "warehouse_id": "WAREHOUSE_B",
                "warehouse_name": "Delhi North Depot",
                "item_name": "Water Packs",
                "quantity": 1800,
                "unit": "packs",
                "low_stock_threshold": 500,
                "status": "In Stock",
                "last_updated": "2026-12-10T10:26:00Z",
            },
            {
                "item_id": "INV_005",
                "warehouse_id": "WAREHOUSE_B",
                "warehouse_name": "Delhi North Depot",
                "item_name": "Blankets",
                "quantity": 1200,
                "unit": "units",
                "low_stock_threshold": 300,
                "status": "In Stock",
                "last_updated": "2026-12-10T10:26:00Z",
            },
            {
                "item_id": "INV_006",
                "warehouse_id": "WAREHOUSE_B",
                "warehouse_name": "Delhi North Depot",
                "item_name": "Tarpaulins",
                "quantity": 600,
                "unit": "units",
                "low_stock_threshold": 650,
                "status": "Low Stock",
                "last_updated": "2026-12-10T10:26:00Z",
            },
            {
                "item_id": "INV_007",
                "warehouse_id": "WAREHOUSE_C",
                "warehouse_name": "Hyderabad South Depot",
                "item_name": "Drinking Water Cans",
                "quantity": 3000,
                "unit": "cans",
                "low_stock_threshold": 600,
                "status": "In Stock",
                "last_updated": "2026-12-10T10:26:00Z",
            },
            {
                "item_id": "INV_008",
                "warehouse_id": "WAREHOUSE_C",
                "warehouse_name": "Hyderabad South Depot",
                "item_name": "Food Packs",
                "quantity": 950,
                "unit": "packs",
                "low_stock_threshold": 300,
                "status": "In Stock",
                "last_updated": "2026-12-10T10:26:00Z",
            },
            {
                "item_id": "INV_009",
                "warehouse_id": "WAREHOUSE_C",
                "warehouse_name": "Hyderabad South Depot",
                "item_name": "Medical Kits",
                "quantity": 300,
                "unit": "kits",
                "low_stock_threshold": 200,
                "status": "In Stock",
                "last_updated": "2026-12-10T10:26:00Z",
            },
        ],
        "agent_messages": [],
        "weather_state": {
            "source": "unavailable",
            "provider": "Open-Meteo",
            "live_weather_connected": False,
            "is_simulated": False,
            "data_available": False,
            "retrieved_at": None,
            "current": None,
            "hourly": [],
            "hazards": [],
            "error": "Live weather check has not been run yet.",
            "fallback_reason": None,
        },
        "road_closures": {
            "blocked_roads": [],
            "blocked_nodes": [],
        },
        "approval_proposals": [],
        "coordination_reports": [],
    }


def compute_stock_status(quantity: int, threshold: int) -> str:
    """Compute stock status deterministically from quantity and low-stock threshold."""
    if quantity <= 0:
        return "Out of Stock"
    if quantity <= threshold:
        return "Low Stock"
    return "In Stock"


def sync_warehouse_aggregates(state: dict[str, Any]) -> None:
    """Recompute warehouse item counts, totals, low-stock counts, and stock summaries."""
    items = state.get("inventory_items", [])
    for item in items:
        item["status"] = compute_stock_status(item["quantity"], item["low_stock_threshold"])

    for warehouse in state.get("warehouses", []):
        wh_items = [item for item in items if item["warehouse_id"] == warehouse["warehouse_id"]]
        warehouse["item_count"] = len(wh_items)
        warehouse["total_units"] = sum(item["quantity"] for item in wh_items)
        warehouse["low_stock_count"] = sum(
            1 for item in wh_items if item["status"] in {"Low Stock", "Out of Stock"}
        )
        warehouse["inventory"] = {
            re.sub(r"[^a-z0-9]+", "_", item["item_name"].lower()).strip("_"): item["quantity"]
            for item in wh_items
        }
        warehouse["stock_summary"] = (
            ", ".join(f"{item['quantity']:,} {item['item_name']}" for item in wh_items)
            if wh_items
            else "No items recorded"
        )


def build_inventory_summary(state: dict[str, Any]) -> dict[str, int]:
    """Calculate the four Inventory Management KPI card figures from backend inventory."""
    items = state.get("inventory_items", [])
    return {
        "total_warehouses": len(state.get("warehouses", [])),
        "total_supply_items": len(items),
        "total_available_units": sum(item["quantity"] for item in items),
        "low_stock_alerts": sum(
            1 for item in items if item["status"] in {"Low Stock", "Out of Stock"}
        ),
    }


def _match_supply_items(supply_phrase: str, inventory_items: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Find inventory items matching a single supply phrase without modifying stock."""
    cleaned = supply_phrase.strip().lower()
    if not cleaned:
        return []

    stop_words = {
        "and", "or", "for", "of", "the",
        "emergency", "relief", "supply", "supplies", "drinking",
        "kit", "kits", "pack", "packs", "can", "cans", "unit", "units", "box", "boxes",
    }
    tokens = [tok for tok in re.findall(r"[a-z0-9]+", cleaned) if tok not in stop_words and len(tok) > 1]
    if not tokens:
        tokens = re.findall(r"[a-z0-9]+", cleaned)

    # Stem simple plurals so "lantern" matches "lanterns"
    stems = {tok[:-1] if len(tok) > 3 and tok.endswith("s") else tok for tok in tokens}

    matches: list[dict[str, Any]] = []
    for item in inventory_items:
        item_lower = item["item_name"].lower()
        item_words = {w for w in re.findall(r"[a-z0-9]+", item_lower) if w not in stop_words}
        item_stems = {w[:-1] if len(w) > 3 and w.endswith("s") else w for w in item_words}

        if cleaned in item_lower or item_lower in cleaned or bool(stems & item_stems):
            matches.append(item)

    return matches


def evaluate_request_availability(
    supply_type: str,
    requested_quantity: int,
    inventory_items: list[dict[str, Any]],
) -> dict[str, Any]:
    """Check whether requested supplies are Available, Partially Available, Insufficient Stock, or Not Found.

    Strictly read-only: never deducts or reserves inventory.
    """
    parts = [part.strip() for part in re.split(r"\s*(?:,|&|\band\b)\s*", supply_type, flags=re.IGNORECASE) if part.strip()]
    if not parts:
        parts = [supply_type]

    part_totals: list[int] = []
    matched_warehouses: set[str] = set()
    any_match_found = False

    for part in parts:
        part_matches = _match_supply_items(part, inventory_items)
        if not part_matches:
            part_totals.append(0)
        else:
            any_match_found = True
            part_totals.append(sum(item["quantity"] for item in part_matches))
            for item in part_matches:
                if item["quantity"] > 0:
                    matched_warehouses.add(item["warehouse_id"])

    if not any_match_found:
        return {
            "status": "Not Found",
            "available_quantity": 0,
            "matching_warehouses": [],
        }

    # For multi-item requests (e.g. "Water and food"), bottleneck item determines fulfillable quantity.
    available_qty = min(part_totals) if len(part_totals) > 1 else part_totals[0]

    if available_qty <= 0 or available_qty < requested_quantity * 0.25:
        availability_status = "Insufficient Stock"
    elif available_qty < requested_quantity:
        availability_status = "Partially Available"
    else:
        availability_status = "Available"

    return {
        "status": availability_status,
        "available_quantity": available_qty,
        "matching_warehouses": sorted(matched_warehouses),
    }


def attach_request_availability(
    requests_list: list[dict[str, Any]],
    inventory_items: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Return deep-copied requests enriched with read-only inventory availability details."""
    enriched: list[dict[str, Any]] = []
    for req in requests_list:
        req_copy = deepcopy(req)
        req_copy["availability"] = evaluate_request_availability(
            req_copy.get("supply_type", ""),
            int(req_copy.get("quantity", 0)),
            inventory_items,
        )
        enriched.append(req_copy)
    return enriched


VALID_DISPATCH_TRANSITIONS: dict[str, set[str]] = {
    "Pending": {"Dispatched"},
    "Dispatched": {"In Transit"},
    "In Transit": {"Delivered"},
    "Delivered": set(),
}

ALLOWED_DISPATCH_STATUSES = {"Pending", "Dispatched", "In Transit", "Delivered"}


def append_activity_event(
    state: dict[str, Any],
    agent: str,
    message: str,
    timestamp: str | None = None,
    *,
    action: str = "System Event",
    event_type: str = "System",
    actor_type: str = "Automated Agent",
    status_label: str = "Success",
    request_id: str | None = None,
    vehicle_id: str | None = None,
    dispatch_id: str | None = None,
    warehouse_id: str | None = None,
) -> dict[str, Any]:
    """Append a structured, non-duplicated simulated audit event to state['activity_log']."""
    event_number = len(state["activity_log"]) + 1
    entry = {
        "event_id": f"EVT_{event_number:03d}",
        "agent": agent,
        "actor_type": actor_type,
        "event_type": event_type,
        "action": action,
        "message": message,
        "request_id": request_id,
        "vehicle_id": vehicle_id,
        "dispatch_id": dispatch_id,
        "warehouse_id": warehouse_id,
        "status": status_label,
        "timestamp": timestamp or utc_timestamp(),
        "is_simulated": True,
    }
    state["activity_log"].append(entry)
    return entry


def build_activity_summary(events: list[dict[str, Any]]) -> dict[str, int]:
    """Compute counts of Success, Warning, and Failed audit trail events."""
    return {
        "total": len(events),
        "success": sum(1 for e in events if e.get("status") == "Success"),
        "warning": sum(1 for e in events if e.get("status") == "Warning"),
        "failed": sum(1 for e in events if e.get("status") == "Failed"),
    }


def build_agent_compatible_snapshot(state: dict[str, Any] | None = None) -> dict[str, Any]:
    """Convert application state into a non-mutating snapshot compatible with specialist agents.

    If ``state`` is omitted, acquires ``state_lock`` once to copy ``app_state``.
    Pass ``state`` explicitly when calling from inside an already-locked section
    to avoid nested locking.
    """
    if state is None:
        with state_lock:
            source = deepcopy(app_state)
    else:
        source = deepcopy(state)

    adapted_vehicles: list[dict[str, Any]] = []
    for vehicle in source.get("vehicles", []):
        v_copy = deepcopy(vehicle)
        if "capacity" in v_copy:
            v_copy["capacity_display"] = v_copy["capacity"]
        numeric_cap = int(v_copy.get("capacity_kg", 0) or 0)
        v_copy["id"] = v_copy.get("vehicle_id")
        v_copy["capacity"] = numeric_cap
        adapted_vehicles.append(v_copy)

    adapted_inventory: list[dict[str, Any]] = []
    for item in source.get("inventory_items", []):
        item_copy = deepcopy(item)
        item_copy["item"] = item_copy.get("item_name")
        adapted_inventory.append(item_copy)

    weather_state = deepcopy(source.get("weather_state", {}))
    snapshot: dict[str, Any] = {
        "data_label": source.get("data_label", DATA_LABEL),
        "last_updated": source.get("last_updated"),
        "flood_simulation_active": bool(source.get("flood_simulation_active", False)),
        "vehicles": adapted_vehicles,
        "warehouses": deepcopy(source.get("warehouses", [])),
        "camps": deepcopy(source.get("camps", [])),
        "requests": deepcopy(source.get("requests", [])),
        "dispatches": deepcopy(source.get("dispatches", [])),
        "routes": deepcopy(source.get("dispatches", [])),
        "flood_zones": deepcopy(source.get("flood_zones", [])),
        "inventory": adapted_inventory,
        "inventory_items": deepcopy(adapted_inventory),
        "road_closures": deepcopy(source.get("road_closures", {"blocked_roads": [], "blocked_nodes": []})),
        "weather_state": weather_state,
        "weather_provider_connected": bool(weather_state.get("live_weather_connected", False)),
    }
    if weather_state.get("data_available"):
        snapshot["weather"] = deepcopy(weather_state)
    return snapshot


def _append_agent_message_unlocked(target_state: dict[str, Any], message: AgentMessage) -> dict[str, Any]:
    """Serialize and append a validated AgentMessage without acquiring state_lock."""
    serialized = message.model_dump(mode="json")
    target_state.setdefault("agent_messages", []).append(serialized)
    return deepcopy(serialized)


def store_agent_message(
    message: AgentMessage,
    *,
    state: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Append a validated ``AgentMessage`` to ``agent_messages`` in JSON-serializable form.

    Acquires ``state_lock`` only when mutating global ``app_state`` (``state is None``),
    preventing nested locks when called with an explicit locked state dict.
    """
    if not isinstance(message, AgentMessage):
        raise TypeError("message must be a validated AgentMessage instance.")

    if state is None:
        with state_lock:
            return _append_agent_message_unlocked(app_state, message)
    return _append_agent_message_unlocked(state, message)


def record_agent_message(
    from_agent: str,
    to_agent: str,
    event: str,
    payload: dict[str, Any] | None = None,
    *,
    message_type: str = "event",
    status_label: str = "ok",
    correlation_id: str | None = None,
    message_id: str | None = None,
    timestamp: str | None = None,
    state: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Create a validated ``AgentMessage`` via ``create_agent_message`` and store it."""
    msg = create_agent_message(
        from_agent=from_agent,
        to_agent=to_agent,
        event=event,
        payload=payload,
        message_type=message_type,
        status=status_label,
        correlation_id=correlation_id,
        message_id=message_id,
        timestamp=timestamp,
    )
    return store_agent_message(msg, state=state)


def query_activity_events(
    events: list[dict[str, Any]],
    agent: str | None = None,
    event_type: str | None = None,
    status_filter: str | None = None,
    search: str | None = None,
) -> list[dict[str, Any]]:
    """Filter activity events and sort newest first using ISO 8601 timestamp + insertion order."""
    indexed = list(enumerate(events))
    # Sort newest first: primary key timestamp string (ISO-8601), secondary key insertion index
    ordered = [
        deepcopy(item)
        for _, item in sorted(indexed, key=lambda pair: (pair[1].get("timestamp", ""), pair[0]), reverse=True)
    ]

    agent_clean = agent.strip().lower() if agent else ""
    type_clean = event_type.strip().lower() if event_type else ""
    status_clean = status_filter.strip().lower() if status_filter else ""
    search_clean = search.strip().lower() if search else ""

    filtered: list[dict[str, Any]] = []
    for ev in ordered:
        if agent_clean and agent_clean != "all" and str(ev.get("agent", "")).lower() != agent_clean:
            continue
        if type_clean and type_clean != "all" and str(ev.get("event_type", "")).lower() != type_clean:
            continue
        if status_clean and status_clean != "all" and str(ev.get("status", "")).lower() != status_clean:
            continue
        if search_clean:
            haystack = " ".join(
                str(ev.get(k) or "")
                for k in ("action", "agent", "actor_type", "event_type", "message", "request_id", "vehicle_id", "dispatch_id", "warehouse_id")
            ).lower()
            if search_clean not in haystack:
                continue
        filtered.append(ev)

    return filtered


def build_fleet_summary(state: dict[str, Any]) -> dict[str, int]:
    """Calculate Fleet & Dispatch KPI counts from backend vehicles and dispatches."""
    vehicles = state.get("vehicles", [])
    dispatches = state.get("dispatches", [])
    return {
        "total_vehicles": len(vehicles),
        "available_vehicles": sum(1 for v in vehicles if v["status"] == "Available"),
        "vehicles_on_delivery": sum(
            1 for v in vehicles if v["status"] in {"Assigned", "Loading", "In Transit"}
        ),
        "completed_deliveries": sum(1 for d in dispatches if d["status"] == "Delivered"),
    }


def _haversine_km(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    """Great-circle distance between two coordinates in kilometers."""
    r = 6371.0
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lng2 - lng1)
    a = math.sin(dphi / 2.0) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2.0) ** 2
    return r * 2.0 * math.atan2(math.sqrt(a), math.sqrt(max(0.0, 1.0 - a)))


def _point_to_segment_distance_km(
    p_lat: float,
    p_lng: float,
    a_lat: float,
    a_lng: float,
    b_lat: float,
    b_lng: float,
) -> float:
    """Approximate planar distance in km from point P to segment A->B using local equirectangular projection."""
    ref_lat = math.radians((a_lat + b_lat + p_lat) / 3.0)
    kx = 111.32 * math.cos(ref_lat)
    ky = 110.57
    ax, ay = a_lng * kx, a_lat * ky
    bx, by = b_lng * kx, b_lat * ky
    px, py = p_lng * kx, p_lat * ky

    dx, dy = bx - ax, by - ay
    seg_len_sq = dx * dx + dy * dy
    if seg_len_sq <= 1e-9:
        return math.hypot(px - ax, py - ay)
    t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / seg_len_sq))
    proj_x = ax + t * dx
    proj_y = ay + t * dy
    return math.hypot(px - proj_x, py - proj_y)


def _segment_hits_flood_zones(
    p1: tuple[float, float],
    p2: tuple[float, float],
    flood_zones: list[dict[str, Any]],
) -> list[str]:
    """Return IDs of active flood zones intersected by line segment p1->p2 (with a safety buffer)."""
    hits: list[str] = []
    for zone in flood_zones:
        if not zone.get("active", True):
            continue
        radius_km = (float(zone.get("radius_meters", 70000)) / 1000.0) + 15.0
        dist_km = _point_to_segment_distance_km(
            float(zone["latitude"]),
            float(zone["longitude"]),
            p1[0],
            p1[1],
            p2[0],
            p2[1],
        )
        if dist_km <= radius_km:
            hits.append(zone["zone_id"])
    return hits


def _interpolate_polyline(waypoints: list[tuple[float, float]], num_points: int = 6) -> list[list[float]]:
    """Sample deterministic evenly spaced [lat, lng] coordinates along a waypoint path."""
    if len(waypoints) < 2 or num_points < 2:
        return [[round(waypoints[0][0], 4), round(waypoints[0][1], 4)]]

    cum_dists = [0.0]
    for i in range(1, len(waypoints)):
        cum_dists.append(
            cum_dists[-1] + _haversine_km(waypoints[i - 1][0], waypoints[i - 1][1], waypoints[i][0], waypoints[i][1])
        )
    total_len = cum_dists[-1]
    if total_len <= 1e-6:
        return [[round(waypoints[0][0], 4), round(waypoints[0][1], 4)]] * num_points

    sampled: list[list[float]] = []
    for step in range(num_points):
        target_d = (step / (num_points - 1)) * total_len
        seg_idx = 0
        while seg_idx < len(cum_dists) - 2 and cum_dists[seg_idx + 1] < target_d:
            seg_idx += 1
        d0, d1 = cum_dists[seg_idx], cum_dists[seg_idx + 1]
        ratio = 0.0 if (d1 - d0) <= 1e-6 else max(0.0, min(1.0, (target_d - d0) / (d1 - d0)))
        lat = waypoints[seg_idx][0] + ratio * (waypoints[seg_idx + 1][0] - waypoints[seg_idx][0])
        lng = waypoints[seg_idx][1] + ratio * (waypoints[seg_idx + 1][1] - waypoints[seg_idx][1])
        sampled.append([round(lat, 4), round(lng, 4)])
    return sampled


def resolve_camp_coordinates(req: dict[str, Any], camps: list[dict[str, Any]]) -> tuple[float, float]:
    """Resolve destination latitude/longitude in India for a relief request."""
    camp_id = str(req.get("camp_id", "")).strip().lower()
    for camp in camps:
        if camp["camp_id"].lower() == camp_id:
            return (float(camp["latitude"]), float(camp["longitude"]))

    loc_text = f"{req.get('camp_id', '')} {req.get('location_name', '')}".lower()
    city_fallbacks = {
        "patna": (25.5941, 85.1376),
        "guwahati": (26.1445, 91.7362),
        "jorhat": (26.7509, 94.2037),
        "darbhanga": (26.1542, 85.8918),
        "ernakulam": (9.9312, 76.2673),
        "kochi": (9.9312, 76.2673),
        "chennai": (13.0827, 80.2707),
        "kolkata": (22.5726, 88.3639),
        "mumbai": (19.0760, 72.8777),
        "delhi": (28.6139, 77.2090),
    }
    for name, coords in city_fallbacks.items():
        if name in loc_text:
            return coords
    return (23.2599, 77.4126)


def calculate_safe_route(
    origin: tuple[float, float],
    destination: tuple[float, float],
    flood_zones: list[dict[str, Any]],
) -> dict[str, Any]:
    """Routing Agent: compute a deterministic route that avoids flood zones when feasible."""
    direct_hits = _segment_hits_flood_zones(origin, destination, flood_zones)
    chosen_waypoints: list[tuple[float, float]] = [origin, destination]
    flood_avoidance_applied = False
    avoided_zones: list[str] = []

    if direct_hits:
        blocking = [z for z in flood_zones if z["zone_id"] in set(direct_hits)]
        dlat = destination[0] - origin[0]
        dlng = destination[1] - origin[1]
        vec_len = math.hypot(dlat, dlng) or 1.0
        # Two perpendicular unit vectors around corridor
        perp_options = [(-dlng / vec_len, dlat / vec_len), (dlng / vec_len, -dlat / vec_len)]

        # Center around blocking zones and test North/South bypasses
        avg_lat = sum(float(z["latitude"]) for z in blocking) / len(blocking)
        avg_lng = sum(float(z["longitude"]) for z in blocking) / len(blocking)
        max_radius_deg = max((float(z.get("radius_meters", 70000)) / 111000.0) for z in blocking)

        candidates: list[tuple[int, int, float, list[tuple[float, float]], list[str]]] = []
        for sign_lat, sign_lng in perp_options:
            for mult in (1.35, 1.85, 2.4):
                offset_deg = max_radius_deg * mult + 0.35
                bypass_pt = (
                    round(avg_lat + sign_lat * offset_deg, 4),
                    round(avg_lng + sign_lng * offset_deg, 4),
                )
                path = [origin, bypass_pt, destination]
                seg1_hits = _segment_hits_flood_zones(origin, bypass_pt, flood_zones)
                seg2_hits = _segment_hits_flood_zones(bypass_pt, destination, flood_zones)
                total_hits = len(set(seg1_hits + seg2_hits))
                dist = (
                    _haversine_km(origin[0], origin[1], bypass_pt[0], bypass_pt[1])
                    + _haversine_km(bypass_pt[0], bypass_pt[1], destination[0], destination[1])
                )
                candidates.append(
                    (
                        total_hits,
                        len(seg1_hits),
                        dist,
                        path,
                        sorted(set(direct_hits) - set(seg1_hits + seg2_hits)),
                    )
                )

        # Pick route with fewest total intersections, then fewest approach-leg hits, then shortest distance
        candidates.sort(key=lambda c: (c[0], c[1], c[2]))
        best = candidates[0]
        # Accept detour when it reduces total hazard intersections or keeps approach leg flood-free
        if best[0] < len(set(direct_hits)) or best[1] == 0:
            chosen_waypoints = best[3]
            flood_avoidance_applied = True
            avoided_zones = best[4] if best[4] else sorted(set(direct_hits))

    total_distance = 0.0
    for i in range(1, len(chosen_waypoints)):
        total_distance += _haversine_km(
            chosen_waypoints[i - 1][0],
            chosen_waypoints[i - 1][1],
            chosen_waypoints[i][0],
            chosen_waypoints[i][1],
        )

    sampled_points = _interpolate_polyline(chosen_waypoints, num_points=6)
    return {
        "route_points": sampled_points,
        "distance_km": round(total_distance, 1),
        "flood_avoidance_applied": flood_avoidance_applied,
        "avoided_zones": avoided_zones,
        "route_summary": (
            f"Flood-avoidance bypass ({', '.join(avoided_zones)})"
            if flood_avoidance_applied and avoided_zones
            else "Direct relief corridor (no flood zone intersection)"
        ),
    }


def plan_warehouse_allocation(
    supply_type: str,
    dispatch_quantity: int,
    warehouse_id: str,
    inventory_items: list[dict[str, Any]],
) -> tuple[bool, str | None, list[dict[str, Any]]]:
    """Inventory Agent: validate stock sufficiency at selected warehouse WITHOUT mutating stock."""
    parts = [part.strip() for part in re.split(r"\s*(?:,|&|\band\b)\s*", supply_type, flags=re.IGNORECASE) if part.strip()]
    if not parts:
        parts = [supply_type.strip()]

    wh_items = [item for item in inventory_items if item["warehouse_id"] == warehouse_id]
    planned_deductions: dict[str, int] = {}
    allocation_plan: list[dict[str, Any]] = []

    for part in parts:
        matches = _match_supply_items(part, wh_items)
        if not matches:
            return (
                False,
                f"Warehouse {warehouse_id} does not stock supplies matching '{part}' (needed for '{supply_type}').",
                [],
            )

        # Pick item with greatest available balance (preferring unallocated items when tied)
        matches_sorted = sorted(
            matches,
            key=lambda it: (it["quantity"] - planned_deductions.get(it["item_id"], 0)),
            reverse=True,
        )
        chosen = matches_sorted[0]
        already_planned = planned_deductions.get(chosen["item_id"], 0)
        remaining = chosen["quantity"] - already_planned
        if remaining < dispatch_quantity:
            return (
                False,
                (
                    f"Insufficient stock at {warehouse_id} for '{chosen['item_name']}' "
                    f"(available: {remaining} {chosen['unit']}, requested dispatch: {dispatch_quantity})."
                ),
                [],
            )
        planned_deductions[chosen["item_id"]] = already_planned + dispatch_quantity
        allocation_plan.append(
            {
                "item_id": chosen["item_id"],
                "item_name": chosen["item_name"],
                "unit": chosen["unit"],
                "deduct_quantity": dispatch_quantity,
            }
        )

    return True, None, allocation_plan


def compute_summary(state: dict[str, Any]) -> dict[str, int]:
    """Compute summary counts dynamically from the unified application state."""
    fleet_summary = build_fleet_summary(state)
    active_hazards = sum(
        1 for zone in state["flood_zones"] if zone.get("active", True)
    )
    inv_summary = build_inventory_summary(state)
    return {
        "relief_requests": len(state["requests"]),
        "available_vehicles": fleet_summary["available_vehicles"],
        "total_vehicles": fleet_summary["total_vehicles"],
        "vehicles_on_delivery": fleet_summary["vehicles_on_delivery"],
        "completed_deliveries": fleet_summary["completed_deliveries"],
        "warehouses": len(state["warehouses"]),
        "camps": len(state["camps"]),
        "active_hazards": active_hazards,
        "total_supply_items": inv_summary["total_supply_items"],
        "total_available_units": inv_summary["total_available_units"],
        "low_stock_alerts": inv_summary["low_stock_alerts"],
    }


def determine_request_priority(
    supply_type: str,
    quantity: int,
    people_affected: int,
    medical_emergency: bool,
    flood_impacted: bool,
) -> str:
    """Assign an initial priority using simple deterministic rules."""
    supply_lower = supply_type.lower()
    has_medical_keyword = any(
        keyword in supply_lower for keyword in ("medical", "medicine", "insulin", "oxygen", "first aid")
    )
    has_essential_keyword = any(
        keyword in supply_lower for keyword in ("water", "food", "ration")
    )

    if (
        medical_emergency
        or flood_impacted
        or quantity >= 500
        or people_affected >= 300
        or (has_medical_keyword and quantity >= 100)
    ):
        return "Critical"

    if quantity >= 150 or people_affected >= 100 or has_medical_keyword or has_essential_keyword:
        return "High"

    return "Normal"


class ReliefRequestCreate(BaseModel):
    """Validation schema for incoming relief supply requests."""

    camp_id: str = Field(..., min_length=1, max_length=64)
    supply_type: str = Field(..., min_length=1, max_length=120)
    quantity: int = Field(..., gt=0, le=100000)
    priority: str | None = Field(default=None, max_length=20)
    location_name: str | None = Field(default=None, max_length=160)
    people_affected: int = Field(default=50, ge=1, le=500000)
    medical_emergency: bool = False
    flood_impacted: bool = False

    @field_validator("camp_id", "supply_type")
    @classmethod
    def reject_blank_strings(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Field must not be blank.")
        return cleaned

    @field_validator("priority")
    @classmethod
    def validate_optional_priority(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip().capitalize()
        if not cleaned or cleaned == "Auto":
            return None
        if cleaned not in {"Critical", "High", "Normal"}:
            raise ValueError("Priority must be Critical, High, Normal, or Auto.")
        return cleaned

    @field_validator("location_name")
    @classmethod
    def clean_optional_location(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None


class InventoryRestockCreate(BaseModel):
    """Validation schema for restocking warehouse supplies."""

    warehouse_id: str = Field(..., min_length=1, max_length=64)
    item_name: str = Field(..., min_length=1, max_length=120)
    quantity: int = Field(..., gt=0, le=1000000)
    unit: str = Field(..., min_length=1, max_length=40)
    low_stock_threshold: int = Field(default=200, ge=0, le=100000)

    @field_validator("warehouse_id", "item_name", "unit")
    @classmethod
    def reject_blank_values(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Field must not be blank.")
        return cleaned


class DispatchCreate(BaseModel):
    """Validation schema for atomic relief dispatch creation."""

    request_id: str = Field(..., min_length=1, max_length=64)
    warehouse_id: str = Field(..., min_length=1, max_length=64)
    vehicle_id: str = Field(..., min_length=1, max_length=64)
    quantity: int = Field(..., gt=0, le=100000)
    start_node: str | None = Field(default=None, max_length=64)
    end_node: str | None = Field(default=None, max_length=64)

    @field_validator("request_id", "warehouse_id", "vehicle_id")
    @classmethod
    def reject_blank_ids(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Field must not be blank.")
        return cleaned

    @field_validator("start_node", "end_node")
    @classmethod
    def clean_optional_node(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned if cleaned else None


class DispatchStatusUpdate(BaseModel):
    """Validation schema for transitioning dispatch delivery status."""

    status: str = Field(..., min_length=1, max_length=40)

    @field_validator("status")
    @classmethod
    def validate_status(cls, value: str) -> str:
        cleaned = value.strip()
        if cleaned not in ALLOWED_DISPATCH_STATUSES:
            raise ValueError("Status must be one of Pending, Dispatched, In Transit, or Delivered.")
        return cleaned


class WeatherCheckRequest(BaseModel):
    """Optional parameters for checking live/fallback Open-Meteo weather."""

    lat: float | None = Field(default=None, ge=-90.0, le=90.0)
    lng: float | None = Field(default=None, ge=-180.0, le=180.0)
    sector_id: str | None = Field(default=None, max_length=64)
    enable_fallback: bool = True


class SafeRouteRequest(BaseModel):
    """Request schema for local demonstration road-network route calculation."""

    start_node: str = Field(..., min_length=1, max_length=64)
    end_node: str = Field(..., min_length=1, max_length=64)
    blocked_roads: list[str] | None = None
    blocked_nodes: list[str] | None = None
    include_state_closures: bool = True
    max_alternatives: int = Field(default=3, ge=1, le=5)

    @field_validator("start_node", "end_node")
    @classmethod
    def reject_blank_nodes(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Node ID must not be blank.")
        return cleaned


class HazardEvaluateRequest(BaseModel):
    """Input schema for hazard updates affecting active road-network dispatches."""

    hazard_id: str | None = Field(default=None, max_length=64)
    blocked_roads: list[str] = Field(default_factory=list)
    blocked_nodes: list[str] = Field(default_factory=list)
    reason: str | None = Field(default=None, max_length=240)
    correlation_id: str | None = Field(default=None, max_length=64)


class ProposalDecisionRequest(BaseModel):
    """Optional human operator reason when approving, rejecting, or acknowledging a proposal."""

    reason: str | None = Field(default=None, max_length=240)


app = FastAPI(
    title="Relief Control Tower API",
    description="Lightweight backend foundation for Relief Control Tower (SIMULATED DEMO DATA).",
    version="0.1.0",
)

state_lock = Lock()
app_state: dict[str, Any] = create_initial_state()
sync_warehouse_aggregates(app_state)
agent_registry = create_agents()
weather_service = WeatherService(
    timeout_seconds=3.0,
    cache_ttl_seconds=300.0,
    enable_fallback=True,
)
demo_road_graph: RoadGraph = build_demo_road_network()
hazard_coordinator = HazardResponseCoordinator(road_graph=demo_road_graph)


def _serialize_agent_output(raw_result: dict[str, Any]) -> tuple[dict[str, Any], list[AgentMessage]]:
    """Convert an agent result dictionary into JSON-safe fields and validated AgentMessage objects."""
    serialized = deepcopy({k: v for k, v in raw_result.items() if k != "messages"})
    raw_messages = raw_result.get("messages", [])
    valid_messages: list[AgentMessage] = [
        msg for msg in raw_messages if isinstance(msg, AgentMessage)
    ]
    serialized["messages"] = [msg.model_dump(mode="json") for msg in valid_messages]
    return serialized, valid_messages


def run_agent_coordination() -> dict[str, Any]:
    """Run all five specialist agents and pass their messages to OrchestratorAgent (advisory only)."""
    snapshot = build_agent_compatible_snapshot()
    correlation_id = f"CORR_{uuid4().hex[:12].upper()}"
    timestamp = utc_timestamp()

    specialist_results: dict[str, Any] = {}
    specialist_messages: list[AgentMessage] = []

    for agent_name in SPECIALIST_AGENT_NAMES:
        agent = agent_registry.get(agent_name)
        try:
            if agent is None:
                raise RuntimeError(f"Agent '{agent_name}' is not initialized.")
            raw_res = agent.process(snapshot, correlation_id=correlation_id)
            serialized_res, msgs = _serialize_agent_output(raw_res)
            specialist_results[agent_name] = serialized_res
            specialist_messages.extend(msgs)
        except Exception as exc:
            err_msg = create_agent_message(
                from_agent=agent_name,
                to_agent=ORCHESTRATOR_AGENT_NAME,
                event="agent_execution_failed",
                payload={"error": str(exc)},
                message_type="error",
                status="error",
                correlation_id=correlation_id,
            )
            specialist_messages.append(err_msg)
            specialist_results[agent_name] = {
                "agent": agent_name,
                "responsibility": getattr(agent, "responsibility", ""),
                "data_available": False,
                "status": "error",
                "summary": f"Agent execution failed safely: {exc}",
                "findings": {"error": str(exc)},
                "messages": [err_msg.model_dump(mode="json")],
                "auto_dispatched": False,
            }

    orchestrator = agent_registry.get(ORCHESTRATOR_AGENT_NAME)
    orchestrator_messages: list[AgentMessage] = []

    with state_lock:
        try:
            if not isinstance(orchestrator, OrchestratorAgent):
                raise RuntimeError("Orchestrator Agent is not initialized.")
            raw_orch = coordinate_with_orchestrator(
                orchestrator,
                specialist_messages,
                correlation_id=correlation_id,
                issue_followup_commands=True,
            )
            orchestrator_result, orchestrator_messages = _serialize_agent_output(raw_orch)
        except Exception as exc:
            err_orch_msg = create_agent_message(
                from_agent=ORCHESTRATOR_AGENT_NAME,
                to_agent=ORCHESTRATOR_AGENT_NAME,
                event="orchestrator_coordination_failed",
                payload={"error": str(exc)},
                message_type="error",
                status="error",
                correlation_id=correlation_id,
            )
            orchestrator_messages = [err_orch_msg]
            orchestrator_result = {
                "agent": ORCHESTRATOR_AGENT_NAME,
                "responsibility": getattr(orchestrator, "responsibility", ""),
                "data_available": False,
                "status": "error",
                "summary": f"Orchestrator coordination failed safely: {exc}",
                "findings": {"error": str(exc)},
                "messages": [err_orch_msg.model_dump(mode="json")],
                "auto_dispatched": False,
            }

        all_run_messages = [*specialist_messages, *orchestrator_messages]
        for msg in all_run_messages:
            store_agent_message(msg, state=app_state)

        attention_count = int(
            orchestrator_result.get("findings", {}).get("attention_required_count", 0) or 0
        )
        append_activity_event(
            app_state,
            ORCHESTRATOR_AGENT_NAME,
            (
                f"Six-agent coordination completed (correlation {correlation_id}): "
                f"{len(all_run_messages)} structured messages recorded; "
                f"{attention_count} flagged for operator attention."
            ),
            timestamp,
            action="Agent Coordination Completed",
            event_type="System",
            actor_type="Automated Agent",
            status_label="Warning" if attention_count > 0 else "Success",
        )

        report = {
            "message": "Six-agent coordination completed (advisory only; no operational state changed).",
            "data_label": DATA_LABEL,
            "correlation_id": correlation_id,
            "timestamp": timestamp,
            "auto_dispatched": False,
            "specialist_agents_invoked": list(SPECIALIST_AGENT_NAMES),
            "specialist_results": specialist_results,
            "orchestrator_result": orchestrator_result,
            "messages_stored": len(all_run_messages),
        }
        app_state.setdefault("coordination_reports", []).append(deepcopy(report))
        return deepcopy(report)


def _map_agent_status_to_activity(agent_status: str) -> str:
    """Translate AgentMessage status values into Activity Log visual status labels."""
    norm = str(agent_status).strip().lower()
    if norm == "error":
        return "Failed"
    if norm in {"warning", "pending"}:
        return "Warning"
    return "Success"


def _mirror_agent_message_to_activity(
    target_state: dict[str, Any],
    message: AgentMessage,
    *,
    action: str,
    event_type: str = "System",
    actor_type: str = "Automated Agent",
    summary_text: str | None = None,
    request_id: str | None = None,
    vehicle_id: str | None = None,
    dispatch_id: str | None = None,
) -> dict[str, Any]:
    """Mirror a structured AgentMessage into activity_log preserving EVT_### IDs."""
    text = summary_text or f"[{message.correlation_id}] {message.event} ({message.from_agent} -> {message.to_agent})"
    return append_activity_event(
        target_state,
        message.from_agent,
        text,
        message.timestamp,
        action=action,
        event_type=event_type,
        actor_type=actor_type,
        status_label=_map_agent_status_to_activity(message.status),
        request_id=request_id,
        vehicle_id=vehicle_id,
        dispatch_id=dispatch_id,
    )


def _road_path_to_route_points(graph: RoadGraph, node_path: list[str]) -> list[list[float]]:
    """Convert ordered RoadGraph node IDs into Leaflet-compatible [lat, lng] pairs."""
    points: list[list[float]] = []
    graph_nodes = graph.nodes
    for node_id in node_path:
        node = graph_nodes.get(node_id)
        if node is not None:
            points.append([round(node.lat, 5), round(node.lng, 5)])
    return points


def _enrich_road_route(graph: RoadGraph, route: dict[str, Any] | None) -> dict[str, Any] | None:
    """Attach Leaflet route_points, distance_km, and route_summary to a road_network route dict."""
    if route is None:
        return None
    enriched = deepcopy(route)
    node_path = enriched.get("node_path", [])
    enriched["route_points"] = (
        _road_path_to_route_points(graph, node_path) if enriched.get("found") and node_path else []
    )
    enriched["distance_km"] = enriched.get("total_distance_km", 0.0)
    if enriched.get("found") and node_path:
        enriched["route_summary"] = (
            f"Road Network ({graph.region}): {' -> '.join(node_path)} ({enriched['distance_km']} km)"
        )
    else:
        enriched["route_summary"] = enriched.get("reason") or "No safe road-network route available."
    return enriched


def _enrich_proposal_for_api(proposal: dict[str, Any]) -> dict[str, Any]:
    """Attach Leaflet route_points to original and proposed routes on a proposal copy."""
    prop = deepcopy(proposal)
    orig = prop.get("original_route")
    if isinstance(orig, dict) and orig.get("node_path") and not orig.get("route_points"):
        orig["route_points"] = _road_path_to_route_points(demo_road_graph, orig["node_path"])
    proposed = prop.get("proposed_route")
    if isinstance(proposed, dict) and proposed.get("found") and proposed.get("node_path"):
        prop["proposed_route"] = _enrich_road_route(demo_road_graph, proposed)
    return prop


def _reset_runtime_coordinators_unlocked() -> None:
    """Reset runtime caches and coordinator state inside an active state_lock."""
    weather_service.clear_cache()
    orchestrator = agent_registry.get(ORCHESTRATOR_AGENT_NAME)
    if isinstance(orchestrator, OrchestratorAgent):
        orchestrator.received_messages.clear()
        orchestrator.decisions.clear()
    hazard_coordinator._previous_blocked_roads = frozenset()
    hazard_coordinator._previous_blocked_nodes = frozenset()
    hazard_coordinator._proposals.clear()
    hazard_coordinator._proposal_dedup_index.clear()
    hazard_coordinator._messages_log.clear()


def _resolve_weather_target(
    *,
    lat: float | None = None,
    lng: float | None = None,
    sector_id: str | None = None,
) -> tuple[float, float, str, list[dict[str, Any]]]:
    """Resolve coordinates and copy flood_zones safely under state_lock (no network I/O)."""
    with state_lock:
        flood_zones_copy = deepcopy(app_state.get("flood_zones", []))
        if lat is not None and lng is not None:
            return float(lat), float(lng), f"Custom Coordinates ({lat:.4f}, {lng:.4f})", flood_zones_copy

        if sector_id:
            needle = sector_id.strip().lower()
            for wh in app_state.get("warehouses", []):
                if wh["warehouse_id"].lower() == needle:
                    return (
                        float(wh["latitude"]),
                        float(wh["longitude"]),
                        f"{wh.get('warehouse_name', wh['warehouse_id'])} ({wh['warehouse_id']})",
                        flood_zones_copy,
                    )
            for camp in app_state.get("camps", []):
                if camp["camp_id"].lower() == needle:
                    return (
                        float(camp["latitude"]),
                        float(camp["longitude"]),
                        f"{camp.get('location_name', camp['camp_id'])} ({camp['camp_id']})",
                        flood_zones_copy,
                    )

        warehouses = app_state.get("warehouses", [])
        if warehouses:
            first_wh = warehouses[0]
            return (
                float(first_wh["latitude"]),
                float(first_wh["longitude"]),
                f"{first_wh.get('warehouse_name', first_wh['warehouse_id'])} ({first_wh['warehouse_id']})",
                flood_zones_copy,
            )
        return 21.1458, 79.0882, "Nagpur Central Hub (WAREHOUSE_A)", flood_zones_copy


def run_weather_check(
    *,
    lat: float | None = None,
    lng: float | None = None,
    sector_id: str | None = None,
    enable_fallback: bool = True,
) -> dict[str, Any]:
    """Check Open-Meteo weather OUTSIDE state_lock, update weather_state, and notify WeatherHazardAgent."""
    if (lat is None) != (lng is None):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Both lat and lng must be provided together when specifying custom coordinates.",
        )

    target_lat, target_lng, sector_label, flood_zones_copy = _resolve_weather_target(
        lat=lat,
        lng=lng,
        sector_id=sector_id,
    )
    correlation_id = f"CORR_{uuid4().hex[:12].upper()}"

    # External Open-Meteo request MUST stay strictly outside state_lock.
    weather_report = weather_service.get_weather(
        target_lat,
        target_lng,
        enable_fallback=enable_fallback,
    )
    hazard_assessment = weather_report.get("hazard_assessment") or detect_weather_hazards(weather_report)

    weather_state_payload = {
        "source": weather_report.get("source", "unavailable"),
        "provider": weather_report.get("provider", "Open-Meteo"),
        "live_weather_connected": bool(weather_report.get("live_weather_connected", False)),
        "is_simulated": bool(weather_report.get("is_simulated", False)),
        "data_available": bool(weather_report.get("data_available", False)),
        "cache_hit": bool(weather_report.get("cache_hit", False)),
        "latitude": weather_report.get("latitude", target_lat),
        "longitude": weather_report.get("longitude", target_lng),
        "location_label": sector_label,
        "retrieved_at": weather_report.get("retrieved_at"),
        "units": deepcopy(weather_report.get("units", {})),
        "current": deepcopy(weather_report.get("current")),
        "hourly": deepcopy(weather_report.get("hourly", [])),
        "hazards": deepcopy(hazard_assessment.get("hazards", [])),
        "hazard_assessment": deepcopy(hazard_assessment),
        "error": weather_report.get("error"),
        "fallback_reason": weather_report.get("fallback_reason"),
    }

    weather_agent = agent_registry.get(WEATHER_AGENT_NAME)
    agent_input: dict[str, Any] = {
        "flood_zones": flood_zones_copy,
        "weather_provider_connected": weather_state_payload["live_weather_connected"],
    }
    if weather_state_payload["data_available"]:
        agent_input["weather"] = weather_state_payload

    agent_messages_to_store: list[AgentMessage] = []
    if weather_agent is not None:
        agent_res = weather_agent.process(agent_input, correlation_id=correlation_id)
        agent_messages_to_store.extend(
            m for m in agent_res.get("messages", []) if isinstance(m, AgentMessage)
        )

    source_tag = {
        "live": "LIVE OPEN-METEO",
        "simulated_fallback": "SIMULATED FALLBACK",
        "unavailable": "UNAVAILABLE",
    }.get(weather_state_payload["source"], "UNAVAILABLE")

    hazard_count = len(weather_state_payload["hazards"])
    weather_msg = create_agent_message(
        from_agent=WEATHER_AGENT_NAME,
        to_agent=ORCHESTRATOR_AGENT_NAME,
        event="weather_check_completed",
        payload={
            "source": weather_state_payload["source"],
            "live_weather_connected": weather_state_payload["live_weather_connected"],
            "is_simulated": weather_state_payload["is_simulated"],
            "location_label": sector_label,
            "hazard_count": hazard_count,
            "highest_severity": hazard_assessment.get("highest_severity"),
        },
        message_type="alert" if (hazard_count > 0 or weather_state_payload["source"] != "live") else "event",
        status="warning" if (hazard_count > 0 or not weather_state_payload["live_weather_connected"]) else "ok",
        correlation_id=correlation_id,
    )
    agent_messages_to_store.insert(0, weather_msg)

    with state_lock:
        app_state["weather_state"] = deepcopy(weather_state_payload)
        app_state["last_updated"] = utc_timestamp()
        for msg in agent_messages_to_store:
            store_agent_message(msg, state=app_state)

        detail_suffix = (
            f"{hazard_count} potential weather/waterlogging risk(s) detected"
            if hazard_count > 0
            else "no severe weather hazard thresholds exceeded"
        )
        if weather_state_payload["source"] == "unavailable":
            log_text = (
                f"Weather check failed for {sector_label} ({source_tag}): "
                f"{weather_state_payload.get('error') or 'Live Open-Meteo unavailable.'}"
            )
            log_status = "Failed"
        else:
            log_text = (
                f"Weather check for {sector_label} [{source_tag}]: {detail_suffix}. "
                "Rainfall signals indicate potential flood/waterlogging watch only."
            )
            log_status = (
                "Warning"
                if (weather_state_payload["source"] == "simulated_fallback" or hazard_count > 0)
                else "Success"
            )

        append_activity_event(
            app_state,
            WEATHER_AGENT_NAME,
            log_text,
            weather_msg.timestamp,
            action="Weather Check Completed",
            event_type="Weather",
            actor_type="Automated Agent",
            status_label=log_status,
        )

        return {
            "message": f"Weather check completed ({source_tag}).",
            "correlation_id": correlation_id,
            "weather_state": deepcopy(app_state["weather_state"]),
        }


def serve_static_file(filename: str, media_type: str | None = None) -> FileResponse:
    """Serve a known frontend asset from the project root without stale browser caching."""
    file_path = ROOT_DIR / filename
    if not file_path.is_file():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Frontend file '{filename}' was not found.",
        )
    return FileResponse(
        file_path,
        media_type=media_type,
        headers={"Cache-Control": "no-store"},
    )


@app.get("/", include_in_schema=False)
def read_root() -> FileResponse:
    return serve_static_file("index.html", media_type="text/html")


@app.get("/index.html", include_in_schema=False)
def read_index() -> FileResponse:
    return serve_static_file("index.html", media_type="text/html")


@app.get("/style.css", include_in_schema=False)
def read_styles() -> FileResponse:
    return serve_static_file("style.css", media_type="text/css")


@app.get("/script.js", include_in_schema=False)
def read_script() -> FileResponse:
    return serve_static_file("script.js", media_type="application/javascript")


@app.get("/health")
def get_health() -> dict[str, Any]:
    """Return backend health and application status."""
    with state_lock:
        return {
            "status": "ok",
            "service": "Relief Control Tower",
            "mode": "SIMULATED_DEMO",
            "flood_simulation_active": app_state["flood_simulation_active"],
            "timestamp": utc_timestamp(),
        }


@app.get("/api/state")
def get_state() -> dict[str, Any]:
    """Return the current unified simulated application state."""
    with state_lock:
        sync_warehouse_aggregates(app_state)
        snapshot = deepcopy(app_state)
        snapshot["requests"] = attach_request_availability(
            snapshot["requests"], snapshot["inventory_items"]
        )
        snapshot["inventory_summary"] = build_inventory_summary(snapshot)
        snapshot["summary"] = compute_summary(snapshot)
        return snapshot


@app.get("/api/activity")
def get_activity_log(
    agent: str | None = None,
    event_type: str | None = None,
    status: str | None = None,
    search: str | None = None,
) -> dict[str, Any]:
    """Return structured, newest-first operational audit events with filter metadata."""
    with state_lock:
        all_events = app_state["activity_log"]
        filtered = query_activity_events(
            all_events,
            agent=agent,
            event_type=event_type,
            status_filter=status,
            search=search,
        )
        agents = sorted({str(e.get("agent", "")) for e in all_events if e.get("agent")})
        event_types = sorted({str(e.get("event_type", "")) for e in all_events if e.get("event_type")})
        return {
            "data_label": DATA_LABEL,
            "summary": build_activity_summary(all_events),
            "total": len(filtered),
            "events": filtered,
            "filters": {
                "agents": agents,
                "event_types": event_types,
                "statuses": ["Success", "Warning", "Failed"],
            },
            "last_updated": app_state["last_updated"],
        }


@app.get("/api/inventory")
def get_inventory() -> dict[str, Any]:
    """Return centralized warehouse inventory, summary KPIs, and item records."""
    with state_lock:
        sync_warehouse_aggregates(app_state)
        return {
            "data_label": DATA_LABEL,
            "summary": build_inventory_summary(app_state),
            "warehouses": deepcopy(app_state["warehouses"]),
            "items": deepcopy(app_state["inventory_items"]),
            "last_updated": app_state["last_updated"],
        }


@app.post("/api/inventory/restock")
def restock_inventory(payload: InventoryRestockCreate) -> dict[str, Any]:
    """Add stock to a warehouse supply item and log the inventory update."""
    with state_lock:
        target_warehouse = next(
            (
                wh
                for wh in app_state["warehouses"]
                if wh["warehouse_id"].lower() == payload.warehouse_id.lower()
            ),
            None,
        )
        if target_warehouse is None:
            append_activity_event(
                app_state,
                "Inventory Agent",
                f"Rejected restock attempt of {payload.quantity} {payload.unit} of {payload.item_name}: warehouse '{payload.warehouse_id}' not found.",
                action="Restock Rejected",
                event_type="Error",
                actor_type="Operator",
                status_label="Failed",
                warehouse_id=payload.warehouse_id,
            )
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Warehouse '{payload.warehouse_id}' was not found.",
            )

        now = utc_timestamp()
        canonical_wh_id = target_warehouse["warehouse_id"]
        existing_item = next(
            (
                item
                for item in app_state["inventory_items"]
                if item["warehouse_id"] == canonical_wh_id
                and item["item_name"].lower() == payload.item_name.lower()
            ),
            None,
        )

        if existing_item is not None:
            existing_item["quantity"] += payload.quantity
            existing_item["unit"] = payload.unit
            existing_item["last_updated"] = now
            updated_item = existing_item
            action_verb = "Stock restocked and inventory updated"
        else:
            next_inv_num = len(app_state["inventory_items"]) + 1
            updated_item = {
                "item_id": f"INV_{next_inv_num:03d}",
                "warehouse_id": canonical_wh_id,
                "warehouse_name": target_warehouse["warehouse_name"],
                "item_name": payload.item_name,
                "quantity": payload.quantity,
                "unit": payload.unit,
                "low_stock_threshold": payload.low_stock_threshold,
                "status": "In Stock",
                "last_updated": now,
            }
            app_state["inventory_items"].append(updated_item)
            action_verb = "New supply item restocked and inventory updated"

        sync_warehouse_aggregates(app_state)
        app_state["last_updated"] = now

        append_activity_event(
            app_state,
            "Inventory Agent",
            (
                f"{action_verb}: added {payload.quantity} {updated_item['unit']} of "
                f"{updated_item['item_name']} at {canonical_wh_id} "
                f"(new quantity: {updated_item['quantity']} {updated_item['unit']}, "
                f"status: {updated_item['status']})."
            ),
            now,
            action="Stock Restocked",
            event_type="Inventory",
            actor_type="Operator",
            status_label="Success",
            warehouse_id=canonical_wh_id,
        )

        return {
            "message": (
                f"Restocked {payload.quantity} {updated_item['unit']} of "
                f"{updated_item['item_name']} at {canonical_wh_id}."
            ),
            "data_label": DATA_LABEL,
            "item": deepcopy(updated_item),
            "warehouse": deepcopy(target_warehouse),
            "summary": build_inventory_summary(app_state),
            "warehouses": deepcopy(app_state["warehouses"]),
            "items": deepcopy(app_state["inventory_items"]),
        }


@app.get("/api/requests")
def get_requests() -> dict[str, Any]:
    """Return all relief requests enriched with read-only inventory availability."""
    with state_lock:
        sync_warehouse_aggregates(app_state)
        enriched = attach_request_availability(
            app_state["requests"], app_state["inventory_items"]
        )
        return {
            "data_label": DATA_LABEL,
            "total": len(enriched),
            "requests": enriched,
        }


@app.post("/api/requests", status_code=status.HTTP_201_CREATED)
def create_request(payload: ReliefRequestCreate) -> dict[str, Any]:
    """Validate and store a new simulated relief request without deducting inventory."""
    with state_lock:
        known_camp = next(
            (camp for camp in app_state["camps"] if camp["camp_id"].lower() == payload.camp_id.lower()),
            None,
        )
        canonical_camp_id = known_camp["camp_id"] if known_camp else payload.camp_id

        if payload.location_name:
            resolved_location = payload.location_name
        elif known_camp:
            resolved_location = known_camp["location_name"]
        elif canonical_camp_id.upper().startswith("CAMP_"):
            resolved_location = "Simulated Camp Sector, India"
        else:
            resolved_location = canonical_camp_id

        # If a flood simulation is active and the camp is in an affected demo region, factor it in.
        is_flood_impacted = payload.flood_impacted or (
            app_state["flood_simulation_active"] and canonical_camp_id in {"CAMP_01", "CAMP_02"}
        )

        if payload.priority is not None:
            priority = payload.priority
            priority_source = "operator-selected"
        else:
            priority = determine_request_priority(
                supply_type=payload.supply_type,
                quantity=payload.quantity,
                people_affected=payload.people_affected,
                medical_emergency=payload.medical_emergency,
                flood_impacted=is_flood_impacted,
            )
            priority_source = "auto-triaged"

        next_number = len(app_state["requests"]) + 1
        now = utc_timestamp()
        new_request = {
            "request_id": f"REQ_{next_number:03d}",
            "camp_id": canonical_camp_id,
            "location_name": resolved_location,
            "supply_type": payload.supply_type,
            "quantity": payload.quantity,
            "people_affected": payload.people_affected,
            "priority": priority,
            "status": "Pending",
            "created_at": now,
            "is_simulated": True,
        }

        # Read-only stock availability check (does NOT deduct inventory)
        availability = evaluate_request_availability(
            new_request["supply_type"],
            new_request["quantity"],
            app_state["inventory_items"],
        )

        app_state["requests"].append(new_request)
        app_state["last_updated"] = now

        append_activity_event(
            app_state,
            "Request Triage",
            (
                f"Created simulated request {new_request['request_id']} for "
                f"{new_request['camp_id']} ({new_request['supply_type']}, qty {new_request['quantity']}) "
                f"with {priority} priority ({priority_source})."
            ),
            now,
            action="Request Created & Triaged",
            event_type="Request",
            actor_type="Operator" if priority_source == "operator-selected" else "Automated Agent",
            status_label="Success",
            request_id=new_request["request_id"],
        )

        warehouses_note = (
            ", ".join(availability["matching_warehouses"])
            if availability["matching_warehouses"]
            else "none"
        )
        avail_status_label = (
            "Warning"
            if availability["status"] in {"Partially Available", "Insufficient Stock", "Not Found"}
            else "Success"
        )
        append_activity_event(
            app_state,
            "Inventory Agent",
            (
                f"Stock availability checked for {new_request['request_id']} "
                f"({new_request['supply_type']}, requested {new_request['quantity']}): "
                f"{availability['status']} "
                f"({availability['available_quantity']} available across warehouses: {warehouses_note})."
            ),
            now,
            action="Stock Availability Checked",
            event_type="Inventory",
            actor_type="Automated Agent",
            status_label=avail_status_label,
            request_id=new_request["request_id"],
        )

        response_request = deepcopy(new_request)
        response_request["availability"] = availability

        return {
            "message": "Simulated relief request recorded.",
            "request": response_request,
            "summary": compute_summary(app_state),
        }


@app.get("/api/vehicles")
def get_vehicles() -> dict[str, Any]:
    """Return vehicle fleet status, fleet KPIs, and dispatch history."""
    with state_lock:
        return {
            "data_label": DATA_LABEL,
            "summary": build_fleet_summary(app_state),
            "vehicles": deepcopy(app_state["vehicles"]),
            "dispatches": deepcopy(app_state["dispatches"]),
            "last_updated": app_state["last_updated"],
        }


@app.get("/api/dispatches")
def get_dispatches() -> dict[str, Any]:
    """Return all dispatch mission records and fleet KPI summary."""
    with state_lock:
        return {
            "data_label": DATA_LABEL,
            "summary": build_fleet_summary(app_state),
            "total": len(app_state["dispatches"]),
            "dispatches": deepcopy(app_state["dispatches"]),
        }


@app.post("/api/dispatch", status_code=status.HTTP_201_CREATED)
def create_dispatch(payload: DispatchCreate) -> dict[str, Any]:
    """Atomically validate request, stock, vehicle, and route, then create a relief dispatch."""
    with state_lock:
        # 1. Validate request exists and is eligible (prevents double-dispatch / duplicate submit)
        target_request = next(
            (r for r in app_state["requests"] if r["request_id"].lower() == payload.request_id.lower()),
            None,
        )
        if target_request is None:
            detail_msg = f"Relief request '{payload.request_id}' was not found."
            append_activity_event(
                app_state,
                "Orchestrator Agent",
                f"Dispatch rejected: {detail_msg}",
                action="Dispatch Rejected",
                event_type="Error",
                actor_type="Operator",
                status_label="Failed",
                request_id=payload.request_id,
                vehicle_id=payload.vehicle_id,
                warehouse_id=payload.warehouse_id,
            )
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=detail_msg)

        existing_dispatch = next(
            (d for d in app_state["dispatches"] if d["request_id"] == target_request["request_id"]),
            None,
        )
        if target_request["status"] != "Pending" or existing_dispatch is not None:
            existing_label = existing_dispatch["dispatch_id"] if existing_dispatch else target_request["status"]
            detail_msg = (
                f"Request '{target_request['request_id']}' is not eligible for dispatch "
                f"(status: {target_request['status']}, dispatch: {existing_label}). Duplicate dispatch is blocked."
            )
            append_activity_event(
                app_state,
                "Orchestrator Agent",
                f"Dispatch rejected: {detail_msg}",
                action="Duplicate Dispatch Rejected",
                event_type="Error",
                actor_type="Operator",
                status_label="Failed",
                request_id=target_request["request_id"],
                vehicle_id=payload.vehicle_id,
                warehouse_id=payload.warehouse_id,
            )
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=detail_msg)

        if payload.quantity > target_request["quantity"]:
            detail_msg = (
                f"Dispatch quantity ({payload.quantity}) exceeds requested quantity "
                f"({target_request['quantity']}) for {target_request['request_id']}."
            )
            append_activity_event(
                app_state,
                "Orchestrator Agent",
                f"Dispatch rejected: {detail_msg}",
                action="Dispatch Quantity Rejected",
                event_type="Error",
                actor_type="Operator",
                status_label="Failed",
                request_id=target_request["request_id"],
                vehicle_id=payload.vehicle_id,
                warehouse_id=payload.warehouse_id,
            )
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=detail_msg)

        # 2. Validate warehouse exists
        target_warehouse = next(
            (w for w in app_state["warehouses"] if w["warehouse_id"].lower() == payload.warehouse_id.lower()),
            None,
        )
        if target_warehouse is None:
            detail_msg = f"Warehouse '{payload.warehouse_id}' was not found."
            append_activity_event(
                app_state,
                "Inventory Agent",
                f"Dispatch rejected: {detail_msg}",
                action="Dispatch Rejected",
                event_type="Error",
                actor_type="Operator",
                status_label="Failed",
                request_id=target_request["request_id"],
                vehicle_id=payload.vehicle_id,
                warehouse_id=payload.warehouse_id,
            )
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=detail_msg)

        # 3. Validate vehicle exists, is Available, and has sufficient capacity
        target_vehicle = next(
            (v for v in app_state["vehicles"] if v["vehicle_id"].lower() == payload.vehicle_id.lower()),
            None,
        )
        if target_vehicle is None:
            detail_msg = f"Vehicle '{payload.vehicle_id}' was not found."
            append_activity_event(
                app_state,
                "Fleet Agent",
                f"Dispatch rejected: {detail_msg}",
                action="Dispatch Rejected",
                event_type="Error",
                actor_type="Operator",
                status_label="Failed",
                request_id=target_request["request_id"],
                vehicle_id=payload.vehicle_id,
                warehouse_id=target_warehouse["warehouse_id"],
            )
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=detail_msg)

        if target_vehicle["status"] != "Available":
            detail_msg = (
                f"Vehicle '{target_vehicle['vehicle_id']}' is currently '{target_vehicle['status']}' "
                f"and is not Available for dispatch."
            )
            append_activity_event(
                app_state,
                "Fleet Agent",
                f"Dispatch rejected: {detail_msg}",
                action="Unavailable Vehicle Rejected",
                event_type="Error",
                actor_type="Operator",
                status_label="Failed",
                request_id=target_request["request_id"],
                vehicle_id=target_vehicle["vehicle_id"],
                warehouse_id=target_warehouse["warehouse_id"],
            )
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=detail_msg)

        if payload.quantity > int(target_vehicle["capacity_kg"]):
            detail_msg = (
                f"Dispatch quantity ({payload.quantity} units) exceeds vehicle "
                f"{target_vehicle['vehicle_id']} capacity ({target_vehicle['capacity_kg']} units)."
            )
            append_activity_event(
                app_state,
                "Fleet Agent",
                f"Dispatch rejected: {detail_msg}",
                action="Capacity Overflow Rejected",
                event_type="Error",
                actor_type="Operator",
                status_label="Failed",
                request_id=target_request["request_id"],
                vehicle_id=target_vehicle["vehicle_id"],
                warehouse_id=target_warehouse["warehouse_id"],
            )
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=detail_msg)

        # 4. Inventory Agent: verify warehouse stock sufficiency BEFORE modifying any state
        alloc_ok, alloc_err, allocations = plan_warehouse_allocation(
            target_request["supply_type"],
            payload.quantity,
            target_warehouse["warehouse_id"],
            app_state["inventory_items"],
        )
        if not alloc_ok:
            detail_msg = alloc_err or "Insufficient stock at selected warehouse."
            append_activity_event(
                app_state,
                "Inventory Agent",
                f"Dispatch rejected (atomic stock check failed): {detail_msg}",
                action="Insufficient Stock Rejected",
                event_type="Error",
                actor_type="Operator",
                status_label="Failed",
                request_id=target_request["request_id"],
                vehicle_id=target_vehicle["vehicle_id"],
                warehouse_id=target_warehouse["warehouse_id"],
            )
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=detail_msg)

        # 4b. Optional local Nagpur demonstration road-network route validation (if requested)
        graph_route: dict[str, Any] | None = None
        if (payload.start_node is not None) != (payload.end_node is not None):
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Both start_node and end_node must be provided together when using road-network routing.",
            )
        if payload.start_node is not None and payload.end_node is not None:
            closures = app_state.get("road_closures", {})
            raw_graph_route = find_safe_route(
                demo_road_graph,
                payload.start_node,
                payload.end_node,
                blocked_roads=closures.get("blocked_roads", []),
                blocked_nodes=closures.get("blocked_nodes", []),
            )
            if not raw_graph_route["found"]:
                err_status = (
                    status.HTTP_404_NOT_FOUND
                    if raw_graph_route["status"] == "invalid_node"
                    else status.HTTP_409_CONFLICT
                )
                raise HTTPException(status_code=err_status, detail=raw_graph_route["reason"])
            graph_route = _enrich_road_route(demo_road_graph, raw_graph_route)

        # ---- All validations passed: apply atomic state transition ----
        now = utc_timestamp()
        dispatch_num = len(app_state["dispatches"]) + 1
        dispatch_id = f"DSP_{dispatch_num:03d}"

        # 5. Deduct allocated stock
        alloc_by_item = {a["item_id"]: a["deduct_quantity"] for a in allocations}
        for item in app_state["inventory_items"]:
            if item["item_id"] in alloc_by_item:
                item["quantity"] -= alloc_by_item[item["item_id"]]
                item["last_updated"] = now
        sync_warehouse_aggregates(app_state)

        # 6. Routing Agent: use local road-network route if specified, else preserve pan-India geometric corridor
        if graph_route is not None:
            origin_coords = (float(graph_route["route_points"][0][0]), float(graph_route["route_points"][0][1]))
            avoided_list = sorted(
                set(graph_route.get("blocked_roads", [])) | set(graph_route.get("blocked_nodes", []))
            )
            route_info = {
                "route_points": graph_route["route_points"],
                "distance_km": graph_route["distance_km"],
                "flood_avoidance_applied": bool(avoided_list),
                "avoided_zones": avoided_list,
                "route_summary": graph_route["route_summary"],
            }
        else:
            origin_coords = (float(target_warehouse["latitude"]), float(target_warehouse["longitude"]))
            dest_coords = resolve_camp_coordinates(target_request, app_state["camps"])
            route_info = calculate_safe_route(origin_coords, dest_coords, app_state["flood_zones"])

        # 7. Mark vehicle as Loading at selected warehouse & link request
        target_vehicle["status"] = "Loading"
        target_vehicle["assigned_request_id"] = target_request["request_id"]
        target_vehicle["assigned_dispatch_id"] = dispatch_id
        target_vehicle["latitude"] = origin_coords[0]
        target_vehicle["longitude"] = origin_coords[1]
        target_vehicle["location_name"] = f"{target_warehouse['warehouse_id']} Loading Bay ({target_warehouse['location_name']})"
        target_vehicle["tracking_mode"] = "SIMULATED GPS"
        target_vehicle["last_updated"] = now

        # 8. Update request status and record dispatch history
        target_request["status"] = "In Progress"
        allocated_summary = ", ".join(
            f"{a['deduct_quantity']} {a['unit']} {a['item_name']}" for a in allocations
        )

        dispatch_record: dict[str, Any] = {
            "dispatch_id": dispatch_id,
            "request_id": target_request["request_id"],
            "camp_id": target_request["camp_id"],
            "camp_location": target_request["location_name"],
            "warehouse_id": target_warehouse["warehouse_id"],
            "warehouse_name": target_warehouse.get("warehouse_name", target_warehouse["location_name"]),
            "vehicle_id": target_vehicle["vehicle_id"],
            "vehicle_type": target_vehicle["vehicle_type"],
            "supply_type": target_request["supply_type"],
            "quantity": payload.quantity,
            "allocations": allocations,
            "priority": target_request["priority"],
            "status": "Pending",
            "route_points": route_info["route_points"],
            "route_step_index": 0,
            "total_steps": max(1, len(route_info["route_points"]) - 1),
            "distance_km": route_info["distance_km"],
            "flood_avoidance_applied": route_info["flood_avoidance_applied"],
            "avoided_zones": route_info["avoided_zones"],
            "route_summary": route_info["route_summary"],
            "route_mode": "road_graph" if graph_route is not None else "geometric_corridor",
            "created_at": now,
            "updated_at": now,
            "completed_at": None,
            "is_simulated": True,
        }
        if graph_route is not None:
            dispatch_record["start_node"] = payload.start_node
            dispatch_record["end_node"] = payload.end_node
            dispatch_record["node_path"] = list(graph_route["node_path"])
            dispatch_record["road_ids"] = list(graph_route["road_ids"])

        app_state["dispatches"].append(dispatch_record)
        app_state["last_updated"] = now

        # 9. Coordinated Agent Audit Trail events (distinct step per agent, no duplicates)
        append_activity_event(
            app_state,
            "Fleet Agent",
            (
                f"Validated and assigned {target_vehicle['vehicle_id']} ({target_vehicle['capacity']} capacity) "
                f"for {dispatch_id}; status set to Loading at {target_warehouse['warehouse_id']}."
            ),
            now,
            action="Vehicle Assigned",
            event_type="Dispatch",
            actor_type="Automated Agent",
            status_label="Success",
            request_id=target_request["request_id"],
            vehicle_id=target_vehicle["vehicle_id"],
            dispatch_id=dispatch_id,
            warehouse_id=target_warehouse["warehouse_id"],
        )
        append_activity_event(
            app_state,
            "Inventory Agent",
            f"Allocated and deducted {allocated_summary} from {target_warehouse['warehouse_id']} for {dispatch_id}.",
            now,
            action="Inventory Allocated",
            event_type="Inventory",
            actor_type="Automated Agent",
            status_label="Success",
            request_id=target_request["request_id"],
            vehicle_id=target_vehicle["vehicle_id"],
            dispatch_id=dispatch_id,
            warehouse_id=target_warehouse["warehouse_id"],
        )
        append_activity_event(
            app_state,
            "Routing Agent",
            (
                f"Calculated corridor {target_warehouse['warehouse_id']} -> {target_request['camp_id']} "
                f"({route_info['distance_km']} km): {route_info['route_summary']}."
            ),
            now,
            action="Safe Route Calculated",
            event_type="Movement",
            actor_type="Automated Agent",
            status_label="Warning" if route_info["flood_avoidance_applied"] else "Success",
            request_id=target_request["request_id"],
            vehicle_id=target_vehicle["vehicle_id"],
            dispatch_id=dispatch_id,
            warehouse_id=target_warehouse["warehouse_id"],
        )
        append_activity_event(
            app_state,
            "Orchestrator Agent",
            (
                f"Created dispatch {dispatch_id}: {target_vehicle['vehicle_id']} assigned to "
                f"{target_request['request_id']} ({target_request['camp_id']}); request moved to In Progress."
            ),
            now,
            action="Dispatch Created",
            event_type="Dispatch",
            actor_type="Operator",
            status_label="Success",
            request_id=target_request["request_id"],
            vehicle_id=target_vehicle["vehicle_id"],
            dispatch_id=dispatch_id,
            warehouse_id=target_warehouse["warehouse_id"],
        )

        return {
            "message": (
                f"Dispatch {dispatch_id} created: {target_vehicle['vehicle_id']} loading "
                f"{payload.quantity} units at {target_warehouse['warehouse_id']} for {target_request['camp_id']}."
            ),
            "data_label": DATA_LABEL,
            "dispatch": deepcopy(dispatch_record),
            "vehicle": deepcopy(target_vehicle),
            "request": deepcopy(target_request),
            "fleet_summary": build_fleet_summary(app_state),
            "inventory_summary": build_inventory_summary(app_state),
            "summary": compute_summary(app_state),
        }


@app.patch("/api/dispatches/{dispatch_id}/status")
def update_dispatch_status(dispatch_id: str, payload: DispatchStatusUpdate) -> dict[str, Any]:
    """Transition a dispatch through Pending -> Dispatched -> In Transit -> Delivered safely."""
    with state_lock:
        dispatch = next(
            (d for d in app_state["dispatches"] if d["dispatch_id"].lower() == dispatch_id.lower()),
            None,
        )
        if dispatch is None:
            detail_msg = f"Dispatch '{dispatch_id}' was not found."
            append_activity_event(
                app_state,
                "Orchestrator Agent",
                f"Status change rejected: {detail_msg}",
                action="Status Update Rejected",
                event_type="Error",
                actor_type="Operator",
                status_label="Failed",
                dispatch_id=dispatch_id,
            )
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=detail_msg)

        current_status = dispatch["status"]
        next_status = payload.status
        allowed_next = VALID_DISPATCH_TRANSITIONS.get(current_status, set())
        if next_status not in allowed_next:
            allowed_str = ", ".join(sorted(allowed_next)) if allowed_next else "none (already terminal)"
            detail_msg = (
                f"Invalid dispatch transition from '{current_status}' to '{next_status}'. "
                f"Allowed next status: {allowed_str}."
            )
            append_activity_event(
                app_state,
                "Orchestrator Agent",
                f"Transition rejected for {dispatch['dispatch_id']}: {detail_msg}",
                action="Invalid Status Transition",
                event_type="Error",
                actor_type="Operator",
                status_label="Failed",
                request_id=dispatch["request_id"],
                vehicle_id=dispatch["vehicle_id"],
                dispatch_id=dispatch["dispatch_id"],
                warehouse_id=dispatch["warehouse_id"],
            )
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=detail_msg)

        vehicle = next(
            (v for v in app_state["vehicles"] if v["vehicle_id"] == dispatch["vehicle_id"]),
            None,
        )
        req = next(
            (r for r in app_state["requests"] if r["request_id"] == dispatch["request_id"]),
            None,
        )

        now = utc_timestamp()
        dispatch["status"] = next_status
        dispatch["updated_at"] = now
        route_points = dispatch.get("route_points", [])
        total_steps = max(1, len(route_points) - 1)

        if next_status == "Dispatched":
            if vehicle is not None:
                vehicle["status"] = "Assigned"
                vehicle["last_updated"] = now
            append_activity_event(
                app_state,
                "Orchestrator Agent",
                f"{dispatch['dispatch_id']} marked Dispatched ({dispatch['vehicle_id']} Assigned, cleared to depart {dispatch['warehouse_id']}).",
                now,
                action="Dispatch Cleared",
                event_type="Dispatch",
                actor_type="Operator",
                status_label="Success",
                request_id=dispatch["request_id"],
                vehicle_id=dispatch["vehicle_id"],
                dispatch_id=dispatch["dispatch_id"],
                warehouse_id=dispatch["warehouse_id"],
            )

        elif next_status == "In Transit":
            next_step = min(1, total_steps)
            dispatch["route_step_index"] = next_step
            if vehicle is not None and route_points:
                coord = route_points[next_step]
                vehicle["latitude"] = coord[0]
                vehicle["longitude"] = coord[1]
                vehicle["status"] = "In Transit"
                vehicle["location_name"] = f"En Route to {dispatch['camp_id']} (Leg {next_step}/{total_steps}) — SIMULATED GPS"
                vehicle["last_updated"] = now
            append_activity_event(
                app_state,
                "Routing Agent",
                (
                    f"{dispatch['vehicle_id']} departed for {dispatch['camp_id']} ({dispatch['dispatch_id']}, In Transit; "
                    f"{dispatch['route_summary']}). (SIMULATED GPS)"
                ),
                now,
                action="Transit Started",
                event_type="Movement",
                actor_type="Operator",
                status_label="Success",
                request_id=dispatch["request_id"],
                vehicle_id=dispatch["vehicle_id"],
                dispatch_id=dispatch["dispatch_id"],
                warehouse_id=dispatch["warehouse_id"],
            )

        elif next_status == "Delivered":
            dispatch["route_step_index"] = total_steps
            dispatch["completed_at"] = now
            if req is not None:
                req["status"] = "Fulfilled"

            if vehicle is not None:
                if route_points:
                    final_coord = route_points[-1]
                    vehicle["latitude"] = final_coord[0]
                    vehicle["longitude"] = final_coord[1]
                vehicle["location_name"] = f"{dispatch['camp_location']} (Last Delivery — SIMULATED GPS)"
                vehicle["last_updated"] = now
                vehicle["status"] = "Available"
                vehicle["assigned_request_id"] = None
                vehicle["assigned_dispatch_id"] = None

            append_activity_event(
                app_state,
                "Orchestrator Agent",
                (
                    f"Delivery completed for {dispatch['dispatch_id']}: {dispatch['request_id']} marked Fulfilled "
                    f"and {dispatch['vehicle_id']} released to Available. (SIMULATED GPS)"
                ),
                now,
                action="Delivery Completed",
                event_type="Dispatch",
                actor_type="Operator",
                status_label="Success",
                request_id=dispatch["request_id"],
                vehicle_id=dispatch["vehicle_id"],
                dispatch_id=dispatch["dispatch_id"],
                warehouse_id=dispatch["warehouse_id"],
            )

        app_state["last_updated"] = now
        return {
            "message": f"{dispatch['dispatch_id']} transitioned to {next_status}.",
            "data_label": DATA_LABEL,
            "dispatch": deepcopy(dispatch),
            "vehicle": deepcopy(vehicle) if vehicle else None,
            "request": deepcopy(req) if req else None,
            "fleet_summary": build_fleet_summary(app_state),
            "summary": compute_summary(app_state),
        }


@app.post("/api/vehicles/simulate-step")
def simulate_vehicle_movement_step() -> dict[str, Any]:
    """Deterministically advance In Transit vehicles one waypoint along their simulated route."""
    with state_lock:
        now = utc_timestamp()
        moved_vehicles: list[dict[str, Any]] = []

        for dispatch in app_state["dispatches"]:
            if dispatch["status"] != "In Transit":
                continue
            route_points = dispatch.get("route_points", [])
            if len(route_points) < 2:
                continue
            total_steps = len(route_points) - 1
            current_step = int(dispatch.get("route_step_index", 0))
            if current_step >= total_steps:
                continue

            next_step = current_step + 1
            dispatch["route_step_index"] = next_step
            dispatch["updated_at"] = now
            coord = route_points[next_step]

            vehicle = next(
                (v for v in app_state["vehicles"] if v["vehicle_id"] == dispatch["vehicle_id"]),
                None,
            )
            if vehicle is not None:
                vehicle["latitude"] = coord[0]
                vehicle["longitude"] = coord[1]
                vehicle["last_updated"] = now
                if next_step == total_steps:
                    vehicle["location_name"] = f"Arrived near {dispatch['camp_id']} (Step {next_step}/{total_steps}) — SIMULATED GPS"
                else:
                    vehicle["location_name"] = f"En Route to {dispatch['camp_id']} (Step {next_step}/{total_steps}) — SIMULATED GPS"
                moved_vehicles.append(
                    {
                        "vehicle_id": vehicle["vehicle_id"],
                        "dispatch_id": dispatch["dispatch_id"],
                        "request_id": dispatch["request_id"],
                        "step": next_step,
                        "total_steps": total_steps,
                        "latitude": coord[0],
                        "longitude": coord[1],
                    }
                )

        if moved_vehicles:
            app_state["last_updated"] = now
            summary_text = ", ".join(
                f"{m['vehicle_id']} -> step {m['step']}/{m['total_steps']} ({m['latitude']}, {m['longitude']})"
                for m in moved_vehicles
            )
            single = len(moved_vehicles) == 1
            append_activity_event(
                app_state,
                "Routing Agent",
                f"SIMULATED GPS position update: {summary_text}. (SIMULATED DEMO DATA)",
                now,
                action="Simulated GPS Step",
                event_type="Movement",
                actor_type="Operator",
                status_label="Success",
                request_id=moved_vehicles[0]["request_id"] if single else None,
                vehicle_id=moved_vehicles[0]["vehicle_id"] if single else ", ".join(m["vehicle_id"] for m in moved_vehicles),
                dispatch_id=moved_vehicles[0]["dispatch_id"] if single else None,
            )

        has_in_transit = any(d["status"] == "In Transit" for d in app_state["dispatches"])
        if moved_vehicles:
            step_message = f"Advanced {len(moved_vehicles)} in-transit vehicle(s) along assigned simulated routes."
        elif has_in_transit:
            step_message = "All in-transit vehicles are already at final approach coordinates."
        else:
            step_message = "No vehicles are currently In Transit. Create a dispatch and click 'Start Transit' to simulate GPS movement."

        return {
            "message": step_message,
            "moved_count": len(moved_vehicles),
            "moved": moved_vehicles,
            "vehicles": deepcopy(app_state["vehicles"]),
            "dispatches": deepcopy(app_state["dispatches"]),
            "fleet_summary": build_fleet_summary(app_state),
        }


@app.post("/api/simulate-flood")
def simulate_flood() -> dict[str, Any]:
    """Activate a controlled simulated flood scenario and record the event."""
    with state_lock:
        app_state["flood_simulation_active"] = True
        now = utc_timestamp()
        app_state["last_updated"] = now

        for zone in app_state["flood_zones"]:
            zone["active"] = True
            if zone["zone_id"] == "FLOOD_ZONE_A":
                zone["severity"] = "Critical"
                zone["radius_meters"] = 95000
                zone["water_level_status"] = "Simulated Severe Flood Surge"
            elif zone["zone_id"] == "FLOOD_ZONE_B":
                zone["severity"] = "High"
                zone["radius_meters"] = 85000
                zone["water_level_status"] = "Simulated Rising Flood Surge"

        # Escalate affected demo camps/requests deterministically
        for camp in app_state["camps"]:
            if camp["camp_id"] in {"CAMP_01", "CAMP_02"}:
                camp["priority"] = "Critical"

        for req in app_state["requests"]:
            if req["camp_id"] in {"CAMP_01", "CAMP_02"}:
                req["priority"] = "Critical"

        append_activity_event(
            app_state,
            "Weather Agent",
            (
                "Controlled simulated flood scenario activated for FLOOD_ZONE_A and FLOOD_ZONE_B; "
                "affected camp priorities escalated to Critical. (SIMULATED DEMO DATA)"
            ),
            now,
            action="Flood Simulation Activated",
            event_type="Weather",
            actor_type="Operator",
            status_label="Warning",
        )

        return {
            "message": "Controlled simulated flood scenario activated.",
            "data_label": DATA_LABEL,
            "flood_simulation_active": True,
            "flood_zones": deepcopy(app_state["flood_zones"]),
            "summary": compute_summary(app_state),
        }


@app.post("/api/agents/coordinate")
def coordinate_agents() -> dict[str, Any]:
    """Run all five specialist agents and pass structured messages to OrchestratorAgent."""
    return run_agent_coordination()


@app.get("/api/agents/messages")
def get_agent_messages(correlation_id: str | None = None) -> dict[str, Any]:
    """Return stored chronological structured AgentMessage records, optionally filtered by correlation_id."""
    clean_corr = correlation_id.strip() if correlation_id and correlation_id.strip() else None
    with state_lock:
        all_messages = deepcopy(app_state.get("agent_messages", []))

    if clean_corr is not None:
        filtered = [
            msg for msg in all_messages if msg.get("correlation_id") == clean_corr
        ]
    else:
        filtered = all_messages

    return {
        "data_label": DATA_LABEL,
        "count": len(filtered),
        "correlation_id": clean_corr,
        "messages": filtered,
    }


@app.get("/api/weather")
def get_weather(
    refresh: bool = False,
    lat: float | None = None,
    lng: float | None = None,
    sector_id: str | None = None,
    enable_fallback: bool = True,
) -> dict[str, Any]:
    """Return stored weather state immediately, or refresh from Open-Meteo when refresh=true."""
    if refresh:
        return run_weather_check(
            lat=lat,
            lng=lng,
            sector_id=sector_id,
            enable_fallback=enable_fallback,
        )
    with state_lock:
        return {
            "data_label": DATA_LABEL,
            "weather_state": deepcopy(app_state.get("weather_state", {})),
        }


@app.post("/api/weather/check")
def check_weather(payload: WeatherCheckRequest | None = None) -> dict[str, Any]:
    """Check Open-Meteo live weather outside state_lock, falling back safely if enabled."""
    req = payload or WeatherCheckRequest()
    return run_weather_check(
        lat=req.lat,
        lng=req.lng,
        sector_id=req.sector_id,
        enable_fallback=req.enable_fallback,
    )


@app.get("/api/road-network")
def get_road_network() -> dict[str, Any]:
    """Return the Nagpur demonstration road graph nodes, weighted edges, and active closures."""
    with state_lock:
        closures = deepcopy(app_state.get("road_closures", {"blocked_roads": [], "blocked_nodes": []}))
    nodes_list = [
        {
            "node_id": node.node_id,
            "name": node.name,
            "lat": node.lat,
            "lng": node.lng,
        }
        for node in demo_road_graph.nodes.values()
    ]
    edges_list = [
        {
            "road_id": edge.road_id,
            "road_name": edge.road_name,
            "from_node": edge.from_node,
            "to_node": edge.to_node,
            "distance_km": edge.distance_km,
            "bidirectional": edge.bidirectional,
        }
        for edge in demo_road_graph.edges
    ]
    return {
        "data_label": DATA_LABEL,
        "region": demo_road_graph.region,
        "is_simulated_demo": True,
        "units": "km",
        "node_count": len(nodes_list),
        "edge_count": len(edges_list),
        "nodes": nodes_list,
        "edges": edges_list,
        "road_closures": closures,
    }


@app.post("/api/routes/safe")
def calculate_road_network_route(payload: SafeRouteRequest) -> dict[str, Any]:
    """Compute shortest, flood-safe, and alternative routes on the demonstration road graph."""
    with state_lock:
        state_closures = deepcopy(app_state.get("road_closures", {"blocked_roads": [], "blocked_nodes": []}))

    merged_roads = set(payload.blocked_roads or [])
    merged_nodes = set(payload.blocked_nodes or [])
    if payload.include_state_closures:
        merged_roads.update(state_closures.get("blocked_roads", []))
        merged_nodes.update(state_closures.get("blocked_nodes", []))

    shortest_raw = find_shortest_route(demo_road_graph, payload.start_node, payload.end_node)
    safe_raw = find_safe_route(
        demo_road_graph,
        payload.start_node,
        payload.end_node,
        blocked_roads=merged_roads,
        blocked_nodes=merged_nodes,
    )
    alts_raw = find_alternative_routes(
        demo_road_graph,
        payload.start_node,
        payload.end_node,
        blocked_roads=merged_roads,
        blocked_nodes=merged_nodes,
        max_routes=payload.max_alternatives,
    )

    shortest_enriched = _enrich_road_route(demo_road_graph, shortest_raw)
    safe_enriched = _enrich_road_route(demo_road_graph, safe_raw)
    alt_routes = [_enrich_road_route(demo_road_graph, r) for r in alts_raw.get("alternatives", [])]

    return {
        "data_label": DATA_LABEL,
        "region": demo_road_graph.region,
        "is_simulated_demo": True,
        "units": "km",
        "found": bool(safe_raw["found"]),
        "status": safe_raw["status"],
        "reason": safe_raw["reason"],
        "blocked_roads": sorted(merged_roads),
        "blocked_nodes": sorted(merged_nodes),
        "shortest_route": shortest_enriched,
        "safe_route": safe_enriched,
        "alternatives": alt_routes,
    }


@app.post("/api/hazards/evaluate")
def evaluate_hazards(payload: HazardEvaluateRequest) -> dict[str, Any]:
    """Evaluate supplied road/intersection closures against active dispatches and queue proposals."""
    effective_corr = (
        payload.correlation_id.strip()
        if payload.correlation_id and payload.correlation_id.strip()
        else f"CORR_{uuid4().hex[:12].upper()}"
    )

    with state_lock:
        dispatches_snapshot = deepcopy(app_state.get("dispatches", []))
        result = hazard_coordinator.process_hazard_update(
            {
                "hazard_id": payload.hazard_id,
                "blocked_roads": payload.blocked_roads,
                "blocked_nodes": payload.blocked_nodes,
                "reason": payload.reason,
            },
            dispatches_snapshot,
            correlation_id=effective_corr,
        )

        assessment = result.get("hazard_assessment") or {}
        app_state["road_closures"] = {
            "blocked_roads": list(assessment.get("blocked_roads", [])),
            "blocked_nodes": list(assessment.get("blocked_nodes", [])),
        }
        app_state["approval_proposals"] = [
            _enrich_proposal_for_api(p) for p in hazard_coordinator.list_all_proposals()
        ]
        app_state["last_updated"] = utc_timestamp()

        for msg in result.get("messages", []):
            if isinstance(msg, AgentMessage):
                store_agent_message(msg, state=app_state)

        affected_count = len(result.get("affected_dispatches", []))
        created_props = [_enrich_proposal_for_api(p) for p in result.get("created_proposals", [])]
        existing_props = [_enrich_proposal_for_api(p) for p in result.get("existing_proposals", [])]

        append_activity_event(
            app_state,
            "Weather Agent",
            (
                f"Evaluated road closures (roads: {assessment.get('blocked_roads', [])}, "
                f"nodes: {assessment.get('blocked_nodes', [])}): {affected_count} active dispatch(es) affected, "
                f"{len(created_props)} new proposal(s) queued (original routes preserved pending approval)."
            ),
            action="Hazard Closures Evaluated",
            event_type="Weather",
            actor_type="Automated Agent",
            status_label="Warning" if affected_count > 0 or assessment.get("has_active_closures") else "Success",
        )

        for prop in created_props:
            append_activity_event(
                app_state,
                "Orchestrator Agent",
                (
                    f"Approval proposal {prop['proposal_id']} ({prop['proposal_type']}) created for "
                    f"{prop['dispatch_id']}: {prop['reason']}"
                ),
                action="Approval Proposal Created",
                event_type="Dispatch",
                actor_type="Automated Agent",
                status_label="Warning",
                dispatch_id=prop["dispatch_id"],
            )

        recs = []
        for rec in result.get("recommendations", []):
            rec_copy = deepcopy(rec)
            if isinstance(rec_copy.get("proposed_route"), dict):
                rec_copy["proposed_route"] = _enrich_road_route(demo_road_graph, rec_copy["proposed_route"])
            if isinstance(rec_copy.get("original_route"), dict) and rec_copy["original_route"].get("node_path"):
                rec_copy["original_route"]["route_points"] = _road_path_to_route_points(
                    demo_road_graph, rec_copy["original_route"]["node_path"]
                )
            recs.append(rec_copy)

        return {
            "data_label": DATA_LABEL,
            "status": result.get("status", "ok"),
            "correlation_id": effective_corr,
            "road_closures": deepcopy(app_state["road_closures"]),
            "hazard_assessment": assessment,
            "affected_dispatches": result.get("affected_dispatches", []),
            "skipped_inactive_dispatches": result.get("skipped_inactive_dispatches", []),
            "recommendations": recs,
            "created_proposals": created_props,
            "existing_proposals": existing_props,
            "execution_applied": False,
            "messages": [
                m.model_dump(mode="json")
                for m in result.get("messages", [])
                if isinstance(m, AgentMessage)
            ],
        }


@app.get("/api/proposals")
def get_proposals(status: str | None = None) -> dict[str, Any]:
    """Return human-approval route proposals, optionally filtered by status."""
    clean_status = status.strip().lower() if status and status.strip() else None
    with state_lock:
        all_props = [_enrich_proposal_for_api(p) for p in hazard_coordinator.list_all_proposals()]

    pending_count = sum(1 for p in all_props if p.get("status") == "pending")
    if clean_status is not None:
        filtered = [p for p in all_props if str(p.get("status", "")).lower() == clean_status]
    else:
        filtered = all_props

    return {
        "data_label": DATA_LABEL,
        "count": len(filtered),
        "pending_count": pending_count,
        "proposals": filtered,
    }


@app.post("/api/proposals/{proposal_id}/approve")
def approve_proposal(
    proposal_id: str,
    payload: ProposalDecisionRequest | None = None,
) -> dict[str, Any]:
    """Approve a pending route-replan proposal and safely apply its revised route to the active dispatch."""
    reason = payload.reason if payload else None

    with state_lock:
        lookup = hazard_coordinator.get_proposal(proposal_id)
        if not lookup["found"]:
            detail_msg = f"Proposal '{proposal_id}' was not found."
            append_activity_event(
                app_state,
                "Human Operator",
                f"Proposal approval failed: {detail_msg}",
                action="Proposal Approval Rejected",
                event_type="Error",
                actor_type="Operator",
                status_label="Failed",
            )
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=detail_msg)

        prop = lookup["proposal"]
        if prop["status"] != "pending":
            detail_msg = (
                f"Proposal '{prop['proposal_id']}' is already '{prop['status']}' and cannot be approved."
            )
            append_activity_event(
                app_state,
                "Human Operator",
                detail_msg,
                action="Proposal Approval Rejected",
                event_type="Error",
                actor_type="Operator",
                status_label="Failed",
                dispatch_id=prop.get("dispatch_id"),
            )
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=detail_msg)

        if prop.get("proposal_type") == "manual_hold_no_safe_route" or not prop.get("proposed_route"):
            detail_msg = (
                f"Proposal '{prop['proposal_id']}' is a manual_hold_no_safe_route with no safe alternative route. "
                "It can be acknowledged or rejected, but cannot apply a route."
            )
            append_activity_event(
                app_state,
                "Human Operator",
                detail_msg,
                action="No-Safe-Route Approval Blocked",
                event_type="Error",
                actor_type="Operator",
                status_label="Failed",
                dispatch_id=prop.get("dispatch_id"),
            )
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=detail_msg)

        target_dispatch = next(
            (d for d in app_state.get("dispatches", []) if d["dispatch_id"] == prop["dispatch_id"]),
            None,
        )
        if target_dispatch is None:
            detail_msg = f"Target dispatch '{prop['dispatch_id']}' no longer exists."
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=detail_msg)

        if str(target_dispatch.get("status", "")).strip().lower() in INACTIVE_DISPATCH_STATUSES:
            detail_msg = (
                f"Target dispatch '{target_dispatch['dispatch_id']}' is '{target_dispatch['status']}' "
                "and is no longer active."
            )
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=detail_msg)

        proposed_route = prop["proposed_route"]
        prop_nodes = proposed_route.get("node_path", [])
        prop_roads = proposed_route.get("road_ids", [])
        if not proposed_route.get("found") or not prop_nodes:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Proposed route is incomplete and cannot be applied.",
            )

        # Ensure proposed route still avoids currently active road closures
        closures = app_state.get("road_closures", {})
        active_blocked_roads = set(closures.get("blocked_roads", []))
        active_blocked_nodes = set(closures.get("blocked_nodes", []))
        if (set(prop_roads) & active_blocked_roads) or (set(prop_nodes) & active_blocked_nodes):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Proposed route intersects newly added road closures; re-evaluate hazards first.",
            )

        revised_waypoints = _road_path_to_route_points(demo_road_graph, prop_nodes)
        if len(revised_waypoints) < 2:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Proposed road-network path lacked valid coordinate waypoints.",
            )

        dec = hazard_coordinator.approve_proposal(
            prop["proposal_id"],
            reason=reason,
            correlation_id=prop.get("correlation_id"),
        )
        if not dec["success"]:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=dec["error"])

        now = utc_timestamp()
        vehicle = next(
            (v for v in app_state.get("vehicles", []) if v["vehicle_id"] == target_dispatch.get("vehicle_id")),
            None,
        )
        # Preserve vehicle's current coordinate as revised route origin to avoid teleporting.
        if vehicle is not None and target_dispatch.get("status") == "In Transit":
            cur_pt = [round(float(vehicle["latitude"]), 5), round(float(vehicle["longitude"]), 5)]
            first_pt = revised_waypoints[0]
            if abs(cur_pt[0] - first_pt[0]) > 1e-4 or abs(cur_pt[1] - first_pt[1]) > 1e-4:
                revised_waypoints.insert(0, cur_pt)

        avoided = sorted(
            set(prop.get("hazard_info", {}).get("blocked_roads", []))
            | set(prop.get("hazard_info", {}).get("blocked_nodes", []))
        )
        new_dist_km = float(proposed_route.get("total_distance_km", 0.0))

        target_dispatch["route_points"] = revised_waypoints
        target_dispatch["road_ids"] = list(prop_roads)
        target_dispatch["node_path"] = list(prop_nodes)
        target_dispatch["distance_km"] = new_dist_km
        target_dispatch["route_step_index"] = 0
        target_dispatch["total_steps"] = max(1, len(revised_waypoints) - 1)
        target_dispatch["flood_avoidance_applied"] = True
        target_dispatch["avoided_zones"] = avoided
        target_dispatch["route_mode"] = "road_graph"
        target_dispatch["route_summary"] = (
            f"Human-approved safe detour ({' -> '.join(prop_nodes)}, {new_dist_km} km)"
        )
        target_dispatch["updated_at"] = now

        if vehicle is not None:
            vehicle["last_updated"] = now

        updated_prop = _enrich_proposal_for_api(dec["proposal"])
        updated_prop["execution_applied"] = True
        app_state["approval_proposals"] = [
            _enrich_proposal_for_api(p) for p in hazard_coordinator.list_all_proposals()
        ]
        app_state["last_updated"] = now

        for msg in dec.get("messages", []):
            if isinstance(msg, AgentMessage):
                store_agent_message(msg, state=app_state)

        append_activity_event(
            app_state,
            "Human Operator",
            (
                f"Approved proposal {prop['proposal_id']} for {target_dispatch['dispatch_id']}: "
                f"applied safe route {' -> '.join(prop_nodes)} ({new_dist_km} km)."
            ),
            now,
            action="Route Proposal Approved",
            event_type="Dispatch",
            actor_type="Operator",
            status_label="Success",
            request_id=target_dispatch.get("request_id"),
            vehicle_id=target_dispatch.get("vehicle_id"),
            dispatch_id=target_dispatch.get("dispatch_id"),
            warehouse_id=target_dispatch.get("warehouse_id"),
        )

        return {
            "message": f"Proposal {prop['proposal_id']} approved and safe route applied to {target_dispatch['dispatch_id']}.",
            "data_label": DATA_LABEL,
            "route_applied": True,
            "proposal": updated_prop,
            "dispatch": deepcopy(target_dispatch),
            "vehicle": deepcopy(vehicle) if vehicle else None,
        }


@app.post("/api/proposals/{proposal_id}/reject")
def reject_proposal(
    proposal_id: str,
    payload: ProposalDecisionRequest | None = None,
) -> dict[str, Any]:
    """Reject a pending proposal and keep the original dispatch route completely unchanged."""
    reason = payload.reason if payload else None

    with state_lock:
        lookup = hazard_coordinator.get_proposal(proposal_id)
        if not lookup["found"]:
            detail_msg = f"Proposal '{proposal_id}' was not found."
            append_activity_event(
                app_state,
                "Human Operator",
                f"Proposal rejection failed: {detail_msg}",
                action="Proposal Rejection Failed",
                event_type="Error",
                actor_type="Operator",
                status_label="Failed",
            )
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=detail_msg)

        prop = lookup["proposal"]
        if prop["status"] != "pending":
            detail_msg = (
                f"Proposal '{prop['proposal_id']}' is already '{prop['status']}' and cannot be rejected."
            )
            append_activity_event(
                app_state,
                "Human Operator",
                detail_msg,
                action="Proposal Rejection Rejected",
                event_type="Error",
                actor_type="Operator",
                status_label="Failed",
                dispatch_id=prop.get("dispatch_id"),
            )
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=detail_msg)

        dec = hazard_coordinator.reject_proposal(
            prop["proposal_id"],
            reason=reason,
            correlation_id=prop.get("correlation_id"),
        )
        if not dec["success"]:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=dec["error"])

        now = utc_timestamp()
        app_state["approval_proposals"] = [
            _enrich_proposal_for_api(p) for p in hazard_coordinator.list_all_proposals()
        ]
        app_state["last_updated"] = now

        for msg in dec.get("messages", []):
            if isinstance(msg, AgentMessage):
                store_agent_message(msg, state=app_state)

        target_dispatch = next(
            (d for d in app_state.get("dispatches", []) if d["dispatch_id"] == prop["dispatch_id"]),
            None,
        )
        append_activity_event(
            app_state,
            "Human Operator",
            (
                f"Rejected proposal {prop['proposal_id']} for {prop['dispatch_id']}: "
                "original dispatch route preserved."
            ),
            now,
            action="Route Proposal Rejected",
            event_type="Dispatch",
            actor_type="Operator",
            status_label="Warning",
            request_id=target_dispatch.get("request_id") if target_dispatch else None,
            vehicle_id=target_dispatch.get("vehicle_id") if target_dispatch else None,
            dispatch_id=prop.get("dispatch_id"),
        )

        return {
            "message": f"Proposal {prop['proposal_id']} rejected; original route preserved.",
            "data_label": DATA_LABEL,
            "route_applied": False,
            "proposal": _enrich_proposal_for_api(dec["proposal"]),
            "dispatch": deepcopy(target_dispatch) if target_dispatch else None,
        }


@app.post("/api/proposals/{proposal_id}/acknowledge")
def acknowledge_manual_hold_proposal(
    proposal_id: str,
    payload: ProposalDecisionRequest | None = None,
) -> dict[str, Any]:
    """Acknowledge a manual_hold_no_safe_route proposal without modifying any dispatch route."""
    reason = payload.reason if payload else None

    with state_lock:
        lookup = hazard_coordinator.get_proposal(proposal_id)
        if not lookup["found"]:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Proposal '{proposal_id}' was not found.",
            )
        prop = lookup["proposal"]
        if prop["status"] != "pending":
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Proposal '{prop['proposal_id']}' is already '{prop['status']}' and cannot be acknowledged.",
            )
        if prop.get("proposal_type") != "manual_hold_no_safe_route":
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Only manual_hold_no_safe_route proposals use /acknowledge; use /approve or /reject.",
            )

        dec = hazard_coordinator._decide_proposal(
            prop["proposal_id"],
            target_status="acknowledged",
            reason=reason or "Manual hold acknowledged; convoy held safely.",
            correlation_id=prop.get("correlation_id"),
        )
        if not dec["success"]:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=dec["error"])

        now = utc_timestamp()
        app_state["approval_proposals"] = [
            _enrich_proposal_for_api(p) for p in hazard_coordinator.list_all_proposals()
        ]
        app_state["last_updated"] = now

        for msg in dec.get("messages", []):
            if isinstance(msg, AgentMessage):
                store_agent_message(msg, state=app_state)

        append_activity_event(
            app_state,
            "Human Operator",
            f"Acknowledged manual hold proposal {prop['proposal_id']} for {prop['dispatch_id']} (no route applied).",
            now,
            action="Manual Hold Acknowledged",
            event_type="Dispatch",
            actor_type="Operator",
            status_label="Warning",
            dispatch_id=prop.get("dispatch_id"),
        )

        return {
            "message": f"Manual hold proposal {prop['proposal_id']} acknowledged; no route applied.",
            "data_label": DATA_LABEL,
            "route_applied": False,
            "proposal": _enrich_proposal_for_api(dec["proposal"]),
        }


@app.post("/api/reset")
def reset_state() -> dict[str, Any]:
    """Restore the initial simulated demo state."""
    with state_lock:
        app_state.clear()
        app_state.update(create_initial_state())
        sync_warehouse_aggregates(app_state)
        _reset_runtime_coordinators_unlocked()
        snapshot = deepcopy(app_state)
        snapshot["requests"] = attach_request_availability(
            snapshot["requests"], snapshot["inventory_items"]
        )
        snapshot["inventory_summary"] = build_inventory_summary(snapshot)
        snapshot["summary"] = compute_summary(snapshot)
        return {
            "message": "Application state reset to initial simulated demo data.",
            "state": snapshot,
        }


def main() -> None:
    host = os.environ.get("HOST", "0.0.0.0")
    port = int(os.environ.get("PORT", "8000"))
    print(f"Relief Control Tower FastAPI server starting on http://{host}:{port} (local: http://localhost:{port})")
    uvicorn.run(app, host=host, port=port)


if __name__ == "__main__":
    main()
