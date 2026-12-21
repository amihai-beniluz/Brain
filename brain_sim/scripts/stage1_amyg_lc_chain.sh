#!/bin/zsh
# Unattended Amygdala / LC chain check: both trial seeds in parallel, summary
# into HANDOFF, commit HANDOFF only, push the stage branch.
set -e
cd "$(dirname "$0")/../.."
PY=~/.venvs/brain_sim/bin/python
D=brain_sim/_runs/stage1/reserve
CK=$D/atlas_s0.pt
LOG=$D/amyg_lc_chain.log
echo "[amyg-lc] start $(date '+%F %T') commit $(git rev-parse --short HEAD)" >> $LOG
for s in 9999 123457; do
  OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 $PY brain_sim/scripts/stage1_amyg_lc.py one $CK $s $D/atlas_s0_amyg_lc_$s.json > $D/atlas_s0_amyg_lc_$s.log 2>&1 &
done
wait
$PY brain_sim/scripts/stage1_amyg_lc.py summary $D/atlas_s0_amyg_lc_9999.json $D/atlas_s0_amyg_lc_123457.json brain_sim/HANDOFF.md >> $LOG 2>&1
git add brain_sim/HANDOFF.md
git commit -q -m "Stage 1 closing diagnostic (automated): Amygdala / LC chain check, reserve atlas seed 0

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_01ULnuiXWrF9QBZKnmFHMxxj"
git push -q origin sim-stage-1-battery
echo "[amyg-lc] done, pushed $(date '+%F %T')" >> $LOG
