# Dude — Batiyao MCP service

Tools for Batiyao AI, mainly for its owner's own use from the Batiyao app.
Streamable-HTTP MCP (JSON-RPC 2.0), Python 3.12 stdlib only.

The A2A x402 supplier version lives in `~/workspace/batiyao-a2a/`
(built, tested, dormant). This MCP service is the one the owner chose:
Batiyao's on-phone AI drives the tools; there is no payment.

## Tools

| Tool | What it does |
| --- | --- |
| `ask_dude` | Ask Dude a question, get his answer |
| `check_dude_task` | Check on a queued question/task, get the answer |
| `draft_batiyao_post` | Draft a ≤500-char, hashtag-free Batiyao post |
| `summarize_text` | Summarize pasted text |
| `translate_text` | Translate text between languages |
| `trading_status` | Live Alpaca equity/cash/holdings — **read-only, no orders, never the account number** |
| `trip_plan` | 2027 Dublin–Myanmar–India plan + best fares (nothing booked) |
| `leave_task_for_dude` | Queue a task/note for Dude to pick up later |
| `generate_image` | Make a new picture from words (queued; poll `check_dude_task`) |
| `image_to_image` | Change a sent picture into a new picture (queued; poll) |
| `image_to_video` | Animate a sent picture into a short video (queued; poll) |

Agent Skills for each job are in `skills/<name>/SKILL.md`, published
at `/.well-known/agent-skills/index.json` (public, per Batiyao docs;
contains nothing private). Digests are computed from the exact file
bytes, so they always match.

## Brain modes (`config.json` → `brain.mode`)

- `inbox` (default): `ask_dude` / `draft_batiyao_post` /
  `summarize_text` / `translate_text` queue into `state/inbox.jsonl`
  and return a `task_id`; the main assistant answers later by writing
  `state/answers.json` (`{task_id: {"answer": "..."}}`), and
  `check_dude_task` then returns it.
- `llm`: answers immediately via an OpenAI-compatible
  `/chat/completions` endpoint. Put `base_url`, `model`, `api_key`
  in `config.json` only — never in chat.

## Media tools (pictures and video)

`generate_image`, `image_to_image` and `image_to_video` always queue,
whatever the brain mode: this process cannot generate media. The flow:

1. The tool validates the input (prompt; optional `orientation` /
   `seconds`; for edits/animation a picture as base64 or a
   `{download_url, file_id}` file object — png/jpeg/webp, at most
   8 MB, sniffed by magic bytes — or the `image_id` of a picture
   this service made earlier). An uploaded picture is saved to
   `state/media/in/<task_id>.<ext>`; the inbox entry in
   `state/inbox.jsonl` carries the prompt and the `input_image`
   path (or `image_id`), never the picture bytes.
2. It returns at once: `task_id`, `status: queued`, `progress: 0`,
   `message`, `eta_seconds` (60, or 300 for video),
   `queue_position`. Batiyao polls `check_dude_task`.
3. A Muse hook worker picks the task up, generates with Muse's
   media tools, saves the result directly in `state/media/` under
   an unguessable name, and writes `state/answers.json`:
   `{task_id: {"answer": "...", "image_id": "...", "url":
   "https://<host>/media/<file>"}}` (or `video_id` for video).
4. `check_dude_task` then returns `status: succeeded` with the
   `image_id`/`video_id` and `url` in structured content.

`GET`/`HEAD /media/<filename>` serves files directly in
`state/media/` with no auth — Batiyao's docs require media links to
work without signing in, so filenames must be unguessable. Only
plain filenames with png/jpg/jpeg/webp/mp4 extensions are served;
everything else (including `state/media/in/` uploads) is 404.

## Run

```sh
cd ~/workspace/batiyao-mcp
python3 test_e2e.py   # 53 checks, mock LLM + stubbed Alpaca client
./run.sh              # binds 127.0.0.1:8788
```

`dude-mcp.service` is a systemd user unit — **not enabled**. To use
it later: copy to `~/.config/systemd/user/`, then
`systemctl --user enable --now dude-mcp`.

## Auth — read this

Everything under `/mcp` requires the secret token in
`config.json` (`auth_token`, file mode 0600). Two ways in:

- Header: `Authorization: Bearer <token>`
- Secret path: `POST /mcp/<token>` (if Batiyao's add-service flow
  only takes an address)

The token is full access to `trading_status`, `trip_plan` and the
inbox. Treat the secret-path address like a password; don't post it
anywhere. Rotate by generating a new token into `config.json` and
restarting. The server never logs the token or request paths.
`trading_status` is read-only by construction (it only ever calls
`get_account_info` / `get_all_positions` on the Alpaca client) and
strips the account number/id from output.

## Adding it in Batiyao (once a public hostname exists)

1. Choose the public https route (still open): **Tailscale Funnel**
   (quickest, stable `*.ts.net` address) or **Cloudflare Tunnel**
   with the owner's own domain (tidier). The server stays on
   `127.0.0.1:8788` behind the tunnel.
2. Set `public_base_url` in `config.json` to `https://<host>`.
3. In the Batiyao app, add the MCP service with address
   `https://<host>/mcp` and the token as a Bearer header if the app
   asks for one; otherwise use the secret-path address
   `https://<host>/mcp/<token>`.
4. Batiyao fetches `https://<host>/.well-known/agent-skills/index.json`
   itself — nothing to register. Then in chat: `/dude how's my
   trading account?` (name the service, or reply to its answer).
5. Optional: configure the LLM brain so answers are immediate
   instead of queued.

## Files

- `server.py` — the service (stdlib only)
- `config.json` (0600, real token) / `config.example.json`
- `skills/` — Agent Skills; `.well-known/agent-skills/index.json`
  is generated on startup and served live
- `state/trip.json` — trip plan data (edit to update fares)
- `state/inbox.jsonl`, `state/answers.json` — queued tasks/answers
- `state/media/` — generated pictures/videos (served at `/media/`);
  `state/media/in/` — uploaded input pictures (never served)
- `test_e2e.py`, `run.sh`, `dude-mcp.service`
