"""
Stage 3, work item 2: score core cortico-cortical connections against Markov et al.
2014 (Cereb Cortex 24:17), Table S6, under the locked matching table
(brain/area_map.py, lock commit d1bf38c) and the pre-registered rules in HANDOFF.md.

Input : brain_sim/_runs/stage3/markov/s6_rows.json (parsed Table S6, one row per
        injection x source area; validated: 29 targets, 39 injections, 91 names,
        1,615 pathways, FLNe sums to 1 per injection).
Output: brain_sim/_runs/stage3/score_markov.json (raw) and a printed summary.

Rules implemented (HANDOFF "Stage 3 — pre-registration" and later sections):
* testable pair = (source area in the source region's mapping, injected target
  area in the target region's mapping), ipsilateral only, same-area pairs dropped;
  crossed connections are not testable;
* per-injection values (3b): connected = labelled in >= 1 injection of the
  target; primary strength = arithmetic mean over the target's injections,
  absent counted as 0; Markov's geometric mean (present only) and
  "present in all injections" are reported alongside;
* outcome: supported (any pair > 0); contradicted (>= 3 pairs, all 0);
  "absent, <3 pairs" (1-2 pairs, all 0); not tested (0 pairs). Partial
  coverage (Hippocampus) turns a missing connection into "not tested";
* weak-only flag: supported and strongest primary strength < 1e-4;
* indirect via X (X in UNMATCHED_AREAS only): when the outcome is contradicted,
  absent (<3) or weak-only, X qualifies if both legs reach 1e-4 (source-region
  area -> X with X injected; X -> injected target-region area); if one leg is
  untestable, "possibly indirect via X (leg untested)" when the testable leg
  reaches 1e-4; all qualifying X are listed;
* existence level from Markov = A (direct primate tracer), capped by mapping
  confidence (7a: supported -> best min(conf) over connected pairs; contradicted
  -> lowest conf over tested pairs) and by the human-specific cap B
  (Broca, Wernicke). Direction inherits the existence level. Sign is not given
  by tracer data and is not scored here;
* double scoring: everything is repeated with SENSITIVITY_SET removed; changes
  are split into "outcome changed" (outcome category, weak-only flag or indirect
  label, other than a change to not tested) and "became untested";
* base rate (descriptive): the same rules on every testable ordered pair of
  core cortical regions with no same-side atlas edge;
* reverse check: add candidates = non-atlas pairs with >= 3 testable pairs,
  strongest >= 1e-4 and fraction connected at >= 1e-4 of at least 0.5 (our
  pre-set cutoff), in both versions; one-sided candidates are mapping-sensitive.
"""
from __future__ import annotations

import json
import statistics
import sys
from collections import defaultdict
from math import exp, log
from pathlib import Path

from brain import area_map as am
from brain_sim.core import build_sim_graph

ROOT = Path(__file__).resolve().parents[2]
IN = ROOT / "brain_sim/_runs/stage3/markov/s6_rows.json"
OUT = ROOT / "brain_sim/_runs/stage3/score_markov.json"

ALIAS = {"8l": "8L", "ENTO": "ENTORHINAL", "PERI": "PERIRHINAL", "PIRI": "PIRIFORM",
         "POLE": "TEMPORAL_POLE", "SUB": "SUBICULUM", "Core": "CORE"}
WEAK = 1e-4
HUMAN_SPECIFIC = {"Broca", "Wernicke"}
PARTIAL = {"Hippocampus"}
RANK = {"A": 3, "B": 2, "C": 1}
UNMATCHED = [a for areas, _r in am.UNMATCHED_AREAS.values() for a in areas]


def load():
    rows = json.load(open(IN))["rows"]
    inj = defaultdict(set)                 # target -> set of cases
    val = defaultdict(dict)                # (src, tgt) -> {case: flne}
    for r in rows:
        s, t = ALIAS.get(r["source"], r["source"]), ALIAS.get(r["target"], r["target"])
        inj[t].add(r["case"])
        val[(s, t)][r["case"]] = r["flne"]
    return inj, val


def pair_stats(inj, val, s, t):
    cases = sorted(inj[t])
    v = [val.get((s, t), {}).get(c, 0.0) for c in cases]
    present = [x for x in v if x > 0]
    return {
        "n_injections": len(cases),
        "connected": bool(present),
        "primary": sum(v) / len(v),
        "geomean_present": exp(sum(log(x) for x in present) / len(present)) if present else 0.0,
        "present_all": len(present) == len(v),
    }


def conf(region, area):
    return am.CORTICAL_AREA_MAP[region][0][area]


def score(inj, val, a, b, kind, drop=False):
    rec = {"source": a, "target": b, "kind": kind}
    if kind == "cross":
        rec.update(outcome="not tested", reason="crossed (Markov counts ipsilateral sources only)", n_pairs=0)
        return rec
    sa = dict(am.CORTICAL_AREA_MAP[a][0]); sb = dict(am.CORTICAL_AREA_MAP[b][0])
    if drop:
        for x in am.SENSITIVITY_SET.get(a, ()): sa.pop(x, None)
        for y in am.SENSITIVITY_SET.get(b, ()): sb.pop(y, None)
    pairs = [(x, y) for x in sa for y in sb if y in inj and x != y]
    rec["n_pairs"] = len(pairs)
    if not pairs:
        rec.update(outcome="not tested", reason="no injected target area in the mapping")
        return rec
    st = {f"{x}->{y}": pair_stats(inj, val, x, y) for x, y in pairs}
    prim = [s["primary"] for s in st.values()]
    conn = [s["primary"] for s in st.values() if s["connected"]]
    rec.update(
        frac_connected_gt0=len(conn) / len(prim),
        frac_connected_ge1e4=sum(p >= WEAK for p in prim) / len(prim),
        strongest=max(prim),
        median_connected=statistics.median(conn) if conn else 0.0,
        median_all=statistics.median(prim),
        strongest_pair=max(st, key=lambda k: st[k]["primary"]),
        pairs=st,
    )
    if conn:
        out = "supported"
    elif len(pairs) >= 3:
        out = "contradicted"
    else:
        out = "absent, <3 pairs"
    if out != "supported" and (a in PARTIAL or b in PARTIAL):
        out = "not tested"; rec["reason"] = "partial coverage (subiculum only)"
    rec["outcome"] = out
    rec["weak_only"] = out == "supported" and rec["strongest"] < WEAK
    # indirect via X
    rec["indirect"] = []
    if out in ("contradicted", "absent, <3 pairs") or rec["weak_only"]:
        for X in UNMATCHED:
            leg1 = max((pair_stats(inj, val, x, X)["primary"] for x in sa if x != X), default=0.0) if X in inj else None
            tb = [y for y in sb if y in inj and y != X]
            leg2 = max((pair_stats(inj, val, X, y)["primary"] for y in tb), default=0.0) if tb else None
            if leg1 is not None and leg2 is not None:
                if leg1 >= WEAK and leg2 >= WEAK:
                    rec["indirect"].append({"X": X, "leg1": leg1, "leg2": leg2, "label": "indirect via X"})
            else:
                tested = leg1 if leg1 is not None else leg2
                if tested is not None and tested >= WEAK:
                    rec["indirect"].append({"X": X, "leg1": leg1, "leg2": leg2,
                                            "label": "possibly indirect via X (leg untested)"})
    # 7b: the label replaces absent / contradicted (weak-only keeps "supported" plus the label)
    rec["direct_outcome"] = out
    if out in ("contradicted", "absent, <3 pairs") and rec["indirect"]:
        if any(i["label"] == "indirect via X" for i in rec["indirect"]):
            out = "indirect via X"
        else:
            out = "possibly indirect via X (leg untested)"
        rec["outcome"] = out
    # level with caps
    if out == "supported":
        cap = max((min(RANK[conf(a, k.split("->")[0])], RANK[conf(b, k.split("->")[1])])
                   for k, s in st.items() if s["connected"]))
    elif out in ("contradicted", "indirect via X", "possibly indirect via X (leg untested)"):
        cap = min(min(RANK[conf(a, x)], RANK[conf(b, y)]) for x, y in pairs)
    else:
        cap = None
    if cap is not None:
        lvl = min(RANK["A"], cap)
        if a in HUMAN_SPECIFIC or b in HUMAN_SPECIFIC:
            lvl = min(lvl, RANK["B"])
        rec["level"] = {v: k for k, v in RANK.items()}[lvl]
    else:
        rec["level"] = None
    return rec


def label(rec):
    return (rec["outcome"], rec.get("weak_only", False), tuple(sorted(i["X"] + ":" + i["label"] for i in rec.get("indirect", []))))


def compare(p, s):
    if p["outcome"] != "not tested" and s["outcome"] == "not tested":
        return "became untested"
    if label(p) != label(s) and p["outcome"] != "not tested":
        return "outcome changed"
    return None


def main():
    inj, val = load()
    sim = build_sim_graph(verbose=False)
    base = lambda n: (n[:-2], n[-1]) if n[-2:] in ("_L", "_R") else (n, "M")
    conns, same = set(), set()
    for e in sim.edges:
        (a, sa), (b, sb) = base(e.src), base(e.dst)
        kind = "mid" if "M" in (sa, sb) else ("same" if sa == sb else "cross")
        conns.add((a, b, kind))
        if kind == "same":
            same.add((a, b))
    M = am.CORTICAL_AREA_MAP
    atlas = sorted(k for k in conns if k[0] in M and k[1] in M)
    result = {"atlas": [], "nonatlas": []}
    for a, b, kind in atlas:
        p = score(inj, val, a, b, kind); s = score(inj, val, a, b, kind, drop=True)
        p["sensitivity"] = {"outcome": s["outcome"], "weak_only": s.get("weak_only"),
                            "indirect": s.get("indirect"), "n_pairs": s["n_pairs"],
                            "strongest": s.get("strongest"), "frac_connected_ge1e4": s.get("frac_connected_ge1e4"),
                            "change": compare(p, s)}
        p["definitional"] = (a, b) in am.DEFINITIONAL_EDGES
        result["atlas"].append(p)
    for a in M:
        for b in M:
            if a == b or (a, b) in same:
                continue
            p = score(inj, val, a, b, "same")
            if p["n_pairs"] == 0:
                continue
            s = score(inj, val, a, b, "same", drop=True)
            p["reverse_is_atlas"] = (b, a) in same
            cand = lambda r: (r["n_pairs"] >= 3 and r.get("strongest", 0) >= WEAK
                              and r.get("frac_connected_ge1e4", 0) >= 0.5)
            p["add_candidate"] = cand(p); s_c = cand(s) if s["n_pairs"] else False
            p["sensitivity"] = {"outcome": s["outcome"], "n_pairs": s["n_pairs"], "add_candidate": s_c,
                                "change": compare(p, s)}
            p["add_candidate_mapping_sensitive"] = p["add_candidate"] != s_c
            result["nonatlas"].append(p)
    json.dump(result, open(OUT, "w"), indent=1, default=float)
    print(f"wrote {OUT}")


if __name__ == "__main__":
    sys.exit(main())
