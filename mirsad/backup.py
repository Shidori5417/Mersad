"""Encrypted, consistent SQLite snapshots for small local stores."""
from contextlib import closing
import os
from pathlib import Path
import sqlite3

from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.scrypt import Scrypt
from cryptography.exceptions import InvalidTag


MAGIC = b"MIRSAD01"


def _cipher(password, salt):
    if not password:
        raise ValueError("Empty passphrase")
    key = Scrypt(salt=salt, length=32, n=2**16, r=8, p=1).derive(password.encode())
    return AESGCM(key)


def _create(path, data):
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_BINARY", 0), 0o600)
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
    except BaseException:
        Path(path).unlink(missing_ok=True)
        raise


def backup(db, destination, password):
    salt, nonce = os.urandom(16), os.urandom(12)
    with closing(sqlite3.connect(":memory:")) as snapshot:
        db.backup(snapshot)
        raw = snapshot.serialize()
    encrypted = _cipher(password, salt).encrypt(nonce, raw, MAGIC)
    _create(destination, MAGIC + salt + nonce + encrypted)


def restore(source, destination, password):
    blob = Path(source).read_bytes()
    if not blob.startswith(MAGIC) or len(blob) < 52:
        raise ValueError("Invalid backup format")
    try:
        raw = _cipher(password, blob[8:24]).decrypt(blob[24:36], blob[36:], MAGIC)
    except InvalidTag:
        raise ValueError("Incorrect passphrase or damaged backup") from None
    if any(Path(str(destination) + ext).exists() for ext in ("-wal", "-shm", "-journal")):
        raise FileExistsError("Database sidecars exist. Select a fresh destination.")
    _create(destination, raw)
