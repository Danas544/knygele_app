"""fakes.py - GitHub, as far as the copy of the book needs it: one private repository with one file, and a history"""
import base64
import hashlib
import json
import threading
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

KEY = "github_pat_" + "x1Y_" * 20
REPO = "Zmogus/knygele-duomenys"


def sha(b): return hashlib.sha1(b"blob %d\0" % len(b) + b).hexdigest()


class GitHub:
    def __init__(self):
        self.file, self.history, self.asked, self.private, self.write, self.swallow, self.down = None, [], [], True, True, False, False
        self.key, self.refresh, self.device, self.ok, self.lasts, self.error, self.repos, self.codes, self.renewed = KEY, None, None, False, None, None, [{"name": "knygele-duomenys", "full_name": REPO, "private": True}], 0, 0
        self.client = "test"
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
                if self.headers.get("Authorization") != "Bearer " + hub.key: return self.say(401, {"message": "Bad credentials"})
                if self.path == "/user/installations": return self.say(200, {"total_count": 1, "installations": [{"id": 77}]} if hub.repos else {"total_count": 0, "installations": []})
                if self.path.startswith("/user/installations/77/repositories"): return self.say(200, {"total_count": len(hub.repos), "repositories": hub.repos})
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

            def give(self):
                o = {"access_token": hub.key, "token_type": "bearer", "scope": ""}
                if hub.lasts is not None: hub.refresh = "ghr_" + sha(hub.key.encode()); o.update(expires_in=hub.lasts, refresh_token=hub.refresh, refresh_token_expires_in=15897600)
                self.say(200, o)

            def do_POST(self):
                f = dict(urllib.parse.parse_qsl(self.rfile.read(int(self.headers["Content-Length"])).decode())); hub.asked.append(("POST", self.path))
                if hub.down: return self.say(503, {})
                if self.headers["Accept"] != "application/json" or not f.get("client_id") or (hub.client and f["client_id"] != hub.client): return self.say(404, {"error": "Not Found"})
                if self.path == "/login/device/code": hub.codes += 1; hub.device = "d%039d" % hub.codes; return self.say(200, {"device_code": hub.device, "user_code": "WDJB-%04d" % hub.codes, "verification_uri": "https://github.com/login/device", "expires_in": 900, "interval": 1})
                if f["grant_type"] == "refresh_token":
                    if f["refresh_token"] != hub.refresh: return self.say(200, {"error": "bad_refresh_token"})
                    hub.renewed += 1; hub.key = "ghu_%036d" % hub.renewed; return self.give()
                if hub.error: e, hub.error = hub.error, None; return self.say(200, {"error": e})
                if f["device_code"] != hub.device: return self.say(200, {"error": "incorrect_device_code"})
                if not hub.ok: return self.say(200, {"error": "authorization_pending"})
                hub.device = None; self.give()

            def do_GET(self): self.go(False)
            def do_PUT(self): self.go(True)
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), H)
        self.url = "http://127.0.0.1:%d" % self.server.server_address[1]
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
