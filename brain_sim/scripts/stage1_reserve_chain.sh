#!/usr/bin/env bash
# Unattended: reserve dry run (incl. the summary code), then, only if it
# succeeded, the reserve run (both arms in parallel), then automated summaries
# appended to HANDOFF.md, committed (HANDOFF only), pushed (stage branch only).
#   caffeinate -dims brain_sim/scripts/stage1_reserve_chain.sh          # dry run, then run
#   caffeinate -dims brain_sim/scripts/stage1_reserve_chain.sh resume   # after a clean stop
set -euo pipefail
cd "$(dirname "$0")/../.."
PY=${PY:-$HOME/.venvs/brain_sim/bin/python}
BR=sim-stage-1-battery
mkdir -p brain_sim/_runs/stage1
exec > >(tee -a brain_sim/_runs/stage1/reserve_chain.log) 2>&1
export GIT_SSH_COMMAND="ssh -o BatchMode=yes"
check_branch() { [[ $(git rev-parse --abbrev-ref HEAD) == "$BR" ]] || { echo "[chain] not on $BR"; exit 1; }; }
check_branch
echo "[chain] start $(date '+%F %T') commit $(git rev-parse --short HEAD)"
if [[ ${1:-} == resume ]]; then
  brain_sim/scripts/stage1_reserve.sh resume
else
  D=brain_sim/_runs/stage1/reserve_dry
  rm -rf $D
  brain_sim/scripts/stage1_reserve.sh dry
  for f in atlas_s0_eval.json pm_s0_eval.json atlas_s0.speed.json pm_s0.speed.json; do
    [[ -s $D/$f ]] || { echo "[chain] dry run missing $f"; exit 1; }
  done
  grep -q "resume-check.*identical" $D/atlas_s0.log || { echo "[chain] resume check missing"; exit 1; }
  for arm in atlas_s0 pm_s0; do
    $PY brain_sim/scripts/stage1_pilot_summary.py $D $D/summary_check.md $arm "dry $arm" "dry run."
  done
  brain_sim/scripts/stage1_reserve.sh run
fi
check_branch
R=brain_sim/_runs/stage1/reserve
$PY brain_sim/scripts/stage1_pilot_summary.py $R brain_sim/HANDOFF.md atlas_s0 \
  "Stage 1 reserve (attempt 3) — atlas seed 0 result (automated; not yet reviewed)" \
  "Atlas seed 0, reserve recipe (24,000 steps, shaping, reversal cue on to trial end)."
$PY brain_sim/scripts/stage1_pilot_summary.py $R brain_sim/HANDOFF.md pm_s0 \
  "Stage 1 reserve (attempt 3) — path-matched shuffled seed 0 result (automated; not yet reviewed)" \
  "Path-matched shuffled wiring seed 0, reserve recipe (24,000 steps, shaping, reversal cue on to trial end)."
git commit -q -m "Stage 1 reserve result (automated): atlas seed 0 and path-matched seed 0

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_01ULnuiXWrF9QBZKnmFHMxxj" -- brain_sim/HANDOFF.md
if git push -q origin "$BR:$BR"; then echo "[chain] done, pushed $(date '+%F %T')"
else echo "[chain] PUSH FAILED; result committed locally"; exit 1; fi
