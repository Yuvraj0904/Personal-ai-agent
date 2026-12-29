"""Run with python web_app.py. Single-user, loopback-only web interface."""
import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Lock

from main import execute_tool, run_turn
from schemas import NoteInput
from tools import NOTES_FILE

WEB = Path(__file__).with_name("web")
STATIC = {"/": ("index.html", "text/html"), "/app.js": ("app.js", "text/javascript"),
          "/style.css": ("style.css", "text/css"), "/dusk.webp": ("dusk.webp", "image/webp"),
          "/display.ttf": ("display.ttf", "font/ttf"), "/italic.ttf": ("italic.ttf", "font/ttf")}
lock = Lock()


def field(data, key, limit):
    value = data.get(key)
    if not isinstance(value, str) or not value.strip() or len(value) > limit:
        raise ValueError
    return value.strip()


def dispatch(path, data):
    if not isinstance(data, dict):
        raise ValueError
    if path == "/api/note":
        note = NoteInput(title=field(data, "title", 120), content=field(data, "content", 4000))
        if execute_tool("save_note", note) != "Note saved successfully.":
            raise OSError
        return {"saved": True}
    if path != "/api/chat":
        raise ValueError
    mode = data.get("tool", "auto")
    query = field(data, "query", 4000)
    if mode in ("calculate", "get_current_datetime", "get_weather", "web_search"):
        answer = str(execute_tool(mode, query))
        return {"answer": answer, "steps": [{"name": mode, "result": answer}], "warnings": []}
    if mode != "auto":
        raise ValueError
    if not os.getenv("GEMINI_API_KEY"):
        return {"error": "Set GEMINI_API_KEY in .env and restart the server. Direct tools are still available."}
    previous = data.get("history", [])
    if not isinstance(previous, list) or len(previous) > 20:
        raise ValueError
    history = []
    for i, item in enumerate(previous):
        role = "assistant" if i % 2 else "user"
        if not isinstance(item, dict) or item.get("role") != role:
            raise ValueError
        history.append({"role": role, "content": field(item, "content", 6000)})
    if len(history) % 2:
        raise ValueError
    return run_turn(query, history, data.get("memory") is True)


class Handler(BaseHTTPRequestHandler):
    def reply(self, value, status=200, mime="application/json"):
        body = value if isinstance(value, bytes) else json.dumps(value).encode()
        self.send_response(status)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy", "default-src 'self'; object-src 'none'; frame-ancestors 'none'; base-uri 'none'; style-src 'self' 'unsafe-inline'")
        self.end_headers()
        self.wfile.write(body)

    def allowed(self):
        host = self.headers.get("Host")
        port = self.server.server_port
        return host in (f"127.0.0.1:{port}", f"localhost:{port}") and (
            self.headers.get("Origin") in (None, f"http://{host}")
        )

    def do_GET(self):
        if not self.allowed():
            return self.reply({}, 403)
        if self.path in STATIC:
            name, mime = STATIC[self.path]
            return self.reply((WEB / name).read_bytes(), mime=mime)
        if self.path == "/api/status":
            return self.reply({"configured": bool(os.getenv("GEMINI_API_KEY"))})
        if self.path == "/api/notes":
            try:
                items = json.loads(NOTES_FILE.read_text(encoding="utf8")) if NOTES_FILE.exists() else []
                if not isinstance(items, list):
                    raise ValueError
                return self.reply({"notes": items[::-1]})
            except (OSError, ValueError):
                return self.reply({"error": "Could not read notes.json."}, 500)
        self.reply({}, 404)

    def do_POST(self):
        if not self.allowed() or self.headers.get_content_type() != "application/json":
            return self.reply({}, 403)
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 < size <= 512000:
                raise ValueError
            data = json.loads(self.rfile.read(size))
            with lock:
                result = dispatch(self.path, data)
        except (ValueError, RecursionError):
            return self.reply({"error": "Check the input and try again."}, 400)
        except Exception:
            return self.reply({"error": "Unable to complete the request. Check the local server."}, 500)
        self.reply(result)


if __name__ == "__main__":
    with ThreadingHTTPServer(("127.0.0.1", 8765), Handler) as server:
        print("Afterglow  ·  http://127.0.0.1:8765", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
