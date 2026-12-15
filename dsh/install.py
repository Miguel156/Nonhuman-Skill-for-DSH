#!/usr/bin/env python3
"""Install the DSH-adapted nonhuman skill into DeepSeek Harness.

Default destination:
    $DSH_SKILLS_DIR, or <DSH_HOME>/skills, or ~/.dsh/skills

Usage:
    python dsh/install.py
    python dsh/install.py --project
    python dsh/install.py --dest "C:/path/to/skills"
    python dsh/install.py --dry-run
"""

from __future__ import annotations

import argparse
import os
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SOURCE = HERE / "skills" / "nonhuman"
SKILL_NAME = "nonhuman"


def default_destination() -> Path:
    if os.environ.get("DSH_SKILLS_DIR"):
        return Path(os.environ["DSH_SKILLS_DIR"]).expanduser()
    dsh_home = os.environ.get("DSH_HOME")
    base = Path(dsh_home).expanduser() if dsh_home else Path.home() / ".dsh"
    return base / "skills"


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Install the nonhuman skill into DeepSeek Harness (DSH).",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Default destination: $DSH_SKILLS_DIR, else <DSH_HOME>/skills, else ~/.dsh/skills.\n"
            "An existing <destination>/nonhuman is replaced; unrelated skills are untouched."
        ),
    )
    parser.add_argument("--dest", help="explicit destination skills directory")
    parser.add_argument(
        "--project",
        action="store_true",
        help="install into <current-directory>/.dsh/skills for project scope",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="show the plan without writing files",
    )
    args = parser.parse_args()

    if args.dest and args.project:
        parser.error("use either --dest or --project, not both")

    if args.dest:
        dest = Path(args.dest).expanduser().resolve()
    elif args.project:
        dest = (Path.cwd() / ".dsh" / "skills").resolve()
    else:
        dest = default_destination().resolve()

    source_file = SOURCE / "SKILL.md"
    if not source_file.is_file():
        print(
            "error: DSH skill payload is missing or incomplete: "
            f"{source_file}\nRun 'python dsh/sync_skill.py' from the repository root first.",
            file=sys.stderr,
        )
        return 2

    target = dest / SKILL_NAME
    print(f"Repository : {HERE.parent}")
    print(f"Destination: {dest}")
    print(f"Skill      : {SKILL_NAME} -> {target / 'SKILL.md'}")

    if args.dry_run:
        print("Dry run only - no files were written.")
        return 0

    try:
        dest.mkdir(parents=True, exist_ok=True)
        if target.is_symlink() or target.is_file():
            target.unlink()
        elif target.is_dir():
            shutil.rmtree(target)
        shutil.copytree(SOURCE, target)
        installed_file = target / "SKILL.md"
        installed_file.write_bytes(
            installed_file.read_bytes().replace(b"\r\n", b"\n").replace(b"\r", b"\n")
        )
    except Exception as exc:
        print(f"error: installation failed: {exc}", file=sys.stderr)
        return 1

    print()
    print(f"Installed {SKILL_NAME} into {dest}")
    print("DSH watches the skill roots and refreshes the catalog without a restart.")
    print(
        "Use /nonhuman or ask for implementation, bug-fix or refactor work; "
        "the skill description covers those tasks."
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
