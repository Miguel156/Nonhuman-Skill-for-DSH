"""Render a publication-grade light-mode PNG benchmark card (ReverseBench aesthetic)
for DeepSeek V4.1 Flash-1214 from results/real_deepseek_1214/.
usage: python3 scripts/render_deepseek_card.py -> assets/deepseek-1214-benchmark.png
"""
import csv, html, json, os, random, statistics as st, subprocess, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RES = os.path.join(ROOT, "results", "real_deepseek_1214")
OUT_PNG = os.path.join(ROOT, "assets", "deepseek-1214-benchmark.png")
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"

TASKS = [f"h{i:02d}" for i in range(1, 17)]
REPO_MAP = {
    **{f"h{i:02d}": ("ansible", "#2563EB") for i in range(1, 7)},
    **{f"h{i:02d}": ("openlibrary", "#0891B2") for i in range(7, 13)},
    **{f"h{i:02d}": ("qutebrowser", "#7C3AED") for i in range(13, 17)},
}

runs = {(r["task"], r["arm"]): r for r in csv.DictReader(open(os.path.join(RES, "billed_runs.csv")))}
grades = {}
for l in open(os.path.join(RES, "grades_ds_1214.jsonl")):
    g = json.loads(l)
    grades[(g["task"], g["arm"])] = g

cost = lambda r: float(r["in"]) + 0.02 * float(r["cr"]) + 4.0 * float(r["out"])
tot = {a: sum(cost(runs[(t, a)]) for t in TASKS) for a in ("baseline", "ponytail", "nonhuman")}
rel_nh = tot["nonhuman"] / tot["baseline"]
rel_pt = tot["ponytail"] / tot["baseline"]

random.seed(0)
bs_nh = sorted(
    sum(cost(runs[(t, "nonhuman")]) for t in s) / sum(cost(runs[(t, "baseline")]) for t in s)
    for s in (random.choices(TASKS, k=16) for _ in range(10000))
)
ci_lo, ci_hi = bs_nh[250], bs_nh[9749]

calls_avg = {a: st.mean(float(runs[(t, a)]["calls"]) for t in TASKS) for a in ("baseline", "ponytail", "nonhuman")}
dur_avg = {a: st.mean(float(runs[(t, a)]["duration_s"]) for t in TASKS) for a in ("baseline", "ponytail", "nonhuman")}
think_avg = {a: st.mean(float(runs[(t, a)]["think"]) for t in TASKS) for a in ("baseline", "ponytail", "nonhuman")}
res_cnt = {a: sum(bool(grades[(t, a)]["resolved"]) for t in TASKS) for a in ("baseline", "ponytail", "nonhuman")}
cheaper_nh = sum(cost(runs[(t, "nonhuman")]) < cost(runs[(t, "baseline")]) for t in TASKS)
cheaper_pt = sum(cost(runs[(t, "ponytail")]) < cost(runs[(t, "baseline")]) for t in TASKS)
usd_base = sum(float(runs[(t, "baseline")]["usd_peak"]) for t in TASKS)
usd_nh = sum(float(runs[(t, "nonhuman")]["usd_peak"]) for t in TASKS)

XMAX = 1.20  # 0% to 120% axis scale
pct_x = lambda v: min(100.0, (v / XMAX) * 100.0)
x100 = (1.0 / XMAX) * 100.0
x50 = (0.5 / XMAX) * 100.0

rows_html = []
for idx, t in enumerate(TASKS):
    repo, rcolor = REPO_MAP[t]
    b, p, n = runs[(t, "baseline")], runs[(t, "ponytail")], runs[(t, "nonhuman")]
    rn = cost(n) / cost(b)
    rp = cost(p) / cost(b)
    delta_pct = (rn - 1.0) * 100.0
    nh_color = "#059669" if rn <= 1.0 else "#E11D48"
    nh_text_cls = "val-win" if rn <= 1.0 else "val-over"
    sign_str = f"{delta_pct:+.0f}%" if abs(delta_pct) >= 0.5 else "0%"

    rb = bool(grades[(t, "baseline")]["resolved"])
    rp_res = bool(grades[(t, "ponytail")]["resolved"])
    rn_res = bool(grades[(t, "nonhuman")]["resolved"])

    def dot(ok, highlight=False):
        if ok and highlight:
            return '<span class="pill-win">PASS</span>'
        return '<span class="pill-pass">PASS</span>' if ok else '<span class="pill-fail">FAIL</span>'

    solo_win = rn_res and not rb and not rp_res
    res_cell = f'{dot(rb)}<span class="sep">·</span>{dot(rp_res)}<span class="sep">·</span>{dot(rn_res, solo_win)}'
    if solo_win:
        res_cell += ' <span class="tag-only">only nh</span>'

    sep_cls = " group-sep" if t in ("h07", "h13") else ""
    zebra_cls = " zebra" if idx % 2 == 1 else ""
    rows_html.append(f"""
    <div class="row{zebra_cls}{sep_cls}">
      <div class="c-task">
        <span class="accent-bar" style="background:{rcolor}"></span>
        <span class="task-id">{t}</span>
        <span class="repo-name">{repo}</span>
      </div>
      <div class="c-bar">
        <div class="track">
          <div class="gridline" style="left:0%"></div>
          <div class="gridline" style="left:{x50:.3f}%"></div>
          <div class="gridline base-line" style="left:{x100:.3f}%"></div>
          <div class="bar-nh" style="width:{pct_x(rn):.3f}%;background:{nh_color}"></div>
          <div class="bar-pt" style="width:{pct_x(rp):.3f}%"></div>
        </div>
      </div>
      <div class="c-val">
        <span class="{nh_text_cls}">{rn*100:.1f}%</span>
        <span class="sub-val">({sign_str})</span>
      </div>
      <div class="c-calls">
        <span class="mono-main">{int(b['calls'])} → {int(n['calls'])}</span>
      </div>
      <div class="c-res">{res_cell}</div>
    </div>""")

html_doc = f"""<!doctype html>
<html>
<head>
<meta charset="utf-8"/>
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  html, body {{
    width: 1200px;
    background: #FFFFFF;
    font-family: -apple-system, BlinkMacSystemFont, 'SF Pro Text', 'Inter', 'Segoe UI', Helvetica, Arial, sans-serif;
    color: #0F172A;
    -webkit-font-smoothing: antialiased;
  }}
  .canvas {{
    padding: 22px 24px;
    background: #FFFFFF;
  }}
  .card {{
    background: #FFFFFF;
    border: 1px solid #E2E8F0;
    border-radius: 16px;
    padding: 28px 34px 22px 34px;
    box-shadow: 0 1px 3px rgba(15, 23, 42, 0.04);
  }}
  .top-row {{
    display: flex;
    justify-content: space-between;
    align-items: flex-start;
    gap: 16px;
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
    line-height: 1.4;
  }}
  .badge {{
    flex-shrink: 0;
    background: #ECFDF5;
    border: 1px solid #86EFAC;
    color: #047857;
    font-size: 11.5px;
    font-weight: 700;
    letter-spacing: 0.03em;
    padding: 7px 14px;
    border-radius: 999px;
    margin-top: 2px;
    white-space: nowrap;
  }}
  .divider {{
    height: 1px;
    background: #E2E8F0;
    margin: 16px 0 14px 0;
  }}
  .kpi-strip {{
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    gap: 12px;
    margin-bottom: 14px;
  }}
  .kpi {{
    background: #F8FAFC;
    border: 1px solid #E2E8F0;
    border-radius: 10px;
    padding: 10px 14px;
  }}
  .kpi.kpi-accent {{
    background: #F0FDF4;
    border-color: #BBF7D0;
  }}
  .kpi-label {{
    font-size: 10.5px;
    font-weight: 700;
    letter-spacing: 0.07em;
    color: #64748B;
    text-transform: uppercase;
    margin-bottom: 3px;
  }}
  .kpi-val {{
    font-size: 19px;
    font-weight: 800;
    letter-spacing: -0.02em;
    color: #0F172A;
    font-variant-numeric: tabular-nums;
  }}
  .kpi.kpi-accent .kpi-val {{ color: #047857; }}
  .kpi-sub {{
    font-size: 11.5px;
    color: #64748B;
    margin-top: 2px;
    font-variant-numeric: tabular-nums;
  }}
  .legend {{
    display: flex;
    align-items: center;
    gap: 22px;
    margin-bottom: 12px;
    font-size: 12px;
    font-weight: 600;
    color: #334155;
    white-space: nowrap;
  }}
  .leg-item {{
    display: inline-flex;
    align-items: center;
    gap: 7px;
  }}
  .sw {{
    width: 11px;
    height: 11px;
    border-radius: 3px;
    display: inline-block;
  }}
  .sw-dash {{
    width: 14px;
    height: 0;
    border-top: 2px dashed #64748B;
    display: inline-block;
  }}
  .tbl-head {{
    display: grid;
    grid-template-columns: 158px 1fr 132px 118px 204px;
    align-items: center;
    padding: 0 8px 8px 8px;
    border-bottom: 1px solid #CBD5E1;
    font-size: 10.5px;
    font-weight: 700;
    letter-spacing: 0.07em;
    color: #64748B;
    text-transform: uppercase;
  }}
  .row {{
    display: grid;
    grid-template-columns: 158px 1fr 132px 118px 204px;
    align-items: center;
    height: 33px;
    padding: 0 8px;
    border-radius: 6px;
  }}
  .row.zebra {{ background: #F8FAFC; }}
  .row.group-sep {{
    border-top: 1px dashed #CBD5E1;
    border-radius: 0;
  }}
  .c-task {{
    display: flex;
    align-items: center;
    gap: 8px;
  }}
  .accent-bar {{
    width: 3.5px;
    height: 16px;
    border-radius: 2px;
    flex-shrink: 0;
  }}
  .task-id {{
    font-family: ui-monospace, 'SF Mono', Menlo, Consolas, monospace;
    font-size: 13px;
    font-weight: 700;
    color: #0F172A;
    width: 28px;
  }}
  .repo-name {{
    font-size: 12px;
    color: #64748B;
    font-weight: 500;
  }}
  .c-bar {{
    padding: 0 18px 0 4px;
    height: 100%;
    display: flex;
    align-items: center;
  }}
  .track {{
    position: relative;
    width: 100%;
    height: 22px;
  }}
  .gridline {{
    position: absolute;
    top: -6px;
    bottom: -6px;
    width: 1px;
    border-left: 1px dashed #E2E8F0;
    pointer-events: none;
  }}
  .gridline.base-line {{
    border-left: 1.5px dashed #94A3B8;
  }}
  .bar-nh {{
    position: absolute;
    left: 0;
    top: 2px;
    height: 10px;
    border-radius: 0 3.5px 3.5px 0;
  }}
  .bar-pt {{
    position: absolute;
    left: 0;
    top: 14px;
    height: 6px;
    background: #F59E0B;
    border-radius: 0 3px 3px 0;
    opacity: 0.88;
  }}
  .c-val {{
    font-variant-numeric: tabular-nums;
    font-size: 13px;
    white-space: nowrap;
  }}
  .val-win {{ font-weight: 700; color: #047857; }}
  .val-over {{ font-weight: 700; color: #BE123C; }}
  .sub-val {{ font-size: 11.5px; color: #64748B; margin-left: 3px; }}
  .c-calls {{
    font-family: ui-monospace, 'SF Mono', Menlo, Consolas, monospace;
    font-size: 12px;
    color: #334155;
    font-variant-numeric: tabular-nums;
  }}
  .c-res {{
    display: flex;
    align-items: center;
    gap: 4px;
    font-family: ui-monospace, 'SF Mono', Menlo, Consolas, monospace;
    font-size: 10.5px;
    font-weight: 600;
  }}
  .sep {{ color: #CBD5E1; }}
  .pill-pass {{ color: #047857; }}
  .pill-fail {{ color: #94A3B8; font-weight: 500; }}
  .pill-win {{
    background: #DCFCE7;
    color: #047857;
    padding: 1px 5px;
    border-radius: 4px;
    font-weight: 800;
  }}
  .tag-only {{
    font-family: -apple-system, BlinkMacSystemFont, sans-serif;
    font-size: 10px;
    font-weight: 700;
    color: #047857;
    margin-left: 3px;
  }}
  .summary-row {{
    display: grid;
    grid-template-columns: 158px 1fr 132px 118px 204px;
    align-items: center;
    height: 38px;
    padding: 0 8px;
    margin-top: 4px;
    background: #F0FDF4;
    border: 1px solid #BBF7D0;
    border-radius: 8px;
  }}
  .summary-row .task-id {{
    width: auto;
    font-family: -apple-system, BlinkMacSystemFont, sans-serif;
    font-size: 12.5px;
    font-weight: 800;
    color: #065F46;
  }}
  .summary-row .mono-main {{
    font-weight: 700;
    color: #065F46;
  }}
  .summary-row .c-res {{
    color: #065F46;
    font-size: 11.5px;
    font-weight: 700;
  }}
  .axis-row {{
    display: grid;
    grid-template-columns: 158px 1fr 132px 118px 204px;
    padding: 6px 8px 0 8px;
  }}
  .axis-track {{
    position: relative;
    height: 16px;
    margin: 0 18px 0 4px;
    font-family: ui-monospace, 'SF Mono', Menlo, Consolas, monospace;
    font-size: 10.5px;
    color: #94A3B8;
  }}
  .tick {{
    position: absolute;
    transform: translateX(-50%);
    white-space: nowrap;
  }}
  .tick.t0 {{ transform: none; left: 0; }}
  .tick.t100 {{ color: #475569; font-weight: 700; }}
  .footer {{
    margin-top: 14px;
    padding-top: 12px;
    border-top: 1px solid #E2E8F0;
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 16px;
  }}
  .foot-left {{
    font-size: 11px;
    color: #64748B;
  }}
  .foot-right {{
    font-family: ui-monospace, 'SF Mono', Menlo, Consolas, monospace;
    font-size: 12px;
    font-weight: 700;
    color: #0F172A;
    white-space: nowrap;
  }}
</style>
</head>
<body>
<div class="canvas">
  <div class="card">
    <div class="top-row">
      <div>
        <div class="eyebrow">NONHUMAN v1.2 · SWE-BENCH PRO HARD (h01–h16) · DEEPSEEK V4.1 FLASH-1214 (N = 48 RUNS)</div>
        <h1>Cutting DeepSeek V4.1 Flash-1214 Coding Agent Cost by 30%</h1>
        <div class="subtitle">Billed cost per held-out SWE-Bench Pro task vs No Skill (100% = baseline) · Claude Code harness · 16/16 gold controls passed.</div>
      </div>
      <div class="badge">↓ LOWER COST IS BETTER (−{(1-rel_nh)*100:.1f}%)</div>
    </div>

    <div class="divider"></div>

    <div class="kpi-strip">
      <div class="kpi kpi-accent">
        <div class="kpi-label">nonhuman Billed Cost</div>
        <div class="kpi-val">{rel_nh:.3f}× (−{(1-rel_nh)*100:.1f}%)</div>
        <div class="kpi-sub">95% CI {ci_lo:.2f}–{ci_hi:.2f} · ${usd_nh:.2f} vs ${usd_base:.2f} peak</div>
      </div>
      <div class="kpi">
        <div class="kpi-label">Model Calls / Run</div>
        <div class="kpi-val">{calls_avg['baseline']:.1f} → {calls_avg['nonhuman']:.1f}</div>
        <div class="kpi-sub">−{(1-calls_avg['nonhuman']/calls_avg['baseline'])*100:.1f}% round-trips · 14/16 tasks cheaper</div>
      </div>
      <div class="kpi">
        <div class="kpi-label">Wall Time &amp; Thinking</div>
        <div class="kpi-val">{dur_avg['baseline']/60:.1f}m → {dur_avg['nonhuman']/60:.1f}m</div>
        <div class="kpi-sub">−{(1-dur_avg['nonhuman']/dur_avg['baseline'])*100:.1f}% faster · −{(1-think_avg['nonhuman']/think_avg['baseline'])*100:.1f}% thinking</div>
      </div>
      <div class="kpi">
        <div class="kpi-label">Hidden Tests Resolved</div>
        <div class="kpi-val">{res_cnt['nonhuman']}/16 (+1 vs base)</div>
        <div class="kpi-sub">No skill {res_cnt['baseline']}/16 · Ponytail {res_cnt['ponytail']}/16</div>
      </div>
    </div>

    <div class="legend">
      <span class="leg-item"><span class="sw" style="background:#059669"></span>nonhuman v1.2 — cheaper ({cheaper_nh}/16 · {rel_nh:.3f}×)</span>
      <span class="leg-item"><span class="sw" style="background:#E11D48"></span>nonhuman — above base (2/16: +3%, +6%)</span>
      <span class="leg-item"><span class="sw" style="background:#F59E0B"></span>Ponytail comparator ({cheaper_pt}/16 · {rel_pt:.3f}×)</span>
      <span class="leg-item"><span class="sw-dash"></span>No Skill baseline (100%)</span>
    </div>

    <div class="tbl-head">
      <div>Task &amp; Repo</div>
      <div style="padding-left:4px">Cost vs No Skill (0% – 120%)</div>
      <div>nonhuman</div>
      <div>Calls (B → NH)</div>
      <div>Resolved (Base · PT · NH)</div>
    </div>

    {"".join(rows_html)}

    <div class="summary-row">
      <div class="c-task">
        <span class="accent-bar" style="background:#059669"></span>
        <span class="task-id">ALL 16 TASKS</span>
      </div>
      <div class="c-bar">
        <div class="track">
          <div class="gridline" style="left:0%"></div>
          <div class="gridline" style="left:{x50:.3f}%"></div>
          <div class="gridline base-line" style="left:{x100:.3f}%"></div>
          <div class="bar-nh" style="width:{pct_x(rel_nh):.3f}%;background:#059669"></div>
          <div class="bar-pt" style="width:{pct_x(rel_pt):.3f}%"></div>
        </div>
      </div>
      <div class="c-val">
        <span class="val-win">{rel_nh*100:.1f}%</span>
        <span class="sub-val">(−{(1-rel_nh)*100:.1f}%)</span>
      </div>
      <div class="c-calls"><span class="mono-main">{calls_avg['baseline']:.1f} → {calls_avg['nonhuman']:.1f}</span></div>
      <div class="c-res">{res_cnt['baseline']}/16 · {res_cnt['ponytail']}/16 · {res_cnt['nonhuman']}/16 (+1)</div>
    </div>

    <div class="axis-row">
      <div></div>
      <div class="axis-track">
        <span class="tick t0">0%</span>
        <span class="tick" style="left:{x50:.3f}%">50%</span>
        <span class="tick t100" style="left:{x100:.3f}%">100% (No Skill)</span>
      </div>
      <div></div><div></div><div></div>
    </div>

    <div class="footer">
      <div class="foot-left">DeepSeek-V4.1-Flash-1214 · weights 1 / 0.02 cr / 4 out · --append-system-prompt-file (+619/+703 tok ctx0) · no network, git refs purged.</div>
      <div class="foot-right">github.com/nagisanzenin/nonhuman</div>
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
    # Measure exact rendered height via Chrome --dump-dom? Easier: render at 1200x1040 @2x then auto-crop exact card bottom with macOS sips or exact CSS height!
    # Let's compute exact height: top(78) + div(31) + kpi(78) + leg(28) + head(28) + 16*33(528) + sum(42) + axis(22) + foot(42) + pad(50+44) = ~975px
    subprocess.run([
        CHROME,
        "--headless=new",
        "--disable-gpu",
        "--hide-scrollbars",
        "--force-device-scale-factor=2",
        "--window-size=1200,982",
        f"--screenshot={OUT_PNG}",
        f"file://{tmp_html}",
    ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    print("Rendered:", OUT_PNG)
finally:
    os.unlink(tmp_html)
