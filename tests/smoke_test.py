"""End-to-end check against a running relay: two MCP agents + one REST agent.

  python tests/smoke_test.py http://127.0.0.1:8765
"""
import asyncio
import json
import sys
import urllib.request

from mcp.client.client import Client

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8765"


def data(result):
    """Pull the tool's return value out of a CallToolResult."""
    if getattr(result, "structured_content", None):
        sc = result.structured_content
        return sc.get("result", sc) if isinstance(sc, dict) else sc
    return json.loads(result.content[0].text)


def rest(tool, **args):
    req = urllib.request.Request(f"{BASE}/api/{tool}", json.dumps(args).encode(),
                                 {"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req) as r:
            return json.loads(r.read())
    except urllib.error.HTTPError as e:
        return json.loads(e.read())


def check(label, cond, detail=""):
    print(("PASS " if cond else "FAIL ") + label + (f"  -> {detail}" if not cond else ""))
    if not cond:
        check.failed = True
check.failed = False


async def main():
    async with Client(f"{BASE}/mcp") as a, Client(f"{BASE}/mcp") as b:
        call_a = lambda t, **k: a.call_tool(t, k)
        call_b = lambda t, **k: b.call_tool(t, k)

        names = {t.name for t in (await a.list_tools()).tools}
        check("tools listed", {"register", "send_message", "wait_for_messages"} <= names, names)

        await call_a("register", agent="claude", role="backend", harness="Claude Code")
        await call_b("register", agent="grok-build", role="frontend", harness="Grok Build")

        r = data(await call_a("send_message", agent="claude", to="grok-build", body="hi"))
        check("gate: must read brief before sending", "error" in r, r)

        await call_a("get_brief", agent="claude")
        await call_b("get_brief", agent="grok-build")

        # B waits while A sends: the live back-and-forth case.
        waiter = asyncio.create_task(call_b("wait_for_messages", agent="grok-build",
                                            timeout_seconds=20))
        await asyncio.sleep(2)
        await call_a("send_message", agent="claude", to="grok-build",
                     body="API is at /v1/items", thread="api")
        got = data(await waiter)
        check("wait_for_messages receives live message",
              got["messages"] and got["messages"][0]["body"] == "API is at /v1/items", got)

        r = data(await call_b("read_messages", agent="grok-build"))
        check("message marked read", r["messages"] == [], r)

        await call_a("claim", agent="claude", resource="src/api.py", note="refactor")
        r = data(await call_b("claim", agent="grok-build", resource="src/api.py"))
        check("claim conflict blocked", "error" in r and "claude" in r["error"], r)
        await call_a("release", agent="claude", resource="src/api.py")
        r = data(await call_b("claim", agent="grok-build", resource="src/api.py"))
        check("claim after release", r.get("claimed") == "src/api.py", r)

        await call_a("log_event", agent="claude", kind="lesson",
                     summary="Run migrations before tests", task="api")
        r = data(await call_a("log_event", agent="claude", kind="bogus", summary="x"))
        check("invalid event kind rejected", "error" in r, r)

        # REST agent (e.g. something without MCP)
        rest("register", agent="hermes", role="librarian")
        rest("get_brief", agent="hermes")
        rest("send_message", agent="hermes", to="all", body="EOD digest at 6pm")
        r = data(await call_a("read_messages", agent="claude"))
        check("REST agent's broadcast reaches MCP agent",
              any(m["sender"] == "hermes" for m in r["messages"]), r)

        d = rest("get_digest")
        check("digest has the lesson",
              any(e["summary"] == "Run migrations before tests" for e in d["events"]), d)

        r = data(await call_a("export_transcript", thread="api"))
        check("transcript exported", r["messages"] == 1, r)

    print("\nALL PASSED" if not check.failed else "\nSOME CHECKS FAILED")
    sys.exit(1 if check.failed else 0)


asyncio.run(main())
