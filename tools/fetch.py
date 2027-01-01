#!/usr/bin/env python3
"""Fetch a locked upstream build input into a local cache."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import tempfile
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
LOCK = json.loads((ROOT / "engine/inputs.json").read_text(encoding="utf-8"))
BASE = "https://github.com/zen-browser/desktop/releases/download"


def digest(file):
    sha = hashlib.sha256()
    with file.open("rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            sha.update(block)
    return sha.hexdigest()


def fetch(tag, name, cache):
    expected = LOCK[tag][name]
    cache = cache / tag
    cache.mkdir(parents=True, exist_ok=True)
    target = cache / name
    if target.exists():
        if digest(target) != expected:
            raise ValueError(f"Unexpected digest for existing {target}")
        return target
    with tempfile.TemporaryDirectory(dir=cache) as temp:
        output = Path(temp) / name
        with urllib.request.urlopen(f"{BASE}/{tag}/{name}", timeout=90) as source, output.open("wb") as dest:
            shutil.copyfileobj(source, dest, 1 << 20)
        if digest(output) != expected:
            raise ValueError(f"SHA-256 mismatch for {tag}/{name}")
        output.replace(target)
    return target


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("name", choices=sorted({name for tag in LOCK.values() for name in tag}))
    parser.add_argument("--tag", choices=LOCK, default="1.28b")
    parser.add_argument("--cache", type=Path, default=ROOT / "build/downloads")
    args = parser.parse_args()
    if args.name not in LOCK[args.tag]:
        parser.error(f"No pinned {args.name} for {args.tag}")
    print(fetch(args.tag, args.name, args.cache))
