#!/usr/bin/env bash
# Stage 1, attempt 3 (reserve): atlas seed 0 and path-matched shuffled seed 0 in
# parallel, 24,000 steps, shaping of the 3 added tasks over the first 8,000
# steps, reversal cue on to the end of the trial; then the 512-trial evaluation
# of both. HANDOFF "Stage 1 reserve (attempt 3): pre-registration".
#   brain_sim/scripts/stage1_reserve.sh dry   # 30 steps each, shaping over 20
#   brain_sim/scripts/stage1_reserve.sh run
set -euo pipefail
cd "$(dirname "$0")/../.."
PY=${PY:-$HOME/.venvs/brain_sim/bin/python}
MODE=${1:?usage: stage1_reserve.sh dry|run}
THREADS=${THREADS:-3}
if [[ $MODE == dry ]]; then
  OUT=brain_sim/_runs/stage1/reserve_dry; STEPS=30; SHAPE=20; EVAL_TRIALS=16
else
  OUT=brain_sim/_runs/stage1/reserve; STEPS=24000; SHAPE=8000; EVAL_TRIALS=512
fi
mkdir -p "$OUT"
LOG=$OUT/reserve.log
log() { echo "[$(date '+%F %T')] $*" | tee -a "$LOG"; }
if [[ -n $(git status --porcelain -- brain_sim ':!brain_sim/_runs') ]]; then
  log "refusing to start: uncommitted changes under brain_sim/"; exit 1
fi
log "start mode=$MODE steps=$STEPS shaping=$SHAPE threads=$THREADS/arm commit=$(git rev-parse --short HEAD)"
train() {  # arm flag
  local arm=$1 flag=$2
  if [[ $MODE == dry ]]; then
    OMP_NUM_THREADS=$THREADS $PY - "$OUT" "$arm" "$flag" <<'PYEOF' > "$OUT/${arm}_s0.log" 2>&1
import sys
from brain_sim.stage1 import train_battery
out, arm, flag = sys.argv[1:4]
train_battery(seed=0, pathmatched=(flag == "--pathmatched"), out=f"{out}/{arm}_s0.pt",
              steps=30, log_every=10, eval_every=10, eval_trials=16, shaping_steps=20,
              hold=dict(warmup=5, decay_end=10, hold_lr=3e-4, final=5))
PYEOF
  else
    OMP_NUM_THREADS=$THREADS $PY -m brain_sim.stage1 train --seed 0 $flag --steps $STEPS \
      --shaping-steps $SHAPE --out $OUT/${arm}_s0.pt > "$OUT/${arm}_s0.log" 2>&1
  fi
}
train atlas "" & P1=$!
train pm --pathmatched & P2=$!
fail=0; wait $P1 || fail=1; wait $P2 || fail=1
tail -3 "$OUT/atlas_s0.log" "$OUT/pm_s0.log" | tee -a "$LOG"
[[ $fail == 0 ]] || { log "training failed"; exit 1; }
for arm in atlas pm; do
  OMP_NUM_THREADS=$THREADS $PY -m brain_sim.stage1 eval --ckpt $OUT/${arm}_s0.pt \
    --trials $EVAL_TRIALS --out $OUT/${arm}_s0_eval.json 2>&1 | tee -a "$LOG"
done
log "done"
