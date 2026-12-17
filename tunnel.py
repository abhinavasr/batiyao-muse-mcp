#!/usr/bin/env python3
"""No-signup public tunnel for the Dude MCP service via localtunnel (loca.lt).

Claims a fixed subdomain so the public address stays the same across restarts
(first-come: if someone else holds it, falls back to a random name and says so
in state/public_url.txt). Pipes tunnel connections to the local MCP server.
No account, no credentials. The MCP token still gates every /mcp call.
"""
import json
import os
import socket
import sys
import threading
import time
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
CONFIG = os.path.join(HERE, "config.json")
URL_FILE = os.path.join(HERE, "state", "public_url.txt")
LT_HOST = "localtunnel.me"


def load_config():
    with open(CONFIG) as f:
        return json.load(f)


def claim(subdomain):
    url = f"https://{LT_HOST}/{subdomain}" if subdomain else f"https://{LT_HOST}/?new"
    req = urllib.request.Request(url, headers={"User-Agent": "dude-mcp-tunnel"})
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.load(r)


def pipe(src, dst):
    try:
        while True:
            data = src.recv(65536)
            if not data:
                break
            dst.sendall(data)
    except OSError:
        pass
    finally:
        for s in (src, dst):
            try:
                s.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass


def handle(remote, local_port):
    try:
        local = socket.create_connection(("127.0.0.1", local_port), timeout=10)
    except OSError:
        remote.close()
        return
    threading.Thread(target=pipe, args=(remote, local), daemon=True).start()
    threading.Thread(target=pipe, args=(local, remote), daemon=True).start()


def connection_loop(port, local_port):
    """Keep one tunnel connection slot alive; reconnect when it drops."""
    while True:
        try:
            remote = socket.create_connection((LT_HOST, port), timeout=15)
            remote.settimeout(None)
            try:
                local = socket.create_connection(("127.0.0.1", local_port), timeout=10)
            except OSError:
                remote.close()
                time.sleep(2)
                continue
            t = threading.Thread(target=pipe, args=(local, remote), daemon=True)
            t.start()
            pipe(remote, local)  # blocks until either side closes
            t.join(timeout=5)
        except OSError as e:
            print(f"tunnel slot reconnecting: {e}", flush=True)
            time.sleep(3)


def main():
    cfg = load_config()
    local_port = int(cfg.get("port", 8788))
    subdomain = cfg.get("tunnel_subdomain", "dude-example")
    while True:
        try:
            info = claim(subdomain)
            break
        except Exception as e:
            print(f"claim failed ({e}); retrying in 10s", flush=True)
            time.sleep(10)
    public_url = info["url"]
    os.makedirs(os.path.dirname(URL_FILE), exist_ok=True)
    with open(URL_FILE, "w") as f:
        f.write(public_url + "\n")
    print(f"public URL: {public_url} -> 127.0.0.1:{local_port}", flush=True)
    if subdomain and subdomain not in public_url:
        print(f"WARNING: wanted subdomain {subdomain!r}, got {public_url}", flush=True)
    n = int(info.get("max_conn_count", 10))
    for _ in range(max(2, min(n, 10))):
        threading.Thread(
            target=connection_loop, args=(info["port"], local_port), daemon=True
        ).start()
    while True:
        time.sleep(3600)


if __name__ == "__main__":
    sys.exit(main())
