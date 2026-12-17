#!/bin/sh
# Run the Cloudflare named tunnel for Dude MCP.
# Token lives in tunnel_token.txt (mode 0600), never pasted in chat ideally;
# the current one was pasted in chat on 2026-12-17 and must be rotated.
# Public hostname (dude.<domain> -> localhost:8788) is configured in the
# Cloudflare Zero Trust dashboard.
#
# This VM blocks raw TCP/UDP to the Cloudflare edge and cloudflared cannot
# use the egress HTTP proxy, so edge_forwarder.py bridges via CONNECT and
# cloudflared is pointed at it with TUNNEL_EDGE (HTTP/2 transport).
set -eu
cd "$(dirname "$0")"
TOKEN_FILE="tunnel_token.txt"
if [ ! -f "$TOKEN_FILE" ]; then
  echo "missing $TOKEN_FILE — upload the tunnel token file first" >&2
  exit 1
fi
python3 edge_forwarder.py >> state/forwarder.log 2>&1 &
FORWARDER_PID=$!
trap 'kill $FORWARDER_PID 2>/dev/null || true' EXIT INT TERM
sleep 1
TUNNEL_EDGE=127.0.0.1:17844 TUNNEL_TRANSPORT_PROTOCOL=http2 \
  exec ~/workspace/tools/cloudflared tunnel --no-autoupdate --no-prechecks \
  run --token "$(cat "$TOKEN_FILE")"
