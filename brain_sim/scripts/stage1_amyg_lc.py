"""
Stage 1 closing diagnostic (no training, descriptive only; n = 1): is the
Amygdala credit in the lesion map one chain with Locus_Coeruleus?

Conditions on the reserve atlas checkpoint, at both H2 trial seeds, 1024
trials, trained delays:
    intact, Amygdala, LC, Amygdala + LC (both silenced),
    tract cut (only the Amygdala -> LC tracts, L and R, set to zero; both
    regions stay active and Amygdala keeps its other outputs).
Reading: if Amygdala + LC costs about the same as either alone, and the
tract cut costs about the same as an Amygdala lesion, the Amygdala credit runs
through LC (one chain, 11 independent groups instead of 12).

    python brain_sim/scripts/stage1_amyg_lc.py one <ckpt> <seed> <out.json>
    python brain_sim/scripts/stage1_amyg_lc.py summary <a.json> <b.json> <append-to.md>
"""
import json
import os
import sys

import torch

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

SEEDS = (9_999, 123_457)
TRIALS = 1024
COST = 0.08
AMY = ("Amygdala_L", "Amygdala_R")
LC = ("Locus_Coeruleus_L", "Locus_Coeruleus_R")
CONDS = ("Amygdala", "LC", "Amygdala + LC", "tract cut Amygdala -> LC")


def one(ckpt, seed, out):
    from brain_sim.run import load_checkpoint
    from brain_sim.stage1 import evaluate_battery
    seed = int(seed)
    model, _ = load_checkpoint(ckpt)
    rows = {}
    model.heal()
    rows["intact"] = evaluate_battery(model, trials=TRIALS, seed=seed)
    for name, regions in (("Amygdala", AMY), ("LC", LC), ("Amygdala + LC", AMY + LC)):
        model.lesion(*regions)
        rows[name] = evaluate_battery(model, trials=TRIALS, seed=seed)
        print(f"[amyg-lc] seed {seed} {name} done", flush=True)
    model.heal()
    cut = [i for i, e in enumerate(model.sim.edges) if e.src in AMY and e.dst in LC]
    assert len(cut) == 2, cut
    saved = model.W_tract.data[cut].clone()
    with torch.no_grad():
        model.W_tract.data[cut] = 0.0
    rows["tract cut Amygdala -> LC"] = evaluate_battery(model, trials=TRIALS, seed=seed)
    with torch.no_grad():
        model.W_tract.data[cut] = saved
    print(f"[amyg-lc] seed {seed} tract cut done", flush=True)
    with open(out, "w") as fh:
        json.dump({"ckpt": ckpt, "seed": seed, "trials": TRIALS,
                   "cut_edges": [f"{model.sim.edges[i].src} -> {model.sim.edges[i].dst}"
                                 for i in cut], "rows": rows}, fh)


def summary(fa, fb, md):
    from brain_sim.battery import ALL_TASKS, DISPLAY
    a, b = json.load(open(fa)), json.load(open(fb))
    assert {a["seed"], b["seed"]} == set(SEEDS) and a["ckpt"] == b["ckpt"]
    ia, ib = a["rows"]["intact"], b["rows"]["intact"]

    def cost(c, t):
        return ia[t]["acc"] - a["rows"][c][t]["acc"], ib[t]["acc"] - b["rows"][c][t]["acc"]

    carried = {c: [t for t in ALL_TASKS if min(cost(c, t)) >= COST] for c in CONDS}
    shown = [t for t in ALL_TASKS if any(t in v for v in carried.values())]
    L = ["", "## Stage 1 closing diagnostic — Amygdala / LC chain check, reserve atlas seed 0 "
         "(automated; not yet reviewed)", "",
         f"Descriptive only (n = 1, no training). Checkpoint `{a['ckpt']}`, trial seeds {SEEDS}, "
         f"{TRIALS} trials each. Tracts cut: {', '.join(a['cut_edges'])}. "
         f"Cost = intact − lesioned accuracy, points (seed A / seed B); "
         f"\"carried\" = ≥ {COST * 100:.0f} at both seeds.", "",
         "| condition | tasks carried | " + " | ".join(DISPLAY[t] for t in shown) + " |",
         "|---|---|" + "---|" * len(shown)]
    for c in CONDS:
        cells = []
        for t in shown:
            x, y = cost(c, t)
            cells.append(f"{x * 100:.0f}/{y * 100:.0f}")
        L.append(f"| {c} | {len(carried[c])} | " + " | ".join(cells) + " |")
    L += ["", "Response rate (share of trials answered, seed A) on the tasks above:", "",
          "| condition | " + " | ".join(DISPLAY[t] for t in shown) + " |",
          "|---|" + "---|" * len(shown)]
    for c in ("intact",) + CONDS:
        rr = a["rows"][c]
        L.append(f"| {c} | " + " | ".join(
            "-" if rr[t].get("response_rate") is None or rr[t]["response_rate"] != rr[t]["response_rate"]
            else f"{rr[t]['response_rate'] * 100:.0f}" for t in shown) + " |")
    L += ["", "Per-condition accuracy, % (seed A / seed B):", "",
          "| condition | Reversal keep | Reversal reverse | Stop go | Stop stop | DMS |",
          "|---|---|---|---|---|---|"]
    for c in ("intact",) + CONDS:
        ra, rb = a["rows"][c], b["rows"][c]
        f = lambda t, k: f"{ra[t][k] * 100:.0f}/{rb[t][k] * 100:.0f}"
        L.append(f"| {c} | {f('reversal', 'acc_keep')} | {f('reversal', 'acc_reverse')} | "
                 f"{f('stop', 'acc_go')} | {f('stop', 'acc_stop')} | {f('dms', 'acc')} |")
    # reproduction check against the lesion map (same checkpoint, seeds, trials)
    L += ["", "Reproduction check against the lesion map (`atlas_s0_lesion_<seed>.json`), "
          "largest |accuracy difference| over all tasks:"]
    rdir = os.path.dirname(a["ckpt"])
    for r in (a, b):
        ref = json.load(open(os.path.join(rdir, f"atlas_s0_lesion_{r['seed']}.json")))
        assert ref["ckpt"] == r["ckpt"] and ref["trials"] == r["trials"]
        for mine, theirs in (("intact", "intact"), ("Amygdala", "Amygdala"),
                             ("LC", "Locus_Coeruleus (NE)")):
            gap = max(abs(r["rows"][mine][t]["acc"] - ref["rows"][theirs][t]["acc"])
                      for t in ALL_TASKS)
            L.append(f"* seed {r['seed']}, {mine}: {gap * 100:.3f} points")
    L.append("")
    open(md, "a").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    if sys.argv[1] == "one":
        one(*sys.argv[2:5])
    else:
        summary(*sys.argv[2:5])
