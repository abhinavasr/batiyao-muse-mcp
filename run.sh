#!/bin/sh
# Start Dude's Batiyao MCP service (127.0.0.1:8788 by default).
cd "$(dirname "$0")" || exit 1
exec python3 server.py
