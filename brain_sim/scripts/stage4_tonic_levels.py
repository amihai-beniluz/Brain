"""
Stage 4: set the fixed tonic drive of every autonomously firing nucleus, jointly,
by the rule fixed in advance (user decision 2026-12-22), then run the
no-training checks a-e. Nothing is trained.

Rule: levels on the grid G = (0, 0.25, 0.5, 1, 2, 4, 8), one level per nucleus
(both sides share it). Mean rate = battery trials (128, data seed 5), steps 4+,
noise on, averaged over model seeds 0, 1, 2, 7 and over sides. Start at 0.
Up pass: raise by one grid step, simultaneously, every nucleus below 0.2;
repeat until none is below 0.2 (or at the grid maximum). Down pass, in list
order: lower a nucleus one step while every nucleus stays >= 0.2. A nucleus
already >= 0.2 at 0 gets no drive.

Usage: python -m brain_sim.scripts.stage4_tonic_levels [version]
"""
import json
import sys

import torch

from brain_sim.battery import Battery, BatteryTiming, N_AUDITORY, N_CLASSES, N_VISUAL
from brain_sim.core import build_sim_graph
from brain_sim.model import BrainRNN

# Nuclei known to fire autonomously (sources verified at abstract level; HANDOFF).
# REQUIRED: the user's list. PROPOSED: verified, awaiting the user's decision (excluded by default).
REQUIRED = ("GPe", "GPi", "SNr", "STN", "VTA", "SNc", "Dentate", "Interposed_Fastigial")
PROPOSED = ("Locus_Coeruleus", "Raphe", "Cerebellar_Ctx_Motor", "Cerebellar_Ctx_Sensory", "Vermis")
AUTONOMOUS = REQUIRED
GRID = (0.0, 0.25, 0.5, 1.0, 2.0, 4.0, 8.0)
SEEDS = (0, 1, 2, 7)
THRESH = 0.2
STRIATUM = ("Caudate", "Putamen", "Nuc_Accumbens")


def regions_of(sim, base):
    return [r for r in (base, base + "_L", base + "_R") if r in sim.index]


def make(sim, seed, levels):
    tonic = {r: lv for b, lv in levels.items() if lv for r in regions_of(sim, b)}
    return BrainRNN(sim, seed=seed, adaptation=True, n_classes=N_CLASSES, n_visual=N_VISUAL,
                    n_auditory=N_AUDITORY, tonic=tonic)


def batch():
    return Battery(BatteryTiming()).sample(128, generator=torch.Generator().manual_seed(5))


def run(m, b, inject=None, t_on=None, t_off=None):
    """Step through the batch; ``inject`` maps region -> current, applied at steps
    [t_on, t_off). Same noise draw every call. Returns rates (B, T, N, U)."""
    torch.manual_seed(1)
    B, T, _ = b.visual.shape
    x = b.visual.new_zeros(B, m.n_regions, m.units)
    a = torch.zeros_like(x)
    out = []
    with torch.no_grad():
        for t in range(T):
            m.step_input = None
            if inject and t_on <= t < t_off:
                si = torch.zeros_like(x)
                for r, c in inject.items():
                    si[:, m.sim.idx(r)] = c
                m.step_input = si
            x, a = m.step(x, b.visual[:, t], b.auditory[:, t], a=a)
            out.append(m.rate(x))
    m.step_input = None
    return torch.stack(out, 1)


def region_stats(sim, rates):
    r = rates[:, 4:]
    return {reg: (float(r[:, :, i].mean()), float((r[:, :, i].mean((0, 1)) > 0.01).float().mean()))
            for i, reg in enumerate(sim.regions)}


def mean_rates(sim, levels, b):
    acc = {}
    for s in SEEDS:
        st = region_stats(sim, run(make(sim, s, levels), b))
        for reg, (mu, _) in st.items():
            acc[reg] = acc.get(reg, 0.0) + mu / len(SEEDS)
    return {base: sum(acc[r] for r in regions_of(sim, base)) / len(regions_of(sim, base))
            for base in AUTONOMOUS}


def set_levels(sim, b, log):
    levels = {n: 0.0 for n in AUTONOMOUS}
    while True:
        mr = mean_rates(sim, levels, b)
        log.append(("up", dict(levels), mr))
        low = [n for n in AUTONOMOUS if mr[n] < THRESH and levels[n] < GRID[-1]]
        if not low:
            break
        for n in low:
            levels[n] = GRID[GRID.index(levels[n]) + 1]
    for n in AUTONOMOUS:
        while levels[n] > 0:
            trial = dict(levels, **{n: GRID[GRID.index(levels[n]) - 1]})
            mr = mean_rates(sim, trial, b)
            if all(mr[k] >= THRESH for k in AUTONOMOUS):
                levels = trial
                log.append(("down", dict(levels), mr))
            else:
                break
    return levels, mean_rates(sim, levels, b)


def main():
    global AUTONOMOUS
    version = int(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1] != "-" else None
    # Optional extra regions, e.g. "Thal_VA", or "+proposed" for the PROPOSED list.
    extra = []
    for a in sys.argv[2:]:
        extra.extend(PROPOSED if a == "+proposed" else [a])
    AUTONOMOUS = AUTONOMOUS + tuple(extra)
    sim = build_sim_graph(verbose=False, version=version)
    b = batch()
    log = []
    levels, mr = set_levels(sim, b, log)
    print("LEVELS", json.dumps(levels))
    print("MEAN RATES (avg seeds, sides)", json.dumps({k: round(v, 3) for k, v in mr.items()}))
    for kind, lv, r in log:
        print(" ", kind, {k: v for k, v in lv.items() if v}, {k: round(v, 2) for k, v in r.items()})

    res = {"levels": levels, "mean_rates": mr, "checks": {}}
    T = b.visual.shape[1]
    for s in SEEDS:
        m = make(sim, s, levels)
        base = run(m, b)
        st = region_stats(sim, base)
        silent = sorted(r for r, (mu, act) in st.items() if mu < 0.01 or act < 0.10)
        stri = {r: round(st[r][0], 3) for r in sim.regions if r.split("_L")[0].split("_R")[0] in STRIATUM}
        # (a) functional chain: striatal input current +0.5 / -0.5 on steps 20-40.
        chain = {}
        for c in (+0.5, -0.5):
            inj = {r: c for r in sim.regions if any(r.startswith(x) for x in STRIATUM)}
            d = (run(m, b, inj, 20, 40) - base)[:, 25:40].mean((0, 1, 3))
            chain[c] = {r: round(float(d[sim.idx(r)]), 4) for r in
                        ("Caudate_L", "Putamen_L", "Nuc_Accumbens_L", "GPi_L", "GPi_R", "SNr_L", "SNr_R",
                         "Thal_VA_L", "Thal_VA_R", "Thal_MD_L", "Thal_MD_R")}
        # (c) VTA/SNc respond to both error signs: delta +-0.5 for 5 steps (150 ms) at 20-25.
        da = {}
        for dlt in (+0.5, -0.5, +0.8, -0.8):
            inj = {"VTA": dlt, "SNc_L": dlt, "SNc_R": dlt}
            d = (run(m, b, inj, 20, 25) - base)[:, 20:30].mean((0, 1, 3))
            da[dlt] = {r: round(float(d[sim.idx(r)]), 4) for r in ("VTA", "SNc_L", "SNc_R")}
        res["checks"][s] = {"silent": silent, "striatum_rest": stri, "chain": chain, "dopamine_sign": da,
                            "b_rates": {r: [round(st[r][0], 3), round(st[r][1], 2)] for r in
                                        ("Thal_VA_L", "Thal_VA_R", "Thal_MD_L", "Thal_MD_R", "Thal_VL_L",
                                         "Thal_VL_R", "PFC_L", "PFC_R", "GPi_L", "SNr_L", "GPe_L", "STN_L",
                                         "VTA", "SNc_L", "Habenula_L")}}
        print(f"\n== seed {s}")
        print(" silent:", silent)
        print(" striatum rest:", stri)
        print(" (b) rates/active:", res["checks"][s]["b_rates"])
        for c, v in chain.items():
            print(f" (a) striatal {c:+}:", v)
        for dl, v in da.items():
            print(f" (c) delta {dl:+}:", v)
    print("JSON", json.dumps(res))


if __name__ == "__main__":
    main()
