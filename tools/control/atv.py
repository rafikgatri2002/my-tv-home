#!/usr/bin/env python3
"""
Android TV Remote (v2) control for my-tv-home.

Pairs over the TV's built-in Remote service (ports 6466/6467) - this is ordinary
remote control, NOT ADB. The client cert/key are generated once and stored
locally (git-ignored); after pairing, reconnues need no PIN.

Usage:
  python atv.py pair          # start pairing; TV shows a 6-digit code.
                              # write that code into pin.txt (same folder).
  python atv.py key <NAME>    # DPAD_UP/DOWN/LEFT/RIGHT, DPAD_CENTER, BACK, HOME,
                              #   VOLUME_UP/DOWN, MUTE, POWER, ...
  python atv.py info          # device info / power / current app (needs pairing)
"""
import asyncio
import os
import sys

from androidtvremote2 import AndroidTVRemote

HERE = os.path.dirname(os.path.abspath(__file__))
CERT = os.path.join(HERE, "atv_cert.pem")
KEY = os.path.join(HERE, "atv_key.pem")
PIN = os.path.join(HERE, "pin.txt")
HOST = os.environ.get("TV_IP", "192.168.1.18")


def _mk():
    return AndroidTVRemote("my-tv-home", CERT, KEY, HOST)


async def do_pair():
    r = _mk()
    await r.async_generate_cert_if_missing()
    await r.async_start_pairing()
    print("PAIRING_STARTED (TV is showing a 6-digit code)", flush=True)
    code = None
    for _ in range(180):                      # wait up to 3 min for pin.txt
        if os.path.exists(PIN):
            c = open(PIN, encoding="utf-8").read().strip()
            if c:
                code = c
                break
        await asyncio.sleep(1)
    if not code:
        print("NO_PIN_TIMEOUT", flush=True)
        return
    try:
        await r.async_finish_pairing(code)
        print("PAIRED_OK", flush=True)
    except Exception as e:
        print("PAIR_FAILED", repr(e), flush=True)
    finally:
        try:
            os.remove(PIN)
        except FileNotFoundError:
            pass


async def do_key(name):
    r = _mk()
    await r.async_generate_cert_if_missing()
    await r.async_connect()
    r.send_key_command(name)
    print("KEY_SENT", name, flush=True)
    await asyncio.sleep(0.4)
    r.disconnect()


async def do_info():
    r = _mk()
    await r.async_generate_cert_if_missing()
    await r.async_connect()
    print("device_info:", r.device_info, flush=True)
    print("is_on:", r.is_on, flush=True)
    print("current_app:", r.current_app, flush=True)
    r.disconnect()


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "pair":
        asyncio.run(do_pair())
    elif cmd == "key" and len(sys.argv) > 2:
        asyncio.run(do_key(sys.argv[2]))
    elif cmd == "info":
        asyncio.run(do_info())
    else:
        print("usage: atv.py pair | key <NAME> | info")


if __name__ == "__main__":
    main()
