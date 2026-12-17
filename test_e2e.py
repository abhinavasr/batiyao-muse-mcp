#!/usr/bin/env python3
"""End-to-end tests for Dude's Batiyao MCP service.

Runs the real server in-process on an ephemeral port with:
- a mock OpenAI-compatible LLM,
- a stub Alpaca client script (never the live account),
- a temp state dir (trip.json copied from the real seed).
The auth token is generated for the test and never printed.
"""

import hashlib
import json
import shutil
import sys
import tempfile
import threading
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

BASE = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE))
import server as mcp_server  # noqa: E402

TOKEN = "test-token-not-a-real-secret"
PASSED = []
FAILED = []


def check(name, condition, detail=""):
    if condition:
        PASSED.append(name)
        print("PASS", name)
    else:
        FAILED.append(name)
        print("FAIL", name, detail)


# ---------------------------------------------------------------- mocks

class MockLLM(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_POST(self):
        length = int(self.headers.get("Content-Length") or 0)
        payload = json.loads(self.rfile.read(length) or b"{}")
        system = payload["messages"][0]["content"]
        if "draft_batiyao_post" in system:
            content = "A grand day out in Dublin with good people. #fun #dublin"
        elif "summarize_text" in system:
            content = "A short plain summary."
        elif "translate_text" in system:
            content = "Dhanyavaad."
        else:
            content = "Mock answer from Dude."
        body = json.dumps(
            {"choices": [{"message": {"role": "assistant", "content": content}}]}
        ).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


STUB_CLIENT = '''#!/usr/bin/env python3
import json, sys
name = sys.argv[sys.argv.index("--name") + 1]
if name == "get_account_info":
    data = {"id": "fake-id", "account_number": "123456789", "status": "ACTIVE",
            "equity": "456.75", "cash": "40.55"}
else:
    data = {"result": [
        {"symbol": "AAPL", "qty": "1", "avg_entry_price": "355.41",
         "current_price": "329.81", "unrealized_pl": "-25.60"},
        {"symbol": "ORLY", "qty": "1", "avg_entry_price": "93.2958",
         "current_price": "86.37", "unrealized_pl": "-6.93"},
    ]}
print(json.dumps({"result": {"structuredContent": {"data": data}}}))
'''


def http(method, url, body=None, headers=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, method=method)
    if data:
        req.add_header("Content-Type", "application/json")
    for key, value in (headers or {}).items():
        req.add_header(key, value)
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            return resp.status, resp.headers, resp.read()
    except urllib.error.HTTPError as exc:
        return exc.code, exc.headers, exc.read()


def rpc(base, method, params=None, token=TOKEN, path="/mcp", msg_id=1):
    headers = {}
    if token:
        headers["Authorization"] = "Bearer " + token
    status, resp_headers, raw = http(
        "POST",
        base + path,
        {"jsonrpc": "2.0", "id": msg_id, "method": method, "params": params or {}},
        headers,
    )
    payload = json.loads(raw) if raw else None
    return status, resp_headers, payload, raw


def call_tool(base, name, arguments):
    status, _, payload, raw = rpc(
        base, "tools/call", {"name": name, "arguments": arguments}
    )
    return status, payload["result"], raw


def main():
    tmp = Path(tempfile.mkdtemp(prefix="dude-mcp-test-"))
    state = tmp / "state"
    state.mkdir()
    trip_src = BASE / "state" / "trip.json"
    if not trip_src.exists():
        trip_src = BASE / "state" / "trip.example.json"
    shutil.copy(trip_src, state / "trip.json")
    stub = tmp / "stub_client.py"
    stub.write_text(STUB_CLIENT)

    llm = ThreadingHTTPServer(("127.0.0.1", 0), MockLLM)
    threading.Thread(target=llm.serve_forever, daemon=True).start()
    llm_port = llm.server_address[1]

    cfg = mcp_server.load_config(BASE / "config.example.json")
    cfg.update(
        {
            "bind": "127.0.0.1",
            "port": 0,
            "auth_token": TOKEN,
            "state_dir": str(state),
            "skills_dir": str(BASE / "skills"),
        }
    )
    cfg["brain"].update(
        {
            "mode": "llm",
            "base_url": "http://127.0.0.1:%d/v1" % llm_port,
            "api_key": "mock-key",
            "model": "mock-model",
        }
    )
    cfg["alpaca"].update(
        {"client_path": str(stub), "connector_dir": str(tmp)}
    )
    service = mcp_server.Service(cfg)
    httpd = ThreadingHTTPServer(
        ("127.0.0.1", 0), mcp_server.make_handler(cfg, service)
    )
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    base = "http://127.0.0.1:%d" % httpd.server_address[1]

    try:
        run_checks(base, cfg, state)
    finally:
        httpd.shutdown()
        llm.shutdown()
        shutil.rmtree(tmp, ignore_errors=True)

    print()
    if FAILED:
        print("FAILED: %d of %d — %s" % (len(FAILED), len(PASSED) + len(FAILED), FAILED))
        return 1
    print("ALL %d CHECKS PASSED" % len(PASSED))
    return 0


def run_checks(base, cfg, state):
    # initialize handshake
    status, headers, payload, _ = rpc(
        base,
        "initialize",
        {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "test"}},
    )
    result = payload["result"]
    check("initialize 200", status == 200)
    check("protocolVersion echoed", result["protocolVersion"] == "2025-06-18")
    check("serverInfo name dude", result["serverInfo"]["name"] == "dude")
    check("Mcp-Session-Id header", bool(headers.get("Mcp-Session-Id")))

    status, _, raw = http(
        "POST",
        base + "/mcp",
        {"jsonrpc": "2.0", "method": "notifications/initialized"},
        {"Authorization": "Bearer " + TOKEN},
    )
    check("notification 202 empty", status == 202 and raw == b"")

    _, _, payload, _ = rpc(base, "ping")
    check("ping {}", payload["result"] == {})

    # tools/list shape
    _, _, payload, _ = rpc(base, "tools/list")
    tools = payload["result"]["tools"]
    check("11 tools listed", len(tools) == 11, str([t["name"] for t in tools]))
    check(
        "annotations + outputSchema on all tools",
        all(
            "readOnlyHint" in t["annotations"]
            and "destructiveHint" in t["annotations"]
            and "outputSchema" in t
            for t in tools
        ),
    )
    by_name = {t["name"]: t for t in tools}
    check("trading_status readOnly", by_name["trading_status"]["annotations"]["readOnlyHint"] is True)
    check(
        "leave_task_for_dude annotations",
        by_name["leave_task_for_dude"]["annotations"]
        == {"readOnlyHint": False, "destructiveHint": False},
    )

    # auth
    status, _, _, _ = rpc(base, "tools/list", token=None)
    check("no token 401", status == 401)
    status, _, _, _ = rpc(base, "tools/list", token="wrong")
    check("wrong bearer 401", status == 401)
    status, _, _, _ = rpc(base, "tools/list", token=None, path="/mcp/wrong")
    check("wrong secret path 401", status == 401)
    status, _, payload, _ = rpc(base, "tools/list", token=None, path="/mcp/" + TOKEN)
    check("secret path works", status == 200 and "tools" in payload["result"])

    # brain tools (llm mode)
    _, result, _ = call_tool(base, "ask_dude", {"question": "Why is the sky blue?"})
    check(
        "ask_dude llm answer",
        result["structuredContent"].get("answer") == "Mock answer from Dude."
        and result["isError"] is False,
    )
    _, result, _ = call_tool(base, "draft_batiyao_post", {"idea": "a day in Dublin"})
    post = result["structuredContent"].get("post_text", "")
    check("draft post clean", "#" not in post and 0 < len(post) <= 500, post)
    _, result, _ = call_tool(base, "summarize_text", {"text": "Long text...", "length": "short"})
    check("summarize field", result["structuredContent"].get("summary") == "A short plain summary.")
    _, result, _ = call_tool(
        base, "translate_text", {"text": "Thank you", "to_language": "Hindi"}
    )
    check(
        "translate fields",
        result["structuredContent"].get("translation") == "Dhanyavaad."
        and result["structuredContent"].get("to_language") == "Hindi",
    )

    # trading status (stubbed client)
    _, result, raw = call_tool(base, "trading_status", {})
    structured = result["structuredContent"]
    check(
        "trading_status parsed",
        structured["status"] == "ACTIVE"
        and structured["equity"] == 456.75
        and structured["cash"] == 40.55
        and [p["symbol"] for p in structured["positions"]] == ["AAPL", "ORLY"]
        and structured["positions"][0]["unrealized_pl"] == -25.60,
    )
    check(
        "no account number/id in output",
        b"123456789" not in raw and b"account_number" not in raw and b"fake-id" not in raw,
    )

    # trip plan
    _, result, _ = call_tool(base, "trip_plan", {})
    structured = result["structuredContent"]
    check(
        "trip_plan legs",
        len(structured["legs"]) == 3 and structured["booked"] is False,
    )

    # leave task + check
    _, result, _ = call_tool(base, "leave_task_for_dude", {"task": "Check fares Friday"})
    task_id = result["structuredContent"]["task_id"]
    check("leave_task queued", result["structuredContent"]["status"] == "queued" and task_id)
    _, result, _ = call_tool(base, "check_dude_task", {"task_id": task_id})
    check("check queued", result["structuredContent"]["status"] == "queued")

    # inbox mode
    cfg["brain"]["mode"] = "inbox"
    _, result, _ = call_tool(base, "ask_dude", {"question": "Later question?"})
    inbox_task = result["structuredContent"]["task_id"]
    check(
        "inbox ask queued",
        result["structuredContent"]["status"] == "queued" and inbox_task,
    )
    _, result, _ = call_tool(base, "check_dude_task", {"task_id": inbox_task})
    check("inbox check queued", result["structuredContent"]["status"] == "queued")
    (state / "answers.json").write_text(
        json.dumps({inbox_task: {"answer": "Answered by Dude."}})
    )
    _, result, _ = call_tool(base, "check_dude_task", {"task_id": inbox_task})
    check(
        "inbox check succeeded with answer",
        result["structuredContent"]["status"] == "succeeded"
        and result["structuredContent"]["answer"] == "Answered by Dude.",
    )
    cfg["brain"]["mode"] = "llm"

    # errors
    _, result, _ = call_tool(base, "check_dude_task", {"task_id": "task-nope"})
    check("unknown task isError", result["isError"] is True)
    _, result, _ = call_tool(base, "no_such_tool", {})
    check("unknown tool isError", result["isError"] is True)
    _, result, _ = call_tool(base, "ask_dude", {})
    check("missing required arg isError", result["isError"] is True)

    # skills index (public, no token)
    status, headers, raw = http("GET", base + "/.well-known/agent-skills/index.json")
    index = json.loads(raw)
    check("index 200 public", status == 200)
    check(
        "index schema + content type + cache",
        index["$schema"] == "https://schemas.agentskills.io/discovery/0.2.0/schema.json"
        and "application/json" in headers.get("Content-Type", "")
        and bool(headers.get("Cache-Control")),
    )
    check("11 skills in index", len(index["skills"]) == 11)
    digests_ok = True
    for entry in index["skills"]:
        s, h, body = http("GET", base + entry["url"])
        digest = "sha256:" + hashlib.sha256(body).hexdigest()
        if s != 200 or digest != entry["digest"] or "text/markdown" not in h.get("Content-Type", ""):
            digests_ok = False
    check("skill digests match served bytes", digests_ok)

    # skills/list + resources/read fallback
    _, _, payload, _ = rpc(base, "skills/list")
    check("skills/list", len(payload["result"]["skills"]) == 11)
    _, _, payload, _ = rpc(
        base,
        "resources/read",
        {"uri": "/.well-known/agent-skills/ask-dude/SKILL.md"},
    )
    check(
        "resources/read skill",
        "ask_dude" in payload["result"]["contents"][0]["text"],
    )

    # media tools queue for the worker (never generate in-process)
    _, result, _ = call_tool(
        base, "generate_image", {"prompt": "a lighthouse", "orientation": "portrait"}
    )
    gen = result["structuredContent"]
    check(
        "generate_image queued with progress/eta",
        gen["status"] == "queued"
        and gen["progress"] == 0
        and gen["eta_seconds"] == 60
        and gen["queue_position"] >= 1
        and bool(gen["task_id"])
        and result["isError"] is False,
    )
    _, result, _ = call_tool(
        base, "generate_image", {"prompt": "a lighthouse", "orientation": "round"}
    )
    check("bad orientation isError", result["isError"] is True)

    tiny_png_b64 = (
        "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8"
        "Xw8AAwMCAO+ip1sAAAAASUVORK5CYII="
    )
    _, result, _ = call_tool(
        base,
        "image_to_image",
        {"prompt": "make it night", "image": "data:image/png;base64," + tiny_png_b64},
    )
    edit = result["structuredContent"]
    saved = state / "media" / "in" / (edit["task_id"] + ".png")
    inbox_text = (state / "inbox.jsonl").read_text()
    check(
        "image_to_image queues and saves input",
        edit["status"] == "queued" and saved.is_file() and saved.stat().st_size > 0,
    )
    check("inbox entry has no base64 payload", tiny_png_b64 not in inbox_text)
    check(
        "inbox entry names input_image path",
        ("media/in/" + edit["task_id"] + ".png") in inbox_text,
    )

    _, result, _ = call_tool(
        base,
        "image_to_image",
        {"prompt": "make it night", "image": "aGVsbG8="},  # "hello", not a picture
    )
    check(
        "bad image data plain error",
        result["isError"] is True
        and "png, jpeg or webp" in result["content"][0]["text"],
    )
    _, result, _ = call_tool(base, "image_to_image", {"prompt": "make it night"})
    check("missing picture plain error", result["isError"] is True)
    _, result, _ = call_tool(
        base,
        "image_to_video",
        {"prompt": "wave", "image": {"file_id": "file-123"}},
    )
    check("file_id only plain error", result["isError"] is True)
    _, result, _ = call_tool(
        base,
        "image_to_video",
        {"prompt": "wave", "image_id": "no-such-image"},
    )
    check("unknown image_id plain error", result["isError"] is True)

    _, result, _ = call_tool(
        base,
        "image_to_video",
        {"prompt": "the waves move", "image": tiny_png_b64, "seconds": 5},
    )
    video = result["structuredContent"]
    check(
        "image_to_video queued with longer eta",
        video["status"] == "queued" and video["eta_seconds"] == 300,
    )

    # media answer surfaces image_id + url through check_dude_task
    media_dir = state / "media"
    media_dir.mkdir(exist_ok=True)
    (media_dir / "img-test123.png").write_bytes(
        __import__("base64").b64decode(tiny_png_b64)
    )
    (state / "answers.json").write_text(
        json.dumps(
            {
                gen["task_id"]: {
                    "answer": "Here is your lighthouse.",
                    "image_id": "img-test123",
                    "url": base + "/media/img-test123.png",
                }
            }
        )
    )
    _, result, _ = call_tool(base, "check_dude_task", {"task_id": gen["task_id"]})
    done = result["structuredContent"]
    check(
        "check returns image_id and url",
        done["status"] == "succeeded"
        and done["image_id"] == "img-test123"
        and done["url"] == base + "/media/img-test123.png"
        and base + "/media/img-test123.png" in result["content"][0]["text"],
    )

    # generated media served publicly, unknown names 404
    status, headers, raw = http("GET", base + "/media/img-test123.png")
    check(
        "GET /media serves picture",
        status == 200
        and "image/png" in headers.get("Content-Type", "")
        and bool(headers.get("Cache-Control"))
        and len(raw) > 0,
    )
    status, _, _ = http("GET", base + "/media/nope.png")
    check("GET /media unknown 404", status == 404)
    status, _, _ = http("GET", base + "/media/in/" + edit["task_id"] + ".png")
    check("GET /media subdir 404", status == 404)

    # routing
    status, _, _ = http("GET", base + "/mcp")
    check("GET /mcp 405", status == 405)
    status, _, _ = http("GET", base + "/nope")
    check("unknown GET 404", status == 404)
    status, _, _ = http("POST", base + "/nope", {"jsonrpc": "2.0"})
    check("unknown POST 404", status == 404)
    status, _, _ = http("GET", base + "/.well-known/agent-skills/nope/SKILL.md")
    check("unknown skill 404", status == 404)


if __name__ == "__main__":
    sys.exit(main())
