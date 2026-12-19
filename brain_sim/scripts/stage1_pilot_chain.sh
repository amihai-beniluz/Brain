#!/usr/bin/env bash
# Unattended: dry run, then (only if it succeeded) the pilot, then an automated
# summary appended to HANDOFF.md, committed and pushed. Run under caffeinate:
#   caffeinate -i brain_sim/scripts/stage1_pilot_chain.sh
set -euo pipefail
cd "$(dirname "$0")/../.."
PY=${PY:-$HOME/.venvs/brain_sim/bin/python}
BR=$(git rev-parse --abbrev-ref HEAD)
[[ $BR == sim-stage-1-battery ]] || { echo "wrong branch $BR"; exit 1; }

brain_sim/scripts/stage1_pilot.sh dry
for f in atlas_s0_eval.json pm_s0_eval.json atlas_s0_lesion.json pm_s0_lesion.json; do
  [[ -s brain_sim/_runs/stage1/dry/$f ]] || { echo "dry run missing $f"; exit 1; }
done
brain_sim/scripts/stage1_pilot.sh run

$PY - <<'EOF'
import json, re
from brain_sim.battery import ALL_TASKS, DISPLAY, COND_NAMES
D = "brain_sim/_runs/stage1/pilot"
ev = json.load(open(f"{D}/atlas_s0_eval.json"))
sp = json.load(open(f"{D}/atlas_s0.speed.json"))
log = open(f"{D}/pilot.log").read()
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
L += ["", "Held-out delays 35-45 (descriptive here): " + ", ".join(
      f"{DISPLAY[t]} {r['acc']:.1%}" for t, r in ev["held_out_35_45"].items()), ""]
open("brain_sim/HANDOFF.md", "a").write("\n".join(L) + "\n")
print("\n".join(L))
EOF
git add brain_sim/HANDOFF.md
git commit -q -m "Stage 1 pilot result (automated): atlas seed 0

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_01ULnuiXWrF9QBZKnmFHMxxj"
git push -q origin "$BR"
echo "[chain] done, pushed"
