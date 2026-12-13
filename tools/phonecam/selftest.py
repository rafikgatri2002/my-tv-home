#!/usr/bin/env python3
"""
Local, phone-free integration test for the phonecam server.

Spawns a throwaway server instance on test ports, then over trusted HTTPS:
  pair -> session cookie -> upload two distinct frames -> status (seq>=2),
and confirms an endpoint is refused without a session. Proves the plumbing and
auth before a real phone is involved. Does not touch the real 8443/8080 server.
"""
import http.cookiejar
import json
import os
import ssl
import subprocess
import sys
import time
import urllib.error
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
CA = os.path.join(HERE, "certs", "rootCA.crt")
PAIR = os.path.join(HERE, "pairing.url")
HTTPS, HTTP = "9443", "9080"


def main():
    env = dict(os.environ, PHONECAM_PORT=HTTPS, PHONECAM_HTTP_PORT=HTTP,
               PHONECAM_IP="127.0.0.1")
    proc = subprocess.Popen([sys.executable, os.path.join(HERE, "server.py")],
                            env=env, stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT, text=True)
    try:
        # wait for startup + fresh pairing.url for this test instance
        token = None
        for _ in range(40):
            if proc.poll() is not None:
                raise SystemExit("server exited early:\n" + proc.stdout.read())
            try:
                u = open(PAIR, encoding="utf-8").read().strip()
                if f":{HTTP}/" in u:
                    token = u.split("token=")[1]
                    break
            except Exception:
                pass
            time.sleep(0.25)
        if not token:
            raise SystemExit("no pairing token produced")

        ctx = ssl.create_default_context(cafile=CA)
        cj = http.cookiejar.CookieJar()
        opener = urllib.request.build_opener(
            urllib.request.HTTPSHandler(context=ctx),
            urllib.request.HTTPCookieProcessor(cj))

        base = f"https://127.0.0.1:{HTTPS}"
        for _ in range(20):          # retry until TLS socket is accepting
            try:
                opener.open(f"{base}/pair?token={token}").read()
                break
            except urllib.error.URLError:
                time.sleep(0.25)
        assert any(c.name == "sid" for c in cj), "no session cookie set"

        for i, payload in enumerate([b"FRAME-ONE" * 60,
                                     b"FRAME-TWO-CHANGED" * 60], 1):
            req = urllib.request.Request(f"{base}/upload", data=payload,
                                         headers={"X-Frame-Num": str(i),
                                                  "Content-Type": "image/jpeg"},
                                         method="POST")
            print("upload", i, "->", json.load(opener.open(req)))

        st = json.load(opener.open(f"{base}/status"))
        print("status ->", st)
        assert st["seq"] >= 2, "sequence did not advance"

        bare = urllib.request.build_opener(urllib.request.HTTPSHandler(context=ctx))
        try:
            bare.open(f"{base}/status").read()
            raise SystemExit("SECURITY FAIL: /status served without a session")
        except urllib.error.HTTPError as e:
            print("unauth /status ->", e.code, "(expected 403)")
            assert e.code == 403

        print("SELFTEST OK")
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except Exception:
            proc.kill()


if __name__ == "__main__":
    main()
