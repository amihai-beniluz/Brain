#!/usr/bin/env bash
# Stage 1, attempt 3 (reserve): atlas seed 0 and path-matched shuffled seed 0 in
# parallel, 24,000 steps, shaping of the 3 added tasks over the first 8,000
# steps, reversal cue on to the end of the trial; then the 512-trial evaluation
# of both. HANDOFF "Stage 1 reserve (attempt 3): pre-registration".
#   brain_sim/scripts/stage1_reserve.sh dry   # 30 steps each, shaping over 20
#   brain_sim/scripts/stage1_reserve.sh run
#   brain_sim/scripts/stage1_reserve.sh resume  # continue both arms from their latest state
# Clean stop: touch brain_sim/_runs/STOP -> each arm saves its state and exits (code 75).
set -euo pipefail
cd "$(dirname "$0")/../.."
PY=${PY:-$HOME/.venvs/brain_sim/bin/python}
MODE=${1:?usage: stage1_reserve.sh dry|run|resume}
STOPF=brain_sim/_runs/STOP
RESUME=""; [[ $MODE == resume ]] && { RESUME="--resume"; rm -f $STOPF; }
THREADS=${THREADS:-3}
if [[ $MODE == dry ]]; then
  OUT=brain_sim/_runs/stage1/reserve_dry; STEPS=30; SHAPE=20; EVAL_TRIALS=16
else
  OUT=brain_sim/_runs/stage1/reserve; STEPS=24000; SHAPE=8000; EVAL_TRIALS=512
fi
mkdir -p "$OUT"
LOG=$OUT/reserve.log
log() { echo "[$(date '+%F %T')] $*" | tee -a "$LOG"; }
if [[ $MODE != resume && -e $STOPF ]]; then
  echo "refusing to start: $STOPF exists"; exit 1
fi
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
if arm == "atlas":   # stop at 20, resume to 30, must match the uninterrupted run exactly
    import torch
    kw = dict(seed=0, steps=30, log_every=10, eval_every=10, eval_trials=16,
              shaping_steps=20, hold=dict(warmup=5, decay_end=10, hold_lr=3e-4, final=5),
              state_every=10)
    assert train_battery(out=f"{out}/resume_s0.pt", stop_after=20, **kw) is None
    train_battery(out=f"{out}/resume_s0.pt", resume=True, **kw)
    a = torch.load(f"{out}/atlas_s0.pt", weights_only=False)["state_dict"]
    b = torch.load(f"{out}/resume_s0.pt", weights_only=False)["state_dict"]
    assert all(torch.equal(a[k], b[k]) for k in a), "resume does not match"
    print("[resume-check] stop at 20 + resume to 30 == uninterrupted 30: identical", flush=True)
PYEOF
  else
    OMP_NUM_THREADS=$THREADS $PY -m brain_sim.stage1 train --seed 0 $flag --steps $STEPS \
      --shaping-steps $SHAPE --state-every 1000 --stop-file $STOPF $RESUME \
      --out $OUT/${arm}_s0.pt >> "$OUT/${arm}_s0.log" 2>&1
  fi
}
if [[ $MODE == dry ]]; then
  # the CLI path the real run uses, incl. the STOP file and --resume (3 steps)
  C="$PY -m brain_sim.stage1 train --seed 0 --steps 3 --shaping-steps 2 --state-every 1 --hold 1 2 3e-4 1 \
     --stop-file $OUT/STOP --out $OUT/cli_check.pt"
  touch $OUT/STOP
  set +e; OMP_NUM_THREADS=$THREADS $C > "$OUT/cli_check.log" 2>&1; rc=$?; set -e
  [[ $rc == 75 ]] || { log "CLI stop check failed (rc=$rc)"; exit 1; }
  rm -f $OUT/STOP
  OMP_NUM_THREADS=$THREADS $C --resume >> "$OUT/cli_check.log" 2>&1 || { log "CLI resume failed"; exit 1; }
  grep -q "resumed from step 1" "$OUT/cli_check.log" && [[ -s $OUT/cli_check.pt ]] \
    || { log "CLI resume check failed"; exit 1; }
  log "CLI stop/resume check passed"
fi
train atlas "" & P1=$!
train pm --pathmatched & P2=$!
r1=0; r2=0; wait $P1 || r1=$?; wait $P2 || r2=$?
tail -3 "$OUT/atlas_s0.log" "$OUT/pm_s0.log" | tee -a "$LOG"
if [[ $r1 == 75 || $r2 == 75 ]]; then
  log "clean stop (atlas rc=$r1, pm rc=$r2); continue with: caffeinate -dims brain_sim/scripts/stage1_reserve_chain.sh resume"
  exit 75
fi
[[ $r1 == 0 && $r2 == 0 ]] || { log "training failed (atlas rc=$r1, pm rc=$r2)"; exit 1; }
for arm in atlas pm; do
  OMP_NUM_THREADS=$THREADS $PY -m brain_sim.stage1 eval --ckpt $OUT/${arm}_s0.pt \
    --trials $EVAL_TRIALS --out $OUT/${arm}_s0_eval.json 2>&1 | tee -a "$LOG"
done
log "done"
