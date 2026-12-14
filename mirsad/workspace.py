"""Select a single database before registering any MCP tools."""
import hashlib
import os
from pathlib import Path


def database(base: str, project: str | None = None) -> str:
    if project is None:
        return os.path.expanduser(base)
    if not project.strip() or base == ":memory:":
        raise ValueError("A project needs a name and a file-backed database")
    if project == "@git":
        cwd = Path.cwd().resolve()
        root = next((p for p in (cwd, *cwd.parents) if (p / ".git").exists()), None)
        if root is None:
            raise ValueError("No Git workspace found. Set MIRSAD_PROJECT explicitly.")
        key = "git:" + os.path.normcase(str(root))
    else:
        key = "name:" + project.strip()
    folder = Path(base).expanduser().resolve().with_name(Path(base).name + ".projects")
    folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    return str(folder / (hashlib.sha256(key.encode()).hexdigest() + ".db"))
