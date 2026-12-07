"""Red flags for life insurance policies.

Insurers are reporting entities under PMLA and follow IRDAI's Master
Guidelines on AML/CFT, 2022 (IRDAI/IID/GDL/MISC/160/8/2022, 1 Aug 2022).
Insurance is used to launder money mainly through investment-type
products: pay a large premium with dirty money, then get a "clean"
refund through a free-look cancellation, an early surrender, a policy
loan or an overpayment refund. The checks below are common red flags in
insurance AML guidance. IRDAI has also penalised an insurer for issuing
policies where the premium exceeded the policyholder's annual income.
"""
from __future__ import annotations

FLAGS = {
    "I01": ("Premium above annual income", 35),
    "I02": ("Premium paid by an unrelated third party", 30),
    "I03": ("Free-look cancellation with refund to a different account", 40),
    "I04": ("Early surrender of a single-premium policy, accepting the charges", 30),
    "I05": ("Policy assigned to an unrelated third party", 25),
    "I06": ("Repeated nominee or address changes within 6 months", 15),
    "I07": ("Premium overpaid and refund requested", 25),
    "I08": ("Policy loan taken within 6 months of issue", 20),
}

RELATED_PAYERS = {"Self", "Spouse", "Parent", "Child", "Employer"}


def _b(x) -> bool:
    return str(x).strip().lower() in {"true", "1", "yes"}


def check_policy(p: dict, annual_income: float) -> list[dict]:
    hits = []

    def add(code, detail):
        hits.append(dict(policy_id=p["policy_id"], client_id=p["client_id"], code=code,
                         flag=FLAGS[code][0], weight=FLAGS[code][1], detail=detail))

    prem = float(p["premium"])
    if annual_income > 0 and prem > annual_income:
        add("I01", f"Premium Rs {prem:,.0f} vs declared income Rs {annual_income:,.0f} "
                   f"({prem / annual_income:.1f}x)")
    if p.get("payer") not in RELATED_PAYERS:
        add("I02", f"Payer recorded as '{p.get('payer')}'")
    if _b(p.get("free_look_cancel")) and _b(p.get("refund_to_other_account")):
        add("I03", "Cancelled in the free-look period; refund asked to a different account")
    if _b(p.get("single_premium")) and _b(p.get("surrendered")) and int(p.get("months_in_force") or 99) < 12:
        add("I04", f"Surrendered after {p['months_in_force']} months")
    if _b(p.get("assigned_to_unrelated")):
        add("I05", "Assignment to a party with no insurable interest on record")
    n, a = int(p.get("nominee_changes_6m") or 0), int(p.get("address_changes_6m") or 0)
    if n + a >= 3:
        add("I06", f"{n} nominee and {a} address changes in 6 months")
    if _b(p.get("overpaid_then_refund")):
        add("I07", "Excess premium paid, then refund requested")
    lm = str(p.get("loan_month") or "").strip()
    if lm.isdigit() and int(lm) <= 6:
        add("I08", f"Loan taken in month {lm}")
    return hits
