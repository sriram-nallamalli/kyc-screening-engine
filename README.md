# kyc-screening-engine

Client due diligence checks for a securities broker or an insurer, under the Prevention of Money Laundering Act (PMLA), 2002:

1. **Name screening** against designated lists (UN Security Council consolidated list format) and a PEP list, tuned for Indian and Arabic-origin names written in English
2. **Client risk categorisation** into Low / Medium / High / Prohibited, using SEBI's Clients of Special Category
3. **Insurance red flags** on life policies: premium above income, third-party payers, free-look refunds to another account, early surrenders, and more

Every name, list entry and record in this repo is fictional.

![Report](docs/report.png)

**Full report:** `docs/index.html`

## Why name screening is the hard part

The same person can appear as "Mohd. Rafeeq Shaik" on a PAN card, "Md Rafiq Shaikh" in a bank record and "Muhammad Rafiq Shaikh" on a list. Exact matching misses all three. Loose fuzzy matching flags every "Rafiq Khan" in the client book. The matcher here tries to catch the first case without the second:

- Drops titles (Mr, Smt, Shri, Dr) and folds common spelling variants: Mohd/Md/Mohammed become muhammad, Shaik/Sheikh become shaikh, Chaudhari/Chowdhury become choudhary, Laxmi becomes lakshmi
- Compares word by word in any order, using Jaro-Winkler on the cleaned spelling and on a looser phonetic key (ee to i, w to v, ph to f, and so on)
- Lets an initial match a full name, but only for partial credit, so "A. R. Qureshi" goes to review rather than straight to a hit
- Treats short words and weak similarities as non-matches, so "Singh" doesn't half-match "Shipping"
- Uses birth year and nationality to confirm or clear: +5 if the birth year matches, -15 if it is more than 2 years off
- Screens individuals only against individual entries, and companies only against entities

Every hit shows why it scored the way it did:

```
$ python -m kyc name "A. R. Qureshi"
REVIEW   88.7  Abdul Rahman Qureshi  [FICT.002, FICTIONAL]
          'qureshi' ~ 'qureshi' (1.00)
          'r' ~ 'rahman' (0.75)
          'a' ~ 'abdul' (0.75)
```

## Benchmark

There are 160 variants of listed names (spelling, reordering, initials, missing middle name, typo, title plus capitals) and 136 different people. Many of the 136 share a first name or surname with a listed person, which is where false hits come from in practice.

| Method | Threshold | Recall | False hit rate |
|---|---|---|---|
| Exact match | 100 | 0% | 0% |
| Python `difflib` ratio | 80 | 60.0% | 1.5% |
| **This matcher** | **80** | **100%** | **0.7%** |
| This matcher | 90 | 75.6% | 0% |

Exact match scores 0% because every test case is spelt differently from the list by design. `difflib` fails completely on reordered names and initials. The one false hit at 80 is "Abdul Qureshi" against "Abdul Rahman Qureshi". An analyst should look at that one anyway.

The threshold is a policy choice. At 90, nothing benign gets flagged, but a quarter of real matches are missed. For designated-list screening, missing a true match is the costlier mistake, so the default review threshold is 80.

## Client risk categorisation

SEBI's AML/CFT master circular (June 6, 2024) asks each intermediary to set its own risk parameters and classify clients as low, medium or high risk (para 18(ii)). It lists Clients of Special Category that need enhanced due diligence (para 18(iii)). This project turns that into rules:

| Rule | Result |
|---|---|
| Strong match on a designated list | **Prohibited**: freeze, inform the UAPA Central Nodal Officer without delay, file an STR |
| PEP (or family/close associate), FATF call-for-action country, adverse media | **High**, always |
| NRI +15, HNI +15, trust/charity/NGO +25, company with close family shareholding +15, non face-to-face +10 | Score |
| Expected turnover > 10x income +20; student/homemaker expecting turnover above income +10; possible list match +25 | Score |
| Score 40+ is High. Any special category, or score 20+, is Medium. Otherwise Low | |

Video KYC counts as face-to-face, as the circular says. High-risk clients get source-of-funds/source-of-wealth checks, senior management approval (required for PEPs under para 20(ii)), and closer monitoring.

The FATF list in `kyc/crc.py` reflects the 30 October 2026 statement (DPRK, Iran, Myanmar). Update it after each FATF plenary.

## Insurance red flags

Insurers are reporting entities under PMLA and follow IRDAI's Master Guidelines on AML/CFT, 2022. The laundering route in life insurance is usually: pay a large premium with dirty money, then get a clean refund back.

| Code | Red flag |
|---|---|
| I01 | Premium above declared annual income |
| I02 | Premium paid by an unrelated third party |
| I03 | Free-look cancellation with refund to a different account |
| I04 | Early surrender of a single-premium policy (under 12 months) |
| I05 | Policy assigned to an unrelated third party |
| I06 | 3+ nominee or address changes within 6 months |
| I07 | Premium overpaid, then refund requested |
| I08 | Policy loan within 6 months of issue |

A parent paying an adult child's premium does not count as third-party payment.

## Results on the sample data

142 clients and 100 policies, with planted cases:

- 11 screening hits: 8 designated-list matches as STRONG, 1 borderline as REVIEW, 2 PEPs. Zero false hits
- A client named "Rafiq Shaikh" born 1996 is correctly cleared against the listed "Muhammad Rafiq Shaikh" born 1971
- All 10 special-category clients come out Medium or High
- All 9 planted policy red flags are caught, and the parent-paid policy is not flagged

## Run it

```bash
pip install -r requirements.txt
python -m kyc batch --out output                     # screening + risk + insurance -> output/report.html
python -m kyc name "Mohd. Rafeeq Shaik" --dob 1971   # screen one name
python -m kyc bench                                  # matcher benchmark
python -m pytest -q                                  # 20 tests
python -m kyc.sample                                 # rebuild the fictional data
```

To screen against the real UN list, download the English XML of the UN Security Council Consolidated List (hosted on scsanctions.un.org) and pass it with `--list path/to/consolidated.xml`.

## Layout

```
kyc/
  normalize.py   titles, spelling variants, phonetic key
  match.py       Jaro-Winkler, token matching, initials, birth year/nationality, decisions
  lists.py       UN consolidated XML loader, CSV loader for PEP / UAPA lists
  crc.py         client risk categorisation
  insurance.py   policy red flags
  evaluate.py    benchmark vs exact match and difflib
  report.py      HTML report
  sample.py      fictional list, PEPs, clients, policies, name variants
data/            generated fictional data
tests/           20 tests
```

## References

- Prevention of Money Laundering Act, 2002, and PML (Maintenance of Records) Rules, 2005
- SEBI Master Circular SEBI/HO/MIRSD/MIRSDSECFATF/P/CIR/2024/78, June 6, 2024: para 18 (risk categories, Clients of Special Category), para 20 (PEPs), paras 54-70 (designated lists, UAPA Section 51A), paras 40 and 75 (no tipping off)
- IRDAI Master Guidelines on AML/CFT, 2022 (IRDAI/IID/GDL/MISC/160/8/2022, 1 August 2022)
- FATF, High-Risk Jurisdictions subject to a Call for Action, 30 October 2026

## Limits

- The UN XML loader follows the published layout and was tested on the fictional sample. Check it against a fresh download before relying on it.
- The variant map covers common Indian and Arabic-origin spellings, not every script or region. Names written in Devanagari or Arabic script need transliteration first.
- Real screening also uses addresses, ID numbers and other identifiers. This uses name, birth year and nationality only.

This is a learning project. It is not legal advice and not a production screening system.
