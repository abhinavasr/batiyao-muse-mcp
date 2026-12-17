#!/usr/bin/env python3
"""Local edge forwarder for cloudflared.

cloudflared cannot use the egress HTTP proxy and raw TCP/UDP to the
Cloudflare edge is blocked/intercepted in this VM. This listens on
127.0.0.1:17844 (point cloudflared at it with TUNNEL_EDGE) and forwards
each connection through the egress proxy with HTTP CONNECT to
region1.v2.argotunnel.com:7844, preserving end-to-end TLS.
Proxy address/credentials come from HTTPS_PROXY env; never logged.
"""
import base64
import os
import socket
import threading
from urllib.parse import urlparse

LISTEN = ("127.0.0.1", 17844)
TARGET = "region1.v2.argotunnel.com:7844"


def proxy_connect():
    proxy = urlparse(os.environ.get("HTTPS_PROXY") or os.environ.get("https_proxy"))
    sock = socket.create_connection((proxy.hostname, proxy.port), timeout=20)
    lines = [f"CONNECT {TARGET} HTTP/1.1", f"Host: {TARGET}"]
    if proxy.username:
        creds = f"{proxy.username}:{proxy.password or ''}".encode()
        lines.append("Proxy-Authorization: Basic " + base64.b64encode(creds).decode())
    sock.sendall(("\r\n".join(lines) + "\r\n\r\n").encode())
    buf = b""
    while b"\r\n\r\n" not in buf:
        chunk = sock.recv(4096)
        if not chunk:
            raise OSError("proxy closed during CONNECT")
        buf += chunk
    status = buf.split(b"\r\n", 1)[0]
    if b" 200 " not in status:
        raise OSError(f"proxy CONNECT failed: {status.decode(errors='ignore')}")
    return sock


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


def handle(client):
    try:
        upstream = proxy_connect()
    except OSError as e:
        print(f"forwarder: {e}", flush=True)
        client.close()
        return
    threading.Thread(target=pipe, args=(client, upstream), daemon=True).start()
    threading.Thread(target=pipe, args=(upstream, client), daemon=True).start()


def main():
    srv = socket.socket()
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind(LISTEN)
    srv.listen(64)
    print(f"edge forwarder listening {LISTEN[0]}:{LISTEN[1]} -> {TARGET}", flush=True)
    while True:
        client, _ = srv.accept()
        threading.Thread(target=handle, args=(client,), daemon=True).start()


if __name__ == "__main__":
    main()
