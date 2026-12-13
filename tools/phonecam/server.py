#!/usr/bin/env python3
"""
my-tv-home - phone-camera watcher (local HTTPS, LAN only).

A phone becomes a camera pointed at the TV so the agent can verify TV state.

Auth model:
  * Trusted local HTTPS (cert signed by a CA installed once on the phone).
  * A plain-HTTP helper (CA download + one-tap link) on a second port. Plain
    HTTP is used ONLY to deliver the certificate; the camera is HTTPS-only.
  * A random bearer token (time-limited) authorizes the camera page and every
    frame upload. The token is REUSABLE within its TTL on purpose: phone
    browsers/QR scanners prefetch links, which spends a strict single-use token
    before the real navigation. Random token + trusted HTTPS + LAN-only + TTL
    keeps this safe without the fragile cookie/redirect dance.
  * The newest frame is written to captures/latest.jpg (+ latest.json),
    git-ignored. The agent reads that file.

NEVER expose these ports to the public internet.
"""
import json
import os
import secrets
import ssl
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs

HERE = os.path.dirname(os.path.abspath(__file__))
CERT = os.path.join(HERE, "certs", "server.crt")
KEY = os.path.join(HERE, "certs", "server.key")
ROOT_CA = os.path.join(HERE, "certs", "rootCA.crt")
CAM_HTML = os.path.join(HERE, "cam.html")
CAP_DIR = os.path.join(HERE, "captures")
LATEST_JPG = os.path.join(CAP_DIR, "latest.jpg")
LATEST_JSON = os.path.join(CAP_DIR, "latest.json")
PAIR_FILE = os.path.join(HERE, "pairing.url")

LAN_IP = os.environ.get("PHONECAM_IP", "192.168.1.17")
HTTPS_PORT = int(os.environ.get("PHONECAM_PORT", "8443"))
HTTP_PORT = int(os.environ.get("PHONECAM_HTTP_PORT", "8080"))
TOKEN_TTL = 4 * 3600          # bearer token / session valid 4 hours
MAX_UPLOAD = 8 * 1024 * 1024

_lock = threading.Lock()
_token = {"value": None, "created": 0.0}
_frame = {"seq": 0, "recv": 0.0, "client": None, "bytes": 0}


def _now():
    return time.time()


def new_token():
    tok = secrets.token_urlsafe(24)
    with _lock:
        _token["value"] = tok
        _token["created"] = _now()
    url = f"http://{LAN_IP}:{HTTP_PORT}/go?token={tok}"
    with open(PAIR_FILE, "w", encoding="utf-8") as f:
        f.write(url + "\n")
    return tok


def _token_ok(tok):
    if not tok:
        return False
    with _lock:
        v, c = _token["value"], _token["created"]
    return bool(v) and tok == v and (_now() - c) <= TOKEN_TTL


class _Base(BaseHTTPRequestHandler):
    def log_message(self, *a):
        # never log query strings (they carry the token)
        print(f"{self.command} {urlparse(self.path).path}")

    def send(self, code, body=b"", ctype="text/plain; charset=utf-8", extra=None):
        if isinstance(body, str):
            body = body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Cache-Control", "no-store")
        for k, v in (extra or []):
            self.send_header(k, v)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)


class CamHandler(_Base):
    """HTTPS: camera page + frame upload, authorized by the bearer token."""

    def _tok(self):
        q = parse_qs(urlparse(self.path).query).get("token")
        return q[0] if q else self.headers.get("X-Token")

    def do_GET(self):
        p = urlparse(self.path).path
        if p in ("/", "/cam"):
            tok = self._tok()
            if not _token_ok(tok):
                return self.send(403, PAGE_NOPAIR, "text/html; charset=utf-8")
            try:
                with open(CAM_HTML, "r", encoding="utf-8") as f:
                    page = f.read().replace("__TOKEN__", tok)
                return self.send(200, page, "text/html; charset=utf-8")
            except FileNotFoundError:
                return self.send(500, b"cam.html missing")
        if p == "/status":
            if not _token_ok(self._tok()):
                return self.send(403, b"no token")
            with _lock:
                age = int((_now() - _frame["recv"]) * 1000) if _frame["recv"] else None
                data = {"seq": _frame["seq"], "ageMs": age, "client": _frame["client"]}
            return self.send(200, json.dumps(data), "application/json")
        return self.send(404, b"not found")

    def do_POST(self):
        p = urlparse(self.path).path
        if not _token_ok(self._tok()):
            return self.send(403, b"no token")
        if p == "/upload":
            try:
                n = int(self.headers.get("Content-Length", "0"))
            except ValueError:
                n = 0
            if n <= 0 or n > MAX_UPLOAD:
                return self.send(413, b"bad size")
            body = self.rfile.read(n)
            client = self.headers.get("X-Frame-Num")
            os.makedirs(CAP_DIR, exist_ok=True)
            tmp = LATEST_JPG + ".tmp"
            with open(tmp, "wb") as f:
                f.write(body)
            os.replace(tmp, LATEST_JPG)
            with _lock:
                _frame["seq"] += 1
                _frame["recv"] = _now()
                _frame["client"] = client
                _frame["bytes"] = len(body)
                meta = {"seq": _frame["seq"], "recvEpoch": _frame["recv"],
                        "clientNum": client, "bytes": _frame["bytes"]}
            tmpj = LATEST_JSON + ".tmp"
            with open(tmpj, "w", encoding="utf-8") as f:
                json.dump(meta, f)
            os.replace(tmpj, LATEST_JSON)
            return self.send(200, json.dumps({"ok": True, "seq": meta["seq"]}),
                             "application/json")
        if p == "/stop":
            return self.send(200, json.dumps({"ok": True}), "application/json")
        return self.send(404, b"not found")


class HelpHandler(_Base):
    """Plain HTTP: deliver the CA and the one-tap camera link (LAN only)."""

    def do_GET(self):
        u = urlparse(self.path)
        p = u.path
        if p == "/rootCA.crt":
            try:
                with open(ROOT_CA, "rb") as f:
                    return self.send(
                        200, f.read(), "application/x-x509-ca-cert",
                        extra=[("Content-Disposition",
                                'attachment; filename="my-tv-home-rootCA.crt"')])
            except FileNotFoundError:
                return self.send(404, b"CA not generated yet")
        if p == "/go":
            tok = (parse_qs(u.query).get("token") or [""])[0]
            open_url = f"https://{LAN_IP}:{HTTPS_PORT}/cam?token={tok}"
            return self.send(200, LANDING.replace("__OPEN__", open_url),
                             "text/html; charset=utf-8")
        return self.send(200, LANDING.replace("__OPEN__",
                         f"https://{LAN_IP}:{HTTPS_PORT}/"),
                         "text/html; charset=utf-8")


PAGE_NOPAIR = ("<!doctype html><meta name=viewport "
               "content='width=device-width,initial-scale=1'>"
               "<body style='font-family:system-ui;background:#0b0f14;color:#e7edf3;"
               "padding:2rem'><h2>Not paired</h2>"
               "<p>Open this page by scanning the QR code.</p>")

LANDING = """<!doctype html><html lang="en"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>my-tv-home camera setup</title>
<style>
  body{font-family:system-ui,-apple-system,sans-serif;background:#0b0f14;color:#e7edf3;margin:0;padding:24px;line-height:1.55}
  .card{max-width:430px;margin:0 auto}
  h1{font-size:1.25rem;font-weight:600}
  ol{padding-left:1.1rem} li{margin:.6rem 0}
  a.btn{display:block;text-align:center;text-decoration:none;background:#2b6cff;color:#fff;padding:15px;border-radius:12px;margin:10px 0;font-weight:600}
  a.ghost{background:#1a212b;color:#e7edf3}
  small{color:#8a95a3}
</style></head><body><div class="card">
<h1>Point your phone at the TV</h1>
<ol>
  <li>Tap <b>Install certificate</b> and approve it (one time).
  <small>iPhone: then Settings &rsaquo; General &rsaquo; About &rsaquo; Certificate Trust Settings &rsaquo; turn it on.</small></li>
  <li>Come back and tap <b>Open camera</b>.</li>
  <li>Tap <b>Start</b>, allow the camera, aim the rear lens at the TV.</li>
</ol>
<a class="btn ghost" href="/rootCA.crt">Install certificate</a>
<a class="btn" href="__OPEN__">Open camera</a>
<small>Local network only. Keep the screen on and this page in front.</small>
</div></body></html>"""


def main():
    os.makedirs(CAP_DIR, exist_ok=True)
    for stale in (LATEST_JPG, LATEST_JSON):   # fresh seq state on each start
        try:
            os.remove(stale)
        except FileNotFoundError:
            pass
    if not (os.path.exists(CERT) and os.path.exists(KEY)):
        raise SystemExit("Missing TLS cert/key - run: bash make-certs.sh " + LAN_IP)
    new_token()
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ctx.load_cert_chain(CERT, KEY)

    https = ThreadingHTTPServer(("0.0.0.0", HTTPS_PORT), CamHandler)
    https.daemon_threads = True
    https.socket = ctx.wrap_socket(https.socket, server_side=True)

    helper = ThreadingHTTPServer(("0.0.0.0", HTTP_PORT), HelpHandler)
    helper.daemon_threads = True
    threading.Thread(target=helper.serve_forever, daemon=True).start()

    print(f"phonecam HTTPS https://{LAN_IP}:{HTTPS_PORT}  helper http://{LAN_IP}:{HTTP_PORT}")
    print(f"pairing url written to {os.path.basename(PAIR_FILE)} "
          f"(token valid {TOKEN_TTL // 3600} h)")
    try:
        https.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        https.server_close()
        helper.shutdown()


if __name__ == "__main__":
    main()
