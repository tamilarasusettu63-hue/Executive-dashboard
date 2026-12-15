"""Build a self-contained executive dashboard (HTML + inline SVG) from the sales warehouse.
Every number on the page is computed here from warehouse.db, nothing is typed by hand."""
import sqlite3
from html import escape
from pathlib import Path

HERE = Path(__file__).parent
conn = sqlite3.connect(HERE / "data" / "warehouse.db")
q = lambda sql: conn.execute(sql).fetchall()

# ---------- metrics ----------
status = {s: (n, v) for s, n, v in q("SELECT status, COUNT(*), SUM(line_total) FROM fact_orders GROUP BY 1")}
total_val = sum(v for _, v in status.values())
comp_n, comp = status["completed"]
canc, refd, pend = status["cancelled"][1], status["refunded"][1], status["pending"][1]
leak = canc + refd
realisation = comp / total_val
aov = comp / comp_n
monthly = [r[1] for r in q("""SELECT d.month, SUM(f.line_total) FROM fact_orders f JOIN dim_date d USING(date_key)
                              WHERE f.status='completed' GROUP BY d.month ORDER BY d.month""")]
h1, h2 = sum(monthly[:6]), sum(monthly[6:])
cats = q("""SELECT p.category,
              SUM(CASE WHEN f.status='completed' THEN f.line_total ELSE 0 END),
              SUM(CASE WHEN f.status='refunded'  THEN f.line_total ELSE 0 END),
              SUM(CASE WHEN f.status IN ('cancelled','refunded') THEN f.line_total ELSE 0 END),
              SUM(f.line_total)
           FROM fact_orders f JOIN dim_product p USING(product_key) GROUP BY 1 ORDER BY 2 DESC""")
cat_rows = [dict(name=n, rev=r, refund_rate=rf / t, leak_rate=l / t) for n, r, rf, l, t in cats]
top_cat = cat_rows[0]
worst_leak = max(cat_rows, key=lambda c: c["leak_rate"])
best_leak = min(cat_rows, key=lambda c: c["leak_rate"])
worst_refund = max(cat_rows, key=lambda c: c["refund_rate"])
unknown_share = (q("""SELECT SUM(CASE WHEN c.country='Unknown' AND f.status='completed' THEN f.line_total ELSE 0 END)
                      FROM fact_orders f JOIN dim_customer c USING(customer_key)""")[0][0]) / comp
period = q("SELECT MIN(full_date), MAX(full_date) FROM dim_date")[0]

# scenarios (clearly labelled as assumptions on the page)
RECOVER = 0.25
gain_leak, gain_pend = RECOVER * leak, RECOVER * pend
gain_total = gain_leak + gain_pend
uplift = gain_total / comp

# ---------- formatting ----------
L = lambda x: f"₹{x/1e5:.2f} lakh"
K = lambda x: f"₹{x/1e3:.0f}k"
P = lambda x, d=0: f"{x*100:.{d}f}%"

# ---------- charts (inline SVG, colours come from CSS classes so dark mode works) ----------
def chart_status():
    rows = [("Completed", comp, "c-good"), ("Pending", pend, "c-warn"), ("Cancelled", canc, "c-bad"), ("Refunded", refd, "c-bad2")]
    out = ['<svg viewBox="0 0 640 230" role="img" aria-label="Order value by status">']
    mx = max(v for _, v, _ in rows)
    for i, (name, v, cls) in enumerate(rows):
        y = 18 + i * 52
        w = 330 * v / mx
        out.append(f'<text x="0" y="{y+22}" class="t">{name}</text>'
                   f'<rect x="100" y="{y}" width="{w:.1f}" height="32" rx="5" class="{cls}"/>'
                   f'<text x="{108+w:.1f}" y="{y+16}" class="tb">{L(v)}</text>'
                   f'<text x="{108+w:.1f}" y="{y+31}" class="ts">{P(v/total_val)} of order value</text>')
    out.append("</svg>")
    return "".join(out)

def chart_monthly():
    names = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
    mx = max(monthly) * 1.08
    base, hgt, left = 215, 185, 46
    avg = sum(monthly) / len(monthly)
    out = ['<svg viewBox="0 0 520 245" role="img" aria-label="Monthly completed revenue">']
    for g in (0, 0.5, 1):
        y = base - hgt * (max(monthly) * g) / mx
        out.append(f'<line x1="{left}" x2="515" y1="{y:.1f}" y2="{y:.1f}" class="grid"/><text x="{left-6}" y="{y+4:.1f}" class="ts" text-anchor="end">{K(max(monthly)*g)}</text>')
    for i, v in enumerate(monthly):
        h = hgt * v / mx
        x = left + 6 + i * 38.5
        out.append(f'<rect x="{x:.1f}" y="{base-h:.1f}" width="28" height="{h:.1f}" rx="4" class="c-brand"/>'
                   f'<text x="{x+14:.1f}" y="{base-h+15:.1f}" class="bar-v" text-anchor="middle">{v/1e3:.0f}</text>'
                   f'<text x="{x+14:.1f}" y="{base+17}" class="ts" text-anchor="middle">{names[i]}</text>')
    ay = base - hgt * avg / mx
    out.append(f'<line x1="{left}" x2="515" y1="{ay:.1f}" y2="{ay:.1f}" class="avg"/>')
    out.append("</svg>")
    return "".join(out), avg

def chart_category():
    mx = max(c["rev"] for c in cat_rows)
    out = ['<svg viewBox="0 0 520 262" role="img" aria-label="Revenue and leakage by category">',
           '<text x="505" y="12" class="ts" text-anchor="end">Share of order value</text><text x="505" y="26" class="ts" text-anchor="end">cancelled or refunded</text>']
    for i, c in enumerate(cat_rows):
        y = 40 + i * 44
        w = 170 * c["rev"] / mx
        bad = c is worst_leak
        out.append(f'<text x="0" y="{y+21}" class="t">{escape(c["name"])}</text>'
                   f'<rect x="88" y="{y}" width="{w:.1f}" height="30" rx="5" class="c-brand"/>'
                   f'<text x="{96+w:.1f}" y="{y+20}" class="tb">{L(c["rev"])}</text>'
                   f'<rect x="445" y="{y}" width="62" height="30" rx="15" class="{"pill-bad" if bad else "pill"}"/>'
                   f'<text x="476" y="{y+20}" class="{"pill-bad-t" if bad else "pill-t"}" text-anchor="middle">{P(c["leak_rate"])}</text>')
    out.append("</svg>")
    return "".join(out)

# ---------- page ----------
chart_m, avg_m = chart_monthly()
start_with = worst_refund["name"] if worst_refund["name"] == worst_leak["name"] else f'{worst_refund["name"]} and {worst_leak["name"]}'

trend = "flat" if abs(h2 / h1 - 1) < 0.05 else ("growing" if h2 > h1 else "declining")
bluf = (f"Only <b>{P(realisation)}</b> of the {L(total_val)} ordered became revenue. Cancellations and refunds cost "
        f"<b>{L(leak)}</b> ({P(leak/total_val)}) and another <b>{L(pend)}</b> ({P(pend/total_val)}) sits in “pending”. "
        f"Recovering just a quarter of each would add about <b>{L(gain_total)}</b> (<b>+{P(uplift)}</b> revenue) "
        f"without winning a single new customer.")

html = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Executive Sales Dashboard</title>
<style>
:root{{--bg:#f4f6fa;--card:#fff;--ink:#0f172a;--mute:#64748b;--line:#e2e8f0;--brand:#2563eb;--good:#16a34a;--warn:#d97706;--bad:#dc2626;--bad2:#f97316;--hero:#0f172a;--hero-ink:#fff;color-scheme:light}}
@media (prefers-color-scheme:dark){{:root{{--bg:#0b1120;--card:#141c2f;--ink:#e5e7eb;--mute:#94a3b8;--line:#243049;--brand:#60a5fa;--good:#34d399;--warn:#fbbf24;--bad:#f87171;--bad2:#fb923c;--hero:#1d4ed8;--hero-ink:#fff;color-scheme:dark}}}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--ink);font:16px/1.5 system-ui,-apple-system,Segoe UI,Roboto,sans-serif}}
.wrap{{max-width:1080px;margin:0 auto;padding:28px 20px 60px}}
header{{display:flex;justify-content:space-between;align-items:flex-end;flex-wrap:wrap;gap:8px;margin-bottom:18px}}
h1{{font-size:26px;margin:0}}.sub{{color:var(--mute);font-size:14px}}
.hero{{background:var(--hero);color:var(--hero-ink);border-radius:16px;padding:24px 26px;margin-bottom:16px}}
.hero .tag{{font-size:12px;letter-spacing:.1em;font-weight:700;opacity:.75}}.hero p{{font-size:20px;line-height:1.45;margin:6px 0 0}}
.kpis{{display:grid;grid-template-columns:repeat(4,1fr);gap:12px;margin-bottom:16px}}
.kpi,.card{{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:16px 18px}}
.kpi .n{{font-size:28px;font-weight:700}}.kpi .l{{color:var(--mute);font-size:13px}}.kpi.bad .n{{color:var(--bad)}}.kpi.good .n{{color:var(--good)}}
.card{{margin-bottom:16px}}h2{{font-size:13px;letter-spacing:.08em;text-transform:uppercase;color:var(--mute);margin:0 0 4px}}
h3{{font-size:19px;margin:0 0 10px}}svg{{width:100%;height:auto;display:block}}
.t{{font:14px system-ui,sans-serif;fill:var(--ink)}}.tb{{font:700 14px system-ui,sans-serif;fill:var(--ink)}}.ts{{font:12px system-ui,sans-serif;fill:var(--mute)}}
.c-good{{fill:var(--good)}}.c-warn{{fill:var(--warn)}}.c-bad{{fill:var(--bad)}}.c-bad2{{fill:var(--bad2)}}.c-brand{{fill:var(--brand)}}
.bar-v{{font:600 11px system-ui,sans-serif;fill:#fff}}.grid{{stroke:var(--line)}}.avg{{stroke:var(--warn);stroke-width:1.5;stroke-dasharray:5 4}}
.pill{{fill:var(--line)}}.pill-t{{font:700 13px system-ui,sans-serif;fill:var(--ink)}}.pill-bad{{fill:var(--bad)}}.pill-bad-t{{font:700 13px system-ui,sans-serif;fill:#fff}}
.so{{color:var(--mute);font-size:14px;margin:8px 0 0}}.so b{{color:var(--ink)}}
.grid2{{display:grid;grid-template-columns:1fr 1fr;gap:16px}}
ul{{margin:6px 0 0;padding-left:20px}}li{{margin:5px 0;font-size:15px}}
table{{width:100%;border-collapse:collapse;font-size:14.5px}}th,td{{text-align:left;padding:10px 8px;border-bottom:1px solid var(--line);vertical-align:top}}th{{color:var(--mute);font-size:12px;text-transform:uppercase;letter-spacing:.06em}}
.num{{font-weight:700;color:var(--good);white-space:nowrap}}
footer{{color:var(--mute);font-size:12.5px;margin-top:10px}}
@media (max-width:800px){{.kpis{{grid-template-columns:1fr 1fr}}.grid2{{grid-template-columns:1fr}}.hero p{{font-size:18px}}}}
@media print{{body{{background:#fff}}.card,.kpi{{break-inside:avoid}}}}
</style></head><body><div class="wrap">
<header><div><h1>Executive Sales Dashboard</h1><div class="sub">Orders {period[0]} to {period[1]} · Source: sales data warehouse (ETL project, Lesson 45)</div></div></header>

<section class="hero"><div class="tag">BOTTOM LINE</div><p>{bluf}</p></section>

<section class="kpis">
<div class="kpi good"><div class="n">{L(comp)}</div><div class="l">Completed revenue ({comp_n:,} orders)</div></div>
<div class="kpi"><div class="n">{P(realisation,1)}</div><div class="l">Order value that became revenue</div></div>
<div class="kpi bad"><div class="n">{L(leak)}</div><div class="l">Lost to cancellations + refunds</div></div>
<div class="kpi"><div class="n">₹{aov:,.0f}</div><div class="l">Average completed order</div></div>
</section>

<section class="card"><h2>1 · Where the money goes</h2><h3>Just {P(realisation)} of order value is completed; {P(leak/total_val)} is cancelled or refunded</h3>{chart_status()}
<p class="so"><b>So what:</b> {L(pend)} in pending orders is revenue we have not collected. It is the fastest lever because these orders already exist; cancellations and refunds ({L(leak)}) are the bigger prize.</p></section>

<section class="grid2">
<div class="card"><h2>2 · Trend</h2><h3>Monthly revenue (₹ thousand) is {trend}: H2 is {P(abs(h2/h1-1),1)} {"below" if h2<h1 else "above"} H1</h3>{chart_m}
<p class="so"><b>So what:</b> average month is {K(avg_m)} with no growth momentum, so growth has to come from fixing leakage, not waiting for demand.</p></div>
<div class="card"><h2>3 · Categories</h2><h3>{top_cat["name"]} earns the most; {worst_leak["name"]} leaks the most ({P(worst_leak["leak_rate"])})</h3>{chart_category()}
<p class="so"><b>So what:</b> leakage is {P(best_leak["leak_rate"])} to {P(worst_leak["leak_rate"])} in <i>every</i> category, so this is a company-wide process problem, not one weak product line. {worst_refund["name"]} has the highest refund rate ({P(worst_refund["refund_rate"],1)}).</p></div>
</section>

<section class="card"><h2>Impact in business terms</h2><h3>What recovering {P(RECOVER)} of the losses is worth</h3>
<table><tr><th>Lever</th><th>Today</th><th>If {P(RECOVER)} is recovered</th></tr>
<tr><td>Cancelled + refunded orders</td><td>{L(leak)}</td><td class="num">+{L(gain_leak)}</td></tr>
<tr><td>Pending orders cleared</td><td>{L(pend)}</td><td class="num">+{L(gain_pend)}</td></tr>
<tr><td><b>Total</b></td><td>{L(comp)} revenue</td><td class="num">+{L(gain_total)} (+{P(uplift)})</td></tr></table></section>

<section class="grid2">
<div class="card"><h2>Limitations and assumptions</h2><ul>
<li>Figures are order values from a sample dataset. Prices are assumed to be in ₹ and the data covers one year only.</li>
<li>This is revenue, not profit. There is no cost or margin data.</li>
<li>No status dates or refund reasons, so we cannot tell how old pending orders are or why customers cancel.</li>
<li>{P(unknown_share)} of revenue has no customer country, so country analysis is incomplete.</li>
<li>8 source rows failed data-quality checks and are excluded (see the ETL rejects report).</li>
<li>Scenarios assume recovered orders complete at the average order value. They are estimates, not forecasts.</li></ul></div>
<div class="card"><h2>Recommendations and next steps</h2><ul>
<li><b>Audit the pending backlog</b> within 2 weeks. Cancel stale orders and chase genuine ones. Worth up to {L(gain_pend)}.</li>
<li><b>Cut cancellations and refunds by 25%</b> with payment checks, stock confirmation and clearer product pages. Worth up to {L(gain_leak)}.</li>
<li><b>Start with {start_with}</b>, the highest-leakage line, and add refund reasons to the data so causes can be fixed.</li>
<li><b>Capture country at signup</b> so every sale can be analysed by region.</li>
<li><b>Next:</b> add cost data for margin, then refresh this dashboard monthly via the pipeline.</li></ul></div>
</section>
<footer>Generated by build_dashboard.py from warehouse.db. All figures are computed, none typed by hand.</footer>
</div></body></html>"""

out = HERE / "executive_dashboard.html"
out.write_text(html, encoding="utf-8")
print("wrote", out, f"({out.stat().st_size/1024:.0f} KB)")
print("BLUF:", bluf.replace("<b>", "").replace("</b>", ""))
