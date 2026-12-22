"""Append-only hash-chained log: editing an old line breaks the chain."""

import hashlib
import json
import time
from pathlib import Path

GENESIS = "0" * 64


def _digest(previous: str, body: str) -> str:
    return hashlib.sha256((previous + body).encode()).hexdigest()


def read(path: Path) -> list[dict]:
    """Reads and checks the whole chain; raises ValueError if it was altered."""
    if not path.exists():
        return []
    events, previous = [], GENESIS
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        row = json.loads(line)
        body = json.dumps(row["event"], ensure_ascii=False, sort_keys=True)
        if row["prev"] != previous or row["hash"] != _digest(previous, body):
            raise ValueError(f"{path}: chain broken at line {number}")
        previous = row["hash"]
        events.append(row["event"])
    return events


def append(path: Path, kind: str, **data) -> dict:
    read(path)
    previous = GENESIS
    if path.exists() and (text := path.read_text(encoding="utf-8").strip()):
        previous = json.loads(text.splitlines()[-1])["hash"]
    event = {"kind": kind, "time": time.strftime("%Y-%m-%dT%H:%M:%S%z"), **data}
    body = json.dumps(event, ensure_ascii=False, sort_keys=True)
    row = {"prev": previous, "hash": _digest(previous, body), "event": event}
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")
    return event


def tree_hash(paths: list[Path]) -> str:
    """Content hash of the evaluator (code and sets), independent of the folder."""
    digest = hashlib.sha256()
    for path in sorted(paths, key=lambda p: p.name):
        digest.update(path.name.encode() + b"\0" + path.read_bytes() + b"\0")
    return digest.hexdigest()
