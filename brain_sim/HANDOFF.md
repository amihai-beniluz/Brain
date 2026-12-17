# Handoff — stage 1b (branch `sim-stage-1b`)

Status at the time of writing: **Part A done, Part B unsolved.** Attempt 1
failed, attempt 2 was stopped early by request, attempt 3 not started.
Nothing is running.

## Part A — waiting for "go": solved

Delays are now drawn uniformly from 4–30, and 15 % of trials are catch trials
where the "go" never arrives and the correct behaviour is silence throughout
(`brain_sim/tasks.py`). Evaluation covers unseen delays of 35–45.

Attempt 1 (3000 steps), both seeds, fresh trials:

| delays | now | recall | silence before "go" | catch |
|---|---|---|---|---|
| 4–30 (trained) | 100 % | 100 % | 100 % | 100 % |
| 35–45 (unseen) | 100 % | 100 % | 100 % | 100 % |

Catch trials are what did it. The 1000-step baseline (`_runs/base0.log`) stayed
silent through **0 %** of catch trials and only 49 % of pre-"go" steps at
delays 35–45 — it was timing the delay, not listening for the cue. The same
setup at 3000 steps is at 100 % on both.

## Part B — match: diagnosis, then attempt 1

### Diagnosis (ridge decoder, held-out half of 512 match trials, probe window)

Baseline, seed 0:

| region | item 1 | item 2 | same/diff |
|---|---|---|---|
| Temporal_Assoc | 100.0 % | 46.1 % | 49.2 % |
| PFC | 99.6 % | 45.3 % | 52.3 % |
| M1 | 90.6 % | 36.3 % | 50.4 % |
| *chance* | *12.5 %* | *12.5 %* | *50.0 %* |

**Where the information is lost:** not in memory. Item 1 — the *remembered*
one — is held essentially perfectly all the way into M1. Item 2, which is on
screen at that very moment, only reaches 36–46 %. Same/different is at exact
chance everywhere, so the comparison is never computed at all.

The network over-holds rather than forgets: the recurrent latch that makes
`recall` work at 100 % is the same thing crowding out the second stimulus, and
with item 2 only half-represented there is nothing solid to compare against.

### Attempt 1 — 3000 training steps: FAILED

`match` = 51.9 % (seed 0) and 53.7 % (seed 1) on trained delays; 51.9 % and
50.5 % at 35–45. Bar is 85 %; binary chance is 50 %.

Re-running the diagnosis on the 3000-step checkpoints (`_runs/a1_decode.txt`)
shows the representation did not move at all:

| seed | region | item 1 | item 2 | same/diff |
|---|---|---|---|---|
| 0 | Temporal_Assoc / PFC / M1 | 99.6 / 100.0 / 81.2 % | 46.9 / 43.8 / 30.9 % | 45.7 / 43.8 / 48.4 % |
| 1 | Temporal_Assoc / PFC / M1 | 100.0 / 99.6 / 73.4 % | 43.0 / 43.0 / 29.7 % | 52.0 / 47.7 / 50.8 % |

This is not underfitting. More gradient steps cannot create a comparison the
architecture never forms.

### Attempt 2 — curriculum: STOPPED EARLY, inconclusive

Stopped by request at **step 400 / 3000** on both seeds, with the curriculum
ceiling still at delay ≤ 11 of 30. In-batch `match` was 42.9 % on both seeds.

**No checkpoint exists.** `train()` only calls `save_checkpoint` after the final
step, so killing the run discarded the weights. Only the logs survive
(`_runs/a2_s0.log`, `_runs/a2_s1.log`). To resume this attempt it must be
re-run from scratch.

The reasoning for dropping it: curriculum targets *delay length*, but match
fails just as hard on short trained delays as on long ones, so the delay is not
what is breaking it.

## Attempt 3 — activity-dependent adaptation: the plan

Already implemented and tested, off by default:

```bash
python -m brain_sim.run train --seed 0 --steps 3000 --adaptation --out brain_sim/_runs/a3_s0.pt
python -m brain_sim.run train --seed 1 --steps 3000 --adaptation --out brain_sim/_runs/a3_s1.pt
```

`--out` is not optional here: without it `train()` falls back to
`_runs/seed<N>.pt` and would overwrite the stage-1a checkpoints.

Mechanism (`BrainRNN`, `adaptation=True`): each unit keeps a slow trace of its
own recent output, `a <- 0.9*a + 0.1*rate`, and `gain * a` is subtracted from
its drive. The per-region gain passes through a softplus, so the feedback can
only ever be negative — adaptation, never runaway excitation.

Why this is the one the diagnosis points at: the units holding item 1 have been
firing continuously since the item phase, so they are exactly the units
adaptation suppresses most. That should free the population to respond to item
2 and lift it off 46 %, which is the precondition for any comparison.

**What to check first after the run** — before even looking at accuracy, re-run
the decoder and see whether item 2 moved:

```bash
python -m brain_sim.run decode --ckpt brain_sim/_runs/a3_s0.pt
```

If item 2 is still ~45 % and same/diff still ~50 %, adaptation has not changed
the representation either, and all three attempts have failed. Per the brief:
stop and report. Do not lower the thresholds and do not invent a fourth idea.

## Acceptance scorecard

| requirement | status |
|---|---|
| now ≥ 95 % | met (100 %, both seeds) |
| recall ≥ 95 % | met (100 %, both seeds) |
| silence before "go" ≥ 95 % on delays 35–45 | met (100 %, both seeds) |
| match ≥ 85 % | **not met** (≈52 %) |
| existing tests pass | 32 pass (7 existing + 25 in `brain_sim/tests`) |
| nothing outside `brain_sim/` changes | holds |

## Artefacts in `brain_sim/_runs/` (git-ignored)

| file | what |
|---|---|
| `base_s0.pt`, `base0.log` | 1000-step baseline, new regime — the diagnosis substrate |
| `a1_s0.pt`, `a1_s1.pt`, `a1_s*.log` | attempt 1, 3000 steps, both seeds |
| `a1_decode.txt` | probe-time decoding on both attempt-1 checkpoints |
| `a2_s0.log`, `a2_s1.log` | attempt 2, killed at step 400 — logs only, no weights |
| `seed0.pt`, `seed1.pt` | stage-1a checkpoints, old task regime — not comparable |
