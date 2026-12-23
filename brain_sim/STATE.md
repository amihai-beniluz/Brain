# brain_sim: project state at pause (2026-12-23)

## Where we are
- Stage 4 (dopamine / plastic rule) is stopped before any arm ran. The dopamine rule itself was
  never tested.
- Pilot stop 1 (seed 7): the trunk trained to a 95.1% battery score but failed all post-trunk
  checks a-c. Thal_VA/MD went silent, and the striatum→GPi/SNr→thalamus chain stopped
  responding. Under the user's decision, one more pilot is allowed; if it also stops, Stage 4
  closes.
- One exploratory overnight trunk with slow per-unit homeostasis (seed 7, τ = 1000) failed its
  fixed criterion on check a. b and c passed, and the battery scored 94.7%.
- No job of this project is running. Nothing is queued.

## Established (measured, reviewer-checked; seed 7 only where stated)
- Backprop training of the trunk silences VA/MD and raises GPi/SNr rates (0.28→0.62, 0.32→0.82).
  In the untrained net a-c pass.
- Without homeostasis, VA/MD carry no task information: lesioning them costs 0.4 points; GPi+SNr
  costs 35.5.
- With homeostasis, VA/MD return and carry information (lesion −7.2 points), but the chain's
  sensitivity is about 1/10 of untrained. The striatal response falls ×0.38, and about half of
  GPi/SNr units are silent.
- The homeostatic network depends on its offsets: set to 0, the battery drops 0.947→0.201 and the
  stop-1 state returns. Training keeps pushing toward silencing.
- Excitatory tracts are mean-centred per target (feed-forward inhibition); inhibitory ones are
  not. A uniform push therefore passes through inhibitory links but not excitatory ones.
- Attempt 2 (per-region striatal bias): not accepted; Putamen goes silent under the joint rule.

## Only a hint (one seed, or not separated)
- Drift versus active suppression: the evidence is mixed. The offsets-to-zero direction suggests
  pressure from training.
- Whether a trunk task that needs the loop would keep the chain sensitive: untested, and no source
  was found for instructed pre-training.
- Whether check a (a uniform ±0.5 push, 0.01 bar) measures loop function in this substrate at all.

## PENDING the user's decision (none decided)
1. Close Stage 4 as "not tested": the dopamine rule never ran.
2. A small forgetting baseline: 3 task blocks, 5 seeds, sequential vs interleaved, about 17 h
   (the full draft is `drafts/B1_forgetting_baseline.md`, about 8 days).
3. Stage 4A: fix the substrate (excitatory input mean-centred, inhibitory not), and test dopamine
   in a small isolated circuit.
4. Move the hippocampus and sequential learning before timing (Stage 5).
5. A pattern-based functional test instead of the uniform +0.5 push.

## Branches (all pushed to origin; master unchanged)
- `stage-4-main-run` (newest, 4da188b and later): Stage 4 code, the homeostatic rule (off = bit-
  identical), diagnostics scripts, HANDOFF sections for pilot stop 1 and the homeostatic result,
  drafts (`brain_sim/drafts/`: B1, B2, B3, trunk-loop task), and this file. Not yet merged into
  `stage-4-dopamine`.
- `stage-4-dopamine` (fdf946c): Stage 4 as preregistered before the pilot. The main tree is on it.
- Pinned commits used by runs: d546508 (pilot/watcher), cb9b8c4 (homeostatic run). Both are on
  `stage-4-main-run`.
- Earlier stages: `sim-stage-0`, `sim-stage-1`, `sim-stage-1b`, `sim-stage-1-battery`,
  `sim-stage-2-timescale`, `atlas-stage-3-validation`, `rejoin`. Local `main` (one baseline
  commit, b4fc83d) is pushed as `archive/local-main`.

## How to resume
1. `cd /Users/Amihai/MyCode/PycharmProjects/Brain-stage4-main` (branch `stage-4-main-run`), or
   check out that branch in a fresh clone. Python: `~/.venvs/brain_sim/bin/python`, with
   `PYTHONPATH=<checkout>`.
2. Read `brain_sim/HANDOFF.md`, from "Stage 4 — pilot result" to the end, then this file.
3. Decide the PENDING items. Every training run needs a reviewer round and the user's decision
   (CLAUDE.md).
4. Run outputs live only on this Mac, in `Brain/brain_sim/_runs/` (git-ignored). Needed to resume
   Stage 4 analyses: `stage4/pilot/` (trunk.final.pt), `stage4/homeo_diag_s7/` (trunk.final.pt,
   step states, trunk.jsonl), `stage4/drive_levels_v2_final.txt`. New work can start without them.
