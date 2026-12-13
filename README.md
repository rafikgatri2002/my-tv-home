# my-tv-home

A calm, custom home screen for an **Android TV** (built for a TCL BeyondTV2,
Android 11): a large clock, live weather, curated photo backgrounds, and a glass
dock of the TV's installed streaming apps — driven entirely by the remote.

It is a lightweight **web UI** (HTML/CSS/JS) packaged in a minimal Android TV
**WebView shell**. Clock, dock and backgrounds work fully offline; weather
refreshes online and is cached.

> Private device details (LAN IP, MACs, IDs) and all secrets live only in
> git-ignored files (`.env`, `DEVICE-INVENTORY.local.md`, `tools/**/certs`,
> keystores). Never commit them.

## What works (verified on-device)
- Install, launch, and visual render on the real TV.
- Clock + date (offline, `Africa/Tunis`, French locale) and a time-based greeting.
- Live weather for Tunis via Open-Meteo (cached; shows a stale/offline state).
- Curated 16:9 photo backgrounds with a slow crossfade + a remote picker.
- Glass dock of installed apps; D-pad focus, Select launches the real app.
- Home button returns to the stock launcher (no trap); cold launch ~1.7s, warm ~0.3s.

## Layout
```
app/                 Web UI (this is what renders on the TV)
  index.html, css/, js/ (config.js = apps/backgrounds/locale), assets/ (fonts, backgrounds)
android-shell/       Minimal WebView APK
  AndroidManifest.xml, src/.../MainActivity.java, res/ (icon, banner), build.ps1
tools/
  phonecam/          Phone-as-camera watcher (local HTTPS) + watch.py
  control/atv.py     Android TV remote (pair / send keys) via androidtvremote2
  extract-icons.py, make-launcher-art.py, make-certs.sh (helpers)
docs/, PROGRESS.md   Notes and decisions
```

## Toolchain (one-time, kept in git-ignored `tools/`)
- **JDK 17** (`tools/jdk17`) — the APK pipeline needs it; `d8` crashes on JDK 26 output.
- **Android SDK** (`tools/android-sdk`: build-tools 34, platform-tools, platform 34).
- **ADB** on the LAN to the TV (Developer Mode + USB debugging enabled on the TV).

## Build + deploy
```powershell
# Build + sign the APK (manual aapt2 -> javac -> d8 -> zipalign -> apksigner)
powershell -File android-shell\build.ps1

# Connect + install + launch
tools\platform-tools\adb.exe connect <TV_IP>:5555
tools\platform-tools\adb.exe -s <TV_IP>:5555 install -r android-shell\build\my-tv-home.apk
tools\platform-tools\adb.exe -s <TV_IP>:5555 shell am start -n com.mytvhome.app/.MainActivity
```
The signing keystore (`android-shell/debug.keystore`, git-ignored) is reused so
updates install over the top. The web UI is served inside the app from a virtual
`https://tv.home` origin (Android 11 WebView blocks `file://` sub-resources).

## Customize
- **Apps / order / backgrounds / language:** edit `app/js/config.js`, rebuild.
- **Add your own high-res app icons:** drop `<id>.png` in `app/assets/icons/`
  (then wire the dock to prefer it over the lettermark).
- **Backgrounds on the TV:** focus the last dock tile ("Fonds d'écran"), press OK.

## Recovery / rollback
- **Leave the home screen:** press **Home** — the TV returns to its stock launcher.
  This app is a normal app, not a forced replacement; nothing about the stock Home
  is changed.
- **Uninstall:** `adb -s <TV_IP>:5555 uninstall com.mytvhome.app`
- **Re-enable the screensaver** (disabled during testing):
  `adb -s <TV_IP>:5555 shell settings put secure screensaver_enabled 1`
- **Turn off ADB:** TV Settings → Developer options → USB debugging off.

## Limitations
- Not a system HOME replacement — TCL doesn't expose a supported default-launcher
  setting, and forcing one is out of scope. It's a beautiful app you open.
- Dock uses tasteful lettermarks (apps ship adaptive/low-res icons; see Customize).
- Smart-light control is designed-for but not configured (no device specified).

## Credits
Backgrounds via Lorem Picsum / Unsplash (see `app/assets/backgrounds/CREDITS.md`).
Font: Space Grotesk (SIL OFL). Remote: androidtvremote2.
