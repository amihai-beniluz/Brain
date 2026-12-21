#!/usr/bin/env bash
# Unattended: H2-rule lesion map of the reserve atlas checkpoint (both trial
# seeds in parallel), summary appended to HANDOFF.md, committed (HANDOFF only),
# pushed (stage branch only).   caffeinate -dims brain_sim/scripts/stage1_lesion_chain.sh
set -euo pipefail
cd "$(dirname "$0")/../.."
PY=${PY:-$HOME/.venvs/brain_sim/bin/python}
BR=sim-stage-1-battery
R=brain_sim/_runs/stage1/reserve
exec > >(tee -a $R/lesion_chain.log) 2>&1
export GIT_SSH_COMMAND="ssh -o BatchMode=yes"
[[ $(git rev-parse --abbrev-ref HEAD) == "$BR" ]] || { echo "[lesion] not on $BR"; exit 1; }
echo "[lesion] start $(date '+%F %T') commit $(git rev-parse --short HEAD)"
for s in 9999 123457; do
  OMP_NUM_THREADS=4 $PY brain_sim/scripts/stage1_lesion_map.py one $R/atlas_s0.pt $s \
    $R/atlas_s0_lesion_$s.json > $R/atlas_s0_lesion_$s.log 2>&1 &
done
fail=0; for j in $(jobs -p); do wait $j || fail=1; done
[[ $fail == 0 ]] || { echo "[lesion] failed"; exit 1; }
[[ $(git rev-parse --abbrev-ref HEAD) == "$BR" ]] || { echo "[lesion] not on $BR"; exit 1; }
$PY brain_sim/scripts/stage1_lesion_map.py summary $R/atlas_s0_lesion_9999.json \
  $R/atlas_s0_lesion_123457.json brain_sim/HANDOFF.md "reserve atlas seed 0"
git commit -q -m "Stage 1 closing diagnostic (automated): lesion map of reserve atlas seed 0

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_01ULnuiXWrF9QBZKnmFHMxxj" -- brain_sim/HANDOFF.md
if git push -q origin "$BR:$BR"; then echo "[lesion] done, pushed $(date '+%F %T')"
else echo "[lesion] PUSH FAILED; committed locally"; exit 1; fi
