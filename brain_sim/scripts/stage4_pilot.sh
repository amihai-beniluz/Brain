#!/usr/bin/env bash
# Stage 4 pilot, seed 7 (HANDOFF: pre-registration revision 4, additions (a)-(f), final drive rule).
#   1. shared trunk: 16,000 battery-only steps;
#   2. post-trunk checks (silence of the 14 Stage 4 regions, striatal chain, dopamine sign test,
#      striatal rest and response, battery) -> stop if any fails;
#   3. eta0 from the trunk network;
#   4. four branches in parallel, 8,000 steps at 30 % session batches:
#      A2 (no rule; 2,048 validation sessions per task at 80 % and 100 % of phase 2) and
#      A3 at eta0/3, eta0, 3 eta0 (512 validation sessions per task at the end);
#   5. end-of-training checks on every branch; 6. summary with the preset selection and
#      enough-sessions rules. Then stop: the main run needs the user's approval.
#   brain_sim/scripts/stage4_pilot.sh dry      # tiny pipeline test (STAGE4_DRY)
#   brain_sim/scripts/stage4_pilot.sh run
#   brain_sim/scripts/stage4_pilot.sh resume   # continue after a clean stop
# Clean stop: touch brain_sim/_runs/STOP -> each process saves its state and exits (code 75).
set -uo pipefail
cd "$(dirname "$0")/../.."
PY=${PY:-$HOME/.venvs/brain_sim/bin/python}
MODE=${1:?usage: stage4_pilot.sh dry|run|resume}
STOPF=brain_sim/_runs/STOP
SEED=7
if [[ $MODE == dry ]]; then export STAGE4_DRY=1; OUT=brain_sim/_runs/stage4/pilot_dry; rm -rf "$OUT"
else unset STAGE4_DRY; OUT=brain_sim/_runs/stage4/pilot; fi
[[ $MODE == resume ]] && rm -f $STOPF
mkdir -p "$OUT"
LOG=$OUT/pilot.log
log() { echo "[$(date '+%F %T')] $*" | tee -a "$LOG"; }
if [[ -e $STOPF ]]; then echo "refusing to start: $STOPF exists"; exit 1; fi
if [[ $MODE != dry && -n $(git status --porcelain -- brain_sim ':!brain_sim/_runs') ]]; then
  log "refusing to start: uncommitted changes under brain_sim/"; exit 1
fi
log "start mode=$MODE commit=$(git rev-parse --short HEAD)"
read -r TRUNK TOTAL BRANCH < <($PY -c "from brain_sim import stage4 as S; print(S.TRUNK_STEPS, S.TOTAL_STEPS, S.BRANCH_STEPS)" 2>/dev/null | tail -1)
E80=$(( TRUNK + BRANCH * 8 / 10 ))
SE=500; [[ $MODE == dry ]] && SE=2
NV=512; NV2=2048; [[ $MODE == dry ]] && { NV=4; NV2=4; }

# 1. trunk
if [[ ! -f $OUT/trunk.final.pt ]]; then
  log "trunk: $TRUNK steps"
  OMP_NUM_THREADS=6 $PY -m brain_sim.stage4 train --seed $SEED --out $OUT --arm trunk \
      --stop-file $STOPF --state-every $SE >> "$OUT/trunk.log" 2>&1
  rc=$?; [[ $rc == 75 ]] && { log "clean stop in trunk"; exit 75; }
  [[ $rc != 0 ]] && { log "trunk failed rc=$rc"; exit $rc; }
fi
# 2. post-trunk checks
if [[ ! -f $OUT/check_trunk.json ]]; then
  OMP_NUM_THREADS=6 $PY -m brain_sim.stage4 check --state $OUT/trunk.final.pt --out $OUT/check_trunk.json \
      --battery >> "$OUT/checks.log" 2>&1 || { log "post-trunk check failed to run"; exit 1; }
fi
PASS=$($PY -c "import json; print(json.load(open('$OUT/check_trunk.json'))['pass'])")
log "post-trunk checks pass=$PASS $(tail -1 $OUT/checks.log | cut -c1-300)"
if [[ $PASS != True ]]; then
  if [[ $MODE == dry ]]; then log "(dry: continuing past the failed check to test the pipeline)"
  else log "STOP: post-trunk checks failed (preregistered stop)"; exit 3; fi
fi
# 3. eta0
[[ -f $OUT/eta0.json ]] || OMP_NUM_THREADS=6 $PY -m brain_sim.stage4 eta0 --state $OUT/trunk.final.pt \
    --out $OUT/eta0.json >> "$OUT/checks.log" 2>&1
ETA0=$($PY -c "import json; print(json.load(open('$OUT/eta0.json'))['eta0'])")
log "eta0=$ETA0"
# 4. branches
branch() {  # arm eta extra...
  local arm=$1 eta=$2; shift 2
  local tag=$arm; [[ $eta != 0 ]] && tag=$($PY -c "print(f'${arm}_eta{$eta:.3g}')")
  [[ -f $OUT/$tag.final.pt ]] && return 0
  OMP_NUM_THREADS=2 $PY -m brain_sim.stage4 train --seed $SEED --out $OUT --arm $arm --eta $eta \
      --start-from $OUT/trunk.final.pt --stop-file $STOPF --state-every $SE "$@" >> "$OUT/$tag.log" 2>&1
}
E1=$($PY -c "print($ETA0/3)"); E3=$($PY -c "print($ETA0*3)")
branch A2 0 --eval-at $E80 $TOTAL --n-valid $NV2 & p1=$!
branch A3 $E1 --eval-at $TOTAL --n-valid $NV & p2=$!
branch A3 $ETA0 --eval-at $TOTAL --n-valid $NV & p3=$!
branch A3 $E3 --eval-at $TOTAL --n-valid $NV & p4=$!
rcs=""; for p in $p1 $p2 $p3 $p4; do wait $p; rcs="$rcs $?"; done
log "branches done rc=$rcs"
[[ $rcs == *75* ]] && { log "clean stop in branches"; exit 75; }
[[ $rcs != " 0 0 0 0" ]] && { log "a branch failed"; exit 1; }
# 5. end-of-training checks
for f in $OUT/A2.final.pt $OUT/A3_eta*.final.pt; do
  tag=$(basename $f .final.pt)
  [[ -f $OUT/check_$tag.json ]] || OMP_NUM_THREADS=2 $PY -m brain_sim.stage4 check --state $f \
      --out $OUT/check_$tag.json --battery >> "$OUT/checks.log" 2>&1 &
done; wait
# 6. summary
$PY -m brain_sim.stage4 pilot-summary --dir $OUT --eta0 $ETA0 > $OUT/pilot_summary.json 2>>"$LOG"
log "summary: $(tr -d '\n ' < $OUT/pilot_summary.json | cut -c1-600)"
log "pilot finished; stop here (main run needs the user's approval)"
