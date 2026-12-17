#!/bin/sh
# Watchdog for Dude MCP: ensure server + tunnel are up. Idempotent.
# Prints one line: OK, or what it restarted. Exit 0 if healthy after action.
set -u
cd "$(dirname "$0")"
ACTIONS=""

local_ok() {
  curl -s -m 8 -o /dev/null -w '%{http_code}' \
    http://127.0.0.1:8788/.well-known/agent-skills/index.json 2>/dev/null | grep -q '^200$'
}
public_ok() {
  curl -s -m 20 -o /dev/null -w '%{http_code}' \
    https://muse.example.com/.well-known/agent-skills/index.json 2>/dev/null | grep -q '^200$'
}
proc_running() {
  python3 - "$1" <<'EOF'
import os, sys
needle = sys.argv[1]
for pid in os.listdir('/proc'):
    if not pid.isdigit():
        continue
    try:
        argv = [a.decode(errors='ignore') for a in open(f'/proc/{pid}/cmdline','rb').read().split(b'\0') if a]
    except OSError:
        continue
    # exact argv match only: a substring match finds this script itself
    if needle == "server.py" and argv == ["python3", "server.py"]:
        sys.exit(0)
    if needle == "cloudflared" and argv and argv[0].endswith("/cloudflared"):
        sys.exit(0)
sys.exit(1)
EOF
}

if ! local_ok; then
  if ! proc_running "server.py"; then
    (setsid nohup python3 server.py >> state/server.log 2>&1 < /dev/null &)
    ACTIONS="$ACTIONS server"
    sleep 3
  fi
fi

if ! public_ok; then
  if ! proc_running "cloudflared"; then
    (setsid nohup ./run-tunnel.sh >> state/cloudflared.log 2>&1 < /dev/null &)
    ACTIONS="$ACTIONS tunnel"
    sleep 20
  fi
fi

if local_ok && public_ok; then
  if [ -n "$ACTIONS" ]; then echo "RESTARTED:$ACTIONS now OK"; else echo "OK"; fi
  exit 0
fi
echo "STILL DOWN local=$(local_ok && echo ok || echo fail) public=$(public_ok && echo ok || echo fail) actions:$ACTIONS"
exit 1
