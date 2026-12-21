"""Living Portraits. Standard-library local controller."""
import base64
import json
import mimetypes
import os
import secrets
import sys
import threading
import time
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import traceback

sys.path.insert(0, str(Path(__file__).resolve().parent))
import engine

TOKEN = secrets.token_urlsafe(32)
LOCK = threading.Lock()
CANCEL = threading.Event()
STATE = dict(stage="Ready", busy=False, result=None, error=None, start=None)
DEMO = "--interface-only" in sys.argv


def update(stage):
    with LOCK:
        STATE["stage"] = stage


def run(payload):
    result = problem = None
    try:
        result = engine.render(*payload, update, CANCEL)
    except Exception as e:
        traceback.print_exc()
        problem = str(e) if isinstance(e, RuntimeError) else "Engine connection lost. Check engine.log and restart."
    finally:
        with LOCK:
            STATE.update(stage="Failed" if problem else ("Complete" if result else "Cancelled"),
                         busy=False, result=result, error=problem)


def validate(body):
    prompt = body["prompt"].strip()
    preset = body["preset"]
    if not prompt or len(prompt) > 1500 or preset not in engine.PRESETS:
        raise ValueError
    image = base64.b64decode(body["image"], validate=True)
    if not image.startswith(b"\x89PNG\r\n\x1a\n") or len(image) < 33:
        raise ValueError
    w, h = engine.PRESETS[preset][:2]
    if body["vertical"] is True:
        h, w = w, h
    if int.from_bytes(image[16:20], "big") != w or int.from_bytes(image[20:24], "big") != h:
        raise ValueError
    return image, prompt, preset, body["vertical"] is True


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def send(self, data, status=200, mime="application/json"):
        if not isinstance(data, bytes):
            data = json.dumps(data).encode()
        self.send_response(status)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy", "default-src 'self'; img-src 'self' blob:; frame-ancestors 'none'; object-src 'none'")
        self.end_headers()
        self.wfile.write(data)

    def allowed(self):
        return self.headers.get("Host") == "127.0.0.1:" + str(self.server.server_port)

    def do_GET(self):
        if not self.allowed():
            return self.send({}, 403)
        if self.path == "/status":
            with LOCK:
                snapshot = dict(STATE, demo=DEMO, presets=engine.PRESETS)
            return self.send(snapshot)
        if self.path in ("/", "/app.js", "/style.css"):
            path = engine.ROOT / "ui" / ("index.html" if self.path == "/" else self.path[1:])
            mime = {".html": "text/html", ".js": "text/javascript", ".css": "text/css"}[path.suffix]
            return self.send(path.read_bytes().replace(b"__TOKEN__", TOKEN.encode()), mime=mime+"; charset=utf-8")
        if STATE["result"] and self.path == "/clip/" + STATE["result"]:
            return self.send((engine.ROOT / "Clips" / STATE["result"]).read_bytes(), mime="video/mp4")
        self.send({}, 404)

    def do_POST(self):
        if not self.allowed() or self.headers.get("X-Portrait") != TOKEN:
            return self.send({}, 403)
        if self.path == "/cancel":
            CANCEL.set()
            return self.send({})
        if self.path == "/exit":
            CANCEL.set()
            self.send({})
            threading.Thread(target=self.server.shutdown).start()
            return
        if self.path != "/render" or DEMO:
            return self.send({}, 403)
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 < size < 4000000:
                raise ValueError
            payload = validate(json.loads(self.rfile.read(size)))
        except (ValueError, TypeError, KeyError, AttributeError):
            return self.send({"error": "Check the image and motion description."}, 400)
        with LOCK:
            if STATE["busy"]:
                return self.send({"error": "Already rendering."}, 409)
            CANCEL.clear()
            STATE.update(busy=True, start=time.time(), error=None, result=None, stage="Starting")
        threading.Thread(target=run, args=(payload,), daemon=True).start()
        self.send({}, 202)


def main():
    proc = None
    with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
        try:
            if not DEMO:
                print("Starting the local video engine…", flush=True)
                proc = engine.boot()
            url = f"http://127.0.0.1:{server.server_port}/"
            print(url, flush=True)
            if "--no-browser" not in sys.argv:
                if os.name == "nt":
                    os.startfile(url)
                else:
                    webbrowser.open(url)
            server.serve_forever()
        except KeyboardInterrupt:
            pass
        finally:
            CANCEL.set()
            if proc:
                proc.terminate()
                try:
                    proc.wait(timeout=10)
                except Exception:
                    proc.kill()


if __name__ == "__main__":
    main()
