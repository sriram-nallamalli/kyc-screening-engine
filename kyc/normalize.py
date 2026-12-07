"""Name clean-up tuned for Indian and Arabic-origin names written in English.

The same person can show up as "Mohd. Rafeeq Shaik", "Muhammad Rafiq
Shaikh" or "Rafiq S. Mohammed" across a PAN card, a bank record and a
sanctions list. Exact matching misses all of these. This module removes
titles, folds common spelling variants to one form, and builds a looser
phonetic key for a second comparison.
"""
from __future__ import annotations

import re
import unicodedata

TITLES = {"mr", "mrs", "ms", "miss", "shri", "sri", "smt", "kumari", "km", "dr",
          "prof", "late", "sh", "master", "haji", "hajji"}

# spelling variants -> one canonical spelling
VARIANTS = {
    # Muhammad
    "mohammed": "muhammad", "mohammad": "muhammad", "mohamed": "muhammad",
    "muhammed": "muhammad", "mohamad": "muhammad", "mohd": "muhammad",
    "md": "muhammad", "mohmmad": "muhammad", "mahomed": "muhammad",
    # common surnames and given names
    "sheikh": "shaikh", "shaik": "shaikh", "shekh": "shaikh",
    "syed": "sayyed", "sayed": "sayyed", "sayyad": "sayyed", "saiyed": "sayyed",
    "chaudhary": "choudhary", "chaudhari": "choudhary", "chowdhury": "choudhary",
    "choudhury": "choudhary", "chaudhry": "choudhary", "chaudhuri": "choudhary",
    "hussain": "husain", "hussein": "husain", "husein": "husain",
    "rehman": "rahman", "rahaman": "rahman",
    "rasheed": "rashid", "rashied": "rashid",
    "yousuf": "yusuf", "yousef": "yusuf", "yusuf": "yusuf", "yosuf": "yusuf",
    "ahmad": "ahmed", "ahamed": "ahmed",
    "laxmi": "lakshmi", "luxmi": "lakshmi",
    "abdool": "abdul", "abdulla": "abdullah",
    "iqbaal": "iqbal", "ikbal": "iqbal",
    "khaan": "khan",
    "agarwal": "agrawal", "aggarwal": "agrawal", "agarwala": "agrawal",
    "srivastav": "srivastava", "shrivastava": "srivastava",
    "venkatesh": "venkatesh", "venkatesan": "venkatesan",
}

_PHONETIC = [
    (r"ph", "f"), (r"ee", "i"), (r"oo", "u"), (r"aa", "a"), (r"ii", "i"),
    (r"w", "v"), (r"q", "k"), (r"z", "j"), (r"th", "t"), (r"dh", "d"),
    (r"bh", "b"), (r"kh", "k"), (r"gh", "g"), (r"sh", "s"), (r"ch", "c"),
    (r"y$", "i"), (r"(.)\1", r"\1"),
]


def strip_accents(s: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", s) if not unicodedata.combining(c))


def tokens(name: str) -> list[str]:
    """Lower-case, drop punctuation and titles, fold spelling variants."""
    s = strip_accents(name).lower()
    s = re.sub(r"[^a-z\s]", " ", s)
    out = []
    for t in s.split():
        if t in TITLES:
            continue
        out.append(VARIANTS.get(t, t))
    # glued forms like "abdulrahman" -> "abdul rahman"
    split = []
    for t in out:
        if t.startswith("abdul") and len(t) > 6:
            split += ["abdul", VARIANTS.get(t[5:], t[5:])]
        else:
            split.append(t)
    return split


def phonetic(tok: str) -> str:
    s = tok
    for pat, rep in _PHONETIC:
        s = re.sub(pat, rep, s)
    return s


def clean(name: str) -> str:
    return " ".join(tokens(name))
