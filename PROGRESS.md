# PROGRESS — my-tv-home

_Last updated: 2026-12-13_

A beautiful, minimal **Android TV** home screen (clock, weather, streaming dock,
backgrounds, optional lights) for a TCL Android TV, plus a private phone-camera
watcher for real-device visual verification.

> Private details (LAN IPs, MACs, device IDs, tokens) live **only** in
> `DEVICE-INVENTORY.local.md` (git-ignored) — never in this file or any commit.

## Platform decision (evidence-based)
- **Device:** TCL Android TV (2018 UHD class), 32-bit ARM (`armv7l`), firmware dated 2023.
- **Evidence:** on-screen Product Info (Netflix ESN identifies a TCL Android TV),
  kernel string, and a live LAN probe of the TV.
- **Route chosen:** Android TV — custom app + ADB for install + **Android TV
  Remote v2** for navigation/control. The Samsung/Tizen reference project does
  **not** apply (different OS); reused only as a *concept* reference for the
  phone-camera tool.

## Verified observations (2026-12-13)
- TV is reachable on the LAN (same /24 as this PC).
- Google Cast (8008/8009) and Android TV Remote v2 (6466/6467): **OPEN**.
- ADB over network (5555): **CLOSED** — Developer Mode / network debugging not yet enabled.
- Toolchain present: `python`, `node`/`npm`, `git`, `openssl`. Missing: `adb`, `gh`, `mkcert`.

## Open questions / needs from the user
- ✅ **Location RESOLVED: Tunis, Tunisia** — `Africa/Tunis` (UTC+1), °C, 24-hour, English UI.
- A **phone** for the camera watcher (scan QR, grant camera permission).
- **Enable Developer Mode + network debugging** on the TV and approve the ADB prompt (when we reach install).
- **GitHub auth** for the private repo (`gh` not installed / not signed in).

## Design calls (mine unless overridden)
- UI = web home screen inside a lightweight **WebView shell**.
- "Glass" via **pre-blurred background layers + translucency**, not heavy live
  backdrop-blur — keeps it smooth on 2018 `armv7l`. Static / reduced-motion fallback.
- Weather via **Open-Meteo** (no key; verify terms). Clock/dock/backgrounds work **offline**.
- Realistic home-screen scope: a prominent **app you open** (easy shortcut, test
  "reopen last app"); a true HOME-button replacement only if the TV exposes a
  supported, reversible setting — otherwise documented as a limitation.

## Next action
1. Build the secure phone-camera watcher (local HTTPS, QR pairing, auth, framed uploads).
2. Guide TV Developer Mode + pair ADB; install / launch / uninstall a minimal test app.
3. Build + deploy the home screen; visually verify via the camera loop.

## Decisions log
- 2026-12-13 — Android TV route chosen from device evidence (not Samsung/Tizen).
- 2026-12-13 — Workspace created; discovery completed (TV found, services probed).
- 2026-12-13 — Location confirmed: Tunis. Phone-camera watcher built; plumbing
  self-test PASSED (pair→session→upload→status, unauth 403); server running on
  8443/8080; awaiting phone pairing for live camera proof.
- 2026-12-13 — Switched camera auth to a reusable bearer token (phone browsers
  prefetch single-use links, which broke strict single-use + cookie redirects).
- 2026-12-13 — Camera watcher VERIFIED on the real TV (read the home screen and a
  before/after change). Remote PAIRED via androidtvremote2 (TCL BeyondTV2); key
  commands drive the TV, confirmed via the camera. Next: Developer Mode + ADB.
- 2026-12-13 — Developer Mode + USB debugging enabled; ADB authorized over
  192.168.1.18:5555. Device = TCL BeyondTV2, Android 11 (API 30).
  Verified installed TV apps (leanback launch activities) = dock candidates:
  Netflix (com.netflix.ninja/.MainActivity), YouTube
  (com.google.android.youtube.tv), Prime Video
  (com.amazon.amazonvideo.livingroom), Spotify (com.spotify.tv.android),
  Shahid/MBC (net.mbc.shahidTV), Zee5 (com.graymatrix.did), AV IPTV
  (com.iptvav.av_iptv), TCL Channel (com.tcl.tv), YouTube Music, Play Store/Games.
- 2026-12-13 — Android build toolchain set up (cmdline-tools + build-tools;34.0.0
  + platforms;android-34, using existing JDK 26; manual APK pipeline planned, no
  Gradle). Home-screen UI v1 built in app/: hero clock+date (Space Grotesk,
  bundled/offline), live Open-Meteo weather for Tunis (cached + stale state),
  glass app dock with D-pad focus + backgrounds picker, 4 curated offline photos.
  Previewed at 720p — looks right. Next: extract real app icons, package as a
  WebView APK (the "minimal test app" = first install), deploy + verify on TV.
- 2026-12-13 — APK BUILT + INSTALLED + VISUALLY VERIFIED on the TV. Manual
  aapt2/javac/d8/zipalign/apksigner pipeline using JDK 17 (d8 crashes on JDK 26
  class output). Two key fixes: (a) serve the UI from a virtual https://tv.home
  origin via WebViewClient.shouldInterceptRequest — Android 11 WebView blocks
  file:// sub-resources + cross-origin fetch; (b) append classes.dex with Python
  zip (append), not .NET ZipArchive Update, which corrupted AssetManager's
  nested-asset indexing (index.html loaded, js/ + css/ 404'd). logcat is DISABLED
  on this TV (wc -l = 0) → debug via a pullable file + `adb screencap` (crisp
  2nd feedback channel). Verified on-device: photo bg + 120s crossfade rotation,
  clock + date, LIVE Tunis weather (15°, 10/18), glass dock, and D-pad focus
  navigation (Right moved Netflix→YouTube). App = com.mytvhome.app/.MainActivity.
  TEMP: `settings put secure screensaver_enabled 0` for testing — RESTORE to 1.
- TODO before handoff: picker overlay + Back focus-restore test; app-launch +
  return test; standby/restart/Home behavior; real app icons; rollback + uninstall
  verify; cold/warm launch timing; private GitHub repo; restore screensaver.
- 2026-12-13 — On-device verified: D-pad nav; Select/OK (forwarded from Activity
  onKeyDown — the WebView drops DPAD_CENTER when no DOM element is focused);
  Backgrounds picker (user-confirmed via phone camera); Home -> stock launcher;
  cold 1.7s / warm 0.3s launch. PERF FIX: removed ALL backdrop-filter (the jank
  source on armv7l), focus animation is now transform-only. UI switched to
  FRENCH (Bonjour / dimanche 13 décembre / Fonds d'écran). Remaining: real app
  icons, private GitHub repo, restore screensaver, uninstall/rollback + handoff.
