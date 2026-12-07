"""Benchmark the matcher against two simpler baselines on labelled name variants."""
from __future__ import annotations

import difflib

import pandas as pd

from .lists import Entry
from .match import screen
from .sample import benchmark_set


def _exact(q: str, entries: list[Entry]):
    qn = " ".join(q.lower().split())
    for e in entries:
        if qn in [" ".join(n.lower().split()) for n in [e.name, *e.aliases]]:
            return e.name, 100.0
    return None, 0.0


def _difflib(q: str, entries: list[Entry]):
    best, who = 0.0, None
    for e in entries:
        for n in [e.name, *e.aliases]:
            r = difflib.SequenceMatcher(None, q.lower(), n.lower()).ratio() * 100
            if r > best:
                best, who = r, e.name
    return who, best


def _ours(q: str, entries: list[Entry]):
    h = screen(q, entries, top=1)
    return (h[0].list_name, h[0].score) if h else (None, 0.0)


def run(entries: list[Entry], thresholds=(75, 80, 85, 90)) -> dict:
    pos, neg = benchmark_set()
    methods = {"Exact match": (_exact, [100]),
               "difflib ratio": (_difflib, list(thresholds)),
               "This matcher": (_ours, list(thresholds))}
    rows, by_kind = [], []
    for label, (fn, ths) in methods.items():
        p = [(fn(v, entries), n, k) for v, n, k in pos]
        ng = [fn(v, entries) for v, _, _ in neg]
        for th in ths:
            caught = [(who == n and s >= th) for (who, s), n, _ in p]
            fh = sum(s >= th for _, s in ng)
            rows.append(dict(method=label, threshold=th, recall=sum(caught) / len(p),
                             false_hit_rate=fh / len(ng), false_hits=fh))
            if label != "Exact match" and th == 80 or label == "Exact match":
                kinds = pd.DataFrame([(k, c) for (_, _, k), c in zip(p, caught)],
                                     columns=["variant", "caught"])
                for k, g in kinds.groupby("variant"):
                    by_kind.append(dict(method=label, variant=k, recall=g.caught.mean()))
    return dict(table=pd.DataFrame(rows), by_kind=pd.DataFrame(by_kind),
                n_pos=len(pos), n_neg=len(neg))
