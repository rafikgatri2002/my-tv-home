#!/usr/bin/env python3
"""Append classes.dex to an aapt2-built APK without rewriting existing entries.
Rewriting (e.g. .NET ZipArchive Update) can break AssetManager's indexing of
nested assets; append mode preserves aapt2's original entries verbatim.
Usage: python adddex.py <apk> <classes.dex>"""
import sys
import zipfile

apk, dex = sys.argv[1], sys.argv[2]
with zipfile.ZipFile(apk, "a", zipfile.ZIP_STORED) as z:
    z.write(dex, "classes.dex")
print("appended classes.dex")
