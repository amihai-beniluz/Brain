"""
Stage 1 closing diagnostic (no training, descriptive only; H1 failed, n = 1):
the H2 lesion map on a reserve checkpoint under the pre-registered H2 rule.
A panel group "carries" a task if its accuracy cost (intact - lesioned) is
>= 8 points on 1024 trials at trial seed A and again at trial seed B (the
seeds of the H2 baseline).

    python brain_sim/scripts/stage1_lesion_map.py one <ckpt> <seed> <out.json>
    python brain_sim/scripts/stage1_lesion_map.py summary <a.json> <b.json> <append-to.md> <label>
"""
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

SEEDS = (9_999, 123_457)
TRIALS = 1024
COST = 0.08
SENSORY = ("LGB (visual relay)", "MGB (auditory relay)", "V1", "Aud_Cortex")
BAR2 = ("Striatum", "Cerebellar cortex", "Hippocampus", "Amygdala", "VTA (dopamine)")


def one(ckpt, seed, out):
    from brain_sim.run import load_checkpoint
    from brain_sim.stage1 import lesion_battery
    model, _ = load_checkpoint(ckpt)
    rows = lesion_battery(model, trials=TRIALS, seed=int(seed))
    with open(out, "w") as fh:
        json.dump({"ckpt": ckpt, "seed": int(seed), "trials": TRIALS, "rows": rows}, fh)


def summary(fa, fb, md, label):
    from brain_sim.battery import ALL_TASKS, DISPLAY
    a, b = json.load(open(fa)), json.load(open(fb))
    assert {a["seed"], b["seed"]} == set(SEEDS)
    ia, ib = a["rows"]["intact"], b["rows"]["intact"]
    carried, costs = {}, {}
    for g in a["rows"]:
        if g == "intact":
            continue
        ca = {t: ia[t]["acc"] - a["rows"][g][t]["acc"] for t in ALL_TASKS}
        cb = {t: ib[t]["acc"] - b["rows"][g][t]["acc"] for t in ALL_TASKS}
        carried[g] = [t for t in ALL_TASKS if ca[t] >= COST and cb[t] >= COST]
        costs[g] = {t: (ca[t], cb[t]) for t in carried[g]}
    n = sum(bool(v) for v in carried.values())
    n_ns = sum(bool(v) for g, v in carried.items() if g not in SENSORY)
    bar2 = [g for g in BAR2 if carried.get(g)]
    L = ["", f"## Stage 1 closing diagnostic — lesion map, {label} (automated; not yet reviewed)", "",
         f"Descriptive only (H1 failed; n = 1). Pre-registered H2 rule: cost >= {COST:.0%} at "
         f"both trial seeds {SEEDS}, {TRIALS} trials each, trained delays. "
         f"Checkpoint `{a['ckpt']}`.", "",
         f"* **Groups carrying at least one task: {n} of {len(carried)}** "
         f"(H2 bar 1 would be 12; Stage 0 baseline max 9, median 8).",
         f"* Without LGB, MGB, V1, Aud_Cortex: {n_ns} of {sum(g not in SENSORY for g in carried)}.",
         f"* Bar-2 groups carrying a task: {', '.join(bar2) if bar2 else 'none'} "
         f"(Stage 0 baseline: none on any of 7 checkpoints).", "",
         "| group | tasks carried (cost seed A / seed B, points) |", "|---|---|"]
    for g, ts in carried.items():
        cell = ", ".join(f"{DISPLAY[t]} ({costs[g][t][0] * 100:.0f}/{costs[g][t][1] * 100:.0f})"
                         for t in ts) or "-"
        L.append(f"| {g} | {cell} |")
    iv = [(g, costs[g]["interval"]) for g in carried if "interval" in carried[g]]
    L += ["", "Interval: intact accuracy "
          f"{ia['interval']['acc']:.1%} / {ib['interval']['acc']:.1%}; groups carrying it: "
          + (", ".join(g for g, _ in iv) if iv else "none"), ""]
    open(md, "a").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    if sys.argv[1] == "one":
        one(*sys.argv[2:5])
    else:
        summary(*sys.argv[2:6])
