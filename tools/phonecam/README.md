# phonecam — private phone-camera watcher (my-tv-home)

Turns a phone into a camera pointed at the TV so the agent can verify TV state.
**LAN-only. Never expose these ports to the internet.**

## How it works
- Local **HTTPS** (8443) serves the camera page and receives frames.
- A plain-**HTTP** helper (8080) delivers the local CA to the phone and a
  one-tap pairing link. Plain HTTP is used *only* to download the certificate.
- Access is gated by a **single-use pairing token** (15 min) exchanged for a
  short-lived **session cookie** (6 h). Every upload/status endpoint needs it.
- The newest frame is written to `captures/latest.jpg` (+ `latest.json`),
  git-ignored. The agent reads that file; `watch.py` waits for a fresh one.

## Setup
1. Generate certificates once: `bash make-certs.sh 192.168.1.17`
   → `certs/rootCA.crt` (install on phone) + `certs/server.{crt,key}`.
2. Start: `python server.py` (env: `PHONECAM_IP`, `PHONECAM_PORT`, `PHONECAM_HTTP_PORT`).
3. On the phone: scan the QR → **Install certificate** → **Open camera** → **Start**.
   Keep the phone screen on and the page in front.

## Phone certificate trust
- **Android:** the download opens a CA-install dialog; name it and confirm.
- **iPhone:** installs a *profile* — Settings ▸ General ▸ VPN & Device Management
  (install), then Settings ▸ General ▸ About ▸ Certificate Trust Settings
  (enable full trust for "my-tv-home local CA").

## Agent loop
```
python watch.py --after -1 --timeout 1        # note current seq
# (issue a TV action, let the screen settle)
python watch.py --after <seq> --timeout 20    # wait for the next frame
# then read captures/latest.jpg
```

## Stop / cleanup
- Tap **Stop** on the phone page, then stop the `server.py` process.
- Delete `captures/`, `pairing.url`; delete `certs/` when done with the project.
- Remove the CA from the phone when finished (Android: Settings ▸ Security ▸
  Encryption & credentials ▸ User certificates; iPhone: delete the profile).
