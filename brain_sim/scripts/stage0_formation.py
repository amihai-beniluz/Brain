"""Stage 0 exploratory diagnostic: is the match answer readable in M1 sooner after "go"
in shuffled networks (go-to-readout latency, not comparison formation)?

Pre-registered in HANDOFF.md ("Stage 0 — formation-time check"). No training, no
model or library change: it calls diagnose.match_timecourse exactly as
`run decode --timecourse [--delay 35 45]` does (512 trials, trial seed 4242,
noise seed 0, held-out half, ridge 1) on the 7 atlas and 7 shuffled
checkpoints, and reads timing from the returned per-step values, unrounded.

Usage:  python brain_sim/scripts/stage0_formation.py
Writes: _runs/stage0/fe_{atlas,shuf}_s{S}_{short,long}.txt  (the standard report)
        _runs/stage0/fe_summary.txt                          (this analysis)
"""
import contextlib, io, itertools, random, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from brain_sim.run import load_checkpoint                       # noqa: E402
from brain_sim.diagnose import match_timecourse, print_timecourse_report  # noqa: E402
from brain_sim.tasks import TaskTiming                          # noqa: E402

R = ROOT / "brain_sim" / "_runs"
OUT = R / "stage0"
SEEDS = list(range(7))
ATLAS = {0: "a5_s0", 1: "a5_s1", **{s: f"a6_s{s}" for s in range(2, 7)}}
CKPT = {"atlas": {s: R / f"{ATLAS[s]}.pt" for s in SEEDS},
        "shuf": {s: OUT / f"shuf_s{s}.pt" for s in SEEDS}}
# existing atlas reports, for the reproduction check (whole-percent rows)
OLD = {"short": {s: R / f"{ATLAS[s].split('_')[0]}_timecourse_s{s}.txt" for s in SEEDS},
       "long": {s: R / f"{ATLAS[s].split('_')[0]}_timecourse_long_s{s}.txt" for s in SEEDS}}
RANGES = {"short": None, "long": (35, 45)}
LABEL = {"short": "4-30", "long": "35-45"}
REGIONS = ("M1", "PFC", "Temporal_Assoc")
SCORED = (13, 19)          # scored response window, steps from probe onset
NEVER = 20                 # half-rise step when the criterion is never met
ALPHA = 0.025              # two ranges, Bonferroni of 0.05
# Sensitivity set (pre-registered): networks that fail a competence check, known
# before this run. Atlas s4: M1 plateau ~55 % at 35-45 (barely does the task).
# Shuffled s1: catch 0 %, never learned to wait for "go".
EXCLUDE = {("atlas", 4), ("shuf", 1)}


def half_rise(same):
    """First step k at which same/diff >= 50 + (plateau - 50) / 2 and stays there
    through step 19; plateau = mean over the scored window. NEVER if none, or if
    the plateau is not above chance by 10 points (no comparison to time)."""
    v = [100 * x for x in same]
    plat = sum(v[SCORED[0]:SCORED[1] + 1]) / (SCORED[1] - SCORED[0] + 1)
    if plat < 60:
        return NEVER, plat
    thr = 50 + (plat - 50) / 2
    for k in range(len(v)):
        if all(x >= thr for x in v[k:]):
            return k, plat
    return NEVER, plat


def frac_rise(same):
    """Secondary: linearly interpolated crossing of the same threshold, at the
    last upward crossing after which the row stays above (fractional step)."""
    k, plat = half_rise(same)
    if k == NEVER or k == 0:
        return float(k)
    v = [100 * x for x in same]
    thr = 50 + (plat - 50) / 2
    a, b = v[k - 1], v[k]
    return k - 1 + (thr - a) / (b - a) if b != a else float(k)


def mann_whitney_exact(x, y):
    """Exact two-sided Mann-Whitney over all C(n+m, n) splits; average ranks for ties.
    (Copied from stage0_analyse.py, which runs on import.)"""
    pooled = list(x) + list(y); N = len(pooled); n = len(x)
    order = sorted(range(N), key=lambda i: pooled[i]); ranks = [0.0] * N; i = 0
    while i < N:
        j = i
        while j + 1 < N and abs(pooled[order[j + 1]] - pooled[order[i]]) < 1e-9: j += 1
        for k in range(i, j + 1): ranks[order[k]] = (i + j) / 2 + 1
        i = j + 1
    r1 = sum(ranks[:n]); mu = n * (N + 1) / 2
    null = [sum(ranks[i] for i in c) for c in itertools.combinations(range(N), n)]
    p = sum(abs(v - mu) >= abs(r1 - mu) - 1e-9 for v in null) / len(null)
    return r1 - n * (n + 1) / 2, p


def median(v):
    v = sorted(v); k = len(v)
    return (v[k // 2] if k % 2 else (v[k // 2 - 1] + v[k // 2]) / 2) if k else float("nan")


def bootstrap_ci(x, y, n_boot=10000, seed=20261218):
    rng = random.Random(seed)
    ds = sorted(median([rng.choice(x) for _ in x]) - median([rng.choice(y) for _ in y])
                for _ in range(n_boot))
    return ds[int(0.025 * n_boot)], ds[int(0.975 * n_boot) - 1]


def spearman(x, y):
    def rank(v):
        o = sorted(range(len(v)), key=lambda i: v[i]); r = [0.0] * len(v); i = 0
        while i < len(v):
            j = i
            while j + 1 < len(v) and v[o[j + 1]] == v[o[i]]: j += 1
            for k in range(i, j + 1): r[o[k]] = (i + j) / 2
            i = j + 1
        return r
    a, b = rank(x), rank(y); n = len(a)
    ma, mb = sum(a) / n, sum(b) / n
    cov = sum((p - ma) * (q - mb) for p, q in zip(a, b))
    va = sum((p - ma) ** 2 for p in a) ** .5; vb = sum((q - mb) ** 2 for q in b) ** .5
    return cov / (va * vb) if va and vb else float("nan")


def plateau_left(stem_log):
    left = None
    for line in Path(stem_log).read_text().splitlines():
        m = re.search(r"left the plateau at step (\d+)", line)
        if m: left = int(m.group(1))
    return left


def main():
    res = {}       # (arm, rng, seed) -> dict
    repro_ok = True
    repro_lines = []
    for arm in ("atlas", "shuf"):
        for s in SEEDS:
            model, ckpt = load_checkpoint(str(CKPT[arm][s]))
            for rng, dly in RANGES.items():
                timing = TaskTiming().with_delay(*dly) if dly else None
                out = match_timecourse(model, trials=512, timing=timing)
                buf = io.StringIO()
                with contextlib.redirect_stdout(buf):
                    rel = CKPT[arm][s].relative_to(ROOT)
                    print(f"[decode --timecourse] {rel} (seed {ckpt['seed']}) — match "
                          f"trials, held-out half of 512 trials")
                    print_timecourse_report(out)
                (OUT / f"fe_{arm}_s{s}_{rng}.txt").write_text(buf.getvalue())
                tc = out["timecourse"]
                r = {"beh": 100 * out["behaviour_test"]}
                for reg in REGIONS:
                    r[reg] = half_rise(tc[reg]["same"])
                r["M1_frac"] = frac_rise(tc["M1"]["same"])
                r["m1_row"] = [round(100 * x) for x in tc["M1"]["same"]]
                res[(arm, rng, s)] = r
                if arm == "atlas":
                    old = OLD[rng][s]
                    if old.exists():
                        m = re.search(r"\n\s+M1\s+same\s+([\d\s]+)\n?", old.read_text() + "\n")
                        prev = [int(x) for x in m.group(1).split()]
                        ok = prev == r["m1_row"]
                        repro_ok &= ok
                        repro_lines.append(f"  atlas s{s} {LABEL[rng]:>5}: {old.name} "
                                           f"{'identical' if ok else 'DIFFERS'}")
                    else:
                        repro_lines.append(f"  atlas s{s} {LABEL[rng]:>5}: no earlier file")

    lines = ["Stage 0 formation-time check (exploratory; pre-registered in HANDOFF.md)",
             "measures go-to-readout latency of the match answer in M1, not when the comparison forms",
             "half-rise step = first step from probe onset at which same/diff decoding reaches",
             "50 + (plateau - 50)/2 and stays there through step 19; plateau = mean of steps 13-19;",
             f"{NEVER} = never (or plateau < 60 %). probe = steps 0-5, go at 6, scored from 13.", "",
             "Reproduction check (M1 same row vs the earlier atlas reports):", *repro_lines,
             f"  -> {'PASS' if repro_ok else 'FAIL: stop and report; nothing below is to be read'}", ""]
    if not repro_ok:
        text = "\n".join(lines) + "\n"
        (OUT / "fe_summary.txt").write_text(text)
        print(text)
        sys.exit(1)
    for rng in RANGES:
        lines.append(f"delays {LABEL[rng]}: seed | ATLAS beh  M1 (plat)  PFC  TA | SHUFFLED beh  M1 (plat)  PFC  TA")
        for s in SEEDS:
            a, b = res[("atlas", rng, s)], res[("shuf", rng, s)]
            f = lambda r: (f"{r['beh']:5.1f}  {r['M1'][0]:2d} ({r['M1'][1]:5.1f})  "
                           f"{r['PFC'][0]:2d}  {r['Temporal_Assoc'][0]:2d}")
            lines.append(f"   {s} | {f(a)} | {f(b)}")
        lines.append("")
    prim = {}
    lines.append(f"PRIMARY: M1 half-rise step, exact two-sided Mann-Whitney 7 vs 7, alpha {ALPHA} each;")
    lines.append("effect = median(atlas) - median(shuffled) in steps (positive = shuffled earlier), bootstrap 95 % CI")
    for rng in RANGES:
        x = [res[("atlas", rng, s)]["M1"][0] for s in SEEDS]
        y = [res[("shuf", rng, s)]["M1"][0] for s in SEEDS]
        U, p = mann_whitney_exact(x, y)
        eff = median(x) - median(y); lo, hi = bootstrap_ci(x, y)
        prim[rng] = (p, eff)
        lines.append(f"  {LABEL[rng]:>5}: atlas {x} median {median(x)}; shuffled {y} median {median(y)}; "
                     f"effect {eff:+.1f} [95% CI {lo:+.1f}, {hi:+.1f}]  U={U:.1f}  p={p:.4f}")
    lines.append("")
    sens = {}
    lines.append(f"SENSITIVITY (pre-registered): the same test without {sorted(EXCLUDE)}, 5 vs 5")
    for rng in RANGES:
        x = [res[("atlas", rng, s)]["M1"][0] for s in SEEDS if ("atlas", s) not in EXCLUDE]
        y = [res[("shuf", rng, s)]["M1"][0] for s in SEEDS if ("shuf", s) not in EXCLUDE]
        U, p = mann_whitney_exact(x, y)
        eff = median(x) - median(y); lo, hi = bootstrap_ci(x, y)
        sens[rng] = (p, eff)
        lines.append(f"  {LABEL[rng]:>5}: atlas {x} median {median(x)}; shuffled {y} median {median(y)}; "
                     f"effect {eff:+.1f} [95% CI {lo:+.1f}, {hi:+.1f}]  U={U:.1f}  p={p:.4f}")
    lines.append("")
    lines.append("VERDICT (pre-registered rule: primary, with the sensitivity test required for 'shuffled earlier'):")
    for rng in RANGES:
        (p, eff), (ps, es) = prim[rng], sens[rng]
        if p < ALPHA and eff > 0:
            v = ("shuffled form earlier" if (ps < ALPHA and es > 0)
                 else "depends on atlas s4 / shuffled s1")
        elif p < ALPHA and eff < 0:
            v = "atlas form earlier"
        else:
            v = "no detectable difference (not evidence against the path-length account)"
        lines.append(f"  {LABEL[rng]:>5}: {v}")
    lines.append("")
    lines.append("SECONDARY: M1 fractional (interpolated) crossing, same test, 7 vs 7 (descriptive)")
    for rng in RANGES:
        x = [round(res[("atlas", rng, s)]["M1_frac"], 2) for s in SEEDS]
        y = [round(res[("shuf", rng, s)]["M1_frac"], 2) for s in SEEDS]
        U, p = mann_whitney_exact(x, y)
        lines.append(f"  {LABEL[rng]:>5}: atlas {x} median {median(x)}; shuffled {y} median {median(y)}; "
                     f"effect {median(x) - median(y):+.2f}  U={U:.1f}  p={p:.4f}")
    lines.append("")
    lines.append("SECONDARY (descriptive): PFC and Temporal_Assoc half-rise medians; Spearman rho, over all 14")
    lines.append("networks, of M1 half-rise step against the step each left the training plateau (never = 6000)")
    for rng in RANGES:
        for reg in ("PFC", "Temporal_Assoc"):
            x = [res[("atlas", rng, s)][reg][0] for s in SEEDS]
            y = [res[("shuf", rng, s)][reg][0] for s in SEEDS]
            lines.append(f"  {LABEL[rng]:>5} {reg:<14}: atlas {x} median {median(x)}; shuffled {y} median {median(y)}")
        steps, exits = [], []
        for arm in ("atlas", "shuf"):
            for s in SEEDS:
                log = (R / f"{ATLAS[s]}.log") if arm == "atlas" else (OUT / f"shuf_s{s}.log")
                left = plateau_left(log)
                steps.append(res[(arm, rng, s)]["M1"][0]); exits.append(6000 if left is None else left)
        lines.append(f"  {LABEL[rng]:>5} rho(M1 half-rise, plateau exit) = {spearman(steps, exits):+.2f}")
    text = "\n".join(lines) + "\n"
    (OUT / "fe_summary.txt").write_text(text)
    print(text)


if __name__ == "__main__":
    main()
