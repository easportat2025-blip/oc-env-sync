#!/usr/bin/env python3
"""Validate a public cloud-sync snapshot (stdlib only, runs locally and in Actions).

Checks: latest.json parses, has required fields, contains no secret-like keys,
and the encrypted blob it references exists. With --check-fresh also fails
(exit 10) when updated_at is older than --max-age-min minutes.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

FORBIDDEN_KEY_RE = re.compile(r"token|secret|password|passwd|api_?key|private_?key", re.IGNORECASE)


def find_forbidden_keys(obj: object, path: str = "$") -> list[str]:
    hits: list[str] = []
    if isinstance(obj, dict):
        for key, value in obj.items():
            if FORBIDDEN_KEY_RE.search(str(key)) and not str(key).endswith("_present"):
                hits.append(f"{path}.{key}")
            hits.extend(find_forbidden_keys(value, f"{path}.{key}"))
    elif isinstance(obj, list):
        for i, item in enumerate(obj):
            hits.extend(find_forbidden_keys(item, f"{path}[{i}]"))
    return hits


def parse_iso(value: str) -> datetime:
    text = value.strip()
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    parsed = datetime.fromisoformat(text)
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed


def validate(latest_path: Path, encrypted_dir: Path) -> list[str]:
    errors: list[str] = []
    if not latest_path.is_file():
        return [f"latest.json missing: {latest_path}"]
    try:
        data = json.loads(latest_path.read_text(encoding="utf-8-sig"))
    except Exception as exc:
        return [f"latest.json does not parse: {exc}"]
    if data.get("schema") != 1:
        errors.append(f"unsupported schema: {data.get('schema')!r}")
    if not data.get("updated_at"):
        errors.append("missing updated_at")
    else:
        try:
            parse_iso(str(data["updated_at"]))
        except Exception:
            errors.append(f"updated_at not ISO8601: {data['updated_at']!r}")
    for path in find_forbidden_keys(data):
        errors.append(f"forbidden secret-like key in public snapshot: {path}")
    enc_name = data.get("encrypted_file")
    if not enc_name:
        errors.append("missing encrypted_file reference")
    else:
        enc_path = encrypted_dir / Path(str(enc_name)).name
        if not enc_path.is_file() or enc_path.stat().st_size < 100:
            errors.append(f"referenced encrypted blob missing/too small: {enc_path}")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate public cloud-sync status snapshot.")
    parser.add_argument("latest", nargs="?", default="status/latest.json")
    parser.add_argument("--check-fresh", action="store_true", help="also fail (exit 10) when snapshot is stale")
    parser.add_argument("--max-age-min", type=int, default=45)
    args = parser.parse_args()

    latest = Path(args.latest)
    errors = validate(latest, latest.parent / "encrypted")
    if errors:
        for e in errors:
            print(f"FAIL: {e}")
        return 1
    print(f"OK: {latest} valid")
    if args.check_fresh:
        data = json.loads(latest.read_text(encoding="utf-8-sig"))
        age_min = (datetime.now(timezone.utc) - parse_iso(str(data["updated_at"]))).total_seconds() / 60
        print(f"age: {age_min:.1f} min (limit {args.max_age_min})")
        if age_min > args.max_age_min:
            print(f"STALE: last sync {age_min:.0f} min ago")
            return 10
    return 0


if __name__ == "__main__":
    sys.exit(main())
