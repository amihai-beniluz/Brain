"""Automated pilot summary: python stage1_pilot_summary.py <run dir> <append-to file>."""
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from brain_sim.battery import ALL_TASKS, DISPLAY, COND_NAMES
D, OUT = sys.argv[1], sys.argv[2]
ev = json.load(open(f"{D}/atlas_s0_eval.json"))
sp = json.load(open(f"{D}/atlas_s0.speed.json"))
secs = [b["sec"] for b in sp["blocks"]]
s_per_step = secs[-1] / sp["blocks"][-1]["step"] if secs else float("nan")
c = ev["criterion"]
L = ["", "## Stage 1 pilot (attempt 1) — result (automated; not yet reviewed)", "",
     f"Atlas seed 0, the fixed recipe, 12,000 steps. **Learns the battery: "
     f"{c['learned']}** (Yang {c['yang_passed']}/20, added {c['added_passed']}/3). "
     "Not a test; nothing is compared with it.", "",
     f"* time to half-way: {sp['time_to_halfway']}; steps to criterion: "
     f"{sp['steps_to_criterion']}",
     f"* training time: {s_per_step:.2f} s/step on average (checkpoint evaluations included)",
     f"* mean over 23 tasks {ev['mean_all']:.1%}; 11 delay tasks at 35-45 "
     f"{ev['mean_delay_35_45']:.1%}; interval at 14-16 "
     f"{ev['interval_14_16']['acc']:.1%}", "",
     "| task | acc | conditions | silence | catch | response rate | passes |",
     "|---|---|---|---|---|---|---|"]
for t in ALL_TASKS:
    r = ev["trained"][t]
    conds = ", ".join(f"{n} {r['acc_' + n]:.1%}" for n in COND_NAMES.get(t, {}).values())
    L.append(f"| {DISPLAY[t]} | {r['acc']:.1%} | {conds or '-'} | {r['silence']:.1%} | "
             f"{r['catch']:.1%} | {r['response_rate']:.1%} | "
             f"{'yes' if t in c['passed'] else 'no'} |")
iv = {**ev["trained"]["interval"], **{k + "_h": v for k, v in ev["interval_14_16"].items()}}
L += ["", "Interval accuracy by interval (descriptive): " + ", ".join(
      f"{k[5:].rstrip('_h')}{' (held out)' if k.endswith('_h') else ''} {v:.1%}"
      for k, v in iv.items() if k.startswith("acc_I"))]
L += ["", "Held-out delays 35-45 (descriptive here): " + ", ".join(
      f"{DISPLAY[t]} {r['acc']:.1%}" for t, r in ev["held_out_35_45"].items()), ""]
open(OUT, "a").write("\n".join(L) + "\n")
print("\n".join(L))
