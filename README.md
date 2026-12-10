# Relief Control Tower

A clean, beginner-friendly emergency relief management website built with plain HTML, CSS, and JavaScript.

## Project Files

- `index.html` — Structure of the sidebar, Dashboard, and placeholder pages.
- `style.css` — Light theme styling with dark-blue text, teal accents, and desktop/mobile responsive layout.
- `script.js` — Client-side navigation between the six pages, Dashboard button messages, Live Map setup, and mobile menu toggle.
- `server.py` — Simple local HTTP server using Python's built-in library so the site can be opened at `http://localhost:8000`.
- `README.md` — Project overview and instructions.

## How to Open

To load OpenStreetMap tiles properly (browsers do not send a `Referer` header when opening `file://` directly), run the local server:

1. Open a terminal in the `Relief Control Tower` folder.
2. Run:
   ```bash
   python server.py
   ```
   (Or run `python -m http.server 8000`.)
3. Open `http://localhost:8000` in your browser.

## Included Sections

- **Dashboard** (`Emergency Overview`) — Summary cards, sample demo requests/activity panels, and interactive `Refresh` and `Simulate Flood` buttons.
- **Live Map** — Interactive Leaflet + OpenStreetMap India view with simulated vehicles, warehouses, relief camps, and flood zones.
- **Requests** — Placeholder for emergency supply requests.
- **Inventory** — Placeholder for warehouse supplies.
- **Vehicles** — Placeholder for vehicle fleet availability and delivery info.
- **Activity Log** — Placeholder for emergency response agent actions.
