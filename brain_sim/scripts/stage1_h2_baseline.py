"""
Stage 1 §3 H2 baseline (no training): the lesion panel on the 7 Stage 0
atlas checkpoints, tasks now / recall / match at the trained delays, 1024
trials at two independent trial seeds. A group "carries" a task if its
accuracy cost is >= 8 points at both seeds. Per checkpoint: the number of
the 20 groups that carry at least one task.

    python brain_sim/scripts/stage1_h2_baseline.py one <ckpt> <out.json>
    python brain_sim/scripts/stage1_h2_baseline.py summary <dir>
"""
import json
import os
import statistics as st
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

SEEDS = (9_999, 123_457)        # differ by 113,458, not a multiple of 101
TRIALS = 1024
COST = 0.08
CKPTS = ("a5_s0", "a5_s1", "a6_s2", "a6_s3", "a6_s4", "a6_s5", "a6_s6")


def one(ckpt: str, out: str) -> None:
    from brain_sim.run import lesion_sweep, load_checkpoint
    model, _ = load_checkpoint(ckpt)
    res = {}
    for s in SEEDS:
        res[str(s)] = lesion_sweep(model, trials=TRIALS, seed=s)
        print(f"[baseline] {ckpt} seed {s} done", flush=True)
    with open(out, "w") as fh:
        json.dump({"ckpt": ckpt, "trials": TRIALS, "seeds": SEEDS, "rows": res}, fh)


def carriers(data):
    from brain_sim.tasks import TASKS
    a, b = (data["rows"][str(s)] for s in SEEDS)
    out = {}
    for ra, rb in zip(a[1:], b[1:]):
        assert ra["name"] == rb["name"]
        carried = [t for t in TASKS if -ra[f"d_{t}"] >= COST and -rb[f"d_{t}"] >= COST]
        out[ra["name"]] = carried
    return out


def summary(d: str) -> None:
    counts = {}
    lines = [f"H2 baseline: Stage 0 atlas checkpoints, {TRIALS} trials x seeds {SEEDS}, "
             f"carry = cost >= {COST:.0%} at both seeds"]
    for c in CKPTS:
        data = json.load(open(os.path.join(d, f"h2base_{c}.json")))
        car = carriers(data)
        n = sum(1 for v in car.values() if v)
        counts[c] = n
        lines.append(f"  {c}: {n:2d}/20  " + "; ".join(
            f"{k} [{','.join(v)}]" for k, v in car.items() if v))
    vals = list(counts.values())
    lines.append(f"counts {vals}; median {st.median(vals)}; max {max(vals)}")
    base = max(vals)
    bar = 12 if base < 10 else base + 4
    lines.append(f"baseline (pre-stated statistic: max over checkpoints) = {base}; "
                 f"H2 bar 1 = {bar} of 20")
    text = "\n".join(lines)
    print(text)
    open(os.path.join(d, "h2_baseline_summary.txt"), "w").write(text + "\n")


if __name__ == "__main__":
    if sys.argv[1] == "one":
        one(sys.argv[2], sys.argv[3])
    else:
        summary(sys.argv[2])
