"""Build fictional test data: a designated list, a PEP list, clients and policies.

Every person and organisation here is invented. Reference numbers start
with FICT so nobody mistakes this for the real UN list.
"""
from __future__ import annotations

import csv
import random
from pathlib import Path
from xml.sax.saxutils import escape

LIST_PEOPLE = [  # name, aliases, birth year, nationality
    ("Muhammad Rafiq Shaikh", ["Rafiq Bhai"], 1971, "India"),
    ("Abdul Rahman Qureshi", ["Abu Hamza Qureshi"], 1965, "Pakistan"),
    ("Imtiaz Ahmed Lone", [], 1980, "India"),
    ("Yusuf Karim Patel", ["Yusuf Bhai"], 1974, "India"),
    ("Tariq Husain Mir", [], 1983, "India"),
    ("Salim Abbas Choudhary", [], 1969, "Pakistan"),
    ("Nadeem Iqbal Sayyed", [], 1977, "India"),
    ("Farooq Rashid Malik", ["Farooq Sahib"], 1962, "Pakistan"),
    ("Zafar Ali Ansari", [], 1985, "India"),
    ("Kamaluddin Siddiqui", ["Kamal Siddiqui"], 1970, "Bangladesh"),
    ("Javed Noor Bhat", [], 1981, "India"),
    ("Rajinder Pal Gill", [], 1966, "Canada"),
    ("Harjit Singh Dhillon", [], 1972, "India"),
    ("Kanagaraj Thevan", [], 1975, "Sri Lanka"),
    ("Devendra Nath Tiwari", [], 1969, "India"),
    ("Sanjay Pratap Rathore", [], 1980, "India"),
    ("Viktor Sergeyevich Orlov", ["Viktor Orloff"], 1958, "Russia"),
    ("Chen Wei Liang", [], 1976, "China"),
    ("Omar Khalid Al-Haddad", ["Abu Khalid"], 1984, "Yemen"),
    ("Hassan Mahmoud Darwish", [], 1979, "Syria"),
    ("Ibrahim Musa Abubakar", [], 1982, "Nigeria"),
    ("Ali Reza Tehrani", [], 1971, "Iran"),
    ("Kim Chol Su", [], 1967, "DPRK"),
    ("Ahmed Shah Noorzai", [], 1960, "Afghanistan"),
    ("Bilal Asif Rana", [], 1988, "Pakistan"),
    ("Shabbir Husain Bohra", [], 1964, "India"),
    ("Elena Petrovna Volkova", [], 1983, "Russia"),
    ("Mustafa Jamal Rahimi", [], 1978, "Afghanistan"),
]
LIST_ENTITIES = [("Crescent Star Trading LLC", ["Crescent Star General Trading"]),
                 ("Noorani Relief Foundation", ["NRF"]),
                 ("Blue Lotus Exports Pvt Ltd", []),
                 ("Eastern Horizon Shipping Co", ["EH Shipping"])]

PEPS = [("Ramesh Chandra Joshi", "Member of Legislative Assembly", 1961),
        ("Sunita Devi Yadav", "Member of Parliament", 1968),
        ("Arvind Kumar Menon", "Senior IAS officer", 1972),
        ("Prakash Rao Deshmukh", "State Minister", 1958),
        ("Fatima Begum Ansari", "Mayor", 1975),
        ("Gopal Krishna Iyer", "Judge, High Court", 1963),
        ("Manoj Singh Thakur", "Director, state PSU", 1970),
        ("Kavita Reddy", "Spouse of a Member of Parliament", 1974)]

FIRST = ["Aarav", "Vivek", "Ananya", "Priya", "Rahul", "Sneha", "Arjun", "Kavya", "Rohit",
         "Neha", "Karthik", "Divya", "Amit", "Pooja", "Suresh", "Lakshmi", "Imran", "Sana",
         "Faisal", "Ayesha", "Gurpreet", "Simran", "Joseph", "Mary", "Naveen", "Deepa",
         "Rafiq", "Ahmed", "Yusuf", "Anil", "Harjit", "Salim"]
LAST = ["Sharma", "Iyer", "Reddy", "Patel", "Nair", "Gupta", "Khan", "Singh", "Das", "Menon",
        "Rao", "Joshi", "Fernandes", "Mehta", "Shaikh", "Qureshi", "Ansari", "Malik", "Verma",
        "Choudhary", "Siddiqui", "Bhat", "Gill", "Tiwari", "Rathore", "Kulkarni"]


def write_un_xml(path: Path) -> None:
    rows = ['<?xml version="1.0" encoding="UTF-8"?>',
            "<!-- FICTIONAL TEST DATA. Same layout as the UN Security Council consolidated "
            "list XML. None of these people or entities are real. -->",
            '<CONSOLIDATED_LIST dateGenerated="2026-12-01T00:00:00">', "<INDIVIDUALS>"]
    for i, (name, aliases, year, nat) in enumerate(LIST_PEOPLE, 1):
        parts = name.split()
        tags = ["FIRST_NAME", "SECOND_NAME", "THIRD_NAME", "FOURTH_NAME"]
        rows.append("<INDIVIDUAL>")
        rows.append(f"<DATAID>{900000 + i}</DATAID>")
        rows += [f"<{t}>{escape(p)}</{t}>" for t, p in zip(tags, parts)]
        rows.append("<UN_LIST_TYPE>FICTIONAL</UN_LIST_TYPE>")
        rows.append(f"<REFERENCE_NUMBER>FICT.{i:03d}</REFERENCE_NUMBER>")
        rows.append(f"<NATIONALITY><VALUE>{nat}</VALUE></NATIONALITY>")
        for a in aliases:
            rows.append(f"<INDIVIDUAL_ALIAS><QUALITY>Good</QUALITY><ALIAS_NAME>{escape(a)}"
                        f"</ALIAS_NAME></INDIVIDUAL_ALIAS>")
        rows.append(f"<INDIVIDUAL_DATE_OF_BIRTH><TYPE_OF_DATE>APPROXIMATELY</TYPE_OF_DATE>"
                    f"<YEAR>{year}</YEAR></INDIVIDUAL_DATE_OF_BIRTH>")
        rows.append("</INDIVIDUAL>")
    rows += ["</INDIVIDUALS>", "<ENTITIES>"]
    for i, (name, aliases) in enumerate(LIST_ENTITIES, 1):
        rows.append("<ENTITY>")
        rows.append(f"<FIRST_NAME>{escape(name)}</FIRST_NAME>")
        rows.append("<UN_LIST_TYPE>FICTIONAL</UN_LIST_TYPE>")
        rows.append(f"<REFERENCE_NUMBER>FICT.E{i:02d}</REFERENCE_NUMBER>")
        for a in aliases:
            rows.append(f"<ENTITY_ALIAS><ALIAS_NAME>{escape(a)}</ALIAS_NAME></ENTITY_ALIAS>")
        rows.append("</ENTITY>")
    rows += ["</ENTITIES>", "</CONSOLIDATED_LIST>"]
    path.write_text("\n".join(rows) + "\n")


def write_pep_csv(path: Path) -> None:
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["name", "aliases", "dob_year", "nationality", "ref", "list_type", "position"])
        for i, (n, pos, y) in enumerate(PEPS, 1):
            w.writerow([n, "", y, "India", f"PEP.{i:03d}", "PEP", pos])


# ---------- name variants used for planted clients and the benchmark ----------
ALT = {"muhammad": ["Mohd.", "Mohammed", "Md"], "shaikh": ["Shaik", "Sheikh"],
       "rafiq": ["Rafeeq", "Rafik"], "rahman": ["Rehman"], "abdul": ["Abdool"],
       "ahmed": ["Ahmad"], "imtiaz": ["Imtiyaz"], "yusuf": ["Yousuf", "Yousef"],
       "husain": ["Hussain", "Hussein"], "choudhary": ["Chaudhry", "Chowdhury"],
       "sayyed": ["Syed", "Sayed"], "iqbal": ["Ikbal"], "farooq": ["Farook", "Faruq"],
       "rashid": ["Rasheed"], "harjit": ["Harjeet"], "rajinder": ["Rajendra", "Rajindar"],
       "javed": ["Jawed"], "zafar": ["Zafer"], "devendra": ["Devender"], "viktor": ["Victor"],
       "sergeyevich": ["Sergeevich"], "tariq": ["Tarik"], "noorzai": ["Nurzai"],
       "kamaluddin": ["Kamal Uddin", "Kamaludin"], "mustafa": ["Mustapha", "Mostafa"]}


def variant(name: str, rng: random.Random, kind: str) -> str:
    parts = name.split()
    if kind == "spelling":
        out = [rng.choice(ALT[p.lower()]) if p.lower() in ALT else p for p in parts]
        if out == parts:  # nothing to swap: double a vowel
            p = rng.randrange(len(parts))
            out[p] = out[p].replace("i", "ee", 1) if "i" in out[p] else out[p] + "h"
        return " ".join(out)
    if kind == "reorder":
        return " ".join(parts[-1:] + parts[:-1])
    if kind == "initials" and len(parts) >= 3:
        return f"{parts[0][0]}. {parts[1][0]}. {parts[-1]}"
    if kind == "drop_middle" and len(parts) >= 3:
        return f"{parts[0]} {parts[-1]}"
    if kind == "typo":
        p = rng.randrange(len(parts))
        w = parts[p]
        if len(w) > 3:
            i = rng.randrange(1, len(w) - 2)
            w = w[:i] + w[i + 1] + w[i] + w[i + 2:]
        parts[p] = w
        return " ".join(parts)
    if kind == "title":
        return "Mr. " + name.upper()
    return name


def benchmark_set(seed: int = 7):
    """Positives: variants of list names. Negatives: different people who share
    a surname or first name with a listed person, plus ordinary names."""
    rng = random.Random(seed)
    pos = []
    for name, _, year, nat in LIST_PEOPLE:
        for kind in ["spelling", "reorder", "initials", "drop_middle", "typo", "title"]:
            v = variant(name, rng, kind)
            if v != name or kind == "title":
                pos.append((v, name, kind))
    neg = []
    for name, _, _, _ in LIST_PEOPLE:
        parts = name.split()
        neg.append((f"{rng.choice(FIRST)} {parts[-1]}", None, "same_surname"))
        neg.append((f"{parts[0]} {rng.choice(LAST)}", None, "same_first_name"))
    for _ in range(80):
        neg.append((f"{rng.choice(FIRST)} {rng.choice(FIRST)} {rng.choice(LAST)}", None, "random"))
    # drop any "negative" that happens to equal a listed name after cleaning
    from .normalize import clean
    listed = {clean(n) for n, *_ in LIST_PEOPLE}
    neg = [n for n in neg if clean(n[0]) not in listed]
    return pos, neg


# ---------- synthetic clients and insurance policies ----------
def write_clients(path: Path, seed: int = 11) -> None:
    rng = random.Random(seed)
    rows = []

    def base(i, name, **kw):
        r = dict(client_id=f"K{5000 + i}", name=name, dob_year=rng.randint(1955, 2004),
                 nationality="India", residency="Resident", country="India",
                 entity_type="Individual", occupation=rng.choice(
                     ["Salaried", "Salaried", "Professional", "Business", "Student", "Retired",
                      "Homemaker", "Self-employed"]),
                 annual_income=rng.choice([3, 6, 9, 15, 25, 40, 80]) * 100_000,
                 net_worth=0, expected_turnover=0, onboarding="Video KYC",
                 adverse_media=False, family_shareholding=False, self_declared_pep=False,
                 truth="")
        r["net_worth"] = r["annual_income"] * rng.uniform(1, 6)
        r["expected_turnover"] = r["annual_income"] * rng.uniform(0.2, 2)
        r.update(kw)
        return r

    i = 0
    for _ in range(120):
        rows.append(base(i, f"{rng.choice(FIRST)} {rng.choice(LAST)}"))
        i += 1
    # planted list matches (spelling, reorder, initials...) with matching birth year
    planted = [(0, "spelling"), (1, "spelling"), (2, "spelling"), (3, "drop_middle"),
               (12, "spelling"), (16, "drop_middle"), (7, "reorder"), (5, "initials")]
    for idx, kind in planted:
        n, _, y, nat = LIST_PEOPLE[idx]
        rows.append(base(i, variant(n, rng, kind), dob_year=y, nationality=nat,
                         truth=f"LIST:FICT.{idx + 1:03d}"))
        i += 1
    # borderline: middle name missing, birth year one year off -> analyst review
    rows.append(base(i, "Tariq Mir", dob_year=1984, truth="LIST:FICT.005"))
    i += 1
    # same name as a listed person but clearly a different person (birth year far off)
    rows.append(base(i, "Rafiq Shaikh", dob_year=1996, occupation="Student",
                     truth="NAMESAKE"))
    i += 1
    # PEPs: one on the list under a variant spelling, one self-declared
    rows.append(base(i, "Ramesh Chandra Joshee", dob_year=1961, occupation="Politician",
                     annual_income=30 * 100_000, truth="PEP:PEP.001"))
    i += 1
    rows.append(base(i, "Kavitha Reddy", dob_year=1974, self_declared_pep=True,
                     truth="PEP:PEP.008"))
    i += 1
    # Clients of Special Category without list matches
    specials = [
        dict(residency="NRI", country="United Arab Emirates", occupation="Salaried"),
        dict(residency="NRI", country="Iran", occupation="Business"),
        dict(entity_type="Trust", occupation="Charitable trust", annual_income=50 * 100_000),
        dict(entity_type="NGO", occupation="NGO", annual_income=20 * 100_000),
        dict(entity_type="Company", occupation="Pvt Ltd company", family_shareholding=True,
             annual_income=5 * 10_000_000),
        dict(onboarding="Digital (non face-to-face)", occupation="Self-employed"),
        dict(adverse_media=True, occupation="Business"),
        dict(net_worth=12 * 10_000_000, annual_income=2 * 10_000_000, occupation="Business"),
        dict(occupation="Student", annual_income=1 * 100_000, expected_turnover=40 * 100_000),
        dict(occupation="Homemaker", annual_income=0.5 * 100_000, expected_turnover=25 * 100_000),
    ]
    for kw in specials:
        rows.append(base(i, f"{rng.choice(FIRST)} {rng.choice(LAST)}", truth="CSC", **kw))
        i += 1
    rng.shuffle(rows)
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        for r in rows:
            r["net_worth"] = round(r["net_worth"])
            r["expected_turnover"] = round(r["expected_turnover"])
            w.writerow(r)


def write_policies(path: Path, clients_path: Path, seed: int = 13) -> None:
    rng = random.Random(seed)
    with open(clients_path) as f:
        clients = list(csv.DictReader(f))
    people = [c for c in clients if c["entity_type"] == "Individual"]
    rows = []
    for k, c in enumerate(rng.sample(people, 100)):
        inc = float(c["annual_income"])
        product = rng.choice(["Term", "Term", "Endowment", "ULIP", "Single Premium ULIP"])
        prem = inc * (rng.uniform(0.01, 0.04) if product == "Term" else rng.uniform(0.05, 0.25))
        rows.append(dict(policy_id=f"P{70000 + k}", client_id=c["client_id"], product=product,
                         premium=round(prem), single_premium=product.startswith("Single"),
                         payer="Self", months_in_force=rng.randint(6, 60),
                         free_look_cancel=False, refund_to_other_account=False,
                         surrendered=False, assigned_to_unrelated=False,
                         nominee_changes_6m=0, address_changes_6m=0,
                         overpaid_then_refund=False, loan_month=""))
    # plant red flags
    def plant(k, **kw):
        rows[k].update(kw)
        rows[k]["truth"] = "FLAG"

    for r in rows:
        r["truth"] = ""
    inc_of = {c["client_id"]: float(c["annual_income"]) for c in clients}
    plant(0, product="Single Premium ULIP", single_premium=True,
          premium=round(inc_of[rows[0]["client_id"]] * 4))
    plant(1, payer="Unrelated third party")
    plant(2, free_look_cancel=True, refund_to_other_account=True, months_in_force=0)
    plant(3, product="Single Premium ULIP", single_premium=True, surrendered=True,
          months_in_force=7, premium=round(inc_of[rows[3]["client_id"]] * 1.5))
    plant(4, assigned_to_unrelated=True)
    plant(5, nominee_changes_6m=3, address_changes_6m=2)
    plant(6, overpaid_then_refund=True)
    plant(7, loan_month=3, product="Endowment")
    plant(8, payer="Unrelated third party", premium=round(inc_of[rows[8]["client_id"]] * 1.2))
    # benign look-alike: parent pays premium for adult child (related payer)
    rows[9]["payer"] = "Parent"
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def build_all(folder="data") -> None:
    p = Path(folder)
    p.mkdir(exist_ok=True)
    write_un_xml(p / "sample_designated_list.xml")
    write_pep_csv(p / "sample_pep_list.csv")
    write_clients(p / "clients.csv")
    write_policies(p / "policies.csv", p / "clients.csv")


if __name__ == "__main__":
    build_all()
