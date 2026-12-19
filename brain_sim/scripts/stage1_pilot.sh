#!/usr/bin/env bash
# Stage 1, attempt 1 (pilot): atlas seed 0, the fixed recipe, then the
# 512-trial evaluation (trained delays, held-out 35-45, interval 14-16).
# HANDOFF "Stage 1 — task battery" §2. Not a test; it sets nothing.
#
#   brain_sim/scripts/stage1_pilot.sh dry   # 30 steps, ckpt-eval every 10, 16 eval trials
#   brain_sim/scripts/stage1_pilot.sh run   # the pilot
set -euo pipefail
cd "$(dirname "$0")/../.."
PY=${PY:-$HOME/.venvs/brain_sim/bin/python}
MODE=${1:?usage: stage1_pilot.sh dry|run}
THREADS=${THREADS:-2}
if [[ $MODE == dry ]]; then
  OUT=brain_sim/_runs/stage1/dry; STEPS=30; EVAL_TRIALS=16
else
  OUT=brain_sim/_runs/stage1/pilot; STEPS=12000; EVAL_TRIALS=512
fi
mkdir -p "$OUT"
LOG=$OUT/pilot.log
log() { echo "[$(date '+%F %T')] $*" | tee -a "$LOG"; }
if [[ -n $(git status --porcelain -- brain_sim ':!brain_sim/_runs') ]]; then
  log "refusing to start: uncommitted changes under brain_sim/"; exit 1
fi
log "start mode=$MODE steps=$STEPS threads=$THREADS commit=$(git rev-parse --short HEAD)"

if [[ $MODE == dry ]]; then
  OMP_NUM_THREADS=$THREADS $PY - "$OUT" <<'EOF' 2>&1 | tee -a "$LOG"
import sys
from brain_sim.stage1 import train_battery
out = sys.argv[1]
train_battery(seed=0, out=f"{out}/atlas_s0.pt", steps=30, log_every=10,
              eval_every=10, eval_trials=16,
              hold=dict(warmup=5, decay_end=10, hold_lr=3e-4, final=5))
train_battery(seed=0, pathmatched=True, out=f"{out}/pm_s0.pt", steps=30,
              log_every=10, eval_every=10, eval_trials=16,
              hold=dict(warmup=5, decay_end=10, hold_lr=3e-4, final=5))
EOF
  for arm in atlas pm; do
    OMP_NUM_THREADS=$THREADS $PY -m brain_sim.stage1 eval --ckpt $OUT/${arm}_s0.pt \
      --trials $EVAL_TRIALS --out $OUT/${arm}_s0_eval.json 2>&1 | tee -a "$LOG"
    OMP_NUM_THREADS=$THREADS $PY -m brain_sim.stage1 lesion --ckpt $OUT/${arm}_s0.pt \
      --trials 16 --trial-seed 1 --out $OUT/${arm}_s0_lesion.json 2>&1 | tee -a "$LOG"
  done
  for flag in "" "--held-out"; do       # one training step at T = 64 and at T = 79
    OMP_NUM_THREADS=$THREADS $PY -m brain_sim.stage1 bench --steps 1 $flag 2>&1 | tee -a "$LOG"
  done
else
  OMP_NUM_THREADS=$THREADS $PY -m brain_sim.stage1 train --seed 0 --steps $STEPS \
    --out $OUT/atlas_s0.pt 2>&1 | tee -a "$LOG"
  OMP_NUM_THREADS=$THREADS $PY -m brain_sim.stage1 eval --ckpt $OUT/atlas_s0.pt \
    --trials $EVAL_TRIALS --out $OUT/atlas_s0_eval.json 2>&1 | tee -a "$LOG"
fi
log "done"
