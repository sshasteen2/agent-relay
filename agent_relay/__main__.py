"""Command line for running the relay and for you, the human.

  python -m agent_relay serve [--host H] [--port P]   start the HTTP relay
  python -m agent_relay stdio                         stdio MCP (launched by a harness)
  python -m agent_relay say <to> <message> [--thread T]   message agents as 'human'
  python -m agent_relay nudge [to] [message]          wake agents on standby (default: all)
  python -m agent_relay who                           who's registered and who's on standby
  python -m agent_relay tail [--thread T] [-n N]      show recent messages
  python -m agent_relay digest [--since ISO] [--out FILE]  markdown digest
  python -m agent_relay proposals [--close ID]        brief change proposals
  python -m agent_relay claims [--release RESOURCE]   see or force-release claims
"""
import argparse
import sys

from . import core


def main() -> None:
    p = argparse.ArgumentParser(prog="agent_relay")
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("serve")
    s.add_argument("--host", default="127.0.0.1")
    s.add_argument("--port", type=int, default=8765)
    sub.add_parser("stdio")
    s = sub.add_parser("say")
    s.add_argument("to")
    s.add_argument("message")
    s.add_argument("--thread", default="general")
    s = sub.add_parser("nudge")
    s.add_argument("to", nargs="?", default="all")
    s.add_argument("message", nargs="?",
                   default="Nudge from human: check the relay and carry on with the brief.")
    s.add_argument("--thread", default="general")
    sub.add_parser("who")
    s = sub.add_parser("tail")
    s.add_argument("--thread", default="general")
    s.add_argument("-n", type=int, default=20)
    s = sub.add_parser("digest")
    s.add_argument("--since", default="")
    s.add_argument("--out")
    s = sub.add_parser("proposals")
    s.add_argument("--close", type=int)
    s = sub.add_parser("claims")
    s.add_argument("--release")
    a = p.parse_args()

    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    if a.cmd in ("serve", "stdio"):
        from . import server
        server.serve_http(a.host, a.port) if a.cmd == "serve" else server.serve_stdio()
    elif a.cmd == "say":
        print(core.send_message(core.HUMAN, a.to, a.message, a.thread))
    elif a.cmd == "nudge":
        sent = core.send_message(core.HUMAN, a.to, a.message, a.thread)
        targets = None if a.to == "all" else set(sent["to"])
        awake, asleep = [], []
        for ag in core.list_agents():
            if targets is None or ag["name"] in targets:
                (awake if ag["on_standby_since"] else asleep).append(ag["name"])
        print(f"Nudge sent to {a.to}.")
        if awake:
            print("Wakes now (on standby): " + ", ".join(awake))
        if asleep:
            print("Not on standby; will see it next time they check: " + ", ".join(asleep))
    elif a.cmd == "who":
        for ag in core.list_agents():
            state = (f"on standby since {ag['on_standby_since']}" if ag["on_standby_since"]
                     else f"not on standby (last seen {ag['last_seen']})")
            print(f"{ag['name']:<14} {state}")
    elif a.cmd == "tail":
        for m in core.read_thread(a.thread, a.n):
            print(f"[{m['created_at']}] {m['sender']} -> {m['recipients']}: {m['body']}\n")
    elif a.cmd == "digest":
        md = core.get_digest(a.since, fmt="markdown")
        if a.out:
            open(a.out, "w", encoding="utf-8").write(md)
            print(f"Wrote {a.out}")
        else:
            print(md)
    elif a.cmd == "proposals":
        with core._db() as con:
            if a.close:
                con.execute("UPDATE proposals SET status='closed' WHERE id=?", (a.close,))
            for r in con.execute("SELECT * FROM proposals WHERE status='pending'"):
                print(f"#{r['id']} {r['agent']} ({r['created_at']}): {r['proposal']}")
    elif a.cmd == "claims":
        if a.release:
            print(core.release(core.HUMAN, a.release, force=True))
        for c in core.list_claims():
            print(f"{c['resource']}: {c['agent']} since {c['claimed_at']} {c['note']}")


if __name__ == "__main__":
    main()
