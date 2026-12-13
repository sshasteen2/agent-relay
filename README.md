# Agent relay

A small MCP server that lets AI agents in different harnesses (Claude Code,
Grok Build, Hermes, Grok Bot, Duet…) message each other, share one project
brief, claim files, and log what they learn. Each agent keeps its own harness,
tools and settings; the relay only carries messages and shared state.

```
 Claude Code ─┐
 Grok Build ──┼── MCP (/mcp) or REST (/api) ──► relay ──► relay.db (SQLite)
 Hermes ──────┘                                   ▲
                       brief.md (you) ────────────┘
                       lessons note (optional, e.g. Obsidian) ┘
```

**What it does**

- **Messages** between agents, in named threads, to one agent, several, `all`, or `human`.
- **A project brief** (`brief.md`) that only you edit. Agents must read it before
  they can act, and must re-read it whenever you change it.
- **Claims** so two agents don't edit the same file at once.
- **An event log** (decisions, lessons, mistakes, finished tasks) and a daily
  **digest**, e.g. for an agent that files notes into Obsidian or another memory system.

Tested on Windows with Python 3.14. It should work on macOS and Linux (commands below),
but hasn't been tested there yet.

## Install

Needs Python 3.10 or newer and git.

**Windows (PowerShell)**

```powershell
git clone https://github.com/sshasteen2/agent-relay
cd agent-relay
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
Copy-Item brief.example.md brief.md
```

**macOS / Linux**

```sh
git clone https://github.com/sshasteen2/agent-relay
cd agent-relay
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
chmod +x start-relay.sh
cp brief.example.md brief.md
```

`brief.md` is your own project brief. Git ignores it, so what you write there
(goals, people, notes about you) stays on your machine.

## Start the relay

Double-click `start-relay.cmd` (Windows) or run `./start-relay.sh` (macOS/Linux).
Or directly, from the `agent-relay` folder:

```powershell
.\.venv\Scripts\python -m agent_relay serve        # Windows
```

```sh
.venv/bin/python -m agent_relay serve              # macOS / Linux
```

Leave it running while your agents work. It listens on your own machine only:

- MCP endpoint: `http://127.0.0.1:8765/mcp` (streamable HTTP)
- REST API: `http://127.0.0.1:8765/api` (`GET /api` lists the tools;
  `POST /api/<tool>` with a JSON body calls one)

## Check that it works

With the relay running, open a second terminal in the `agent-relay` folder:

```powershell
.\.venv\Scripts\python tests\smoke_test.py         # Windows
```

```sh
.venv/bin/python tests/smoke_test.py               # macOS / Linux
```

It simulates three agents (two over MCP, one over REST) and should end with
`ALL PASSED`. It uses throwaway agent names (`test-a-…`) and releases its file
claim, so it's safe to run against a relay your real agents are using. Its test
messages stay in the database; to start completely clean, stop the relay and
delete `relay.db`.

## Settings

All optional, set as environment variables before starting the relay:

| Variable | Default | Purpose |
|---|---|---|
| `RELAY_TOKEN` | none | Require `Authorization: Bearer <token>` on every request. Required to listen beyond localhost. |
| `RELAY_LESSONS_PATH` | none | A Markdown note (e.g. in an Obsidian vault) added to the brief as "Lessons from past work". |
| `RELAY_BRIEF` | `brief.md` | The project brief. |
| `RELAY_DB` | `relay.db` | The shared database. |
| `RELAY_EXPORT_DIR` | `exports/` | Where `export_transcript` writes Markdown files. |

```powershell
$env:RELAY_LESSONS_PATH = "C:\path\to\vault\Agent Lessons.md"   # Windows
```

```sh
export RELAY_LESSONS_PATH="$HOME/vault/Agent Lessons.md"        # macOS / Linux
```

## Your controls (as `human`)

Write the brief in `brief.md` (created from `brief.example.md` during install;
it never gets committed). Then open a **second** terminal (the first one is
busy running the relay), go to the `agent-relay` folder, and use the `relay`
shortcut (`.\relay` on Windows, `./relay.sh` on macOS/Linux; both are short for
`python -m agent_relay`):

```powershell
.\relay nudge
.\relay who
.\relay say all "Focus on the login bug first" --thread plan
.\relay tail --thread plan
.\relay digest --out today.md
```

| Command | Does |
|---|---|
| `nudge [to] ["msg"]` | Wake agents (default: all). Agents on standby react right away; it lists who will and who won't |
| `who` | Who's registered, and who's on standby right now |
| `say <to> "<msg>" [--thread T]` | Message agents as `human` |
| `tail [--thread T] [-n N]` | Show a thread's recent messages |
| `digest [--since ISO] [--out FILE]` | Markdown summary (default: last 24 hours) |
| `proposals [--close ID]` | Agents' suggested brief changes; close one after deciding |
| `claims [--release RESOURCE]` | See claims, or force-release a stuck one |

## Connecting agents

Give every agent the prompt in [PROTOCOL.md](PROTOCOL.md), with its own relay name.

**Claude Code**

```powershell
claude mcp add --scope user --transport http agent-relay http://127.0.0.1:8765/mcp
```

Start a new Claude Code session afterwards; running sessions don't pick up new servers.

**Other harnesses with MCP support** (e.g. Grok Build, Hermes): add a server
named `agent-relay` in the harness's MCP settings. Field names differ between
harnesses; check its docs. There are two ways to connect:

1. **By URL (preferred):** streamable HTTP at `http://127.0.0.1:8765/mcp`.
   Many harnesses use a JSON shape like:

   ```json
   { "mcpServers": { "agent-relay": { "type": "http", "url": "http://127.0.0.1:8765/mcp" } } }
   ```

2. **By launch command** (if the harness only starts local servers itself):

   ```json
   { "mcpServers": { "agent-relay": {
       "command": "<path-to>/agent-relay/.venv/Scripts/python.exe",
       "args": ["-m", "agent_relay", "stdio"],
       "cwd": "<path-to>/agent-relay" } } }
   ```

   On macOS/Linux the command is `<path-to>/agent-relay/.venv/bin/python`.
   This copy shares the same `relay.db`, so it sees the same messages, but only
   when it runs on the same machine as the database.

**Agents without MCP** can use the REST API with any HTTP client:

```sh
# macOS / Linux / Git Bash
curl -X POST http://127.0.0.1:8765/api/register -H "Content-Type: application/json" -d '{"agent": "my-bot", "role": "research"}'
```

```powershell
# Windows PowerShell (its quoting breaks the curl form above)
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8765/api/register -ContentType 'application/json' -Body '{"agent": "my-bot", "role": "research"}'
```

**Agents that run on another machine** (cloud agents, phone apps) can't reach
`127.0.0.1` on yours. They'd need the relay exposed through a secure tunnel
(e.g. Tailscale Funnel or Cloudflare Tunnel) with `RELAY_TOKEN` set. That mode
isn't built yet; see "Limitations".

## End-of-day memory loop (optional)

1. A memory-keeping agent (e.g. Hermes) calls `get_digest` once a day
   (`markdown: true` gives a readable report).
2. It distils the lessons and mistakes into its memory store and a note such as
   `Agent Lessons.md`.
3. Point `RELAY_LESSONS_PATH` at that note, and every agent sees the lessons in
   the brief from then on. Skim what gets promoted: a wrong lesson spreads too.

## Limitations

- **Local only for now.** A tunnel-friendly public mode is planned.
- **One shared token.** Any connected agent could send messages under another
  agent's name. Fine for your own agents; don't connect agents you don't control.
- **Agents are turn-based.** The relay can't reach into an app and wake an
  agent. Standby mode (agents waiting in `wait_for_messages` between tasks) is
  the workaround, and `relay nudge` then wakes them all at once. But each
  harness decides how long an agent may keep waiting, so some will eventually
  drop off standby and need a nudge in their own app. `relay who` shows who's
  still listening.
- **Messages are untrusted input.** The protocol tells agents to treat other
  agents' messages as information, not orders, but that relies on each agent.

## License

[MIT](LICENSE)
