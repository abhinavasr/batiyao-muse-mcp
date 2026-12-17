# Dude — Batiyao MCP service

Tools for Batiyao AI, mainly for its owner's own use from the Batiyao app.
Streamable-HTTP MCP (JSON-RPC 2.0), Python 3.12 stdlib only — no
dependencies to install.

Batiyao's on-phone AI drives the tools; there is no payment. (Batiyao
also supports A2A "x402 supplier" agents paid in BuckBuck — a different
shape: the agent is the conversationalist and gets listed after admin
approval. This service is the MCP variant: discrete tools, named
explicitly in chat, mainly for yourself.)

Docs: <https://developer.batiyao.com/> — see the MCP services page.

## Tools

| Tool | What it does |
| --- | --- |
| `ask_dude` | Ask Dude a question, get his answer |
| `check_dude_task` | Check on a queued question/task, get the answer |
| `draft_batiyao_post` | Draft a ≤500-char, hashtag-free Batiyao post |
| `summarize_text` | Summarize pasted text |
| `translate_text` | Translate text between languages |
| `trading_status` | Live Alpaca equity/cash/holdings — **read-only, no orders, never the account number** |
| `trip_plan` | Serves trip-plan data from `state/trip.json` |
| `leave_task_for_dude` | Queue a task/note for Dude to pick up later |
| `generate_image` | Make a new picture from words (queued; poll `check_dude_task`) |
| `image_to_image` | Change ONE picture you send into a new picture (queued; poll `check_dude_task`) |
| `image_to_video` | Animate ONE picture you send into a short video (queued; poll `check_dude_task`) |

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

## Run locally

```sh
cp config.example.json config.json   # then edit: set a strong auth_token
chmod 600 config.json
cp state/trip.example.json state/trip.json   # optional, edit to taste
python3 test_e2e.py   # 53 checks, mock LLM + stubbed Alpaca client
./run.sh              # binds 127.0.0.1:8788
```

`dude-mcp.service` is a systemd user unit. To use it:
copy to `~/.config/systemd/user/`, then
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

## Publishing it (the steps that worked)

The server binds localhost only; a tunnel gives it a public https
hostname. This was published from inside a Muse VM behind an egress
proxy, which shaped a few steps — notes below flag what's
environment-specific.

### 1. Cloudflare Tunnel + your domain

1. Sign up at cloudflare.com (free plan). Add your domain as a site
   and switch its nameservers at your registrar to Cloudflare's two
   nameservers. (If the domain is already on Cloudflare, skip this.)
2. Zero Trust dashboard (<https://one.dash.cloudflare.com>) →
   **Networks → Tunnels → Create a tunnel → Cloudflared**, name it
   e.g. `dude-mcp`.
3. The dashboard shows an install command containing the tunnel
   token. **Don't paste that token into chat or commit it.** Save it
   to `tunnel_token.txt` next to `run-tunnel.sh`, mode 0600. If it
   ever leaks, refresh it in the dashboard and replace the file.
4. Add a **Public Hostname** to the tunnel: subdomain `muse`, your
   domain, service type **HTTP** (not HTTPS — the origin is plain
   HTTP on localhost; HTTPS here gives you a 502 with a TLS error),
   URL `localhost:8788`.
5. Set `public_base_url` in `config.json` to `https://muse.<domain>`.

### 2. Run the tunnel

Normally this is just:

```sh
cloudflared tunnel --no-autoupdate run --token "$(cat tunnel_token.txt)"
```

**Muse VM wrinkle:** inside Muse, raw TCP/UDP egress is off by
default and traffic goes through an HTTP egress proxy, which
cloudflared can't use for its edge connection (QUIC/UDP gets
`operation not permitted`; TCP gets intercepted by the proxy and the
TLS handshake fails). Two things fixed it:

1. In the **web app** (muse.ai — the Android app doesn't show
   this screen): **Settings → Permissions → Manage permissions →
   Direct network protocols**, set **External DNS**, **Other TCP**
   and **Other UDP** from Deny to Ask. External DNS is what lets
   cloudflared resolve the edge (`_v2-origintunneld._tcp.argotunnel.com`
   SRV lookup); without it, edge discovery fails.
2. `edge_forwarder.py` bridges the last mile: it listens on
   `127.0.0.1:17844` and forwards each connection through the egress
   proxy with HTTP `CONNECT` to `region1.v2.argotunnel.com:7844`,
   preserving end-to-end TLS. Point cloudflared at it:

   ```sh
   TUNNEL_EDGE=127.0.0.1:17844 TUNNEL_TRANSPORT_PROTOCOL=http2 \
     cloudflared tunnel --no-autoupdate --no-prechecks \
     run --token "$(cat tunnel_token.txt)"
   ```

   `run-tunnel.sh` does exactly this (starts the forwarder, then
   cloudflared). Outside Muse you don't need the forwarder — plain
   cloudflared works.

Alternatives that didn't pan out from inside the VM: Cloudflare quick
tunnels (`trycloudflare.com` is blocked by the egress proxy),
localtunnel (needs raw TCP), Tailscale Funnel (needs your Tailscale
account; fine if you have one).

### 3. Verify from outside

```sh
curl https://muse.<domain>/.well-known/agent-skills/index.json   # 200, 8 skills
curl -X POST https://muse.<domain>/mcp -d '{"jsonrpc":"2.0","id":1,"method":"tools/list"}'  # 401, no token
curl -X POST https://muse.<domain>/mcp/<token> \
  -H 'Content-Type: application/json' \
  -d '{"jsonrpc":"2.0","id":1,"method":"tools/list"}'            # 200, 8 tools
```

### 4. Add it in Batiyao

In the Batiyao app, add the MCP service with address
`https://muse.<domain>/mcp` and the token as a Bearer header if the
app asks for one; otherwise use the secret-path address
`https://muse.<domain>/mcp/<token>`. Name it **dude**. Batiyao
fetches the Agent Skills index itself — nothing to register. Then in
chat: `/dude how's my trading account?` (name the service, or reply
to its answer).

### 5. Keep it up

`ensure-up.sh` is an idempotent watchdog: checks the local and
public skills index, restarts the server/tunnel if either is down,
prints `OK` when healthy. Run it on a schedule (cron, or a Muse
scheduled task every ~15 minutes) so the service survives restarts
and VM replacements. Silent when healthy; only surface failures.

## Files

- `server.py` — the service (stdlib only)
- `config.example.json` — copy to `config.json` (0600, real token;
  gitignored)
- `skills/` — Agent Skills; `.well-known/agent-skills/index.json`
  is generated on startup and served live
- `state/trip.example.json` — copy to `state/trip.json` and edit
- `state/inbox.jsonl`, `state/answers.json` — queued tasks/answers
  (gitignored)
- `edge_forwarder.py`, `run-tunnel.sh` — tunnel runner (see above)
- `ensure-up.sh` — watchdog
- `tunnel.py` — localtunnel fallback client (unused if Cloudflare works)
- `test_e2e.py`, `run.sh`, `dude-mcp.service`

## Secrets checklist before committing anything

- `config.json` (auth token, LLM key) — gitignored, mode 0600
- `tunnel_token.txt` — gitignored, mode 0600
- `state/` contents (inbox, answers, logs, real trip data) — gitignored
- The secret-path address is a password; rotate `auth_token` if shared
