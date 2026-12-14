"""MIRSAD command line — the same operations the MCP tools expose.

Examples:
    python -m mirsad.cli --db ~/mirsad.db fact "Project X" uses_cache Redis --agent agent-a
    python -m mirsad.cli --db ~/mirsad.db why Redis
    python -m mirsad.cli --db ~/mirsad.db export > DECISIONS.md
"""

from __future__ import annotations

import argparse
import json
import os
from getpass import getpass
from pathlib import Path

from .workspace import database

from .core import Mirsad


def main() -> None:
    p = argparse.ArgumentParser(prog="mirsad")
    p.add_argument("--db", default=os.getenv("MIRSAD_DB"))
    p.add_argument("--project", default=os.getenv("MIRSAD_PROJECT"))
    sub = p.add_subparsers(dest="cmd", required=True)

    f = sub.add_parser("fact")
    f.add_argument("subject")
    f.add_argument("predicate")
    f.add_argument("value")
    f.add_argument("--agent", default="user")

    c = sub.add_parser("current")
    c.add_argument("subject")
    c.add_argument("predicate")

    t = sub.add_parser("timeline")
    t.add_argument("subject")

    w = sub.add_parser("why")
    w.add_argument("topic")

    r = sub.add_parser("recall")
    r.add_argument("query")

    sub.add_parser("conflicts")
    r.add_argument("--subject")
    r.add_argument("--semantic", action="store_true")
    r.add_argument("--compact", action="store_true")
    r.add_argument("--limit", type=int, default=10)
    for command in ("backup", "restore"):
        sub.add_parser(command).add_argument("archive", type=Path)
    sub.add_parser("stats")
    sub.add_parser("export")

    # Owner-only true delete. Deliberately NOT an MCP tool: agents can
    # never delete memory; only someone with local shell access can,
    # and only with an explicit --yes (dry-run counts otherwise).
    pg = sub.add_parser(
        "purge",
        help="permanently delete records matching terms (owner only; "
             "dry-run unless --yes)")
    pg.add_argument("--term", action="append", default=[],
                    help="substring to match (repeatable)")
    pg.add_argument("--fact", action="append", default=[],
                    metavar="Subject:predicate",
                    help="exact fact to delete (repeatable)")
    pg.add_argument("--yes", action="store_true",
                    help="actually delete (default: dry-run, counts only)")

    args = p.parse_args()
    path = database(args.db or ("~/mirsad.db" if args.project else "mirsad.db"), args.project)
    if args.cmd in ("backup", "restore"):
        from .backup import backup, restore
        from contextlib import closing
        import sqlite3
        try:
            if args.cmd == "backup":
                if not Path(path).is_file():
                    p.error("Database does not exist")
                password = getpass("New passphrase: ")
                if password != getpass("Repeat passphrase: "):
                    p.error("Passphrases do not match")
                with closing(sqlite3.connect(Path(path).resolve().as_uri() + "?mode=ro", uri=True)) as db:
                    backup(db, args.archive, password)
            else:
                restore(args.archive, path, getpass("Passphrase: "))
        except (ValueError, OSError, sqlite3.Error) as exc:
            p.error(str(exc))
        return
    m = Mirsad(path)

    if args.cmd == "fact":
        out = m.remember_fact(args.subject, args.predicate, args.value, source_agent=args.agent)
    elif args.cmd == "current":
        out = m.current_fact(args.subject, args.predicate)
    elif args.cmd == "timeline":
        out = m.timeline(args.subject)
    elif args.cmd == "why":
        out = m.why(args.topic)
    elif args.cmd == "recall":
        out = m.recall(args.query, args.limit, subject=args.subject,
                       semantic=args.semantic, compact=args.compact)
    elif args.cmd == "conflicts":
        out = m.open_conflicts()
    elif args.cmd == "stats":
        out = m.stats()
    elif args.cmd == "export":
        print(m.export_markdown())
        return
    elif args.cmd == "purge":
        exact = []
        for spec in args.fact:
            subject, sep, predicate = spec.rpartition(":")
            if not sep or not subject or not predicate:
                p.error(f"--fact expects Subject:predicate, got {spec!r}")
            exact.append((subject, predicate))
        if not args.term and not exact:
            p.error("purge needs at least one --term or --fact")
        out = m.purge_matching(args.term, exact, dry_run=not args.yes)
        if not args.yes:
            out["note"] = ("dry-run: nothing deleted; "
                           "re-run with --yes to purge")
    print(json.dumps(out, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
