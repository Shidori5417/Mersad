"""Run as a script, without a network connection or model downloads."""
import asyncio
import importlib
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from mirsad.backup import backup, restore
from mirsad.core import Mirsad
from mirsad.workspace import database


def rejects(error, fn, *args):
    try:
        fn(*args)
    except error:
        return
    raise AssertionError(f"Expected {error.__name__}")


def exercise(root):
    base = str(root / "shared.db")
    assert database(base) == base
    rejects(ValueError, database, base, " ")
    assert Path(database(base, "../Atlas")).parent == root / "shared.db.projects"
    a = Mirsad(database(base, "Atlas"))
    b = Mirsad(database(base, "Orion"))
    a.remember_fact("Atlas", "database", "PostgreSQL", "dev", source_ref="docs")
    b.remember_fact("Orion", "database", "SQLite", "dev")
    assert not a.recall("SQLite")["facts"] and not b.recall("PostgreSQL")["facts"]
    assert a.stats()["entities"] == 1 and b.stats()["entities"] == 1
    assert not a.recall("Atlas database", compact=True)["text_hits"]
    a.remember_fact("Orion", "database", "SQLite", "dev")
    a.remember_fact("Atlas", "database", "MariaDB", "other")
    a.remember_fact("Atlas", "şehir", "İSTANBUL", "dev")
    assert a.recall("istanbul")["facts"][0]["predicate"] == "şehir"
    result = a.recall("Atlas database", subject="Atlas")
    assert [f["object"] for f in result["facts"]] == ["PostgreSQL"]
    assert len(result["conflicts"]) == 1 and not result["text_hits"]
    assert not a.recall("database", subject="missing")["facts"]
    with patch("mirsad.semantic.similarities", return_value=[0.15, 0.92]) as rank:
        ranked = a.recall("storage", 1, subject="Atlas", semantic=True)
        assert ranked["facts"][0]["object"] == "PostgreSQL"
        assert all("MariaDB" not in d and "Orion" not in d for d in rank.call_args.args[1])
    if os.getenv("MIRSAD_TEST_MODEL"):
        with patch.dict(os.environ, MIRSAD_MODEL=os.environ["MIRSAD_TEST_MODEL"]):
            b.remember_fact("Transport", "example", "car", "dev")
            b.remember_fact("Food", "example", "banana", "dev")
            assert b.recall("automobile", 1, semantic=True)["facts"][0]["object"] == "car"
    archive = root / "snapshot.mirsad-backup"
    dest = root / "new.db"
    backup(a.db, archive, "test-only")
    assert b"PostgreSQL" not in archive.read_bytes()
    rejects(ValueError, restore, archive, dest, "bad")
    assert not dest.exists()
    restore(archive, dest, "test-only")
    rejects(FileExistsError, restore, archive, dest, "test-only")
    restored = Mirsad(dest)
    assert restored.stats() == a.stats()
    assert restored.db.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
    assert restored.recall("PostgreSQL")["facts"]
    for store in (a, b, restored):
        store.db.close()
    for role, count in [("reader", 8), ("writer", 11), ("owner", 13)]:
        with patch.dict(os.environ, MIRSAD_DB=base, MIRSAD_ROLE=role,
                        MIRSAD_PROJECT="Atlas", MIRSAD_AGENT="fixed"):
            server = importlib.import_module("mirsad.mcp_server")
            if server.ROLE != role:
                server = importlib.reload(server)
            names = {t.name for t in asyncio.run(server.mcp.list_tools())}
            assert len(names) == count
            assert ("resolve_conflict" in names) == (role == "owner")
            assert ("remember_fact" in names) == (role != "reader")
            if role == "writer":
                server.remember_fact("Item", "state", "ok", "caller", confidence=0.6)
                fact = server.current_fact("Item", "state")
                assert fact["source_agent"] == "fixed" and fact["confidence"] == 0.6
            data = json.loads(asyncio.run(server.workspace(None)).body)
            assert data["role"] == role and data["project"] == "Atlas"
            assert len(data["conflicts"]) == 1
            server.m.db.close()


if __name__ == "__main__":
    with TemporaryDirectory() as tmp:
        exercise(Path(tmp))
    print("Workspace, roles, search, backup and restore passed")
