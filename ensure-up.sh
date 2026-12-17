#!/bin/sh
# Watchdog for Dude MCP: ensure server + tunnel are up while recently used.
# Idempotent. Prints one line: OK / RESTARTED:... / IDLE-STOPPED / STILL DOWN.
# Idle rule (the owner, 2026-12-17): if no MCP tool call in the last 15 minutes,
# stop server + tunnel and print IDLE-STOPPED; the caller then disables the
# watchdog schedule and inbox hook until the owner asks to turn it on again.
# Set DUDE_MCP_FORCE_UP=1 to skip the idle check (manual turn-on).
set -u
cd "$(dirname "$0")"
ACTIONS=""

idle_too_long() {
  python3 - <<'EOF'
import pathlib, re, sys, time
log = pathlib.Path("state/server.log")
last = None
try:
    for line in log.read_text(errors="ignore").splitlines():
        m = re.match(r"(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}) tools/call", line)
        if m:
            last = m.group(1)
except OSError:
    pass
if last is None:
    sys.exit(0)  # no recorded activity: treat as idle
epoch = time.mktime(time.strptime(last, "%Y-%m-%dT%H:%M:%S")) - time.timezone
sys.exit(0 if time.time() - epoch > 15 * 60 else 1)
EOF
}

stop_all() {
  python3 - <<'EOF'
import os, signal
for pid in os.listdir('/proc'):
    if not pid.isdigit():
        continue
    try:
        argv = [a.decode(errors='ignore') for a in open(f'/proc/{pid}/cmdline','rb').read().split(b'\0') if a]
    except OSError:
        continue
    if argv == ["python3", "server.py"] or argv == ["python3", "edge_forwarder.py"] \
            or (argv and argv[0].endswith("/cloudflared")):
        try:
            os.kill(int(pid), signal.SIGTERM)
        except OSError:
            pass
EOF
}

if [ "${DUDE_MCP_FORCE_UP:-0}" != "1" ] && idle_too_long; then
  stop_all
  echo "IDLE-STOPPED"
  exit 0
fi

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
