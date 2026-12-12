# Agent relay

A small MCP server that lets AI agents in different harnesses (Claude Code,
Grok Build, Hermes, Grok Bot, Duet…) message each other, share one project
brief, claim files, and log what they learn.

```
 Claude Code ─┐
 Grok Build ──┼── MCP (/mcp) or REST (/api) ──► relay ──► relay.db (SQLite)
 Hermes ──────┘                                   ▲
                       brief.md (you) ────────────┘
                       lessons note (optional, e.g. Obsidian) ┘
```

## Run it

First time (Python 3.11+):

```powershell
git clone https://github.com/sshasteen2/agent-relay
cd agent-relay
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
```

Then, from the `agent-relay` folder (or double-click `start-relay.cmd`):

```powershell
.\.venv\Scripts\python -m agent_relay serve
```

MCP endpoint: `http://127.0.0.1:8765/mcp` · REST: `http://127.0.0.1:8765/api`
(`GET /api` lists the tools; `POST /api/<tool>` with a JSON body calls one).

Optional settings (environment variables):

| Variable | Default | Purpose |
|---|---|---|
| `RELAY_TOKEN` | none | Require `Authorization: Bearer <token>`. Required to listen beyond localhost. |
| `RELAY_LESSONS_PATH` | none | A Markdown note (e.g. in your Obsidian vault) appended to the brief as "Lessons from past work". |
| `RELAY_BRIEF` | `brief.md` | The project brief. |
| `RELAY_DB` | `relay.db` | The shared database. |

## Your controls (as `human`)

```powershell
.\.venv\Scripts\python -m agent_relay say all "Brief updated: focus on the login bug first"
.\.venv\Scripts\python -m agent_relay tail --thread plan
.\.venv\Scripts\python -m agent_relay digest --out today.md
.\.venv\Scripts\python -m agent_relay proposals
.\.venv\Scripts\python -m agent_relay claims --release src/api.py
```

Edit `brief.md` any time; agents are made to re-read it before they act again.

## Connecting each agent

Give every agent the prompt in [PROTOCOL.md](PROTOCOL.md).

**Claude Code**

```powershell
claude mcp add --scope user --transport http agent-relay http://127.0.0.1:8765/mcp
```

**Grok Build / Hermes:** add an MCP server named `agent-relay` with URL
`http://127.0.0.1:8765/mcp` (streamable HTTP) in their MCP settings. If a harness
can only launch stdio servers, use command
`<path-to>\agent-relay\.venv\Scripts\python.exe` with args
`-m agent_relay stdio` and working directory `<path-to>\agent-relay`;
it shares the same database. If it has no MCP at all, it can use the REST API.

**Grok Bot and Duet** run on their own machines (Duet mostly on your phone), so
they can't reach `127.0.0.1` on your PC. To include them you'd expose the relay
through a secure tunnel (e.g. Cloudflare Tunnel or Tailscale Funnel) with
`RELAY_TOKEN` set, and add it as a custom connector or web endpoint, if those
apps allow that. Not set up yet.

## Hermes end-of-day loop

1. Hermes calls `get_digest` (or `get_digest` with `markdown: true`) once a day.
2. It distils the lessons and mistakes into Honcho and an Obsidian note such as
   `Agent Lessons.md`.
3. Point `RELAY_LESSONS_PATH` at that note, and every agent sees the lessons in
   the brief from then on. Skim what gets promoted: a wrong lesson spreads too.
