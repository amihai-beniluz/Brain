"""
Stage 4, attempt-2 candidate (user decision 2026-12-23, item 6; report only, no training,
does not enter any run): a separate fixed negative bias per striatal region (Caudate,
Putamen, Nuc_Accumbens), instead of the one shared value tested on 2026-12-22.

Acceptance (the user's rule, unchanged): striatal resting rate <= 0.2, >= 10 % of units
active (each striatal region, each side, each seed), response to +0.5 at least doubled
vs version A (4-seed mean 0.0457), checks a-c pass (seeds 0, 1, 2, 7).

Procedure, fixed before running:
1. With the version-A levels held fixed, for each region separately (others at 0), the
   smallest |bias| on GRID for which that region's mean rate (4 seeds, both sides) is
   <= 0.2 and every side in every seed has >= 10 % active. None found -> that region
   gets no bias and the candidate fails the rest condition.
2. With the three biases together, re-run the joint drive rule (as version B was).
3. Report rest, fraction active per region/side/seed, response, doubling, checks a-c.
"""
import json
import sys

from brain_sim.core import build_sim_graph
from brain_sim.scripts import stage4_drive_levels as D
from brain_sim.scripts import stage4_tonic_levels as L

GRID = tuple(-0.25 * k for k in range(1, 13))      # -0.25 ... -3.0
RESP_A = 0.04568406520411372                       # version A, 4-seed mean (drive_levels_v2_final)


def region_ok(sim, levels, b, base):
    regs = L.regions_of(sim, base)
    rest, acts = [], []
    for s in L.SEEDS:
        st = L.region_stats(sim, L.run(L.make(sim, s, levels), b))
        rest += [st[r][0] for r in regs]
        acts += [st[r][1] for r in regs]
    return sum(rest) / len(rest), min(acts)


def main():
    sim = build_sim_graph(verbose=False)
    b = L.batch()
    lvA = json.loads([l for l in open(sys.argv[1]) if l.startswith("JSON")][0][4:])["A"]["levels"]
    out = {"levels_A": lvA, "per_region": {}}
    biases = {}
    for base in D.STRIATUM:
        found = None
        for g in GRID:
            rest, amin = region_ok(sim, {**lvA, base: g}, b, base)
            print(f"{base} bias {g}: rest {rest:.3f} min active {amin:.2f}", flush=True)
            out["per_region"].setdefault(base, []).append([g, rest, amin])
            if rest <= 0.2 and amin >= 0.10:
                found = g
                break
            if amin < 0.10:
                break                               # larger |bias| only silences more
        biases[base] = found
    out["biases"] = biases
    fixed = {k: v for k, v in biases.items() if v is not None}
    lv, mr = D.levels_with(sim, b, fixed)
    rest, act, resp = D.striatal_stats(sim, lv, b)
    ok, ch = D.checks(sim, lv, b)
    stri = [r for r in sim.regions if any(r.startswith(x) for x in D.STRIATUM)]
    per_side = {s: {r: c["rates"][r] for r in stri} for s, c in ch.items()}
    amin = min(v[1] for s in per_side.values() for v in s.values())
    out.update({"levels": lv, "striatum_rest": rest, "striatum_active_mean": act, "response": resp,
                "response_A": RESP_A, "doubles": resp >= 2 * RESP_A, "min_active_any_striatal_side": amin,
                "checks_pass": ok, "checks": {s: {k: c[k] for k in ("a", "b", "c", "silent")} for s, c in ch.items()},
                "striatal_rates_per_seed": per_side})
    out["accepted"] = bool(all(v is not None for v in biases.values()) and rest <= 0.2 and amin >= 0.10
                           and out["doubles"] and ok)
    print("JSON", json.dumps(out, default=float))


if __name__ == "__main__":
    main()
