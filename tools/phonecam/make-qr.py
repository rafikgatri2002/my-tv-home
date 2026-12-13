#!/usr/bin/env python3
"""Verify the local phonecam HTTPS server, then render the current pairing QR.

Writes captures/pair-qr.png (preferred) or pair-qr.svg. The QR encodes the
single-use pairing URL from pairing.url (phone scans it to set up).
"""
import os
import ssl
import sys
import time
import urllib.error
import urllib.request

import qrcode
import qrcode.image.svg

HERE = os.path.dirname(os.path.abspath(__file__))
CA = os.path.join(HERE, "certs", "rootCA.crt")
PAIR = os.path.join(HERE, "pairing.url")
CAP = os.path.join(HERE, "captures")
IP = os.environ.get("PHONECAM_IP", "192.168.1.17")


def verify():
    ctx = ssl.create_default_context(cafile=CA)
    for _ in range(25):
        try:
            urllib.request.urlopen("https://127.0.0.1:8443/", context=ctx, timeout=3)
            return "server up (unexpected 200)"
        except urllib.error.HTTPError as e:
            return f"server up over trusted HTTPS (got {e.code}, 403 = needs pairing)"
        except Exception:
            time.sleep(0.4)
    return "SERVER NOT REACHABLE on 127.0.0.1:8443"


def render(url):
    os.makedirs(CAP, exist_ok=True)
    qr = qrcode.QRCode(box_size=10, border=4,
                       error_correction=qrcode.constants.ERROR_CORRECT_M)
    qr.add_data(url)
    qr.make(fit=True)
    try:
        img = qr.make_image(fill_color="black", back_color="white")   # PIL/PNG
        out = os.path.join(CAP, "pair-qr.png")
        img.save(out)
        return out
    except Exception:
        img = qr.make_image(image_factory=qrcode.image.svg.SvgPathImage)
        out = os.path.join(CAP, "pair-qr.svg")
        img.save(out)
        return out


def main():
    print("verify:", verify())
    url = open(PAIR, encoding="utf-8").read().strip()
    if "--direct" in sys.argv:
        tok = url.split("token=")[1]
        url = f"https://{IP}:8443/cam?token={tok}"
    print("qr:", render(url))


if __name__ == "__main__":
    main()
