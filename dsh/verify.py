#!/usr/bin/env python3
"""Offline verification for the DSH-adapted nonhuman skill.

Checks the installed skill, the pinned upstream source, the synchronized DSH
payload and the installer behavior in temporary directories. It makes no
network requests, runs no model calls and does not modify the installed skill.
"""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))

from sync_skill import (  # noqa: E402
    DSH_OUTPUT_RULE,
    DSH_SKILL,
    UPSTREAM_OUTPUT_RULE,
    UPSTREAM_SHA256,
    UPSTREAM_SKILL,
    UPSTREAM_VERSION,
    normalize_newlines,
    render_upstream,
    sha256,
)

SKILL_NAME = "nonhuman"
INSTALLER = HERE / "install.py"
TRUTHY = {"true", "yes", "on", "1"}
FALSY = {"false", "no", "off", "0"}


def default_destination() -> Path:
    if os.environ.get("DSH_SKILLS_DIR"):
        return Path(os.environ["DSH_SKILLS_DIR"]).expanduser()
    dsh_home = os.environ.get("DSH_HOME")
    base = Path(dsh_home).expanduser() if dsh_home else Path.home() / ".dsh"
    return base / "skills"


def run(cmd, cwd=None, env=None):
    return subprocess.run(
        cmd,
        cwd=str(cwd) if cwd else None,
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        timeout=60,
    )


def output(proc) -> str:
    return proc.stdout.decode("utf-8", errors="replace").strip()


def parse_frontmatter(text: str):
    if not text.startswith("---\n"):
        return None, text
    parts = text.split("---", 2)
    if len(parts) != 3 or parts[0] != "":
        return None, text
    fields = {}
    for line in parts[1].splitlines():
        if not line or line[0] in " \t" or ":" not in line:
            continue
        key, value = line.split(":", 1)
        fields[key.strip()] = value.strip()
    return fields, parts[2]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dest", help="installed skills directory to verify")
    parser.add_argument(
        "--project", action="store_true", help="verify <current-directory>/.dsh/skills"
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

    failures = []
    passed = 0

    def check(label: str, condition: bool, detail: str = "") -> None:
        nonlocal passed
        if condition:
            passed += 1
            print(f"PASS  {label}")
        else:
            failures.append(label if not detail else f"{label}: {detail}")
            print(f"FAIL  {label}" + (f" - {detail}" if detail else ""))

    print(f"Verifying DSH skill installation in: {dest}")
    installed = dest / SKILL_NAME / "SKILL.md"
    check(f"directory bundle layout {SKILL_NAME}/SKILL.md exists", installed.is_file())
    if not installed.is_file():
        print("\nRe-run: python dsh/install.py")
        return 1

    raw = normalize_newlines(installed.read_bytes())
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        check("installed skill is valid UTF-8", False, str(exc))
        return 1

    frontmatter, _ = parse_frontmatter(text)
    fields = frontmatter or {}
    check("YAML frontmatter is present", frontmatter is not None)
    check("frontmatter name is exactly 'nonhuman'", fields.get("name") == SKILL_NAME)
    description = fields.get("description", "")
    check(
        "description is present and covers coding tasks",
        bool(description)
        and "implementation" in description
        and "bug-fix" in description
        and "refactor" in description,
    )

    disable_model = fields.get("disable-model-invocation", "false").strip().strip('"\'').lower()
    user_invocable = fields.get("user-invocable", "true").strip().strip('"\'').lower()
    check(
        "model invocation is enabled",
        disable_model not in TRUTHY,
        "disable-model-invocation is set",
    )
    check(
        "explicit /nonhuman invocation is enabled",
        user_invocable not in FALSY,
        "user-invocable is false",
    )

    required_sections = (
        "## Fewer calls",
        "## Less output",
        "## Small tool output",
        "## Never cut",
    )
    missing_sections = [section for section in required_sections if section not in text]
    check(
        "all four core rule sections are present",
        not missing_sections,
        ", ".join(missing_sections),
    )
    check(
        "DSH guidance gives a PowerShell output cap",
        "Select-Object -First 30" in text and "-Last 30" in text,
    )

    try:
        upstream = normalize_newlines(UPSTREAM_SKILL.read_bytes())
        expected = render_upstream(upstream)
        upstream_error = ""
    except Exception as exc:
        upstream = b""
        expected = b""
        upstream_error = str(exc)

    check(
        f"upstream canonical skill matches v{UPSTREAM_VERSION} SHA-256",
        not upstream_error and sha256(upstream) == UPSTREAM_SHA256,
        upstream_error or sha256(upstream),
    )
    check(
        "DSH payload exists and is in sync with dsh/sync_skill.py",
        DSH_SKILL.is_file()
        and normalize_newlines(DSH_SKILL.read_bytes()) == expected,
    )
    check(
        "installed skill matches the DSH payload (LF-normalized)",
        raw == expected,
    )
    restored = text.replace(DSH_OUTPUT_RULE, UPSTREAM_OUTPUT_RULE, 1).encode("utf-8")
    check(
        "upstream skill differs only in the documented output rule",
        DSH_OUTPUT_RULE in text and restored == upstream,
    )

    with tempfile.TemporaryDirectory(prefix="dsh-nonhuman-verify-") as tmp_name:
        tmp = Path(tmp_name)

        fresh_root = tmp / "skills"
        other = fresh_root / "other" / "SKILL.md"
        other.parent.mkdir(parents=True)
        other.write_text("keep me\n", encoding="utf-8")

        proc = run([sys.executable, str(INSTALLER), "--dest", str(fresh_root)])
        fresh = fresh_root / SKILL_NAME / "SKILL.md"
        fresh_ok = (
            proc.returncode == 0
            and fresh.is_file()
            and normalize_newlines(fresh.read_bytes()) == expected
        )
        check(
            "fresh install with --dest writes the DSH payload",
            fresh_ok,
            f"exit={proc.returncode}; {output(proc)[:240]}",
        )
        check(
            "installer preserves unrelated skills",
            other.is_file() and other.read_text(encoding="utf-8") == "keep me\n",
        )

        proc = run([sys.executable, str(INSTALLER), "--dest", str(fresh_root)])
        check(
            "reinstall is idempotent and keeps unrelated skills",
            proc.returncode == 0
            and fresh.is_file()
            and normalize_newlines(fresh.read_bytes()) == expected
            and other.is_file()
            and other.read_text(encoding="utf-8") == "keep me\n",
            f"exit={proc.returncode}; {output(proc)[:240]}",
        )

        dry_root = tmp / "dry-skills"
        proc = run(
            [sys.executable, str(INSTALLER), "--dest", str(dry_root), "--dry-run"]
        )
        check(
            "--dry-run writes nothing",
            proc.returncode == 0 and not dry_root.exists(),
            f"exit={proc.returncode}; {output(proc)[:240]}",
        )

        project = tmp / "project"
        project.mkdir()
        proc = run([sys.executable, str(INSTALLER), "--project"], cwd=project)
        project_skill = project / ".dsh" / "skills" / SKILL_NAME / "SKILL.md"
        check(
            "--project installs under <cwd>/.dsh/skills",
            proc.returncode == 0
            and project_skill.is_file()
            and normalize_newlines(project_skill.read_bytes()) == expected,
            f"exit={proc.returncode}; {output(proc)[:240]}",
        )

        env_root = tmp / "env-skills"
        env = dict(os.environ)
        env["DSH_SKILLS_DIR"] = str(env_root)
        proc = run([sys.executable, str(INSTALLER)], env=env)
        check(
            "DSH_SKILLS_DIR is honored",
            proc.returncode == 0
            and (env_root / SKILL_NAME / "SKILL.md").is_file(),
            f"exit={proc.returncode}; {output(proc)[:240]}",
        )

        home_root = tmp / "dsh-home"
        env = dict(os.environ)
        env.pop("DSH_SKILLS_DIR", None)
        env["DSH_HOME"] = str(home_root)
        proc = run([sys.executable, str(INSTALLER)], env=env)
        check(
            "$DSH_HOME/skills is used when DSH_SKILLS_DIR is unset",
            proc.returncode == 0
            and (home_root / "skills" / SKILL_NAME / "SKILL.md").is_file(),
            f"exit={proc.returncode}; {output(proc)[:240]}",
        )

    print()
    if failures:
        print(f"{len(failures)} check(s) failed; {passed} passed.")
        return 1
    print(f"All {passed} checks passed.")
    print("Offline checks only; no DSH process, network or model call was exercised.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
