#!/usr/bin/env bash
# Generate a local CA + a server cert for the phone-camera watcher.
# The CA (certs/rootCA.crt) is installed once on the phone so LAN HTTPS is trusted.
# Usage: bash make-certs.sh [LAN_IP]   (default 192.168.1.17)
set -euo pipefail
export MSYS_NO_PATHCONV=1   # Git Bash: keep -subj "/CN=..." from being path-mangled
DIR="$(cd "$(dirname "$0")" && pwd)"
CERTS="$DIR/certs"
IP="${1:-192.168.1.17}"
mkdir -p "$CERTS"
cd "$CERTS"

echo "Generating root CA..."
openssl genrsa -out rootCA.key 3072
openssl req -x509 -new -nodes -key rootCA.key -sha256 -days 825 \
  -subj "/CN=my-tv-home local CA" -out rootCA.crt

echo "Generating server cert for ${IP}..."
openssl genrsa -out server.key 2048
cat > server.ext <<EOF
subjectAltName = IP:${IP}, IP:127.0.0.1, DNS:localhost
extendedKeyUsage = serverAuth
EOF
openssl req -new -key server.key -subj "/CN=my-tv-home (${IP})" -out server.csr
openssl x509 -req -in server.csr -CA rootCA.crt -CAkey rootCA.key -CAcreateserial \
  -days 825 -sha256 -extfile server.ext -out server.crt
rm -f server.csr server.ext rootCA.srl

echo "Done:"
echo "  install on phone : $CERTS/rootCA.crt"
echo "  server uses      : server.crt + server.key"
