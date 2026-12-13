#!/usr/bin/env python3
"""
Wait for a camera frame newer than a baseline sequence, then report it.

Usage:
  python watch.py --after -1 --timeout 1     # read current seq now
  python watch.py --after 12 --timeout 20    # wait for a frame after seq 12

Prints one JSON line: {"seq", "ageMs", "clientNum", "path"} or {"error": ...}.
Freshness is server-sequenced: a delayed upload of an older capture does not
count. The agent reads <path> (captures/latest.jpg) after this returns.
"""
import argparse
import json
import os
import time

HERE = os.path.dirname(os.path.abspath(__file__))
LJSON = os.path.join(HERE, "captures", "latest.json")
LIMG = os.path.join(HERE, "captures", "latest.jpg")


def read_meta():
    try:
        with open(LJSON, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--after", type=int, default=-1,
                    help="return only a frame whose seq is greater than this")
    ap.add_argument("--timeout", type=float, default=20.0)
    a = ap.parse_args()

    deadline = time.time() + a.timeout
    while True:
        m = read_meta()
        if m and m.get("seq", 0) > a.after and os.path.exists(LIMG):
            age = int((time.time() - m.get("recvEpoch", 0)) * 1000)
            print(json.dumps({"seq": m["seq"], "ageMs": age,
                              "clientNum": m.get("clientNum"), "path": LIMG}))
            return
        if time.time() >= deadline:
            print(json.dumps({"error": "timeout", "last": m}))
            return
        time.sleep(0.5)


if __name__ == "__main__":
    main()
