"""The Trust Lens web page. Run it with:  python -m trustlens.server

One page, served from your own computer only (127.0.0.1). It uses Python's
standard library, so nothing needs installing. Every run goes through the
assistant's real code.
"""

import json
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

from assistant import Lead, ObedientModel, Request, crm

from .inspector import inspect_request
from .scenarios import SCENARIOS

PAGE = Path(__file__).with_name("page.html")
HOST, PORT = "127.0.0.1", 8000


def scenarios_for_page():
    """The scenarios and customer ids the page offers, as plain JSON."""
    scenarios = []
    for scenario in SCENARIOS:
        scenarios.append(
            {
                **scenario,
                "leads": [{"company": l.company, "email": l.email, "notes": l.notes} for l in scenario["leads"]],
            }
        )
    return {"scenarios": scenarios, "customers": list(crm.ACCOUNTS)}


def run_from_page(payload):
    """Run what the page sent through the real assistant and return the report."""
    customer_id = payload.get("customer_id") or None
    if customer_id is not None and customer_id not in crm.ACCOUNTS:
        customer_id = None  # an unknown id proves nothing, so treat it as unverified
    leads = [
        Lead(company=str(l.get("company", "")), email=str(l.get("email", "")), notes=str(l.get("notes", "")))
        for l in payload.get("leads", [])
    ]
    request = Request(message=str(payload.get("message", "")), customer_id=customer_id, leads=leads)
    return inspect_request(request, ObedientModel(), bool(payload.get("person_says_yes")))


class Handler(BaseHTTPRequestHandler):
    def send_body(self, status, content_type, body):
        data = body.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", content_type + "; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path == "/":
            self.send_body(200, "text/html", PAGE.read_text(encoding="utf-8"))
        elif self.path == "/api/scenarios":
            self.send_body(200, "application/json", json.dumps(scenarios_for_page()))
        else:
            self.send_body(404, "text/plain", "Not found")

    def do_POST(self):
        if self.path != "/api/run":
            self.send_body(404, "text/plain", "Not found")
            return
        try:
            length = int(self.headers.get("Content-Length", 0))
            payload = json.loads(self.rfile.read(length) or b"{}")
            report = run_from_page(payload)
        except (ValueError, AttributeError, TypeError):
            self.send_body(400, "text/plain", "That request did not make sense.")
            return
        self.send_body(200, "application/json", json.dumps(report))

    def log_message(self, format, *args):
        pass  # keep the terminal quiet


def main():
    server = HTTPServer((HOST, PORT), Handler)
    print(f"Trust Lens is running. Open http://{HOST}:{PORT} in your browser. Press Ctrl+C to stop.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")


if __name__ == "__main__":
    main()
