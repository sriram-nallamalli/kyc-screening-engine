"""CLI.

  python -m kyc name "Mohd. Rafeeq Shaik" --dob 1971
  python -m kyc batch --out output
  python -m kyc bench
"""
from __future__ import annotations

import argparse
import csv
from pathlib import Path

import pandas as pd

from . import evaluate
from .crc import categorise
from .insurance import check_policy
from .lists import load_csv, load_un_xml
from .match import screen
from .report import render

DATA = Path(__file__).resolve().parent.parent / "data"


def load_lists(un_xml: str, pep_csv: str):
    lists = load_un_xml(un_xml)
    peps = load_csv(pep_csv)
    return lists, peps


def cmd_name(a):
    lists, peps = load_lists(a.list, a.pep)
    for h in screen(a.name, lists + peps, a.dob, a.nationality, top=5):
        print(f"{h.decision:7} {h.score:5.1f}  {h.list_name}  [{h.ref}, {h.list_type}]")
        for r in h.reasons:
            print(f"          {r}")
    if not screen(a.name, lists + peps, a.dob, a.nationality):
        print("CLEAR   no candidate above the review threshold")


def cmd_batch(a):
    lists, peps = load_lists(a.list, a.pep)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    clients = list(csv.DictReader(open(a.clients)))
    policies = list(csv.DictReader(open(a.policies)))

    srows, crows = [], []
    for c in clients:
        dob = int(c["dob_year"]) if c.get("dob_year", "").isdigit() else None
        kind = "individual" if c.get("entity_type", "Individual") == "Individual" else "entity"
        hits = screen(c["name"], lists, dob, c.get("nationality"), top=1, kind=kind)
        phits = screen(c["name"], peps, dob, None, top=1) if kind == "individual" else []
        best = hits[0] if hits else None
        decision = best.decision if best else "CLEAR"
        pep_hit = bool(phits and phits[0].decision != "CLEAR")
        for h in (hits + phits):
            srows.append(dict(client_id=c["client_id"], client_name=c["name"],
                              dob_year=c["dob_year"], list_name=h.list_name, ref=h.ref,
                              list_type=h.list_type, score=h.score, decision=h.decision,
                              reasons=h.reasons, truth=c.get("truth", "")))
        r = categorise(c, decision, pep_hit)
        crows.append(dict(client_id=c["client_id"], name=c["name"], category=r.category,
                          score=r.score, csc=r.csc, reasons=r.reasons, actions=r.actions,
                          review_years=r.review_years, truth=c.get("truth", "")))

    inc = {c["client_id"]: float(c["annual_income"]) for c in clients}
    irows = []
    for p in policies:
        for h in check_policy(p, inc.get(p["client_id"], 0)):
            h["product"] = p["product"]
            irows.append(h)

    sdf = pd.DataFrame(srows, columns=["client_id", "client_name", "dob_year", "list_name", "ref",
                                       "list_type", "score", "decision", "reasons", "truth"])
    cdf, idf = pd.DataFrame(crows), pd.DataFrame(irows)
    sdf.to_csv(out / "screening_hits.csv", index=False)
    cdf.to_csv(out / "client_risk.csv", index=False)
    idf.to_csv(out / "insurance_flags.csv", index=False)
    bench = evaluate.run(lists)
    bench["table"].to_csv(out / "matcher_benchmark.csv", index=False)
    (out / "report.html").write_text(render(sdf, cdf, idf, bench, len(clients), len(policies),
                                            len(lists) + len(peps)))

    print(f"Clients screened     : {len(clients)}")
    print(f"Screening decisions  : {sdf[sdf.decision != 'CLEAR'].decision.value_counts().to_dict()}")
    print(f"Risk categories      : {cdf.category.value_counts().to_dict()}")
    print(f"Policies with flags  : {idf.policy_id.nunique() if not idf.empty else 0} of {len(policies)}")
    print(f"Report               : {out / 'report.html'}")


def cmd_bench(a):
    lists, _ = load_lists(a.list, a.pep)
    b = evaluate.run(lists)
    print(f"{b['n_pos']} positive variants, {b['n_neg']} negatives\n")
    print(b["table"].to_string(index=False, formatters={
        "recall": "{:.1%}".format, "false_hit_rate": "{:.1%}".format}))
    print()
    print(b["by_kind"].pivot(index="variant", columns="method", values="recall")
          .to_string(float_format="{:.0%}".format))


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m kyc")
    ap.add_argument("--list", default=str(DATA / "sample_designated_list.xml"),
                    help="UN consolidated list XML (or the fictional sample)")
    ap.add_argument("--pep", default=str(DATA / "sample_pep_list.csv"))
    sub = ap.add_subparsers(dest="cmd", required=True)
    n = sub.add_parser("name", help="screen one name")
    n.add_argument("name")
    n.add_argument("--dob", type=int)
    n.add_argument("--nationality")
    b = sub.add_parser("batch", help="screen clients, categorise risk, check policies")
    b.add_argument("--clients", default=str(DATA / "clients.csv"))
    b.add_argument("--policies", default=str(DATA / "policies.csv"))
    b.add_argument("--out", default="output")
    sub.add_parser("bench", help="benchmark the matcher")
    a = ap.parse_args(argv)
    {"name": cmd_name, "batch": cmd_batch, "bench": cmd_bench}[a.cmd](a)


if __name__ == "__main__":
    main()
