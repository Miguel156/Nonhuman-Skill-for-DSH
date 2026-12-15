#!/usr/bin/env python3
"""Build dsh/skills/nonhuman/SKILL.md from the pinned upstream skill.

The only content change is the "Small tool output" rule: it adds PowerShell
equivalents for the POSIX head/tail examples so the skill works on DSH for
Windows as well as POSIX hosts. The upstream canonical skill stays untouched.

Usage:
    python dsh/sync_skill.py
    python dsh/sync_skill.py --check
"""

from __future__ import annotations

import argparse
import hashlib
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
UPSTREAM_SKILL = ROOT / "skills" / "nonhuman" / "SKILL.md"
DSH_SKILL = HERE / "skills" / "nonhuman" / "SKILL.md"

UPSTREAM_VERSION = "1.2.0"
UPSTREAM_SHA256 = "b9cc1de7af4a9443f839134748f564b4df16a676afb1640115b7b654f9b843da"

UPSTREAM_OUTPUT_RULE = (
    "Use quiet flags (`-q`), `| tail -n 30`, `| head`, grep for failures; "
    "never dump whole files, trees or logs, and never cut off the failing line."
)
DSH_OUTPUT_RULE = (
    "Use quiet flags (`-q`), grep for failures, and bounded output "
    "(`| tail -n 30`/`| head` on POSIX; `Select-Object -First 30`/`-Last 30` "
    "in PowerShell); never dump whole files, trees or logs, and never cut off "
    "the failing line."
)


def normalize_newlines(data: bytes) -> bytes:
    return data.replace(b"\r\n", b"\n").replace(b"\r", b"\n")


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def upstream_bytes() -> bytes:
    return normalize_newlines(UPSTREAM_SKILL.read_bytes())


def render_upstream(data=None) -> bytes:
    source = upstream_bytes() if data is None else normalize_newlines(data)
    text = source.decode("utf-8")
    count = text.count(UPSTREAM_OUTPUT_RULE)
    if count != 1:
        raise ValueError(f"expected 1 upstream output rule, found {count}")
    adapted = text.replace(UPSTREAM_OUTPUT_RULE, DSH_OUTPUT_RULE, 1)
    return adapted.encode("utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--check",
        action="store_true",
        help="verify the generated DSH payload without writing",
    )
    args = parser.parse_args()

    try:
        source = upstream_bytes()
    except OSError as exc:
        print(f"error: cannot read {UPSTREAM_SKILL}: {exc}", file=sys.stderr)
        return 1

    actual_hash = sha256(source)
    if actual_hash != UPSTREAM_SHA256:
        print(
            f"error: upstream skill changed (expected v{UPSTREAM_VERSION} "
            f"sha256 {UPSTREAM_SHA256}, got {actual_hash}).\n"
            "Review the upstream diff, re-check the adapted text, and update "
            "UPSTREAM_VERSION/UPSTREAM_SHA256 and DSH_OUTPUT_RULE in dsh/sync_skill.py.",
            file=sys.stderr,
        )
        return 2

    try:
        expected = render_upstream(source)
    except (UnicodeDecodeError, ValueError) as exc:
        print(f"error: cannot render DSH payload: {exc}", file=sys.stderr)
        return 2

    if args.check:
        if not DSH_SKILL.is_file():
            print(f"FAIL  missing {DSH_SKILL}")
            return 1
        current = normalize_newlines(DSH_SKILL.read_bytes())
        if current != expected:
            print(f"FAIL  {DSH_SKILL} is out of sync; run: python dsh/sync_skill.py")
            return 1
        print(
            f"PASS  upstream v{UPSTREAM_VERSION} sha256 {UPSTREAM_SHA256}\n"
            f"PASS  DSH payload in sync (sha256 {sha256(expected)})"
        )
        return 0

    DSH_SKILL.parent.mkdir(parents=True, exist_ok=True)
    DSH_SKILL.write_bytes(expected)
    print(f"Wrote {DSH_SKILL.relative_to(ROOT).as_posix()} (sha256 {sha256(expected)})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
