from pathlib import Path

import pytest

from kyc.crc import categorise
from kyc.evaluate import run
from kyc.insurance import check_policy
from kyc.lists import load_csv, load_un_xml
from kyc.match import jaro_winkler, name_score, screen
from kyc.normalize import clean

DATA = Path(__file__).resolve().parent.parent / "data"


@pytest.fixture(scope="module")
def lists():
    return load_un_xml(DATA / "sample_designated_list.xml")


def test_jaro_winkler_known_value():
    assert round(jaro_winkler("martha", "marhta"), 3) == 0.961


@pytest.mark.parametrize("a,b", [
    ("Mohd. Rafeeq Shaik", "Muhammad Rafiq Shaikh"),
    ("Syed Nadeem Iqbal", "Nadeem Iqbal Sayyed"),
    ("Abdulrehman Qureshi", "Abdul Rahman Qureshi"),
    ("Mr. HARJEET SINGH DHILLON", "Harjit Singh Dhillon"),
])
def test_variants_score_high(a, b):
    assert name_score(a, b)[0] >= 90


def test_clean_drops_titles_and_folds_spellings():
    assert clean("Smt. Laxmi Chaudhari") == "lakshmi choudhary"


def test_unrelated_people_sharing_one_word_do_not_match(lists):
    assert screen("Rafiq Khan", lists) == []
    assert screen("Salim Malik", lists) == []


def test_initials_alone_go_to_review_not_strong(lists):
    h = screen("A. R. Qureshi", lists)[0]
    assert h.list_name == "Abdul Rahman Qureshi" and h.decision == "REVIEW"


def test_birth_year_clears_a_namesake(lists):
    assert screen("Rafiq Shaikh", lists, dob_year=1971)[0].decision in {"REVIEW", "STRONG"}
    assert screen("Rafiq Shaikh", lists, dob_year=1996)[0].decision == "CLEAR"


def test_people_are_not_matched_to_companies(lists):
    assert screen("Neha Singh", lists, kind="individual") == []


def test_un_xml_loader_reads_aliases_and_entities(lists):
    first = lists[0]
    assert first.ref == "FICT.001" and "Rafiq Bhai" in first.aliases and first.dob_years == [1971]
    assert any(e.kind == "entity" for e in lists)


def test_pep_csv_loader():
    peps = load_csv(DATA / "sample_pep_list.csv")
    assert peps[0].list_type == "PEP"


BASE = dict(client_id="X", residency="Resident", country="India", entity_type="Individual",
            occupation="Salaried", annual_income=900000, net_worth=2000000,
            expected_turnover=500000, onboarding="Video KYC", adverse_media="False",
            family_shareholding="False", self_declared_pep="False")


def test_crc_low_for_plain_salaried_client():
    assert categorise(BASE).category == "Low"


def test_crc_pep_is_high_and_needs_senior_approval():
    r = categorise(BASE, pep_hit=True)
    assert r.category == "High"
    assert any("Senior management" in a for a in r.actions)


def test_crc_strong_list_match_is_prohibited():
    assert categorise(BASE, "STRONG").category == "Prohibited"


def test_crc_nri_is_at_least_medium():
    assert categorise({**BASE, "residency": "NRI"}).category == "Medium"


def test_crc_video_kyc_is_not_non_face_to_face():
    assert "Non face-to-face" not in categorise(BASE).csc


def test_insurance_flags():
    p = dict(policy_id="P1", client_id="X", premium=1500000, payer="Unrelated third party",
             single_premium="True", surrendered="True", months_in_force=5,
             free_look_cancel="False", refund_to_other_account="False",
             assigned_to_unrelated="False", nominee_changes_6m=0, address_changes_6m=0,
             overpaid_then_refund="False", loan_month="")
    codes = {h["code"] for h in check_policy(p, annual_income=1000000)}
    assert codes == {"I01", "I02", "I04"}


def test_parent_paying_premium_is_not_flagged():
    p = dict(policy_id="P2", client_id="X", premium=50000, payer="Parent", single_premium="False",
             surrendered="False", months_in_force=20, free_look_cancel="False",
             refund_to_other_account="False", assigned_to_unrelated="False",
             nominee_changes_6m=0, address_changes_6m=0, overpaid_then_refund="False",
             loan_month="")
    assert check_policy(p, 600000) == []


def test_benchmark_recall_and_false_hits(lists):
    t = run(lists)["table"]
    row = t[(t.method == "This matcher") & (t.threshold == 80)].iloc[0]
    assert row.recall >= 0.98 and row.false_hit_rate <= 0.02
