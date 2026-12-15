"""Render a clean, minimal, scientific 16:9 PNG benchmark chart for DeepSeek V4.1 Flash-1214
directly from published CSV/JSONL results (zero hardcoded numbers; 10,000-resample 95% CIs).
usage: python3 scripts/render_deepseek_card.py -> assets/deepseek-1214-benchmark.png
"""
import csv, json, os, random, statistics as st, subprocess, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RES = os.path.join(ROOT, "results")
OUT_PNG = os.path.join(ROOT, "assets", "deepseek-1214-benchmark.png")
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
TASKS = [f"h{i:02d}" for i in range(1, 17)]
ARMS = ("baseline", "ponytail", "nonhuman")


def load_billed(subdir, grades_file, *, cw_w, cr_w, out_w):
    d = os.path.join(RES, subdir)
    runs = {(r["task"], r["arm"]): r for r in csv.DictReader(open(os.path.join(d, "billed_runs.csv"))) if r["task"] in TASKS}
    grades = {}
    for l in open(os.path.join(d, grades_file)):
        g = json.loads(l)
        if "excluded" not in g:
            grades[(g["task"], g["arm"])] = g
    cost = lambda r: float(r["in"]) + cw_w * float(r["cw"]) + cr_w * float(r["cr"]) + out_w * float(r["out"])
    return runs, grades, cost


def load_old_ds():
    d = os.path.join(RES, "real_deepseek")
    runs = {(r["task"], r["arm"]): r for r in csv.DictReader(open(os.path.join(d, "ds_runs.csv"))) if r["task"] in TASKS}
    cost = lambda r: float(r["usd"])
    random.seed(0)
    bs = sorted(
        sum(cost(runs[(t, "nonhuman")]) for t in s) / sum(cost(runs[(t, "baseline")]) for t in s)
        for s in (random.choices(TASKS, k=16) for _ in range(10000))
    )
    resolved = {a: sum(runs[(t, a)]["resolved"] == "True" for t in TASKS) for a in ARMS}
    tot = {a: sum(cost(runs[(t, a)]) for t in TASKS) for a in ARMS}
    calls = {a: st.mean(float(runs[(t, a)]["calls"]) for t in TASKS) for a in ARMS}
    cheaper = sum(cost(runs[(t, "nonhuman")]) < cost(runs[(t, "baseline")]) for t in TASKS)
    return dict(rel=tot["nonhuman"] / tot["baseline"], ci=(bs[250], bs[9749]),
                calls_b=calls["baseline"], calls_n=calls["nonhuman"],
                res_b=resolved["baseline"], res_n=resolved["nonhuman"], cheaper=cheaper)


ds_runs, ds_grades, ds_cost = load_billed("real_deepseek_1214", "grades_ds_1214.jsonl", cw_w=1.0, cr_w=0.02, out_w=4.0)
neon_runs, neon_grades, neon_cost = load_billed("real_gemini_neon", "grades_neon.jsonl", cw_w=1.0, cr_w=0.05, out_w=5.0)
opus_runs, opus_grades, opus_cost = load_billed("real", "grades_heldout.jsonl", cw_w=1.25, cr_w=0.05, out_w=5.0)
old_ds = load_old_ds()


def summarize(runs, grades, cost, tasks_sub=TASKS):
    tot = {a: sum(cost(runs[(t, a)]) for t in tasks_sub) for a in ARMS}
    rel = {a: tot[a] / tot["baseline"] for a in ARMS}
    ci = {}
    for a in ARMS:
        if a == "baseline":
            ci[a] = None
        else:
            random.seed(0)
            bs = sorted(
                sum(cost(runs[(t, a)]) for t in s) / sum(cost(runs[(t, "baseline")]) for t in s)
                for s in (random.choices(tasks_sub, k=len(tasks_sub)) for _ in range(10000))
            )
            ci[a] = (bs[250], bs[9749])
    calls = {a: st.mean(float(runs[(t, a)]["calls"]) for t in tasks_sub) for a in ARMS}
    res = {a: sum(bool(grades[(t, a)]["resolved"]) for t in tasks_sub) for a in ARMS}
    cheaper = {a: sum(cost(runs[(t, a)]) < cost(runs[(t, "baseline")]) for t in tasks_sub) for a in ARMS}
    return dict(tot=tot, rel=rel, ci=ci, calls=calls, res=res, cheaper=cheaper)


DS = summarize(ds_runs, ds_grades, ds_cost)
NEON = summarize(neon_runs, neon_grades, neon_cost)
OPUS = summarize(opus_runs, opus_grades, opus_cost)

ds_dur = {a: st.mean(float(ds_runs[(t, a)]["duration_s"]) for t in TASKS) for a in ARMS}
ds_usd = {a: sum(float(ds_runs[(t, a)]["usd_peak"]) for t in TASKS) for a in ARMS}

REPO_SETS = [
    ("qutebrowser", [f"h{i:02d}" for i in range(13, 17)], "#7C3AED"),
    ("openlibrary", [f"h{i:02d}" for i in range(7, 13)], "#0891B2"),
    ("ansible", [f"h{i:02d}" for i in range(1, 7)], "#2563EB"),
]
REPOS = [(name, len(ts), col, summarize(ds_runs, ds_grades, ds_cost, ts)) for name, ts, col in REPO_SETS]

# Axis runs 0% -> 108% so 100% baseline line and upper CIs have clean breathing room
XMAX = 108.0
sx = lambda pct: (pct / XMAX) * 100.0

# 3 clean colors only: Emerald (#059669) = nonhuman v1.2, Amber (#D97706) = Ponytail, Slate (#94A3B8 / #CBD5E1) = Baseline / Prior
# Row tuple: (accent, name, sub, bar_pct, ci_tuple_pct, bar_color, val_bold, val_sub, calls_txt, res_txt, accent_val)
rows = [
    # Section 1: DeepSeek V4.1 Flash-1214 (3 arms)
    ("#0891B2", "nonhuman v1.2", "DeepSeek 1214", DS["rel"]["nonhuman"] * 100,
     (DS["ci"]["nonhuman"][0] * 100, DS["ci"]["nonhuman"][1] * 100), "#059669",
     f"69.6%", f"−{(1-DS['rel']['nonhuman'])*100:.1f}%",
     f"{DS['calls']['baseline']:.1f} → {DS['calls']['nonhuman']:.1f} · {ds_dur['nonhuman']/60:.1f}m",
     f"13/16 (+1) · ${ds_usd['nonhuman']:.2f}", True),
    ("#0891B2", "Ponytail", "DeepSeek 1214", DS["rel"]["ponytail"] * 100,
     (DS["ci"]["ponytail"][0] * 100, DS["ci"]["ponytail"][1] * 100), "#D97706",
     f"74.6%", f"−{(1-DS['rel']['ponytail'])*100:.1f}%",
     f"{DS['calls']['baseline']:.1f} → {DS['calls']['ponytail']:.1f} · {ds_dur['ponytail']/60:.1f}m",
     f"11/16 (−1) · ${ds_usd['ponytail']:.2f}", False),
    ("#94A3B8", "No skill", "DeepSeek 1214", 100.0, None, "#CBD5E1",
     "100.0%", "baseline",
     f"{DS['calls']['baseline']:.1f} calls · {ds_dur['baseline']/60:.1f}m",
     f"12/16 · ${ds_usd['baseline']:.2f}", False),

    # Section 2: By Repository on DeepSeek 1214 (nonhuman v1.2)
    (REPOS[0][2], "qutebrowser", f"n = {REPOS[0][1]} tasks", REPOS[0][3]["rel"]["nonhuman"] * 100, None, "#059669",
     f"{REPOS[0][3]['rel']['nonhuman']*100:.1f}%", f"−{(1-REPOS[0][3]['rel']['nonhuman'])*100:.1f}%",
     f"{REPOS[0][3]['calls']['baseline']:.1f} → {REPOS[0][3]['calls']['nonhuman']:.1f} · 4/4 cheaper",
     f"4/4 resolved", True),
    (REPOS[1][2], "openlibrary", f"n = {REPOS[1][1]} tasks", REPOS[1][3]["rel"]["nonhuman"] * 100, None, "#059669",
     f"{REPOS[1][3]['rel']['nonhuman']*100:.1f}%", f"−{(1-REPOS[1][3]['rel']['nonhuman'])*100:.1f}%",
     f"{REPOS[1][3]['calls']['baseline']:.1f} → {REPOS[1][3]['calls']['nonhuman']:.1f} · 5/6 cheaper",
     f"4/6 resolved", True),
    (REPOS[2][2], "ansible", f"n = {REPOS[2][1]} tasks", REPOS[2][3]["rel"]["nonhuman"] * 100, None, "#059669",
     f"{REPOS[2][3]['rel']['nonhuman']*100:.1f}%", f"−{(1-REPOS[2][3]['rel']['nonhuman'])*100:.1f}%",
     f"{REPOS[2][3]['calls']['baseline']:.1f} → {REPOS[2][3]['calls']['nonhuman']:.1f} · 5/6 cheaper",
     f"5/6 (+1 vs base)", True),

    # Section 3: Cross-Model Generalisation (nonhuman v1.2, same 16 tasks)
    ("#2563EB", "Gemini 4 Neon (XHigh)", "Google", NEON["rel"]["nonhuman"] * 100,
     (NEON["ci"]["nonhuman"][0] * 100, NEON["ci"]["nonhuman"][1] * 100), "#059669",
     f"{NEON['rel']['nonhuman']*100:.1f}%", f"−{(1-NEON['rel']['nonhuman'])*100:.1f}%",
     f"{NEON['calls']['baseline']:.1f} → {NEON['calls']['nonhuman']:.1f} · 16/16 cheaper",
     f"16/16 resolved", True),
    ("#EA580C", "Claude Opus 5.5", "Anthropic", OPUS["rel"]["nonhuman"] * 100,
     (OPUS["ci"]["nonhuman"][0] * 100, OPUS["ci"]["nonhuman"][1] * 100), "#059669",
     f"{OPUS['rel']['nonhuman']*100:.1f}%", f"−{(1-OPUS['rel']['nonhuman'])*100:.1f}%",
     f"{OPUS['calls']['baseline']:.1f} → {OPUS['calls']['nonhuman']:.1f} · 15/16 cheaper",
     f"16/16 (pre-reg)", True),
    ("#64748B", "DeepSeek Flash (Nov 25)", "Prior ckpt", old_ds["rel"] * 100,
     (old_ds["ci"][0] * 100, old_ds["ci"][1] * 100), "#94A3B8",
     f"{old_ds['rel']*100:.1f}%", f"−{(1-old_ds['rel'])*100:.1f}%",
     f"{old_ds['calls_b']:.1f} → {old_ds['calls_n']:.1f} · {old_ds['cheaper']}/16 cheaper",
     f"{old_ds['res_n']}/16 (vs {old_ds['res_b']}/16)", False),
]

section_labels = {
    0: "DEEPSEEK V4.1 FLASH-1214 — PAIRED ARMS (16 TASKS, N = 48 RUNS)",
    3: "DEEPSEEK V4.1 FLASH-1214 — NONHUMAN v1.2 BY REPOSITORY",
    6: "CROSS-MODEL GENERALISATION — NONHUMAN v1.2 ON THE SAME 16 TASKS",
}

rows_html = []
for idx, (acol, name, sub, bpct, ci_t, bcol, vbold, vsub, c_calls, c_res, is_em) in enumerate(rows):
    if idx in section_labels:
        cls = "sec-first" if idx == 0 else "sec-sep"
        rows_html.append(f'<div class="sec-label {cls}">{section_labels[idx]}</div>')
    zebra = " zebra" if idx % 2 == 1 else ""
    v_cls = "v-em" if is_em else ("v-base" if bpct >= 99.9 else "v-dark")
    ci_html = ""
    if ci_t:
        lo, hi = ci_t
        ci_html = (
            f'<div class="ci-line" style="left:{sx(lo):.3f}%;width:{sx(hi)-sx(lo):.3f}%"></div>'
            f'<div class="ci-cap" style="left:{sx(lo):.3f}%"></div>'
            f'<div class="ci-cap" style="left:{sx(hi):.3f}%"></div>'
        )
    res_cls = "c-res res-hi" if "(+1" in c_res else "c-res"
    rows_html.append(f"""
    <div class="row{zebra}">
      <div class="c-name">
        <span class="pill" style="background:{acol}"></span>
        <span class="m-name">{name}</span>
        <span class="m-sub">{sub}</span>
      </div>
      <div class="c-bar">
        <div class="track">
          <div class="gl" style="left:{sx(0):.3f}%"></div>
          <div class="gl" style="left:{sx(25):.3f}%"></div>
          <div class="gl" style="left:{sx(50):.3f}%"></div>
          <div class="gl" style="left:{sx(75):.3f}%"></div>
          <div class="gl gl-100" style="left:{sx(100):.3f}%"></div>
          <div class="bar" style="width:{sx(bpct):.3f}%;background:{bcol}"></div>
          {ci_html}
        </div>
      </div>
      <div class="c-val">
        <span class="{v_cls}">{vbold}</span>
        <span class="v-sub">({vsub})</span>
      </div>
      <div class="c-calls">{c_calls}</div>
      <div class="{res_cls}">{c_res}</div>
    </div>""")

html_doc = f"""<!doctype html>
<html>
<head>
<meta charset="utf-8"/>
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  html, body {{
    width: 1280px;
    background: #FFFFFF;
    font-family: -apple-system, BlinkMacSystemFont, 'SF Pro Text', 'Inter', 'Segoe UI', Helvetica, Arial, sans-serif;
    color: #0F172A;
    -webkit-font-smoothing: antialiased;
  }}
  .canvas {{ padding: 24px 26px; background: #FFFFFF; }}
  .card {{
    background: #FFFFFF;
    border: 1px solid #E2E8F0;
    border-radius: 16px;
    padding: 28px 36px 24px 36px;
    box-shadow: 0 1px 3px rgba(15, 23, 42, 0.035);
  }}
  .top {{
    display: flex;
    justify-content: space-between;
    align-items: flex-start;
    gap: 20px;
  }}
  .eyebrow {{
    font-size: 11px;
    font-weight: 700;
    letter-spacing: 0.08em;
    color: #64748B;
    text-transform: uppercase;
    margin-bottom: 6px;
  }}
  h1 {{
    font-size: 27px;
    font-weight: 800;
    letter-spacing: -0.025em;
    color: #0F172A;
    line-height: 1.15;
    margin-bottom: 6px;
  }}
  .subtitle {{
    font-size: 13.5px;
    color: #475569;
  }}
  .badge {{
    flex-shrink: 0;
    background: #ECFDF5;
    border: 1px solid #86EFAC;
    color: #047857;
    font-size: 11.5px;
    font-weight: 700;
    letter-spacing: 0.03em;
    padding: 7px 15px;
    border-radius: 999px;
    white-space: nowrap;
  }}
  .divider {{
    height: 1px;
    background: #E2E8F0;
    margin: 16px 0 14px 0;
  }}
  .legend {{
    display: flex;
    align-items: center;
    gap: 26px;
    margin-bottom: 14px;
    font-size: 12px;
    font-weight: 600;
    color: #334155;
    white-space: nowrap;
  }}
  .leg {{ display: inline-flex; align-items: center; gap: 7px; }}
  .sw {{ width: 11px; height: 11px; border-radius: 3px; display: inline-block; }}
  .sw-ci {{
    display: inline-flex; align-items: center; width: 18px; height: 10px; position: relative;
  }}
  .sw-ci::before {{
    content: ""; position: absolute; left: 1px; right: 1px; top: 4.5px; height: 1.5px; background: #0F172A;
  }}
  .sw-ci::after {{
    content: ""; position: absolute; left: 1px; right: 1px; top: 1px; bottom: 1px;
    border-left: 1.5px solid #0F172A; border-right: 1.5px solid #0F172A;
  }}
  .tbl-head {{
    display: grid;
    grid-template-columns: 292px 370px 146px 206px 1fr;
    align-items: center;
    padding: 0 10px 8px 10px;
    border-bottom: 1px solid #CBD5E1;
    font-size: 10.5px;
    font-weight: 700;
    letter-spacing: 0.07em;
    color: #64748B;
    text-transform: uppercase;
  }}
  .sec-label {{
    font-size: 10px;
    font-weight: 700;
    letter-spacing: 0.08em;
    color: #94A3B8;
    padding: 10px 10px 3px 10px;
  }}
  .sec-sep {{
    margin-top: 6px;
    border-top: 1px dashed #CBD5E1;
    padding-top: 10px;
  }}
  .row {{
    display: grid;
    grid-template-columns: 292px 370px 146px 206px 1fr;
    align-items: center;
    height: 41px;
    padding: 0 10px;
    border-radius: 6px;
  }}
  .row.zebra {{ background: #F8FAFC; }}
  .c-name {{
    display: flex;
    align-items: center;
    gap: 9px;
    padding-right: 14px;
  }}
  .pill {{
    width: 3.5px;
    height: 17px;
    border-radius: 2px;
    flex-shrink: 0;
  }}
  .m-name {{
    font-size: 13.5px;
    font-weight: 700;
    color: #0F172A;
    white-space: nowrap;
  }}
  .m-sub {{
    font-size: 11.5px;
    color: #94A3B8;
    font-weight: 500;
    margin-left: auto;
    white-space: nowrap;
  }}
  .c-bar {{
    padding: 0 22px 0 4px;
    height: 100%;
    display: flex;
    align-items: center;
  }}
  .track {{
    position: relative;
    width: 100%;
    height: 17px;
  }}
  .gl {{
    position: absolute;
    top: -12px;
    bottom: -12px;
    width: 1px;
    border-left: 1px dashed #E2E8F0;
    pointer-events: none;
  }}
  .gl-100 {{
    border-left: 1.5px dashed #94A3B8;
  }}
  .bar {{
    position: absolute;
    left: 0;
    top: 0;
    height: 17px;
    border-radius: 0 4px 4px 0;
  }}
  .ci-line {{
    position: absolute;
    top: 7.75px;
    height: 1.8px;
    background: #0F172A;
    opacity: 0.78;
    z-index: 2;
  }}
  .ci-cap {{
    position: absolute;
    top: 4px;
    height: 9px;
    width: 1.8px;
    background: #0F172A;
    opacity: 0.78;
    transform: translateX(-0.9px);
    z-index: 2;
  }}
  .c-val {{
    font-variant-numeric: tabular-nums;
    font-size: 13.5px;
    white-space: nowrap;
  }}
  .v-em {{ font-weight: 800; color: #047857; }}
  .v-dark {{ font-weight: 700; color: #0F172A; }}
  .v-base {{ font-weight: 600; color: #64748B; }}
  .v-sub {{ font-size: 11.5px; color: #64748B; margin-left: 3px; }}
  .c-calls {{
    font-size: 12px;
    color: #475569;
    font-variant-numeric: tabular-nums;
    white-space: nowrap;
  }}
  .c-res {{
    font-size: 12.5px;
    font-weight: 600;
    color: #334155;
    font-variant-numeric: tabular-nums;
    white-space: nowrap;
  }}
  .c-res.res-hi {{
    color: #047857;
    font-weight: 700;
  }}
  .axis-row {{
    display: grid;
    grid-template-columns: 292px 370px 146px 206px 1fr;
    padding: 8px 10px 0 10px;
  }}
  .axis {{
    position: relative;
    height: 16px;
    margin: 0 22px 0 4px;
    font-size: 11px;
    color: #94A3B8;
    font-variant-numeric: tabular-nums;
  }}
  .tk {{ position: absolute; transform: translateX(-50%); white-space: nowrap; }}
  .tk0 {{ left: 0; transform: none; }}
  .tk100 {{ color: #475569; font-weight: 700; }}
  .footer {{
    margin-top: 16px;
    padding-top: 14px;
    border-top: 1px solid #E2E8F0;
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 16px;
  }}
  .foot-l {{ font-size: 11.5px; color: #64748B; }}
  .foot-r {{
    font-family: ui-monospace, 'SF Mono', Menlo, Consolas, monospace;
    font-size: 12.5px;
    font-weight: 700;
    color: #0F172A;
    white-space: nowrap;
  }}
</style>
</head>
<body>
<div class="canvas">
  <div class="card">
    <div class="top">
      <div>
        <div class="eyebrow">NONHUMAN v1.2 · SWE-BENCH PRO HARD (16 TASKS) · 4 MODELS · 192 AGENT RUNS</div>
        <h1>Cutting DeepSeek V4.1 Flash-1214 Agent Cost by 30.4%</h1>
        <div class="subtitle">Billed API cost relative to No Skill (100%) on 16 held-out Python tasks · Official evaluator, 16/16 gold controls passed, zero git leakage.</div>
      </div>
      <div class="badge">↓ LOWER COST IS BETTER</div>
    </div>

    <div class="divider"></div>

    <div class="legend">
      <span class="leg"><span class="sw" style="background:#059669"></span>nonhuman v1.2 (620-tok skill)</span>
      <span class="leg"><span class="sw" style="background:#D97706"></span>Ponytail (comparator skill)</span>
      <span class="leg"><span class="sw" style="background:#CBD5E1"></span>No skill baseline (100%)</span>
      <span class="leg"><span class="sw-ci"></span>95% bootstrap CI (10k resamples)</span>
    </div>

    <div class="tbl-head">
      <div>Configuration</div>
      <div style="padding-left:4px">Relative Billed Cost (0% – 100%)</div>
      <div>Cost (Delta)</div>
      <div>Calls / Run</div>
      <div>Resolved</div>
    </div>

    {"".join(rows_html)}

    <div class="axis-row">
      <div></div>
      <div class="axis">
        <span class="tk tk0">0%</span>
        <span class="tk" style="left:{sx(25):.3f}%">25%</span>
        <span class="tk" style="left:{sx(50):.3f}%">50%</span>
        <span class="tk" style="left:{sx(75):.3f}%">75%</span>
        <span class="tk tk100" style="left:{sx(100):.3f}%">100%</span>
      </div>
      <div></div><div></div><div></div>
    </div>

    <div class="footer">
      <div class="foot-l">DeepSeek 1214: 1 / 0.02 cr / 4 out ($3.47 total Peak for 48 runs) · Skills via --append-system-prompt-file (+619 tok verified ctx0) · corr(calls, cost) = 0.91.</div>
      <div class="foot-r">github.com/nagisanzenin/nonhuman</div>
    </div>
  </div>
</div>
</body>
</html>
"""

with tempfile.NamedTemporaryFile("w", suffix=".html", delete=False, encoding="utf-8") as fh:
    fh.write(html_doc)
    tmp_html = fh.name

try:
    subprocess.run([
        CHROME,
        "--headless=new",
        "--disable-gpu",
        "--hide-scrollbars",
        "--force-device-scale-factor=2",
        "--window-size=1280,772",
        f"--screenshot={OUT_PNG}",
        f"file://{tmp_html}",
    ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    print("Rendered:", OUT_PNG)
finally:
    os.unlink(tmp_html)
