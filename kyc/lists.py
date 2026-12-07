"""Load watchlists.

`load_un_xml` reads the UN Security Council consolidated list in its
published XML layout (INDIVIDUAL / ENTITY records with FIRST_NAME,
SECOND_NAME..., aliases, dates of birth, nationality, REFERENCE_NUMBER).
The same loader works on the full list downloaded from the UN site and on
the small fictional sample in data/.

`load_csv` reads an in-house list such as a PEP list or the list of
persons designated under UAPA Section 51A, with columns:
name, aliases (semicolon-separated), dob_year, nationality, ref, list_type
"""
from __future__ import annotations

import csv
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field


@dataclass
class Entry:
    name: str
    ref: str
    list_type: str
    aliases: list[str] = field(default_factory=list)
    dob_years: list[int] = field(default_factory=list)
    nationalities: list[str] = field(default_factory=list)
    kind: str = "individual"


def _t(el, tag):
    x = el.find(tag)
    return (x.text or "").strip() if x is not None and x.text else ""


def load_un_xml(path) -> list[Entry]:
    root = ET.parse(path).getroot()
    out = []
    for ind in root.iter("INDIVIDUAL"):
        name = " ".join(p for p in (_t(ind, t) for t in
                        ["FIRST_NAME", "SECOND_NAME", "THIRD_NAME", "FOURTH_NAME"]) if p)
        aliases = [_t(a, "ALIAS_NAME") for a in ind.iter("INDIVIDUAL_ALIAS") if _t(a, "ALIAS_NAME")]
        years = []
        for d in ind.iter("INDIVIDUAL_DATE_OF_BIRTH"):
            y = _t(d, "YEAR") or _t(d, "DATE")[:4]
            if y.isdigit():
                years.append(int(y))
        nats = [v.text.strip() for n in ind.iter("NATIONALITY") for v in n.iter("VALUE") if v.text]
        out.append(Entry(name, _t(ind, "REFERENCE_NUMBER"), _t(ind, "UN_LIST_TYPE") or "UNSC",
                         aliases, years, nats))
    for ent in root.iter("ENTITY"):
        aliases = [_t(a, "ALIAS_NAME") for a in ent.iter("ENTITY_ALIAS") if _t(a, "ALIAS_NAME")]
        out.append(Entry(_t(ent, "FIRST_NAME"), _t(ent, "REFERENCE_NUMBER"),
                         _t(ent, "UN_LIST_TYPE") or "UNSC", aliases, kind="entity"))
    return out


def load_csv(path) -> list[Entry]:
    out = []
    with open(path, newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            out.append(Entry(
                name=r["name"], ref=r.get("ref", ""), list_type=r.get("list_type", "INTERNAL"),
                aliases=[a.strip() for a in r.get("aliases", "").split(";") if a.strip()],
                dob_years=[int(r["dob_year"])] if r.get("dob_year", "").isdigit() else [],
                nationalities=[r["nationality"]] if r.get("nationality") else []))
    return out
