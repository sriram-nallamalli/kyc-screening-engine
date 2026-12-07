"""Fuzzy name matching with an explanation for every score.

Score = token-level Jaro-Winkler on cleaned names (and on a phonetic key),
with initials allowed to match full names and word order ignored. Date of
birth and nationality then nudge the score up or down, the way an analyst
would use secondary identifiers to clear or confirm a hit.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from .normalize import phonetic, tokens


def jaro_winkler(a: str, b: str, p: float = 0.1) -> float:
    if a == b:
        return 1.0
    la, lb = len(a), len(b)
    if not la or not lb:
        return 0.0
    rng = max(la, lb) // 2 - 1
    am, bm = [False] * la, [False] * lb
    m = 0
    for i, ca in enumerate(a):
        for j in range(max(0, i - rng), min(lb, i + rng + 1)):
            if not bm[j] and b[j] == ca:
                am[i] = bm[j] = True
                m += 1
                break
    if not m:
        return 0.0
    t, k = 0, 0
    for i in range(la):
        if am[i]:
            while not bm[k]:
                k += 1
            if a[i] != b[k]:
                t += 1
            k += 1
    jaro = (m / la + m / lb + (m - t / 2) / m) / 3
    pre = 0
    for x, y in zip(a[:4], b[:4]):
        if x != y:
            break
        pre += 1
    return jaro + pre * p * (1 - jaro)


INITIAL_CREDIT = 0.75  # an initial is evidence, not proof
TOKEN_FLOOR = 0.82     # below this, two words are treated as different words


def _tok_sim(x: str, y: str) -> float:
    if len(x) == 1 or len(y) == 1:  # initial vs full token
        return INITIAL_CREDIT if x[0] == y[0] else 0.0
    if min(len(x), len(y)) <= 3:  # short words: fuzzy scores are noise, need an exact hit
        return 1.0 if x == y or phonetic(x) == phonetic(y) else 0.0
    s = max(jaro_winkler(x, y), jaro_winkler(phonetic(x), phonetic(y)))
    return s if s >= TOKEN_FLOOR else 0.0


def _directional(src: list[str], dst: list[str]) -> tuple[float, list[tuple[str, str, float]]]:
    """Greedy best pairing of every token in src to a distinct token in dst."""
    pairs, used = [], set()
    cands = sorted(((_tok_sim(s, d), i, j) for i, s in enumerate(src) for j, d in enumerate(dst)),
                   reverse=True)
    done = set()
    for sim, i, j in cands:
        if i in done or j in used:
            continue
        done.add(i)
        used.add(j)
        pairs.append((src[i], dst[j], sim))
    for i, s in enumerate(src):
        if i not in done:
            pairs.append((s, "-", 0.0))
    w = [max(len(s), 2) for s, _, _ in pairs]
    return sum(p[2] * wi for p, wi in zip(pairs, w)) / sum(w), pairs


def name_score(a: str, b: str) -> tuple[float, list[tuple[str, str, float]]]:
    ta, tb = tokens(a), tokens(b)
    if not ta or not tb:
        return 0.0, []
    fwd, pairs = _directional(ta, tb)
    back, _ = _directional(tb, ta)
    # a list entry with an extra middle name should still match strongly
    score = 0.65 * max(fwd, back) + 0.35 * min(fwd, back)
    return 100 * score, pairs


@dataclass
class Hit:
    query: str
    list_name: str
    matched_on: str
    ref: str
    list_type: str
    name_score: float
    score: float
    decision: str
    reasons: list[str] = field(default_factory=list)


def decide(score: float, strong: float = 90, review: float = 80) -> str:
    if score >= strong:
        return "STRONG"
    if score >= review:
        return "REVIEW"
    return "CLEAR"


def screen(name: str, entries: list, dob_year: int | None = None,
           nationality: str | None = None, strong: float = 90, review: float = 80,
           top: int = 3, kind: str | None = None) -> list[Hit]:
    """kind='individual' or 'entity' limits the comparison to that type of list entry."""
    hits = []
    for e in entries:
        if kind and getattr(e, "kind", "individual") != kind:
            continue
        best, best_alias, best_pairs = 0.0, e.name, []
        for n in [e.name, *e.aliases]:
            s, pairs = name_score(name, n)
            if s > best:
                best, best_alias, best_pairs = s, n, pairs
        if best < review - 15:
            continue
        reasons = [f"'{x}' ~ '{y}' ({sim:.2f})" for x, y, sim in best_pairs]
        adj = 0.0
        if dob_year and e.dob_years:
            gap = min(abs(dob_year - y) for y in e.dob_years)
            if gap == 0:
                adj += 5
                reasons.append("birth year matches (+5)")
            elif gap > 2:
                adj -= 15
                reasons.append(f"birth year differs by {gap} years (-15)")
        if nationality and e.nationalities:
            if nationality.lower() in [n.lower() for n in e.nationalities]:
                adj += 3
                reasons.append("nationality matches (+3)")
            else:
                adj -= 5
                reasons.append("nationality differs (-5)")
        final = max(0.0, min(100.0, best + adj))
        hits.append(Hit(name, e.name, best_alias, e.ref, e.list_type, round(best, 1),
                        round(final, 1), decide(final, strong, review), reasons))
    hits.sort(key=lambda h: -h.score)
    return hits[:top]
