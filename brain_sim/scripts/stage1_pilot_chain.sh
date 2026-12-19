#!/usr/bin/env bash
# Unattended: dry run (incl. the summary code on its outputs), then, only if it
# succeeded, the pilot, then an automated summary appended to HANDOFF.md,
# committed (HANDOFF only) and pushed (the stage branch only).
#   caffeinate -i brain_sim/scripts/stage1_pilot_chain.sh
# Start only after the H2 baseline is finished and recorded; touch nothing
# under brain_sim/ while it runs.
set -euo pipefail
cd "$(dirname "$0")/../.."
PY=${PY:-$HOME/.venvs/brain_sim/bin/python}
BR=sim-stage-1-battery
mkdir -p brain_sim/_runs/stage1
exec > >(tee -a brain_sim/_runs/stage1/chain.log) 2>&1
export GIT_SSH_COMMAND="ssh -o BatchMode=yes"
check_branch() { [[ $(git rev-parse --abbrev-ref HEAD) == "$BR" ]] || { echo "[chain] not on $BR"; exit 1; }; }
check_branch
echo "[chain] start $(date '+%F %T') commit $(git rev-parse --short HEAD)"

rm -rf brain_sim/_runs/stage1/dry
brain_sim/scripts/stage1_pilot.sh dry
for f in atlas_s0_eval.json pm_s0_eval.json atlas_s0_lesion.json pm_s0_lesion.json \
         atlas_s0.speed.json; do
  [[ -s brain_sim/_runs/stage1/dry/$f ]] || { echo "[chain] dry run missing $f"; exit 1; }
done
$PY brain_sim/scripts/stage1_pilot_summary.py brain_sim/_runs/stage1/dry \
    brain_sim/_runs/stage1/dry/summary_check.md

brain_sim/scripts/stage1_pilot.sh run
check_branch
$PY brain_sim/scripts/stage1_pilot_summary.py brain_sim/_runs/stage1/pilot brain_sim/HANDOFF.md
git commit -q -m "Stage 1 pilot result (automated): atlas seed 0

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_01ULnuiXWrF9QBZKnmFHMxxj" -- brain_sim/HANDOFF.md
if git push -q origin "$BR:$BR"; then echo "[chain] done, pushed $(date '+%F %T')"
else echo "[chain] PUSH FAILED; result committed locally"; exit 1; fi
