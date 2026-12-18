"""Vercel serverless function for Ask the Ledger: POST /api/ask with {"question": "..."}.

Off unless "ask" is true in features.json at the project root (the same switch that shows or
hides Ask on the pages; see data/features.py). While it is off, every question is refused
before the model is called. Also needs the ANTHROPIC_API_KEY environment variable in Vercel;
without it, the page shows a friendly "not set up yet" message instead of calling the API.
Set LEDGER_DISABLED=1 to turn the feature off without a redeploy of code.
"""
import json
import os
import sys
import time
from http.server import BaseHTTPRequestHandler

ROOT = os.path.join(os.path.dirname(__file__), "..")
sys.path.insert(0, ROOT)
FEATURES = os.path.join(ROOT, "features.json")

MAX_QUESTION_CHARS = 300
RATE_LIMIT = 10          # questions per visitor...
RATE_WINDOW = 60 * 60    # ...per hour. Best effort: each serverless instance keeps its own count.
_recent = {}


def ask_enabled():
    """True only when features.json says "ask": true. A missing or broken file means off."""
    try:
        with open(FEATURES) as f:
            return json.load(f).get("ask") is True
    except (OSError, ValueError, AttributeError):
        return False


def _rate_limited(ip):
    now = time.time()
    hits = [t for t in _recent.get(ip, []) if now - t < RATE_WINDOW]
    limited = len(hits) >= RATE_LIMIT
    if not limited:
        hits.append(now)
    _recent[ip] = hits
    return limited


class handler(BaseHTTPRequestHandler):
    def _send(self, status, body):
        data = json.dumps(body).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        self._send(405, {"error": "method_not_allowed", "message": "Send a POST with a question."})

    def do_POST(self):
        if not ask_enabled():
            return self._send(503, {"error": "disabled", "message": "Ask the Ledger is coming soon."})
        if os.environ.get("LEDGER_DISABLED") == "1" or not os.environ.get("ANTHROPIC_API_KEY"):
            return self._send(503, {"error": "not_configured", "message": "Ask the Ledger isn't switched on yet."})

        try:
            length = min(int(self.headers.get("Content-Length") or 0), 10_000)
            body = json.loads(self.rfile.read(length) or b"{}")
            question = str(body.get("question", "")).strip()
        except (ValueError, AttributeError):
            return self._send(400, {"error": "bad_request", "message": "Send JSON like {\"question\": \"...\"}."})
        if not question:
            return self._send(400, {"error": "empty", "message": "Type a question first."})
        if len(question) > MAX_QUESTION_CHARS:
            return self._send(400, {"error": "too_long", "message": f"Keep questions under {MAX_QUESTION_CHARS} characters."})

        ip = (self.headers.get("x-forwarded-for") or "").split(",")[0].strip() or "unknown"
        if _rate_limited(ip):
            return self._send(429, {"error": "rate_limited", "message": "That's a lot of questions. Try again in a little while."})

        from ledger_qa import answer
        try:
            result = answer(question)
        except Exception as exc:  # network or API error: don't leak details to visitors
            print(f"ask error: {type(exc).__name__}: {exc}", file=sys.stderr)
            return self._send(502, {"error": "upstream", "message": "Something went wrong reaching the model. Please try again."})

        print(json.dumps({"q_chars": len(question), "status": result["status"], "declined": result["declined"],
                          "tools": len(result["tool_calls"]), "cost_usd": result["cost_usd"],
                          "model": result["model"], "seconds": result["seconds"]}), file=sys.stderr)
        self._send(200, {k: result[k] for k in ("answer", "declined", "sources", "status")})
