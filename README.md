# Relief Control Tower

AI-powered emergency relief logistics and coordination platform designed to support flood response through multi-agent collaboration, weather monitoring, safe routing, inventory management, and human-approved decisions.

## Features

- **Dashboard:** Emergency overview, KPIs, priority requests, and activity.
- **Live Map:** Interactive Leaflet and OpenStreetMap map with simulated vehicles, warehouses, camps, and flood zones.
- **Requests:** Emergency request creation and deterministic triage.
- **Inventory:** Warehouse stock management, restocking, and low-stock alerts.
- **Vehicles & Dispatch:** Vehicle assignment, delivery tracking, and route management.
- **Weather Monitoring:** Open-Meteo integration with simulated fallback and unavailable states.
- **Multi-Agent Coordination:** Six specialized agents for weather, fleet, inventory, demand, routing, and orchestration.
- **Road Network:** Demonstration road graph and flood-aware safe routing.
- **Human Approval:** Operators review and approve or reject proposed route changes.
- **Activity Log:** Structured operational and agent events.

## Technology Stack

- Frontend: HTML, CSS, JavaScript
- Backend: Python, FastAPI, Uvicorn
- Mapping: Leaflet, OpenStreetMap
- Weather: Open-Meteo
- Routing: Python-based road graph and shortest-path algorithms

## Project Files

- `index.html` — Frontend structure.
- `style.css` — Responsive application styling.
- `script.js` — Frontend interactions and API integration.
- `server.py` — FastAPI application and API endpoints.
- `agent_messages.py` — Structured inter-agent message protocol.
- `agents.py` — Six specialized relief agents.
- `road_network.py` — Demonstration road graph and safe-routing algorithms.
- `weather_service.py` — Weather retrieval, caching, and fallback handling.
- `response_coordinator.py` — Hazard response proposals and human approval workflows.
- `requirements.txt` — Python dependencies.

## Run Locally

Install dependencies:

```bash
pip install -r requirements.txt
```

Start the application:

```bash
python server.py
```

Open:

`http://localhost:8000`

## Important Notes

- Vehicle GPS is simulated.
- The road graph is a Nagpur demonstration network, not nationwide live road coverage.
- Weather fallback data is explicitly identified as simulated.
- Route changes require explicit human approval.
- Core logistics functionality does not depend on a paid AI API.
- Application state is stored in memory and resets when the backend restarts.

## Project Purpose

Relief Control Tower demonstrates how multi-agent collaboration and deterministic logistics algorithms can support emergency relief coordination, improve resource allocation, and assist human operators during disaster response.
