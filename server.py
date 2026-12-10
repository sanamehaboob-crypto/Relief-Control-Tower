"""Simple local HTTP server for Relief Control Tower.

Serves the static files over http://localhost:8000 so browsers send a valid
Referer header when requesting OpenStreetMap tiles (file:// omits Referer).
"""

from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

HOST = "127.0.0.1"
PORT = 8000
ROOT_DIR = Path(__file__).resolve().parent


class ReusableThreadingHTTPServer(ThreadingHTTPServer):
    allow_reuse_address = True


def main() -> None:
    handler = partial(SimpleHTTPRequestHandler, directory=str(ROOT_DIR))
    with ReusableThreadingHTTPServer((HOST, PORT), handler) as server:
        print(f"Relief Control Tower running at http://localhost:{PORT}")
        print("Press Ctrl+C to stop the server.")
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            print("\nServer stopped.")


if __name__ == "__main__":
    main()
