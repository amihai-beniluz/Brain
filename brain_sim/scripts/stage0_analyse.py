"""
Stage 0 analysis (pre-registered in HANDOFF.md, "Stage 0 — atlas vs shuffled wiring").

Atlas arm: a5_s0, a5_s1, a6_s2..a6_s6 (attempt-5 recipe, existing).
Shuffled arm: stage0/shuf_s0..s6 (same recipe, same seeds, --shuffle-wiring).
Unpaired (pairing by seed number is arbitrary): exact two-sided Mann-Whitney,
7 vs 7, plus the median difference with a bootstrap 95 % CI.
Reads only result files; trains nothing.

Usage: python stage0_analyse.py [RUNS_DIR] [SHUF_PREFIX]
"""
import itertools, re, sys
from pathlib import Path

R = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[1] / "_runs"
SHUF = sys.argv[2] if len(sys.argv) > 2 else "stage0/shuf"
SEEDS = list(range(7))
ATLAS = {0: "a5_s0", 1: "a5_s1", **{s: f"a6_s{s}" for s in range(2, 7)}}
LESION_COST = 8.0          # points; below this a lesion cost is noise at 256 trials
ALPHA = 0.025              # two primary measures, Bonferroni of 0.05


def evals(p):
    out = {}
    for line in Path(p).read_text().splitlines():
        m = re.match(r"\s+delay (4-30|35-45)", line)
        if m:
            v = [float(x) for x in re.findall(r"=\s*([\d.]+)%", line)]
            out[m.group(1)] = dict(now=v[0], recall=v[1], match=v[2], silence=min(v[3:6]), catch=v[6])
    return out


def passes(e):
    return (e["4-30"]["match"] >= 85 and e["35-45"]["match"] >= 85 and
            all(e[d][k] >= 95 for d in e for k in ("now", "recall", "silence", "catch")))


def plateau(p):
    ent = left = None
    for line in Path(p).read_text().splitlines():
        m = re.search(r"on the plateau at step (\d+)", line)
        if m: ent = int(m.group(1))
        m = re.search(r"left the plateau at step (\d+)", line)
        if m: left = int(m.group(1))
    return ent, left


def lesion(p):
    """Panel entry -> (cost now, cost recall, cost match) in points (positive = worse)."""
    rows, intact = {}, None
    for line in Path(p).read_text().splitlines():
        m = re.match(r"\s{2}(\S.*?)\s{2,}([\d.]+)%\s+([\d.]+)%\s+([\d.]+)%", line)
        if not m or m.group(1).startswith("lesion"): continue
        v = tuple(float(m.group(i)) for i in (2, 3, 4))
        if m.group(1) == "intact": intact = v
        else: rows[m.group(1)] = v
    return {k: tuple(i - x for i, x in zip(intact, v)) for k, v in rows.items()}


def mann_whitney_exact(x, y):
    """Exact two-sided Mann-Whitney over all C(n+m, n) splits; average ranks for ties."""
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
    return r1 - n * (n + 1) / 2, p          # U for x, p


def median(v):
    v = sorted(v); k = len(v)
    return (v[k // 2] if k % 2 else (v[k // 2 - 1] + v[k // 2]) / 2) if k else float("nan")


def bootstrap_ci(x, y, n_boot=10000, seed=20261218):
    """Percentile 95 % CI of median(x) - median(y), resampling each arm independently."""
    import random
    rng = random.Random(seed)
    ds = sorted(median([rng.choice(x) for _ in x]) - median([rng.choice(y) for _ in y])
                for _ in range(n_boot))
    return ds[int(0.025 * n_boot)], ds[int(0.975 * n_boot) - 1]


def wilcoxon_exact(d):
    """Two-sided exact Wilcoxon signed-rank; zeros dropped; average ranks for ties."""
    d = [x for x in d if abs(x) > 1e-9]
    n = len(d)
    if n == 0: return 0.0, 1.0, 0
    a = sorted(range(n), key=lambda i: abs(d[i]))
    ranks = [0.0] * n; i = 0
    while i < n:
        j = i
        while j + 1 < n and abs(abs(d[a[j + 1]]) - abs(d[a[i]])) < 1e-9: j += 1
        for k in range(i, j + 1): ranks[a[k]] = (i + j) / 2 + 1
        i = j + 1
    w = sum(r for r, x in zip(ranks, d) if x > 0)
    tot = sum(ranks); mu = tot / 2
    null = [sum(r for r, s in zip(ranks, signs) if s) for signs in itertools.product((0, 1), repeat=n)]
    p = sum(abs(x - mu) >= abs(w - mu) - 1e-9 for x in null) / len(null)
    return w, p, n


rows = []
for s in SEEDS:
    r = {"seed": s}
    for arm, stem in (("atlas", ATLAS[s]), ("shuf", f"{SHUF}_s{s}")):
        try:
            e = evals(R / f"{stem}_eval1024.txt")
            r[arm] = dict(e=e, ok=passes(e), plat=plateau(R / f"{stem}.log"))
        except (FileNotFoundError, IndexError, KeyError) as ex:
            r[arm] = None; print(f"seed {s} {arm}: missing ({ex})")
        lp = R / (f"{stem}_lesion.log" if arm == "shuf" else f"{stem.replace('_s', '_lesion_s')}.log")
        try:
            if r[arm] is not None: r[arm]["les"] = lesion(lp)
        except FileNotFoundError:
            print(f"seed {s} {arm}: no lesion map at {lp}")
    rows.append(r)

print("seed | ATLAS 4-30 35-45 min(oth) pass plateau(ent/left) | SHUFFLED 4-30 35-45 min(oth) pass plateau(ent/left)")
for r in rows:
    line = f"{r['seed']:>4} |"
    for arm in ("atlas", "shuf"):
        x = r[arm]
        if x is None: line += f" {'missing':>45} |"; continue
        e = x["e"]; oth = min(e[d][k] for d in e for k in ("now", "recall", "silence", "catch"))
        line += (f" {e['4-30']['match']:5.1f} {e['35-45']['match']:5.1f} {oth:8.1f} {'yes' if x['ok'] else 'no':>4}"
                 f" {str(x['plat'][0]):>5}/{str(x['plat'][1]):<5} |")
    print(line)

pa = sum(bool(r["atlas"] and r["atlas"]["ok"]) for r in rows)
ps = sum(bool(r["shuf"] and r["shuf"]["ok"]) for r in rows)
print(f"\npass rate: atlas {pa}/7, shuffled {ps}/7 (descriptive)")
left = lambda arm: sum(bool(r[arm] and r[arm]["plat"][1]) for r in rows)
print(f"left the plateau: atlas {left('atlas')}/7, shuffled {left('shuf')}/7 (descriptive)")

print(f"\nPRIMARY (unpaired, exact two-sided Mann-Whitney 7 vs 7, alpha {ALPHA} each; "
      "effect = median(atlas) - median(shuffled), bootstrap 95 % CI):")
for d in ("4-30", "35-45"):
    xa = [r["atlas"]["e"][d]["match"] for r in rows if r["atlas"]]
    xs = [r["shuf"]["e"][d]["match"] for r in rows if r["shuf"]]
    if len(xa) < 7 or len(xs) < 7:
        print(f"  match {d}: atlas n={len(xa)}, shuffled n={len(xs)} -> uninformative (fewer than 7 per arm)"); continue
    u, p = mann_whitney_exact(xa, xs)
    eff = median(xa) - median(xs); lo, hi = bootstrap_ci(xa, xs)
    verdict = ("atlas better" if p < ALPHA and eff > 0 else
               "shuffled better" if p < ALPHA and eff < 0 else
               "no detectable difference (prediction not refuted)")
    print(f"  match {d:5s}: median atlas {median(xa):5.1f}, shuffled {median(xs):5.1f}; "
          f"effect {eff:+.1f} [95% CI {lo:+.1f}, {hi:+.1f}]  U={u:.1f}  p={p:.4f}  -> {verdict}")

print(f"\nLESION concentration (panel entries with cost >= {LESION_COST} points; 256 trials, delays 4-30):")
print("seed | atlas: any-task  match | shuffled: any-task  match")
for r in rows:
    out = f"{r['seed']:>4} |"
    for arm in ("atlas", "shuf"):
        les = (r[arm] or {}).get("les")
        if not les: out += "   missing          |"; continue
        anyc = sum(max(v) >= LESION_COST for v in les.values()); mc = sum(v[2] >= LESION_COST for v in les.values())
        out += f" {anyc:>14d} {mc:>6d} |"
    print(out)
print("\nzero-cost entries (all three costs < 2 points), by arm:")
for arm in ("atlas", "shuf"):
    from collections import Counter
    c = Counter(k for r in rows if r[arm] and r[arm].get("les") for k, v in r[arm]["les"].items() if max(v) < 2)
    print(f"  {arm:5s}: " + ", ".join(f"{k} ({n}/7)" for k, n in c.most_common()))
