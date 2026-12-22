"""
Stage 4 drive levels, final rule (user decisions 2026-12-22). No training.

Driven set: the autonomous nuclei (GPe, GPi, SNr, STN, VTA, SNc, Dentate,
Interposed_Fastigial) plus the thalamic relays Thal_VA, Thal_VL, Thal_MD, under the
level rule of stage4_tonic_levels.py (smallest grid level with mean rate >= 0.2,
none if already above; joint up pass then down pass; seeds 0, 1, 2, 7).

Version A: that rule alone.
Version B: a fixed negative bias on Caudate, Putamen, Nuc_Accumbens, the smallest
magnitude in STRIATAL_GRID for which, after the joint rule is re-run with the bias
in place, the striatal resting rate is <= 0.2 with >= 10 % of units active. B is
kept only if checks a-c pass and the striatal response to a +0.5 input at least
doubles relative to A.

Decision (2026-12-22, after review): version A is the rule for every wiring. Version B
(the striatal bias) silenced Putamen in all four seeds, which breaks user decision 6
(no Stage 4 region silent). It is kept only behind --striatal-search, for the record.

Usage: python -m brain_sim.scripts.stage4_drive_levels [-|<atlas version>|pm<shuffle seed>] [--striatal-search]
Writes JSON on the last line (prefix "JSON").
"""
import json
import sys

import torch

from brain_sim.core import build_sim_graph, shuffle_sim_graph
from brain_sim.scripts import stage4_tonic_levels as L

THALAMUS = ("Thal_VA", "Thal_VL", "Thal_MD")
# Regions needed for Stage 4 (preregistration): any silent one is a stop.
STAGE4_REGIONS = ("Caudate", "Putamen", "Nuc_Accumbens", "GPe", "GPi", "SNr", "STN", "VTA", "SNc",
                  "Thal_VA", "Thal_VL", "Thal_MD", "PFC", "M1")
MIN_EFFECT = 0.01
DRIVEN = L.REQUIRED + THALAMUS
STRIATUM = ("Caudate", "Putamen", "Nuc_Accumbens")
STRIATAL_GRID = (-0.25, -0.5, -1.0, -2.0, -4.0, -8.0)


def levels_with(sim, b, fixed):
    """Joint rule over DRIVEN with ``fixed`` (base -> level) held constant."""
    L.AUTONOMOUS = DRIVEN
    orig_make = L.make
    L.make = lambda sim_, seed, lv: orig_make(sim_, seed, {**lv, **fixed})
    try:
        log = []
        levels, mr = L.set_levels(sim, b, log)
    finally:
        L.make = orig_make
    return {**levels, **fixed}, mr


def striatal_stats(sim, levels, b):
    regs = [r for r in sim.regions if any(r.startswith(x) for x in STRIATUM)]
    rest, act, resp = [], [], []
    for s in L.SEEDS:
        m = L.make(sim, s, levels)
        base = L.run(m, b)
        st = L.region_stats(sim, base)
        rest += [st[r][0] for r in regs]
        act += [st[r][1] for r in regs]
        d = (L.run(m, b, {r: 0.5 for r in regs}, 20, 40) - base)[:, 25:40].mean((0, 1, 3))
        resp += [float(d[sim.idx(r)]) for r in regs]
    n = len(rest)
    return sum(rest) / n, sum(act) / n, sum(resp) / n


def checks(sim, levels, b):
    out, ok = {}, True
    for s in L.SEEDS:
        m = L.make(sim, s, levels)
        base = L.run(m, b)
        st = L.region_stats(sim, base)
        silent = sorted(r for r, (mu, a) in st.items() if mu < 0.01 or a < 0.10)
        stri = [r for r in sim.regions if any(r.startswith(x) for x in STRIATUM)]
        chain = {}
        for c in (+0.5, -0.5):
            d = (L.run(m, b, {r: c for r in stri}, 20, 40) - base)[:, 25:40].mean((0, 1, 3))
            chain[c] = {r: float(d[sim.idx(r)]) for r in
                        ("GPi_L", "GPi_R", "SNr_L", "SNr_R", "Thal_VA_L", "Thal_VA_R", "Thal_MD_L", "Thal_MD_R")}
        da = {}
        for dl in (+0.5, -0.5, +0.8, -0.8):
            d = (L.run(m, b, {"VTA": dl, "SNc_L": dl, "SNc_R": dl}, 20, 25) - base)[:, 20:30].mean((0, 1, 3))
            da[dl] = {r: float(d[sim.idx(r)]) for r in ("VTA", "SNc_L", "SNc_R")}
        m_ = MIN_EFFECT
        a_ok = all(chain[0.5][r] < -m_ and chain[-0.5][r] > m_ for r in ("GPi_L", "GPi_R", "SNr_L", "SNr_R")) and \
            all(chain[0.5][r] > m_ and chain[-0.5][r] < -m_ for r in ("Thal_VA_L", "Thal_VA_R", "Thal_MD_L", "Thal_MD_R"))
        need = tuple(r for base in STAGE4_REGIONS for r in L.regions_of(sim, base))
        b_ok = not any(r in silent for r in need)
        c_ok = all((v[r] > 0) == (dl > 0) and abs(v[r]) > 0.01 for dl, v in da.items() for r in v)
        ok = ok and a_ok and b_ok and c_ok
        out[s] = {"a": a_ok, "b": b_ok, "c": c_ok, "silent": silent,
                  "rates": {r: [round(st[r][0], 3), round(st[r][1], 2)] for r in need},
                  "chain": {k: {r: round(v, 4) for r, v in d.items()} for k, d in chain.items()},
                  "dopamine": {k: {r: round(v, 4) for r, v in d.items()} for k, d in da.items()}}
    return ok, out


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    search_b = "--striatal-search" in sys.argv
    arg = args[0] if args else "-"
    if arg.startswith("pm"):                     # path-matched shuffle of the current atlas, e.g. pm3
        sim = shuffle_sim_graph(build_sim_graph(verbose=False), int(arg[2:]), match_paths=True)
        version = None
    else:
        version = None if arg == "-" else int(arg)
        sim = build_sim_graph(verbose=False, version=version)
    from brain_sim.core import atlas_identity
    b = L.batch()
    res = {"wiring": arg, "atlas": atlas_identity(sim)}
    lvA, mrA = levels_with(sim, b, {})
    restA, actA, respA = striatal_stats(sim, lvA, b)
    okA, chA = checks(sim, lvA, b)
    res["A"] = {"levels": lvA, "mean_rates": mrA, "striatum": [restA, actA, respA], "pass": okA, "checks": chA}
    print("A levels", lvA, "\n  striatum rest/active/response", round(restA, 3), round(actA, 2), round(respA, 4),
          "\n  checks pass", okA, {s: (c["a"], c["b"], c["c"], c["silent"]) for s, c in chA.items()}, flush=True)
    if not search_b:
        res["B"] = None
        res["chosen"] = "A" if okA else None
        print("CHOSEN", res["chosen"])
        print("JSON", json.dumps(res))
        return
    chosen = None
    for bias in STRIATAL_GRID:
        fixed = {x: bias for x in STRIATUM}
        lv, mr = levels_with(sim, b, fixed)
        rest, act, resp = striatal_stats(sim, lv, b)
        print(f"B bias {bias}: striatum rest {rest:.3f} active {act:.2f} response {resp:.4f}", flush=True)
        if rest <= 0.2 and act >= 0.10:
            chosen = (bias, lv, mr, rest, act, resp)
            break
    if chosen:
        bias, lv, mr, rest, act, resp = chosen
        okB, chB = checks(sim, lv, b)
        doubles = resp >= 2 * respA
        res["B"] = {"bias": bias, "levels": lv, "mean_rates": mr, "striatum": [rest, act, resp], "pass": okB,
                    "doubles": doubles, "checks": chB}
        print("B levels", lv, "\n  checks pass", okB, "response doubles", doubles,
              {s: (c["a"], c["b"], c["c"], c["silent"]) for s, c in chB.items()}, flush=True)
        res["chosen"] = "B" if (okB and doubles) else ("A" if okA else None)
    else:
        res["B"] = None
        res["chosen"] = "A" if okA else None
    print("CHOSEN", res["chosen"])
    print("JSON", json.dumps(res))


if __name__ == "__main__":
    main()
