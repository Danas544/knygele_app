"""fakes.py - GitHub, as far as the copy of the book needs it: one private repository with one file, and a history"""
import base64
import hashlib
import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

KEY = "github_pat_" + "x1Y_" * 20
REPO = "Zmogus/knygele-duomenys"


def sha(b): return hashlib.sha1(b"blob %d\0" % len(b) + b).hexdigest()


class GitHub:
    def __init__(self):
        self.file, self.history, self.asked, self.private, self.write, self.swallow, self.down = None, [], [], True, True, False, False
        hub = self

        class H(BaseHTTPRequestHandler):
            def log_message(self, *_): pass

            def say(self, code, o):
                b = json.dumps(o).encode()
                self.send_response(code); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)

            def go(self, put):
                body = self.rfile.read(int(self.headers.get("Content-Length") or 0))
                hub.asked.append((self.command, self.path))
                if hub.down: return self.say(503, {})
                if self.headers.get("Authorization") != "Bearer " + KEY: return self.say(401, {"message": "Bad credentials"})
                if not self.path.startswith("/repos/" + REPO): return self.say(404, {"message": "Not Found"})
                if self.path == "/repos/" + REPO: return self.say(200, {"full_name": REPO, "private": hub.private, "owner": {"login": "x"}})
                if self.path != "/repos/" + REPO + "/contents/automobilis.json": return self.say(404, {})
                if not put:
                    if hub.file is None: return self.say(404, {"message": "Not Found"})
                    return self.say(200, {"sha": sha(hub.file), "encoding": "base64", "content": base64.encodebytes(hub.file).decode()})
                if not hub.write: return self.say(403, {"message": "Resource not accessible by personal access token"})
                o = json.loads(body)
                if hub.file is not None and "sha" not in o: return self.say(422, {"message": "\"sha\" wasn't supplied."})
                if hub.file is not None and o["sha"] != sha(hub.file): return self.say(409, {"message": "does not match"})
                new = hub.file is None
                hub.file = base64.b64decode(o["content"], validate=True); hub.history.append(hub.file)
                if hub.swallow: hub.swallow = False; self.connection.close(); return
                self.say(201 if new else 200, {"content": {"sha": sha(hub.file)}})

            def do_GET(self): self.go(False)
            def do_PUT(self): self.go(True)
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), H)
        self.url = "http://127.0.0.1:%d" % self.server.server_address[1]
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
