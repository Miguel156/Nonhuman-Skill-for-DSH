# DeepSeek V4.1 Flash-1214 on the 16 held-out SWE-Bench Pro tasks

Fourth benchmark run (`deepseek-flash`, serving **`DeepSeek-V4.1-Flash-1214`** released 2026-12-14), same 16 held-out Python tasks (`h01`–`h16`), same `nonhuman` v1.2.0 skill text (`rules/AGENTS.md`, `sha256: 0d1915ea919dde5c…`), same Ponytail comparator, same official SWE-Bench Pro evaluator. Not pre-registered; this is a generalisation check on the updated December 2026 DeepSeek Flash checkpoint with native parallel tool calling.

**Official DeepSeek list prices (`deepseek-flash`):**
- **Peak** (01:00–04:00 & 06:00–10:00 UTC, Mon–Fri): `$0.30` / 1M cache-miss input (`1×`), `$0.006` / 1M cache-hit input (`0.02×`, 98% off), `$1.20` / 1M output including thinking (`4×`).
- **Off-Peak** (all other hours): `$0.15 / $0.003 / $0.60` per 1M (exact 50% discount; identical relative weight vector `1 / 0.02 cr / 4 out`).

## 1. Real repositories (`h01`–`h16`, SWE-Bench Pro)

| 16 tasks, `deepseek-flash` (`1214`), n=1 per arm | no skill | Ponytail | **nonhuman v1.2** |
|---|---:|---:|---:|
| billed cost at DeepSeek list prices (`1 / 0.02 cr / 4 out`, 95% CI) | `1.000×` | `0.746×` (`0.605–0.854`) | **`0.696×` (`0.572–0.812`)** |
| billed cost at Opus/Neon weights (`1 / 0.05 cr / 5 out`, 95% CI) | `1.000×` | `0.740×` (`0.577–0.854`) | **`0.684×` (`0.547–0.815`)** |
| implied API spend across 16 tasks (Peak / Off-Peak) | `$1.422` / `$0.711` | `$1.061` / `$0.530` | **`$0.990` / `$0.495`** |
| model calls per run | `32.6` | `27.2` (`−16.6%`) | **`24.7` (`−24.2%`)** |
| total tool calls across 16 tasks | `704` | `584` (`−17.0%`) | **`513` (`−27.1%`)** |
| thinking tokens per run | `37.4k` | `25.4k` (`−32.1%`) | **`25.6k` (`−31.6%`)** |
| visible output tokens per run | `15.4k` | `12.8k` (`−16.9%`) | **`11.3k` (`−26.6%`)** |
| wall time per run | `467s` (`7.8m`) | `317s` (`5.3m`, `−32.1%`) | **`289s` (`4.8m`, `−38.1%`)** |
| resolved (hidden `FAIL_TO_PASS` + `PASS_TO_PASS`) | `12/16` | `11/16` | **`13/16`** |
| discordant pairs vs no skill | — | `W0 / L1` (`h14`) | **`W1 / L0` (`h01`)** |
| cheaper than no skill on | — | `13/16` | **`14/16`** |

- **Head-to-head `nonhuman` vs Ponytail:** **`0.933×` (`0.832–1.066`)**, cheaper on **`10/16`** tasks, fewer calls (`24.7` vs `27.2`), faster (`289s` vs `317s`), and **`+2` more tasks resolved (`13/16` vs `11/16`)**.
- **By repository:** `ansible/ansible` (`n=6`) Ponytail `0.731×` / **nonhuman `0.750×`** (`5/6` cheaper; resolved `5/6` vs `4/6` base / `4/6` pt); `internetarchive/openlibrary` (`n=6`) Ponytail `0.833×` / **nonhuman `0.668×`** (`5/6` cheaper; `4/6` all arms); `qutebrowser/qutebrowser` (`n=4`) Ponytail `0.565×` / **nonhuman `0.583×`** (**`4/4` cheaper**; resolved `4/4` vs `4/4` base / `3/4` pt).
- **Gold control:** resolved on **`16/16`** tasks. All 48 runs completed cleanly (`rc=0`, `subtype == "success"`, `is_error == False`, `0` turn-cap/timeout hits).
- **Total settled API spend (Peak hours):** `$3.470` prepaid balance drop (`$16.38 → $12.91`), matching exact token-level peak accounting (`$3.472`) to `$0.002`.
- **Where the bill goes on DeepSeek V4.1 Flash-1214 (no-skill mean: `296.2k` base-input units = `$0.089`/run Peak):** `output + thinking` is `71.2%` (`50.4%` thinking, `20.8%` visible), context growth `25.8%`, prefix re-reads `3.0%`. Across all 48 runs, `corr(N, C) = 0.91` (`≈ 11.8k` units / extra call, `4.9%` of mean). `nonhuman` cuts calls by `−24.2%`, thinking by `−31.6%`, visible output by `−26.6%`, and wall time by `−38.1%`.
- **Vs the earlier Nov 25 DeepSeek V4.1 Flash run ([`../real_deepseek/RESULT.md`](../real_deepseek/RESULT.md)):** the `1214` checkpoint cut baseline calls from `52.7 → 32.6` (`−38%`) via native parallel tool calling (`1.40` tools/call vs `1.17`). With clean system-prompt skill injection, `nonhuman` improved from `0.843×` (`12/16` vs `14/16`, `W0/L2`) to **`0.696×` (`13/16` vs `12/16`, `W1/L0`)**. On `h10`, all three arms failed the same hidden tests (`6/7` f2p) rather than a skill-specific regression.
- **Verify independently from the published CSV/JSONL:**
  ```bash
  python3 scripts/verify.py \
    --runs results/real_deepseek_1214/billed_runs.csv \
    --grades results/real_deepseek_1214/grades_ds_1214.jsonl \
    --cache-write 1.0 --cache-read 0.02 --output-weight 4.0 --tasks
  ```

### Per-task breakdown (`h01`–`h16`, DeepSeek list weights `1 / 0.02 cr / 4 out`)

| task | repo | no skill (`k` · calls) | Ponytail (`k` · calls · ratio) | **nonhuman** (`k` · calls · ratio) | `ctx0` (`base` · `+pt / +nh`) | resolved (`base / pt / nh / gold`) |
|---|---|---:|---:|---:|---:|---|
| h01 | ansible | 837 · 70 | 761 · 68 · 0.909× | **673 · 41 · 0.804×** | 9,386 (+707/+622) | no / no / **yes** / yes |
| h02 | ansible | 415 · 63 | **170 · 32 · 0.410×** | 188 · 34 · 0.452× | 5,809 (+700/+617) | yes / yes / yes / yes |
| h03 | ansible | 98 · 15 | 69 · 11 · 0.703× | **62 · 9 · 0.632×** | 4,045 (+708/+620) | yes / yes / yes / yes |
| h04 | ansible | 587 · 44 | **490 · 43 · 0.835×** | 606 · 53 · 1.032× | 5,886 (+709/+623) | yes / yes / yes / yes |
| h05 | ansible | 305 · 30 | **132 · 22 · 0.434×** | 158 · 21 · 0.518× | 4,477 (+700/+619) | no / no / no / yes |
| h06 | ansible | 60 · 11 | 63 · 16 · 1.040× | **41 · 10 · 0.688×** | 4,701 (+702/+616) | yes / yes / yes / yes |
| h07 | openlibrary | **150 · 28** | 151 · 23 · 1.004× | 160 · 27 · 1.062× | 4,339 (+702/+619) | yes / yes / yes / yes |
| h08 | openlibrary | 372 · 26 | 352 · 27 · 0.946× | **291 · 23 · 0.783×** | 5,622 (+703/+619) | yes / yes / yes / yes |
| h09 | openlibrary | 348 · 37 | 219 · 32 · 0.630× | **145 · 25 · 0.415×** | 4,309 (+704/+623) | yes / yes / yes / yes |
| h10 | openlibrary | 55 · 14 | 44 · 14 · 0.799× | **39 · 11 · 0.704×** | 4,357 (+706/+619) | no / no / no / yes |
| h11 | openlibrary | 193 · 21 | 126 · 18 · 0.653× | **101 · 18 · 0.521×** | 4,154 (+700/+619) | yes / yes / yes / yes |
| h12 | openlibrary | 657 · 57 | 588 · 60 · 0.895× | **451 · 45 · 0.687×** | 5,957 (+700/+617) | no / no / no / yes |
| h13 | qutebrowser | 327 · 48 | **112 · 13 · 0.343×** | 145 · 17 · 0.444× | 5,322 (+696/+618) | yes / yes / yes / yes |
| h14 | qutebrowser | 99 · 15 | **38 · 8 · 0.381×** | 62 · 11 · 0.628× | 4,070 (+706/+625) | yes / no / yes / yes |
| h15 | qutebrowser | 177 · 27 | 159 · 28 · 0.896× | **131 · 35 · 0.739×** | 4,884 (+702/+618) | yes / yes / yes / yes |
| h16 | qutebrowser | 57 · 15 | 65 · 20 · 1.138× | **47 · 15 · 0.823×** | 4,908 (+701/+617) | yes / yes / yes / yes |

## 2. Harness, Discarded Attempt, and Sensitivity Check

- **Harness:** Headless Claude Code `2.1.261` in `--bare` mode, fresh `CLAUDE_CONFIG_DIR`, pointed at `https://api.deepseek.com/anthropic` (`model: deepseek-flash`, verified live via `GET /models` as `DeepSeek-V4.1-Flash` badge `1214`, default `effort: high`). Sandboxed Bash (`--allowedTools "Bash($D/x:*)" "Bash($D/x *)"`, `WebFetch`/`WebSearch` denied), `--network none` `linux/amd64` Docker containers, max 120 turns, 2700s timeout, 12 runs in parallel (`-P 12`).
- **Git history purge:** Before every run, `/tests` and `/workspace` were removed, all git refs were deleted (`git for-each-ref | wc -l == 0`), and unreachable objects were pruned (`git gc --prune=now`).
- **Clean system-prompt injection (`--append-system-prompt-file`):** User `PROMPT.md` was stripped of any rule-file instructions and verified **100% byte-identical (`6,067` bytes)** across `baseline`, `ponytail`, and `nonhuman` on all 16 tasks. Skill bodies (without YAML frontmatter) were passed via `--append-system-prompt-file`, verified by Turn-1 `ctx0` delta on **16/16** tasks (`ponytail`: mean `+702.9` tok, range `+696..+709`; `nonhuman`: mean `+619.4` tok, range `+616..+625`).
- **Independent raw-stream audit:** `0` non-zero exits, `0` API/turn-cap errors, `0` subagent invocations, `0` `PROMPT.md` mismatches, `0` host file reads, `16/16` passing gold controls. Bash parser denials were balanced across arms (`43 / 42 / 40`).
- **Discarded attempt (`r12`, full disclosure):** An initial 48-run attempt (`$4.06` Peak spend) reused the older Nov 25 `PROMPT.md` file-read harness, which simultaneously told the agent `"Do not use your file tools on the host"` and `"Before anything else, read .../RULES.md"`. Because `1214` followed the host-tool prohibition more strictly than the Nov 25 checkpoint, **`20/32` (`62.5%`) rule-arm runs** tried running `cat /Users/.../RULES.md` inside the container (`No such file or directory`), with **`14/32` (`7/16 nonhuman`, `7/16 ponytail`) never loading the skill at all** (inflating the missed `nonhuman` subset to `1.317×`, `0/7` cheaper). Following the same anti-contamination protocol as the Nov 25 discarded attempt, `r12` was discarded and replaced by the clean `--append-system-prompt-file` run (`r13`) reported above.
- **Baseline sensitivity check (`r12` vs `r13` baseline):** Because `r12`'s `baseline` arm had no rule-file interference (`$1.217` Peak, `30.5` calls, `14/16` resolved) while `r13`'s `baseline` cost `$1.422` (`32.6` calls, `12/16` resolved), we cross-checked `r13 nonhuman` (`$0.990`, `24.7` calls, `13/16` resolved) against both:
  - vs paired `r13 baseline` (`$1.422`): **`0.696×`** (`−30.4%`)
  - vs pooled 2-run clean baseline mean (`$1.320`, `31.6` calls, `13/16` avg resolved): **`0.750×`** (`−25.0%`)
  - vs the cheaper `r12 baseline` alone (`$1.217`): **`0.813×`** (`−18.7%`)
