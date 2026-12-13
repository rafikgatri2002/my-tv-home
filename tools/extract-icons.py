#!/usr/bin/env python3
"""Pull each dock app's APK from the TV and extract its launcher icon as PNG.
Falls back silently (keeps the lettermark) for apps that only ship adaptive
(XML) icons. Output -> app/assets/icons/<id>.png"""
import os
import re
import subprocess
import zipfile
from io import BytesIO

from PIL import Image

ROOT = r"C:\Users\rgatr\Downloads\my-tv-home"
ADB = ROOT + r"\tools\platform-tools\adb.exe"
AAPT2 = ROOT + r"\tools\android-sdk\build-tools\34.0.0\aapt2.exe"
DEV = "192.168.1.18:5555"
OUT = ROOT + r"\app\assets\icons"
TMP = r"C:\Users\rgatr\AppData\Local\Temp\claude\s\638465078741\scratchpad\apks"

APPS = {
    "netflix": "com.netflix.ninja",
    "youtube": "com.google.android.youtube.tv",
    "prime": "com.amazon.amazonvideo.livingroom",
    "shahid": "net.mbc.shahidTV",
    "spotify": "com.spotify.tv.android",
    "zee5": "com.graymatrix.did",
    "iptv": "com.iptvav.av_iptv",
    "tcltv": "com.tcl.tv",
}
os.makedirs(OUT, exist_ok=True)
os.makedirs(TMP, exist_ok=True)


def sh(args):
    return subprocess.run(args, capture_output=True, text=True, errors="ignore").stdout


for id, pkg in APPS.items():
    paths = sh([ADB, "-s", DEV, "shell", "pm", "path", pkg])
    apk = None
    for line in paths.splitlines():
        line = line.strip()
        if line.startswith("package:") and "base.apk" in line:
            apk = line[len("package:"):]
    if not apk:
        for line in paths.splitlines():
            if line.startswith("package:"):
                apk = line[len("package:"):].strip()
                break
    if not apk:
        print(id, "NO_PATH")
        continue
    local = os.path.join(TMP, id + ".apk")
    subprocess.run([ADB, "-s", DEV, "pull", apk, local], capture_output=True)
    badging = sh([AAPT2, "dump", "badging", local])
    icons = re.findall(r"application-icon-(\d+):'([^']+)'", badging)
    m = re.search(r"application:.*?icon='([^']+)'", badging)
    cands = [p for _, p in sorted(icons, key=lambda x: int(x[0]), reverse=True) if not p.endswith(".xml")]
    if m and not m.group(1).endswith(".xml"):
        cands.insert(0, m.group(1))
    seen, ordered = set(), []
    for c in cands:
        if c not in seen:
            seen.add(c)
            ordered.append(c)
    done = False
    try:
        with zipfile.ZipFile(local) as z:
            names = set(z.namelist())
            for res in ordered:
                if res in names:
                    try:
                        img = Image.open(BytesIO(z.read(res))).convert("RGBA")
                        if max(img.size) > 256:
                            img.thumbnail((256, 256), Image.LANCZOS)
                        img.save(os.path.join(OUT, id + ".png"))
                        print(id, "OK", res, img.size)
                        done = True
                        break
                    except Exception as e:
                        print(id, "DECODE_FAIL", res, e)
    except Exception as e:
        print(id, "ZIP_FAIL", e)
    if not done:
        print(id, "NO_RASTER (keep lettermark)")
    try:
        os.remove(local)
    except OSError:
        pass
print("DONE")
