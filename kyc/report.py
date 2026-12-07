"""Single-file HTML report for a screening run."""
from __future__ import annotations

import html

import pandas as pd

CSS = """
:root{--bg:#f6f7f9;--card:#fff;--ink:#1b1f24;--muted:#667085;--line:#e4e7ec;
--hi:#b42318;--md:#b54708;--lo:#027a48;--accent:#175cd3}
*{box-sizing:border-box}body{margin:0;font:14px/1.5 -apple-system,Segoe UI,Inter,Roboto,sans-serif;background:var(--bg);color:var(--ink)}
header{padding:28px 32px 4px}h1{margin:0;font-size:22px}header p{margin:4px 0 0;color:var(--muted)}
main{padding:16px 32px 40px;display:grid;gap:20px}
.kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:12px}
.card{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:16px;overflow-x:auto}
.kpi b{display:block;font-size:26px}.kpi span{color:var(--muted);font-size:12px;text-transform:uppercase;letter-spacing:.04em}
h2{font-size:15px;margin:0 0 4px}.sub{color:var(--muted);margin:0 0 12px}
table{width:100%;border-collapse:collapse}th,td{text-align:left;padding:7px 6px;border-bottom:1px solid var(--line);vertical-align:top}
th{font-size:12px;color:var(--muted);font-weight:600}
.tag{display:inline-block;padding:1px 8px;border-radius:10px;font-size:12px;font-weight:600;color:#fff}
.STRONG,.High,.Prohibited{background:var(--hi)}.REVIEW,.Medium{background:var(--md)}.CLEAR,.Low{background:var(--lo)}
.muted{color:var(--muted)}ul{margin:0;padding-left:18px}
.two{display:grid;grid-template-columns:1fr 1fr;gap:20px}@media(max-width:900px){.two{grid-template-columns:1fr}}
.best{background:#eef4ff}
footer{color:var(--muted);font-size:12px;padding:0 32px 32px}
"""


def _e(x) -> str:
    return html.escape(str(x))


def _ul(items) -> str:
    return "<ul>" + "".join(f"<li>{_e(i)}</li>" for i in items) + "</ul>"


def render(screen_df: pd.DataFrame, crc_df: pd.DataFrame, ins_df: pd.DataFrame,
           bench: dict, n_clients: int, n_policies: int, n_list: int) -> str:
    cat = crc_df.category.value_counts()
    kpis = [("Clients screened", n_clients), ("List entries", n_list),
            ("Strong matches", int((screen_df.decision == "STRONG").sum())),
            ("For review", int((screen_df.decision == "REVIEW").sum())),
            ("High risk / prohibited", int(cat.get("High", 0) + cat.get("Prohibited", 0))),
            ("Policies with red flags", ins_df.policy_id.nunique() if not ins_df.empty else 0)]
    k = "".join(f'<div class="card kpi"><span>{a}</span><b>{b}</b></div>' for a, b in kpis)

    hits = screen_df[screen_df.decision != "CLEAR"].sort_values("score", ascending=False)
    hit_rows = "".join(
        f"<tr><td><span class='tag {r.decision}'>{r.decision}</span></td><td>{r.score:.0f}</td>"
        f"<td><b>{_e(r.client_name)}</b><br><span class='muted'>{r.client_id}, born {r.dob_year}</span></td>"
        f"<td>{_e(r.list_name)}<br><span class='muted'>{_e(r.ref)} ({_e(r.list_type)})</span></td>"
        f"<td>{_ul(r.reasons)}</td></tr>" for r in hits.itertuples())

    crc = crc_df[crc_df.category != "Low"].copy()
    order = {"Prohibited": 0, "High": 1, "Medium": 2}
    crc = crc.sort_values(by="category", key=lambda s: s.map(order))
    crc_rows = "".join(
        f"<tr><td><span class='tag {r.category}'>{r.category}</span></td>"
        f"<td><b>{_e(r.name)}</b><br><span class='muted'>{r.client_id}</span></td>"
        f"<td>{_e(', '.join(r.csc) or '-')}</td><td>{_ul(r.reasons)}</td><td>{_ul(r.actions)}</td>"
        f"<td>{r.review_years or '-'}</td></tr>" for r in crc.itertuples())

    ins_rows = ""
    if not ins_df.empty:
        g = ins_df.groupby(["policy_id", "client_id", "product"]).agg(
            score=("weight", "sum"), flags=("flag", list), detail=("detail", list)).reset_index()
        for r in g.sort_values("score", ascending=False).itertuples():
            ins_rows += (f"<tr><td>{r.score}</td><td><b>{r.policy_id}</b><br><span class='muted'>"
                         f"{r.client_id}, {_e(r.product)}</span></td><td>{_ul(r.flags)}</td>"
                         f"<td>{_ul(r.detail)}</td></tr>")

    t = bench["table"]
    bench_rows = "".join(
        f"<tr class='{'best' if r.method == 'This matcher' and r.threshold == 80 else ''}'>"
        f"<td>{r.method}</td><td>{r.threshold}</td><td>{r.recall:.0%}</td>"
        f"<td>{r.false_hit_rate:.1%} ({r.false_hits})</td></tr>" for r in t.itertuples())
    bk = bench["by_kind"].pivot(index="variant", columns="method", values="recall")
    bk_rows = "".join(f"<tr><td>{v.replace('_', ' ')}</td>" +
                      "".join(f"<td>{bk.loc[v, m]:.0%}</td>" for m in bk.columns) + "</tr>"
                      for v in bk.index)
    bk_head = "".join(f"<th>{m}</th>" for m in bk.columns)

    return f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>KYC screening and client risk report</title><style>{CSS}</style></head><body>
<header><h1>KYC screening and client risk report</h1>
<p>Designated-list and PEP name screening, client risk categorisation, insurance red flags. Fictional data.</p></header>
<main><section class="kpis">{k}</section>
<section class="card"><h2>Name screening hits</h2><p class="sub">Strong = 90+, review = 80-89. Birth year and nationality adjust the name score.</p>
<table><tr><th>Decision</th><th>Score</th><th>Client</th><th>List entry</th><th>Why</th></tr>{hit_rows}</table></section>
<section class="card"><h2>Client risk categorisation (medium and above)</h2>
<p class="sub">Clients of Special Category per SEBI AML/CFT master circular para 18(iii). Review = periodic KYC update interval in years.</p>
<table><tr><th>Category</th><th>Client</th><th>Special category</th><th>Reasons</th><th>Actions</th><th>Review</th></tr>{crc_rows}</table></section>
<section class="card"><h2>Insurance policy red flags</h2><p class="sub">Score = sum of flag weights.</p>
<table><tr><th>Score</th><th>Policy</th><th>Flags</th><th>Detail</th></tr>{ins_rows}</table></section>
<section class="two"><div class="card"><h2>Matcher benchmark</h2>
<p class="sub">{bench['n_pos']} variants of listed names vs {bench['n_neg']} different people, many sharing a first name or surname with a listed person.</p>
<table><tr><th>Method</th><th>Threshold</th><th>Recall</th><th>False hit rate</th></tr>{bench_rows}</table></div>
<div class="card"><h2>Recall by variant type</h2><p class="sub">Exact match vs difflib vs this matcher, at threshold 80.</p>
<table><tr><th>Variant</th>{bk_head}</tr>{bk_rows}</table></div></section></main>
<footer>All names, lists and records are fictional. Not legal advice.</footer></body></html>"""
