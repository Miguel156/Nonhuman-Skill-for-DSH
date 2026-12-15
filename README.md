<div align="center">

<img alt="nonhuman — Agent-first coding mode" src="assets/banner-dark-v2.jpg" width="100%">

**Agent-first coding mode, packaged as a native skill for DeepSeek Harness (DSH).**

[![DeepSeek Harness](https://img.shields.io/badge/DeepSeek_Harness-skill-C8FF2E?style=flat-square&labelColor=111114)](#use-in-dsh)
[![License: MIT](https://img.shields.io/badge/License-MIT-27272A?style=flat-square&labelColor=111114)](LICENSE)

[English](README.md) | [Português (Brasil)](README.pt-BR.md) | [Upstream README](README-upstream.md)

</div>

---

This community fork adapts [`nagisanzenin/nonhuman`](https://github.com/nagisanzenin/nonhuman) **v1.2.0** for **DeepSeek Harness (DSH)**. It installs the skill as `<dsh-skills-dir>/nonhuman/SKILL.md`, ready for `/nonhuman` or automatic model invocation.

> [!NOTE]
> The upstream canonical skill is kept untouched. The DSH copy changes only the `Small tool output` rule so it gives a working output cap on both POSIX shells and Windows PowerShell. The benchmark results below are upstream measurements of the canonical skill, not a new DSH benchmark.

## Install

Requirements: **Python 3** (standard library only; 3.10+ recommended) and **Git** (or download the ZIP and run the installer from the extracted folder).

### Windows (PowerShell)

```powershell
git clone https://github.com/Miguel156/Nonhuman-Skill-for-DSH.git
cd nonhuman
python dsh\install.py
```

### macOS / Linux

```bash
git clone https://github.com/Miguel156/Nonhuman-Skill-for-DSH.git
cd nonhuman
python3 dsh/install.py
```

The default destination is `$DSH_SKILLS_DIR`, then `<DSH_HOME>/skills`, then `~/.dsh/skills` (`%USERPROFILE%\.dsh\skills` on Windows). The installer replaces only `<destination>/nonhuman`; unrelated skills are preserved.

```text
--project          install into <current-directory>/.dsh/skills (run from the project root)
--dest <dir>       explicit destination skills directory
--dry-run          show the plan without writing files
```

## Use in DSH

Start a new DSH conversation or continue an existing one and invoke the skill explicitly:

```text
/nonhuman
```

DSH also lists `nonhuman` as a model-invocable skill. Because its description covers implementation, bug-fix and refactor work, the model may load it automatically for those tasks. The skill is installed globally in the user skill root, so it is available to every conversation. DSH watches skill roots and refreshes its catalog without a restart.

Local verification: on Windows with DSH Desktop NEXT (DSH 0.3.0-rc.2, Python 3.14), installing the skill made `nonhuman` appear in the DSH catalog without restarting the app.

## Verify

```powershell
python dsh\verify.py
```

```bash
python3 dsh/verify.py
```

Use `--dest <dir>` or `--project` to verify an installation made with the matching installer option.

The verifier runs **19 offline checks** and never modifies the installed skill:

- directory-bundle layout, frontmatter `name`/`description`, and enabled model/user invocation;
- presence of the four core rule sections and the PowerShell-safe output guidance;
- upstream v1.2.0 canonical hash, synchronized DSH payload, and the claim that only the documented output rule differs;
- fresh `--dest` install, reinstall idempotency, preservation of unrelated skills, `--dry-run`, `--project`, `DSH_SKILLS_DIR` and `DSH_HOME` fallback, all in temporary directories.

It makes no network requests and no model calls. CI runs the same checks on Ubuntu and Windows with Python 3.12 in [`.github/workflows/validate-dsh.yml`](.github/workflows/validate-dsh.yml).

## What the DSH adapter adds

| Path | Purpose |
|---|---|
| [`dsh/sync_skill.py`](dsh/sync_skill.py) | Pins upstream v1.2.0 and generates the DSH payload; `--check` verifies it is in sync |
| [`dsh/skills/nonhuman/SKILL.md`](dsh/skills/nonhuman/SKILL.md) | Generated DSH skill payload (do not edit by hand) |
| [`dsh/install.py`](dsh/install.py) | Installs the skill into the DSH filesystem skill layout |
| [`dsh/verify.py`](dsh/verify.py) | Runs the 19 offline verification checks |
| [`.github/workflows/validate-dsh.yml`](.github/workflows/validate-dsh.yml) | CI for the adapter on Ubuntu and Windows |
| [`README.pt-BR.md`](README.pt-BR.md) | Portuguese guide |
| [`README-upstream.md`](README-upstream.md) | Original upstream README, preserved |

Only one sentence is adapted. Upstream says:

> Use quiet flags (`-q`), `| tail -n 30`, `| head`, grep for failures; never dump whole files, trees or logs, and never cut off the failing line.

The DSH payload says:

> Use quiet flags (`-q`), grep for failures, and bounded output (`| tail -n 30`/`| head` on POSIX; `Select-Object -First 30`/`-Last 30` in PowerShell); never dump whole files, trees or logs, and never cut off the failing line.

Everything else in the DSH payload is byte-identical to the upstream skill after replacing that rule back. The upstream `skills/nonhuman/SKILL.md`, `.claude-plugin/`, `.codex-plugin/`, `plugin.json`, `rules/`, benchmarks, and other agent integrations remain in place and unchanged.

### Integrity hashes

| File | SHA-256 (LF-normalized) |
|---|---|
| Upstream canonical `skills/nonhuman/SKILL.md` (v1.2.0) | `b9cc1de7af4a9443f839134748f564b4df16a676afb1640115b7b654f9b843da` |
| Generated DSH payload `dsh/skills/nonhuman/SKILL.md` | `e3565e0ddb8275139cb062172d97bfccb8b40ef2cc103bdd2491c212a0205635` |

The installer writes the installed `SKILL.md` with LF line endings, so its SHA-256 matches the table on every platform. Git on Windows may still check the repository files out with CRLF; the hashes above are for LF-normalized bytes.

## Upstream benchmark evidence

The upstream project reports lower billed cost per correct, secure result on held-out SWE-Bench Pro tasks:

| Upstream run | Billed cost | Model calls / run | Resolved |
|---|---:|---:|---:|
| Claude Opus 5.5 (Claude Code) | `0.82×` (`−18%`) | 11.2 vs 13.7 | 16/16 vs 16/16 |
| Gemini 4 Neon XHigh (Antigravity CLI) | `0.77×` (`−23%`) | 20.6 vs 28.2 | 16/16 vs 16/16 |
| DeepSeek V4.1 Flash-1214 (Claude Code) | `0.70×` (`−30%`) | 24.7 vs 32.6 | 13/16 vs 12/16 |

These are the upstream project's measurements of the **canonical v1.2.0 skill**, not results measured in DSH. Full tables, methodology, limits, raw data and the community leaderboard are in [`README-upstream.md`](README-upstream.md#benchmarks), [`results/`](results/), and [`CONTRIBUTING.md`](CONTRIBUTING.md). A paired, honestly reported DSH benchmark (same model and settings, with and without the skill) is welcome as a community contribution.

Reproduce the upstream checks with the standard library:

```bash
python3 scripts/verify.py
python3 scripts/verify.py \
  --runs results/real_deepseek_1214/billed_runs.csv \
  --grades results/real_deepseek_1214/grades_ds_1214.jsonl \
  --cache-write 1.0 --cache-read 0.02 --output-weight 4.0
```

## Updating from upstream

```bash
git remote add upstream https://github.com/nagisanzenin/nonhuman.git   # once, if missing
git fetch upstream
git merge upstream/main
python dsh/sync_skill.py --check
```

`dsh/sync_skill.py` intentionally fails if `skills/nonhuman/SKILL.md` changes, because its hash is pinned to upstream v1.2.0. After review, update `UPSTREAM_VERSION`, `UPSTREAM_SHA256`, and the adaptation if needed; regenerate with `python dsh/sync_skill.py`; update the hashes and benchmark text in the READMEs; then run `python dsh/verify.py` again.

## License and credits

MIT License, original `nonhuman` by Quan Duong ([`nagisanzenin/nonhuman`](https://github.com/nagisanzenin/nonhuman)). See [`LICENSE`](LICENSE). The DSH adapter files are distributed under the same MIT license.
