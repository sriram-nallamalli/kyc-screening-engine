"""Client risk categorisation (CRC) for a securities intermediary.

SEBI's AML/CFT master circular (June 6, 2024) asks intermediaries to set
their own risk parameters (location, nature of business, trading turnover,
manner of payment) and classify clients as low, medium or high risk
(para 18(ii)). It also lists Clients of Special Category who need
enhanced due diligence (para 18(iii)): non-residents, high net-worth
clients, trusts / charities / NGOs, companies with close family
shareholding, PEPs, clients in high-risk countries, non face-to-face
clients, and clients with a dubious public reputation. Video-based
identification counts as face-to-face.

The points and cut-offs below are this project's own design choices.
"""
from __future__ import annotations

from dataclasses import dataclass, field

CRORE = 10_000_000

# FATF "High-Risk Jurisdictions subject to a Call for Action" as of the
# 30 October 2026 statement. Update after each FATF plenary.
HIGH_RISK_COUNTRIES = {"DPRK", "North Korea", "Democratic People's Republic of Korea", "Iran", "Myanmar"}

HNI_NET_WORTH = 5 * CRORE

# Reference only: RBI's KYC Master Direction for banks requires periodic KYC
# updates at least every 2 / 8 / 10 years for high / medium / low risk.
# A broker sets its own periodicity in its policy; change these to match it.
REVIEW_YEARS = {"High": 2, "Medium": 8, "Low": 10}


@dataclass
class CRCResult:
    client_id: str
    category: str
    score: int
    csc: list[str] = field(default_factory=list)
    reasons: list[str] = field(default_factory=list)
    actions: list[str] = field(default_factory=list)
    review_years: int = 10


def _b(x) -> bool:
    return str(x).strip().lower() in {"true", "1", "yes", "y"}


def categorise(c: dict, screening_decision: str = "CLEAR", pep_hit: bool = False) -> CRCResult:
    score, csc, why = 0, [], []
    hard_high = False

    if screening_decision == "STRONG":
        return CRCResult(c["client_id"], "Prohibited", 100, ["Designated list"],
                         ["Strong match against a designated list"],
                         ["Do not open or continue the account; freeze pending verification",
                          "Inform the Central Nodal Officer (UAPA) without delay, copy SEBI and FIU-IND",
                          "File an STR"], 0)
    if screening_decision == "REVIEW":
        score += 25
        why.append("Possible designated-list match awaiting analyst review (+25)")

    if pep_hit or _b(c.get("self_declared_pep")):
        csc.append("PEP")
        hard_high = True
        why.append("Politically exposed person or close relative/associate")
    if c.get("country") in HIGH_RISK_COUNTRIES:
        csc.append("High-risk country")
        hard_high = True
        why.append(f"Linked to high-risk jurisdiction: {c['country']}")
    if _b(c.get("adverse_media")):
        csc.append("Dubious reputation")
        hard_high = True
        why.append("Adverse media / dubious public reputation")

    if c.get("residency") == "NRI":
        csc.append("Non-resident")
        score += 15
        why.append("Non-resident client (+15)")
    nw = float(c.get("net_worth") or 0)
    if nw >= HNI_NET_WORTH:
        csc.append("High net-worth")
        score += 15
        why.append(f"Net worth Rs {nw / CRORE:.1f} crore (+15)")
    et = c.get("entity_type", "Individual")
    if et in {"Trust", "NGO", "Charity"}:
        csc.append("Trust / charity / NGO")
        score += 25
        why.append(f"{et}: check donors, beneficiaries and controlling persons (+25)")
    if et == "Company" and _b(c.get("family_shareholding")):
        csc.append("Close family shareholding")
        score += 15
        why.append("Company with close family shareholding; identify beneficial owners (+15)")
    if "non face-to-face" in str(c.get("onboarding", "")).lower():
        csc.append("Non face-to-face")
        score += 10
        why.append("Onboarded without in-person or video verification (+10)")

    inc = float(c.get("annual_income") or 0)
    turn = float(c.get("expected_turnover") or 0)
    if inc > 0 and turn > 10 * inc:
        score += 20
        why.append(f"Expected turnover {turn / inc:.0f}x declared income (+20)")
    if c.get("occupation") in {"Student", "Homemaker"} and turn > inc:
        score += 10
        why.append(f"{c['occupation']} expecting turnover above declared income (+10)")

    if hard_high or score >= 40:
        cat = "High"
    elif csc or score >= 20:
        cat = "Medium"
    else:
        cat = "Low"

    actions = {
        "High": ["Enhanced due diligence: verify source of funds and source of wealth",
                 "Senior management approval to open or continue the account",
                 "Closer transaction monitoring with lower alert thresholds"],
        "Medium": ["Collect supporting documents for the special-category trait",
                   "Standard monitoring; re-check at next periodic KYC update"],
        "Low": ["Standard due diligence and monitoring"],
    }[cat]
    if "PEP" in csc:
        actions.append("Apply PEP measures to family members and close associates as well")
    return CRCResult(c["client_id"], cat, score, csc, why or ["No risk factors found"],
                     actions, REVIEW_YEARS[cat])
