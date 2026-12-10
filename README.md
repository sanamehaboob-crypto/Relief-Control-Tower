# Relief Control Tower

A clean, beginner-friendly emergency relief management website built with plain HTML, CSS, and JavaScript.

## Project Files

- `index.html` — Structure of the sidebar, Dashboard, and placeholder pages.
- `style.css` — Light theme styling with dark-blue text, teal accents, and desktop/mobile responsive layout.
- `script.js` — Client-side navigation between the six pages, Dashboard button messages, Live Map setup, and mobile menu toggle.
- `server.py` — Lightweight FastAPI + Uvicorn backend serving the frontend and simulated demo REST API endpoints (binds `0.0.0.0` and reads `PORT` for Cloud Run).
- `requirements.txt` — Minimal Python dependencies (`fastapi`, `uvicorn`).
- `README.md` — Project overview and instructions.

## How to Run

1. Open a terminal in the `Relief Control Tower` folder.
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Start the FastAPI server:
   ```bash
   python server.py
   ```
   (Or run `uvicorn server:app --host 0.0.0.0 --port 8000`.)
4. Open `http://localhost:8000` in your browser.

## Backend API Endpoints

- `GET /health` — Backend health and status.
- `GET /api/state` — Unified simulated application state.
- `POST /api/requests` — Validate and record a new relief request with deterministic priority.
- `POST /api/simulate-flood` — Activate a controlled simulated flood scenario.
- `POST /api/reset` — Restore the initial simulated demo state.

## Included Sections

- **Dashboard** (`Emergency Overview`) — Summary cards, sample demo requests/activity panels, and interactive `Refresh` and `Simulate Flood` buttons.
- **Live Map** — Interactive Leaflet + OpenStreetMap India view with simulated vehicles, warehouses, relief camps, and flood zones.
- **Requests** — Placeholder for emergency supply requests.
- **Inventory** — Placeholder for warehouse supplies.
- **Vehicles** — Placeholder for vehicle fleet availability and delivery info.
- **Activity Log** — Placeholder for emergency response agent actions.
