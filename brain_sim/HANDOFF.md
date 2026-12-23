# Handoff — stage 1b (branch `sim-stage-1b`)

**Stage 3 (atlas validation) is closed (user decisions, 2026-12-22): atlas version 1.** 16 connections added, 10 removed (no source found), NAc->Habenula kept open. Core: 92 regions, 237 edges. **Stage 0-2 results belong to atlas version 0.** See "Stage 3 — closure: atlas version 1" at the end. Stage 4 (dopamine) is next, on its own branch; no training without approval.

**Stage 2 is closed (user decision, 2026-12-21): one model step = 30 ms** (biological convention: unit τ = 100 ms, synaptic/NMDA). Definition only; nothing trained. See "Stage 2 — closed" near the end. Merged into master (64a7715, tag stage-2-closed).

**Stage 1 is closed (user decision, 2026-12-21).** H1 failed under the
locked rule (option D); H2-H4 were not tested. No further checks will be run.
Stage 2 stays closed until the roadmap is revised. See "Stage 1 — closing" and
"Stage 1 — closed" at the end.

**Stage 0 is closed (user decision, 2026-12-19): "no atlas advantage found;
not decided".** See "Stage 0 — closed" at the end. The exploratory
formation-time check is pre-registered there.

**Stage 1b is closed (user decision, 2026-12-18).** The plateau-timing
hypothesis stays pre-registered as an open hypothesis and is not run.

Status: **Part A done, Part B unsolved — all approved attempts exhausted**
(1-3, plus user-approved attempts 4, 5 and 6). **The attempt-5 recipe passes
on 2 of 7 seeds** (attempt 6 re-ran it on seeds 2-6; 1 of 5 passed). Most
learners reach 100 % at delays 4-30 and 80-83 % at 35-45 (bar 85 %). Seed 4
never left the plateau. Attempt 6 was the last approved attempt: nothing
further was run. Any next step needs the user's decision. See "Attempt 6 —
result".

Attempt 1 failed, attempt 2 was stopped early by request, attempt 3 ran to
completion and failed. The proposed response-window decode has since been run
(see "Response-window decode" below): the comparison is **late, not absent**,
and seed 0 does encode item 2, late. Follow-up decodes at delays 35-45 put
seed 0's extra long-delay drop upstream of M1. Nothing is running.
See "Stage 1b conclusions" (below) and "Cross-delay decode — result" for the latest.

## Stage 0 — atlas vs shuffled wiring (pre-registration, 2026-12-18)

Branch `sim-stage-0`. ROADMAP stage 0: the shuffled-wiring control. User
decisions of 2026-12-18 are included: interior-only shuffle, an unpaired
Mann-Whitney test, one attempt, atlas validation deferred.

**Question.** Does the atlas wiring matter for what this model learns? Stage
1b found that on trained delays about 8 of the 20 lesion-panel groups carry
the task, and the same 9 cost nothing on every atlas seed. That raises the
possibility that the specific connectome does no work.

**The control** (`shuffle_sim_graph`, core.py; `train --shuffle-wiring`):
* **Frozen:** all 36 edges into or out of LGB, MGB and M1 are kept exactly as
  in the atlas, so how the senses enter and how M1 is driven do not change.
* **Shuffled:** the 189 interior edges only.
  * Directed double-edge swaps `a→b, c→d ⇒ a→d, c→b`, only between interior
    edges of the same sign. These can only create interior edges.
  * 10 swaps per interior edge (1,890), with the full count enforced.
* **Kept:**
  * each region's in- and out-degree per sign class;
  * each edge's source transmitter;
  * the edge count and so the weight count;
  * the 92 regions.
* **Rules:** no self-loops or duplicate edges. The atlas pruning rule must
  still hold (every region on an LGB/MGB→M1 path), or the shuffle is redrawn.
* **Seeds:** wiring seed = training seed. Weight init and data stream are
  seeded as for the atlas model with the same seed.
* **How much changes:** 21-32 of the 189 interior atlas edges survive per seed.
* **Tests:** 10 test this (44 tests pass), including frozen edges identical,
  degrees per sign, no duplicates, determinism, weight count, and checkpoint
  reload.

**Known structural differences** (`_runs/stage0/graph_metrics.txt`;
descriptive, not pass/fail):

| wiring | min hops LGB/MGB→M1 | mean hops input→M1 | reciprocity |
|---|---|---|---|
| atlas | 4 | 4.50 | 0.267 |
| shuffles 0-6 | 3-4 | 3.88-4.50 | 0.062-0.107 |

With frozen terminal edges there is no direct sensory → M1 shortcut, and path
lengths are close to the atlas. The shuffle still removes most of the
reciprocal pairs that the atlas's symmetry enforcement built in.

**Arms:**
* **Atlas:** a5_s0, a5_s1, a6_s2-a6_s6.
  * These are existing runs with the attempt-5 recipe.
  * Their 1024-trial evals reproduce exactly under the current code
    (`_runs/stage0/atlas_recheck/`).
  * Lesion maps at 256 trials: `a5_lesion_s*.log`, `a6_lesion_s*.log`.
* **Shuffled:** seeds 0-6, the identical recipe plus `--shuffle-wiring`:
  `train --seed S --steps 6000 --lr 3e-3 --adaptation --schedule hold --hold 900 2500 3e-4 1000 --checkpoint-every 500 --shuffle-wiring`.
  * Each seed then gets `eval --trials 1024` and `lesion --trials 256`.
  * Seeds 0-6 avoid the seeds 7-16 reserved for the open plateau-timing test.
* **Hardware differs** (7 processes × 2 threads; the atlas arm ran 2 × 8 and
  5 × 3). This changes only floating-point order.

**Prediction: no atlas advantage.**
* The shuffled arm reaches match accuracy at 4-30 and 35-45 similar to the
  atlas arm.
* Its lesion cost is concentrated in a similar number of panel groups.
* The reasoning: most atlas regions already do no measurable work, and the
  inputs, the outputs and their connections are unchanged.

**Primary test:** two measures, Bonferroni α = 0.025 each.
* The measures are **match at 4-30** and **match at 35-45**, from the
  1024-trial evals.
* **Exact two-sided Mann-Whitney, 7 atlas vs 7 shuffled, unpaired.** Pairing
  by seed number is arbitrary: the twins' weights land on different
  connections.
* **Effect size:** median(atlas) − median(shuffled), with a bootstrap 95 % CI
  (10,000 resamples of each arm independently, percentile method, fixed seed).
  It is always reported.

**Bars and verdicts**, for each measure:
* **"atlas better"** if p < 0.025 and the effect is > 0;
* **"shuffled better"** if p < 0.025 and the effect is < 0;
* otherwise **"no detectable difference"**;
* **"uninformative"** if either arm has fewer than 7 seeds (crashes).

**Power:** the smallest possible p is 2/3432 ≈ 0.0006, so a difference can be
detected without unanimity. Ties lower the power. Five atlas seeds sit at
exactly 100.0 % at 4-30, so a shuffled arm that is also mostly at 100 % cannot
differ there. The test can only refute "no atlas advantage". "No detectable
difference" leaves the prediction **not refuted**, never "supported"; the
effect and its CI show how large a difference is still compatible.

**Secondary** (descriptive only, no bar):
* pass rate under the full acceptance rule (atlas 2/7);
* how many seeds leave the plateau, and when;
* lesion concentration: the number of panel groups whose lesion costs ≥ 8
  points on any task, and on match.
  * Region names mean little for interior regions of a shuffled graph, so
    concentration is compared, not region identity.
  * Atlas: 8-9 on any task, 7-8 on match, on all 7 seeds.
* the graph measures above.

**Known biases:**
* **Towards the atlas:** the recipe was tuned over six attempts on the atlas
  network only.
* **Towards the shuffle:** none structural is known after freezing. It has
  less reciprocity, whose direction of effect is unknown.

Neither is corrected. Both are stated in the result.

**Attempts and stop rule:**
* **One approved attempt** for stage 0 (user decision).
* **Crashes:** a seed whose training exits non-zero is retried **once** from
  scratch, and this is logged. A seed that crashes twice is reported as
  crashed. A later session fixes only the crash and reruns that seed. Nothing
  else is rerun or extended.
* No partial checkpoint is scored.
* Whatever the result, Stage 0 then stops for written conclusions before
  stage 1.
* **Atlas validation against real data:** deferred until after stage 0 (user
  decision).

**Unattended pipeline** (`brain_sim/scripts/stage0_weekend.sh`, under
`caffeinate -i -s` (on mains power, lid open), durable venv
`~/.venvs/brain_sim`):
* train → eval → lesion → `stage0_analyse.py`;
* a read-only reviewer (`claude -p --agent reviewer`, tools Read/Grep/Glob);
* an automated, clearly marked section appended to HANDOFF;
* commit of HANDOFF.md only, and a push to `origin sim-stage-0` only.

It refuses to run off that branch or with any uncommitted, staged or
untracked change under `brain_sim/`. A passphrase prompt makes the push fail
instead of hanging. Do not edit the script while it runs.

**Expected duration:** about 10-11 hours. The measured rate is 6.0 s/step
per process with 7 processes at 2 threads each (`_runs/stage0/bench_concurrent.txt`).
Benchmark (s/step, batch 64, one process alone, 3 / 8 threads; the default
stays 32 units):
* 32 units: 0.98 / 0.84;
* 64 units: 2.65 / 2.38;
* 128 units: 8.51 / 7.14.

## Stage 1b conclusions (2026-12-18)

**Established** (measured directly, pre-registered or replicated across seeds):
* **Part A is solved** (since attempt 1): silence before "go" and on catch
  trials ≥ 99 % at delays 4-30 and 35-45 on every checkpoint evaluated.
* **No attempt meets the match bar.**
  * Attempts 1 and 3-6 failed it; attempt 2 was stopped.
  * The best recipe (attempt 5: from scratch, 6000 steps, hold schedule,
    adaptation on) passes on **2 of 7 seeds** (1024-trial evals).
* **Two difficulties, not one:**
  * **Leaving the training plateau.** s4 stays at 64 % at 4-30 and s3 reaches
    only 85.2 %.
  * **Generalising to the unseen 35-45.** 5 of 7 seeds reach 100 % at 4-30,
    but only 2 reach 85 % at 35-45.
* **Training has a plateau** at post-go loss ≈ 0.243, where match is at chance
  between its two candidates.
  * Every seed entered it.
  * Between the entered marker (EMA < 0.26) and the left marker (EMA < 0.20)
    lie 200-2,330 steps. The left marker lags the real departure by about
    100-250 steps.
  * Some seeds never left within their step budget: a1 s0/s1, a3 s1, a6 s4.
* **Attempt 1's conclusion is refuted.** It said "more steps cannot create a
  comparison the architecture never forms". The same architecture forms it
  (a4 s0 at 98 % on 4-30, a5 s1 at 93.4 % on 35-45). Its evidence, a
  probe-window decode, reads near chance even in a3_s0 at 81 % behaviour, so
  "the representation did not move" was a wrong-window reading.
* **The comparison is not absent.** The early "absent" reading came from
  decoding the probe window. Same/diff is completed after the probe, starting
  at about probe step 3-6. Some seeds are already above chance within the
  probe window (a5 s1 72.7 %, a4 s0 85 % at step 5, a6 seeds about 60 %).
* **Item 1 drifts across delay ranges** in every seed measured, passing seed 5
  included. Drift alone does not cause the 35-45 failure.
* **35-45 errors are same/different swaps**, never item answers (seeds 2, 5,
  6).
* **On trained delays, a5_s0, a5_s1 and a4_s0 run the task through a small
  sub-network:** sensory relays, sensory cortices, TA, PFC, TRN, and partly
  Parietal.
  * Thalamic MD and VA/VL, basal ganglia, cerebellum, hippocampus, amygdala
    and all four neuromodulatory nuclei cost nothing.
  * Premotor+SMA costs nothing in those three but cost half the match score
    in a3_s0, so the route changes across checkpoints.
  * The "connectome-constrained" claim is weak in practice.
* **Evaluation is deterministic** since the hash fix. Before it, repeated
  evals were independent samples.

**Suggestive only** (few seeds, correlational, marginal or post hoc):
* **Readout drift (type undetermined)** accounts for the gap between decode
  and behaviour in failing seeds 2 and 6. Seed 5 shows neither the gap nor the
  drift. It rests on three seeds, seed 2 marginal: a lag in seed 2, a steady
  gap in seed 6.
* **Early comparison (C)** correlates with 35-45 (rho 0.93, n = 6), but it
  depends on seed 3, which only just cleared the inclusion gate, and it does
  not separate passing seed 5 from failing seeds 2 and 6.
* **Plateau timing (PT):**
  * Both passing seeds left the plateau before the lr hold; all four other
    learners left during it.
  * Found post hoc (p = 1/15).
  * Pre-registered, not run; a test with 10 new seeds can confirm only a
    near-perfect split.
* **Attempt 1 was probably still on the plateau** (post-go loss 0.243-0.251
  to step 3000). No response-window decode was run on a1, and every later
  escape also had adaptation. So whether more steps alone would have escaped
  is unknown.
* **Where the shortfall sits differs by seed:**
  * upstream for a5 s0 (TA ≈ PFC ≈ M1 ≈ behaviour ≈ 80 %);
  * for a4 s0, partly between PFC/premotor and M1, plus a gap between M1 and
    behaviour (decode 78.1 vs behaviour 70.3 on that pass; a late component
    with no offset);
  * after M1's state for a6 s2 and s6.

  There is no single bottleneck.

**Failed or unresolved:**
* **Item-1 retention (R)** as the explanation for pass vs fail: untestable.
  R is at ceiling on 6 of 7 seeds.
* **Adaptation's contribution:** untested. No run without adaptation used the
  long schedule.
* **Attempt 1** (3000 steps): 50.5-53.7 %.
* **Attempt 2** (curriculum): stopped at step 400; inconclusive.
* **Attempt 3** (adaptation, OneCycle):
  * s0 81 / 68 (256 trials); best estimate 83.7 / 68.4 (4096 trials);
  * s1 56 / 53, never left the plateau.
* **Attempt 4** (a3_s0 continued, lr raised again): deciding eval 98.0 / 75.5;
  best estimate 97.9 / 75.5 (4096 trials). Failed at 35-45.
* **Attempt 5** (hold schedule, 2 seeds): s0 100 / 82.4 failed, s1 100 / 93.4
  passed.
* **Attempt 6** (same recipe, seeds 2-6): 1 of 5 passed.
* **The prediction "both attempt-5 seeds fail at 35-45"** was wrong (seed 1
  passed).
* **The attempt-5 reading "the limit is upstream"** does not generalise
  beyond a5 s0.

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

> **Correction (response-window decode):** the probe window (6 steps from probe
> onset) mostly sampled activity from before item 2 had arrived through the
> leaky multi-hop graph. Item 2 at ~45 % is also no higher than an item-1-only
> code would give, since on 52 % of trials item 2 *is* item 1. The
> over-holding / crowding story below is therefore unsupported.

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

## Attempt 3 — activity-dependent adaptation: FAILED (run complete)

| seed | match, delays 4-30 | match, delays 35-45 |
|---|---|---|
| 0 | 81.0 % | 68.1 % |
| 1 | 56.0 % | 53.2 % |

256 trials per task. On 1024 trials (`_runs/a3_eval1024.txt`, run later) seed 0
is 85.3 % at 4-30 and 70.0 % at 35-45. Those are the better estimates.

Bar is 85 % on both seeds and at both delay ranges. The best estimate (4096
trials, deterministic eval, `_runs/a3_eval4096.txt`) puts seed 0 at 83.7 % at
4-30 and 68.4 % at 35-45, below the bar at both; the verdict is unchanged; seed 1 barely moved off chance. Part A
was unaffected — still 100 % on now, recall, silence and catch at both delay
ranges, both seeds.

Adaptation did help the *silence* behaviour markedly: pre-"go" loss hit 0.000 by
step 2000 and was already 0.013 at step 1000, against 0.372 for the 1000-step
baseline without it.

But it did **not** do the thing it was chosen for. Item 2 is unchanged
(`_runs/a3_decode.txt`):

| seed | region | item 1 | item 2 | same/diff |
|---|---|---|---|---|
| 0 | Temporal_Assoc / PFC / M1 | 98.8 / 98.8 / 83.2 % | 45.3 / 40.6 / 29.3 % | 52.0 / 48.4 / 45.7 % |
| 1 | Temporal_Assoc / PFC / M1 | 93.4 / 100.0 / 70.7 % | 45.3 / 46.1 / 28.9 % | 52.3 / 46.1 / 46.5 % |

Item 2 sits at 40-46 % in cortex, within noise of attempt 1's 43-47 %. The
hypothesis — that suppressing the units holding item 1 would let item 2 through
— is not what happened.

> **Correction:** attempt 3's rationale rested on the probe-window diagnosis,
> which the response-window decode shows was measuring the wrong moment.

One genuinely informative detail: seed 0 reached 81 % match accuracy while
same/different was still at chance *in the probe window*. So whatever comparison
it does manage is formed later, during the response window, not at probe time.
A future attempt should move the decoder to the response window before assuming
the comparison is absent rather than merely late.

### Lesion sweep on the best checkpoint (`a3_s0`, 96 trials/task)

Only the rows that move; everything else is within noise of intact.

| lesion | now | recall | match |
|---|---|---|---|
| intact | 100.0 % | 100.0 % | 87.7 % |
| Aud_Cortex | 100.0 % | 100.0 % | 12.3 % |
| Temporal_Assoc | 100.0 % | 100.0 % | 12.3 % |
| PFC | 13.6 % | 8.6 % | 23.5 % |
| Premotor + SMA | 100.0 % | 100.0 % | 38.3 % |
| TRN | 100.0 % | 98.8 % | 38.3 % |
| LGB | 17.3 % | 13.6 % | 56.8 % |
| V1 | 19.8 % | 16.0 % | 61.7 % |
| MGB | 81.5 % | 53.1 % | 30.9 % |
| Parietal_Assoc | 76.5 % | 69.1 % | 65.4 % |

Note the intact row reads 87.7 % here against 81.0 % in the headline eval — 96
trials/task versus 256, i.e. sampling noise. The 1024-trial eval
(`a3_eval1024.txt`) gives 85.3 % at 4-30 and 70.0 % at 35-45. Treat those as
the figures; 81.0 % and 87.7 % are smaller-sample estimates.

Striatum, GPi, Thal_MD, Thal_VA/VL, hippocampus, amygdala, cerebellar cortex and
all four neuromodulatory nuclei still cost ≤ 6 % on every task. Unlike stage 1a,
though, the match task is no longer carried by the visual chain alone:
Temporal_Assoc and Aud_Cortex are now each individually fatal to it (match drops
to the 12.3 % floor), and TRN and premotor/SMA cost half of it.

### All three attempts have failed

Per the brief: stop and report. Thresholds were not lowered and no fourth idea
was tried.

### Proposed next step: decode the response window on `a3_s0`

Before anything else is tried, settle whether the comparison is *absent* or
merely *late*. Seed 0 answers `match` correctly 81 % of the time while
same/different is at chance in the probe window — those two facts cannot both
describe the same moment, so the comparison must be forming after the probe.

The diagnostic is cheap and needs no training run: `probe_time_decoding` in
`brain_sim/diagnose.py` currently averages rates over
`events["probe_on"]:events["probe_off"]`. Point that slice at the scored
response window instead (`events["scored_on"]:events["go_off"]`) and re-run it
on `_runs/a3_s0.pt`.

Two outcomes, both decisive:

* **same/different jumps in the response window** — the comparison exists and is
  simply late. The problem is then timing and read-out, not representation, and
  the probe-window diagnosis that motivated attempts 1-3 was measuring the wrong
  moment all along.
* **it stays at chance everywhere** — the 81 % is coming from something other
  than a genuine comparison (for instance item-1 statistics leaking into the
  answer), and that is worth understanding before any further mechanism is bolted
  on.

Either way this costs one minute of CPU and should precede any new 45-minute
training run.

## Response-window decode (`_runs/a3_timecourse_s0.txt`, `_s1.txt`)

```bash
python -m brain_sim.run decode --ckpt brain_sim/_runs/a3_s0.pt --timecourse
```

`decode --timecourse` (`match_timecourse` in `diagnose.py`) runs one
noise-seeded pass over 512 match trials and gives: probe- and response-window
decodes, a step-by-step decode from probe onset, behaviour rebuilt from the
same pass, a label-shuffled control and a ridge sweep. No training.

**Pipeline check passes.** The answer is a linear read-out of M1 averaged over
the scored window, so M1 same/diff there must match behaviour: 82.0 % vs
80.9 % (s0), 55-59 % vs 57.4 % (s1). Shuffled controls are 44-55 %, so the
noise band is about ±5 points.

| seed | window | same/diff TA / PFC / M1 | behaviour, same trials |
|---|---|---|---|
| 0 | probe | 51.6 / 44.9 / 46.9 % | 80.9 % |
| 0 | response | 94.1 / 91.4 / 82.0 % | |
| 1 | probe | 50.4 / 46.9 / 48.4 % | 57.4 % |
| 1 | response | 75.8 / 66.8 / 55.1 % | |

* **The comparison is late, not absent**, in both seeds: same/diff is at chance
  through the probe and rises from about step 5-6 after probe onset, in
  Temporal_Assoc first, then PFC, then M1. This is the first of the two outcomes
  listed above. The probe-window diagnosis behind attempts 1-3 measured the
  wrong moment, most simply because the signal takes several leaky hops to arrive.
* **Both seeds lose information between association cortex and M1**: s0 goes
  94 → 82 %, s1 goes 76 → 55-59 %. s1 is also weaker upstream. In s0,
  Temporal_Assoc has levelled off at 89-92 % from step 13 and M1 at 82-84 %, so
  the step-by-step data do not support "s0 just needs more time".
* The size of the effect is not replicated across seeds (TA 94 vs 76 %), only
  its direction.

### Follow-up 1 — is item 2 itself encoded? (`_runs/a3_timecourse_v2_s*.txt`)

Plain item-2 decoding is contaminated, because on same trials (52 %) item 2 *is*
item 1. The main measure is therefore **item 2 on different trials only**
(`it2|diff`). There an item-1-only code tops out at 1/7 = 14 %. The empirical
null is about 11-21 %: steps 0-2, before item 2 reaches cortex, and the probe
window. The v2 run reproduces every number of the first run exactly.

| seed | region | it2\|diff, response window, ridge 0.01 / 1 / 10 | it2-grp, response window (ridge 1) |
|---|---|---|---|
| 0 | Temporal_Assoc | 51.2 / **56.9** / 47.2 % | 37.5 % |
| 0 | PFC | 39.0 / **35.8** / 30.1 % | 26.2 % |
| 0 | M1 | 20.3 / **18.7** / 15.4 % | 13.7 % |
| 1 | Temporal_Assoc | 42.3 / **30.9** / 23.6 % | 28.5 % |
| 1 | PFC | 26.8 / **23.6** / 24.4 % | 21.1 % |
| 1 | M1 | 17.1 / **17.1** / 18.7 % | 15.6 % |

* **s0 encodes item 2, late**: in Temporal_Assoc it rises from 23 % at step 7
  to 63 % at step 18. It is weaker in PFC and barely present in M1, which only
  needs same/diff.
* **s1 has a weak late item-2 code in TA.** s1 PFC (23.6-26.8 %) is within
  1-2 SE of its own probe-window control (17-21 %): weak and marginal, not
  claimed as a code.
* `it2-grp` decodes item 2 after subtracting the (item 1, same) group means.
  That leaves same trials at ~12.5 %, so it is a diluted version of `it2|diff`
  that agrees with it, not independent evidence, and not on the same scale.

### Follow-up 2 — delays 35-45 (`_runs/a3_timecourse_long_s*.txt`)

```bash
python -m brain_sim.run decode --ckpt brain_sim/_runs/a3_s0.pt --timecourse --delay 35 45
```

Seed 0, same 512-trial design (behaviour 64.1 % on this pass vs 68.1 % in the
256-trial eval, about 1 SE apart):

| delays | same/diff TA, ridge 0.01/1/10 | PFC same/diff | M1 same/diff | behaviour (held-out) | TA item 1 at probe onset |
|---|---|---|---|---|---|
| 4-30 | 94.1 / 91.0 / 89.5 % | 91.4 % | 82.0 % | 80.9 % | 99 % |
| 35-45 | 78.1 / 75.4 / 71.5 % | 73.4 % | 65.2 % | 63.3 % | 100 % |

* **The extra drop at long delays is already present in Temporal_Assoc.** The
  TA → M1 loss is about the same at both delay ranges (94 → 82 % vs 78 → 65 %).
  So what long delays add is upstream, not in the read-out.
* Item 1 is fully present in TA at probe onset, so the delay itself does not
  erase it. **Not settled:** whether the drop comes from item 1 being lost in TA
  during the comparison steps or from the comparison itself. TA item 1 falls
  96 → 79 % over steps 6-13 at long delays, against 97 → 89 % at trained delays,
  over exactly the steps where same/diff forms.
* Observation only: at long delays TA item 2 is higher (it2|diff 79 % vs 57 %)
  while TA item 1 decays faster after the probe (100 → 71 % vs 99 → 87 % by
  step 19). PFC keeps item 1 at 89-94 %.
* **s0 only, unreplicated.** s1 is at chance behaviourally at 35-45 (49.6 %
  held-out; TA same/diff 60-64 %, M1 45-50 %), so it neither supports nor
  contradicts this.

### Follow-up 3 — lost or drifted? (`_runs/a3_crossdelay_s*.txt`)

```bash
python -m brain_sim.run decode --ckpt brain_sim/_runs/a3_s0.pt --cross-delay
```

Item-1 and same/diff decoders, single steps, ridge 1. All are scored on the same
held-out long-delay trials. `within` is fitted on 35-45. `cross` is fitted on
4-30. `cross_rc` is cross with each pass re-centred on its own mean, so a plain
offset cannot pass for a change of format. The two passes share trial and noise
seeds (asserted). Pre-registered: the primary figure is the average over steps
6-13 from probe onset, and drift needs within − cross_rc ≥ 10 points. As a
reproduction check, the same/diff `trained` and `within` rows match the
time-course files exactly.

Seed 0, steps 6-13:

| region | var | trained (4-30) | within | cross | cross_rc | within − cross_rc |
|---|---|---|---|---|---|---|
| Temporal_Assoc | item 1 | 93.9 % | 87.5 % | 58.5 % | 63.0 % | **+24.4** |
| PFC | item 1 | 98.7 % | 98.9 % | 50.4 % | 58.5 % | **+40.4** |
| M1 | item 1 | 77.5 % | 77.8 % | 22.2 % | 33.4 % | **+44.4** |
| Temporal_Assoc | same | 83.6 % | 69.7 % | 61.7 % | 64.5 % | +5.3 |
| PFC | same | 71.8 % | 65.5 % | 59.4 % | 60.4 % | +5.1 |
| M1 | same | 56.4 % | 54.0 % | 49.6 % | 51.4 % | +2.6 |

* **At long delays item 1 has drifted, not been lost** (s0). Each region holds
  it as well as at trained delays when read with its own decoder, but the
  trained-delay code reads it poorly. PFC cross_rc is 51 % at probe onset
  against 100 % within. In TA, item 1 is *also* partly lost after the probe
  (within 96 → 77 % over steps 6-13).
* **The same/diff format is stable** (below the bar). The comparison is weaker at
  long delays but read the same way. That it is weaker *because* item 1 drifted
  is a correlation, not shown.
* **Whether drift is gradual inside 4-30 is not settled.** The binned "trained"
  scores use a decoder fitted on all of 4-30, so they cannot measure it. s1 TA
  bins already fall to 70.8 % at 22-30.
* s1, reported only: TA item 1 drifts (+28.6), PFC much less (cross 87.7 %,
  +12.5). Drift does not explain s1, which fails at trained delays too.

### Training logs: both seeds sat on the same plateau

Post-go loss in `_runs/a3_s1.log` is flat at 0.24-0.25 from step 1250 to 3000.
`a3_s0` sits on the same ~0.243 plateau until about step 2450. It then falls to
0.14-0.17 by steps 2800-3000 while OneCycle anneals the learning rate to ~0.
Seed 0's 81 % is therefore an escape still under way when training stopped.
Seed 1 is not unstable; it never escaped. Attempt 1 (no adaptation, 3000
steps) never escaped either. In-batch `match`/`now`/`recall` percentages in the
logs appear to count catch trials as errors, so use the loss columns, not those.

### User decisions (2026-12-18)

1. **The 85 % match bar applies at delays 35-45 too.** No change to the
   acceptance test, and training on delays up to 45 is not approved. Note: perfect
   transfer to M1 alone could reach only TA's 75-78 % at 35-45.
2. **Approved as attempt 4:** continue `a3_s0` with the learning rate raised
   again, after verifying that `train()` resumes correctly. No other fixes.

Before attempt 4, three training-free diagnostics:
1. drift within the trained range (fit on 4-21, score on 22-30; fit on 4-12,
   score on 13-21);
2. a Premotor/SMA decode, to find which link between regions loses same/diff;
3. the cross-delay decode on `a1_s0.pt` (no adaptation).

**Pre-registered reading (written before any of these were run):**

* **Diagnostic 1:** three pairings, on a3_s0 (primary) and a3_s1 (reported
  only): 4-21 → 22-30, 4-12 → 13-21, and gap-matched 4-17 → 22-30. The last
  mirrors 4-30 → 35-45: a 4-delay unseen gap and a 9-delay span. The deciding
  rows are item 1 in TA and PFC, steps 6-13. "Continuous" needs
  within − cross_rc ≥ 10 in both, "break" needs < 10 in both, and anything else
  is "mixed". The gap-matched pair decides; the other two describe. A `within`
  near the floor makes the bar unreachable: "untestable", not "no drift".
* **Diagnostic 2:** same/diff in the response window and as the steps 6-13
  average, read the same way in TA, PFC, Premotor, SMA and M1. M1 is a pipeline
  check. The tracts are not a simple chain: PFC projects to M1 directly as well
  as to Premotor and SMA, and TA reaches none of the three directly. A drop at a
  node is correlational.
* **Diagnostic 3:** a1_s0 differs from a3_s0 both in lacking adaptation and in
  never having learned match. "a1 also drifts" would mean drift does not need
  adaptation, not that drift is unrelated to the failure. A low `within` means
  untestable.
* **Attempt 4 stays as approved** whatever these show. A different change
  suggested by the results goes back to the user.

### Diagnostic results

All TA/PFC/M1 rows and behaviour in the premotor files are identical to the
earlier time-course files.

**D1 — drift inside the trained range** (`_runs/a3_drift_*_s*.txt`). Item 1,
steps 6-13, within − cross_rc (within level in brackets):

| pairing | s0 TA | s0 PFC | s1 TA | s1 PFC |
|---|---|---|---|---|
| **4-17 → 22-30 (gap-matched, decides)** | **+22.1** (98.2) | **+36.6** (99.6) | +17.6 (87.2) | +3.0 (100) |
| 4-21 → 22-30 | +17.1 (98.2) | +23.9 (99.6) | +15.5 (87.2) | +1.8 (100) |
| 4-12 → 13-21 | +13.7 (98.2) | +5.0 (99.8) | +10.8 (91.8) | +0.0 (100) |
| *4-30 → 35-45, for reference* | *+24.4 (87.5)* | *+40.4 (98.9)* | *+28.6 (80.9)* | *+12.5 (99.6)* |

* Pre-registered verdict: s0 is **continuous**: the item-1 code drifts with
  delay inside the trained range, by about as much as out to 35-45. The
  baselines differ (fit 4-17 vs 4-30), so "as much" is approximate. s1 is
  **mixed** (PFC hardly drifts). Same/diff stays under the bar in every pairing.
* **So drift alone does not explain the long-delay drop.** Drift of equal size
  goes with same/diff working at 22-30 (TA within 86.1 %) and failing at 35-45
  (69.7 %). What does separate the two is item-1 *loss* in TA: within 98.2 % at
  22-30, 87.5 % at 35-45. A trained comparison coping with drift it has seen and
  extrapolating beyond it is also allowed, but not shown.

**D2 — where same/diff is lost** (`_runs/a3_premotor_*.txt`). The response window
is the readout: over steps 6-13 Premotor, SMA and M1 are still rising, so a drop
there is mostly delay. Same/diff, response window:

| run | TA | PFC | Premotor | SMA | M1 (= behaviour) |
|---|---|---|---|---|---|
| s0, 4-30 | 94.1 % | 91.4 % | 84.0 % | 78.5 % | 82.0 % |
| s0, 35-45 | 78.1 % | 73.4 % | 64.5 % | 67.2 % | 65.2 % |
| s1, 4-30 | 75.8 % | 66.8 % | 51.6 % | 49.2 % | 55.1 % |

Part of same/diff is lost between PFC and the premotor stage, in the same
direction in all three. That is the best-replicated finding so far, but it is
modest in s0 (about 7 points against a ±5 band). It is correlational, and not a
strict chain, since PFC also projects to M1 directly.

**D3 — a1_s0, no adaptation** (`_runs/a1_crossdelay_s0.txt`): TA +11.6 (within
74.7), PFC +9.0 (within 98.3), so **mixed**. Drift is much smaller in PFC
without adaptation (+9 vs +40), but TA still drifts. Confounded as noted: a1
never learned match. a1's PFC item 1 also decays at 35-45 (within 100 → 84 over
steps 0-19).

## Attempt 4 — continue a3_s0 with the learning rate raised again

Approved by the user. Resume verified: `test_train_init_resumes_exact_weights`,
and on a3_s0 a 0-step resume gives bit-identical weights and logits.

```bash
python -m brain_sim.run train --seed 0 --init brain_sim/_runs/a3_s0.pt \
    --steps 1500 --lr 5e-4 --out brain_sim/_runs/a4_s0.pt > brain_sim/_runs/a4_s0.log
python -m brain_sim.run eval --ckpt brain_sim/_runs/a4_s0.pt --trials 1024
```

**Pre-registered before the run:**
* **Peak learning rate 5e-4**, not 1e-3. In `a3_s0.log`, s0 sat on the 0.243
  post-loss plateau at rates 1e-3 → 5e-4. It first dipped at about 4e-4 and
  descended at ≤ 1.5e-4. OneCycle(5e-4) warms up from 2e-5 over 450 steps and
  then anneals. Fresh Adam (no optimiser state was saved), data seed 10001.
  1500 steps. Final weights only, no intermediate checkpoints, and the run must
  not be killed.
* **Decided by the 1024-trial eval:** match ≥ 85 % at delays 4-30 **and** 35-45,
  with now, recall, silence and catch ≥ 95 % at both. The 256-trial eval that
  `train()` prints is reported alongside.
* **Scope:** seed 0 only. A pass reads "s0 meets the bar, unreplicated;
  acceptance not met", since the bar is on both seeds. Whether to run s1 is the
  user's call.
* **Expectation:** even perfect transfer to M1 reaches only TA's 75-78 % at
  35-45, so passing there needs TA itself to improve. A fail at 35-45 is the
  likely outcome, and it is a result, not a reason to add steps.
* Afterwards: `decode --timecourse` at both delay ranges on a4_s0, for HANDOFF.

### Attempt 4 — result: FAILED at 35-45

Ran exactly as registered (`_runs/a4_s0.log`).

| eval | match 4-30 | match 35-45 | now / recall / silence / catch |
|---|---|---|---|
| **a4_s0, 1024 trials (decides)** | **98.0 %** | **75.5 %** | 100 % at both (recall 100 %) |
| a4_s0, 256 trials (printed by `train()`) | 100.0 % | 70.4 % | 100 % at both |
| a3_s0, 1024 trials (`_runs/a3_eval1024.txt`) | 85.3 % | 70.0 % | 100 % (recall 99.7 % at 35-45) |
| a3_s0, 256 trials (original headline) | 81.0 % | 68.1 % | 100 % |

* **Verdict: FAIL.** Match at 35-45 is 75.5 % against an 85 % bar. Seed 0 only,
  so acceptance would not have been met even on a pass.
* **Like for like (1024 trials):** 4-30 went 85.3 → 98.0 %, but 35-45 only
  70.0 → 75.5 %. Most of what the extra training bought is specific to the
  trained delays; the gap between trained and unseen delays grew from 15 to 23
  points. (a3's 1024-trial figure at 4-30, 85.3 %, is higher than the 81.0 %
  256-trial headline. a3 still failed, at 35-45.)
* **Training:** post-go loss started at 0.169 and did not get knocked back
  (peak 0.232 at step 100, still below a3's 0.243 plateau). It fell to mostly
  0.007-0.06 over steps 1100-1500 (noisy single batches). The in-batch
  now/recall columns read 77.3 / 85.7 % at every step and carry no information.

Same/diff in the response window, a4 (a3 in brackets); ridge 0.01 unless noted:

| delays | TA | PFC | Premotor | SMA | M1 | behaviour (held-out, same pass) |
|---|---|---|---|---|---|---|
| 4-30 | 96.9 (94.1) | 99.2 (91.4) | 98.8 (84.0) | 98.4 (78.5) | 98.4 (82.0) | 98.4 % |
| 35-45 | 82.0 (78.1) | 82.8 (73.4); 85.9 at ridge 1 | 84.8 (64.5) | 78.9 (67.2); 83.2 at ridge 1 | 78.1 (65.2) | 70.3 % |

* **At 4-30** nothing is lost from PFC to M1, but everything is at a 98-99 %
  ceiling, so a small loss would not show. The comparison also forms earlier:
  TA same/diff is 85 % at probe step 5, inside the probe window. That is an
  observation, not a mechanism.
* **At 35-45**, same/diff reaches Premotor intact but is lost between there and
  the answer: Premotor 84.8 → M1 78.1 → behaviour 70.3 %.
* **Upstream at 35-45 sits around the bar, not clearly below it:** PFC and
  Premotor reach 86-88 % at steps 14-19. TA improved only partly (78 → 82 %).
  The pre-registered expectation ("needs TA to improve") held loosely.
* **M1 decoder vs behaviour mismatch at 35-45:** the refitted M1 decoder reaches
  78.1 %, the trained readout's behaviour 70.3 % on the same trials. That is
  8 points, outside the ±5 band. At 4-30 (and in a3) the two agree. The trained
  readout is miscalibrated at long delays, by an offset, a drift or a late
  rise (M1 same/diff climbs 70 → 83 % over steps 13-19); these are not
  distinguished. `decode --cross-delay` on a4_s0 would tell them apart (no
  training); it was not run.
* **Item-1 loss in TA at long delays is unchanged:** over steps 6-19, 98 → 73 %
  at 35-45 against 99 → 86 % at 4-30 (a3: 100 → 71 vs 99 → 87). D1 found this
  is what separates 22-30 from 35-45. The continuation did not touch it.
  Correlational.
* The lesion map above refers to a3_s0 and was not re-run on a4_s0.

Per the brief, no further fix was tried. Running seed 1, recalibrating the
readout, or anything else needs the user's decision. Training on delays up to
45 was explicitly not approved.

## Eval reproducibility fix (2026-12-18)

The figures 70.4 % (256-trial eval printed by `train()`), 70.3 % (decode pass)
and 75.5 % (1024-trial eval) for a4_s0 at 35-45 were **independent samples**,
not repeats of one measurement. `evaluate()` seeded each task's trials with
`seed + hash(task) % 1000`, and Python randomises string hashes in every
process, so every eval run drew different trials. It also never seeded the
global RNG behind the step noise. The gap (about 5 points, about 2 SE) is
ordinary sampling noise. The same applies to a3's 81.0 / 80.1 / 85.3 %.

The fix seeds both: `torch.manual_seed(seed)` and `seed + 101 * task_index`.
The metric and the threshold are unchanged, but the trials differ from the
old evals, so new numbers won't match the history. Old verdicts stand: they
are not re-decided. (`evaluate` now reseeds the global RNG, so don't call it
mid-training.)

### a4_s0 diagnostics after the fix

**Evals (deterministic).** Two separate processes give identical results
(`a4_eval1024_det_run1/2.txt`).

| checkpoint | trials | match 4-30 | match 35-45 |
|---|---|---|---|
| a4_s0 | 1024 | 99.1 % | 74.0 % |
| a4_s0 | 4096 | 97.9 % | 75.5 % |
| a3_s0 | 4096 | 83.7 % | 68.4 % |

* These are better estimates only. Attempt 4's verdict stays on its original
  1024-trial eval (98.0 / 75.5 %); the two 75.5 % values coincide by chance.
  Attempt 5 will be compared against these deterministic figures.
* **The 70 vs 75.5 % question is settled.** The decode pass's 70.3 % (trial
  seed 4242) is a low draw. The same sampling and noise with trial seeds 1-5
  gives 75.6 / 73.6 / 75.8 / 75.4 / 77.3 % (mean 75.5 %), and `evaluate()` with
  catch trials off gives 74.0 % (`a4_decodepass_check.txt`). There is no
  protocol difference.

**Cross-delay decode on a4_s0** (`a4_crossdelay_s0.txt`; steps 6-13
pre-registered, ridge 1):
* Item 1 drifts more than in a3: TA +35.4, PFC +58.6, M1 +58.7, against
  +24.4 / +40.4 / +44.4. Under the 4-30 decoder, PFC item 1 already falls to
  88.5 % in the 22-30 bin. Bigger drift goes with *better* behaviour (75.5 vs
  68.4 %), so drift size does not predict failure on its own.
* Same/diff format: TA +12.1 meets the bar (it partly drifts in TA). PFC +9.5
  is below the bar, M1 +3.5.
* **Readout at 35-45, M1 same/diff.** Steps 13-19 are post hoc: per-step SE is
  about 3 points, and these are single-step decoders.
  * *within*: 70, 72, 76, 76, 80, 83, 83;
  * *cross_rc*: 69, 69, 71, 72, 70, 69, 70;
  * *cross*: 65, 67, 70, 71, 70, 70, 70.

  Read this way:
  * There is **no offset** (cross_rc ≈ cross).
  * The trained-delay decoder levels off at about 70 % from step 15, while the
    refitted one climbs to 83 % along with PFC's late rise. This late part is
    in a format the 4-30 code does not read; lateness and drift cannot be
    separated here.
  * Averaged over 13-19: within 77.1, cross_rc 70.0, cross 69.0 (+7.1, below
    the bar). This fits behaviour (70.3 % on that pass) and the refitted
    response-window decoder (78.1 %). It is a fit, not a test.
  * **Even a perfect M1 readout would top out at about 77 % at 35-45** (83 % only
    at the last two steps), so a readout-only fix could not pass the bar.

**Lesion map on a4_s0** (`a4_lesion.log`; delays 4-30 only, intact match 99.1 %;
256 trials/task, so differences under about 8 points are noise; ~50 % is chance
on match's two-way choice and ~11 % is complete failure):
* **Match-specific:** Aud_Cortex and Temporal_Assoc (match 11.1 %, now and recall
  intact). MGB (23.6 %) and TRN (50.5 %) are mostly match-specific but also cost
  now/recall 5-16 points.
* **General input/output paths:** PFC (6.9 %), LGB (49.5 %) and V1 (48.1 %) also
  wipe out now and recall.
* Parietal_Assoc: 76.4 %.
* **Premotor + SMA: no measurable cost at 4-30** (94.0 %, −5.1). In a3 it cost
  half (38.3 %), so the continuation changed which route carries match. That
  the direct PFC → M1 path suffices is an untested hypothesis. The map says
  nothing about Premotor at 35-45, where D2 put the loss.
* **Dead weight, confirmed:** Striatum, GPi, Thal_MD, Thal_VA/VL, hippocampus,
  amygdala, cerebellar cortex, VTA and LC cost 0.0 on all three tasks;
  Nuc_Basalis at most 1.4 and Raphe 2.3 on match. The task uses no basal
  ganglia, cerebellum, limbic regions or neuromodulators, which weakens the
  "connectome-constrained" claim.

## Attempt 5 — retrain both seeds with a longer, holding schedule

Approved by the user: retrain both seeds from scratch with a longer schedule, so
the learning rate is not near zero when they leave the plateau; log when each
seed leaves it; same acceptance test.

```bash
OMP_NUM_THREADS=8 python -m brain_sim.run train --seed 0 --steps 6000 --lr 3e-3 --adaptation \
    --schedule hold --hold 900 2500 3e-4 1000 --checkpoint-every 500 --out brain_sim/_runs/a5_s0.pt
# same with --seed 1 --out brain_sim/_runs/a5_s1.pt, run in parallel
```

**Pre-registered before the run:**
* **Schedule** (`hold_schedule_lambda`): linear warm-up from 1.2e-4 to 3e-3 over
  900 steps, cosine down to 3e-4 by step 2500, hold at 3e-4 until step 5000,
  cosine anneal to 0 over the last 1000. Initialisation, data stream (seed+1)
  and adaptation are as in attempt 3, so the schedule is the main difference.
* **Plateau markers** (post-go loss EMA, weight 0.01/step, printed every 50
  steps with the lr):
  * *entered*: EMA < 0.26 after step 200 (printed);
  * *departure onset*: first logged EMA < 0.235 (read from the log);
  * *left*: EMA < 0.20 (printed).

  Report the step and lr for each, and left − entered as the time spent on the
  plateau. The 0.20 marker lags the real departure by about 100-250 steps.
* **Decides:** the deterministic 1024-trial eval per seed. Pass = match ≥ 85 %
  at 4-30 **and** 35-45 on **both** seeds, with now, recall, silence and catch
  ≥ 95 %.
* **No extensions.** A seed still on the plateau at step 5000, or at the end,
  is the result: no extra steps, no resume from `.partial.pt`, no rerun.
  Partial checkpoints are safety copies only, never scored and never used to
  pick a step. Attempt 5 is the last approved attempt; stop and report after it.
* **What it targets:** the plateau escape (seed 1 never left; seed 0 left only
  as the lr reached ~0). It does **not** target the measured causes of the
  35-45 failure: item-1 loss in TA, and the Premotor → M1 → behaviour drop.
  Attempt 4's full escape took 35-45 only from 70 to 75.5 %. The likely outcome
  is that seed 1 now learns and both seeds still fail at 35-45. LR alone also
  may not explain seed 1, which spent steps 2450-3000 at 4e-4 → 0 without
  leaving.
* Afterwards: `decode --timecourse` at both delay ranges for each seed.

Before launch, on a4_s0: the deterministic eval twice in separate processes
(must match), 4096-trial evals on a4_s0 and a3_s0 (better estimates only),
`decode --cross-delay`, and `lesion --trials 256`. `lesion_sweep` uses delays
4-30 only, where a4 is at ~98 %, so the map shows what carries the trained
task, not the 35-45 failure. At 256 trials, differences under about 8 points
are noise.

## Attempt 5 — result: FAILED (seed 0 at delays 35-45)

**Deciding eval** (deterministic, 1024 trials):

| seed | match 4-30 | match 35-45 | now / recall / silence / catch |
|---|---|---|---|
| 0 | 100 % | **82.4 %** | ≥ 99.4 % |
| 1 | 100 % | 93.4 % | ≥ 99.4 % |

Seed 0 is under the 85 % bar at 35-45, so attempt 5 fails as pre-registered.
At 1024 trials 82.4 % has a standard error of about 1.2 points, about two
below the bar. The end-of-training 256-trial eval showed 85.2 % for seed 0. It
is a noisier sample, within that noise, and does not decide. No larger eval was
run to re-decide it.

**The pre-registered prediction failed on seed 1.** It said "both seeds still
fail at 35-45"; seed 1 passes at 93.4 %. So a seed can pass at 35-45 without
training on long delays. That rests on one seed of two, and it does not show
that the schedule fixes the 35-45 failure.

**Plateau markers** (post-go loss EMA):

| seed | entered (EMA < 0.26) | onset (first logged EMA < 0.235) | left (EMA < 0.20) | left − entered | steps left after leaving |
|---|---|---|---|---|---|
| 0 | 1382, lr 2.44e-3 | 2900, lr 3.0e-4 | 3127, lr 3.0e-4 | 1745 | 2873 |
| 1 | 1111, lr 2.89e-3 | 1800, lr 1.39e-3 | 1851, lr 1.26e-3 | 740 | 4149 |

The EMA is printed to 3 decimals and reads 0.235 at s0 step 2850 and s1 step
1750, so onset may be 50 steps earlier on each seed. Seed 1 escaped this time
(in attempt 3 it never did), but **the hold cannot take credit for both
escapes**:
* seed 0 left during the 3e-4 hold, after sitting flat for about 1,500 steps
  while the lr fell from 2.4e-3 to 3e-4;
* seed 1 left during the cosine decay (1.26e-3), before the hold began at step
  2500.

The peak lr (3e-3) and the schedule length also differ from attempt 3, so
seed 1's escape cannot be pinned on any one part of the schedule.

**Decode** (`a5_timecourse*.txt`; same/diff figures at ridge 0.01, response
window):

| | TA | PFC | M1 | behaviour (decode pass, held-out) |
|---|---|---|---|---|
| s0, 4-30 | 96.1 | 100 | 100 | 100 |
| s0, 35-45 | 80.5 | 79.3 | 81.2 | 82.4 |
| s1, 35-45 | 91.0 | 95.7 | 96.9 | 95.7 |
| a4_s0, 35-45 (reference) | 82.0 | 82.8 | 78.1 | 70.3 |

The 82.4 % in this table comes from the decode pass. It is a separate sample
from the deciding eval, and the two happen to agree.

* In a5 seed 0 at 35-45, nothing is lost between PFC and M1. Same/diff is
  already at about 80 % in TA and PFC, so the limit is upstream. Premotor and
  SMA were not decoded on a5, so the a4 Premotor → M1 finding is neither
  confirmed nor ruled out here.
* **The two seeds differ in two ways that move together**, and two seeds cannot
  separate them:
  * **Item-1 retention in TA.** Seed 0's item 1 is 95 at probe onset and 78 by
    step 5; across the probe window it is 89.5 %, against 100 % for seed 1.
  * **When the comparison forms.** Seed 1's TA same/diff is 69/78/86 at probe
    steps 3-5 (probe window 72.7 %) while item 1 is still at 100. Seed 0 is
    58/63 at steps 4-5 (probe window 55.9 %) and reaches about 77-79 only at
    steps 8-10, by which time its item 1 has fallen to 75-85.

  So seed 1 may pass because it holds item 1, or because it compares before
  item 1 fades. Both lose item 1 by the end (TA 77 vs 71 at step 19).
  Training also differs: seed 1 left the plateau at a higher lr and had about
  4,150 steps after leaving, against about 2,870 for seed 0.
* No lesion map was run on a5. The dead-weight finding (basal ganglia,
  cerebellum, limbic and neuromodulatory regions cost nothing) is from a4_s0
  only.

Attempt 5 was the last approved attempt. Stopped here; no fix was proposed or
run.

## Cross-delay decode on a6 seeds 2, 5, 6 (pre-registration; diagnostic, no training)

Approved by the user. The question is the one from the attempt-6 result. In
failing seeds 2 and 6, M1 same/diff at 35-45 is decodable at about 91 %, as in
passing seed 5, yet behaviour is 7-10 points lower. Is that because the 35-45
code is in a format the 4-30 code does not read?

```bash
python -m brain_sim.run decode --ckpt brain_sim/_runs/a6_sS.pt --cross-delay   # S = 2, 5, 6
```

The same command and defaults as a3/a4: 512 trials per range, ridge 1, the
pre-registered window of steps 6-13, and the drift bar within − cross_rc ≥ 10.

**Pre-registered reading (readout drift, "RD"):**
* **Comparator:** behaviour on the *same* trials. The test pass of the
  cross-delay decode uses the same trials, noise and half split as
  `decode --timecourse --delay 35 45`: trial seed 4242, noise seed 0, no catch
  trials. That pass printed held-out behaviour of 82.4 / 89.1 / 79.7 % for
  seeds 2 / 5 / 6. The 1024-trial eval (82.9 / 90.6 / 82.1) is secondary.
* **Reproduction check:** the M1 same/diff `within` row must equal the M1 same
  row of `a6_timecourse_long_sS.txt` exactly. If not, stop and report.
* **Primary measure:** M1 same/diff averaged over steps 13-19 (the scored
  response window). It is taken unrounded from the returned dict, by a
  driver script, not from the printed whole-percent rows.
  * **`within` is already known** from the time-course rows: about 92 / 90 /
    90 for seeds 2 / 5 / 6. So the test reduces to one unknown, `cross`
    (fitted on 4-30, the closest proxy for what the trained readout reads).
  * Written as a prediction, RD says `cross` ≈ behaviour, about 82 / 89 / 80.
* **RD supported** for a failing seed (2 or 6) if both hold:
  * within − cross ≥ 5 points (a loose bar: about 1.7 SE for a 7-step average
    of correlated single-step decoders);
  * |cross − behaviour| ≤ 5.
* **Shift or format** (for a seed where RD is supported):
  * "offset" if `cross_rc` comes back to within 5 points of `within`;
  * "format" if it does not.
* **Control, seed 5:** it needs within − cross < 5 **and**
  |cross − behaviour| ≤ 5. If its `cross` is more than 5 below its behaviour,
  a decoder fitted on 4-30 is not a valid stand-in for the trained readout.
  RD is then **untestable**, whatever seeds 2 and 6 show.
* **Error check** (the readout picks among 8 classes, while the decoders are
  binary). On the same held-out trials, split each seed's errors into a
  same/different swap or an answer in classes 2-7. If more than half of a
  failing seed's errors are in classes 2-7, RD is **moot** for that seed.
* **Outcomes:**
  * RD supported on both failing seeds and the control passes: "the failing
    seeds' shortfall is readout drift (offset/format)" (correlational, three
    seeds);
  * on one failing seed only: "mixed";
  * on neither: "not readout drift; the decode/behaviour gap is unexplained";
  * the control fails within − cross < 5 (seed 5 drifts too): RD cannot
    explain pass versus fail;
  * the control fails the behaviour match: "untestable".
* The standard 6-13 output (item 1, same/diff, drift bar) is reported as
  secondary and descriptive.
* No other seeds and no other options. Nothing is fitted to behaviour.
  Driver: `_runs/a6_crossdelay.py`. It reuses `cross_delay_decoding` and
  rebuilds behaviour exactly as `match_timecourse` does. The model and the
  library code are unchanged.

### Cross-delay decode — result: RD supported on both failing seeds ("offset", marginal)

`_runs/a6_crossdelay_s{2,5,6}.txt` and `a6_crossdelay_summary.txt` (driver
`a6_crossdelay.py`). The reproduction check passed on all three seeds: the
`within` rows equal the time-course rows, and the rebuilt held-out behaviour
equals the decode pass exactly (82.4 / 89.1 / 79.7).

M1 same/diff, steps 13-19, unrounded:

| seed | behaviour | within | cross | cross_rc | within − cross | \|cross − beh\| | within − cross_rc | errors: swap / class 2-7 |
|---|---|---|---|---|---|---|---|---|
| 2 (fail) | 82.4 | 92.0 | 86.4 | 88.0 | **+5.5** | 4.0 | +4.0 | 45 / 0 |
| 6 (fail) | 79.7 | 90.1 | 81.1 | 85.3 | **+8.9** | 1.5 | +4.7 | 52 / 0 |
| 5 (pass, control) | 89.1 | 89.9 | 88.7 | 89.2 | +1.2 | 0.4 | +0.7 | 28 / 0 |

**Reading, by the pre-registered rules:**
* **Error check:** every error on all three seeds is a same/different swap,
  with none in classes 2-7, so RD is not moot.
* **Seed 6:** RD supported (+8.9, cross within 1.5 of behaviour). "Offset":
  cross_rc comes back to within 4.7 of within.
* **Seed 2:** RD supported, but only just (+5.5 against a bar of 5, |cross −
  beh| 4.0 against 5). "Offset" (4.0).
* **Control, seed 5:** passes both conditions (+1.2; 0.4).
* **Outcome by the rules: "the failing seeds' shortfall is readout drift"**,
  labelled "offset" by the letter of the rule. A decoder fitted on 4-30 reads
  M1 at 35-45 about as well as the model behaves, and a decoder refitted on
  35-45 reads 6-9 points more.
* **The type is not determined.** Re-centring recovers only about ¼ of the
  gap in seed 2 (1.5 of 5.5) and about ½ in seed 6 (4.2 of 8.9). In seed 2 the
  offset rule had almost no power: cross was already 5.5 from within.
  Per step (13-19):

  | | within | cross | cross_rc |
  |---|---|---|---|
  | s2 | 91 92 92 92 92 92 93 | 77 82 86 87 91 91 91 | 81 86 88 90 91 91 89 |
  | s6 | 88 89 91 92 91 89 89 | 80 80 80 82 82 82 82 | 86 86 86 86 85 84 84 |

  * **Seed 2: a lag.** Cross catches up with within by step 17. This is like
    a4's late component, not a constant offset.
  * **Seed 6: a steady gap of about 8 points.** Re-centring recovers about
    half of it.
* **Caveats:**
  * Three seeds, correlational; seed 2 clears its RD bars by 0.5 and 1.0.
  * cross_rc re-centres with the 35-45 mean, which a fixed readout does not
    see. It describes the mechanism; it is not a proposed fix.
  * Seed 5 shows neither the gap nor the drift, and nothing here says why.

Secondary, steps 6-13 (descriptive):
* Item 1 drifts strongly in all three seeds, the passing seed included (TA
  +29 to +42, PFC +34 to +60, M1 +33 to +42). So item-1 drift does not
  separate pass from fail, as D1 already found for a3.
* Same/diff never reaches the 10-point drift bar (+1.5 to +6.2).

## Plateau-timing hypothesis (pre-registered, open — NOT run; Stage 1b closed)

**Hypothesis (PT):** with the attempt-5 recipe, a seed passes at 35-45 when it
leaves the plateau before the lr hold begins (step 2500, lr ≥ 3e-4 and still
decaying). Seeds that leave during the 3e-4 hold reach 100 % at 4-30 but stay
at about 80-83 % at 35-45. This was found post hoc in attempt 6:
* both passers left at steps 1851 and 1655;
* all four other learners left at steps 3031-3945;
* exact one-sided p = 1/15 on those seeds.

It is therefore **not** tested by them. A test needs new data.

**Prediction:** among learners, early leavers pass at 35-45 more often than
late leavers.

**Definitions:**
* *learner*: match at 4-30 ≥ 85 % on the 1024-trial eval;
* *early*: the `[plateau] left` step < 2500;
* *late*: the left step ≥ 2500;
* *pass*: the full acceptance rule.

Seeds that never leave the plateau are excluded and counted separately. Learners
without a `left` marker are flagged in the report:
* one that never entered the plateau counts as "early" (it never sat on it
  during the hold);
* one that entered but never logged `left` counts as "late" (it was still on
  the plateau at the hold).

The `left` marker lags the real departure by about 100-250 steps, so a seed
that departs at about 2350 counts as "late". That is accepted because it is
fixed in advance.

**Test (confirmatory, new seeds only):**
* Seeds 7-16 (10 seeds), exactly the attempt-5 recipe (as in
  `attempt6.sh`). Seeds 0-6 are not pooled, because they generated the
  hypothesis.
* One-sided Fisher exact test on the 2×2 table early/late × pass/fail.
* **Bar: p < 0.05.**
* **Uninformative** if, given the observed margins (number of early and late
  learners and total passes), even the most favourable table cannot reach
  p < 0.05. For example, with 2 early and 2 late learners the smallest
  possible p is 1/6. No seeds are added in that case.
* **Power:** if seeds 7-16 look like seeds 0-6 (about 9 learners, about 3
  early), only a near-perfect split passes: 3/3 against 0/6 gives p ≈ 0.012,
  3/3 against 1/6 gives 0.048, and 2/3 against 0/6 gives 0.083, which fails.
  Ten seeds (about 12 hours) can confirm PT only if the split is almost
  perfect.
* **Falsified if** p ≥ 0.05 and the pass rate among early leavers is no
  higher than among late leavers.
* **"Not confirmed (direction consistent)"** if p ≥ 0.05 but early leavers
  pass more often. No seeds are added in that case either.
* Secondary: Spearman of the left step against 35-45 match among learners,
  descriptive.
* The pass rate over the 10 seeds is reported as well (reliability of the
  recipe).

**Limits:**
* This is observational. A seed's escape step is not assigned, so a positive
  result would still not show that timing *causes* the pass. A third factor
  could set both, for example a fast-learning initialisation.
* A causal test would have to manipulate timing, for example by holding the lr
  higher. That changes the recipe, making it a fix, and is out of scope here.
* Cost: about 6 hours on this machine (5 seeds in parallel took 5 h 50 m),
  so about 12 hours for 10 seeds.

## Attempt 6 — result: the recipe passes on 2 of 7 seeds

All five runs reached step 6000 with exit 0, with no crashes and no reruns.
They ran in parallel (OMP 3) under `caffeinate -i`, 04:10-10:03.

**Deciding eval** (1024 trials) and plateau markers (`a6_analysis.txt`):

| seed | match 4-30 | match 35-45 | other tasks | pass | plateau entered / onset / left (step@lr) |
|---|---|---|---|---|---|
| 0 (a5) | 100 | 82.4 | ≥ 99.4 | no | 1382@2.4e-3 / 2900@3e-4 / 3127@3e-4 |
| 1 (a5) | 100 | 93.4 | 100 | **yes** | 1111@2.9e-3 / 1800@1.4e-3 / 1851@1.26e-3 |
| 2 | 100 | 82.9 | 100 | no | 1614@1.9e-3 / 3850@3e-4 / 3945@3e-4 |
| 3 | 85.2 | 80.3 | 100 | no | 1594@1.9e-3 / 2700@3e-4 / 3031@3e-4 |
| 4 | 64.2 | 54.3 | 100 | no | 1190@2.8e-3 / never / never |
| 5 | 100 | 90.6 | 100 | **yes** | 1455@2.3e-3 / 1600@1.9e-3 / 1655@1.77e-3 |
| 6 | 100 | 82.1 | 100 | no | 1231@2.7e-3 / 3450@3e-4 / 3557@3e-4 |

**Pass rate: 1/5 on seeds 2-6, 2/7 on seeds 0-6.** The recipe is not
reliable, and it is not declared a success on any subset.

**Explanation test** (pre-registered; n = 6 seeds with 4-30 ≥ 85):

| measure | rho vs 35-45 | p (exact) | bar at n = 6 | n = 7, all seeds |
|---|---|---|---|---|
| R: TA item 1, probe window | +0.21 | 0.73 | 0.89 | +0.26 |
| C: TA same/diff, probe window | +0.93 | 0.017 | 0.89 | +0.95 |

The prediction was "not separated". The literal outcome is that C correlates
and R does not. Read with these caveats; all of it is correlational:
* **C clears the bar by the letter, but it is fragile.**
  * It is carried by seed 1 at the top (C 72.7) and seed 3 at the bottom.
  * Seed 3 enters the test at 85.2 % against an 85 % gate. Without it n = 5,
    the bar is 1.0, and C (rho ≈ 0.87) fails.
  * C does not separate passing seed 5 (59.8) from failing seeds 2 (59.8) and
    6 (59.4). All three form the comparison at step 6.
  * At 256 held-out trials the decode standard error is about 3 points, so
    the C ordering among seeds 0, 2, 3, 5 and 6 (53-60) is mostly noise.
* **R is at ceiling** (97-100 on 6 of 7 seeds), so its test is
  **uninformative**, not evidence against R.
* **The dissociation rule fires on seed 4 by the letter**: fade 20, formation
  11, fail, which would point to C. But seed 4 never left the plateau and
  fails at 4-30 too. The rule's text did not exclude non-learners; that was an
  oversight in the pre-registration. It is uninformative and not counted.

**Decode and behaviour disagree on the failing a6 seeds.** This is the
strongest finding, and it undercuts any upstream-timing account, C included.
Response-window same/diff (ridge 0.01) at 35-45 against behaviour on the
decode pass (held-out half):

| seed | TA | PFC | M1 | behaviour |
|---|---|---|---|---|
| 2 | 88.7 | 89.8 | 91.4 | 82.4 |
| 6 | 90.2 | 92.2 | 90.6 | 79.7 |
| 5 (pass) | 90.2 | 93.0 | 91.4 | 89.1 |
| 3 | 82.0 | 89.5 | 84.0 | 81.6 |
| a5 s0 | 80.5 | 79.3 | 81.2 | 82.4 |
| a5 s1 (pass) | 91.0 | 95.7 | 96.9 | 95.7 |

* In seeds 2 and 6 the comparison is as decodable in M1 as in passing seed 5,
  yet behaviour is 7-10 points lower. Their shortfall lies at or after M1's
  output, not upstream.
* For a5 s0, decode and behaviour agreed, which is why the attempt-5 section
  says "the limit is upstream". That does not carry over.
* A likely reading: the decoder, fitted on 35-45 trials, finds a code the
  readout (fitted on 4-30) does not use. That is drift across delay ranges.
  A cross-delay decode on seeds 2, 5 and 6 would test it (no training). It is
  not run: it needs the user's approval.

**Post-hoc observation (not pre-registered, not a test):**
* Both passing seeds left the plateau during the cosine decay, before the 3e-4
  hold, at steps 1851 and 1655 (lr 1.26e-3 and 1.77e-3).
* All four other learners left during the hold, at steps 3031-3945, and score
  80-83.
* Even as a perfect split (2/2 against 0/4) its exact one-sided p is only
  1/15 ≈ 0.07.
* Seed 3, the earliest hold-time leaver, scores the worst, so this is not a
  clean dose-response in training after the escape.

**Lesion map on a5_s0 and a5_s1** (`a5_lesion_s*.log`; 256 trials, delays 4-30
only, so it says nothing about the 35-45 gap; differences under about 8 points
are noise):
* **Cost nothing on both seeds** (≤ 2 points):
  * Premotor+SMA, Thal_MD and Thal_VA/VL;
  * striatum, GPi, hippocampus, amygdala and cerebellar cortex;
  * all four neuromodulatory nuclei.
* **Carry match:**
  * LGB, V1, MGB and Aud_Cortex;
  * TA (80-86), PFC (88-97) and TRN (about 41);
  * Parietal: 11 on s0, barely above noise; 52 on s1, a real between-seed
    difference.
* On trained delays the task runs through the sensory relays, sensory
  cortices, TA, PFC, TRN and partly Parietal. The rest of the 92-region graph
  does no measurable work, so the "connectome-constrained" claim is
  correspondingly weak.
* Premotor+SMA costs 0 on both seeds. At least on trained delays, the a4
  "Premotor → M1" account does not describe a pathway the model relies on.

Attempt 6 was the last approved attempt. Stopped here.

## Attempt 6 — reliability of the attempt-5 recipe (pre-registration)

Approved by the user: train seeds 2, 3, 4, 5 and 6 with exactly the attempt-5
recipe, overnight, with no fixes and no new ideas. The purpose is to measure
how reliable the recipe is.

```bash
caffeinate -i ... python -m brain_sim.run train --seed S --steps 6000 --lr 3e-3 --adaptation \
    --schedule hold --hold 900 2500 3e-4 1000 --checkpoint-every 500 --out brain_sim/_runs/a6_sS.pt
```

**Pre-registered before the run:**
* **Decides:** the deterministic 1024-trial eval per seed, with the same
  thresholds as before: match ≥ 85 % at 4-30 **and** 35-45, and now, recall,
  silence and catch ≥ 95 %. The headline is the **pass rate**. It is reported
  over seeds 2-6 (new), and also over seeds 0-6 with seeds 0 and 1 from
  attempt 5. The recipe is not declared a success on a subset.
* **Per seed:**
  * plateau entered / onset (first logged EMA < 0.235) / left, with step and lr;
  * the 1024-trial eval;
  * `decode --timecourse` at 4-30 and 35-45.
* **No extensions, no reruns, no partial scoring,** as in attempt 5. The
  exception: a crash (a non-zero exit, or an exception) is fixed and that seed
  is rerun from scratch with the same command. A crash fix must not change the
  training computation; otherwise stop and report. Any rerun is noted here.
* **The two explanations** for the seed 0 / seed 1 difference, measured at
  delays 35-45 from the Temporal_Assoc (TA) rows of
  `decode --timecourse --delay 35 45`. This is the same command, trial count
  and options as `a5_timecourse_long_s*.txt` (no `--with-premotor`), because
  seeds 0 and 1 are pooled into the same test.
  * **Primary (one continuous number each; these go into the test):**
    * **(R) item-1 retention**: TA item 1 averaged over the probe window
      (seed 0 89.5 %, seed 1 100 %);
    * **(C) early comparison**: TA same/diff averaged over the probe window
      (seed 0 55.9 %, seed 1 72.7 %).
  * **Secondary (descriptive only):**
    * fade step = first of two consecutive steps 0-19 with TA item 1 < 90 %
      (20 if never);
    * formation step = first of two consecutive steps with TA same/diff ≥ 75 %
      (20 if never).
  * **Test:** the Spearman correlation of each primary measure with the 35-45
    match score from the 1024-trial eval, using average ranks for ties.
    * It runs only over seeds that pass match ≥ 85 % at 4-30, so that a seed
      that never learned cannot create both correlations by itself. An
      all-seed version is reported as secondary.
    * If fewer than 5 seeds qualify, the test is reported as uninformative.
    * With n = 7 only |rho| ≥ 0.79 counts (two-sided p ≈ 0.05; the bar is
      lower for larger n, about 0.89 at n = 6, 1.0 at n = 5).
  * **Dissociation rule** (secondary step measures):
    * a seed that keeps item 1 (fade 20) but forms the comparison late
      (≥ 8): if it passes 35-45 (≥ 85 %), that supports R; if it fails, that
      supports C;
    * a seed that forms early (≤ 5) but loses item 1 early (≤ 5): if it
      passes, that supports C; if it fails, that supports R.

    If both primary measures correlate and no seed dissociates, the result is
    "not separated". No attempt-5 seed dissociates (by the robust rules, seed 1
    fades at 14 and forms at 4; seed 0 fades at 1 and forms at 8), so
    "not separated" is the likely outcome. Any result is correlational, not
    causal.
* **Lesion map** on a5_s0 and a5_s1 (`lesion --trials 256`, delays 4-30 only;
  differences under about 8 points are noise). No training.
  Both seeds are at 100 % at 4-30, so the map shows only what carries the
  trained delays. It cannot explain the 35-45 difference between seed 0 and
  seed 1. Dead-weight regions are reported as for a4. A lesion run at 35-45
  would be a new idea and is out of scope.
* **Stop rule:** attempt 6 is the last approved attempt. When it ends, stop and
  report, whatever the pass rate: no "one more seed".
* **Resources:** 16 cores, 16 GB. The five seeds run in parallel with
  OMP_NUM_THREADS=3, after a memory check about a minute in. If memory is
  short, they run in sequence instead. Eval and decode jobs for seeds that have finished
  compete with seeds still training; that only stretches wall time. The Mac
  stays on its charger, because `caffeinate -i` does not stop lid-closed sleep
  on battery. On a crash rerun, the old `.partial.pt` is deleted first.

## Attempt 3 — activity-dependent adaptation: what was run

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
| match ≥ 85 % (at 4-30 and 35-45, every seed) | **not met** — attempt-5 recipe passes on **2/7 seeds** (1024 trials, 4-30 / 35-45): s0 100/82.4, s1 100/93.4, s2 100/82.9, s3 85.2/80.3, s4 64.2/54.3, s5 100/90.6, s6 100/82.1 |
| existing tests pass | 34 pass (pytest run; 33 test functions — 7 in `tests/` + 26 in `brain_sim/tests` — one parametrised over two seeds) |
| nothing outside `brain_sim/` changes | holds |

## Artefacts in `brain_sim/_runs/` (git-ignored)

| file | what |
|---|---|
| `base_s0.pt`, `base0.log` | 1000-step baseline, new regime — the diagnosis substrate |
| `a1_s0.pt`, `a1_s1.pt`, `a1_s*.log` | attempt 1, 3000 steps, both seeds |
| `a1_decode.txt` | probe-time decoding on both attempt-1 checkpoints |
| `a2_s0.log`, `a2_s1.log` | attempt 2, killed at step 400 — logs only, no weights |
| `a3_s0.pt`, `a3_s1.pt`, `a3_s*.log` | attempt 3, adaptation, 3000 steps, both seeds |
| `a3_decode.txt` | probe-time decoding on both attempt-3 checkpoints |
| `a3_lesion.log` | lesion sweep on the best checkpoint (`a3_s0`) |
| `a3_timecourse_s0.txt`, `a3_timecourse_s1.txt` | response-window / step-by-step decode, both attempt-3 checkpoints |
| `a3_timecourse_v2_s0.txt`, `a3_timecourse_v2_s1.txt` | same plus item 2 on different trials and group-residualised (reproduces the above exactly) |
| `a3_timecourse_long_s0.txt`, `a3_timecourse_long_s1.txt` | v2 time course at delays 35-45 |
| `a3_crossdelay_s0.txt`, `a3_crossdelay_s1.txt` | lost-vs-drifted: item-1 / same-diff decoders fitted on 4-30, tested on 35-45 |
| `a3_drift_*`, `a3_premotor_*`, `a1_crossdelay_s0.txt` | diagnostics D1-D3 |
| `a3_eval1024.txt` | a3_s0 eval on 1024 trials, like-for-like baseline for attempt 4 |
| `a4_s0.pt`, `a4_s0.log` | attempt 4: a3_s0 continued, 1500 steps, peak lr 5e-4 |
| `a4_eval1024.txt` | attempt 4 deciding eval |
| `a4_timecourse_s0.txt`, `a4_timecourse_long_s0.txt` | attempt 4 time course with Premotor/SMA, delays 4-30 and 35-45 |
| `a4_eval1024_det_run1.txt`, `_run2.txt` | deterministic eval, two processes, identical |
| `a4_eval4096.txt`, `a3_eval4096.txt` | 4096-trial deterministic evals (best estimates) |
| `a4_decodepass_check.txt` | decode-pass behaviour across trial seeds (70.3 % was a low draw) |
| `a4_crossdelay_s0.txt`, `a4_lesion.log` | a4_s0 cross-delay decode and lesion map |
| `a5_s0.pt`, `a5_s1.pt`, `a5_s*.log` | attempt 5: from scratch, 6000 steps, hold schedule, both seeds |
| `a5_s*.pt.partial.pt` | step-5500 safety copies — never scored |
| `a5_s0_eval1024.txt`, `a5_s1_eval1024.txt` | attempt 5 deciding evals |
| `a5_timecourse_s*.txt`, `a5_timecourse_long_s*.txt` | attempt 5 time course, delays 4-30 and 35-45 (no Premotor/SMA) |
| `a5_lesion_s0.log`, `a5_lesion_s1.log` | lesion map on both a5 seeds, 256 trials, delays 4-30 |
| `a6_s{2..6}.pt`, `a6_s*.log`, `a6_driver.log` | attempt 6: attempt-5 recipe on seeds 2-6; driver log (no crashes) |
| `a6_s*.pt.partial.pt` | step-5500 safety copies — never scored |
| `a6_s*_eval1024.txt` | attempt 6 deciding evals |
| `a6_timecourse_s*.txt`, `a6_timecourse_long_s*.txt` | attempt 6 time course, delays 4-30 and 35-45 |
| `attempt6.sh`, `attempt6_analyse.py`, `a6_analysis.txt` | driver, pre-registered analysis (Spearman, average ranks, exact permutation p), its output |
| `a6_crossdelay.py`, `a6_crossdelay_s{2,5,6}.txt`, `a6_crossdelay_summary.txt` | pre-registered cross-delay decode (RD) and its summary |
| `seed0.pt`, `seed1.pt` | stage-1a checkpoints, old task regime — not comparable |

## Stage 0 — result (automated, 2026-12-18 20:52; not yet checked by a session)

Written by `brain_sim/scripts/stage0_weekend.sh`. Raw files in `_runs/stage0/`.

Driver log:
```
[driver] start seeds=0 1 2 3 4 5 6 steps=6000 threads=2 commit=558e02b 2026-12-18 12:00:02
[driver] seed 5 train attempt 1 exit 0 2026-12-18 20:37:57
[driver] seed 2 train attempt 1 exit 0 2026-12-18 20:39:24
[driver] seed 4 train attempt 1 exit 0 2026-12-18 20:39:28
[driver] seed 3 train attempt 1 exit 0 2026-12-18 20:39:33
[driver] seed 6 train attempt 1 exit 0 2026-12-18 20:39:59
[driver] seed 0 train attempt 1 exit 0 2026-12-18 20:40:33
[driver] seed 1 train attempt 1 exit 0 2026-12-18 20:40:34
[driver] seed 5 done 2026-12-18 20:49:31
[driver] seed 2 done 2026-12-18 20:50:38
[driver] seed 4 done 2026-12-18 20:50:44
[driver] seed 3 done 2026-12-18 20:50:46
[driver] seed 6 done 2026-12-18 20:50:55
[driver] seed 0 done 2026-12-18 20:51:05
[driver] seed 1 done 2026-12-18 20:51:05
[driver] all seeds finished 2026-12-18 20:51:05
[driver] analysis written 2026-12-18 20:51:05
[driver] review written 2026-12-18 20:52:23
```

Pre-registered analysis (`stage0_analyse.py`):
```
seed | ATLAS 4-30 35-45 min(oth) pass plateau(ent/left) | SHUFFLED 4-30 35-45 min(oth) pass plateau(ent/left)
   0 | 100.0  82.4     99.4   no  1382/3127  | 100.0  97.0    100.0  yes   729/1587  |
   1 | 100.0  93.4    100.0  yes  1111/1851  |  99.9  69.6      0.0   no  3635/3924  |
   2 | 100.0  82.9    100.0   no  1614/3945  | 100.0  92.6    100.0  yes   509/550   |
   3 |  85.2  80.3    100.0   no  1594/3031  | 100.0  83.6     99.4   no  1154/2596  |
   4 |  64.2  54.3    100.0   no  1190/None  | 100.0  98.6    100.0  yes   671/783   |
   5 | 100.0  90.6    100.0  yes  1455/1655  | 100.0  85.9    100.0  yes   522/568   |
   6 | 100.0  82.1    100.0   no  1231/3557  | 100.0  99.8    100.0  yes   895/1122  |

pass rate: atlas 2/7, shuffled 5/7 (descriptive)
left the plateau: atlas 6/7, shuffled 7/7 (descriptive)

PRIMARY (unpaired, exact two-sided Mann-Whitney 7 vs 7, alpha 0.025 each; effect = median(atlas) - median(shuffled), bootstrap 95 % CI):
  match 4-30 : median atlas 100.0, shuffled 100.0; effect +0.0 [95% CI -14.8, +0.0]  U=20.0  p=0.4615  -> no detectable difference (prediction not refuted)
  match 35-45: median atlas  82.4, shuffled  92.6; effect -10.2 [95% CI -17.4, +4.7]  U=11.0  p=0.0973  -> no detectable difference (prediction not refuted)

LESION concentration (panel entries with cost >= 8.0 points; 256 trials, delays 4-30):
seed | atlas: any-task  match | shuffled: any-task  match
   0 |              8      8 |             11     10 |
   1 |              8      8 |             12     12 |
   2 |              9      7 |              8      6 |
   3 |              8      8 |             11      9 |
   4 |              8      8 |             13     11 |
   5 |              8      8 |              7      6 |
   6 |              8      8 |             11      9 |

zero-cost entries (all three costs < 2 points), by arm:
  atlas: Thal_MD (7/7), Striatum (7/7), GPi (7/7), Hippocampus (7/7), Amygdala (7/7), Cerebellar cortex (7/7), VTA (dopamine) (7/7), Raphe (serotonin) (7/7), Locus_Coeruleus (NE) (7/7), Thal_VA + Thal_VL (6/7), Premotor + SMA (5/7), Nuc_Basalis (ACh) (5/7)
  shuf : GPi (7/7), Raphe (serotonin) (7/7), Nuc_Basalis (ACh) (7/7), Parietal_Assoc (6/7), VTA (dopamine) (6/7), Thal_VA + Thal_VL (5/7), Amygdala (5/7), Thal_MD (5/7), Locus_Coeruleus (NE) (4/7), Cerebellar cortex (3/7), Temporal_Assoc (3/7), Hippocampus (3/7), Premotor + SMA (2/7), Striatum (1/7)
```

### Reviewer (automated)

# Stage 0 review: atlas vs shuffled wiring

## 1. Verdict

**`escalate`**

**Trigger: the stop rule.** Stage 0 had one approved attempt and it has been used. The pre-registration says Stage 0 "then stops for written conclusions" (HANDOFF lines 127 and 133-134). This is not a sign of a failed run. The run is clean and the pre-registered verdicts were applied as written. The user now decides how to close the stage.

**What I checked against the raw files:**
- **Run:** all 7 seeds exited 0 on the first attempt, with no crashes or retries (`driver.log`). All seven logs show the same recipe and 328,997 parameters, as in the atlas arm.
- **Evals:** every figure in the analysis table matches the 1024-trial files. The atlas re-evaluations reproduce the originals exactly.
- **Primary test:** I recomputed both U values and the medians by hand, and they match. I did not recompute the p-values or bootstrap intervals, because I cannot run code. The verdict code matches the registered rule.

| measure | atlas median | shuffled median | effect [95 % CI] | p | verdict |
|---|---|---|---|---|---|
| match 4-30 | 100.0 | 100.0 | 0.0 [-14.8, 0.0] | 0.46 | no detectable difference |
| match 35-45 | 82.4 | 92.6 | -10.2 [-17.4, +4.7] | 0.097 | no detectable difference |

- **Lesion counts:** recounted from the raw logs for all 7 shuffled seeds and spot-checked for the atlas. They match.

## 2. Issues

1. **The path-length confound is understated in the pre-registration.**
   - HANDOFF line 121 says no structural bias towards the shuffle is known, and line 61 calls path lengths "close to the atlas". `graph_metrics.txt` does not support that:
     - The shortest input→M1 path is 3 hops in 6 of 7 shuffles, against 4 in the atlas.
     - Mean hops from the inputs are 3.35-3.79 in all 7 shuffles, against 4.11.
   - This plausibly favours the shuffle, because stage 1b found that the comparison forms late.
   - The evidence that it explains the scores is weak. Seed 3, the only shuffle with a 4-hop minimum, scores 83.6 %. But seed 6 (mean 4.38) scores 99.8 %, while seed 1 (also 4.38) scores 69.6 %.
   - **To settle it:** correct the bias statement in the result section. Separating path length from wiring would need a path-matched shuffle, which is new training and the user's decision.

2. **"No detectable difference" must not become "the wiring doesn't matter", or "shuffled is better".**
   - The 35-45 interval allows anything from a 17-point shuffled advantage to a 5-point atlas advantage.
   - The 4-30 test had almost no room to detect anything: 5 of 7 atlas seeds and 6 of 7 shuffled seeds sit at 100.0 %.
   - The pass rates (5/7 vs 2/7) are descriptive. By my calculation, a two-sided Fisher test gives p ≈ 0.29.
   - The allowed wording is "prediction not refuted".

3. **The second half of the prediction looks wrong, and the analysis does not say so.**
   - The prediction was a "similar number of panel groups". Any-task counts are 8-9 in the atlas but 11, 12, 8, 11, 13, 7 and 11 in the shuffles (median 11).
   - Five of seven shuffles therefore spread the work over more groups. No bar was set, so this is descriptive.
   - Striatum costs nothing in 7/7 atlas seeds but in only 1/7 shuffles. Hippocampus and cerebellar cortex go from 7/7 to 3/7.
   - So the idleness of these regions is not simply because the task is too easy for them. It depends on where the atlas places them. That is worth stating.
   - It does not show that they perform a biological function. In a shuffled graph the region name means little.
   - GPi and Raphe cost nothing in all 14 networks, and nucleus basalis and VTA in nearly all. They are dead weight under either wiring.

4. **Shuffled seed 1 failed in a new way that the summary hides behind "0.0".**
   - It stays silent on 0 % of catch trials at both delay ranges. Before "go" at 35-45 it is silent only about 49 % of the time on now and recall (`shuf_s1_eval1024.txt`).
   - This is the Part A failure, answering without waiting for "go". No atlas seed with this recipe shows it.
   - Its 99.9 % match at 4-30 still counts in the primary test, as registered, but it is not a solved task.
   - Its plateau marker misleads. "Entered at 3635" is really the descent from a different, higher stall: smoothed post-go loss of about 0.40-0.44 from roughly step 900 to 3400.

5. **Plateau timing is tempting here and must not be counted as confirmation.**
   - The five shuffled seeds that left before step 2500 all passed. The two that left later (2596 and 3924) both failed.
   - This fits the open plateau-timing hypothesis, but that test is registered for atlas seeds 7-16 only. Seed 1 also failed on silence, a separate fault.
   - Report it as an observation. Do not pool it.

6. **Limits on what the lesion maps and evals can explain.**
   - Lesion maps cover delays 4-30 only, so they say nothing about the 35-45 gap.
   - No shuffled checkpoint has been decoded, so nothing shows why some shuffles generalise better.
   - A `decode --timecourse` at both ranges needs no training. It would show whether the comparison forms earlier in the shuffles, as the path-length account predicts. It is outside the registered plan, so it should be pre-registered and approved first. It should also come before any new training on this question.

7. **Scope of the claim.** The result concerns this atlas graph after pruning, with 36 input/output edges frozen, 32 units per region, these three tasks and a recipe tuned on the atlas. Validation of the atlas against real data is still deferred, so this is not a result about real brain wiring.

## סיכום

הניסוי הסתיים בלי תקלות: אימנו שבע רשתות שבהן החיבורים הפנימיים בין אזורי המוח עורבבו באקראי, והשווינו אותן לשבע הרשתות עם החיווט של האטלס. לא נמצא יתרון לחיווט של האטלס: בהמתנות ארוכות שלא היו באימון, הרשתות המעורבבות הצליחו במשימת ההשוואה בכ-93% (חציון) לעומת כ-82% באטלס. הפער הזה עדיין יכול להיות מקרי, ולכן אסור להסיק שהחיווט לא חשוב או שהמעורבב טוב יותר.

יש שתי הסתייגויות. ברשתות המעורבבות הדרך מהחושים לתנועה קצרה מעט יותר, וייתכן שזה עזר להן. בנוסף, אחת מהן לא למדה לחכות לאות "עכשיו", ולכן נכשלה אף שידעה את התשובות.

ממצא מעניין הוא שאזורים שלא תרמו דבר באטלס, כמו הסטריאטום, ההיפוקמפוס והמוחון, נכנסו לעבודה בחלק מהרשתות המעורבבות. כלומר, חוסר הפעילות שלהם קשור למקום שלהם בחיווט, ולא רק לכך שהמשימות קלות.

הניסיון היחיד שאושר לשלב 0 נוצל, ולכן עוצרים כאן וההחלטה שלך. אני ממליץ לסגור את השלב במסקנה "לא נמצא יתרון לאטלס, והשאלה לא הוכרעה". לפני כל אימון נוסף בשאלה הזו, כדאי לשקול בדיקה בלי אימון: האם ברשתות המעורבבות ההשוואה נוצרת מוקדם יותר.

## Stage 0 — result, checked by a session (2026-12-18)

The automated section above was checked against the raw files in
`_runs/stage0/`: the driver log, all 14 evals at 1024 trials, the lesion logs,
the training logs and `graph_metrics.txt`. A second reviewer pass re-derived
U, the exact p at 35-45 (167/3432 one-sided, so 0.0973 two-sided) and the
Fisher p. The bootstrap intervals were not recomputed.

The run was clean: every seed exited 0 on its first attempt, with no retries
and no crashes. The one approved attempt is used, so Stage 0 stops here for
the user's written conclusions.

**Pre-registered verdict:** no detectable difference on either measure. The
prediction is **not refuted**.

| measure | atlas median | shuffled median | effect [95 % CI] | p (exact MW) |
|---|---|---|---|---|
| match 4-30 | 100.0 | 100.0 | 0.0 [-14.8, 0.0] | 0.46 |
| match 35-45 | 82.4 | 92.6 | -10.2 [-17.4, +4.7] | 0.097 |

**Limits on the wording:**
* "Not refuted" does not mean "the wiring doesn't matter", and it does not
  mean "shuffled is better".
* The 35-45 interval runs from a 17-point shuffled advantage to a 5-point
  atlas advantage.
* The 4-30 measure had almost no room to show a difference: 5 of 7 atlas
  seeds and 6 of 7 shuffled seeds score 100.0 %.
* The full pass rates (shuffled 5/7, atlas 2/7) are descriptive. A two-sided
  Fisher test gives p = 0.29. The count is also fragile: shuffled seed 5
  passes at 85.9 % against the 85 % bar, with a standard error of about 1.1
  points.

**Learning speed (secondary measure, "how many leave the plateau, and when").**
This is the largest descriptive difference between the arms.

| arm | step at which each seed left the plateau | median |
|---|---|---|
| shuffled | 550, 568, 783, 1122, 1587, 2596, 3924 | 1122 |
| atlas | 1655, 1851, 3031, 3127, 3557, 3945, never (seed 4) | — |

* **Three shuffles (seeds 2, 4 and 5) never sat on a plateau.** Their markers
  are artefacts of a fast, smooth descent. For example, seed 2's post-go loss
  falls 0.257 → 0.205 → 0.139 → 0.031 over steps 400-550, and its EMA crosses
  both thresholds within 41 steps.
* **This runs against the stated bias.** The recipe was tuned on the atlas,
  yet the shuffles learned faster.
* **The 35-45 lead is confounded with it.** The shuffled arm's lead at 35-45
  cannot be separated from its early escape, made while the learning rate was
  still high. This is a correlation only.

**Plateau timing (an observation, not a test):**
* The five shuffles that left before step 2500 all passed. The two that left
  later (2596 and 3924) failed.
* This is not the contrast the open plateau-timing hypothesis is about,
  because three of the five early seeds never plateaued at all.
* That test is registered for atlas seeds 7-16 only, so these seeds are not
  pooled into it. Seed 1 also failed on silence, which is a separate fault.

**Path length (correcting the bias statement in part).** The
pre-registration lists no structural bias towards the shuffle. The table it
quotes (`mean in->M1`) is accurate, but it shows only part of the picture.
By column of `graph_metrics.txt`:

| column | atlas | shuffles | relation |
|---|---|---|---|
| `min in->M1` | 4 | 3 in 6 of 7 (4 in seed 3) | **shorter** |
| `hops from in` (input to all regions) | 4.11 | 3.35-3.79 | **shorter in every shuffle** |
| `mean in->M1` | 4.50 | 3.88-4.50 | **overlaps** (seeds 2 and 3 equal the atlas) |
| `hops to M1` | 2.86 | 2.47-2.93 | **overlaps** |
| reciprocity | 0.267 | 0.062-0.107 | **far lower** |

Within the shuffled arm, scores do not follow path length:
* On `hops from in`, seed 1 is among the shortest (3.38) and fails at
  69.6 %. Seed 6 is among the longest (3.77) and scores 99.8 %. That is the
  opposite of what a path-length advantage predicts.
* Seed 3, the only shuffle with a 4-hop minimum, scores 83.6 %.
* Seed 2 matches the atlas on `mean in->M1` and scores 92.6 %.

So shorter paths are a named possible bias, with no support inside the arm.
Separating them from wiring would need a path-matched shuffle, which means new
training and is the user's decision. The pre-registration text above is left
as it was registered.

**Lesions (descriptive; no bar was set):**
* **Groups carrying the task.** In 5 of 7 shuffles more groups carry the task
  than in any atlas seed: any-task counts are 11, 12, 11, 13 and 11, against
  8-9 in the atlas. Seeds 2 (8) and 5 (7) are inside or below the atlas
  range.
* **Idle regions:**
  * Striatum is idle (all costs < 2 points) in 7/7 atlas seeds, against
    1/7 shuffles. Raw logs: it costs ≥ 8 points in 5 of 7 shuffles.
  * Hippocampus and cerebellar cortex are idle in 7/7 atlas seeds, against
    3/7 shuffles. Each costs ≥ 8 points in 4 of 7 shuffles.
* **The counts are threshold-sensitive.** "Idle" means under 2 points while
  noise reaches about 8. For example, shuffled seed 5's Striatum (−6.0)
  counts as "not idle" but is noise.
* **Reading.** Where the atlas places these regions, not only easy tasks,
  seems to keep them idle. In a shuffled graph a region's name carries no
  biological meaning, so this is not evidence for a biological function.
* **Idle under both wirings:** GPi and Raphe (14/14), nucleus basalis and VTA
  (nearly all).
* **Delays covered:** the lesion maps cover delays 4-30 only, so they say
  nothing about the 35-45 gap.

**Shuffled seed 1 is a new failure.** It scores 99.9 % on match 4-30, which
counts in the primary test as registered. But it never learned to wait for
"go", even at the trained delays:
* catch trials: 0 % at both delay ranges;
* silent before "go" at 4-30: 79.7 % on now trials and 78.5 % on recall
  trials;
* silent before "go" at 35-45: about 49 % on both;
* pre-go loss: about 0.21-0.34 for the whole run (atlas runs reached 0.000).

The Stage 1b statement "Part A is solved" holds for atlas checkpoints only.
Seed 1's plateau marker ("entered" at 3635) is really the descent from a
different, higher stall: post-go EMA of about 0.44 → 0.40 from roughly step
900 to 3400.

**Scope:**
* The result is for:
  * this pruned atlas graph, with 36 input/output edges frozen;
  * 32 units per region;
  * three tasks;
  * a recipe tuned on the atlas.
* Atlas validation is still deferred, so this says nothing about real brain
  wiring.
* No shuffled checkpoint has been decoded.

**Open for the user:**
1. Close Stage 0 as "no atlas advantage found; not decided".
2. Optional diagnostic, no training: `decode --timecourse` on the shuffled
   checkpoints at both delay ranges. It needs a pre-registration and approval
   first. It should be read alongside the scored response window, not only
   the probe window.
3. A path-matched shuffle, or a learning-speed-matched comparison, needs new
   training, so it is the user's decision.

## Stage 0 — closed (user decision, 2026-12-19)

**Conclusion: "no atlas advantage found; not decided".** Neither primary test
detected a difference (match 4-30 p = 0.46; match 35-45 p = 0.097). This is
not evidence that the wiring does not matter.

**Exploratory observation (not pre-registered).** Shuffled networks left the
training plateau much earlier:
* shuffled median at step 1122;
* the six atlas seeds that left did so between steps 1655 and 3945, and atlas
  seed 4 never left;
* three shuffles never sat on a plateau at all.

Plateau exit was a registered secondary measure, but no test or bar was set
for comparing it between arms. It is recorded as an observation, to be tested
only in a future pre-registration.

**User decisions carried forward:**
1. **No retraining for Stage 0.** No path-matched or speed-matched rerun.
2. **From Stage 1 on, the standard wiring control is a path-length-matched
   shuffle.** It replaces the plain interior shuffle. Its exact matching rule
   is part of the Stage 1 pre-registration.
3. **Learning speed is a standard metric in every stage:** steps to plateau
   exit and steps to criterion, pre-registered alongside accuracy (ROADMAP).
4. **The formation-time check below is approved:** a diagnostic with no
   training.

## Stage 0 — formation-time check (pre-registration, 2026-12-19; exploratory, no training)

Approved by the user. **Question, as the measure can answer it:** does the
match answer (same/diff) become readable in M1 sooner after "go" in shuffled
networks? The path-length account predicts it would, because shuffles have
shorter minimum and input-to-all paths.

This measures **go-to-readout latency, not when the comparison itself
forms.** In every working atlas seed, M1 rises 2-4 steps after "go" (step 6),
while upstream regions already rise during the probe. Stage 1b found that the
comparison becomes readable late in the atlas network, in the response window.

This is **exploratory**. Stage 0 is closed and its verdict does not change
with this result.

**Driver:** `brain_sim/scripts/stage0_formation.py`. **Only the shuffled half
is blind.** The atlas M1 rows are in the Stage 1b reports, so the atlas
half-rise steps can already be computed from them:
* 4-30: about [9, 8, 9, 8, 14 or 20, 9, 10], median 9;
* 35-45: about [9, 8, 10, 10, 20, 8, 10], median 10.

The driver calls `diagnose.match_timecourse` exactly as
`run decode --timecourse [--delay 35 45]` does:
* 512 match trials, trial seed 4242, noise seed 0, no catch trials;
* decoders fitted on the first half and scored on the held-out second half;
* ridge 1;
* per-step same/diff values read unrounded from the returned dict.

It runs on the 7 atlas checkpoints (`a5_s0`, `a5_s1`, `a6_s2`-`a6_s6`) and the
7 shuffled checkpoints (`stage0/shuf_s0`-`s6`), at delays 4-30 and 35-45.

**Reproduction check (first):** each atlas M1 same row, rounded, must equal
the M1 same row of the earlier `a5_/a6_timecourse[_long]_sS.txt` report. If
any differs, the driver writes only the check and exits; stop and report.

**Primary measure: the M1 half-rise step.**
* **Definition:** the first step k from probe onset (0-19) at which held-out
  M1 same/diff decoding reaches 50 + (P − 50)/2 and stays at or above it
  through step 19.
* **P:** the seed's own plateau, the mean over the scored window (steps
  13-19). Using each seed's own plateau separates timing from final accuracy.
* **Never:** a seed whose P is under 60 %, or that never meets the
  criterion, scores 20.
* **Timing reference:** the probe is steps 0-5, "go" comes at 6, scoring
  starts at 13.

**Test:**
* For each range, an exact two-sided Mann-Whitney, 7 vs 7, unpaired, with
  α 0.025 per range.
* Effect = median(atlas) − median(shuffled), in steps, with a bootstrap 95 %
  CI (10,000 resamples, seed 20261218).
* **Outcomes:**
  * "shuffled form earlier" if p < 0.025 and the effect is > 0;
  * "atlas form earlier" if p < 0.025 and the effect is < 0;
  * otherwise "no detectable difference".

**Sensitivity (pre-registered; a reading rule, not a third test):** the
same test, 5 vs 5, without two networks that fail a competence check known
before the run.
* **Atlas s4:** its M1 plateau is about 55 % at 35-45, so it barely does the
  task.
* **Shuffled s1:** catch 0 %; it never learned to wait for "go".

The two push the ranks in the same direction ("shuffled earlier"), for
reasons unrelated to wiring. Rule: "shuffled form earlier" is reported as
such only if the sensitivity test also gives p < 0.025 with effect > 0.
Otherwise the result is reported as "depends on atlas s4 / shuffled s1".
"Atlas form earlier" needs no matching rule, because removing these two
networks can only make that outcome harder to reach. The driver applies this
rule itself and prints the final verdict.

**Secondary (descriptive only):**
* The M1 fractional crossing: linearly interpolated at the same threshold,
  to cut down ties. It gets the same test, but it is descriptive.
* PFC and Temporal_Assoc half-rise steps, **read within each arm only.** In a
  shuffled graph a region's name has no positional meaning, so they are not
  compared across arms.
* Spearman ρ over all 14 networks between the M1 half-rise step and the
  plateau-exit step (atlas seed 4 = 6000).

**Caveats, stated in advance:**
* **M1 is the readout region,** so its response-window decoding tracks
  behaviour by construction. Its *timing* is still informative. PFC and
  Temporal_Assoc are an upstream check within each arm only.
* **The resolution is about the size of the expected effect.**
  * Working atlas seeds span steps 8-10.
  * About half of the crossings are within about 1 point of the threshold.
  * Single-step decoding on 256 trials is noisy by about ±3 points.
  * A one-hop shorter path predicts about one step.
  * So **"no detectable difference" is not evidence against the path-length
    account.**
  * The smallest possible p is 2/3432 for 7 vs 7, and 2/252 for 5 vs 5.
* **Shuffled seed 1 is included in the primary test and excluded in the
  sensitivity test.** It never learned to wait for "go" (see the checked
  write-up).
* **A positive result would not isolate path length.** Learning speed and
  reciprocity differ between the arms too.
* **One run.** No other seeds, regions, thresholds or options are tried.
  Nothing is refitted after the numbers are seen.

**Outputs:**
* `_runs/stage0/fe_{atlas,shuf}_s{S}_{short,long}.txt`: the standard
  time-course reports.
* `_runs/stage0/fe_summary.txt`: this analysis.

### Stage 0 formation-time check — result (2026-12-19): no "shuffled earlier" verdict

Driver committed before the run (840dfd7). Outputs:
`_runs/stage0/fe_summary.txt` and 28 reports, `fe_{atlas,shuf}_s{S}_{short,long}.txt`.
**Reproduction check:** passed, with 14/14 atlas M1 rows identical to the
Stage 1b reports. The reviewer recomputed all 28 half-rise steps and the U
values.

**Erratum to the pre-registration** (the registered text above is left as it
was): the sensitivity test is **6 vs 6**, not "5 vs 5", because one network is
removed from each arm. Its minimum p is 2/924. The driver ran 6 vs 6
correctly; only the label was wrong, also in `fe_summary.txt` and the
driver's print line. No reading changes.

**Registered verdicts** (M1 half-rise step, from probe onset):

| range | atlas median | shuffled median | effect [95 % CI] | p (7 vs 7) | sensitivity 6 vs 6 | verdict |
|---|---|---|---|---|---|---|
| 4-30 | 9 | 7 | +2 [0, +4] | 0.042 | +1.5, p 0.14 | no detectable difference |
| 35-45 | 10 | 7 | +3 [0, +3] | 0.0198 | +2.5, p 0.067 | depends on atlas s4 / shuffled s1 |

* **Neither verdict is "shuffled form earlier".**
* **Direction.** All four estimates put the shuffles 1.5-3 steps earlier, and
  every CI reaches 0. So the direction is consistent but not established.
  * The 35-45 CI of [0, +3] is an artefact of whole-step medians. It does
    not exclude zero.
* **Atlas s4 drives the 35-45 primary result.** Its M1 plateau is 55 %, so it
  ranks slowest because it barely does the task, not because of the value 20.
  This is why the sensitivity rule exists.
* **Measurement noise.** Several crossings are within about 1 point of the
  threshold. As registered, there is no rerun with other trial seeds.

**Descriptive only (not registered; not evidence either way):**
* **Fractional crossing:** same direction, +1.6 steps at 4-30 and +2.8 at
  35-45. Its p values are not to be read as "nearly significant".
* **What M1 timing means differs between arms.** At step 5 (the last probe
  step, before "go"):
  * M1 same/diff is at 61-71 % in 4 of 7 shuffles (s2, s4, s5 and s6, in at
    least one range);
  * no atlas network exceeds 54 %, with noise of about ±3 points.

  So in several shuffles M1 already carries the answer before "go". The
  measure is best called "the step at which M1 reaches half of its own final
  decoding", not a go-triggered latency.
* **The effect is too large for a pure path-length story.** The
  pre-registration reasoned that one hop is about one step, but the estimates
  are 2-3 steps.
* **Learning speed vs path length:**
  * Pooled over 14 networks, the rank correlation between M1 half-rise and
    plateau exit is +0.58 at 4-30 and +0.71 at 35-45. This mostly reflects
    the gap between the arms, so it cannot separate three accounts: wiring,
    more training after an earlier exit, and path length.
  * Within the shuffled arm without s1, half-rise follows plateau exit
    almost in order: [6, 6, 7, 8, 9, 9] against [550, 1122, 568, 783, 1587,
    2596].
  * It does not follow path length:
    * s2 has the atlas's mean in->M1 (4.50) but rises at 6;
    * s0 has a 3-hop minimum but rises at 9.
* **PFC and Temporal_Assoc, within each arm only:**
  * Atlas: a cascade towards M1 around "go", with Temporal_Assoc (median 6) ≤
    PFC (7-8) < M1 (9-10).
  * Shuffles: no cascade. Temporal_Assoc is late (medians 12 and 9), PFC
    spreads from 4 to 20, and M1 (7) is as early as or earlier than both.
  * In a shuffled graph region names have no positional meaning. So this
    shows only that the atlas cascade order is not kept.

**Must not be claimed:**
* "shuffled networks form the comparison earlier";
* "this supports the path-length account";
* "atlas wiring slows the readout";
* anything about real brain wiring;
* the fractional crossing or the within-arm correlation as evidence;
* any change to the Stage 0 verdict, which stays "no atlas advantage found;
  not decided".

A comparison matched for training since plateau exit would need retraining,
because only final checkpoints were kept. That is the user's decision, and
Stage 0 is closed.

## Stage 1 — task battery (pre-registration, 2026-12-19, rev. 3; user decisions 2026-12-20; step 1 (code) approved, nothing trained)

**User decisions, 2026-12-20** (they settle every [USER] item below):
1. **Attempts: 3.** The pilot, the main run, and a reserve that is used only
   if the pilot fails. **A failed main run is a result, not a reason to use
   the reserve.**
2. **No without-feature arm (accepted deviation).** Stage 1 adds tasks, not a
   model feature, so there is no "without" arm. This deviates from the
   ROADMAP rule and is recorded here as such.
3. **Task cues go through MGB.**
4. **Only step 1 of §7 is approved:** code and tests, with no training.
   The pilot plan and its time estimate go to the user before any run.
* **Branch:** the name `sim-stage-1` was already taken by the first brain_sim
  commit (d0e4e03, from before the roadmap numbering, already on origin). This
  stage uses `sim-stage-1-battery`, created from `sim-stage-0`.


* **Branch:** `sim-stage-1-battery` (see above), created from `sim-stage-0`. `master` is unchanged.
* **Revision 2** addresses the reviewer's 13 points on revision 1.
* **Revision 3** addresses its second pass: the real attempt-5 schedule,
  per-condition bars, 7 vs 7 as the primary test, a saved feasibility output,
  lesion compute, and the reversal mapping.
* **Decisions only the user can make** are marked **[USER]**.

**Question (ROADMAP stage 1).** With a broader battery, do more brain regions
do measurable work? And does the wiring comparison still show no atlas
advantage across the full battery, now against the path-length-matched
shuffle? Stage 1b and Stage 0 found about 8 of 20 lesion groups carrying the
three working-memory tasks. Basal ganglia, cerebellum, hippocampus, amygdala
and the modulators cost nothing on every atlas seed.

### 0. Already checked (no training)

**Path-matched shuffle: feasible.** Output: `_runs/stage1/pathmatch_feasibility.txt`,
with a copy of the script beside it. The script moves into
`brain_sim/scripts/` with the code. The rule uses the unrounded atlas values:
* `min in->M1` equals the atlas value (4);
* |`mean in->M1` − 4.5| ≤ 0.15;
* |`hops from in` − 4.108696| ≤ 0.15.

Method: a constrained chain that starts from the atlas and proposes the same
degree- and sign-preserving interior swaps, with the 36 terminal edges frozen.
A swap is accepted only if both the path rule and the on-path rule still
hold, until there are 10 accepted swaps per interior edge.

| measure | result |
|---|---|
| seeds meeting the rule | 7/7 |
| plain shuffles (the Stage 0 control) meeting the rule | 0/7 |
| atlas interior edges kept | 19-25 of 189 (10-13 %) |
| acceptance rate of valid swaps | about 82 % |
| `mean in->M1` | 4.38-4.62 |
| `hops from in` | 3.97-4.08 |
| `hops to M1` (not matched) | 2.52-2.74, against 2.86 |
| reciprocity (not matched) | 0.053-0.116, against 0.267 |

* The 87-90 % rewiring shows that the path rule does not keep the network
  close to the atlas.
* Reciprocity and `hops to M1` remain differences between the arms, and are
  named as such.

### 1. What is built (code + tests; needs approval as a feature) — [USER]

**1a. The Yang et al. battery of 20 tasks.** Source: Yang, Joglekar, Song,
Newsome & Wang 2019, Nat. Neurosci. 22:297-306. It is ported to this model's
inputs and outputs:

* **Inputs.** They still enter only through the frozen sensory relays.
  * Modality 1 is an 8-direction ring into LGB, replacing the 8 one-hot
    items.
  * Modality 2 is an 8-direction ring into MGB.
  * Fixation and rule cues (one channel per task, 23 in all) also enter
    through MGB.
  * **Known lesion confound:** lesions of MGB or Aud_Cortex hit every task.
  * **[USER]** Rule cues through MGB (the current convention) or through a
    separate relay. Recommended: MGB.
* **Output.** The existing 9-class M1 readout. Classes 0-7 are directions,
  and class 8 means fixate / no response.
* **Scoring change (written now).**
  * For DMS, DNMS, DMC and DNMC and for the stop-cue task, class 8 is a valid
    answer on non-response trials. Accuracy there takes the argmax over all 9
    classes.
  * All other tasks keep today's argmax over classes 0-7.
  * **Always-silent baselines:** answering class 8 every time scores about
    50 % on the match family and 25 % on stop-cue. That is why these tasks get
    per-condition bars in §3.
* **Timeline, in steps.** Fixation 4, stimulus 1 for 6, then delay 1 of 4-30
  steps (35-45 held out).
  * **Two-stimulus tasks** (Dly DM ×5 and the DMS family) add stimulus 2 for
    6 steps, then a fixed delay 2 of 4 steps. The held-out range applies to
    delay 1 only.
  * **Response:** 14 steps; the first 7 are unscored.
  * **Trial length:** at most 64 steps in training and 79 at held-out delays.
  * **RT tasks:** fixation stays on, and the stimulus appears after 4-30
    steps. The 7 steps after stimulus onset are unscored, and the next 7 are
    scored.
* **Catch trials:** 15 %. "Go", or in RT tasks the stimulus, never arrives,
  and the network must stay silent throughout.
* **DM stimulus strengths** are chosen so that the ideal-observer accuracy
  under the input noise is ≥ 95 % for each DM task. This is computed and
  recorded before training, so the 85 % bar is reachable. **This is a
  deviation from Yang:** the DM tasks are easier than in the original.

**1b. Three added tasks,** with neutral names and a stated mechanism. They
are aimed at idle regions, but **a positive lesion result would not show the
biological role.** Stage 0 found that idleness depends on topology. Under
backprop, the "feedback" input is just another context input.
* **Interval reproduction:**
  * two MGB clicks, 4-12 steps apart. Intervals 14-16 are held out and
    reported descriptively only;
  * the network outputs class 0, starting that many steps after the second
    click;
  * correct if the onset is within ±2 steps and the output is silent before.
    (**Pre-data change, 2026-12-20:** ±max(1, 0.2 × interval) steps; see
    "Interval tolerance".)
* **Feedback-cued reversal:**
  * 3 rounds of 8 steps each (**pre-data change, 2026-12-20: 13 steps**, see
    "User decisions, second set");
  * each round shows one LGB stimulus at direction 0 or 4, at random;
  * **round 1** is answered by the default mapping, which is to respond at
    the stimulus direction, so it can always be answered;
  * after round 1, an MGB cue (2 channels: "keep" or "reverse") sets the
    mapping for rounds 2-3: the same direction for "keep", the opposite
    (0 ↔ 4) for "reverse";
  * scored on rounds 2-3, with "keep" and "reverse" trials each ≥ 85 %.
* **Stop cue:**
  * a Go trial in which, on 25 % of trials, a stop tone arrives 1-4 steps
    after the target;
  * on those trials the correct output is class 8 throughout.

**1c. Path-matched shuffle** (user decision), as in §0:
`shuffle_sim_graph(..., match_paths=True)`.
* Tests: the existing 10, plus "every result meets the path rule" and "≥ 75 %
  of interior edges rewired".
* If a seed fails the rule, that is reported before training. The rule is
  not loosened.

**1d. Learning-speed logging:**
* per-task rolling training accuracy (non-catch trials, scored as in the
  evaluation) every 50 steps;
* checkpoint evaluation every 500 steps, 256 trials per task.

### 2. Runs, and a fixed recipe and length

* **Recipe, fixed now.** The real attempt-5 schedule with existing code,
  stretched to a fixed length of **12,000 steps** for both the pilot and the
  main run: `--lr 3e-3 --adaptation --schedule hold --hold 900 2500 3e-4 1000
  --steps 12000`. That gives:
  * linear warm-up to 3e-3 over 900 steps;
  * cosine decay to 3e-4 by step 2500;
  * a hold at 3e-4 to step 11,000;
  * a cosine anneal over the last 1000 steps.

  Only the hold at the low rate is longer than in attempt 5.
* **Attempt 1, the pilot:** atlas seed 0 only.
  * It checks that the battery is learnable (H1 on one seed) and measures
    s/step at the longest trials.
  * It is **not** a test, and nothing is compared with it.
  * It sets nothing: neither the length nor any bar.
* **Attempt 2, the main run:** 7 atlas seeds (0-6) and 7 path-matched
  shuffled seeds (0-6), with wiring seed = training seed. The recipe is
  identical in both arms.
* **Reserve attempt:** usable only if the pilot fails H1. The user picks one
  recipe change, and the pilot repeats. That change is tuned on the atlas, so
  it is a bias towards the atlas.
* **Compute, upper bound:**
  * Stage 0 ran at 6 s/step at T = 56 with 7 concurrent jobs. At T = 64 that
    is about 7 s/step.
  * 12,000 steps then take about 23 h per batch of 7, and there are 2
    batches.
  * Lesions: 21 conditions × 23 tasks × 2 × 1024 trials is about 990k
    trials per network. At the Stage 0 rate of about 2k trials per minute per
    process, that is about 8-9 h per network, so about 18 h of wall time for
    14 networks run 7 at a time.
  * Checkpoint evaluations add a few hours.
  * Total about 65-70 h, so about 3 days of wall time, in two or three
    unattended runs. The dry run times one training step at T = 64/79 and one
    lesion pass.
  * **Censoring:** a fixed 12,000-step length censors slow seeds. Steps to
    criterion is then capped at 12,000.

### 3. Measures and bars (fixed now; they do not move)

**Per-task criterion, on 512 held-out trials at the trained delays:**
* Go, RT Go, Dly Go, Anti, RT Anti and Dly Anti: **≥ 95 %**, matching the
  Stage 1b bar for the easy tasks now and recall.
* All other tasks: **≥ 85 %**.
* **Per-condition bars:**
  * stop-cue: go trials ≥ 85 % **and** stop trials ≥ 85 % class 8;
  * DMS, DNMS, DMC and DNMC: match trials ≥ 85 % **and** non-match trials
    ≥ 85 %;
  * feedback-cued reversal: "keep" ≥ 85 % **and** "reverse" ≥ 85 %.

  These per-condition bars are new.
* For every task, silence before go (fixation-off) must be **≥ 95 %**,
  which is the Stage 1b value. Catch success must be **≥ 85 %**, which is a
  new bar: the Stage 1b scorecard had none.
* **Stated openly:** Stage 1b also required ≥ 85 % at delays 35-45 on every
  seed. That requirement is **not** part of this criterion. Generalisation is
  measured separately (H3, primary 2). This is a new and lower learnability
  bar than Stage 1b's.

**H1, learnability:**
* **A seed learns the battery if:**
  * ≥ 18 of the 20 Yang tasks meet the criterion, **and**
  * all 3 added tasks meet it.

  The added tasks are reported separately.
* **H1 passes only if all 7 atlas seeds learn the battery.** The pass rate is
  reported task by task.
* **Gate:** if fewer than 5 of 7 atlas seeds learn the battery, H2-H4 are
  descriptive only.

**H2, more regions do work (the main hypothesis):**
* **Panel:** the current 20 lesion-panel groups.
* **When a group "carries" a task:** its accuracy cost is ≥ 8 points on
  1024 trials (trial seed A), **and** ≥ 8 points again on an independent
  1024-trial set (trial seed B). The bar is replication, not 23 single
  looks.
  * At 1024 trials, the paired SE of a cost is about 1-1.5 points, so 8
    points is about 5-6 SE.
* **The baseline is recomputed under the same rule before any Stage 1 data.**
  It is the 7 Stage 0 atlas checkpoints on now, recall and match, and is a
  lesion diagnostic with no training. The 12-of-20 bar is about 1.5 × that
  baseline, and is fixed now at 12.
  * If the recomputed baseline is ≥ 10, the bar becomes "baseline + 4". This
    is fixed now, and is the only data-dependent element.
* **Bar 1:** on every atlas seed that learned the battery, ≥ 12 of 20 groups
  carry at least one task.
* **Bar 2:** on every such seed, at least one of {Striatum, Cerebellar
  cortex, Hippocampus, Amygdala, VTA} carries a task. It need not be the same
  group on every seed; each group is reported per seed.
* **Pass:** both bars hold, and all 7 atlas seeds learned the battery (H1).
  Otherwise H2 is reported as not passed, with the full counts.
* **Delays covered:** lesions are at the trained delays only.

**H3, wiring.** Atlas vs path-matched shuffle, **all 7 vs 7 seeds** (the
primary test, as in Stage 0).
* **Reading rule:** a "wiring difference" verdict stands only if the same
  test, restricted to the seeds that learned the battery, gives p < 0.025
  with the same sign. Otherwise it is reported as "depends on seeds that did
  not learn".
* **Test:** unpaired exact two-sided Mann-Whitney, α 0.025 each, with the
  median difference and a bootstrap 95 % CI.
* **Primary 1:** mean accuracy over the 23 tasks at the trained delays. A
  ceiling is likely, as in Stage 0, and this is stated now.
* **Primary 2:** mean accuracy at held-out delays 35-45 over the 11 delay
  tasks: Dly Go, Dly Anti, Dly DM1, Dly DM2, Ctx Dly DM1, Ctx Dly DM2, MultSen
  Dly DM, DMS, DNMS, DMC and DNMC.
* **Prediction:** no detectable difference (Stage 0). If p ≥ 0.025, the only
  allowed wording is "not refuted".
* **Lesion concentration:** compared between arms descriptively.

**H4, learning speed** (the ROADMAP standard metric). It is a test, and a
family separate from H3, with α 0.025 per measure.
* **Steps to criterion:** the first 500-step checkpoint at which the seed
  meets the H1 learning definition on the 256-trial evaluation. A seed that
  never does scores 12,000.
* **Time to half-way** (this replaces "plateau exit", which does not carry
  over to 23 tasks):
  * the first step at which the rolling battery-mean training accuracy
    exceeds the midpoint between its value at step 200 and 85 %;
  * 200 if it is already ≥ 85 % at step 200;
  * 12,000 if never.
* **Descriptive only:** per-task steps to criterion, and per-task plateau
  exits.
* **Predictions:**
  * **No difference** if Stage 0's speed gap came from path length, because
    the shuffle is now path-matched.
  * **"Shuffled faster"** would point to another property, for example
    reciprocity.
  * **"Atlas faster"** would point to a path-matched advantage for the atlas.
* This tests the path-length explanation of the Stage 0 observation. It is
  not a replication of that observation.

### 4. Controls versus the ROADMAP rules — [USER]

* **Shuffled-wiring control:** included, path-matched.
* **≥ 5 seeds:** 7 per arm.
* **Without-feature control: deviation.** No model feature is added in this
  stage. The input/output change (rings, about 25 more MGB channels) is a
  model change, but the old I/O cannot run the new tasks, so there is no
  "without" arm. **[USER]** Accept this deviation.
* **Every seed must pass:** H1 and H2 require 7/7. The 5/7 gate decides only
  whether H2-H4 are read as tests.

### 5. Attempts and stop rule — [USER]

* **Proposed: 3 attempts:** the pilot, the main run, and the reserve, which
  is only for a failed pilot.
* **Crashes:** as in Stage 0. One retry, then a crash-only fix.
* After the main run, Stage 1 stops for written conclusions, whatever the
  result.

### 6. Known biases

* **Towards the atlas:**
  * the recipe and timing come from six attempts on the atlas;
  * the reserve recipe change would also be tuned on the atlas.
* **Between the arms:**
  * reciprocity is lower in the shuffle;
  * `hops to M1` is 0.1-0.3 shorter.
* **Not comparable with Stage 1b:** the ring I/O replaces one-hot items, so
  the numbers cannot be compared.
* **The added tasks** are our own designs, with uncalibrated difficulty.
* **MGB carries every cue,** which is the lesion confound in §1a.

### 7. Order of work, each step only after approval

1. Code 1a-1d with tests; the DM ideal-observer table. Then the reviewer.
2. The H2 baseline under the replication rule: a lesion diagnostic on the
   Stage 0 atlas checkpoints, with no training.
3. A dry run: 30 steps per arm, the full pipeline, and s/step at T = 64/79.
4. The pilot (attempt 1). Then the reviewer, and a report.
5. The main run (attempt 2), only after the user's go-ahead.

## Stage 1 — step 1 done: code and tests (2026-12-20; nothing trained)

**Code** on `sim-stage-1-battery`:
* `battery.py`: the 23-task battery, its scoring, the per-task criterion
  (`task_passes`, `learns_battery`), and the DM ideal observer;
* `stage1.py`: training with learning-speed logging, evaluation, lesions,
  the DM table and a timing benchmark (CLI `python -m brain_sim.stage1`);
* `core.py`: `shuffle_sim_graph(..., match_paths=True)` and `path_metrics`;
* `model.py`, `run.py`: I/O sizes are now constructor and checkpoint
  fields. Old checkpoints load unchanged; a6_s2 was checked.
  `lesion_sweep` takes a trial seed, which the H2 baseline needs.
* `scripts/pathmatch_feasibility.py` (moved here) and
  `scripts/stage1_pilot.sh` (dry and run modes; not run).

**Tests:** 112 pass (44 old, 68 new in `tests/test_battery.py`). The
library's path-matched shuffle reproduces the §0 feasibility table exactly,
seed by seed: 1890 swaps, and the same edges kept and path values.

**Details the pre-registration left open, fixed now, before any run:**
* **Inputs:** MGB has 36 channels, which is 32 more than before (§1a said
  "about 25"):
  * ring 8;
  * fixation 1;
  * rule cues 23;
  * click, "keep", "reverse" and stop tone, 1 each.
  
  Gaussian input noise of 0.1 is on every channel at every step.
* **Go:** fixation off. RT tasks keep fixation on, and the stimulus appears
  at step 4 + (4-30). Non-delayed stimuli stay on to the end of the trial.
  The Go family, the DMS family and stop cue use modality 1 or 2 at random.
* **DM:**
  * the two stimuli are 90-270° apart;
  * mean strength U(0.8, 1.2), strengths m(1 ± c), with c from
    {0.06, 0.12, 0.24, 0.48} and a random sign;
  * Ctx DM: the same two directions in both modalities, with independent
    coherences;
  * MultSen DM: the signs agree across the two modalities and the sizes are
    independent.
* **Stop cue: interpretation.** §1b says the tone comes "1-4 steps after the
  target". Here that is read as 1-4 steps after **go** (fixation off), the
  countermanding convention. Read as after stimulus onset, the tone would
  come 10 or more steps before go, and the task would become remembering an
  instruction. The tone stays on to the end of the trial.
  * **Correction (reviewer, 2026-12-20):** this reading does **not** demand a
    reactive stop. The 7 steps after go are neither scored nor trained, so
    answering and then stopping costs nothing. The tone is still on in the
    scored window, so the task is in effect "tone present → class 8".
  * Only the scored window (go+7 to go+14) is class 8. The plan's "class 8
    throughout" holds only for that window.
  * A tone at go+4 reaches the readout at go+8, one step into the scored
    window.
  * **The choice between the two readings goes back to the user.**
* **Reversal** (superseded by the pre-data change to 13-step rounds, below):
  * rounds of 8 steps; the stimulus is on for all 8, fixation is off for the
    last 4, and the last 2 are scored;
  * a 2-step cue comes between rounds 1 and 2;
  * the 2 steps after each response window are not scored (the return to
    fixation);
  * a trial is correct if both rounds 2 and 3 are correct.
* **Interval:**
  * fixation stays on all trial;
  * click 1 comes at 4 + (4-20) steps;
  * the answer (class 0) is due one interval after click 2 and is trained to
    10 steps past that point;
  * the loss skips the ±2-step band around the due step;
  * in a catch trial, click 2 never comes;
  * scoring follows §1b: the first non-SILENT step must be class 0 and within
    ±2 steps of the due step. (**Superseded** by the pre-data change to a
    proportional window, below.)
* **Batches:** 64 trials, cycling through the 23 tasks from a random offset.
  Catch trials are spread evenly (10 per batch), and padding is to the
  longest trial.
* **Criterion (§3):** silence ≥ 95 % and catch ≥ 85 % are checked **per
  task**. Accuracy uses the logits averaged over the scored window, as
  before.
* **Learning speed:**
  * "rolling" training accuracy = per task, over the preceding 50-step block;
    the battery mean is the mean over the 23 tasks;
  * time to half-way therefore has 50-step resolution;
  * checkpoint evaluations use the fixed evaluation seed 31337, and the
    global RNG is saved and restored around them. A test checks that the
    training stream is unchanged.
* **Wiring seed = training seed;** data seed = seed + 1.

**DM ideal observer** (`stage1 observer`; 20,000 trials per task, seed 0). It
is a matched filter that sees only the first 6 steps of each stimulus, which
is a lower bound for the non-delayed DM tasks. The bar is ≥ 95 %; every task
passes:

| task | accuracy | task | accuracy |
|---|---|---|---|
| DM1 | 98.7 % | Dly DM1 | 98.8 % |
| DM2 | 98.7 % | Dly DM2 | 98.9 % |
| Ctx DM1 | 98.8 % | Ctx Dly DM1 | 98.9 % |
| Ctx DM2 | 99.0 % | Ctx Dly DM2 | 98.7 % |
| MultSen DM | 99.9 % | MultSen Dly DM | 99.9 % |

**Timing.** Measured with forward and backward passes only, no optimiser
step, nothing saved; batch 64 at T = 64, 2 threads each:

| run | time per step | eval trials per second |
|---|---|---|
| 1 process alone | 1.1-1.2 s | 129 |
| 7 at once | 6.5 s | 32 |

Throughput barely grows with concurrency.

### Pilot plan (attempt 1) — PROPOSED, waiting for the user

1. **Dry run:** `scripts/stage1_pilot.sh dry`. Both arms, 30 steps each,
   checkpoint evaluations every 10 steps, 16-trial evaluations. It checks the
   whole pipeline, the logs and the JSON outputs. About 5 minutes. It is not a
   result.
2. **Pilot:** `scripts/stage1_pilot.sh run`. Atlas seed 0 alone, the fixed
   recipe (12,000 steps), then the 512-trial evaluation: trained delays,
   delays 35-45 and intervals 14-16.
   * **Estimate:** 12,000 × about 1.2 s is about 4 h. 24 checkpoint
     evaluations (5,888 trials each) add about 20 min, and the final
     evaluation about 5 min. **About 4.5 h; upper bound 6 h.**
   * **Reported:** H1 on seed 0 (the per-task table, per condition,
     silence, catch), time to half-way, steps to criterion, and the measured
     time per step.
   * **Not a test.** Nothing is compared with it, and it sets no bar or
     length.
   * **If the pilot fails H1,** the user picks one recipe change, and the
     pilot repeats (the reserve). A failed main run is a result, not a reason
     to use the reserve.
3. **Not part of the pilot:** the H2 baseline (§7 step 2, a no-training
   lesion diagnostic on the Stage 0 checkpoints, about 1 h) waits for
   approval. It can run alongside the pilot.
4. **Main-run estimate, updated with the measured times:**
   * training: 12,000 × 6.5 s is about 22 h per batch of 7, so about 43 h
     for 2 batches;
   * lesions: about 990k trials at 32 trials per second is about 8.6 h per
     network, so about 17 h for 14 networks;
   * **total about 62-65 h,** within the §2 estimate.

### Reviewer on step 1 (2026-12-20): revise. What was done, and what waits for the user

**Measured: input-to-readout latency is 4 steps.** On untrained atlas and
path-matched models, with noise off, the logits first change 4 steps after
fixation goes off. This matches the pre-registered `min in->M1` of 4.
A new test asserts that every trained answer step comes at least 4 steps
after the go it depends on.
* 22 of 23 tasks pass this test.
* **Reversal fails it,** marked as an expected failure until the user decides.

**1. The reversal catch bar cannot be met as built (must be fixed before
the pilot).**
* In round 1, fixation goes off at step 8, and the output is trained on
  steps 10-11. It cannot see fixation-off before step 12.
* So in round 1 a catch trial cannot be told apart from a normal trial.
  Reversal catch success would be near 0, against the 85 % bar.
* Then no seed in either arm could learn the battery (H1 needs all 3 added
  tasks).
* The catch definition is not loosened. Options:
  * **(a)** Keep 3 rounds of 8 steps, with fixation off at round step 1
    instead of 4, and the last 2 steps scored. That gives 5-6 steps between
    go and the scored steps (the battery-wide figure is 7).
  * **(b)** Lengthen the rounds to the battery-wide 7 unscored steps. This
    changes a pre-registered task.
* **User decides.**

**2. Order:** §3 and §7 put the H2 baseline (no training, lesions on the 7
Stage 0 atlas checkpoints, about 1 h) **before any Stage 1 data**. The pilot
plan above had it run alongside the pilot; that is withdrawn.
* It runs before the dry run and the pilot, once the user approves. The
  user approved step 1 only; the reviewer approves the diagnostic.
* Trial seeds: 1024 trials each at two seeds far apart, not differing by a
  multiple of 101.
* Rule: a group carries a task only if the cost is ≥ 8 points on both seeds.
* Output saved.

**3. Done:** the dry run now also covers:
* a 16-trial lesion pass on both dry checkpoints;
* one timed training step at T = 64 and one at T = 79
  (`bench --held-out`).

**4. Done:** stop-cue wording corrected above. The choice of reading goes to
the user.

**5. Done:** a descriptive column, `response_rate`. It is the fraction of
non-catch trials with an answer due where class 8 does not win the scored
window. It is not a bar: the scoring of the 8 direction classes is the
pre-registered convention.

**6. Done:** a missing (NaN) per-condition value now fails `task_passes`.

**7. To state when reporting** (no change):
* 512 evaluation trials include 15 % catch trials, so about 77 catch trials
  per task. With 69 noisy per-task checks, "H1 7/7" is fragile. This is the
  same in both arms.
* The DM tasks will sit near the ceiling.
* The H2 count is also reported without LGB, MGB, V1 and Aud_Cortex
  (descriptive only).
* Interval accuracy is reported per interval (I = 4 is at the latency
  floor).
* Checkpoint evaluations add about 1.2 h per network to the main run, for a
  total of about 65-68 h.


### User decisions, 2026-12-20 (second set), and pre-data changes

1. **Reversal: option (b), a pre-data change to the pre-registration.**
   * Rounds are lengthened so the response has 7 unscored steps, like every
     other task. Each round has 4 steps with fixation on, then 9 with fixation
     off: 7 unscored and 2 scored. Rounds are therefore 13 steps, not 8.
   * **Reason:** an equal timing margin across tasks, so a reversal failure
     reflects the task and not the timing.
2. **Stop cue: option (A).** The tone comes 1-4 steps after go.
   * **Stated plainly:** this tests "tone present → stay silent". It does
     **not** test cancelling an answer that has already started. The 7
     steps after go are neither scored nor trained.
3. **Approved:**
   * the H2 baseline now;
   * then, once the fixes pass the timing test and the reviewer, the dry run
     and the pilot (atlas seed 0), run unattended.

**H2 baseline: statistic fixed before the run.**
* Script: `scripts/stage1_h2_baseline.py`.
* Trial seeds: 9999 and 123457, 1024 trials each.
* Rule: a group carries a task only if the cost is ≥ 8 points at both seeds.
* Per checkpoint: the number of the 20 groups that carry at least one of
  now, recall and match.
* §3 does not say how the 7 checkpoints are combined. **The baseline is the
  maximum over the 7 checkpoints.** This is the conservative choice: it can
  only raise the H2 bar, never lower it. Median and per-checkpoint counts are
  reported too.

### How neuroscience experiments handle the same issues (CLAUDE.md rule, 2026-12-20)

Stage 1 adds **no fix to the model**, only tasks. For each task-design
choice, how experiments handle the same issue:

**Response latency: why every task has 7 unscored steps, and why reversal
changed.**
* **In animals:** answers are scored only after a reaction-time allowance.
  * Saccades follow the go signal by a reaction time of a few hundred ms
    (no source cited here), and the analysis window starts after that.
  * The allowance exists because real circuits have conduction and synaptic
    delays.
* **In this model:** the counterpart is the measured 4-step latency from
  input to readout.
  * 7 unscored steps cover it in every task, now reversal included
    (decision b).
  * With 8-step rounds, reversal had demanded an answer before go could
    reach the output. No experiment scores that.

**Catch trials (go never comes, so stay silent).**
* Catch trials are standard in psychophysics and in the stop-signal
  literature, to measure guessing and anticipation. They are scored as
  "no response".

**Stop cue (decision A).**
* **The stop-signal paradigm** (Logan & Cowan 1984, Psychol. Rev.
  91:295-327) and saccade countermanding in monkeys (Hanes & Schall 1995,
  Vis. Neurosci. 12:929-937):
  * the stop signal comes at a stop-signal delay **after** the go cue;
  * often, in human studies, the delay is set by a staircase so that about
    half of stop trials fail (consensus guide: Verbruggen et al. 2019,
    eLife 8:e46323); monkey countermanding studies such as Hanes & Schall
    used a set of fixed delays;
  * the measure is the latency of the stop process.
* **Ours differs on two counts, as stated:**
  * the delay is fixed at 1-4 steps, with no staircase;
  * the answer is not scored during the first 7 steps.
* So the task tests "tone present → stay silent", not cancelling a started
  answer.

**Reversal.**
* **Classic reversal learning** (e.g. Izquierdo, Suda & Murray 2004,
  J. Neurosci. 24:7540-7548): the animal learns the reversal from reward
  feedback over many trials.
* **Cued rule switching:** an explicit cue tells the animal which rule
  applies (Wallis, Anderson & Miller 2001, Nature 411:953-956, with
  abstract "same / different" rules in PFC).
* **Our task is the second kind:** the switch is signalled by a cue within
  the trial. It is not learned from reward. This was named in §1b ("Under
  backprop, the 'feedback' input is just another context input").

**Interval reproduction.**
* **Ready-set-go** (Jazayeri & Shadlen 2010, Nat. Neurosci. 13:1020-1026):
  two cues mark an interval, and the subject reproduces it after the second
  cue.
* The produced interval is analysed as a continuous variable: bias and
  variability that scale with the interval. Productions were rewarded inside
  a window whose width scaled with the sample interval.
* **Ours** (pre-data change, below) uses a proportional window,
  ±max(1, 0.2 × interval) steps. The per-interval accuracy is reported
  descriptively.

**Yang et al. tasks.**
* They follow the source (Yang et al. 2019): fixation off as go, rule cues
  throughout the trial, and response windows after fixation offset.
* **Deviations, already stated:** discrete directions, easier DM
  coherences, and timing in steps.

### H2 baseline — result (2026-12-20; no training)

* **Run:** `scripts/stage1_h2_baseline.py` on the 7 Stage 0 atlas
  checkpoints, 1024 trials at trial seeds 9999 and 123457.
* **Rule:** a group carries a task only if the cost is ≥ 8 points at both
  seeds.
* **Output:** `_runs/stage1/h2base/` (the summary and per-checkpoint JSON).

| checkpoint | groups carrying ≥ 1 task |
|---|---|
| a5_s0 | 8/20 |
| a5_s1 | 8/20 |
| a6_s2 | 9/20 (adds Thal_VA + Thal_VL, on match) |
| a6_s3 | 8/20 |
| a6_s4 | 8/20 |
| a6_s5 | 8/20 |
| a6_s6 | 8/20 |

* **Baseline:** the maximum, as fixed before the run, is **9** (median 8).
  This is below 10, so **H2 bar 1 stays at 12 of 20**.
* **Groups that carry a task on every checkpoint:** LGB, MGB, V1,
  Aud_Cortex, PFC, Parietal_Assoc, Temporal_Assoc and TRN.
* **Groups that carry a task on no checkpoint (11):** Premotor + SMA,
  Thal_MD, Striatum, GPi, Hippocampus, Amygdala, the cerebellar cortex and
  all four modulator nuclei. (Corrected after review: the first version left
  out Premotor + SMA and Thal_MD.) Check: 8 + 1 (Thal_VA + Thal_VL, on one
  checkpoint) + 11 = 20.
* **H2 bar 2 baseline is 0 of 7.** None of the five bar-2 groups (Striatum,
  cerebellar cortex, Hippocampus, Amygdala, VTA) carries a task on any
  checkpoint.
* **Two checkpoints never learned match well.** Intact match accuracy at the
  two trial seeds:
  * a6_s4: 64.2 % / 63.7 %. A lesion can cost at most about 14 points
    there. Premotor + SMA cost 6.3 and 10.3, which fails the replication
    rule.
  * a6_s3: 85.2 % / 86.5 %.
  
  On the 5 checkpoints at 100 %, the counts are 8, 8, 9, 8, 8: still max 9,
  and the bar is still 12.
* **"1024 trials"** means about 864 scored trials per task (catch trials
  excluded). The §3 SE estimate of about 1-1.5 points is a little optimistic
  at that n.
* Of the 8 groups, 4 are sensory (LGB, MGB, V1, Aud_Cortex). Without them,
  the count is 4-5 (descriptive only, as the reviewer asked for Stage 1).

### Interval tolerance: a pre-data change (user decision, 2026-12-20)

**Change:** the interval-reproduction window is ±k × interval, with a fixed
**k = 0.2** and a minimum of ±1 step. It replaces the fixed ±2 steps of
§1b. In whole steps:

| interval | tolerance |
|---|---|
| 4-9 | ±1 |
| 10-12 | ±2 |
| 14 (held out) | ±2 |
| 15-16 (held out) | ±3 |

The loss skips the same band around the due step.

**Basis:**
1. **Jazayeri & Shadlen 2010** (Nat. Neurosci. 13:1020-1026, Methods,
   "Psychophysical procedures"):
   * the reward window was scaled with the sample interval, with a
     proportionality constant k;
   * k was set by an adaptive one-up/one-down staircase (±0.015 per trial),
     which gave about 50 % rewarded trials.
2. **We fix k = 0.2:**
   * 0.2 is the middle of the human Weber range, 0.1-0.3, that the paper
     quotes in its Methods;
   * it is **not** a fitted value; the fitted values are shown only in a
     figure, which we could not read;
   * a pre-registered test needs a fixed bar, so a staircase cannot be used.

**Rounding:** the window is rounded **down** to whole steps, with a minimum of
1, so in practice it is 11-25 % of the interval: 25 % at 4, 11 % at 9, 20 %
at 10, 17 % at 12. Per-interval accuracy is computed for reporting only
(`acc_I<n>` in the evaluation); it is not a bar.

**Effect:** stricter than ±2 for intervals 4-9, the same for 10-12. No other
change. `battery.interval_tolerance`, with tests.


## Stage 1 pilot (attempt 1) — result (automated; not yet reviewed)

Atlas seed 0, the fixed recipe, 12,000 steps. **Learns the battery: False** (Yang 17/20, added 0/3). Not a test; nothing is compared with it.

* time to half-way: 1100; steps to criterion: 12000
* training time: 1.34 s/step on average (checkpoint evaluations included)
* mean over 23 tasks 91.2%; 11 delay tasks at 35-45 92.3%; interval at 14-16 0.7%

| task | acc | conditions | silence | catch | response rate | passes |
|---|---|---|---|---|---|---|
| Go | 100.0% | - | 100.0% | 100.0% | 100.0% | yes |
| RT Go | 99.1% | - | 98.9% | 75.0% | 99.8% | no |
| Dly Go | 100.0% | - | 100.0% | 100.0% | 100.0% | yes |
| Anti | 100.0% | - | 100.0% | 100.0% | 100.0% | yes |
| RT Anti | 99.3% | - | 99.0% | 76.3% | 99.8% | no |
| Dly Anti | 100.0% | - | 100.0% | 100.0% | 100.0% | yes |
| DM1 | 100.0% | - | 100.0% | 100.0% | 100.0% | yes |
| DM2 | 98.4% | - | 100.0% | 100.0% | 100.0% | yes |
| Ctx DM1 | 99.1% | - | 100.0% | 100.0% | 100.0% | yes |
| Ctx DM2 | 97.9% | - | 99.9% | 100.0% | 100.0% | yes |
| MultSen DM | 100.0% | - | 100.0% | 100.0% | 100.0% | yes |
| Dly DM1 | 95.0% | - | 100.0% | 100.0% | 100.0% | yes |
| Dly DM2 | 94.0% | - | 100.0% | 100.0% | 100.0% | yes |
| Ctx Dly DM1 | 92.7% | - | 100.0% | 100.0% | 100.0% | yes |
| Ctx Dly DM2 | 90.6% | - | 100.0% | 98.7% | 100.0% | yes |
| MultSen Dly DM | 98.4% | - | 100.0% | 100.0% | 100.0% | yes |
| DMS | 99.8% | match 100.0%, nonmatch 99.5% | 100.0% | 100.0% | 100.0% | yes |
| DNMS | 90.1% | match 97.7%, nonmatch 82.5% | 100.0% | 100.0% | 82.5% | no |
| DMC | 100.0% | match 100.0%, nonmatch 100.0% | 100.0% | 100.0% | 100.0% | yes |
| DNMC | 98.2% | match 98.6%, nonmatch 97.7% | 100.0% | 100.0% | 97.7% | yes |
| Interval | 23.9% | - | 85.7% | 22.4% | nan% | no |
| Reversal | 24.5% | keep 15.9%, reverse 33.8% | 99.9% | 93.4% | 100.0% | no |
| Stop cue | 95.6% | go 100.0%, stop 83.0% | 100.0% | 100.0% | 100.0% | no |

Interval accuracy by interval (descriptive): 4 45.2%, 5 44.2%, 6 49.1%, 7 26.3%, 8 16.9%, 9 11.3%, 10 7.7%, 11 11.8%, 12 8.2%, 14 (held out) 0.0%, 15 (held out) 1.9%, 16 (held out) 0.0%

Held-out delays 35-45 (descriptive here): Dly Go 100.0%, Dly Anti 100.0%, Dly DM1 87.4%, Dly DM2 90.6%, Ctx Dly DM1 90.4%, Ctx Dly DM2 83.3%, MultSen Dly DM 97.5%, DMS 98.9%, DNMS 69.7%, DMC 99.8%, DNMC 98.2%


## Stage 1 pilot (attempt 1) — post-pilot diagnostics (no training)

Run on `_runs/stage1/pilot/atlas_s0.pt` with `scripts/stage1_pilot_diag.py`, model noise on as in `evaluate_battery`, trial seeds 4242-4244 (`_runs/` is git-ignored: diag.json and diag_extra.json stay local; key numbers are quoted here). Approved by the reviewer as diagnostics; nothing here is a bar or changes the pre-registered result (512 trials, seed 31337: Yang 17/20, added 0/3, H1 fails).

Correction to the first report: the early checkpoint "NaN" catch values for interval and reversal were 0.0, not NaN. Interval's `response_rate` is NaN by design (no scored windows; not used by `task_passes`); the table should print "-".

**Reviewer verdict on the pilot: escalate.** H1 fails, and the diagnostics say a recipe change alone is unlikely to rescue reversal or interval.

* **D1/D2 reversal (1024 trials).** Round 1 100 % correct. Rounds 2-3 at chance per round (52-54 %; every answer is 0 or 4). The task is a pure XOR of cue × stimulus with keep/reverse balanced, so any cue-blind strategy scores exactly 50 % per round, and training gives no partial credit, which fits training accuracy flat at chance for 12,000 steps. Regardless of cue, round 2 tends to differ from round 1 and round 3 tends to return to it: P(answer = round-1 answer) 0.37 / 0.40 (keep / reverse) in round 2 and 0.60 / 0.61 in round 3 (first draw). A second draw is weaker for reverse trials: P(round-3 answer = round-2 answer) 0.40 / 0.52. Ridge decoding from all-region rates (2-fold held out; computed before the intercept fix below, which barely affects balanced binary targets): cue 98.6 % before the round-2 response, 83 % in the round-2 scored window, 76 % in round 3; current stimulus 98-100 %; the correct answer only 55.6 % / 52.9 %, matching behaviour. Both inputs are held; their conjunction is not formed. Go/Anti is the same XOR and was learned, but there the rule input stays on all trial; here the cue is a 2-step pulse.
* **D3 interval.** The first response is always class 0, about 5 steps after the most recent click: median first-response minus due step by I = 4..12: +2, 0, −1, −2, −3, −5, −9, −10, −9. For I ≥ 9 the click-1 timer often fires before click 2 (19-41 %). Produced time (first response − click 2) vs I: slope 0.11, intercept 4.6, but this uses only responses after click 2 and drops the premature ones, concentrated at long I, so it understates the failure. Catch trials: silent 32 % (22.4 % in the D5 draw); first speech 7-12 steps after click 1. A 2-consecutive-step re-score barely helps. It is a fixed-latency timer, not interval reproduction.
* **D6 interval decode** (rerun after fixing a ridge bug: the intercept was penalised and the target not centred, which gave a spurious R² of −2). Short (4-7) vs long (9-12) is decodable at 81 % from the rates at click 2 + 0..2 and click 2 + 3..4, and equally (81 %) at the step before click 2, when the network has not yet seen click 2. Held-out R² of a linear decode of I: 0.23 (click 2 + 0..2), 0.47 (click 2 + 3..4). A short/long signal is present at click 2 at the same strength as just before it, so it is consistent with elapsed time since click 1 (time since trial start also correlates with I, about 0.47). There is no evidence that an interval estimate is stored at click 2, and behaviour does not use it in any case (the network answers a fixed time after the latest click). Showing a stored-but-unused interval would need a cross-decode (train on catch trials, test on real ones); not run.
* **D4 RT catch failures (1024 catch trials each).** RT Go 71 %, RT Anti 74 % silent. Wrong answers spread over all 8 classes (no class-0 excess, so not leakage from interval), mostly at steps 30-49, late in the longest waits: anticipation driven by elapsed time. The 256-trial checkpoint "rise" (66 → 87 %) is within noise (about 38 catch trials each) and is not supported by the larger samples, so RT catch is "unclear", not "under-trained". Stop trials (0 → 78-82 %) and DNMS non-match are the only credible under-trained cases.
* **D5 re-evaluation, 1024 trials, seed 4242.** Yang 18/20 (DNMS non-match 85.2 % passes here vs 82.5 % in the pre-registered evaluation: borderline); RT Go / RT Anti catch 70.4 / 75.0 % fail; interval 24.7 %, reversal 27.1 % (keep 17.1, reverse 38.4), stop trials 81.9 %. Descriptive; it does not replace the pre-registered 17/20.
* **D7 adaptation zeroed at evaluation** (softplus gain set to 0 in memory only; the checkpoint file was not modified; the network was trained with adaptation). The network largely falls silent on tasks that need an answer: response rate reversal 0.0, stop go-trials 0.07, DNMS 0.009, DNMC 0.07, DMC 0.24, RT Go 0.47, RT Anti 0.44; reversal silence drops to 93.7 %. Accuracies collapse (Dly DM 65-85 %, DMS 85 % with match 76 %, DNMS 48 %, DMC 62 %, DNMC 51 %, RT Go 92 %, RT Anti 79 %, stop 31 %, interval 9 %). The D7 reversal statistics read the 8-direction argmax while the network is choosing silence, so they cannot be interpreted. The test cannot attribute the alternation to adaptation.

Options for the user (each from the reviewer; none chosen):
(A) reserve with a recipe change (e.g. 24k steps; basis 2, a backprop training-budget artifact): aimed at stop and DNMS only; H1 likely still fails on reversal and interval.
(B) redesign reversal (e.g. keep the keep/reverse cue on through rounds 2-3, like Yang's rule inputs): a post-data task change on an atlas seed, adding to the pro-atlas bias; removes the memory demand the task was meant to test. D6 gives no stored interval to build on: interval is in the same position as reversal, a fixed-latency answer is a stable solution, and a recipe change is not aimed at it.
(C) make the added tasks descriptive in H1 (a bar change).
(D) close Stage 1 with conclusions from the pilot.
Still open: what happens if the reserve pilot also fails.

## Stage 1 reserve (attempt 3): pre-registration (written before any reserve run)

**User decisions (2026-12-20):** use the reserve with the changes below, all fixed here before any run; the reviewer checks this pre-registration, then the run goes unattended. If the reserve fails: option D, close Stage 1, write up conclusions, and map each failed task to its roadmap stage (interval → Stage 6, cerebellum). No further attempts.

**1. Reversal redesign: the keep/reverse cue stays on from its onset to the end of the trial** (`battery._reversal`; before: a 2-step pulse). Round 1 still precedes the cue and is always "report the stimulus" (the initial block); the cue, once given, stays on through rounds 2-3, as Yang et al.'s rule inputs stay on all trial.
* *How neuroscience experiments handle it.* In block-design reversal paradigms (serial reversal learning, e.g. Izquierdo et al. 2004, J. Neurosci. 24:7540) there is no cue: the animal infers the current contingency from reward and holds it across a block, which carries more memory load, not less; that paradigm supports the reversal *shaping* (item 2), not the sustained cue. The sustained cue follows cued-context paradigms: Yang et al. 2019 give rule inputs on all trial, and in Mante et al. 2013 (Nature 503:78) the fixation-point colour/shape gives the context and stays on until the go signal (to verify against the paper). The original 2-step pulse added a cue-memory demand that those cued paradigms do not have.
* *Justification:* the original design did not match the neuroscience task. *Disclosure:* this change was decided after the pilot, whose diagnostics showed reversal at chance with the cue decodable but not combined with the stimulus. It is therefore a post-pilot change on an atlas seed, and it removes the cue-memory part of the task. The path-matched arm (item 5) runs in parallel under the same change to guard against it favouring the atlas.
* Unchanged: the 2 post-response "return" steps exempt from the silence check (shorter than the 4-step latency; reviewer note, silence was 99.9 % in the pilot, so left as is and recorded here).

**2. Shaping of the three added tasks (training only).** A shaping level c rises linearly from 0 at step 1 to 1 at step 8,000 (`SHAPING_STEPS`) and stays 1 after; every evaluation (checkpoint, final, held-out) uses the full task (c = 1). At c = 1 the trials are identical to the unshaped battery (tested).
* Stop: stop-tone delay after go drawn from 1 .. 1 + round(3c) steps (c = 0: always 1 step, the earliest and easiest; c = 1: 1-4).
* Interval: with probability 1 − c only the two extreme intervals (4 or 12, equally), else the full range 4-12. A fixed-latency answer (the pilot's failure mode, D3) scores at most 50 % at c = 0 (tested). (Revised before any run, on review: the first draft started from 4-6, where the pilot's fixed latency scores 100 %, i.e. it would have trained the failure.) Precedent: two-interval timing tasks (e.g. Wang, Narain, Hosseini & Jazayeri 2018, Nat. Neurosci. 21:102 — to verify).
* Reversal: P(reverse trial) = 0.5c (c = 0: keep trials only, i.e. initial discrimination; c = 1: 0.5).
* Yang tasks are not shaped.
* *How neuroscience experiments handle it.* Animals are trained by shaping, successive approximations from an easy version to the full task (Skinner 1953, *Science and Human Behavior*). Reversal paradigms train the initial discrimination before introducing reversals (e.g. Izquierdo et al. 2004). Stop-signal training in rats introduces stop signals at short delays first and lengthens them (Eagle & Robbins 2003, Behav. Neurosci. 117:1302 — procedure to verify against the paper). In trained RNNs, curricula from easy to hard are the machine-learning analogue (Kepple, Engelken & Rajan 2022, ICLR, "Curriculum learning as a tool to uncover learning principles in the brain").
* *Basis (CLAUDE.md):* a training procedure with an experimental analogue (shaping), not a brain mechanism; labelled as such.
* *Effect on H4 (learning speed):* time to half-way is computed from training-accuracy blocks, which during the first 8,000 steps include shaped (easier) added tasks; steps to criterion uses the full-task checkpoint evaluations. Both arms are shaped identically, so comparisons are unaffected, but neither number is comparable with the pilot.

**3. 24,000 steps** (`RESERVE_STEPS`). Hold schedule unchanged in its parameters (warm-up 900, decay to 3e-4 by 2,500, hold until 23,000, final 1,000-step decay); the "never" value for both speed measures is 24,000. *Basis:* (2), the training budget is an artifact of backprop.

**4. Unchanged:** interval task (at c = 1), all bars, H1-H4, catch fraction, noise, timing, the 512-trial evaluation at seed 31337, data seed = seed + 1.

**5. Two arms in parallel:** atlas seed 0 and path-matched shuffled seed 0 (wiring seed 0, the Stage 1 shuffle rule), 3 threads each. **The reserve passes if the atlas arm meets H1**, the same rule as the pilot; the path-matched arm is reported beside it as a guard against the redesign favouring the atlas, not as a second chance. With one seed per arm nothing is compared statistically. **Locked by the user (2026-12-20, before launch): the atlas network must pass. This rule cannot be changed after launch.** A pass or fail of the path-matched arm does not change the verdict.

**6. If the reserve fails (the atlas arm does not meet H1):** close Stage 1 (option D), no further attempts. Write-up maps each failed task to its roadmap stage (interval → Stage 6, cerebellum; others as the write-up finds).

**Run plan.** `scripts/stage1_reserve_chain.sh` under `caffeinate -dims`: dry run (30 steps per arm, shaping over 20, eval at 16 trials, summary code exercised), then the run (both arms in parallel), the 512-trial evaluation of both, automated summaries appended here, commit of HANDOFF only, push of the stage branch only. Timing: 2 parallel arms at 3 threads ≈ 1.2 s/step each (bench), ≈ 1.35 s/step with checkpoint evaluations → about 9 h, plus about 15 min of evaluation.

**7. After a pass.** The main run's recipe is decided by the user after the reserve result (*assumption: the user was asked and did not answer; nothing is committed here*). If it uses the reserve recipe, the "never" value in §3 becomes 24,000 and the compute estimate roughly doubles (about 5 days).

**Deviation logged:** the brief allowed "one recipe change" for the reserve; the user chose four (reversal cue, shaping, 24k steps, a parallel path-matched arm). Also: even if all three added tasks pass, H1 may fail on the Yang tasks: RT Go / RT Anti catch (D4: 71 / 74 %) is not targeted by any change.

**Infrastructure (not a pre-registration change; user request):** full training state (weights, optimizer, scheduler, step, logs, RNG states; shaping follows from the step) saved every 1,000 steps as `<out>.state.<step>.pt`, last two kept; clean stop by creating `brain_sim/_runs/STOP` (each arm saves its state and exits with code 75); continue with `caffeinate -dims brain_sim/scripts/stage1_reserve_chain.sh resume`. Tested bit-identical (unit test: stop at 5, resume to 8 == uninterrupted; dry run: stop at 20, resume to 30 == uninterrupted 30; CLI STOP file + `--resume` exercised in the dry run).

## Stage 1 reserve (attempt 3) — atlas seed 0 result (automated; not yet reviewed)

Atlas seed 0, reserve recipe (24,000 steps, shaping, reversal cue on to trial end). **Learns the battery: False** (Yang 20/20, added 2/3). 

* time to half-way: 1000; steps to criterion: 24000
* training time: 1.34 s/step on average (checkpoint evaluations included)
* mean over 23 tasks 96.1%; 11 delay tasks at 35-45 95.0%; interval at 14-16 0.9%

| task | acc | conditions | silence | catch | response rate | passes |
|---|---|---|---|---|---|---|
| Go | 100.0% | - | 100.0% | 100.0% | 100.0% | yes |
| RT Go | 100.0% | - | 100.0% | 100.0% | 100.0% | yes |
| Dly Go | 100.0% | - | 100.0% | 100.0% | 100.0% | yes |
| Anti | 100.0% | - | 100.0% | 100.0% | 100.0% | yes |
| RT Anti | 99.8% | - | 99.9% | 97.4% | 100.0% | yes |
| Dly Anti | 100.0% | - | 100.0% | 100.0% | 100.0% | yes |
| DM1 | 100.0% | - | 100.0% | 100.0% | 100.0% | yes |
| DM2 | 99.8% | - | 100.0% | 100.0% | 100.0% | yes |
| Ctx DM1 | 99.1% | - | 100.0% | 100.0% | 100.0% | yes |
| Ctx DM2 | 99.3% | - | 100.0% | 100.0% | 100.0% | yes |
| MultSen DM | 100.0% | - | 100.0% | 100.0% | 100.0% | yes |
| Dly DM1 | 96.8% | - | 100.0% | 100.0% | 100.0% | yes |
| Dly DM2 | 93.8% | - | 100.0% | 100.0% | 100.0% | yes |
| Ctx Dly DM1 | 95.4% | - | 100.0% | 100.0% | 100.0% | yes |
| Ctx Dly DM2 | 95.4% | - | 100.0% | 100.0% | 100.0% | yes |
| MultSen Dly DM | 99.1% | - | 100.0% | 100.0% | 100.0% | yes |
| DMS | 100.0% | match 100.0%, nonmatch 100.0% | 100.0% | 100.0% | 100.0% | yes |
| DNMS | 99.8% | match 100.0%, nonmatch 99.5% | 100.0% | 100.0% | 99.5% | yes |
| DMC | 99.8% | match 100.0%, nonmatch 99.6% | 100.0% | 100.0% | 100.0% | yes |
| DNMC | 100.0% | match 100.0%, nonmatch 100.0% | 100.0% | 100.0% | 100.0% | yes |
| Interval | 31.4% | - | 87.7% | 28.9% | - | no |
| Reversal | 100.0% | keep 100.0%, reverse 100.0% | 100.0% | 98.7% | 100.0% | yes |
| Stop cue | 100.0% | go 100.0%, stop 100.0% | 100.0% | 100.0% | 100.0% | yes |

Interval accuracy by interval (descriptive): 4 42.9%, 5 74.4%, 6 52.8%, 7 34.2%, 8 16.9%, 9 14.5%, 10 20.5%, 11 23.5%, 12 14.3%, 14 (held out) 0.7%, 15 (held out) 1.3%, 16 (held out) 0.7%

Held-out delays 35-45 (descriptive here): Dly Go 100.0%, Dly Anti 99.8%, Dly DM1 91.3%, Dly DM2 90.6%, Ctx Dly DM1 92.0%, Ctx Dly DM2 86.0%, MultSen Dly DM 95.2%, DMS 99.8%, DNMS 90.6%, DMC 100.0%, DNMC 99.8%


## Stage 1 reserve (attempt 3) — path-matched shuffled seed 0 result (automated; not yet reviewed)

Path-matched shuffled wiring seed 0, reserve recipe (24,000 steps, shaping, reversal cue on to trial end). **Learns the battery: False** (Yang 18/20, added 2/3). 

* time to half-way: 1450; steps to criterion: 24000
* training time: 1.34 s/step on average (checkpoint evaluations included)
* mean over 23 tasks 93.7%; 11 delay tasks at 35-45 89.3%; interval at 14-16 2.1%

| task | acc | conditions | silence | catch | response rate | passes |
|---|---|---|---|---|---|---|
| Go | 100.0% | - | 100.0% | 100.0% | 100.0% | yes |
| RT Go | 95.2% | - | 99.2% | 80.3% | 100.0% | no |
| Dly Go | 99.8% | - | 100.0% | 100.0% | 100.0% | yes |
| Anti | 100.0% | - | 100.0% | 100.0% | 100.0% | yes |
| RT Anti | 75.7% | - | 99.4% | 88.2% | 99.5% | no |
| Dly Anti | 99.5% | - | 100.0% | 100.0% | 100.0% | yes |
| DM1 | 99.8% | - | 100.0% | 100.0% | 100.0% | yes |
| DM2 | 98.9% | - | 100.0% | 100.0% | 100.0% | yes |
| Ctx DM1 | 99.1% | - | 100.0% | 100.0% | 100.0% | yes |
| Ctx DM2 | 98.6% | - | 100.0% | 100.0% | 100.0% | yes |
| MultSen DM | 100.0% | - | 100.0% | 100.0% | 100.0% | yes |
| Dly DM1 | 95.4% | - | 100.0% | 100.0% | 100.0% | yes |
| Dly DM2 | 90.6% | - | 100.0% | 96.1% | 100.0% | yes |
| Ctx Dly DM1 | 94.3% | - | 100.0% | 100.0% | 100.0% | yes |
| Ctx Dly DM2 | 88.5% | - | 99.9% | 96.1% | 100.0% | yes |
| MultSen Dly DM | 97.7% | - | 100.0% | 100.0% | 100.0% | yes |
| DMS | 99.5% | match 100.0%, nonmatch 99.0% | 100.0% | 98.7% | 100.0% | yes |
| DNMS | 96.3% | match 99.1%, nonmatch 93.5% | 99.9% | 96.1% | 93.5% | yes |
| DMC | 98.9% | match 98.6%, nonmatch 99.1% | 100.0% | 100.0% | 98.6% | yes |
| DNMC | 99.1% | match 99.1%, nonmatch 99.1% | 100.0% | 97.4% | 99.1% | yes |
| Interval | 27.3% | - | 86.5% | 23.7% | - | no |
| Reversal | 100.0% | keep 100.0%, reverse 100.0% | 100.0% | 100.0% | 100.0% | yes |
| Stop cue | 100.0% | go 100.0%, stop 100.0% | 100.0% | 100.0% | 100.0% | yes |

Interval accuracy by interval (descriptive): 4 45.2%, 5 62.8%, 6 50.9%, 7 28.9%, 8 28.8%, 9 11.3%, 10 7.7%, 11 7.8%, 12 8.2%, 14 (held out) 3.0%, 15 (held out) 2.5%, 16 (held out) 0.7%

Held-out delays 35-45 (descriptive here): Dly Go 98.2%, Dly Anti 96.1%, Dly DM1 88.1%, Dly DM2 86.2%, Ctx Dly DM1 89.2%, Ctx Dly DM2 78.9%, MultSen Dly DM 94.0%, DMS 91.1%, DNMS 75.7%, DMC 91.1%, DNMC 93.6%


## Stage 1 — closing (2026-12-21)

**Verdict.** Stage 1 is closed under the stop rule the user locked before the reserve launch: the atlas network failed H1 in the pilot (attempt 1) and in the reserve (attempt 3), so option D applies, with no further attempts. The main run (attempt 2, 7 atlas + 7 path-matched seeds) was never run. **H2, H3 and H4 were therefore not tested; they did not fail.** Reviewer verdict on the reserve: correct under the locked rule.

**Reserve record (completing the automated summaries).**
* Atlas seed 0: Yang 20/20, added 2/3. Reversal 100 % (keep and reverse) and stop 100 % (go and stop). **Interval fails all three of its bars:** accuracy 31.4 % (bar 85 %), silence before the answer 87.7 % (bar 95 %), catch 28.9 % (bar 85 %, n = 76). Not borderline; a larger re-evaluation cannot change the verdict and was not run. Checkpoint evaluations (`_runs/stage1/reserve/atlas_s0.speed.json`, checkpoint evaluations every 500 steps, 256 trials each, about 218 scored per task) show interval rising from about 6-15 % before step 6,000 to about 20-23 % by step 12,000, then drifting at 21-28 % over steps 18k-24k. That is a description only; the stop rule forbids more steps.
* Path-matched seed 0: Yang 18/20, added 2/3. RT Go fails on catch only (80.3 %, 61 of 76; accuracy 95.2 %). RT Anti fails on **accuracy** (75.7 %; catch 88.2 % passes), a different failure from the pilot's catch anticipation. Reversal and stop 100 %, interval 27.3 %.
* **Stop and resume.** The run was stopped by the STOP file at 20:34:23 (atlas at step 16,678, path-matched at 16,672) and resumed at 21:33:05 on the same commit db979a0, a gap of about 59 minutes. The logs continue at the saved step, the elapsed-time counter carries over (the pause is not counted; 1.34 s/step = 32,103 s / 24,000), speed.json has each training block once and exactly 48 checkpoint evaluations. The state files at the resume point were later rotated out (only steps 22,000 and 23,000 are kept), so bit-identity of this run rests on the unit test and the dry-run check, not on a re-check after the fact. `_runs/stage1/reserve/*_s0.pt.partial.pt` are 500-step partial checkpoints from training, not results; do not evaluate them.

**D3 on the reserve checkpoints (no training, seed 4242, 1024 trials).** Interval is still a fixed-latency answer, as in the pilot: shaping from the extreme intervals did not break it.
* Atlas: produced time (first response − click 2) vs interval, slope 0.17, intercept 4.1 (pilot 0.11 / 4.6), using only responses after click 2. Median first response minus due step for I = 4..12: +1, 0, −1, −2, −3, −4, −8, −11, −10. At I ≥ 10 the network answers before click 2 on 28-49 % of trials. Catch trials: silent 32 %; when the network speaks, the first response is mostly 7-12 steps after click 1 (about 60 % of catch first responses), with a tail to about 30 steps.
* Path-matched: slope 0.08, intercept 4.4; the same profile (answers before click 2 on 36-49 % of trials at I ≥ 10; catch silent 31 %).
* The first answer is always class 0. The timing is not one latency after "the latest click": when it waits for click 2 it answers about 4-5 steps after it, but at long intervals and on catch trials it answers 7-12 steps after click 1 without waiting. Read together: a roughly fixed latency from trial events with no scaling by the interval. (The pilot D3 sentence "a fixed latency after the latest click" has the same over-simplification; this description supersedes it.)

**Atlas vs path-matched: exploratory only (n = 1 per arm).** The pre-registered H3/H4 tests (7 vs 7, Mann-Whitney) cannot be run. Allowed wording: *on one seed per arm, the path-matched network learned more slowly and generalised slightly worse; this is unreplicated and was not tested.* Figures: Yang 20 vs 18; held-out delays 35-45, 95.0 vs 89.3 %; time to half-way 1,000 vs 1,450 steps. The path-matched arm was still at Yang 0/20 at step 7,000 (atlas 17/20) and reached 18/20 only at step 21,000 (atlas 20/20 at 11,500), so the held-out gap partly reflects training progress, not wiring alone. This runs opposite to the Stage 0 exploratory observation (shuffled left the plateau faster), also n = 1.

**What Stage 1 did and did not show.**
1. **Interval timing is the common failure** (pilot and reserve, both arms): a roughly fixed latency from trial events (see D3 above), not interval reproduction. **Mapped to Stage 6 (cerebellum)**, whose ROADMAP test is "timing tasks and cerebellar lesions". *Caveat on time scale:* **the model has no defined time scale.** Its units integrate with α = 0.3 per step and no step duration in ms was ever fixed. Under the convention of Yang et al. 2019 (τ = 100 ms, α = dt/τ), α = 0.3 would mean dt ≈ 30 ms, so 4-12 steps ≈ 0.12-0.36 s, the sub-second range classically linked to the cerebellum. But that is a convention applied after the fact, not a calibration. If the intervals were instead read as supra-second, timing work points more to the striatum and medial frontal cortex (e.g. Wang, Narain, Hosseini & Jazayeri 2018, Nat. Neurosci. 21:102, on medial frontal cortex), and **Stage 4 (basal ganglia) is a co-candidate**. Fixing a step duration is an open question for Stage 6.
2. **RT catch anticipation is not a failed task.** It failed on the pilot atlas (75 / 76 %), passes on the reserve atlas (100 / 97.4 %) and fails on reserve path-matched RT Go (80.3 %). This **corrects the pilot D4 reading** ("unclear, not under-trained") and the reserve deviation note ("not targeted by any change"): on one atlas seed it passed under the reserve recipe; which change mattered (longer training, schedule, shaping or the seed's trial stream) is untested. If it needs a home later, premature responding and response inhibition would point to Stage 4 (basal ganglia go/no-go); a candidate with a source still to find, not a finding.
3. **Reversal and stop pass at 100 % on both arms**, so at ceiling they say nothing about wiring. **Reversal passed only in the redesigned form** (cue held on), which is a cued XOR like Anti: neither reward-based learning nor contingency inference. **Stage 1's "learning from reward" goal (ROADMAP) was not met** and must not be claimed. **Action selection** (ROADMAP's third Stage 1 addition) was not tested by any added task either: stop cue is "tone present → stay silent", a cued withholding, not a choice between competing actions.
4. **The main Stage 1 question is open.** ROADMAP's Stage 1 test is a lesion map on every task, with success = more regions doing measurable work. H2 is formally void (no seed met H1). The descriptive lesion map of the reserve atlas checkpoint under the H2 rule is in the next section (n = 1, descriptive); it cannot pass or fail H2. Amygdala and LC act as one chain on this checkpoint (chain check, reading (a)): 12 groups in the table, 11 if the chain is counted once. Read it with three caveats: (a) the Stage 0 baseline (max 9, median 8 groups) was measured on 3 tasks, the map on 23, and more tasks give more chances to cross 8 points, so the counts are not like-for-like; (b) the rule counts accuracy cost only, so a lesion that breaks catch trials or pre-answer silence without costing accuracy is not counted; (c) interval's intact accuracy is about 31 %, which caps any lesion cost on it at about 31 points (five of the six groups listed for interval drive it to about 0 %; Premotor + SMA to about 7-11 %).
5. **Deviations and pro-atlas bias, for the record.** The reserve carried four changes where the brief allowed one recipe change (user decision). The reversal redesign was decided after the pilot, on an atlas seed. The whole recipe (learning rate, schedule, shaping) was tuned on atlas seeds. The path-matched arm ran in parallel under the same changes as a guard, with one seed.

**Not done:** Stage 2 is not opened; it stays closed until the roadmap is revised (user decision, 2026-12-21).

## Stage 1 closing diagnostic — lesion map, reserve atlas seed 0 (automated run 2026-12-21 at commit 482d054; reviewed 2026-12-21; descriptive only, n = 1, not an H2 test)

*The reviewer's wording edits below (headline bullet, chain caveat, inactive groups, interval reading) were applied by hand after the automated commit d521784; the table is unchanged.*

Descriptive only (H1 failed; n = 1). Pre-registered H2 rule: cost >= 8% at both trial seeds (9999, 123457), 1024 trials each, trained delays. Checkpoint `brain_sim/_runs/stage1/reserve/atlas_s0.pt`.

* **12 of 20 groups carry at least one task.** That equals the number H2 bar 1 asks for, but it is **not an H2 result**: H2 is void because no seed met H1, and this is one checkpoint. The count is not like-for-like with the Stage 0 baseline (max 9, median 8), which was measured on 3 tasks, not 23; more tasks give more chances to cross 8 points. Two of the 12 (Amygdala, Locus_Coeruleus) act as one chain (tested: chain check below, reading (a)). Serial relays are counted separately: LGB and V1 have near-identical costs, and MGB and Aud_Cortex overlap.
* **8 of 20 groups carry no task:** Thal_MD, Thal_VA + Thal_VL, Striatum, GPi, Hippocampus, Cerebellar cortex, VTA, Raphe. None of the basal ganglia, cerebellum, hippocampus, dopamine or serotonin nuclei does measurable work on this task set, which weakens any "connectome-constrained" reading of Stage 1.
* Without LGB, MGB, V1, Aud_Cortex: 8 of 16.
* Bar-2 groups carrying a task: Amygdala (Stage 0 baseline: none on any of 7 checkpoints). **Tested in the chain check below (reading (a)): this credit runs through Amygdala's drive into LC, and what it removes is the drive to answer, not task information — true for Stop and DMS, not for Reversal (see the chain check).** The Amygdala and LC rows are near-identical (DMS 9/11 vs 9/11, Reversal 36/33 vs 35/31, Stop 14/14 vs 15/14). In the wiring, Amygdala excites LC (`brain/builder.py:1221`, glutamatergic) and LC acts only as a gain on PFC, Aud_Cortex and RF (`builder.py:1217-1220`; `gain = 1 + tanh(mod_pre)`, `model.py:224-227`); a lesion zeroes a region's output (`model.py:175`), so either lesion removes most of LC's learned gain. In the seed-9999 JSON the cost is the network going quiet: Reversal answers on only 40-41 % of trials (keep trials stay 100 %, reverse trials fall to 33-34 %), Stop go trials 80-81 % (stop trials 100 %), DMS match trials 85-87 %; the same pattern as pilot D7 (adaptation zeroed → silence). If the two are one serial chain, the count is 11 independent groups, not 12. DMS at seed A (9) clears the 8-point bar by one point: marginal. A combined Amygdala + LC lesion, or cutting only the Amygdala → LC tract, would settle it (no training, minutes); run at the user's request; see below.

| group | tasks carried (cost seed A / seed B, points) |
|---|---|
| LGB (visual relay) | Go (43/44), RT Go (44/44), Dly Go (44/41), Anti (44/42), RT Anti (46/44), Dly Anti (43/44), DM1 (87/85), Ctx DM1 (69/69), Dly DM1 (85/86), Ctx Dly DM1 (86/82), MultSen Dly DM (32/34), DMS (39/42), DNMS (38/39), DMC (44/44), DNMC (30/28), Reversal (77/77), Stop cue (36/38) |
| MGB (auditory relay) | Go (49/47), RT Go (66/65), Dly Go (66/65), Anti (94/94), RT Anti (90/89), Dly Anti (91/93), DM1 (14/14), DM2 (87/85), Ctx DM1 (12/13), Ctx DM2 (53/51), MultSen DM (14/11), Dly DM1 (50/47), Dly DM2 (84/82), Ctx Dly DM1 (47/49), Ctx Dly DM2 (61/58), MultSen Dly DM (49/54), DMS (49/54), DNMS (56/53), DMC (51/54), DNMC (52/50), Interval (30/31), Reversal (73/68), Stop cue (76/75) |
| V1 | Go (43/44), RT Go (44/44), Dly Go (44/41), Anti (44/42), RT Anti (46/44), Dly Anti (43/44), DM1 (87/85), Ctx DM1 (71/71), Dly DM1 (85/86), Ctx Dly DM1 (86/81), MultSen Dly DM (32/34), DMS (40/41), DNMS (37/39), DMC (44/44), DNMC (29/27), Reversal (77/77), Stop cue (36/38) |
| Aud_Cortex | Go (44/44), RT Go (50/49), Dly Go (45/46), Anti (94/93), RT Anti (93/93), Dly Anti (93/94), DM2 (87/87), Ctx DM2 (50/47), Dly DM1 (38/39), Dly DM2 (83/83), Ctx Dly DM1 (40/36), Ctx Dly DM2 (49/47), MultSen Dly DM (40/37), DMS (51/48), DNMS (81/83), DMC (67/64), DNMC (73/73), Interval (30/30), Reversal (82/80), Stop cue (58/56) |
| PFC | Go (84/83), RT Go (82/80), Dly Go (87/88), Anti (87/85), RT Anti (79/78), Dly Anti (89/88), DM1 (87/89), DM2 (82/82), Ctx DM1 (87/88), Ctx DM2 (83/81), MultSen DM (83/83), Dly DM1 (83/84), Dly DM2 (81/80), Ctx Dly DM1 (87/84), Ctx Dly DM2 (80/80), MultSen Dly DM (86/86), DMS (48/52), DNMS (55/53), DMC (49/52), DNMC (50/50), Interval (30/31), Reversal (100/100), Stop cue (75/75) |
| Parietal_Assoc | Anti (17/15), Dly Anti (16/18), DNMS (11/11), DMC (12/11), DNMC (14/13) |
| Temporal_Assoc | Go (64/66), RT Go (60/58), Dly Go (63/63), Anti (81/78), RT Anti (85/84), Dly Anti (89/88), DM1 (51/55), DM2 (87/87), Ctx DM1 (51/52), Ctx DM2 (63/65), MultSen DM (53/52), Dly DM1 (62/62), Dly DM2 (82/82), Ctx Dly DM1 (60/60), Ctx Dly DM2 (57/60), MultSen Dly DM (64/61), DMS (49/47), DNMS (68/71), DMC (55/56), DNMC (61/59), Interval (30/31), Reversal (99/99), Stop cue (61/60) |
| Premotor + SMA | Dly DM1 (11/11), Ctx Dly DM1 (10/9), DMS (20/17), DNMS (33/37), DNMC (9/9), Interval (19/24), Reversal (29/27) |
| Thal_MD | - |
| Thal_VA + Thal_VL | - |
| Striatum | - |
| GPi | - |
| Hippocampus | - |
| Amygdala | DMS (9/11), Reversal (36/33), Stop cue (14/14) |
| Cerebellar cortex | - |
| TRN | Go (18/17), RT Go (52/52), Dly Go (17/17), Anti (37/35), RT Anti (55/51), Dly Anti (53/54), DM1 (35/34), Ctx DM1 (28/31), Dly DM1 (61/58), Ctx Dly DM1 (57/55), MultSen Dly DM (24/24), DMS (47/50), DNMS (51/48), DMC (48/50), DNMC (49/48), Interval (29/31), Reversal (77/73), Stop cue (76/75) |
| VTA (dopamine) | - |
| Raphe (serotonin) | - |
| Locus_Coeruleus (NE) | DMS (9/11), Reversal (35/31), Stop cue (15/14) |
| Nuc_Basalis (ACh) | Anti (20/19), RT Anti (20/21), Dly Anti (21/23) |

Interval: intact accuracy 30.3% / 31.3%; groups carrying it: MGB (auditory relay), Aud_Cortex, PFC, Temporal_Assoc, Premotor + SMA, TRN.

Interval behaviour is a fixed-latency answer, not timing (D3), so these six groups carry that fixed-latency answer, not interval reproduction. Five of the six drive interval to about 0 %; Premotor + SMA (cost 19/24) leaves about 7-11 %.


## Stage 1 closing diagnostic — Amygdala / LC chain check: pre-registration (written before the run)

Requested by the user after the lesion map (reviewer's proposal): no training, descriptive, n = 1. Checkpoint `brain_sim/_runs/stage1/reserve/atlas_s0.pt`, trial seeds 9999 and 123457, 1024 trials, trained delays. Conditions: intact, Amygdala (L+R), LC (L+R), Amygdala + LC, and the tract cut (`W_tract` set to zero on Amygdala_L → LC_L and Amygdala_R → LC_R only; both regions stay active, Amygdala keeps its outputs to Nuc_Accumbens, PAG and VTA). Script `brain_sim/scripts/stage1_amyg_lc.py`.

**"Same cost" means within ±5 points at both seeds** (the noise band used elsewhere in this file), on every task carried by Amygdala or LC in the lesion map (DMS, Reversal, Stop cue). Readings, fixed now:
* (a) Tract cut ≈ Amygdala ≈ LC ≈ combined: the Amygdala credit runs through the Amygdala → LC tract. Annotated as one chain; the lesion-map table keeps 12.
* (b) Tract cut costs about 0 (< 5 points) while combined ≈ LC: "one chain" is not supported. The Amygdala cost would come from its other outputs, or from removing LC's varying (not resting) input, since LC keeps bias, recurrence and noise after the cut.
* (c) Combined exceeds either alone by more than 5 points: partly separate contributions; keep 12.
* (d) Tract cut between 0 and the Amygdala cost (outside the band on both sides): "partial", nothing more.

The intact, Amygdala and LC rows must reproduce the lesion map JSONs (expected exact; any gap is reported). Response rates and the keep/reverse, go/stop split are reported. No further conditions (e.g. clamping LC to its mean rate) without the user's decision.

## Stage 1 closing diagnostic — Amygdala / LC chain check, reserve atlas seed 0 (automated run 2026-12-21, commit ced886f; reviewed 2026-12-21; descriptive only, n = 1; pre-registered reading (a))

*Tables are the automated output, unchanged; the response-rate caption and the reading below were edited/added by hand after review.*

Descriptive only (n = 1, no training). Checkpoint `brain_sim/_runs/stage1/reserve/atlas_s0.pt`, trial seeds (9999, 123457), 1024 trials each. Tracts cut: Amygdala_L -> Locus_Coeruleus_L, Amygdala_R -> Locus_Coeruleus_R. Cost = intact − lesioned accuracy, points (seed A / seed B); "carried" = ≥ 8 at both seeds.

| condition | tasks carried | DMS | Reversal | Stop cue |
|---|---|---|---|---|
| Amygdala | 3 | 9/11 | 36/33 | 14/14 |
| LC | 3 | 9/11 | 35/31 | 15/14 |
| Amygdala + LC | 3 | 9/11 | 36/32 | 14/14 |
| tract cut Amygdala -> LC | 3 | 9/11 | 36/32 | 14/14 |

Response rate, seed A: share of trials with an answer due (DMS match, Reversal keep and reverse, Stop go; catch, DMS non-match and stop trials excluded) on which silence does not win any scored window:

| condition | DMS | Reversal | Stop cue |
|---|---|---|---|
| intact | 100 | 100 | 100 |
| Amygdala | 88 | 40 | 81 |
| LC | 86 | 41 | 80 |
| Amygdala + LC | 87 | 40 | 81 |
| tract cut Amygdala -> LC | 87 | 41 | 81 |

Per-condition accuracy, % (seed A / seed B):

| condition | Reversal keep | Reversal reverse | Stop go | Stop stop | DMS |
|---|---|---|---|---|---|
| intact | 100/100 | 100/100 | 100/100 | 100/100 | 100/100 |
| Amygdala | 100/100 | 33/34 | 81/82 | 100/100 | 91/89 |
| LC | 100/100 | 34/38 | 80/82 | 100/100 | 90/89 |
| Amygdala + LC | 100/100 | 33/36 | 81/82 | 100/100 | 91/89 |
| tract cut Amygdala -> LC | 100/100 | 33/37 | 81/82 | 100/100 | 91/89 |

Reproduction check against the lesion map (`atlas_s0_lesion_<seed>.json`), largest |accuracy difference| over all tasks:
* seed 9999, intact: 0.000 points
* seed 9999, Amygdala: 0.000 points
* seed 9999, LC: 0.000 points
* seed 123457, intact: 0.000 points
* seed 123457, Amygdala: 0.000 points
* seed 123457, LC: 0.000 points

**Reading (a), as pre-registered.** At both seeds, all four conditions cost the same on all three tasks, well inside the ±5-point band. The largest cost spread is 2 points (Reversal, seed B, 31-33). The Amygdala credit in the lesion map runs through the Amygdala → LC tract. Amygdala's other outputs (Nuc_Accumbens, PAG, VTA) do no measurable work on these tasks. Annotation only: the lesion-map table keeps 12 groups, or 11 if this chain is counted once.

**What the cost is.** On Stop it is silence when an answer is due: go-trial accuracy equals the go response rate (81/82 %), and stop trials stay 100 %. On DMS it is mostly silence on match trials (87/83 %), plus about 5 points of errors on non-match trials, where the correct answer is silence. On Reversal it is *not* silence. Reversal is scored over the 8 directions (`battery.py` `classes9` covers only the match family and stop), so a silent trial is not counted wrong, and keep trials stay 100 % even though only about 40 % of answer-due trials are answered. The whole cost is on reverse trials (33-38 %): the network largely fails to apply the reverse cue. Whether the silent trials and the wrong reverse trials coincide was not measured.

**What "one chain" does and does not mean.** In this graph Amygdala is LC's only input (`brain/builder.py:1221`), so after the cut LC runs on its own bias, recurrence and noise. The result shows that this self-generated LC output is worth no more than a silent LC. It does not separate LC's resting (mean) level from its trial-by-trial variation; clamping LC to its intact mean would, and that was not run (pre-registration). It does not show that Amygdala sends task information, since its drive could be a steady level. It is a property of this graph, not a test of biology: a real LC receives many inputs, including prefrontal and brainstem ones (Aston-Jones & Cohen 2005, Annu. Rev. Neurosci. 28:403; Schwarz & Luo 2015, Curr. Biol. 25:R1051).

## Stage 1 — closed (user decision, 2026-12-21)

**Stage 1 is closed. No more checks** (user decision, after the lesion map and the Amygdala / LC chain check). The two optional checks the reviewer listed (a per-trial cross-tab of silent vs wrong reverse trials, and clamping LC to its intact mean) were **not run** and will not be.

**Final record.**
* **Verdict:** H1 failed on the atlas network in the pilot (attempt 1) and the reserve (attempt 3); option D applied under the rule the user locked before launch. H2, H3 and H4 were not tested; they did not fail. The main run (attempt 2) was never run.
* **Failed task:** interval reproduction (atlas 31 %, bar 85 %): a roughly fixed-latency answer (slope 0.17; path-matched 0.08). Mapped to Stage 6 (cerebellum), Stage 4 (basal ganglia) a co-candidate; the model has no defined time scale.
* **Unmet Stage 1 goals:** learning from reward and action selection were not tested by any task that passed.
* **Descriptive lesion map (n = 1, not an H2 test):** 12 of 20 groups carry a task (11 counting Amygdala → LC as one chain); 8 groups do no measurable work (Thal_MD, Thal_VA + VL, Striatum, GPi, Hippocampus, Cerebellar cortex, VTA, Raphe).
* **Atlas vs path-matched:** exploratory only, one seed per arm.

**Next step:** Stage 2 stays closed until the roadmap is revised (user decision). Nothing is running. Branch `sim-stage-1-battery`; master unchanged.

**Correction (2026-12-22, from a Stage 4 no-training check):** VTA was silent in the trained Stage 1 network
(`brain_sim/_runs/stage4/silent_regions.txt`):
- VTA: mean rate 0.0000 in both the atlas and the path-matched reserve networks;
- SNc: 9 % and 6 % of units active in the atlas network (not flagged in the path-matched one);
- also silent: GPe (both sides), GPi_R and Thal_VA_L in the atlas network; GPe (both sides), GPi_L (9 % active),
  STN_L and Thal_VA in the path-matched network.
- The striatum was active. Of its targets, GPe was silent on both sides and GPi on one side, while SNr and the other
  GPi were active (seed 0 only). So the striatum was only partly connected to active targets.

So the dopamine projections, gain terms of the form `1 + tanh(W·r_VTA)`, did nothing. Stage 1's finding that VTA and
the basal ganglia made no contribution was **not a test of dopamine or of basal ganglia function**. The original
conclusion and results stay as written.

## Note (2026-12-21): ROADMAP stage numbers changed

ROADMAP.md was reordered on 2026-12-21 ("mechanisms before comparisons"). Stage numbers in this file before this note use the **old** order; the Stage 1 closing record is left as written. Mapping, old → new:

| old | new |
|---|---|
| 0 Control infrastructure | 0 (done) |
| 1 Task battery | 1 (closed, failed the bar) |
| — | 2 Time scale (new) |
| — | 3 Atlas validation (new) |
| 2 Short-term synaptic plasticity | 6 Short-term plasticity, hippocampus and BTSP |
| 3 Biological learning (three-factor, BTSP) | 4 Combined learning with dopamine (three-factor); BTSP → 6 |
| 4 Basal ganglia as action selectors | 4 Combined learning with dopamine |
| 5 Hippocampus | 6 Short-term plasticity, hippocampus and BTSP |
| 6 Cerebellum | 5 Timing mechanism (cerebellum, or basal ganglia + frontal cortex, per the Stage 2 time scale) |
| 7 Spikes | 8 Spikes |
| — | 7 The big comparison: 7 vs 7 on the full battery |

So in the Stage 1 closing: "interval → Stage 6 (cerebellum)" now reads **Stage 5 (timing mechanism)**; "Stage 4 (basal ganglia) a co-candidate" now reads **Stage 4 (dopamine / basal ganglia) or the basal-ganglia branch of Stage 5**. Stage 2 (time scale) is not opened; it stays closed until the user decides.

## Stage 2 — PROPOSED (2026-12-21; time scale: what one model step represents)

*Proposal only. Not approved, not pre-registered, nothing run. Needs the user's decision and a reviewer check before anything starts.*

Branch `sim-stage-2-timescale`, created from master a494511. Stage 2 is open only to write this proposal.

### Question
- The model updates each unit with α = 0.3 per step (x ← 0.7x + 0.3·input). Adaptation uses β = 0.1. No step length in ms was ever fixed.
- Goal: fix dt (ms per step) once, with sources, and record what every task epoch then means in seconds.
- Default: no training. This is a definition plus checks on saved networks.

### Three independent anchors, each with a source
1. **Unit time constant.** Under the rate-model convention α = dt/τ, dt = 0.3·τ.
   - τ ≈ 100 ms (synaptic/NMDA-dominated rate units: Wang 2002 Neuron 36:955; Yang et al. 2019 Nat. Neurosci. 22:297, τ = 100 ms) gives dt ≈ 30 ms.
   - τ ≈ 10-30 ms (membrane time constant: McCormick et al. 1985 J. Neurophysiol. 54:782) gives dt ≈ 3-9 ms.
2. **Measured network timescale.** Fit the autocorrelation decay of each region's activity in the saved Stage 1 networks (no training). Compare against the intrinsic timescales measured in monkey cortex, about 50-350 ms and rising up the hierarchy (Murray et al. 2014 Nat. Neurosci. 17:1661). The dt that maps model decays onto those values is anchor 2.
3. **Task durations.** Convert our epochs (stimulus 6, delay 4-30 and 35-45, response 14, interval 4-12, reversal round 13 steps) to ms under candidate dt values.
   - Compare with the paradigms they imitate: Yang's epoch lengths, monkey DMS delays of about 1-2 s, reaction times of about 200-400 ms, and interval reproduction at about 0.5-1.2 s (Jazayeri & Shadlen 2010 Nat. Neurosci. 13:1020).
   - Every epoch figure above will be checked in the source papers before it goes into HANDOFF.
- Adaptation as a cross-check: β = 0.1 means τ_a = 10 steps. Compare with spike-frequency adaptation of about 0.1 to several s (Benda & Herz 2003 Neural Comput. 15:2523).

### How the choice is made (pre-registered in HANDOFF before any check runs)
- If the three anchors overlap: take dt from that overlap, stated as one number with a range.
- If they conflict: the user picks the anchor. The choice is labelled per CLAUDE.md, as a biological mechanism (with source) or as a convention.
- Expected tension: at dt ≈ 30 ms the interval task is 0.12-0.36 s and the long delays are ≤ 1.35 s, shorter than the monkey paradigms. This is reported, not fixed here.

### Outputs
- One dt in ROADMAP and HANDOFF, plus a `dt_ms` field in the run metadata (an engineering change, no effect on dynamics).
- A ms table for every task epoch, with a plausibility flag against its paradigm.
- Consequences for later stages:
  - Stage 5: is our interval sub-second (cerebellum) or supra-second (basal ganglia and frontal cortex)? (Buhusi & Meck 2005 Nat. Rev. Neurosci. 6:755)
  - Stage 6: how many steps the BTSP window (about 2-4 s, Bittner 2017) spans, and what trial length that implies.

### Not in Stage 2 unless you decide
- Changing α, β or task step counts. Each would change the model or tasks, so it needs retraining and the shuffled-wiring and without-feature controls, ≥ 5 seeds.
- Any training run.

### Process
- The reviewer checks this plan and the pre-registration first. Anchor 2 runs only after that (a free diagnostic, no training).
- Commits go to the stage branch only. master is not touched without your approval.

### Open for you
- Is a definition-only stage acceptable, or should Stage 2 also retime the tasks to the chosen dt (a training stage)?
- How many attempts are allowed for Stage 2, if any training is added?

## Stage 2 — user decisions (2026-12-21)

1. **Stage 2 is definition only.** No retiming of tasks. The consequences (task epochs in ms, the mismatch with monkey paradigms, the BTSP window in steps, the compute cost of longer trials) are recorded for Stages 5 and 6 to act on, with their own controls.
2. **No training runs in Stage 2.** The anchor-2 check on saved networks is allowed after the reviewer approves.
3. Every citation and number is verified against the papers before the pre-registration is written.

## Stage 2 — source verification (2026-12-21, before the pre-registration)

Checked against the papers' own text (full text read: Yang and Wang from the PDFs, Murray and Bittner from the PMC author manuscripts). Items that could not be read are marked and are **not used in any decision rule**.

* **Yang, Joglekar, Song, Newsome & Wang 2019, Nat. Neurosci. 22:297–306, doi 10.1038/s41593-018-0310-2.** Verified (Methods): "τ = 100 ms is the neuronal time constant. Real neurons typically have shorter time constants around 20 ms, here the 100 ms time constant mimics the slower synaptic dynamics on the basis of NMDA receptors" (citing Wang 2002); "α ≡ Δt/τ … We use a discretization step Δt = 20 ms" (so α = 0.2); recurrent noise σ_rec = 0.05. Epochs, in ms: Go stimulus U(500, 1500); RT Go U(500, 2500); Dly Go / Dly Anti delay U{200, 400, 800, 1600}; DM-family stimulus U{400, 800, 1600}; Dly DM family stimuli 300 each, delay U{200, 400, 800, 1600}; matching family delay U{200, 400, 800, 1600}. Results: memory held "throughout a delay period of up to 5 s (50 times the single-unit time constant)". Fixation and go-epoch durations were not found in the extracted text and are not used.
* **Wang 2002, Neuron 36:955–968.** Verified: NMDA decay "τ_NMDA = 100 ms" (the longest synaptic time constant in the model; other receptor time constants "from a few to tens of milliseconds", AMPA τ_syn ≈ 1–3 ms in the discussion of integration); membrane time constants τ_m = C_m/g_L = 20 ms for excitatory cells and 10 ms for interneurons (model parameters).
* **McCormick, Connors, Lighthall & Prince 1985, J. Neurophysiol. 54:782–806.** **Not verified** (publisher returns 403). Dropped from the plan; the membrane values come from Wang 2002 and Yang 2019 instead.
* **Murray et al. 2014, Nat. Neurosci. 17:1661–1663, doi 10.1038/nn.3862.** Verified (Online Methods also: "We set Δ = 50 ms; results were similar for changes of ±20%"): "Within each dataset, the intrinsic timescales differed across areas, in the range of 50–350 ms"; sensory shorter, parietal intermediate, prefrontal longer, "ACC consistently showing the longest timescale"; OFC departs from the anatomical hierarchy. Method: spike-count autocorrelation across trials (Pearson R between time bins, mean-subtracted), bins Δ = 50 ms, fit R(kΔ) = A[exp(−kΔ/τ) + B] by least squares starting at the lag of maximum decrease, population-level fit, foreperiod (fixation) epoch only, foreperiods ≥ 500 ms. **Per-area τ values are only in Fig. 1d and were not read**; only the 50–350 ms range and the ordering are used.
* **Jazayeri & Shadlen 2010, Nat. Neurosci. 13:1020–1026, doi 10.1038/nn.2590.** Verified: Ready-Set-Go time reproduction, sample intervals from discrete uniform priors, "Short", "Intermediate", "Long" partially overlapping. **Interval ranges not verified verbatim** (Methods not readable here; a secondary summary gives 494–847, 671–1023, 847–1200 ms, 11 values each, 6 human subjects). Reported as unverified; not used in a rule.
* **Benda & Herz 2003, Neural Comput. 15:2523–2564.** Citation verified; **adaptation time-constant ranges not verified** (server down; Scholarpedia certificate expired). The adaptation cross-check reports τ_a in ms without a biological comparison.
* **Buhusi & Meck 2005, Nat. Rev. Neurosci. 6:755–765, doi 10.1038/nrn1764.** Verified (key points): interval timing depends on the striatum but not the cerebellum; the cerebellum is usually charged with millisecond timing and the basal ganglia with interval timing.
* **Bittner, Milstein, Grienberger, Romani & Magee 2017, Science 357:1033–1036.** Verified: slices τ_b = 1.31 ± 0.22 s (n = 42), τ_f = 0.69 ± 0.11 s (n = 20); potentiation significant for nearly 4 s backward and more than 2 s forward; in vivo kernel rise ~3 s, decay ~2 s. (The ROADMAP's BTSP numbers match.)

## Stage 2 — pre-registration (2026-12-21; definition only, no training)

**Question.** What duration does one model step represent? The model integrates with α = 0.3 per step (`model.py`, x ← 0.7x + 0.3·input) and adaptation with β = 0.1; no dt was fixed.

**Anchor 1 — unit time constant (α = dt/τ, Yang 2019 convention).** τ = 100 ms (the NMDA-like synaptic convention Yang uses for this model class, after Wang 2002) gives **dt = 30 ms**. τ = 10–20 ms (membrane, Wang 2002 model values; Yang's "around 20 ms") gives dt = 3–6 ms. The membrane reading is reported but not preferred: rate units that integrate synaptic input follow the slow synaptic time constant (Yang's stated reason); this is a convention, labelled as such.

**Anchor 3 — task durations matched to the paradigms the battery imitates (Yang 2019).** dt such that our epochs equal Yang's: delays 4–30 steps ↔ 200–1600 ms gives dt = 50–53 ms; Dly DM stimuli 6 steps ↔ 300 ms gives 50 ms. Band: **50–53 ms.** (Our tasks were not built to Yang's ms values; this band says what dt would make them coincide.)

**Anchor 2 — measured network timescale vs Murray 2014 (the only check that runs; no training).** *Revised after review, before any run.*
* Checkpoints: `_runs/stage1/reserve/atlas_s0.pt` (atlas) **gives the anchor-2 band**; `pm_s0.pt` (path-matched shuffle; its region names carry no anatomy) is a control for whether the ordering comes from the wiring and enters no band. n = 1 each, so the ordering is descriptive.
* Probe = the trained condition closest to Murray's foreperiod: an **RT Go catch trial** (`battery.py` `_trial`, `rt` and `catch`): fixation channel on and the `rt_go` rule channel on for the whole trial, no stimulus; input noise 0.1 on every visual and auditory channel at every step (as in `Battery.sample`). Primary length **T = 48 steps**, the longest RT Go catch trial in training (4 + 30 + 14). The first 20 steps are discarded (onset transient; adaptation starts at 0 with τ_a = 10 steps), leaving 28 analysed steps (lags 1–27). 512 trials, seed 4242. Secondary, reported for information: the same with the `rt_anti` rule.
* **Sources of trial-to-trial variability:** input noise 0.1 (white, every input channel, enters only via LGB/MGB) and model noise 0.05 (white, added to x after the leak step, not α-scaled; `model.py`). Initial x and adaptation trace are zero and deterministic.
* **State check:** the fraction of analysed steps on which M1's 9-class argmax is not SILENT is reported; if it exceeds 5 %, the network is not in a fixation state and the anchor-2 estimate is flagged as such.
* **Stationarity check (secondary, information only):** the same probe at T = 80; across-trial variance per step per region, and the fit on steps 20–48 vs 48–80. Steps 48–80 are beyond any trained fixation-only period.
* Statistic: per region, L and R hemispheres **pooled** (2 × 32 units, as in the decoding convention), L and R also reported separately as a check. Per unit, across-trial Pearson R between steps i and j (activity mean-subtracted across trials at each step), lags k = |i − j| ≥ 1 only. Units with zero across-trial variance at a step are excluded from the pairs involving it, and their count is reported. R averaged over units and pairs at each lag; population fit R(k) = A[exp(−k/τ) + B] by least squares from the lag of maximum decrease of R (Murray's method).
* τ is accepted in **[1, 9.3] steps** (1 to window/3); outside that range the estimate is "unreliable" and enters no band. Fits with the maximum lag capped at 10 are reported beside the full-window fit (Murray's foreperiods spanned about 10–30 bins of 50 ms). For reference, the leak alone gives −1/ln 0.7 ≈ 2.8 steps.
* Murray areas present in the atlas: PFC (LPFC), OFC, Cingulate (ACC), Parietal_Assoc (LIP), S1. V1 is reported alongside as the visual-sensory reference (Murray's visual area is MT, not in the atlas).
* Anchor-2 band (atlas only): dt_lo = 50 ms / τ_min, dt_hi = 350 ms / τ_max (τ in steps) over the mapped regions with an accepted estimate. If dt_lo > dt_hi the band is empty: "no single dt maps the model's range onto Murray's". The ordering (sensory < parietal < prefrontal, cingulate longest) is reported descriptively for both checkpoints.

**Decision rule (fixed now; it will not be re-read after anchor 2 runs, e.g. as "two of three agree").**
* Each anchor gives a band: anchor 1 = {30 ms} (NMDA convention), anchor 3 = [50, 53] ms, anchor 2 = [dt_lo, dt_hi].
* If all non-empty bands share a value after widening each by ×/÷ 1.25 (a labelled convention; Murray report that their results "were similar for changes of ±20 %" in bin size), dt = the geometric mean of the overlap, reported with the overlap as its range.
* Otherwise: no automatic choice. The anchors and their bands go to the user, who picks; the choice is labelled per CLAUDE.md (a convention, or a biological mechanism with its source).
* **Anchors 1 and 3 already fail the rule:** the nearest edges are 30 and 50 ms, 50/30 = 1.67 > 1.25² = 1.5625 (30 × 1.25 = 37.5 < 50 / 1.25 = 40). **The outcome is therefore fixed: a user choice, whatever anchor 2 shows.** Anchor 2 is information for that choice, not an input that can trigger the automatic choice.
* Anchor 3 uses only Yang's delay endpoints (discrete {200 … 1600} mapped onto our continuous 4–30) and the Dly DM 300 ms stimulus. Left out, because our single 6-step stimulus cannot match a variable duration: Go stimulus U(500, 1500) ms → 83–250 ms per step; DM stimulus {400, 800, 1600} → 67–267 ms; RT Go U(500, 2500) → 83–417 ms. Reported to the user with the rest.

**Recorded consequences (computed for the chosen dt; shown here for 30 and 50 ms).**
* Task epochs: delay 4–30 steps = 120–900 ms (30 ms) / 200–1500 ms (50 ms), vs Yang 200–1600 ms; held-out delays 35–45 = 1.05–1.35 s / 1.75–2.25 s; stimulus 6 steps = 180 / 300 ms; response window 14 steps = 420 / 700 ms; interval 4–12 steps = 120–360 / 200–600 ms; reversal round 13 steps = 390 / 650 ms; longest trial 64 steps = 1.9 / 3.2 s.
* Interval: sub-second under both (120–360 or 200–600 ms), the side Buhusi & Meck assign to the cerebellum (millisecond timing); Stage 5 decides with its own controls.
* Adaptation: τ_a = 1/β = 10 steps = 300 / 500 ms (no verified biological comparison).
* BTSP (Bittner 2017, in vivo kernel ~3 s before + ~2 s after = ~5 s): 167 steps at 30 ms, 100 steps at 50 ms, vs the current longest trial of 64. From the slice data (nearly 4 s backward + more than 2 s forward, ~6 s): about 200 / 120 steps. A Stage-6 trial must span at least that.
* Compute: BPTT time and memory scale linearly with trial length T. Stage 1 trained at 1.34 s/step (two arms in parallel at 3 threads each) with T ≤ 64 (24,000 steps ≈ 8.9 h per seed). A 167-step trial would cost about 2.6× (≈ 3.5 s/step, ≈ 23 h per seed for 24,000 steps on this machine); 100 steps about 1.6× (≈ 14 h). Scaling by the longest trial in a batch is a rough proxy. Retiming Yang's epochs exactly at 30 ms (delays up to 53 steps, stimuli up to 83) would lengthen trials similarly. Estimates; not measured.

**Outputs.** The chosen dt written into ROADMAP (Stage 2 line) and here; a `dt_ms` field added to run metadata (engineering change; no effect on dynamics; tests updated). Nothing else in the model or tasks changes.

**Not in Stage 2.** No change to α, β or task step counts; no training. One attempt: if anchor 2 cannot be estimated, the decision uses anchors 1 and 3 only.

## Stage 2 — anchor 2 result: intrinsic timescales of the saved networks (automated run at commit dd583ad, output dc34033; reviewed 2026-12-21; descriptive only, n = 1 per arm; information for the user's choice of dt, not an input to an automatic choice)

*The reviewer's wording edits (the reading at the end of this section) were applied by hand; the tables are the automated output, unchanged. "Dead units" = units whose rate is exactly 0 on every trial at ≥ 1 analysed step (ReLU); they are excluded from the pairs touching those steps, so τ is the τ of the remaining units (PFC at most 34 units, OFC at most 19).*

Descriptive (n = 1 per arm, no training). Probe: RT Go catch trial, 512 trials, seed 4242, first 20 steps discarded. τ in steps; accepted in [1, window/3]. Fit from the lag of maximum decrease (grid least squares).

**atlas/primary_rt_go_T48** (M1 non-silent on 0.4% of analysed steps)

| region | τ full | τ lags ≤ 10 | τ L | τ R | start lag | R(1) | dead units |
|---|---|---|---|---|---|---|---|
| PFC | 5.85 | 5.95 | 6.18 | 5.40 | 2 | 0.886 | 30/64 |
| OFC | 6.02 | 20.77 (unreliable) | 5.31 | 5.87 | 4 | 0.956 | 45/64 |
| Cingulate | 2.53 | 2.75 | 2.35 | 2.74 | 1 | 0.623 | 18/64 |
| Parietal_Assoc | 2.39 | 2.89 | 2.38 | 2.41 | 1 | 0.747 | 1/64 |
| S1 | 3.22 | 3.39 | 3.12 | 3.30 | 1 | 0.688 | 7/64 |
| V1 | 2.44 | 2.70 | 2.39 | 2.48 | 1 | 0.694 | 1/64 |

**pathmatched/primary_rt_go_T48** (M1 non-silent on 9.5% of analysed steps; > 5 %: not a fixation state, flagged)

| region | τ full | τ lags ≤ 10 | τ L | τ R | start lag | R(1) | dead units |
|---|---|---|---|---|---|---|---|
| PFC | 3.48 | 4.80 | 5.31 | 1.76 | 1 | 0.789 | 45/64 |
| OFC | 4.34 | 5.25 | 3.80 | 5.83 | 1 | 0.775 | 45/64 |
| Cingulate | 5.72 | 15.66 (unreliable) | 6.26 | 4.38 | 2 | 0.876 | 54/64 |
| Parietal_Assoc | 3.64 | 7.27 | 4.36 | 2.94 | 2 | 0.884 | 45/64 |
| S1 | 6.66 | 12.60 (unreliable) | 6.42 | 6.76 | 1 | 0.851 | 42/64 |
| V1 | 3.35 | 4.13 | 2.67 | 3.91 | 1 | 0.780 | 22/64 |

**atlas/secondary_rt_anti_T48** (M1 non-silent on 0.6% of analysed steps)

| region | τ full | τ lags ≤ 10 | τ L | τ R | start lag | R(1) | dead units |
|---|---|---|---|---|---|---|---|
| PFC | 5.47 | 6.45 | 5.22 | 5.44 | 1 | 0.848 | 30/64 |
| OFC | 6.04 | 9.98 (unreliable) | 6.02 | 6.69 | 4 | 0.924 | 46/64 |
| Cingulate | 2.52 | 2.72 | 2.33 | 2.74 | 1 | 0.624 | 18/64 |
| Parietal_Assoc | 2.41 | 2.91 | 2.37 | 2.45 | 1 | 0.749 | 1/64 |
| S1 | 3.20 | 3.38 | 3.11 | 3.29 | 1 | 0.687 | 7/64 |
| V1 | 2.42 | 2.68 | 2.35 | 2.48 | 1 | 0.695 | 1/64 |

**pathmatched/secondary_rt_anti_T48** (M1 non-silent on 6.0% of analysed steps; > 5 %: not a fixation state, flagged)

| region | τ full | τ lags ≤ 10 | τ L | τ R | start lag | R(1) | dead units |
|---|---|---|---|---|---|---|---|
| PFC | 3.55 | 5.11 | 5.40 | 1.84 | 1 | 0.798 | 44/64 |
| OFC | 4.25 | 5.14 | 3.80 | 5.51 | 1 | 0.775 | 45/64 |
| Cingulate | 6.57 | 12.57 (unreliable) | 8.60 | 4.65 | 1 | 0.869 | 53/64 |
| Parietal_Assoc | 3.25 | 6.11 | 4.44 | 3.00 | 3 | 0.882 | 45/64 |
| S1 | 8.31 | 24.06 (unreliable) | 9.78 (unreliable) | 6.76 | 1 | 0.875 | 40/64 |
| V1 | 3.36 | 4.14 | 2.66 | 3.95 | 1 | 0.780 | 22/64 |

**Anchor-2 band (atlas, primary):** dt_lo = 50 / 2.39 = 20.9 ms, dt_hi = 350 / 6.02 = 58.1 ms → band [20.9, 58.1] ms. Regions used: PFC 5.85, OFC 6.02, Cingulate 2.53, Parietal_Assoc 2.39, S1 3.22.

*atlas, all regions with an accepted τ, shortest to longest:* Thal_MD 1.57, LGB 1.91, Parietal_Assoc 2.39, V1 2.44, Cingulate 2.53, M1 2.81, Temporal_Assoc 2.92, MGB 3.22, S1 3.22, Vermis 3.28, Wernicke 3.29, Thal_Ant 3.32, Aud_Cortex 3.51, Cerebellar_Ctx_Motor 3.54, Mammillary_Bodies 3.71, Thal_VL 3.97, Inf_Olive 4.14, Pontine_Nuclei 4.14, Cerebellar_Ctx_Sensory 4.29, Habenula 4.39, Entorhinal_Ctx 4.65, Broca 4.82, TRN 4.90, Caudate 4.97, SNc 5.12, SNr 5.22, Nuc_Basalis 5.22, STN 5.61, PFC 5.85, OFC 6.02, Locus_Coeruleus 6.11, SMA 6.24, GPi 6.34, Red_Nucleus 6.45, Amygdala 6.58, Hippocampus 6.73, Nuc_Accumbens 6.94, Putamen 6.94, Premotor_Ctx 7.37, PAG 7.39, Septal_Nuclei 8.40, RF 8.99.

*pathmatched, all regions with an accepted τ, shortest to longest:* Thal_VL 2.63, Locus_Coeruleus 2.96, LGB 3.10, V1 3.35, Cerebellar_Ctx_Sensory 3.44, RF 3.46, PFC 3.48, Amygdala 3.60, Parietal_Assoc 3.64, M1 3.67, SNr 4.05, Temporal_Assoc 4.07, Caudate 4.14, Vermis 4.14, OFC 4.34, Red_Nucleus 4.53, Mammillary_Bodies 4.61, Cerebellar_Ctx_Motor 4.62, Premotor_Ctx 4.69, Pontine_Nuclei 4.78, MGB 4.86, Thal_Ant 5.03, Nuc_Basalis 5.20, Septal_Nuclei 5.34, SMA 5.39, TRN 5.40, Nuc_Accumbens 5.52, Cingulate 5.72, Aud_Cortex 5.93, GPi 5.96, Hippocampus 6.15, Putamen 6.24, Inf_Olive 6.42, Thal_MD 6.51, S1 6.66, SNc 6.95, Broca 7.36, Habenula 7.39, PAG 8.06, Entorhinal_Ctx 8.64, STN 8.68, Wernicke 8.86.

**Stationarity (T = 80, rt_go; information only).**

| region | τ steps 20-48 | τ steps 48-80 | mean var 20-48 | mean var 48-80 |
|---|---|---|---|---|
| atlas PFC | 6.36 | 11.20 (unreliable) | 0.1369 | 0.8581 |
| atlas OFC | 6.23 | 9.21 | 0.04298 | 0.3812 |
| atlas Cingulate | 2.54 | 2.32 | 0.003007 | 0.003178 |
| atlas Parietal_Assoc | 2.41 | 2.48 | 0.004052 | 0.003508 |
| atlas S1 | 3.22 | 3.71 | 0.002972 | 0.004971 |
| atlas V1 | 2.48 | 2.40 | 0.001699 | 0.001152 |
| atlas M1 non-silent | 21.1% (steps 20-80) | | | |
| pathmatched PFC | 3.86 | 6.30 | 0.04498 | 0.6563 |
| pathmatched OFC | 4.35 | 4.61 | 0.008857 | 0.01085 |
| pathmatched Cingulate | 6.68 | 5.77 | 0.03757 | 0.08692 |
| pathmatched Parietal_Assoc | 3.21 | 5.09 | 0.008474 | 0.07274 |
| pathmatched S1 | 6.88 | 6.73 | 0.02038 | 0.06091 |
| pathmatched V1 | 3.28 | 3.43 | 0.01716 | 0.01541 |
| pathmatched M1 non-silent | 37.8% (steps 20-80) | | | |

**Reading (reviewed).**
* **The rule was applied as fixed.** Anchors 1 (30 ms) and 3 (50–53 ms) disagree, so the user picks dt. Anchor 2 is information for that choice.
* **What the band means.** [20.9, 58.1] ms is the set of dt for which every mapped area's τ, in ms, falls inside Murray's pooled 50–350 ms: our shortest area maps to 50 ms and our longest to 350 ms. It is built from the extremes, not a per-area match (Murray's per-area values, Fig. 1d, were not read). The model's spread is 6.02 / 2.39 ≈ 2.5×, Murray's 7×: **the band is wide because the model's hierarchy is compressed, not because it agrees.** At 30 ms our mapped areas span 72–181 ms; at 50 ms, 120–301 ms. Containing both 30 and 50 means anchor 2 does not tell anchors 1 and 3 apart; it is not a third vote for either.
* **The lower edge is the unit leak, not network dynamics.** Cingulate 2.53, Parietal_Assoc 2.39 and V1 2.44 sit below the leak-only 2.8 steps (S1 3.22), and their across-trial variance (0.0017–0.004) is at the level the injected model noise alone gives. These regions show leak-filtered private noise, so dt_lo ≈ 50 / 2.4–2.8 restates α = 0.3 (a property of our method). The lower edge is not independent of anchor 1.
* **The upper edge is effectively PFC's.** OFC's curve is not an exponential: R falls almost linearly (0.956, 0.888, 0.802, 0.707, …), dips to about −0.19 near lag 20 and recovers; the fit has A = 1.93, B = −0.12 (implied R(0) ≈ 1.70, impossible for a correlation), starts at lag 4, and the lags ≤ 10 fit gives 20.8. It passed the [1, 9.3] filter only because the filter does not check fit shape. PFC fits cleanly (5.85; lags ≤ 10: 5.95): 350 / 5.85 = 59.8 ms, so the upper edge is about 58–60 ms either way. A > 1 with B < 0 is common in the JSON (A of 1.5–4.5 in many regions); the fit form is often misspecified here, possibly by an adaptation undershoot (τ_a = 10 steps) — untested.
* **PFC and OFC are non-stationary inside the analysed window.** In the T = 80 run, PFC variance rises from 0.0026 at step 0 to 0.053 at step 18, averages 0.137 over steps 20–48 and 0.858 over 48–80 (OFC: 0.0015 → 0.016 → 0.043 → 0.381). Variance grows throughout, including within 20–48; trajectories drifting apart across trials inflate R at long lags, so the "long τ" of PFC/OFC may partly be slow drift, not an intrinsic timescale.
* **Sampling spread.** The T = 80 run's steps 20–48 are the same probe with different noise draws: PFC 6.36 vs 5.85, OFC 6.23 vs 6.02 (about 5–9 %); dt_hi would be 350 / 6.36 = 55 ms.
* **Ordering does not reproduce Murray, and the control cannot speak to it.** Only PFC/OFC come out long; Cingulate is among the shortest (Murray: ACC longest), parietal ≈ V1. Long τ also appears in Putamen 6.94, Hippocampus 6.73, Amygdala 6.58, GPi 6.34 and Septal 8.40, regions the Stage 1 lesion map found carry no task (OFC and Cingulate were not lesion groups): long timescales here are not tied to task work. The path-matched arm is flagged (M1 non-silent 9.5 %; 40–54 of 64 units dead in most mapped regions). With n = 1 per arm nothing can be said about whether the ordering comes from the wiring.
* **Beyond the trained length the network leaves the fixation state.** M1 non-silent, recomputed by step range (same seed): atlas 0.7 % over steps 20–48 and **38.9 % over 48–80**; path-matched 10.2 % and 62.0 %. The lags ≤ 10 fits are information only (with 10 lags, τ above about 3–4 is poorly constrained).
* **Consequence for Stages 5 and 6 (added):** at T = 80 the atlas network no longer holds fixation, so any longer Stage 5/6 trial needs retraining with its own controls, not just longer evaluation.

## Stage 2 — user decision on dt (2026-12-21)

**dt = 30 ms per model step.** Anchor 1: the unit time constant is read as τ = 100 ms, the slow synaptic (NMDA) time constant (Wang 2002, Neuron 36:955; Yang et al. 2019, Nat. Neurosci. 22:297, which uses the same convention for this model class), so dt = α·τ = 0.3 × 100 ms. **Label (CLAUDE.md): a biological convention** — the mechanism is real (NMDA-dominated synaptic integration), but mapping our rate unit's single time constant onto it is a modelling convention, not a measurement. Anchor 3 (50–53 ms) and anchor 2 (an uninformative 21–58 ms band) are recorded above and were not chosen.

* Recorded in code as `brain_sim.model.DT_MS = 30.0`, saved as `dt_ms` in checkpoints and Stage-1-style run metadata. Metadata only: it does not enter the dynamics (tests: 147 pass).
* **Open issue for Stage 6 (not a reason to change dt):** at 30 ms the BTSP window (in vivo kernel ~5 s; slice data ~6 s) spans about 167–200 steps against today's longest trial of 64; BPTT time and memory scale with trial length, about 2.6–3.1× per step (≈ 23–28 h per seed for 24,000 steps on this machine, a rough estimate), and the atlas network does not hold fixation beyond its trained length (M1 non-silent 38.9 % over steps 48–80), so longer trials need retraining with their own controls.
* **Stage 5 candidate added to ROADMAP (user decision):** region-specific time constants following the cortical hierarchy of timescales (Murray et al. 2014, Nat. Neurosci. 17:1661; Chaudhuri, Knoblauch, Gariel, Kennedy & Wang 2015, Neuron 88:419–431, doi 10.1016/j.neuron.2015.09.008 — citation verified), tested with the usual controls.

## Stage 2 — closed (user decision, 2026-12-21)

**Stage 2 is closed.** Definition only, as decided; no training was run.

**Final record.**
* **Result:** one model step = 30 ms (biological convention, unit τ = 100 ms, NMDA; Wang 2002; Yang 2019).
* **Under 30 ms:** delays 4–30 steps = 0.12–0.9 s (held-out 35–45 = 1.05–1.35 s); stimulus 180 ms; response window 420 ms; interval task 0.12–0.36 s (sub-second, the cerebellar side in Buhusi & Meck 2005); reversal round 390 ms; longest trial 1.9 s; adaptation τ_a = 300 ms. Shorter than the paradigms the battery imitates (Yang's delays 0.2–1.6 s; stimuli 0.3–2.5 s).
* **Anchor 2 (descriptive, n = 1):** the trained network's regional timescales span only about 2.4–6 steps (72–181 ms at 30 ms) against Murray's 50–350 ms; the shortest regions show only the unit leak; ACC is not the slowest. This motivates the Stage 5 candidate above.
* **Unverified, used in no rule:** Jazayeri & Shadlen 2010 interval ranges; Benda & Herz 2003 adaptation ranges.
* **Open for Stage 6:** the compute cost of BTSP-length trials (above).

**Next step:** the user decides. Stage 3 (atlas validation) is next in ROADMAP order. Nothing is running. Branch `sim-stage-2-timescale`; master unchanged since a494511.

## Stage 3 — atlas validation: plan and user decisions (2026-12-21)

Branch `atlas-stage-3-validation`, created from master 64a7715 ("Close roadmap Stage 2"). Plan as proposed in chat (scope, source order, levels A/B/C/U, versioning, path to master and the visualizer), with these user decisions:

1. **Closing rule:** Stage 3 closes when every core connection is scored, counts per level are reported, and every U connection and every proposed add / remove / re-sign has the user's decision. No minimum A/B share.
2. **No re-check of saved networks after wiring changes:** their weights belong to the old wiring. The next training stage uses the new atlas version.
3. **Second pass** (the connections only the visualizer uses) comes later, separately.
4. **"Any matched pair" is too lenient for broad regions:** for each connection also record the fraction of matched area pairs that are connected and the strongest and median FLNe, and flag connections supported only by very weak projections, with the threshold taken from Markov 2014 (verified below).

## Stage 3 — pre-registration (written before any work; reviewer to check)

**What this stage is.** A descriptive curation stage: no hypothesis test, no training, no change to the model. Its product is a source record for every core connection and a count per confidence level. Any change to the wiring is a separate user decision.

**Scope (counted on master 64a7715, read-only).**
* The simulation core: 92 nodes (49 base regions) and 225 directed edges, giving **114 connections** when `_L`/`_R` copies are merged: 81 same-side, 10 crossed, 23 involving a midline node. In the scoring unit the `_L`/`_R` copies never differ in sign.
* 21 of the 114 are cortico-cortical (the only ones Markov's FLNe can speak to).
* 12 of the 225 edges are atlas sign 0 with glutamate, promoted to +1 by `brain_sim.core._simulation_sign`. Both the atlas sign and the simulation sign are scored.
* No new regions in Stage 3. The other 296 atlas edges are the later second pass.

**Atlas version 0 (recorded now, so the implementation must reproduce it).** The fingerprint is the sha256 of the compact JSON of the sorted list of (src, dst, atlas sign, neurotransmitter):
* full atlas, 521 edges: `641740a0e9705a54daa2a480bdc8a4b0be1198e690d958d24fabbbae73dbca1a`
* simulation core, 225 edges: `2e61cd5c17ca9e0731eac549eadd1980d4d1aadab44d5d16df64cada9a3398b9`

Every checkpoint trained before Stage 3 (Stages 0–2) used version 0.

**Sources, strongest first.** Citations were checked in PubMed on 2026-12-21; the Markov thresholds were checked in the full text (Europe PMC, PMC3862262).
1. **Macaque tract-tracing:**
   * Markov et al. 2014, Cereb Cortex 24:17–36, doi 10.1093/cercor/bhs270: retrograde tracers in 29 of 91 areas; 1,615 pathways, a third of them new; FLNe range 5 log units.
   * CoCoMac collations (Stephan et al. 2001, Phil Trans R Soc B 356:1159; Bakker, Wachtler & Diesmann 2012, Front Neuroinform 6:30).
   * Primary primate tracer papers for subcortical loops, e.g. Kelly & Strick 2003, J Neurosci 23:8432 (cerebellum); Haber & Knutson 2010, Neuropsychopharmacology 35:4 (basal ganglia and reward).
2. **Rodent tract-tracing, only where primate data are missing:**
   * Oh et al. 2014, Nature 508:207 (Allen mouse connectivity atlas).
   * Schwarz et al. 2015, Nature 524:88 (LC inputs: convergent input from many regions, including cerebellar Purkinje cells).
3. **Human diffusion MRI, supporting only:** never enough alone, and it gives neither direction nor sign.
   * Thomas et al. 2014, PNAS 111:16574: no method was highly accurate against macaque tracers.
   * Maier-Hein et al. 2017, Nat Commun 8:1349: 90 % of true bundles found, but more invalid bundles than valid.
   * Donahue et al. 2016, J Neurosci 36:6758: log tractography vs tracer weights r = 0.59.
4. **Reviews and textbooks:** lowest weight; used mainly for sign and transmitter.

**Data access (checked 2026-12-21).**
* core-nets.org (Markov data) responds, and so does connectivity.brain-map.org (Allen).
* The CoCoMac server returned 503. If it stays down, the primary papers it collates are used directly and the gap is reported.
* If the Markov 29 × 91 FLNe matrix cannot be obtained, work stops and the user decides.

**Confidence levels.** Each connection gets one level for existence and direction, and a separate level for sign and transmitter:
* A: direct primate tracer evidence.
* B: a primate collation or review, or direct rodent tracer evidence.
* C: a rodent review, human diffusion MRI only, or a textbook.
* U: no source found.

A connection with any human-specific region (Broca, Wernicke) is capped at B, because the macaque homologue (areas 44/45; Tpt/posterior STG) is assumed.

**Region mapping, fixed before any scoring.**
* The table from each cortical atlas region to Markov's 91 areas is committed, and checked by the reviewer, before any FLNe is looked up. It is not changed after scores are seen; any later change is reported with both versions.
* Subcortical regions map to the structure names in the source papers.

**Breadth metrics (user decision 4), for each cortico-cortical connection X → Y:**
* Testable pairs are (source area in X's mapping, injected target area in Y's mapping). Markov's injections are retrograde, so only injected targets can be tested.
* Recorded:
  - the number of testable pairs;
  - the **fraction connected** (pairs with FLNe > 0 over testable pairs);
  - the **strongest FLNe**;
  - the **median FLNe** over connected pairs, and also over all testable pairs counting absent ones as 0.
* **Weak-only flag:** strongest FLNe < 10⁻⁴. This is Markov 2014's own "sparse" class: "strong (log10(FLNe) greater than −2), moderate (log10(FLNe) equal or less than −2 and greater or equal to −4), or sparse (log10(FLNe) less than −4)". The paper also states a reliability floor of the FLNe of < 6 × 10⁻⁵ for its repeat injections, so sparse values are close to the detection limit.
* **Not-testable flag:** no injected target in Y's mapping. The connection is then scored from other sources.
* Subcortical and rodent sources have no FLNe. Their quantitative measure (e.g. Allen normalized projection volume) is recorded when available, with no pre-set threshold, because Markov's classes don't carry over.
* Flags are reported. They don't change the level automatically; what to do with a flagged connection is a user decision.

**Reverse check.** Connections between two core regions with level A or B evidence that are absent from the atlas are listed as candidates to add (for example LC inputs beyond the amygdala). Nothing is added in Stage 3 without a decision.

**Procedure.**
* Every reference is verified against PubMed or the paper text before it is entered, and each entry cites a page, figure or table. A source that cannot be verified is not used, as in Stage 2.
* The full scoring table is checked by the reviewer before it is reported.
* The basis rule (CLAUDE.md) applies: every proposed add / remove / re-sign states its anatomical source (type 1).
* How neuroscience handles the same issue: CoCoMac grades each report's precision; Markov reports graded weights rather than presence alone; diffusion MRI is validated against tracers (Thomas 2014; Donahue 2016).

**Outputs.**
* `brain/provenance.py`: one record per core connection, with fields reference(s), species, method, mapping, levels, breadth metrics and flags.
* The committed region-mapping table.
* `ATLAS_VERSION` in `brain/__init__.py` and a build-time fingerprint that reproduces the hashes above. Both are saved in every brain_sim checkpoint and run's metadata.
* Visualizer tooltips with source and level, and an optional confidence colouring. `cns_complete_atlas.html` is rebuilt in the same commit.
* Tests check that every core connection has a record, that the version and fingerprint match, and that the committed HTML carries the current fingerprint.
* A HANDOFF report with counts per level, flag counts, the U list and the add/remove/re-sign proposals.

**Not in Stage 3:** training; re-checking saved networks; wiring changes without a decision; the second pass.

**Closing rule:** user decision 1 above.

## Stage 3 — pre-registration additions after review (2026-12-21, before any work)

The reviewer returned "revise", with 7 blocking and 7 minor issues and no escalation. These additions are part of the pre-registration and override the text above where they differ. Issue numbers follow the review.

1. **Outcome per connection, separate from its level:** supported / contradicted / not tested / conflict.
   * **Contradicted by Markov:** at least 3 testable pairs, and FLNe = 0 for all of them in all injections. Fewer than 3 all-zero pairs counts as not tested by Markov.
   * A contradicted connection goes to the user as a remove candidate. It is never removed automatically.
   * **Add candidates (reverse check):**
     - Cortex: a pair of core regions not connected in the atlas, with at least 3 testable pairs, strongest FLNe ≥ 10⁻⁴ (Markov's moderate class or above), and fraction connected ≥ 0.5 at FLNe ≥ 10⁻⁴.
     - Elsewhere: a level-A primate tracer paper that explicitly reports the projection.
     - The number of region pairs meeting only the lax rule (any FLNe > 0) is reported as a count, not as candidates.
   * The subcortical reverse check is limited to projections stated in sources already read for scoring, plus LC inputs (Schwarz 2015), which ROADMAP names. There is no separate open-ended search.
2. **Conflicting sources:** the higher-ranked source wins and sets the level. A conflict between sources of the same rank is flagged "conflict" and goes to the user like a U.
3. **Markov data:**
   * **(a) File.** First choice: the Markov 2014 29 × 91 FLNe dataset from core-nets.org. It answered HTTP 200 on the first check today; a TLS error followed on retry. Fallback: the paper's Supplementary Table 3 neuron counts, with FLNe recomputed by the paper's definition (labelled neurons in the source area ÷ all labelled neurons minus those intrinsic to the injected area). The file used, its sha256 and the download time go in HANDOFF.
   * **(b) Repeat injections.** If the file gives one averaged value per pathway, it is used as given. If it gives values per injection:
     - connected = labelled in at least 1 injection;
     - strength = arithmetic mean over injections, with absent counted as 0;
     - Markov's geometric mean (which excludes absent cases) and "present in all injections" are reported alongside.
   * **(c) The reliability floor.** The fraction connected is reported twice, at FLNe > 0 and at FLNe ≥ 10⁻⁴, both fixed now. The earlier remark that sparse values are "close to the detection limit" is withdrawn. Only the quoted sentence stands: "a lower limit to the reliability of the FLNe of <6 × 10⁻⁵".
4. **Sign and transmitter:**
   * **Convention:** the sign is the transmitter of the projection neurons (Dale's principle), not the net effect on the target. Pallidal disinhibition, for example, is scored −1.
   * **Sign levels:**
     - A: primate evidence for the projection neurons' transmitter (retrograde label combined with VGLUT, GAD or similar markers);
     - B: rodent evidence of the same kind, or a primate review;
     - C: a textbook;
     - U: none.
   * **Sign 0** is correct when the principal transmitter is dopamine, noradrenaline, serotonin, acetylcholine or histamine.
   * **Mixed transmitters** (for example VTA's dopamine, GABA and glutamate) are scored on the principal transmitter the source names. Co-transmitters are recorded and flagged "mixed".
   * **The 12 promoted edges** (atlas 0, glutamate) are judged as atlas labels. A glutamatergic projection labelled 0 is mislabelled, so it becomes a re-sign proposal (to +1) for the user. The simulation already treats these edges as +1, so the dynamics would not change; the fingerprint would.
5. **Region mapping:**
   * Each row cites its parcellation or homology source.
   * No area belongs to two regions. Where regions overlap (PFC and OFC; Cingulate and SMA), each area goes to the one region its source names, and the assignment is listed.
   * Pairs whose source and target are the same area are dropped, since Markov excludes intrinsic label.
   * The subcortical name table (for example Thal_MD to MD, MDmc and MDpc; striatal subdivisions after Haber) is fixed in the same committed table, before any source is read for scoring.
6. **Ipsilateral only (verified in the full text):** Markov determined "the full set of ipsilateral cortical source areas projecting to each injected area". Testable pairs are therefore ipsilateral only. The 10 crossed connections, and any midline case that rests on contralateral projections, are flagged not testable by Markov.
7. **Existence and direction are scored separately.**
   * Diffusion MRI alone gives existence C and direction U, so the direction goes to the user.
   * A retrograde injection into the target gives direction at the level of the existence evidence.
8. **Rodent evidence for cortico-cortical connections** is capped at C, unless the homology of the rodent area is stated with a source, in which case the cap is B.
9. **Order can be checked afterwards:** HANDOFF records the commit hash of the reviewed mapping table before the Markov file is downloaded, and then the file's download time and sha256.
10. **Overwritten edges, checked read-only:**
    * Instrumenting `add_path_edge` during one full build shows that all 521 edges are written exactly once. None is written twice and no sign or transmitter is overwritten, so provenance describes the final edge data.
    * The check becomes a test.
11. **Every add, remove or re-sign proposal** reports its effect on core membership (the LGB/MGB → M1 path rule in `core.py`) and on the core fingerprint, so the decision is made with that in view.
12. **Node fingerprint, version 0:** sha256 of the sorted (node, region, group) list over the 271 atlas nodes is `7303a74e0c720d9ccb04518ea0ebf65fab68e233f30448c707ce6d1bd3e8c591`. It is recorded and checked alongside the two edge fingerprints.
13. **Testable count first:** once the mapping is fixed, and before any FLNe is read, the number of core connections Markov can test is reported. This is information, not a bar.
14. **Master:** Stage 3's outputs are meant to reach master (ROADMAP Stage 3). The merge needs the user's explicit approval at that point.

## Stage 3 — clarifications after the second review (2026-12-21, before any work)

The reviewer returned "proceed", with three clarifications to write in before any scoring and four minor ones. All seven are part of the pre-registration.

1. **Rank means level (A > B > C).** Where the source list and the levels disagree, the level decides. For example, CoCoMac is listed in group 1 but is level B, so a Markov contradiction (A) outranks a CoCoMac "present" (B), and the connection becomes a remove candidate. Two level-A sources that disagree (for example Markov against a primary primate tracer paper) count as a **conflict** and go to the user.
2. **Named exception for LC inputs.** LC inputs reported by Schwarz et al. 2015 (mouse, level B) may be proposed as add candidates, labelled "rodent only", because ROADMAP Stage 3 names LC inputs. No other level-B add is proposed outside cortex.
3. **Stop rule, stated precisely.** Work stops for a user decision only if both routes fail: the core-nets file, and the Supplementary Table 3 counts.
   * The paper says the table reports labelled-neuron counts per pathway ("the number of neurons reported in Supplementary Table 3 corresponds to about one-third of the expected number in the brain for a given injection"). That the table is complete per area is checked before it is relied on.
   * FLNe needs no intrinsic counts: its denominator, all labelled neurons minus those intrinsic, is the sum of extrinsic counts over all source areas of that injection.
4. **The 0.5 cutoff in the add rule is our own pre-set choice,** not taken from Markov. Only the 10⁻⁴ cutoff is Markov's.
5. **"Absent, fewer than 3 pairs"** is its own outcome: Markov tested 1–2 pairs and all were zero. It is reported separately from "not tested", goes to the user like a U, and changes no proposal rule.
6. **Primary strength.** The weak-only flag and the fraction connected at ≥ 10⁻⁴ both use the primary strength: the value as given if the file is averaged, otherwise the arithmetic mean with absent counted as 0. Markov's geometric mean is reported for information only.
7. **Flags reach the user.** The closing report lists the weak-only, "mixed" and "conflict" connections separately, alongside the U list and the proposals. Each list needs the user's decision under closing rule 1.

## Stage 3 — region-to-area matching table (work item 1; draft for review)

User decision (2026-12-21): keep the LC rodent-only rule as written. Start work item 1, the matching table; the reviewer checks it, and it is committed before any connection data are downloaded.

**Table:** `brain/area_map.py` (data only), with tests in `tests/test_area_map.py` (4 pass).
* All 91 Markov areas are accounted for exactly once: **70 matched to the 15 core cortical regions**, 4 matched to non-core atlas regions (Insula: INSULA, Gu, Parainsula; Piriform_Ctx: PIRIFORM), and **17 unmatched** because the atlas has no such region:
  - extrastriate visual: V2, V3, V3A, V4, V4t, MT, MST, FST, V6, DP, Pro.St.;
  - parietal operculum: SII, 7op;
  - parahippocampal: PERIRHINAL, TH/TF;
  - auditory parabelt: PBr, PBc.
* All 34 subcortical core regions have a fixed structure-name row. Hippocampus has both a cortical row (SUBICULUM only) and a subcortical row.
* Every row names its source. SOURCES records what was checked for each: "abstract" means the claim used was read in the PubMed abstract; "citation" means the reference exists but the specific claim was not read in the text.
* Weakest rows, all "citation" level:
  - Wernicke = TPt (Galaburda & Pandya 1983);
  - ventral premotor F4/F5 (Rizzolatti 1998);
  - cingulate area list (Vogt 2005);
  - cerebellar zones (Voogd & Glickstein 1998).
* Judgement calls (listed for review):
  - area 8 goes to PFC (the atlas has no FEF region);
  - 25 and 32 go to Cingulate, not OFC;
  - 24c/24d stay in Cingulate, not SMA;
  - 7op goes with SII (unmatched);
  - the parabelt is unmatched because Aud_Cortex is defined as 41/42;
  - Cerebellar_Ctx_Sensory is intermediate cortex only. Its atlas description says "intermediate and vermal"; the vermal cortex goes to Vermis so that no structure is in two regions. The mismatch is reported, not changed.

**Area names: source and a deviation.**
* The main text of Markov et al. 2014 (Cereb Cortex) does not list all 91 areas. The names were taken from Markov et al. 2014, J Comp Neurol 522:225–259 (doi 10.1002/cne.23458; Europe PMC PMC4255240; same M132 atlas), which gives exactly 91.
* **Deviation from the pre-registration:** that paper also contains a connectivity table (laminar SLN values, not FLNe). While locating the names, a few table rows appeared in my search output: fragments of the inputs to 8L, 8m, MT, STPc and 7A, including some 0.00 SLN entries.
* After that, only the set of table-cell names was extracted (no values were read), and no FLNe was seen.
* Rows that could have been influenced: area 8 in PFC, the OFC areas (OPRO, OPAI), and the parietal and temporal rows. The placement of area 8 follows the atlas description and Petrides & Pandya 1999, not those rows. The reviewer is asked to judge whether this compromises the order rule.

## Stage 3 — matching table: reviewer escalation and user decision (2026-12-21)

**Reviewer (first check of the table): escalate.** The SLN fragments count as connection data, because an SLN value exists only for a pathway that exists. They touched open choices (8L/8m in PFC, STPc in Temporal_Assoc, 7A in Parietal_Assoc). Mechanical checks passed. Fixes were requested: the area-8 source, the broad readings of Temporal_Assoc and Parietal_Assoc, the VA/VL split, an incomplete weak-source list, and some unlisted judgement calls.

**User decision (2026-12-21), in full:**
* The deviation is accepted on the reviewer's condition: PFC, Temporal_Assoc and Parietal_Assoc edges are scored twice, and "mapping-sensitive" edges go to the user. Fixes 1–5 are approved.
* The paper copy is kept in `_runs/stage3/`, and its SLN table is not opened again before the table is committed.
* Additions:
  1. The double scoring separates "outcome changed" from "became untested", and lists the second separately.
  2. The VA/VL territory split is approved. GPi/SNr → Thal_VA and cerebellar → Thal_VL are tagged "definitional".
  3. 7A/7B: check whether another atlas region fits them better.
  4. State how MT is mapped.
  5. Area 8: if no source supports it, label it a judgement call; if the atlas has a FEF region, report back.
  6. 25/32 → Cingulate is approved.
  7. The amendment below.
  8. The cerebellar description mismatch goes into the proposals.
* Order: fixes → reviewer → commit and push → record the hash → download.

**Exposure record (reviewer mitigation 1a).**
* URL: https://www.ebi.ac.uk/europepmc/webservices/rest/PMC4255240/fullTextXML, fetched 2026-12-21 23:39:27 EET.
* Copy: `brain_sim/_runs/stage3/exposure/PMC4255240_markov2014_jcn.xml` (gitignored), sha256 `bfe0e2084c434b616ad41dac18ceac1517432f20e7ff34c8c8148954f4f79bf5`.
* Target rows seen in fragments: 8L, 8m, MT, STPc, 7A. No values are recorded here.
* The Markov 2014 Cereb Cortex full text, used for the thresholds and the ipsilateral quote, is copied alongside: `PMC3862262_markov2014_cercor.xml`, sha256 `b847c66985de790feb1bc0b6333014382b02582de8ef619178e0a6a4ddb50f24`. Its text contains no connectivity matrix; its matrix is a figure.

**Checks for items 3 and 5: nothing to report.** A search of `brain/data.py` and `brain/builder.py` found no FEF or other area-8 region, and no inferior parietal, superior temporal sulcus or temporal pole region. So no atlas region fits 7A/7B better than Parietal_Assoc. Area 8 has no source read (Petrides & Pandya 1999's abstract covers 9, 46 and 9/46 only), so it is a labelled judgement call.

**Item 4: MT.**
* MT is unmatched, together with all extrastriate areas, because the atlas has no extrastriate region. This was forced, not chosen. *(A sentence claiming MT was unmatched before the exposure was deleted after review: the exposure happened while the names were being found, before any draft existed.)*
* Since MT belongs to no region, no core connection can be tested with MT as source or target, so the fragment cannot affect any direct score.
* MT can enter only as an intermediate X in an "indirect via X" label (amendment 7b). That label follows a fixed threshold rule on the Markov file, so the fragment cannot steer it either.

## Stage 3 — matching table, revised (fixes 1–5 and user additions; for review)

`brain/area_map.py`, with tests in `tests/test_area_map.py` (7 pass).

* **Matching rule, written in the module and applied to every row:**
  - The atlas definition decides.
  - An area outside the definition is matched only if a cited source places it there. If the atlas has no other region for it, it can be matched as a labelled judgement call with mapping confidence C.
* **Mapping confidence per area:**
  - A: the claim was read in a source, the atlas definition names the same area, or it is the same named structure.
  - B: a source is cited, but the specific claim was not read.
  - C: a judgement call with no source.
* **Cortical counts (70 matched areas):** 27 A, 29 B, 14 C.
* **Judgement calls (C):**
  - PFC: 8B, 8L, 8m, 8r (fix 1; no FEF region in the atlas).
  - Temporal_Assoc: STPr, STPi, STPc, IPa, PGa, TEMPORAL_POLE (fix 2: outside "inferior temporal", and the atlas has no other region for them).
  - Parietal_Assoc: 7A, 7B (fix 2: macaque inferior parietal lobule; no other region).
  - OFC: OPAI. Premotor_Ctx: ProM.
* **Sensitivity set:** the PFC, Temporal_Assoc and Parietal_Assoc judgement areas.
* **Thal_VA / Thal_VL (fix 3, read in the Ilinsky & Kultas-Ilinsky 1987 abstract):**
  - Thal_VA is the basal ganglia territory: VAmc (nigral), VAdc (= VLo of Olszewski) and VApc (pallidal).
  - Thal_VL is the cerebellar territory: area X, VPLo, VLc and VLps. It "does not receive basal ganglia projections".
  - VM (VLm) is in neither. A source that names only VM leaves the edge not tested.
  - VPL means the caudal part only; VPLo belongs to Thal_VL.
  - `DEFINITIONAL_EDGES`: GPi → Thal_VA, SNr → Thal_VA and Dentate → Thal_VL are tagged "definitional" (addition 2). These are the core edges of this kind; there is no Interposed_Fastigial → Thal_VL edge in the core.
* **Sources at "citation" level (fix 4, complete list):**
  - Rizzolatti 1998 (F4/F5)
  - Vogt 2005 (the cingulate list)
  - Galaburda & Pandya 1983 (Wernicke = Tpt)
  - Kaas 1983 (S1; the mapping is A anyway, because the atlas names Brodmann 3, 1, 2)
  - Lewis & Van Essen 2000 (the parietal areas' placement)
  - Felleman & Van Essen 1991 (TE/TEO)
  - Mesulam 1983 (septal and basalis)
  - Haber 2000 (striatum)
  - Voogd & Glickstein 1998 (cerebellar zones)
  - Carmichael & Price 1994 for OPRO (not in the part of the abstract read)
* **Subcortical rows:**
  - The standard nuclei now cite the SARM atlas (Hartig et al. 2021, NeuroImage 235:117996: 210 rhesus subcortical regions, Paxinos nomenclature, read in the abstract) instead of the atlas description alone.
  - Mapping confidence A: same named structure, or Ilinsky read for VA/VL.
  - Mapping confidence B: septal, basalis and the three cerebellar-cortex rows.
* **Other judgement calls listed:**
  - Wernicke = TPt only; the caudal parabelt is not added.
  - The parabelt is unmatched: it lies outside both candidate definitions.
  - 24c/24d stay in Cingulate; 7op goes with SII.
  - Hippocampus matches SUBICULUM only.

## Stage 3 — pre-registration amendment (2026-12-21, before any connection data; user decision)

1. **Mapping sensitivity (reviewer condition, user additions 1 and 2):**
   * Every connection that involves PFC, Temporal_Assoc or Parietal_Assoc is scored a second time with `SENSITIVITY_SET` removed. The committed table stays the primary version.
   * Changes between the two versions are reported in two separate lists:
     - **outcome changed:** supported in one version and contradicted or absent in the other. These connections are flagged "mapping-sensitive" and go to the user.
     - **became untested:** no testable pair is left once the sensitivity areas are removed.
   * Changes in fraction or strength that leave the outcome unchanged are recorded, not flagged.
   * Edges in `DEFINITIONAL_EDGES` are tagged "definitional" and are not counted as independently validated.
2. **(7a) Mapping confidence caps the level:**
   * An edge's existence level cannot exceed the mapping confidence of the areas that support it.
   * For a Markov-supported connection, the cap is the best min(confidence of the source area, confidence of the target area) over its connected pairs.
   * For a contradiction, the cap is the lowest confidence among the tested pairs.
   * For other sources, the cap is the confidence of the name rows (or areas) the source actually names.
3. **(7b) Indirect via X.** Suppose a direct connection comes out absent, contradicted or weak-only, and there is an unmatched area X with both legs at FLNe ≥ 10⁻⁴ in the Markov file (source-region area → X, and X → target-region area), each leg testable. Then the connection is labelled **"indirect via X"**, not absent or contradicted.
   * If one leg cannot be tested, the label is "possibly indirect via X (leg untested)".
   * For subcortical edges, a source stating that the route runs through a structure with no atlas region gives the same label.
   * These connections go to the user and are listed separately in the closing report.
4. **(7c) Absent needs an injected target, and partial coverage gives "not tested".**
   * Absent and contradicted already require testable pairs, meaning an injected target area.
   * Where a region's mapping covers only part of its structure (Hippocampus = SUBICULUM only), a missing Markov connection means "not tested", never absent or contradicted.
5. **Proposals list (user addition 8), for the closing report:**
   * P1: the description of `Cerebellar_Ctx_Sensory` says "intermediate and vermal", which overlaps `Vermis`. In the table, vermal cortex goes to Vermis only. The atlas is unchanged pending the user's decision.

## Stage 3 — matching table, second revision after review (2026-12-21)

The reviewer returned "revise", with 4 blocking and 6 minor issues and no escalation. Items 3 and 5 of the user's decision raise nothing. Applied:

1. **Thalamic nomenclatures.**
   * Thal_VA lists VAmc, VAdc and VApc (Ilinsky), VA and VLo (Olszewski), and VA and VLa (Jones / Hirai–Jones).
   * Thal_VL lists VL (Ilinsky), area X, VPLo, VLc and VLps (Olszewski), and VLp (Jones / Hirai–Jones).
   * The Jones convention (VLa pallidal-recipient, VLp cerebellar-recipient) comes from the reviewer and was not read in a source; the row says so.
   * A thalamic name not listed in these rows leaves the edge not tested.
2. **The two change lists in the double scoring, made exhaustive.** This replaces amendment item 1's definitions.
   * **Outcome changed:** any change other than a change to "not tested", in any of:
     - the outcome category (supported, contradicted, absent with fewer than 3 pairs, conflict);
     - the weak-only flag;
     - the "indirect via X" label.

     These go to the user as "mapping-sensitive".
   * **Became untested:** any change to "not tested". Listed separately.
3. **The reverse check is double-scored too.** Add candidates are computed in both versions. An add candidate that exists in only one version is flagged mapping-sensitive and goes to the user. This applies the condition the user accepted.
4. **MT:** the unsupported sentence was deleted (see above). The argument stands without it: placing MT in no region was forced, and the indirect label follows a fixed rule.
5. **Aud_Cortex areas (CORE, LB, MB) moved from A to B.** The equivalence 41/42 = core + belt was not read.
6. **PBc added to Wernicke as a judgement call (C).** Wernicke is defined as "left posterior superior temporal", and the caudal parabelt lies on the posterior STG. Wernicke edges stay capped at B. PBr alone remains unmatched. PBc was not an exposed row.
7. **Parietal note:** LIP, AIP and VIP lie in the intraparietal sulcus. They are admitted through the definition's dorsal-stream clause (B, placement not read).
8. **The indirect-via-X rule, pinned down:**
   * X ranges over `UNMATCHED_AREAS` only, not the non-core Insula or Piriform areas.
   * For "possibly indirect", the leg that can be tested must still be ≥ 10⁻⁴.
   * If several X qualify, all are listed.
9. **Partial coverage** applies to Hippocampus only, the one partly covered core region. The mapping cap limits the direction level as well as the existence level.

**Counts now (71 Markov areas matched to core regions):** 24 A, 32 B, 15 C. 4 areas go to non-core regions and 16 are unmatched. The tests pass (7).

**For the user, as information (reviewer item 10):** because most cortical rows are B (sources cited but claims not read), most Markov-supported cortico-cortical connections will score at most B. Reading the cited texts would raise rows to A, but only before scoring.

**Third check by the reviewer: commit.** One minor fix was applied in the same commit: sources that use the Jones thalamic names (VLa, VLp) get mapping confidence B, because that convention was not read in a source. The Ilinsky and Olszewski names keep A.

## Stage 3 — matching table locked (2026-12-21)

* **Lock commit:** `d1bf38ca74076112058e4d600ff7705168818270`, pushed to `atlas-stage-3-validation` at 2026-12-21 23:56:13 +0200, before any connection data was downloaded.
* `brain/area_map.py`: git blob `4a723e4ead99c18932f83ad93b97f72306e303fa`, sha256 `d2a1dbff9a6d5b7319956e17f9231b322a3618f614d2f9e4b6fdefa23529db49`.
* **Date correction:** the user decision, the amendment and the revision sections were wrongly dated 2026-12-22. All of it happened on 2026-12-21, and the HANDOFF dates are now corrected. The same wrong date appears in comments in the locked `brain/area_map.py` (the module docstring and the SENSITIVITY_SET and DEFINITIONAL_EDGES comments). It is left unchanged so that the locked file stays identical; read it as 2026-12-21.

## Stage 3 — connection data downloaded (2026-12-22, after the lock)

* **core-nets.org (first route):** the site now shows only a login/registration page, so the dataset is behind an account. Registering needs the user's personal details, so it was not done.
* **Fallback route: the Markov 2014 supplementary material from Europe PMC.**
  - URL: https://www.ebi.ac.uk/europepmc/webservices/rest/PMC3862262/supplementaryFiles. The first attempt timed out partway through and was discarded.
  - Completed download: 2026-12-22 00:09:12 EET, 44,506,465 bytes. That is about 13 minutes after the lock push (2026-12-21 23:56:13 +0200).
  - Stored at `brain_sim/_runs/stage3/markov/supp_PMC3862262.zip` (gitignored), sha256 `087c5204344cf557fe143e258600044f2dde97312821d2f02c763be56c70b4fe`.
  - It contains one data file, `supp_bhs270_bhs270supp_data.pdf` (156 pages), sha256 `821c3bb3771785bc1525ae58e7abdf5a26a24c80bd82c9e351d537ea4265377f`.
* **The data source is Table S6 of the supplement,** "FLNe values and Bibliographic analysis" (pp. 17–61): "values (FLNe …) for all pathways are reported in Table S6" (p. 3). This is the published FLNe itself, so nothing has to be recomputed from counts. Pre-registration addition 3(a) named the "Supplementary Table 3 counts" as the fallback. The supplement's own table headings (S1 new projections and references, S2 cases, S3 probability of weak projections, S4 bidirectionality, S5 dominating sets, S6 FLNe and bibliography, S7 injection coordinates) include no neuron-count table, so the counts table the main text calls "Supplementary Table 3" was not identified. **Route used:** the published FLNe from Table S6 (user decision 2026-12-22), in place of both pre-registered routes (core-nets now requires a login; counts are not needed). Whether Table S6 gives values per injection or averaged is checked when it is first read, and rule 3(b) applies either way.
* **Read so far:** only Table S2 (p. 10, cases and injection sites). No FLNe value has been read.
* **Injected targets (Table S2):** 39 injections in 28 monkeys (plus M132 for the atlas), covering 29 areas:
  - V1 ×5, V2 ×3, V4 ×2, 10 ×4;
  - one injection each in TEO, 9/46d, F5, 8m, 7A, DP, 2, 5, 7B, STPr, STPi, STPc, PBr, TEpd, 24c, F1, F2, F7, ProM, 8l, 9/46v, 46d, 8B, MT and 7m.

**Testable count (reviewer issue 13), computed from the locked table and the injected list only, before any FLNe.**
* There are 24 core cortex-to-cortex connections (with Hippocampus = SUBICULUM): 20 same-side and 4 crossed. The crossed ones (PFC↔PFC, Parietal↔Parietal, SMA↔SMA, Temporal↔Temporal) cannot be tested by Markov.
* **12 connections are testable, 11 of them with at least 3 pairs.** Testable pairs, primary version / sensitivity version:
  - Temporal_Assoc→PFC 98/32
  - Parietal_Assoc→PFC 70/32
  - Cingulate→PFC 63/36
  - PFC→Premotor_Ctx 40/24
  - Aud_Cortex→Temporal_Assoc 15/6
  - S1→Temporal_Assoc 15/6
  - PFC→M1 10/6
  - Premotor_Ctx→M1 5/5
  - V1→Temporal_Assoc 5/2
  - V1→Parietal_Assoc 4/2
  - Broca→M1 3/3
  - SMA→M1 2/2 (fewer than 3 pairs)
* **Not testable, because no target area was injected:**
  - Aud_Cortex→Wernicke, Wernicke→Broca (Tpt, PBc, 44 and 45 not injected);
  - PFC→OFC, PFC→SMA (OFC areas, F3 and F6 not injected);
  - Temporal_Assoc→Entorhinal_Ctx;
  - Cingulate→Hippocampus, Entorhinal_Ctx→Hippocampus, Hippocampus→Entorhinal_Ctx (Hippocampus also falls under partial coverage).
* No connection becomes untested in the sensitivity version.
* The other 90 of the 114 core connections involve subcortical regions and are scored from the other sources.

**Next:** scoring (work item 2). It starts by reading Table S6.

## Stage 3 — user decision and amendment before reading Table S6 (2026-12-22)

**User decision:**
* Score the 12 testable connections from Table S6; core-nets is not needed.
* Before opening Table S6: (1) add the base-rate amendment below; (2) state how the 114 connections relate to the 225 core edges; (3) the reviewer approves, then commit and push.
* After extraction and before scoring: validate the PDF parsing, and stop if any check fails.
* Then score, including the double scoring, and send the raw results to the reviewer. Strong pathways missing from the atlas go to the proposals only.
* Propose a source plan for the 90 subcortical connections (basal ganglia, dopamine and cerebellum first). They are not graded before the user approves the plan.

**114 connections and 225 core edges.** The core has 92 nodes and 225 directed edges.
* Merging each `_L`/`_R` pair of edges into one connection gives 114:
  - 81 same-side connections = 162 edges (2 each);
  - 10 crossed connections = 20 edges (2 each);
  - 23 connections involving a midline node = 43 edges: 20 with 2 edges (bilateral ↔ midline) and 3 with 1 edge (midline → midline: PAG→RF, Raphe→RF, VTA→RF).
* A connection's score applies to all of its edges. The `_L`/`_R` copies never differ in sign or transmitter.

**Amendment (descriptive only; dated 2026-12-22, written before Table S6 is opened).** It adds a base rate:
* **Population.** Every ordered pair of core cortical regions (rows of `CORTICAL_AREA_MAP`, Hippocampus included) with:
  - no same-side edge in the atlas;
  - at least 1 testable pair under the locked rules (ipsilateral, injected target area, intrinsic same-area pairs dropped);
  - source ≠ target. Within-region pairs are excluded, because the model has no edges inside a region.

  Computed from the locked table and the injected list: **100 such pairs, 79 of them with at least 3 testable pairs.**
* **Same rules as the 12 atlas connections.** The outcome uses the pre-registered presence rule: supported if any testable pair has FLNe > 0; contradicted if there are at least 3 testable pairs, all zero; "absent, fewer than 3 pairs" otherwise. The same metrics are reported:
  - the fraction connected at FLNe > 0 and at ≥ 10⁻⁴;
  - the strongest FLNe;
  - the median FLNe over connected pairs and over all testable pairs;
  - the weak-only flag;
  - the same primary strength (rule 3(b) and clarification 6), in both versions of the double scoring.
* **Reported side by side:** the share supported, the FLNe distributions and the flag counts for the 12 atlas connections and for the 100 non-atlas pairs.
* **Descriptive only.** No grade, level, outcome or rule changes, and there is no statistical test.
* **Fixed now:** the report says plainly that "present" is weak evidence of a specific connection if the presence rule accepts **at least 80 % of the 79 non-atlas pairs with ≥ 3 testable pairs**. The share for all 100 is reported alongside. The 80 % is our own pre-set choice, not taken from Markov.
* **Pair counts (review issue 2).** "Any pair > 0" passes more easily the more pairs a connection has, so:
  - the distribution of testable-pair counts is reported for both groups;
  - the comparison is also given per area pair: the fraction connected at > 0 and at ≥ 10⁻⁴, and the median FLNe over all testable pairs.
* **Information only (review issue 4):**
  - the 100 pairs are split into those whose reverse direction is an atlas connection and those with no atlas connection either way;
  - the number that become untested in the sensitivity version is reported.
* The non-atlas pairs also feed the existing reverse check (add candidates under addition 1 and the double scoring). That rule is unchanged.


**Reviewer: commit**, with three wording fixes applied before Table S6 is opened: the 80 % denominator, the pair-count reporting, and the naming of the route used.

## Stage 3 — Table S6 extraction and validation (2026-12-22)

* **Parser:** `brain_sim/scripts/stage3_parse_s6.py`. It reads pp. 17–61 with pypdf, one row per injection × source area, into `brain_sim/_runs/stage3/markov/s6_rows.json` (gitignored).
* **Two parser fixes, made during validation:**
  - one neuron count is written with a decimal comma ("40660,5", case 30);
  - case 25's monkey ("NICO", the rhesus case) has no LH/RH suffix.

  The first full parse missed case 25, which failed the target and pathway checks (28 targets, 1,562 pathways). That was a parsing error, not a data problem, and it was fixed before any scoring.
* **Validation, all passed on the final parse (1,989 rows):**
  - 39 injections and **29 target areas**, matching Table S2;
  - **91 area names**, all in the locked table once the name-only aliases are applied (8l, ENTO, PERI, PIRI, POLE, SUB);
  - **1,615 distinct pathways**, exactly the paper's number;
  - **FLNe sums to 1** for every injection (range 0.9993–1.0015), and every FLNe equals the area's neuron count divided by the injection total, to within 5 × 10⁻⁴. This is the paper's definition.
* Table S6 gives values per injection, so rule 3(b) applies: connected = labelled in at least 1 injection of the target; strength = mean over injections, absent counted as 0.

## Stage 3 — Markov scoring of the cortico-cortical connections (2026-12-22; automated, not yet reviewed)

* **Script:** `brain_sim/scripts/stage3_markov_score.py`. Raw output: `brain_sim/_runs/stage3/score_markov.json` (gitignored).
* **One implementation error, fixed before this record:** the first run kept "contradicted" when an "indirect via X" label applied. Amendment 7b says the label replaces the outcome, and the script now does that. The pre-label outcome is kept as `direct_outcome`.

**The 12 testable atlas connections (primary version; sensitivity version in brackets).**

| connection | testable pairs | outcome | frac ≥ 10⁻⁴ | strongest FLNe (pair) | level | mapping-sensitive |
|---|---|---|---|---|---|---|
| Premotor_Ctx → M1 | 5 | supported | 1.00 | 0.40 (F2→F1) | A | no |
| SMA → M1 | 2 | supported | 1.00 | 0.23 (F3→F1) | A | no |
| PFC → Premotor_Ctx | 40 [24] | supported | 0.53 | 0.12 (9→F7) | A | no |
| Cingulate → PFC | 63 [36] | supported | 0.81 | 0.094 (24c→8B) | B | no |
| Aud_Cortex → Temporal_Assoc | 15 [6] | supported | 0.60 | 0.073 (LB→STPi) | B | **yes**: weak-only without the STS areas (strongest 3.9 × 10⁻⁵) |
| Temporal_Assoc → PFC | 98 [32] | supported | 0.52 | 0.035 (STPr→10) | B | no |
| Parietal_Assoc → PFC | 70 [32] | supported | 0.47 | 0.035 (7m→9/46d) | B | no |
| Broca → M1 | 3 | supported | 0.33 | 4.0 × 10⁻⁴ (44→F1) | B (human-specific cap) | no |
| PFC → M1 | 10 [6] | supported | 0.10 | 3.6 × 10⁻⁴ (8B→F1) | A | **yes**: weak-only without area 8 (4.5 × 10⁻⁵) |
| S1 → Temporal_Assoc | 15 [6] | supported | 0.07 | 1.2 × 10⁻⁴ (3→TEO) | B | no |
| V1 → Parietal_Assoc | 4 [2] | supported, **weak-only** | 0.00 | 2.7 × 10⁻⁵ (V1→7m) | B | **yes**: indirect labels change |
| V1 → Temporal_Assoc | 5 [2] | **indirect via X** (direct: contradicted, 5 pairs all zero) | 0.00 | 0 | C | **yes**: contradicted → absent with < 3 pairs |

* "Indirect via X" for V1 → Temporal_Assoc: both legs reach ≥ 10⁻⁴ for X = V2, V4 and MT. More X qualify as "possibly indirect" (one leg untested).
* V1 → Parietal_Assoc carries the same labels (indirect via V2, V4, MT).
* No change in the sensitivity version is "became untested".
* No connection here is definitional, and there is no conflict (Markov is the only source so far). Sign is not given by tracer data and is not scored here.
* The 12 others are not testable: 4 crossed, and 8 whose target area was never injected.

**Base rate (descriptive amendment).** Same rules on the 100 testable non-atlas pairs.

| group | share supported | testable pairs (median) | frac > 0 (median) | frac ≥ 10⁻⁴ (median) | strongest FLNe (median) | median FLNe over all pairs (median) | weak-only |
|---|---|---|---|---|---|---|---|
| atlas, 12 | 11/12 = 92 % | 12 | 0.74 | 0.50 | 0.035 | 1.0 × 10⁻⁴ | 1 |
| non-atlas, all 100 | 78/100 = 78 % | 7 | 0.52 | 0.33 | 0.0018 | 2.2 × 10⁻⁵ | 9 |
| non-atlas, ≥ 3 pairs (79) | **72/79 = 91 %** | 10 | 0.58 | 0.40 | 0.0052 | 3.8 × 10⁻⁵ | 9 |

* **The pre-set statement applies: 91 % of the 79 non-atlas pairs with ≥ 3 testable pairs pass the presence rule (threshold 80 %), so "present" is weak evidence of a specific connection.**
* Per pair, the atlas connections are somewhat denser and stronger than the non-atlas pairs. But the distributions overlap widely (non-atlas strongest FLNe: interquartile range 2.4 × 10⁻⁴ to 0.066).
* **No non-atlas pair ends up contradicted.** Before the 7b label, 6 were contradicted and 11 absent with < 3 pairs. Every one of them gets an "indirect via X" or "possibly indirect via X" label, so in this dense network, the indirect rule as written absorbs every absence.
* 5 are not tested (the Hippocampus partial-coverage rule).
* Split by reverse direction: of the 13 pairs whose reverse is an atlas connection, 12 are supported. Of the 87 with no atlas connection in either direction, 66 are supported.
* Sensitivity version: 10 non-atlas pairs change outcome and 1 becomes untested.

**Reverse check (proposals only, nothing added).**
* The add rule (≥ 3 pairs, strongest ≥ 10⁻⁴, fraction ≥ 0.5 at ≥ 10⁻⁴) gives **32 add candidates** in the primary version and 28 without the sensitivity areas. **8 are one-sided, so mapping-sensitive.**
* 25 candidates are strong (strongest ≥ 10⁻², Markov's "strong" class). The ten strongest:
  - SMA→Premotor_Ctx 0.34 (F3→F2)
  - M1→Parietal_Assoc 0.34 (F1→5; mapping-sensitive)
  - OFC→PFC 0.21 (14→10)
  - S1→Premotor_Ctx 0.20 (2→F5)
  - Wernicke→Parietal_Assoc 0.16 (TPt→7A)
  - M1→Premotor_Ctx 0.16 (F1→F2)
  - Premotor_Ctx→PFC 0.15 (F7→8B)
  - Premotor_Ctx→S1 0.14 (F5→2)
  - Cingulate→Premotor_Ctx 0.14 (24d→F2)
  - OFC→Premotor_Ctx 0.13 (12→ProM)
* Each candidate would need its own decision, and its effect on core membership and the fingerprints reported (addition 11).

**File hashes (sha256):**
* `s6_rows.json`: `3ccafd433941401dae83aea29adea83176d85177789a0a9202d7c9d57e28ca5b`
* `score_markov.json`: `dc5967c20681d236a5bc66f0dbd5f1692137d367275034adb23ad0fd12cfbd17`

## Stage 3 — Markov scoring: reviewed reading (2026-12-22)

**Reviewer: revise**, with fixes to the record only. Every spot-checked number matches the raw JSON, the script follows the pre-registered rules, and no escalation trigger fired. Corrections and additions to the section above:

1. **Add candidates: 34, not 32.** 32 pairs are candidates in the primary version and 2 more only without the sensitivity areas: **S1→Parietal_Assoc** (primary fraction 0.42 at ≥ 10⁻⁴) and **Aud_Cortex→Parietal_Assoc** (0.42). Mapping-sensitive candidates (8), all to the user:
   * primary only: M1→Parietal_Assoc, PFC→Temporal_Assoc, OFC→Temporal_Assoc, Broca→Parietal_Assoc, Entorhinal_Ctx→Parietal_Assoc, Entorhinal_Ctx→Temporal_Assoc;
   * sensitivity version only: S1→Parietal_Assoc, Aud_Cortex→Parietal_Assoc.
2. **Validation can now be rerun.** `brain_sim/scripts/stage3_validate_s6.py` runs the four user checks and a loose missed-row check: every line on pp. 17–61 that starts with a known case number and a monkey label must have been parsed. All five pass. Saved output: `brain_sim/_runs/stage3/validate_s6.txt`, sha256 `6b1bf692bfcc4702240438bfdfa3788f8987f991fff5598f0ef6dc0483d6de7e`. The unused alias "Core" in the scoring script is harmless; the file spells it CORE.
3. **Base rate, restated under the amendment's own outcome definition (presence rule only):**
   * the 100 non-atlas pairs: 78 supported, 6 contradicted, 11 absent with < 3 pairs, 5 not tested (Hippocampus partial coverage);
   * the 79 with ≥ 3 pairs: 72 supported, 6 contradicted, 1 not tested. Excluding that untested pair, 72/78 = 92 %. The conclusion is unchanged: **"present" is weak evidence.**
   * Second line, the 7b label. Of the 17 absences:
     - **only 4 get the two-leg label "indirect via X"**, with both legs measured;
     - **13 get only "possibly indirect (leg untested)"**.
   * The "possibly" variant is close to empty. 11 of the 16 unmatched areas were never injected, so for those X only the X → target leg is ever looked at, and almost any target has such an input. Examples:
     - OFC→V1: 0 of 6 pairs labelled across 5 injections, yet "possibly indirect via V3/MST/…";
     - OFC→M1: "possibly indirect via MST" (MST→F1 = 1.9 × 10⁻⁴);
     - S1→V1: likewise.
   * **In Markov's data the "possibly" label cannot tell an absence from routing. Only the two-leg label carries information.** The rule is working as written (amendment 7b, revision item 8); this is a reported finding, not an escalation. Tightening it would change a pre-registered rule and would need the user's decision.
4. **What the level column means:**
   * V1→Temporal_Assoc's "C" is the confidence of the absence evidence: the lowest-confidence tested pair, V1→STP areas, which are C. Treating "indirect" like "contradicted" for the cap is the script's own reading; rule 7a names only supported and contradicted.
   * PFC→M1's "A" rests on a single A-area pair, 9→F1, with FLNe 4.5 × 10⁻⁵, below Markov's stated reliability floor of 6 × 10⁻⁵. The strength shown (3.6 × 10⁻⁴) comes from 8B→F1, a C area. Without area 8 the connection is weak-only.
   * Aud_Cortex→Temporal_Assoc: its B comes from the TE pairs (all ≤ 3.9 × 10⁻⁵), while its strength comes from the STS areas (C).
   * The rules allow all of this (flags don't change levels). But **"A" here does not mean "strong and well-matched".**
5. **What triggered each atlas sensitivity flag:**
   * Aud_Cortex→Temporal_Assoc and PFC→M1: the weak-only flag turns on.
   * V1→Parietal_Assoc: only its "possibly indirect" list shrinks (FST and SII drop). The two-leg labels (V2, V4, MT) are identical in both versions.
   * V1→Temporal_Assoc: the final outcome is "indirect via X" in both versions. The flag comes from the X list and the direct outcome (contradicted → absent with < 3 pairs).
6. **Small corrections:** the atlas median testable-pair count is 12.5, not 12.

## Stage 3 — user decision on cortical results and subcortical plan (2026-12-22)

* **Cortical results accepted. No rule is tightened.** Every report shows strength next to grade, and PFC→M1 is marked **"A, weak"**. V1→Temporal_Assoc stays for now, labelled indirect.
* **The 34 add candidates are held** for one decision at stage closure, sorted by FLNe, with the mapping-sensitive ones marked.
* **The subcortical plan is approved for batches 1–3, with amendments.** Plan and amendments: `brain_sim/STAGE3_SUBCORTICAL_PLAN.md`, committed and pushed before any grading.
* **Batches 1–3 run in sequence.** The reviewer checks each, and work stops only if it escalates. Then one short report follows. Batch 4 waits for approval.
* **Grading record:** `brain/provenance.py`, one record per connection with fields for source(s), species, method, what was read, existence/direction level, sign level, strength where available, flags and outcome.

## Stage 3: subcortical batch 1 (dopamine), graded and reviewed (2026-12-22)

Records are in `brain/provenance.py` (PROVENANCE, MISSING_PATHWAYS["batch1"]). The evidence is PubMed abstracts,
quoted or paraphrased in `_S`. The reviewer asked for revisions in round 1 (8 issues, all fixed) and accepted in round 2.

| connection | outcome | existence | sign level (Dale sign vs atlas) | strength | flags |
|---|---|---|---|---|---|
| Amygdala->VTA | supported | B (tier mapping) | C (-1 vs atlas +1) | none | re-sign proposal, single source |
| Habenula->VTA | indirect via RMTg | not tested (route A) | B (+1 vs atlas -1) | none | doubtful route; 3 options at closure |
| Putamen->SNc | supported | B | B | none | doubtful (target compartment) |
| SNc->Caudate | supported | A | B | none | |
| SNc->Putamen | supported | A | B | none | |
| STN->SNc | supported | A | A | none | weak (mostly SNr) |
| VTA->Nuc_Accumbens | supported | B (tier mapping) | B | none | |
| VTA->PFC | supported | A (area 46 only) | A | none | minor, single source |
| VTA->RF | supported | C (rodent only) | U | none | mapping judgement, single source |

Rule applied from here on: rodent tracer evidence is B when primate data also exist. The C cap of
amendment 3 applies only to the rodent-only fallback.

Missing pathways (proposals only). Level-A add candidates: Nuc_Accumbens->SNc and Nuc_Accumbens->SNr
(Lynd-Balta 1994a). Listings: Caudate->SNr B (the atlas striatonigral direct pathway comes only from Putamen),
Caudate->SNc B, VTA->M1 "A, minor", VTA->Cingulate B, SNc->PFC C. VTA->OFC was dropped because area 12 is not
described separately.

## Stage 3: subcortical batch 2 (basal ganglia), graded and reviewed (2026-12-22)

Records are in `brain/provenance.py`. The reviewer asked for revisions in round 1 (7 issues, all fixed) and accepted in round 2.
Strength is "none (no quantitative measure)" for every record in this batch.

| connection | outcome | existence | sign level | flags |
|---|---|---|---|---|
| Amygdala->Nuc_Accumbens | supported | A | C | |
| Caudate->GPe | supported | B (segments/origin not separated) | B | |
| Caudate->GPi | supported | A | B | |
| GPe->SNr | supported | A | B | single source |
| GPe->STN | supported | A | A | |
| GPi->Thal_VA | supported | A | B | definitional |
| Hippocampus->Nuc_Accumbens | supported | A | C | single source |
| M1->Caudate | supported | A | C | doubtful, weak ("very few"), single source |
| M1->Putamen | supported | A | C | |
| M1->STN | supported | A | C | single source |
| Nuc_Accumbens->GPi | supported | A | B | minor |
| Nuc_Accumbens->Habenula | U (no source) | U | B (-1 vs atlas +1) | doubtful; remove/route; re-sign if kept |
| Putamen->GPe | supported | B | B | |
| Putamen->GPi | supported | A | B | |
| Putamen->SNr | supported | B | B | |
| Raphe->Caudate | supported | A | B | single source |
| Raphe->Putamen | supported | A | B | single source |
| SNr->Thal_VA | supported | B (SN not named as SNr) | C | definitional |
| STN->GPi | supported | A | A | |
| STN->SNr | supported | A | A | minor |
| Thal_VA->M1 | supported | A | C* | |
| Thal_VA->SMA | supported | A | C* | |
| Thal_VA->Thal_VL, Thal_VL->Thal_VA | U | U | U | doubtful; remove (no source); promoted edges |

\* The thalamocortical sign was U when reviewed. It was raised to C after review (Bhagwandin 2024, VGLUT2
background) and is re-checked in the batch 3 review.

Answers to the user's questions:
- PFC->Caudate is missing from both the core and the full atlas. In Stage 1 the striatum's only neocortical input was
  M1->Caudate/Putamen. Its other inputs were Amygdala and Hippocampus->NAc, SNc and Raphe->Caudate/Putamen, and
  VTA->NAc (plus Olfactory_Tubercle->NAc in the full atlas).
- Of the named pathways:
  - Level-A add candidates: PFC->Caudate, OFC->Caudate, OFC->NAc, Premotor->Putamen, SMA->Putamen, STN->GPe and GPe->GPi.
  - SNr->Thal_MD is B.
  - GPi->Thal_MD: no primate source found.

Conflict for the user at closure: GPi->Thal_VL. Sakai 2002 reports pallidal foci in VLc (Olszewski, A) and
Sidibe 1997 reports GPi->rostral VLp (Jones, B). Both contradict the premise of the locked VA/VL split. The lock is
unchanged.

The other missing pathways (A unless noted) are in MISSING_PATHWAYS["batch2"]:
- GPi->Habenula, SMA->STN, GPe->Putamen, Amygdala->Putamen and NAc->GPe;
- GPe->Caudate B, Amygdala->ventral striatum B, Cingulate->NAc B and Cingulate->Caudate/Putamen B;
- Temporal_Assoc->Caudate/Putamen C.

Batch 3 (cerebellum) is in provenance.py as a draft under review.

## Stage 3: subcortical batch 3 (cerebellum), graded and reviewed (2026-12-22)

Records are in `brain/provenance.py`. The reviewer asked for revisions in round 1 (8 issues) and round 2 (3 small
fixes; it said no further round was needed once those were applied). All are applied. Strength is "none (no
quantitative measure)" for every record.

| connection | outcome | existence | sign level | flags |
|---|---|---|---|---|
| Cerebellar_Ctx_Motor->Dentate | supported | B (row cap) | C | single source |
| Cerebellar_Ctx_Sensory->Interposed_Fastigial | supported | B (row cap) | C | |
| 4 x Cerebellar cortex <-> Vermis | U | U | U | doubtful; remove (no source); promoted; builder type-3 fix; P1 |
| Dentate->Red_Nucleus (crossed) | supported | A | U | single source; side not stated |
| Dentate->TRN | U | U | U | doubtful; remove (no source) |
| Dentate->Thal_VL (crossed) | supported | A | B (preprint) | definitional; side stated |
| Inf_Olive->Cerebellar_Ctx_Motor (crossed) | supported | B (row cap) | U | side stated |
| Inf_Olive->Cerebellar_Ctx_Sensory (crossed) | supported | B (row cap) | U | side stated |
| Interposed_Fastigial->Red_Nucleus (crossed) | supported | A | U | interposed only; side not stated |
| M1->Inf_Olive | supported | C (cat fallback; alternative U) | C | single source |
| M1->Pontine_Nuclei | supported | A | C | side stated |
| M1->Red_Nucleus | supported | A | C | side stated |
| M1->Thal_VL | supported | A | C | side not stated |
| Pontine_Nuclei->Cerebellar_Ctx_Motor (crossed) | supported | B (row cap) | U | side via paraflocculus (judgement) |
| Red_Nucleus->Inf_Olive | supported | A | U | single source; side not stated |
| TRN->Dentate | U | U | U | doubtful; remove (no source) |
| TRN->Thal_VL | supported | C (background only) | B | mapping not specific |
| Thal_VL->M1 | supported | A | C | |

Rule reading for the user at closure: cat data are treated like the rodent-only fallback (only when no primate data
exist, capped at C). This applies to M1->Inf_Olive. The alternative reading would make it U.

Missing pathways (MISSING_PATHWAYS["batch3"]):
- Level-A add candidates: Interposed_Fastigial->Thal_VL, Interposed_Fastigial->Inf_Olive,
  Interposed_Fastigial->Pontine_Nuclei, SMA->Red_Nucleus and SMA->Pontine_Nuclei.
- Listings: Vermis->Interposed_Fastigial B, Inf_Olive->Vermis B, Cingulate->Red_Nucleus B, Parietal->Red_Nucleus B/C
  and PFC->Red_Nucleus C.
- Not add candidates because there is no atlas region: Dentate->NRTP and Dentate->CL.

Effect on the core: if the four doubtful vermis edges are removed and neither Vermis listing is added, Vermis
leaves the core (item 11).

## Stage 3: batches 1-3 summary (54 subcortical connections), 2026-12-22

- Existence: A 29, B 12, C 3, U 9, not tested 1 (Habenula->VTA, indirect via RMTg).
- Sign: A 5, B 18, C 16, U 15.
- Single source for existence: 14.
- No source at all: 8, all doubtful with remove proposals (Thal_VA<->Thal_VL, 4 vermis edges, Dentate->TRN,
  TRN->Dentate).
- Re-sign proposals: Amygdala->VTA, Habenula->VTA and Nuc_Accumbens->Habenula.
- Conflict: GPi->Thal_VL against the locked VA/VL split.
- Batch 4 (36 connections) waits for the user's approval.

## Correction to the Stage 1 conclusion (2026-12-22, from Stage 3; original text and results kept)

The Stage 1 closing record above stands as written. Stage 3 found that in the Stage 1 wiring, the striatum's only
neocortical input was M1->Caudate/Putamen (the hippocampal subiculum -> NAc edge was also present). Primate tracer studies show inputs from PFC, OFC, premotor cortex and SMA
(level A: Selemon & Goldman-Rakic 1985; Haber et al. 1995; Takada et al. 1998), and none of these are in the atlas.
So the finding that the striatum (and with it GPi, Thal_VA/VL and the dopamine system) did no measurable work may
reflect **missing wiring**, not only a missing mechanism. The ROADMAP carries the same dated correction.

Added to the Stage 4 plan (no runs yet): a control with the corrected wiring but no dopamine learning, compared with
the same wiring with dopamine learning. This isolates the effect of the mechanism, given the corrected wiring. It does
not isolate the effect of the wiring: that needs the original wiring without dopamine learning as well, and the Stage 1
baseline can play that role only if the tasks and training recipe match. (Wording corrected after review, 2026-12-22.)

## Stage 3: user decisions after batches 1-3 (2026-12-22)

- Batch 4 is approved under the same rules and amendments. Its missing-pathway check covers at least MD<->PFC,
  PFC->LC, and LC, raphe and nucleus basalis -> cortex and hippocampus.
- **Cat data (interpretation logged after grading):** labelled "cat only", capped at C, and used only when no primate
  data exist. Confirmed by the user on 2026-12-22, after batch 3 had been graded with this reading. It affects
  M1->Inf_Olive.
- After batch 4, one closure package goes to the user, checked by the reviewer first. It contains:
  - separate tables for removals, additions, sign changes and new nodes, each with evidence level, strength,
    recommendation and the effect on Stages 4-6;
  - additions split into "needed for a planned stage" and "optional";
  - a targeted transmitter search for every C or U sign;
  - a full-text check, where open access, for level-A edges that rest on one abstract.
  No atlas changes.

Answers to the user's questions:
1. **Per-batch counts:** the totals were right but the per-batch split in the report was my arithmetic error, not a
   misplaced edge. The correct split is:
   - basal ganglia (24): A 17, B 4, U 3;
   - cerebellum (21): A 8, B 5, C 2, U 6;
   - dopamine (9): A 4, B 3, C 1, not tested 1.
2. **Striatum->SNr:** Putamen->SNr is the only striatal edge to SNr in the atlas (B; nothing to SNr from Caudate or
   NAc). Caudate->SNr is below A for two reasons. Haber 2000 is a collation (B), and it says "central striatum",
   which overlaps with caudate but is not the same, and it does not name pars reticulata. Levesque 2005 reconstructs
   striatal axons that reach SNr but does not separate caudate from putamen in the abstract. A targeted primate
   search ("caudate AND (substantia nigra OR pars reticulata OR striatonigral) AND monkey AND anterograde") found
   nothing better. The Levesque full text might settle it; it is not in the Europe PMC open-access set.
   **Correction after review (2026-12-22):** that search was too narrow. A wider one found Hedreen & DeLong 1991
   (macaque, HRP and tritiated amino acids in the neostriatum): "Injections in caudate nucleus and in putamen both gave
   rise to substantial projections to pallidum and to substantia nigra", with dense terminal fields "occupying portions
   of pars compacta as well as pars reticularis". Parent et al. 1984 (squirrel monkey, retrograde) adds that
   striatonigral neurons "occur mostly in the caudate nucleus". So Caudate->SNr and Caudate->SNc are **A** (missing
   pathways, needed for Stage 4), and Putamen->SNr and Putamen->SNc rise from B to A. The Levesque 2005 full text
   could not be read (the PMC page served a bot check; PNAS refused the request).
3. **GPi->Thal_VL:** not a naming issue. Sakai 2002 and Sakai 1996 (Macaca fuscata, double anterograde) use
   Olszewski names. They put pallidal terminals in VApc and VLo (Thal_VA) and also in VLc (Thal_VL), with density
   falling from front to back, plus "occasional patches" in VPLo and X. The cerebellar territory likewise reaches
   forward into VLo and VApc. The two territories are graded, not cleanly split: each Olszewski nucleus gets both
   inputs in different proportions. The locked split still follows the dominant input; the overlap is minor.
   Implications for closure:
   - GPi->Thal_VL is a weak real input.
   - Dentate->Thal_VA would be a weak real input too, and is added to the missing list. (Updated after the batch 4
     review, 2026-12-22: listed as Interposed_Fastigial/Dentate->Thal_VA at B, because Sakai's injections did not
     separate the cerebellar nuclei.)
   - The definitional tags stay. A note says the split follows the dominant input, not an exclusive one.

## Stage 3: subcortical batch 4 (thalamic relays, MD, Papez, LC, basalis, raphe, PAG), graded (2026-12-22)

Records are in `brain/provenance.py`. The evidence is PubMed abstracts, plus the Schwarz 2015 full text (open access).
Strength is "none (no quantitative measure)" for every record. Cat data are labelled "cat only", capped at C, and used
only when no primate data were found (user decision of 2026-12-22, logged after batch 3 had been graded).

**Review 1: revise.** Fixes applied:
- row caps applied (Hippocampus->Septal_Nuclei B; PFC->Nuc_Basalis B; OFC/Amygdala->Nuc_Basalis listings B);
- PFC->Nuc_Basalis rests on Ghashghaei & Barbas 2001, a direct primate tracer study (lateral PFC 'do not issue feedback projections to the basal forebrain'), plus Mesulam 1984; `level_counts()` now counts contradicted edges apart;
- PFC->Amygdala lowered to C, with the same negative-statement treatment;
- Amygdala->LC: sign -1 at B under the batch 1 rule. Amygdala->PAG: mixed by source nucleus (sign None, B). Sign values are now numeric;
- thalamocortical signs are all C (no read source classifies nuclei as core);
- LC->Aud and Basalis->Aud lowered to C (origin inferred, background level);
- hippocampus checks via Amaral & Cowan 1980: LC, raphe, VTA, anterior thalamus, amygdala, RF/PAG -> hippocampus listed; Septal->Hippocampus now rests on it;
- Interposed_Fastigial/Dentate->Thal_VA relabelled B (nucleus not separated);
- Raphe->RF: rodent-only C (Vertes 1994). The Nuc_Basalis->RF rodent search found nothing, so it stays U;
- Caudate->SNr/SNc now A, and Putamen->SNr/SNc up to A (Hedreen & DeLong 1991). Answer 2 is corrected above;
- wording fixes to the Stage 1 correction ('neocortical') and the Stage 4 control; Erickson 2004 added to `_S`.

| connection | outcome | existence | sign level | flags |
|---|---|---|---|---|
| Amygdala->Locus_Coeruleus | supported | A | B | single primate source (existence); mouse rabies supports; re-sign proposal (+1 -> -1); LC input (ROADMAP) |
| Amygdala->PAG | supported | A | B | mixed by source nucleus; re-sign or split proposal |
| Habenula->Raphe | supported | C | B | rodent only; single source; re-sign or Dale-exception proposal (as Habenula->VTA) |
| Hippocampus->Mammillary_Bodies | supported | A | C | single source |
| Hippocampus->Septal_Nuclei | supported | B | C | single source |
| LGB->V1 | supported | A | C | single source (existence) |
| Locus_Coeruleus->Aud_Cortex | supported | C | B | origin inferred (DBH fibres, LC not traced) |
| Locus_Coeruleus->PFC | supported | A | B | single source |
| Locus_Coeruleus->RF | supported | A | B | single source (existence) |
| M1->TRN | supported | C | C | cat only; single source |
| MGB->Aud_Cortex | supported | B | C | single source (existence) |
| Mammillary_Bodies->Thal_Ant | supported | A | U | single source |
| Nuc_Basalis->Aud_Cortex | supported | C | A | origin inferred for this area |
| Nuc_Basalis->PFC | supported | B | A |  |
| Nuc_Basalis->RF | U (no source) | U | U | doubtful; remove proposal (no source, not a contradiction) |
| OFC->Amygdala | supported | A | C |  |
| PAG->RF | supported | A | U |  |
| PFC->Amygdala | supported | C | C | doubtful; lateral part negative (Ghashghaei 2002); mapping judgement; remove or doubtful candidate |
| PFC->Nuc_Basalis | contradicted | B | C | remove proposal (contradicted) |
| PFC->PAG | supported | A | C | single source |
| PFC->Raphe | supported | B | C |  |
| PFC->Thal_MD | supported | A | C | single source |
| RF->Thal_MD | supported | C | U | single source; mapping judgement (ventrolateral pontine vocalization area = RF) |
| Raphe->PFC | supported | A | B | single source; mixed (raphe has non-5-HT neurons) |
| Raphe->RF | supported | C | U | rodent only; single source |
| S1->TRN | supported | A | B | single source |
| S1->VPL | supported | A | C | single source |
| Septal_Nuclei->Hippocampus | supported | B | U |  |
| TRN->LGB | supported | A | B | single source (existence) |
| TRN->VPL | supported | C | B | cat only |
| Thal_Ant->Cingulate | supported | B | C | single source (existence) |
| Thal_MD->OFC | supported | A | C | single source (existence) |
| Thal_MD->PFC | supported | A | C | single source (existence) |
| V1->LGB | supported | A | C |  |
| V1->TRN | supported | A | C | single source |
| VPL->S1 | supported | A | C |  |

Batch 4 counts: {'A': 20, 'B': 6, 'C': 8, 'U': 1, 'not tested': 0, 'contradicted': 1}. All 90 subcortical connections: {'A': 51, 'B': 16, 'C': 11, 'U': 10, 'not tested': 1, 'contradicted': 1}.
Missing pathways: MISSING_PATHWAYS["batch4"].

Effect on earlier batches: Putamen->SNr (batch 2) and Putamen->SNc (batch 1) rose from B to A. Basal ganglia is now
A 18, B 3, U 3; dopamine is now A 5, B 2, C 1, not tested 1. The "doubtful (target compartment)" flag on Putamen->SNc
became "limited compartment". Earlier counts in this file are
kept as written.

## Stage 3: PFC->Nuc_Basalis regraded at the user's request (2026-12-22)

The user asked whether our PFC row contains only lateral areas. The locked row is 9, 9/46d, 9/46v, 46d, 46v and 10
(A), plus area 8 (C). Areas 9 and 10 extend onto the medial wall, which Ghashghaei & Barbas 2001 count as medial PFC,
and the abstract does not say what rostral medial 9/10 send to the basal forebrain. So "contradicted" was too strong.
The edge is now **U (no supporting source; lateral part contradicted at B)** and is still a remove proposal.

- New counts over all 90: A 51, B 16, C 11, U 11, not tested 1, contradicted 0. Batch 4: A 20, B 6, C 8, U 2. The
  earlier count lines above are kept as written.
- At closure, the transmitter search raised six sign levels to B (M1->STN, M1->Thal_VL, both Purkinje edges,
  Amygdala->NAc, Amygdala->VTA) and three from U to C (Dentate->RN, Interposed->RN, Septal->Hippocampus, cholinergic
  part). Sign levels are now A 7, B 34, C 31, U 18. Queries: `brain_sim/stage3_search_queries/`.
- The closure package is `brain_sim/STAGE3_CLOSURE_PACKAGE.md`.

## Stage 3 — closure: atlas version 1 (2026-12-22, user decisions; applied overnight without the user)

**Version.** `brain/version.py`: `ATLAS_VERSION = 1`. Fingerprints, by the pre-registered rule:

| | v0 (Stages 0-2) | v1 |
|---|---|---|
| full atlas edges | 521, `641740a0…dbca1a` | 533, `63c451a14af31c76d9d31654ef56e4625a37337e9c8364dd6275afa8046629b2` |
| core edges | 225, `2e61cd5c…98b9` | 237, `7c08395aa532c31c2387109789669683298284b7e65022e70ae957d49d9ee2f7` |
| nodes | 271, `7303a74e…e591` | unchanged |

**Every checkpoint and result from Stages 0, 1 and 2 belongs to atlas version 0.** From now on, checkpoints carry
an `atlas` block (version, full, core and node fingerprints, and the fingerprint of the wiring actually used), and Stage 1
style runs carry it in their metadata. The committed `cns_complete_atlas.html` has a first-line stamp with the version and
fingerprints, and edge tooltips now show the Stage 3 evidence level.

**All changes are in one method, `CnsGraphBuilder.build_atlas_v1_corrections()`, run last in the build order.**

Added (16 connections, 32 directed edges; sources in `brain/provenance.py`):
- D1: PFC->Caudate, PFC->Putamen, OFC->Caudate, OFC->Nuc_Accumbens, Premotor_Ctx->Putamen, SMA->Putamen (+1, glutamate).
- D2: Caudate->SNr (-1), STN->GPe (+1), GPe->GPi (-1), SMA->STN (+1), Nuc_Accumbens->SNr (-1), Nuc_Accumbens->GPe (-1),
  and SNr->Thal_MD (-1). The check asked for first: no other basal ganglia–thalamus–PFC route exists (GPi and SNr reach
  only Thal_VA, which projects to M1 and SMA). So SNr->Thal_MD was added.
- D6 pairs: Inf_Olive->Vermis (+1), Vermis->Interposed_Fastigial (-1), OFC->Nuc_Basalis (+1).

Removed, recorded as **no source found, not disproved** (10 connections, 20 directed edges):
- Cerebellar_Ctx_Motor->Vermis, Cerebellar_Ctx_Sensory->Vermis, Vermis->Cerebellar_Ctx_Motor, Vermis->Cerebellar_Ctx_Sensory;
- Thal_VA->Thal_VL, Thal_VL->Thal_VA;
- Dentate->TRN, TRN->Dentate;
- Nuc_Basalis->RF;
- PFC->Nuc_Basalis.

**Skipped, with reasons:**
- **GPi->Habenula was not added, and Nuc_Accumbens->Habenula (the 11th removal) was kept.** Conservative overnight
  call under the user's rule for an unclear sign. Corrected after review: the evidence is stronger than first stated.
  - Primate physiology: GPb/GPi stimulation excites LHb at short latency (Hong & Hikosaka 2013, macaque). By our scale
    that is sign level B, net excitatory. Caveat: electrical stimulation may also recruit passing fibres.
  - The transmitter has not been shown in primates. Hong & Hikosaka 2008 show the projection and its signals, not the
    transmitter.
  - In rodents, entopeduncular->LHb terminals co-release glutamate and GABA (Shabel et al. 2014, background).
  - Open for the user: is level-B physiology enough to add GPi->Habenula as +1 and remove NAc->Habenula, as D4
    planned? For comparison, tonight's SNr->Thal_MD has sign level C and Inf_Olive->Vermis U.
- D4: Habenula->VTA and Habenula->Raphe keep -1, recorded as **net-effect exceptions** (type 2: no RMTg population).
- D5: Amygdala->VTA and Amygdala->LC keep +1, recorded as **"sign disputed"**. Revisit before the Stage 4 pre-registration.
- D3: NAc->SNc and Caudate->SNc were not added (deferred to the Stage 4 pre-registration; the user leans towards an
  external reward signal, labelled as engineering).

**Checks:**
- **No core region lost all inputs or all outputs.** Only MGB_L/R have no input, as in v0 (input relays). Core
  membership is unchanged (92 regions). Vermis now has a biological input (Inf_Olive) and output (Interposed_Fastigial);
  Nuc_Basalis's input is OFC.
- **SNr->Thal_MD wording (exact claim):** there was no basal ganglia–thalamus–PFC route. A dopamine route
  NAc->Habenula->VTA->PFC exists, but it is not thalamic.
- **The 12 promoted edges are all gone.** v0's 12 sign-0 glutamate edges were the 8 vermis joins and the 4 Thal_VA<->VL
  edges, all removed. `_simulation_sign` now matches nothing; the rule stays in the code.
- **The builder's per-system audit** (`python -m brain`) now reports Thal_VL, TRN and Nuc_Basalis as orphans within their
  display groups. Those groups had been joined by the removed "bridge" edges, which were engineering fixes. The regions
  stay connected across groups. Symmetry, forbidden-edge and ghost-sink checks pass.
- **Path-matched shuffles regenerated for seeds 0-6:** 201 interior edges, 2010 swaps each.
  - All seven succeed.
  - Interior edges kept: 25, 19, 29, 26, 23, 31, 27.
  - Path metrics within the rule.
  - Saved to `brain_sim/_runs/stage3/pathmatched_v1_seeds0-6.json` (gitignored).
- **Finding for Stage 4:** with fixation input alone, at initialisation, the auditory change does not reach M1 in the
  seed 0, 4 and 5 shuffles.
  - Seed 0's shortest route runs Aud_Cortex -> TRN -(inhibitory)-> Thal_VL, and Thal_VL is silent at initialisation.
  - With a visual stimulus on, as in every task, the change reaches M1 in all seven seeds, at step 14-18. The atlas
    reaches it at 14.
  - The Stage 4 pre-registration must address it: a wiring difference on reaction-time tasks could partly be a
    latency effect.
- **Atlas v0 stays buildable** (fix after review round 1): `build_full_atlas(version=0)` and
  `build_sim_graph(version=0)` skip the v1 method. The graph carries `atlas_version`. `load_checkpoint` honours the
  checkpoint's version; checkpoints without an `atlas` block are v0. Tests check that v0 gives:
  - its stored fingerprints;
  - 521/225 edges and 12 promoted edges;
  - the 1890-swap / 25-kept shuffle.
  They also check that Stage 1 checkpoints still load.
- **Tests:** 165 pass (160 before review round 1). Three tests changed, each with the reason in the test:
  - the shuffle reproduction test now pins v1 (2010 swaps, 25 kept);
  - the promoted-edge test pins 12 (v0) and 0 (v1);
  - the readout latency test checks the atlas exactly, and the shuffle with a visual stimulus (pinned at the measured 18).
  - The new `brain_sim/tests/test_atlas_version.py` covers: version and fingerprints, every core connection has a
    record, removed edges absent, no region without input or output, and the HTML stamp.
- **Provenance:**
  - 16 records added for the new connections.
  - Removed records are kept, flagged.
  - The 24 cortico-cortical connections are recorded in `CORTICAL_PROVENANCE`, from the reviewed Markov scoring.
  - `DEFERRED` lists every deferred item with its target stage.

**Deferred, with target stage** (also in `brain/provenance.py` `DEFERRED`):
- **Stage 4 pre-registration:** D3; GPi->Habenula and the NAc->Habenula removal; the CM/PF node; and RMTg, only if D4
  moves to option (c).
- **Before the Stage 4 pre-registration:** D5.
- **Stage 5:** cerebellar additions; the CL and NRTP nodes.
- **Stage 6:** hippocampal additions.
- **Before Stage 7:**
  - the 34 cortical candidates;
  - SC and ZI;
  - the amygdala split;
  - diffuse modulatory projections, unless an earlier stage uses neuromodulation.

**New open decisions (ROADMAP):**
- a sequential-learning forgetting baseline, before Stage 6;
- when region-size proportions enter, before Stage 7.

**Stage 4 plan (user decision):**
- Four arms: original wiring (v0), corrected wiring (v1), v1 + dopamine learning, and path-matched shuffle of v1 +
  dopamine learning.
- 7 seeds.
- Pre-registered order: v1 with vs without dopamine first. If dopamine misses its bar, stop before the other two arms.


## Stage 4 — pre-registration (DRAFT, revision 2, 2026-12-22; branch `stage-4-dopamine` from master 0b6f9c5; nothing trained)

**Status:**
- Draft. The reviewer **escalated** it to the user. Its seed bar (5 of 7) relaxes ROADMAP's "every seed must pass".
- Revisions 1 and 2 apply the reviewer's other points (two review rounds). Revision 2 changes: multi-trial gradient windows,
  the training loss, shorter training sessions, the lesion rule, and the bar history.
- Items marked **[user]** need a decision before any training. Nothing here is fixed until the user approves it.

**Question.** Does a dopamine-gated three-factor rule in the basal ganglia do measurable work, on top of backprop,
on the corrected wiring (atlas v1)? ROADMAP Stage 4 defines success by two conditions; both must hold:
- dopamine improves uncued reversal;
- a basal ganglia lesion hurts choice, not memory.

**Arms** (user decision D7). 7 seeds each (0-6), fixed now; every seed is reported. Seed 7 is reserved for the
pilot and is never scored.

| arm | wiring | learning |
|---|---|---|
| A1 | original (atlas v0, `build_sim_graph(version=0)`) | backprop |
| A2 | corrected (atlas v1) | backprop |
| A3 | corrected (atlas v1) | backprop + dopamine rule |
| A4 | path-matched shuffle of v1, seeds 0-6 (`brain_sim/_runs/stage3/pathmatched_v1_seeds0-6.json`) | backprop + dopamine rule |

What each comparison isolates:
- A2 vs A3: the mechanism (the without-feature control).
- A1 vs A2: the wiring.
- A3 vs A4: whether the brain's wiring helps the mechanism (the shuffled-wiring control).

**Order and stop rule** (pre-registered, user decision):
1. A2 and A3 run first.
2. If A3 misses the dopamine bar, stop. A1 and A4 are not run.
3. If the dopamine bar passes but the lesion bar fails, Stage 4 **fails** (ROADMAP needs both). A1 and A4 still run,
   to report the wiring effects, and the result is recorded as "dopamine helps reversal; the basal ganglia are not
   shown to be the choice system".

**Inputs, the same for every arm (revision 1).**
- After each choice, every arm receives the trial's outcome (reward or no reward) as an input channel, for one step at
  feedback time.
- A2 is trained on the same multi-trial sessions, so it can learn to reverse from its own activity.
  - Recurrent networks trained this way can do so: "meta-reinforcement learning" (Wang et al. 2018, Nat Neurosci
    21:860; to verify before approval).
  - So A2 is a real competitor, not a network that cannot see the outcome.
- Neuroscience handles the same issue by giving animals feedback after every choice: juice, or its absence.

**The dopamine rule (proposal) [user].**
- **Where:** plasticity on the glutamatergic inputs to Caudate, Putamen and Nuc_Accumbens. In v1 that is 20 blocks of
  32×32 weights (10 per side), from PFC, OFC, Premotor, SMA, M1 and Hippocampus. Amygdala->NAc is not glutamate-typed
  in the atlas.
- **Rule:** each trial keeps its own trace and its own plastic weights. Per trial, `e ← λe + post·preᵀ` with
  λ = exp(−1/33), a trace of about 1 s at 30 ms/step. Then `ΔW = η·δ·e`, applied at feedback time.
  - Reward arrives within 33 steps of the choice in every task.
- **Training:** backprop does **not** pass through the plastic updates (they are treated as constants). This keeps
  memory bounded. Within a session, the plastic weights start each session at the backprop-learned weights.
- **Sign clamp:** excitatory weights stay ≥ 0 after the update. Type 1: a synapse does not change its transmitter
  (Dale's principle); same rule as every block.
- **Biological basis (type 1):**
  - Corticostriatal LTP needs dopamine (Reynolds, Hyland & Wickens 2001, Nature 413:67).
  - Dopamine is effective only within about 0.3-2 s after pre/post pairing, an eligibility trace (Yagishita et al.
    2014, Science 345:1616). Caveat: that was measured as spine enlargement in D1 neurons, not as LTP in general.
  - D1 and D2 neurons change in opposite directions (Shen et al. 2008, Science 321:848).
  - Dopamine neurons signal reward-prediction error (Schultz, Dayan & Montague 1997, Science 275:1593).
- **Simplification (type 2, method artifact):** one sign for all striatal output. There is no D1/D2 split; go/no-go
  exists only as GPi (direct) against GPe/STN (indirect) wiring.
- **D3, the source of δ [user].** The user leans to (i).
  - δ = r − V. V is a value readout from striatal activity, trained by backprop during training.
  - At test, V keeps learning online by its own delta rule, `ΔV_w = η_V·δ·striatal rates`. A frozen V would go stale
    after a reversal.
  - δ is delivered as an external scalar: **engineering (type 3)**. VTA/SNc node activity is not used.
  - (ii), δ computed in the circuit, is a later step. It would need NAc->SNc, Caudate->SNc and the GPi->Habenula
    decision.
- **Pilot:** η and η_V come from a short pilot on **seed 7 only** (excluded from scoring; needs user approval).
  - A2 has no rule parameter to tune. Its only test-phase parameter, the online-gradient learning rate in the
    reference arm below, gets the same pilot budget on seed 7.

**The test phase.**
- Backprop is off. Only the rule (A3/A4) and V's delta rule run.
- Type 3, engineering: this is the measurement design that separates learning by synaptic change from learning in
  activity. Neuroscience has the same separation: within-session reversal versus training over many sessions.

The same A3 checkpoint is tested three ways (no extra training):
- **(a) rule on;**
- **(b) rule off** (δ = 0);
- **(c) δ shuffled across trials:** the same amount of weight change, not tied to reward.

**Reference for "the gap to backprop alone" (ROADMAP).** A2 with online gradient steps at test, on the same 20
striatal-input blocks, with one update per trial. Reported descriptively, with no bar.

**Tasks.**
1. **The Stage 1 battery, unchanged.** It shows that memory is kept, so lesion effects can be read as choice against
   memory.
2. **Uncued probabilistic reversal**, named `prob_reversal` (the battery's cued task stays `reversal`).
   - Two stimuli; the better one is rewarded with p = 0.8, the other with p = 0.2.
   - The contingency reverses without a cue after 40 trials. A session has 4 blocks (3 reversals).
   - The state carries over between trials within a session; the network is reset between sessions.
   - Scoring: choice accuracy over trials 11-40 after each reversal.
   - Scored window: the 7 response steps, of which the last 3 are scored, as in the battery's response rule.
  - Test size: 64 sessions per seed (192 reversals, 5,760 scored trials). Trials within a session are correlated, so
    the binomial error (0.6 points) understates the noise. The error will be estimated from session-to-session spread
    in the Q-learner simulation, before the margin is fixed.
   - Neuroscience: probabilistic reversal with no cue at reversal is standard in monkeys (Costa et al. 2016, Neuron;
     to verify). Animals learn from outcomes within a session, without a reset between trials.
   - Correction: Clarke et al. 2011 (J Neurosci 31:4290) showed that caudate dopamine depletion impairs **deterministic**
     serial reversal in marmosets. It is cited for the dopamine-caudate link only.
3. **Action choice: restless two-armed bandit.** Reward probabilities drift as bounded random walks.
   - Scoring: the fraction of choices of the currently better arm, relative to chance (0.5) and to an ideal observer.
   - Neuroscience:
     - the restless-bandit design is Daw et al. 2006, Nature 441:876 (humans, four arms; ours uses two arms);
     - striatal action values were shown in a fixed-probability block bandit (Samejima et al. 2005, Science 310:1337).

**Baselines, computed before training (no network; allowed as a diagnostic).** On the exact `prob_reversal` and
bandit tasks:
- a Q-learner, with its learning rate and temperature fitted on separate sessions from those it is scored on;
- an ideal observer;
- chance.

The bars below are stated relative to these baselines.

**Bars (proposal, fixed before training) [user].**
- **Seed rule [user, escalated].** ROADMAP: "every seed must pass". The first draft proposed 5 of 7. Options:
  - (1) every seed, as ROADMAP says;
  - (2) 5 of 7, recorded as a user waiver of the rule.
  - The bars below are written for option (1). Under (2), each "all 7" becomes "≥ 5 of 7".
- **Dopamine bar (decides the stop rule).** All of the following, in all 7 seeds:
  - A3 rule-on beats A3 rule-off **and** A3 δ-shuffled by ≥ 5 points on `prob_reversal`;
  - A3 rule-on beats A2 (matched seed) by ≥ 5 points;
  - A3 rule-on reaches ≥ 50 % of the way from chance to the Q-learner's score.
  - The margins are provisional until the session-level error is computed from the Q-learner simulation.
  - **Bar history, so it is visible:**
    - first draft: +10 points over A2, and a mean ≥ 75 %, at 5 of 7 seeds;
    - revision 1 and 2: +5 points over rule-off, δ-shuffled and A2, and ≥ 50 % of the way from chance to the
      Q-learner, at all 7 seeds. If the Q-learner scores 75-80 %, the second condition means about 62-65 %.
    - The user chooses after seeing the Q-learner's number.
- **Lesion bar (A3).** Silencing Caudate+Putamen+NAc in the test phase:
  - cuts **both** `prob_reversal` and bandit accuracy by ≥ 50 % of their distance above chance (a relative drop avoids a
    ceiling problem when a score is near chance);
  - while Stage 1 battery memory (match accuracy, delays 4-30) drops by ≤ 5 points;
  - in all 7 seeds.
  - **and** A3's deficit exceeds A2's under the same lesion by ≥ 10 points on `prob_reversal`. If not, the lesion bar
    **fails**: the choice deficit belongs to the wiring, not to dopamine.
  - A dopamine lesion (δ = 0) is part (b) above.
- **Bandit:** no bar of its own beyond the lesion bar. It is reported relative to chance, the Q-learner and the ideal
  observer.
- **Learning speed (ROADMAP rule):** for every arm and task, report the steps until the network leaves the plateau
  and the steps to criterion (85 %, as in Stage 1).
- **Wiring comparisons** (A1 vs A2, A3 vs A4): effect and seed-level spread. Descriptive unless the user fixes a bar.

**Training recipe [user].**
- The Stage 1 battery at the reserve recipe: 24,000 steps, shaping over 8,000.
- Multi-trial sessions are a new regime:
  - sessions are mixed into a fraction of the batches;
  - backprop through time is cut off in **windows of 4 trials**, about 48 steps, moved one trial at a time. Each window
    includes the previous trials' feedback, so A2 can learn to store an outcome and use it at the next choice (as in
    Wang et al. 2018). Truncation is type 2, a method artifact. The recurrent state carries over across windows.
  - A full untruncated 800-step session costs 26 s and 4.8 GB per pass (timing check), so untruncated sessions do not
    fit seven parallel runs.
- **Trial and session lengths.** A `prob_reversal` or bandit trial is 12 steps: 2 fixation, 3 stimulus, 7 response,
  with feedback on the last response step.
  - **Test sessions:** 4 blocks × 40 trials = 160 trials (1,920 steps).
  - **Training sessions (proposal, for cost):** 2 blocks × 20 trials, with one reversal (480 steps). Cost scales
    linearly with steps (timing check), so a training session costs about 7.5 battery batches.
- **Training loss for session tasks [user].** Proposal: cross-entropy toward the currently better option on every
  trial. Type 3, engineering.
  - It gives every arm, A2 included, a teaching signal that animals do not get; animals learn from reward alone.
  - V is trained on the reward actually received (squared error), so δ stays reward-based.
  - Alternative: a reward-based loss (policy gradient) for all arms. It is closer to the animal case, but slower and
    noisier to train.
- **Session fraction and attempts [user].** Proposal: 10 % session batches; 1 attempt plus 1 reserve.
  - At 10 %, training costs about 1.65× the battery alone.
  - At 25 % with full-length 160-trial sessions it would be about 8×: weeks per arm.

**Open items to settle in this pre-registration:**
- **D5** (Amygdala->LC and Amygdala->VTA sign: kept +1, marked disputed). Proposal: keep +1 for Stage 4. LC is not
  measured, and under D3 (i) VTA activity does not carry δ. **This reasoning holds only if D3 stays at (i).**
- **GPi->Habenula:** add as +1 (sign level B from physiology) and remove NAc->Habenula? That would make atlas v2, with
  new fingerprints and shuffles. It matters only under D3 (ii).
- **CM/PF node:** not added; recorded as a known gap.
- **Latency finding (Stage 3 closure).**
  - At initialisation, with a visual stimulus on, an auditory change at absolute trial step 10 first reaches M1 at
    absolute step 14 in the atlas and at steps 14-18 in the seven shuffles. That is a delay of 4 and 4-8 steps.
  - Battery response windows are 7 unscored plus 7 scored steps, so a delay of up to 8 steps can eat into the scored
    window. Battery reversal rounds score only 2 steps, and `prob_reversal` scores the last 3 of its 7 response steps.
  - So before A3 vs A4 is read, the same latency measurement will be run on the trained A3 and A4 checkpoints (no
    training). If a seed's latency exceeds the unscored window, that is reported next to its score.
- **Precedents for the new design elements** (CLAUDE.md):
  - multi-trial sessions without a reset: within-session reversal in monkeys, as above;
  - the drifting bandit: Daw et al. 2006;
  - the test phase without backprop: the within-session versus across-session learning separation, as above.

## Stage 4 — timing check (2026-12-22, no training)

**What was run.**
- Forward + backward passes at batch 64. Gradients were discarded: no optimizer step, nothing saved.
- Per arm: 1 warm-up and 3 timed passes, so slightly more than "one step per arm".
- Plus one synthetic multi-trial session pass, and 7 concurrent processes to measure contention.
- The script is in the session scratchpad: `stage4_timing.py`.
- Machine: 16 cores (8 performance), 16 GB. Nothing else heavy was running (PyCharm idle).

| arm | core edges | s/step, 1 process, 2 threads | trace bookkeeping per 64-step batch (estimate) |
|---|---|---|---|
| A1 original v0 | 225 | 1.07 | (no rule) |
| A2 corrected v1 | 237 | 1.11 | (no rule) |
| A3 v1 + rule | 237 | 1.11 + rule | 0.05 s (about 4 %) |
| A4 shuffled v1 + rule | 237 | 1.08 + rule | 0.05 s |

- **Under contention:** 7 concurrent v1 processes at 2 threads each ran at **5.3 s/step each** (all seven: 5.28-5.33).
  That is 4.8× slower than a single process; the machine gives about 1.3 steps/s in total.
- **At 1 thread each**, 7 processes ran at **4.88 s/step** (4.83-4.91), 8 % faster. Use 1 thread per run.
- **Cost is linear in sequence length:** 16.0, 16.2 and 16.7 ms per time step at T = 64, 128 and 256 (1 process).
- **Mixed and all-max-delay batches** time the same, because the battery pads every batch to T = 64.
- **Multi-trial session**, one process: T = 400 took 10.5 s and T = 800 took 26.2 s per forward+backward pass, with
  4.8 GB peak memory. Untruncated sessions are not feasible for 7 parallel runs.

**Extrapolation** (revision 2, at 1 thread per run):
- **Battery only (lower bound):** 24,000 steps × 4.88 s ≈ 33 h for 7 seeds of one arm in parallel.
- **With the proposed sessions** (10 % of batches, each 2 × 20 trials ≈ 7.5 battery batches): ×1.65, so **about 54 h
  per arm**.
  - A2 + A3 **≈ 4.5 days**; all four arms **≈ 9 days**, plus a few percent for Adam, clipping and evaluations.
- **The alternative is not affordable:** 25 % of batches with full 160-trial sessions is about 8×, roughly 11 days per
  arm.
- **Not included:**
  - the per-trial plastic product inside the forward pass. The trace bookkeeping is about 4 %; the plastic product is
    unmeasured;
  - the pilot on seed 7;
  - test-phase evaluation (64 sessions × 1,920 steps, forward only, per seed and test condition).

**Reviewer, round 3 on revision 2 (2026-12-22): escalate.**
- The seed rule is the user's decision.
- The draft is not approvable as written. It was not revised further tonight (the two-round limit). Open points:
  1. **Gradient windows.** Windows "moved one trial at a time" overlap, which makes session cost about 4×. The ×1.65
     estimate holds only for **non-overlapping** 4-trial windows with the boundary just before a feedback step.
     Proposal: non-overlapping windows. Otherwise the estimate is about 3.9× the battery alone, about 5.4 days per arm.
  2. **Training and test sessions differ.**
     - Training sessions (one reversal, always at trial 20) differ from test sessions (three reversals every 40
       trials). A2 could learn the timing instead of learning from outcomes, which would flatter A3.
     - Proposal: randomise training block lengths (10-40 trials) and the number of reversals (1-3) within the
       480-step cap.
     - Report the first reversal and later reversals separately.
  3. **Trace length against trial length.**
     - The trace lasts about 33 steps, but a trial is 12 steps. So a δ also credits trials k−1 (weight 0.70) and k−2
       (weight 0.48).
     - Decide before the pilot, one of:
       - reset the trace after each δ (type 3);
       - a trace of about one trial, with the departure from Yagishita stated;
       - longer trials, at extra compute cost.
  4. **The choice step.** The choice that decides the outcome must be read before the feedback input.
- Still to clear before approval: the "to verify" citations (Wang 2018, Costa 2016).

## Stage 4 — atlas version 2 (2026-12-22, user decision item 7; branch `stage-4-dopamine`)

- **The change:** `build_atlas_v2_corrections` adds GPi->Habenula (+1, sign level B, transmitter recorded as Glutamate
  for the net effect, with a label) and removes Nuc_Accumbens->Habenula (level U, no source found).
  - Sources: Parent 1981, Hong & Hikosaka 2008 and 2013, and Shabel 2014 as background.
- **Fingerprints (v2):**
  - full `7ac67cc2c84e0df6a2e53b7d25874ce919e7f08be51d187105443e9a1f1c81ae` (533 edges);
  - core `49dbe6888e71191fecb10db106ebde658d4cb4656a3a34fbe591b5e80ee30696` (92 regions, 237 edges);
  - nodes unchanged.
- **Other versions still build.** v0 and v1 build by `version=`, and their fingerprints are checked by tests.
- **Checks:**
  - No core region lost all inputs or outputs (only MGB_L/R have no input, as before).
  - Habenula's input is now GPi.
  - 166 tests pass.
- **Path-matched shuffles regenerated, seeds 0-7** (seed 7 is the pilot seed, never scored):
  - `brain_sim/_runs/stage3/pathmatched_v2_seeds0-7.json`.
  - 2010 swaps each. Interior edges kept: 34, 29, 25, 28, 23, 28, 32, 23 (all ≤ 25 % of 201).
- **Latency at initialisation, without noise.**
  - With a visual stimulus on, the auditory change reaches M1 at step 14 in the atlas, and at 14-17 in seeds 0, 2, 3, 5,
    6 and 7.
  - In seeds 1 and 4 it does not arrive within 120 steps: every route passes inhibition onto units that are silent at
    initialisation.
  - With the training noise (0.05) on, it arrives at step 14-15 in every seed checked, so gradients flow. But the
    gradient to the auditory input in seed 1 is about 1,500× smaller than in the atlas.
  - Recorded as a known starting handicap of A4, to be reported per seed. The trained-checkpoint latency check stays in
    the plan.

## Stage 4 — pre-registration, revision 3 (2026-12-22; applies the user's decisions; supersedes revisions 1-2)

**User decisions applied:** every seed must pass; non-overlapping windows; random blocks in training and test; a
biological trace; D3 (i) through VTA/SNc; 2 attempts; GPi->Habenula (atlas v2). D5, CM/PF and the cortical candidates
stay deferred. Wang 2018 and Costa 2016 were read (abstract; Costa's methods in full text) before being cited.

**Hypothesis.** A dopamine-gated three-factor rule on corticostriatal synapses does measurable work on top of backprop.
It improves uncued probabilistic reversal, and a basal ganglia lesion then hurts choice but not memory.

**Arms.** 7 seeds each (0-6); seed 7 is for the pilot only.

| arm | wiring | learning |
|---|---|---|
| A1 | v0 | backprop |
| A2 | v2 | backprop |
| A3 | v2 | backprop + rule |
| A4 | path-matched shuffle of v2 | backprop + rule |

- **Order:** A2 and A3 first. If A3 misses the dopamine bar, stop before A1 and A4.
- **Attempts:** 2 (one run, one fix).

**Task: `prob_reversal`.** Two options, rewarded with p = 0.8 and 0.2.
- **Session:** 30 trials, with 0, 1 or 2 reversals (equally likely) at random trials, each block at least 8 trials.
  Training and test use the same distribution.
- **Trial:** 70 steps (2.1 s): fixation 10, cue and choice 15 (the choice is read on step 25, before any feedback),
  delay 20 (0.6 s), reward input 1 step, inter-trial interval 24.
- **State:** carries over within a session.
- **What the network sees:** only the reward input and the cues. It never sees which option is correct.
- **Neuroscience:**
  - Costa et al. 2016 (Neuron 92:505) used 80-trial blocks with one reversal at a random trial between 30 and 50; 80/20,
    70/30 and 60/40 schedules; juice at the end of the trial; and a 1.5 s inter-trial interval. Ventral striatum lesions
    impaired the stochastic version only.
  - Ours is shorter for cost (type 3).
- **Scoring:** choice accuracy from trial 4 after each reversal to the block's end. Sessions with no reversal are scored
  for stability.
- **Test size:** 512 sessions per seed and condition (forward only, about 1.5 min each).

**Baselines** (computed now, no network; Q-learner fitted on separate sessions):

| baseline | post-reversal accuracy |
|---|---|
| chance | 0.50 |
| Q-learner (α = 0.7, β = 8) | 0.76 |
| ideal observer (HMM) | 0.89 |

Session SD is 0.24 for the Q-learner. With 512 sessions, the SE of a seed's score is about 1.3 points, and the SE of a
paired difference about 1.8.

**The dopamine rule.**
- **Where:** the 20 glutamatergic striatal-input blocks.
- **Eligibility, set from biology** (Yagishita 2014, Science 345:1616): dopamine enlarged spines only when it arrived
  0.3-2 s after glutamatergic input. At 30 ms/step that is 10-67 steps.
  - A pairing at step t is eligible for a δ at step t + d only if 10 ≤ d ≤ 67. This simplifies the measured window to a
    flat one (type 1).
  - The choice-to-reward delay is 20 steps (0.6 s), inside the window.
  - The previous trial's choice is 90 steps before the current reward, outside the window. There is no artificial reset.
- **Update:** `ΔW = η·δ·e`, per trial in the batch. Excitatory weights stay ≥ 0 (Dale, type 1).
- **D3 (i), engineering (type 3).**
  - Expected value: `V = w_V · r_NAc + b_V`, a linear readout of both NAc populations' rates (64 units) at the choice
    step.
  - During training, `w_V` and `b_V` are learned by backprop on (r − V)².
  - Within every session (training and test) they also update online, `Δw_V = η_V·δ·r_NAc` (Rescorla-Wagner), starting
    from the trained values each session.
  - `δ = r − V` at the reward step.
  - δ is delivered by adding `g·δ` as input current to the VTA and SNc units for that step, **in every arm**. So inputs
    are identical, and the downstream dopamine projections carry it.
  - In A3/A4, the same δ also gates the plasticity.
- **Basis for the rule (type 1):** Reynolds 2001 (Nature 413:67); Shen 2008 (Science 321:848); Schultz 1997 (Science
  275:1593). The missing D1/D2 split is type 2.

**Training.**
- Battery steps as in the Stage 1 reserve recipe (24,000 steps). 10 % of batches are session batches of 16 sessions.
  That is 2,400 batches, 38,400 sessions, about 1.15 million trials and about 38,000 reversals.
  - For comparison, each battery task saw about 67,000 trials in Stage 1, where the cued reversal task was learned.
  - Whether this is enough is checked in the pilot: A2's session score must have stopped improving (< 2 points over the
    last 20 % of training).
- **Gradient windows:** backprop is cut in non-overlapping 4-trial windows (280 steps), with the boundary just before
  a feedback step (type 2).
- **Session loss (user's choice; the reviewer challenges it):** cross-entropy toward the currently correct option at
  the choice step, the same in every arm. The first trial after each reversal is excluded. Type 3: animals learn from
  reward only.

**Test conditions** (same checkpoint, no training):
- (a) rule on;
- (b) rule off (δ still delivered to VTA/SNc, but no plasticity);
- (c) δ shuffled across trials;
- (d) **scrambled feedback:** reward input and δ from a within-session permutation of outcomes. Post-reversal accuracy
  must **collapse** to ≤ 55 % in every arm and seed. Otherwise that seed's reversal score is invalid, because it does
  not come from feedback.
- Reference: A2 with online gradient steps on the same 20 blocks (descriptive).

**Bars** (fixed; **every seed must pass**; the full pass rate is reported):
- **Dopamine:** A3(a) beats A3(b), A3(c) and A2 by ≥ 5 points each (about 2.8 SE), and A3(a) ≥ 0.63, half-way from
  chance to the Q-learner.
- **Lesion:** in A3, silencing the striatum cuts post-reversal accuracy by ≥ 50 % of its distance above chance; the
  battery (match, delays 4-30) drops ≤ 5 points; and A3's deficit exceeds A2's by ≥ 10 points.
- **Validity:** condition (d) collapses.
- **Learning speed:** steps to leave the plateau and steps to criterion, reported for every arm.

**Pilot** (seed 7; starts only after approval).
- η ∈ {η₀/3, η₀, 3η₀}, preset values. η₀ is chosen before the pilot so that one reward changes a block by 1 % of its
  mean |W|. η_V and g are tied to η₀ by fixed factors.
- **Selection rule:** choose the highest post-reversal accuracy on 512 validation sessions, among the values that keep
  battery accuracy within 2 points of the trunk's. Values within 1 point count as a tie, and the smaller one is chosen.
  If no value qualifies, stop and report.
- **Time:** about 21-23 h, with the shared trunk.

**Outcome table:**

| result | conclusion |
|---|---|
| Dopamine bar passes and lesion bar passes | Dopamine does measurable work, and the basal ganglia act as a choice system. Run A1 and A4. |
| A2 and A3 both pass reversal (A3 not ≥ 5 points better) | The task is solved without the rule; the rule adds nothing measurable here. Recorded as a failure of the feature (ROADMAP), and A1/A4 are not run. |
| Both fail (A3 < 0.63, or condition (d) does not collapse) | The task or the training is not adequate; neither arm learns from feedback. Use the one fix attempt on the design, not on the bars. |
| Dopamine wins, but the striatum lesion has no effect beyond A2's | The rule helps, but the effect is not carried by the striatum as a choice system. Possibly the plasticity is redundant with routes around the basal ganglia. Stage 4 fails (ROADMAP needs both); A1/A4 are run descriptively. |

**Cost saving (evaluated, for the user's decision): a shared trunk.**
- Train the battery once per seed on v2 (16,000 battery-only steps). Then branch into A2 and A3, each with 8,000 steps
  at 30 % session batches. The same 2,400 session batches are kept.
- **Time:**
  - A2 + A3: 3.75 days without the 10 % overhead, against 4.7 days for separate runs.
  - All four arms (three trunks: v2, v0, shuffle): 8.4 days against 9.3.
  - **Saves about 22 h.**
- **Confounds:**
  1. The rule meets an already-trained network. This tests "dopamine added", not "trained with dopamine from the
     start".
  2. Sessions start only in phase 2, a two-phase curriculum. It is the same for every arm.
  3. A2 and A3 share phase-1 weights. This pairs them (lower variance) and does not bias either.
  4. Phase 2 may cause forgetting of the battery differently per arm. The battery is re-tested after phase 2, as the
     lesion bar requires.
  - Recommendation: adopt it.

**Time estimate** (measured: 7 parallel runs at 1 thread; battery step 4.88 s; a 16-session × 2,100-step batch 40 s;
plus about 10 % for Adam, clipping, evaluation and the per-trial plastic product, which is unmeasured):

| plan | A2 + A3 | all four arms |
|---|---|---|
| shared trunk | about 4.1 days | about 9.3 days |
| separate runs | about 5.1 days | about 10.2 days |

The pilot adds about 1 day.

## Stage 4 — reviewer round on revision 3 (2026-12-22): escalate; fixes applied in revision 4

The reviewer escalated four points to the user:
- The bandit and the dopamine-system lesion had been silently dropped. Revision 4 **restores** both, as ROADMAP
  requires; only the user can drop them.
- The lesion-bar margin conflicted with the dopamine bar.
- Phase 2 uses a 30 % session share under the shared trunk.
- A new finding from a diagnostic run after the review (no training, `brain_sim/_runs/stage4/vta_baseline.txt`):
  **VTA is silent**. Its mean rate is 0.0000 at v2 initialisation and also in the trained Stage 1 reserve network (v0).
  SNc is near silent (≤ 6 % of units active).
  - So negative δ cannot be represented without a change.
  - It also means the dopamine gain projections (`1 + tanh(W·r)`) were inert in Stages 0-1.

All other review points are applied in revision 4.

**Artefacts** (`brain_sim/_runs/stage4/`, gitignored):
- `qbase.py` and `baselines.txt`;
- `stage4_timing.py`, `bscale.py` and the timing outputs;
- `plastic_timing.py` and `plastic_timing_7par.txt`: the plastic product plus window bookkeeping adds 9.5 s per
  session batch under 7-way contention;
- `vta_baseline.txt`.

## Stage 4 — pre-registration, revision 4 (2026-12-22; for the user's approval; supersedes revision 3)

**Hypothesis.** A dopamine-gated three-factor rule on corticostriatal synapses does measurable work on top of backprop.
It improves uncued probabilistic reversal and action choice, and a basal ganglia lesion then hurts choice but not
memory.

**Arms**

| arm | wiring | learning |
|---|---|---|
| A1 | atlas v0 | backprop |
| A2 | atlas v2 | backprop |
| A3 | atlas v2 | backprop + rule |
| A4 | path-matched shuffle of v2 | backprop + rule |

- Seeds 0-6; seed 7 is for the pilot only.
- **Order:** A2 and A3 first. If A3 misses the dopamine bar, stop.
- **Attempts:** 2. Attempt 2 is triggered by any failed bar; its fix needs user approval and uses the same seeds 0-6.

**Tasks.** In both tasks the choice is an action: a saccade to the left or right target. The options are visual
cues whose sides vary at random. Reward is an input channel; there is no copy of the choice. The choice is held about
21 steps until reward. That works against A2; Wang et al. 2018 gave their network its previous action.
1. **`prob_reversal`.**
   - Rewards p = 0.8 / 0.2. A session has 30 trials with 0, 1 or 2 reversals at random trials (blocks of at least 8),
     in both training and test.
   - Trial: 70 steps (2.1 s): fixation 10, cue and choice 15 (the choice is read at step 25), delay 20 (0.6 s), reward
     1, inter-trial interval 24.
   - Score: accuracy from trial 4 after each reversal. First and later reversals are reported separately.
   - Precedent: Costa et al. 2016, Neuron 92:505, macaques. 80-trial blocks, one reversal at a random trial between 30
     and 50, and stochastic schedules (80/20, 70/30, 60/40). Ventral striatum lesions impaired those, but not the
     deterministic 100/0 version. Ours is shorter for cost (type 3).
2. **Restless bandit.** Same trial structure. Reward probabilities drift as bounded random walks.
   - Score: the fraction of choices of the better arm, relative to chance and an ideal observer.
   - Precedent: Daw et al. 2006, Nature 441:876 (humans, four arms); striatal action values in Samejima et al. 2005.

**Baselines** (computed, no network), post-reversal accuracy:
- chance 0.50;
- Q-learner 0.76 (fitted on separate sessions);
- ideal observer 0.89.
- Session SD is 0.24. With 512 test sessions, the SE of a seed's score is about 1.3 points.

**The rule.**
- **Where:** the 20 glutamatergic input blocks to Caudate, Putamen and NAc. In A4, the same definition applied to each
  shuffle.
- **Update:** per trial, `ΔW = η·δ·e`, active only in session batches. Excitatory weights stay ≥ 0 (Dale, type 1).
- **Eligibility, from Yagishita 2014** (Science 345:1616: spine enlargement in D1 neurons, with optogenetic dopamine,
  only 0.3-2 s after glutamate input):
  - A pairing is eligible if δ follows within 10-67 steps; the measured window is simplified to a flat one.
  - The choice-to-reward delay of 20 steps falls inside it; the previous choice, 90 steps back, does not.
  - The previous trial's post-feedback activity (d = 46-67) is eligible, which is faithful to the biology.
- **D3 (i), engineering (type 3):**
  - `V = w_V·r_NAc + b_V`, read from the NAc rates at the choice step.
  - Training: backprop on (r − V)². That gradient also shapes NAc, identically in every arm.
  - Within each session, `w_V` and `b_V` also update online by Rescorla-Wagner, in every arm.
  - `δ = r − V`, detached, enters as a uniform input current `g·δ` to the VTA and SNc units, in every arm.
  - g and η_V are preset before the pilot and do not depend on η.
- **[user, fix] Dopamine baseline.** VTA is silent (see the round note above), so add a tonic drive to the VTA and SNc
  units. Bursts and pauses then ride on tonic firing.
  - Type 1: dopamine neurons fire tonically and pause on reward omission (Schultz 1997, Science 275:1593).
  - Alternative: split δ into δ⁺ and δ⁻ channels (type 3).
  - This applies to every arm.

**Training.**
- Shared trunk (recommended): 16,000 battery-only steps per seed. Then each arm branches for 8,000 steps at **30 %
  session batches [user]**.
  - Session batches have 16 sessions and are split evenly between the two tasks.
  - That is 2,400 session batches (38,400 sessions, about 38,000 reversals) and 21,600 battery steps.
  - The learning-rate schedule and Adam state carry on across the branch point.
- Backprop is cut in non-overlapping 4-trial windows (type 2).
- **Session loss:** supervised on the currently correct option, the same in all arms, excluding the first trial after
  each reversal (type 3).
  - The reviewer's challenge: this loss is conservative. It favours A2, because A2 gets a better teacher than the rule
    ever sees. So a dopamine win is credible, but "both pass" does not show the rule is useless when learning comes
    from reward alone.
  - A reward-based loss would favour A3, and an A3 win under it would be anti-conservative.
  - Wang et al. 2018 (Nat Neurosci 21:860) trained with reward. That supports A2 as a real competitor, which is the
    reason "both pass" is a plausible outcome.

**Test conditions** (the same checkpoint, no training; 512 sessions each):
- (a) rule on;
- (b) rule off;
- (c) δ shuffled across trials;
- (d) scrambled feedback: post-reversal accuracy must fall to ≤ 55 %. A seed that does not collapse counts as a fail,
  not an exclusion.
- (e) lesions:
  - Caudate+Putamen+NAc;
  - VTA+SNc silenced (the dopamine-system lesion);
  - descriptive map: Habenula, GPi, Amygdala, Hippocampus.
- Reference: A2 with online gradient steps on the same blocks, with a **reward-only** loss (descriptive).
- A3 vs A4 is reported with and without shuffle seeds 1 and 4. Those two have no noise-free auditory path at
  initialisation.

**Bars** (every seed must pass; the full rate is reported):
- **Dopamine:** on `prob_reversal`, A3(a) beats A3(b), A3(c) and A2 by ≥ 5 points each, and A3(a) ≥ 0.63.
- **Lesion:** in A3, the Caudate+Putamen+NAc lesion cuts both tasks by ≥ 50 % of their distance above chance, while the
  battery (match, delays 4-30) drops ≤ 5 points.
  - **[user] Margin:** A3's deficit must exceed A2's by (a) ≥ 5 points or (b) ≥ 10 points. With 10, a 5-10 point
    dopamine win cannot pass Stage 4.
- **Validity:** (d) collapses.
- **Learning speed:** steps to leave the plateau and steps to criterion, reported for every arm.
- **Bar history:** first draft +10 points and ≥ 0.75; now +5 points and ≥ 0.63, i.e. half-way from chance to the
  Q-learner's 0.76.

**Outcome table** ("passes" means every seed):

| result | conclusion |
|---|---|
| Dopamine and lesion bars pass | Dopamine does measurable work; the basal ganglia act as a choice system. Run A1 and A4. |
| Rule-on beats rule-off by ≥ 5, but not A2 (A2 ≥ 0.63 in all seeds) | The rule is used, but learning in activity can replace it (Wang's prediction). Under supervised training this does not show the rule is useless with reward-only learning. The feature fails; stop. |
| Rule-on does not beat rule-off | The rule does nothing. The feature fails; stop. |
| Both fail (A3 < 0.63, or (d) does not collapse) | The task or training is inadequate. Attempt 2 goes to the design, not the bars. |
| Dopamine wins, lesion bar fails | Plasticity helps, but the striatum is not shown to be the choice system. Stage 4 fails; A1/A4 run descriptively. |
| Only k of 7 seeds pass | Stage 4 fails; k/7 is reported. |

**Pilot** (seed 7; starts only after approval).
- η ∈ {η₀/3, η₀, 3η₀}. η₀ is set so that one reward changes a block by 1 % of its mean |W|.
- Selection rule: the highest post-reversal accuracy on 512 validation sessions, among values that keep the battery
  within 2 points of the trunk. Ties within 1 point go to the smaller value. If none qualifies, stop and report.
- An A2 branch runs alongside for the enough-sessions check:
  - A2 must exceed 0.63, and improve by < 2 points over the last 20 % of training (noisy, about 1 SE);
  - if it does not, stop and report; no silent extension.

**Time** (measured under 7-way contention: battery step 4.88 s; session batch 40 s; plus 9.5 s for the rule in A3/A4;
+5 % for Adam, clipping and evaluation):

| | shared trunk | separate runs |
|---|---|---|
| pilot | about 1.1 days | about 1.1 days |
| A2 + A3 | about 4.2 days | about 5.2 days |
| all four arms | about 9.4 days | about 10.3 days |

Pilot plus A2 + A3 comes to about 5.3 days with the trunk.

## Stage 4 — user decisions on revision 4 (2026-12-22) and the silent-region check

**Decisions:**
1. Tonic drive into VTA/SNc, in every arm and in the shared trunk.
2. Lesion margin over A2: 5 points.
3. Session share after the branch: 30 %.
4. Shared trunk: adopted.
5. Pre-registration additions (a)-(f), below.
6. The pilot was approved conditionally: on a reviewer accept with no open problem, **and** only if no region needed
   for Stage 4 is silent.

**The tonic drive** (`BrainRNN(tonic=...)`, a fixed buffer, never learned, not stored in the state dict; old
checkpoints load unchanged).
- Biological basis, type 1: dopamine neurons fire tonically and pause on reward omission (Schultz 1997).
- **Level, set before training** (`brain_sim/_runs/stage4/tonic_check.py`, `tonic_check.txt`):
  - The rule, written first: pick the smallest level in {0, 0.25, 0.5, 1, 2} at which the mean VTA, SNc_L and SNc_R
    rates are all ≥ 0.2 on battery trials. Untrained v2, seeds 0-2, with the training noise on.
  - Rates by level: 0 → 0.00 / 0.00; 0.25 → 0.03 / 0.03; 0.5 → 0.18 / 0.10; **1.0 → 0.45 / 0.28** (VTA / SNc).
    **Chosen: 1.0.**
- **Both error signs move the rate.** δ = +0.5 and −0.5 were injected for one step (g = 1). The mean rate change over
  the next 5 steps:

  | seed | VTA, δ = +0.5 | VTA, δ = −0.5 | SNc, δ = +0.5 | SNc, δ = −0.5 |
  |---|---|---|---|---|
  | 0 | +0.030 | −0.031 | +0.015 to +0.027 | −0.013 to −0.027 |
  | 1 | +0.027 | −0.030 | +0.015 to +0.032 | −0.013 to −0.028 |
  | 2 | +0.034 | −0.035 | +0.015 to +0.032 | −0.013 to −0.028 |

  Seeds 1-2 fall in the same SNc ranges. The effect is symmetric in every seed.

**Silent-region check** (`brain_sim/_runs/stage4/silent_regions.txt`; near-silent means mean rate < 0.01 or < 10 % of
units active, on battery trials with noise on):

| network | near-silent regions |
|---|---|
| v2 untrained | Dentate, GPe, GPi, SNr, Interposed_Fastigial, Thal_VL, VPL (both sides), Raphe, **VTA, SNc** (18 of 92) |
| Stage 1 trained, atlas (v0) | Dentate, GPe, GPi_R, Interposed_Fastigial, VPL, Thal_VA_L, S1_L, Raphe, **VTA, SNc** (15) |
| Stage 1 trained, path-matched (v0) | Dentate, GPe, GPi_L (9 % active), Interposed_Fastigial_R, Raphe, STN_L, Thal_VA, VPL_R, **VTA** (12) |
| v2 + tonic 1.0, seeds 0-2 | Dentate, **GPe, GPi, SNr**, Interposed_Fastigial, VPL, Thal_VL, Raphe in some seeds (13-15) |

**→ STOP before the pilot (user rule).** With the tonic drive, VTA and SNc are active. But **all three basal ganglia
output nuclei, GPe, GPi and SNr, are silent on both sides in every seed checked.** They are needed for Stage 4:
- the go/no-go pathways;
- the GPi->Habenula->VTA route;
- the basal ganglia output to Thal_VA/MD;
- choice through the basal ganglia, which is what the lesion bar tests.

The striatum (Caudate, Putamen, NAc) is active.

**Cause** (a no-training check after review, `brain_sim/_runs/stage4/cause_check.py` and `.txt`, seed 0):
- Each output nucleus gets three striatal inhibitory tracts, about −1.1 to −1.5 each, so −3.5 to −4.1 in all. Its
  state sits at x ≈ −3.4 to −4.1.
- The STN input is excitatory, so feed-forward centring removes its mean: the raw +0.8 to +0.9 becomes 0.
- STN ×3 changes nothing, because the centring still removes the mean. Switching the centring off for STN→GP/SNr
  alone also changes nothing, because +0.9 against −3.6 is too little.
- **So this is structural** (type 2, an artifact of our method). Every excitatory input is zero-mean, so any region
  driven mainly by inhibition sits below the rectifier floor. The same is likely for VTA, Dentate,
  Interposed_Fastigial and Raphe, and so likely again in Stage 5 (the cerebellar nuclei).

In the brain, GPe, GPi and SNr fire tonically at high rates, and striatal input pauses them. All sources below are to
verify before citing:
- GPe and GPi: DeLong 1971, J Neurophysiol 34:414.
- SNr: Hikosaka & Wurtz 1983, J Neurophysiol 49:1230.
- Autonomous pacemaking: Nambu & Llinás 1994 for GP; Atherton & Bevan 2005 for SNr.

A tonic drive to GPe/GPi/SNr would be type 1. The user approved one only for VTA/SNc, so this needs a user decision.
No pilot was started.

**Reviewer (escalate): stopping was correct.** Points recorded for the next revision:
- Re-set the VTA level after any GP/SNr drive. GPi→Habenula is +1 and would inhibit VTA through it.
- Add Thal_VA/VL/MD to the "needed for Stage 4" list.
- Check the regions again on the trained trunk at the branch point (≥ 0.2, the silent criteria, the sign test), and
  stop if they fail. The bias is learnable.
- Define the dopamine lesion with respect to the rule: the rule uses the scalar δ, not the VTA rate.
- Fix the sign check: record g = 1 as the preset, or redo it at the chosen g. Use δ up to ±0.8 and a 3-7 step pulse.
- (a): use the network's own session SD at test. A true 5-point effect passes about 50 % of the time per seed, so with
  all 7 seeds required, an effect needs about 7 points to pass reliably. The bar is unchanged; this is for the user.
- (b): input noise also varies the choice.
- (c): rename "ideal" to "greedy Bayesian observer (approximate)" and widen the Q grid.
- Fixed now: the tonic drive is saved in and restored from checkpoints, with a test.
- Fixed now: the Stage 1 correction wording.
- Fixed now: the tonic rows of the silent check are saved (`silent_tonic.py`).
- Dropped: the "0.18 without noise" figure has no saved file.

**Pre-registration additions (a)-(f)** (added; bars unchanged):
- **(a) Test sessions.**
  - At least 2,048 per condition, the same sessions (same seed) for every arm.
  - About two thirds have ≥ 1 reversal, so about 1,365 are scored. The SE of a seed's post-reversal score is about
    0.24/√1365 ≈ 0.65 points.
  - A paired arm difference on the same sessions has SE ≤ 0.9 points, so the 5-point margin is ≥ 5.4 SE.
  - Bandit: SE about 0.5 points.
- **(b) Readout: deterministic.** The choice is the argmax of the M1 readout over the two target classes at the choice
  step (step 25). It is not sampled, so no efference copy is needed. Choice variability comes only from network noise
  (0.05).
- **(c) Restless bandit** (`bandit_base.py`, `bandit_baselines.txt`).
  - Arm probabilities start uniform in [0.2, 0.8] and drift each trial by N(0, 0.05), reflected into [0.1, 0.9].
    Sessions are 30 trials; the score is better-arm choices over trials 6-30.
  - Baselines: chance 0.50, Q-learner 0.71 (α = 0.2, β = 16, fitted on separate sessions), ideal observer 0.71.
  - **The dopamine bar applies to reversal only.** The bandit enters the lesion bar (≥ 50 % of distance above chance)
    and is otherwise descriptive.
- **(d) Rule-driven weight changes.**
  - Each session in a batch has its own plastic weight change.
  - It starts at zero at the start of every session (training and test), persists across trials within the session,
    and is discarded at session end.
  - At test the backprop-trained weights are frozen: no optimizer, no gradients. Only the rule and V's online update
    change anything, and only within the session.
- **(e) Known limitation.** One rule for all striatal inputs; no D1/D2 split. **The same striatal units drive both the
  direct pathway** (Caudate, Putamen, NAc → GPi and SNr) **and the indirect pathway** (→ GPe): one population per region.
  A D1/D2 split is a candidate for attempt 2, not now.
- **(f) "38,000 sessions are enough".** Numeric, fixed before the pilot. In the pilot's A2 branch, on 2,048 validation
  sessions:
  - post-reversal accuracy at the end of phase 2 ≥ 0.63;
  - **and** a gain of < 2 points between the checkpoints at 80 % and 100 % of phase 2. That is about 2 SE on the same
    sessions.
  - If either fails, stop and report, with no extension.


## Stage 4 — tonic-drive rule for autonomous nuclei, and checks a-e (2026-12-22, no training)

**User decisions:**
1. One tonic-drive rule for all nuclei known to fire autonomously:
   - the smallest level with mean rate ≥ 0.2, and no drive if a nucleus is already above it;
   - levels set jointly;
   - fixed, not learned, and identical across arms that share a wiring;
   - centring unchanged, and recorded as a known method artifact.
2. The dopamine lesion silences VTA/SNc **and** removes δ from the rule. Stage 4 tests the dopamine learning rule, not
   VTA/SNc as regions, because the rule reads δ directly.
3. The post-trunk check is approved, and is repeated at the end of training. Stop if a Stage 4 region is silent or the
   sign test fails.
4. Bars unchanged. **The detectable effect size is about 7 points.** Because every seed must pass, a true 5-point
   effect passes each seed only about half the time.

**Known method artifact (recorded, not changed):** feed-forward centring makes every excitatory tract zero-mean. Any
region whose mean drive is inhibitory sits below the rectifier floor unless it has a tonic drive.

**List of autonomously firing nuclei.** Sources verified on PubMed, at abstract level:

| nucleus | source |
|---|---|
| GPe | Chan et al. 2004, J Neurosci 24:9921: rodent GP neurons are autonomous pacemakers. Nambu & Llinás 1994, J Neurophysiol 72:1127: 37 % of guinea-pig GP neurons fire spontaneously, a mixed picture. |
| GPi | Nakanishi, Kita & Kitai 1990, Brain Res 527:81: many rat entopeduncular neurons fire spontaneously in vitro. Bergman et al. 1994, J Neurophysiol 72:507: primate GPi about 53 spikes/s. |
| SNr | Atherton & Bevan 2005, J Neurosci 25:8272: autonomous with synaptic transmission blocked. |
| STN | Bevan & Wilson 1999, J Neurosci 19:7617: spontaneous rhythmic firing in vitro. Bergman et al. 1994: primate STN 19 spikes/s. |
| SNc | Guzman et al. 2009, J Neurosci 29:11011: autonomous pacemakers. |
| VTA | Grace & Onn 1989, J Neurosci 9:3463: pacemaker firing of identified dopamine neurons, VTA included. |
| Dentate, Interposed_Fastigial | Raman, Gustafson & Padgett 2000, J Neurosci 20:9004: cerebellar nuclear neurons fire with synaptic transmission blocked, and in vivo despite Purkinje inhibition. |
| Locus_Coeruleus (proposed) | Williams et al. 1984, Neuroscience 13:137: spontaneous 1-5 Hz from membrane properties, not synaptic input. |
| Raphe (proposed) | Vandermaelen & Aghajanian 1983, Brain Res 289:109: slow steady discharge in slices. |
| Cerebellar_Ctx_Motor, Cerebellar_Ctx_Sensory, Vermis (proposed; Purkinje cells) | Raman & Bean 1999, J Neurosci 19:1663: isolated Purkinje cells fire spontaneously at about 50 Hz. |

- Not included: Inf_Olive (subthreshold oscillation, not autonomous firing) and the DeLong 1971 abstract, which was not
  available for verification.
- **Correction after review:** the proposed entries should have waited for the user ("propose", not "include").
  They are now excluded by default (`PROPOSED` in the script), and the levels were re-set with the user's list only.
  Note: Bergman 1994 gives in-vivo rates, not autonomy; GPi autonomy rests on the rat entopeduncular nucleus.

**Levels (v2)**, set by the fixed rule (`brain_sim/scripts/stage4_tonic_levels.py`; output in
`brain_sim/_runs/stage4/tonic_levels_v2.txt`):
- The rule: grid {0, 0.25, 0.5, 1, 2, 4, 8}; mean over seeds 0, 1, 2, 7 and both sides; noise on. A simultaneous up
  pass, then a down pass.
- Result: **GPe 4, GPi 4, SNr 4, STN 0.5, VTA 2, SNc 2, Dentate 1, Interposed_Fastigial 2, Raphe 1; LC, cerebellar
  cortex and Vermis 0.**
- Mean rates: GPe 0.45, GPi 0.27, SNr 0.31, STN 0.22, VTA 0.60, SNc 0.56, Dentate 0.27, Interposed 0.38, Raphe 0.25.
- Note: the GP/SNr drive lowered STN to 0.02 (GPe inhibits STN) and VTA to 0.16 (through GPi→Habenula). The joint up
  pass then raised STN and VTA.

**Checks, seeds 0, 1, 2 and 7:**
- **(a) Functional chain: partly fails.**
  - Striatal current +0.5 raises striatal rates by about 0.04, lowers GPi and SNr by 0.03-0.06, and raises Thal_MD by
    0.02-0.03. −0.5 does the opposite.
  - **Thal_VA does not change, because it is silent.**
- **(b) Fails.** **Thal_VA is silenced** by the newly active GPi/SNr: rate 0.000 in all four seeds (it was 0.34 without
  the tonic drive).
  - Thal_MD (0.15-0.31) and PFC (0.67-0.72) are active.
  - Thal_VL stays low (0.01-0.07 mean, 12-38 % of units active) but above the silent criterion, as before.
- **(c) Passes.** VTA/SNc respond to both error signs (δ ±0.5 for 5 steps): VTA +0.05 to +0.07 and −0.07 to −0.09;
  SNc +0.07 to +0.09 and −0.09 to −0.11.
- **(d) The striatum is not quiet at rest.** Caudate, Putamen and NAc rest at **0.66-0.71** in every seed. Real
  striatal projection neurons are almost silent at rest. Reported, not fixed (user instruction).
- **(e) Still silent:** Thal_VA (both sides, all seeds), VPL (both sides), and Thal_VL_R in seed 1. Thal_VA matters
  for Stage 4: it is the basal ganglia output to M1/SMA. VPL (somatosensory relay) does not.

**Cause of the Thal_VA failure** (`brain_sim/_runs/stage4/thal_va_cause.py` and `.txt`):
- In the core, Thal_VA's **only** inputs are GPi and SNr, both inhibitory.
- Its one excitatory input in v0, Thal_VL→Thal_VA, was removed in atlas v1 (no source found).
- With GPi/SNr active, its drive is −0.74 − 0.57 and x ≈ −1.1. Nothing excitatory can counter that, and under
  centring even an added cortical input would be zero-mean.

**→ STOP before the pilot (user rule: a or b failed).**

**One proposed fix:** extend the same level rule to Thal_VA, labelled **type 2**.
- Thalamic relay neurons are not autonomous pacemakers. In the brain, VA receives strong corticothalamic excitation
  (for example M1→VA in rhesus, Kultas-Ilinsky et al. 2003, already in our source list), and its net mean is what the
  centring artifact removes. The drive stands in for that mean.
- **Diagnostic, no training** (`tonic_levels_v2_plus_thalVA.txt`): with Thal_VA in the rule it gets level 1.0, and all
  other levels are unchanged.
  - Thal_VA rests at 0.12-0.43 (94-100 % of units active).
  - (a) passes: striatal +0.5 raises Thal_VA by 0.05-0.09 and −0.5 lowers it by 0.07-0.11.
  - (b) passes; (c) is unchanged.
  - Only VPL stays silent.
- **Related atlas gap, for the deferred cortical decision:** Thal_VA has no excitatory input. Candidates: M1, PFC and
  premotor → VA.

**Stage 1 note** (added at the user's request; also in ROADMAP): "a region works only with its own mechanism" is a
**hypothesis, not a Stage 1 finding**, for every region that was silent or cut off in Stage 1
(`silent_regions.txt`, the trained reserve networks):
- **Silent:** VTA; SNc; GPe; GPi (one side in each network); Thal_VA (one or both sides); STN_L (path-matched);
  Dentate; Interposed_Fastigial; Raphe; VPL; S1_L (atlas, mean < 0.01).
- **Correction after review:** the striatum was **not** cut off. In v0 it projects to GPe (silent on both sides), GPi
  (silent on one side), SNr, SNc (Putamen) and Habenula (NAc), and SNr and one GPi were active in the trained networks.
  It is removed from the list.
- From seed 0 only (`atlas_s0`, `pm_s0`); Stage 1 had more seeds.
- **Thal_VL:** silent untrained in v2; not flagged in the trained Stage 1 networks.

**Re-run after review** (user's list only, no Raphe; δ ±0.8 added to (c)):
- Without Thal_VA (`tonic_levels_v2_required.txt`):
  - Levels: GPe 4, GPi 4, SNr 4, **STN 1**, VTA 2, **SNc 1**, Dentate 1, Interposed 2.
  - Thal_VA is still 0 in all seeds, so (a) and (b) still fail.
  - (c) passes at ±0.8.
  - Raphe is now silent; it is not a Stage 4 region.
- With Thal_VA in the rule (`tonic_levels_v2_required_Thal_VA.txt`):
  - Levels: GPe 4, GPi 4, SNr 4, STN 1, VTA 2, SNc 2, Dentate 1, Interposed 2, Thal_VA 1.
  - (a) passes in all four seeds: striatum +0.5 → GPi −0.04 to −0.06, Thal_VA +0.07 to +0.10, Thal_MD +0.03; −0.5 the
    reverse.
  - (b) passes. Thal_VA rests at 0.12-0.40 (88-100 % of units active).
  - (c) passes. At δ +0.8, VTA +0.08 to +0.10 and SNc +0.09 to +0.12; at −0.8, VTA −0.11 to −0.15 and SNc −0.13 to
    −0.16.
  - Silent: Raphe and VPL only.
- **Thal_VL sits on the boundary.** Mean 0.010-0.072, 19-38 % of units active; seed 1 VL_R is 0.010. Its inhibition
  comes from TRN, which predates the tonic drive. Thal_VL is the motor relay to M1, where the readout is, so it matters
  for Stage 4. It is above the silent criterion by about 0.001 in one seed.
- **Proposed-fix wording, corrected:**
  - In the core, Thal_VA has **no excitatory input at all**: an atlas gap, since VL→VA was removed in v1 and there is no
    cortex→VA tract.
  - Even if M1→VA were added (Kultas-Ilinsky 2003 shows the connection by tracing; it does not measure strength),
    centring would zero its mean.
  - So the drive is type 2, standing in for a missing tract whose mean our method would remove anyway.
  - The same logic would apply to every Stage 4 region with net-inhibitory input (Thal_VL, held down by TRN). The user
    should decide: VA alone as an exception, or a general rule.
- **Other notes:**
  - The grid steps ×2 and can overshoot: VTA sits at 0.59 against a bar of 0.2.
  - "Already above" was read on the joint state. STN started at 0.40, fell under the GP drive, and then got a drive.
  - The path-matched wiring needs its own levels, set by the same rule, before the main run.
  - The striatum at rest (0.66-0.71) is in the compressed range of the normalisation, so +0.5 current moves it only
    about 0.04-0.05. That is little room for the direct pathway; reported, not fixed.


## Stage 4 — final drive rule (user decisions 2026-12-22; one pass, no training)

**User decisions:**
1. Thalamic drive for Thal_VA, Thal_VL and Thal_MD under the same level rule. No drive if a region is already ≥ 0.2.
   Fixed, not learnable.
2. LC, Raphe and Purkinje are deferred to Stages 5-7. Raphe is still silent, so serotonin remains untested. Logged in
   the ROADMAP open questions.
3. The shuffled wiring gets its own levels by the same rule, set by script before A4
   (`python -m brain_sim.scripts.stage4_drive_levels pm<seed>`).
4. Cortex → Thal_VA is logged as a missing-pathway candidate for before Stage 7. No atlas change now.
5. Striatum: test a fixed negative bias on Caudate, Putamen and Nuc_Accumbens, the smallest that brings the resting rate
   to ≤ 0.2 while at least 10 % of units stay active, then re-set all levels jointly. Keep it only if checks a-c pass
   and the striatal response to +0.5 at least doubles. Otherwise drop it, use decision 1 alone, and record it as the
   first candidate for attempt 2.

**Sources (PubMed abstracts read):**
- **Thalamic drive.** Its existence is type 1 (Steriade 1993, below). Its size, and the fact that it replaces input
  from nuclei that are in our graph, are type 2 (the centring artifact and the missing cortex→VA tract) and type 3
  (the level chosen to reach 0.2, with no biological basis).
  - Steriade, McCormick & Sejnowski 1993, Science 262:679. On waking, the activation of several neuromodulatory
    transmitter systems blocks the slow oscillations of thalamocortical networks and restores full responsiveness.
  - McCormick 1992, Prog Neurobiol 39:337, is a review of neurotransmitter actions on thalamic neurons. Its abstract is
    not on PubMed, so it is cited as a review without a claim from the abstract.
  - Our brainstem arousal regions (LC, Raphe, basal forebrain) do not supply this arousal input in the model: Raphe is
    silent, and their projections act as gain terms.
  - It also covers the centring artifact (type 2), and the lack of any excitatory input to VA in our atlas.
- **Striatum quiet at rest.** Wilson & Kawaguchi 1996, J Neurosci 16:2397. Spiny neurons recorded intracellularly in
  vivo switch between a hyperpolarised Down state (−61 to −94 mV) and an Up state. The Up state is driven by a
  maintained barrage of cortical excitation and is clamped by potassium currents. Spikes occur only in the Up state.
  - The abstract does not give firing rates. That spiny neurons are nearly silent at rest is the standard reading, and
    the abstract supports it only through the Down state.

**Result** (`brain_sim/scripts/stage4_drive_levels.py` → `brain_sim/_runs/stage4/drive_levels_v2.txt`; finer search in
`_runs/stage4/striatal_fine.py` → `striatal_fine.txt`; seeds 0, 1, 2, 7; noise on):

- **Version A (decision 1 alone):**
  - Levels: **GPe 4, GPi 4, SNr 4, STN 1, VTA 2, SNc 2, Dentate 1, Interposed_Fastigial 2, Thal_VA 1, Thal_VL 0.5,
    Thal_MD 0** (Thal_MD was already above 0.2).
  - **Checks a, b and c pass in all four seeds.**
    - Thal_VL is now 0.21-0.30 with 88-97 % of units active (it was at the silence boundary).
    - Thal_VA is 0.11-0.40 by region (mean 0.22).
  - Silent: Raphe and VPL only.
  - Striatum: rest 0.68, 94 % of units active; response to +0.5 is 0.046.
- **Version B (striatal bias), on the ×2 grid {−0.25 … −8}:**

  | bias | rest | units active, mean | units active, least active region | response |
  |---|---|---|---|---|
  | −1 | 0.35 | 0.60 | | 0.048 |
  | **−2** | 0.10 | 0.20 | **Putamen 6-9 % (3 seeds), Caudate_L 9 % (seed 2)** | 0.122 |
  | −1.25 (fine search) | 0.31 | 0.52 | 0.34 | 0.062 |
  | −1.5 (fine search) | **0.214** | 0.38 | 0.16 | 0.126 |
  | −1.75 (fine search) | 0.148 | 0.28 | **0.06** | 0.131 |

  - At −2, checks a-c pass and the response is 2.7× that of A. But the bias also lowers GP/SNr: the levels re-set to
    GPe 0, GPi 0.5, SNr 0.5, STN 0.25, SNc 0.
  - **No bias meets both conditions per region:** rest ≤ 0.2 *and* every striatal region in every seed with ≥ 10 % of
    units active.
  - At −2 the 10 % condition holds only on the mean across regions (0.20). Putamen would then be **silent by our own
    criterion** (< 10 % active), and Putamen is the main site of the Stage 4 rule.
- **Choice: version A.** The striatal condition was read per region, because a striatal region the rule cannot act on
  would defeat the test. This reading was chosen after seeing the −2 result. It is stated here so the reviewer can
  challenge it.
  - The striatal bias is recorded as the **first candidate for attempt 2** (ROADMAP open question). The finer grid
    shows the window is narrow: between −1.5 (rest just above 0.2) and −1.75 (Putamen too quiet).
  - The striatum at 0.68 stays a reported limitation. It sits in the compressed range, so its response is small
    (0.046).

**Preregistration update (identical in every arm):**
- Fixed drives as in version A, for the v2 wiring, in the shared trunk and in all v2 arms (A2, A3).
- A1 (v0) and A4 (path-matched) get their own levels by the same script and rule before they run.
- The levels are saved in each checkpoint.
- **Post-trunk and end-of-training checks** (stop if a Stage 4 region is silent or the sign test fails):
  - check (b) for silence;
  - check (c) for the sign test;
  - check (a) for the chain;
  - plus the **striatal resting rate and its response to a +0.5 input**, reported alongside.
- Stage 4 regions: Caudate, Putamen, Nuc_Accumbens, GPe, GPi, SNr, STN, VTA, SNc, Thal_VA, Thal_VL, Thal_MD, PFC, M1.

**Reviewer round (2026-12-22): proceed, no open objection to the thalamic drive or to version A.** Fixes applied:
- **Main reason for A.** At bias −2, Putamen is silent (< 10 % of units active) in all four seeds, and Caudate in two.
  That breaks user decision 6 (no Stage 4 region silent) and would trip the post-trunk stop.
  - The script as first written coded the 10 % condition as a mean across regions, and its output says `CHOSEN B`.
    That output is **superseded** by this reason; see the note in `_runs/stage4/drive_levels_v2.NOTE.txt`.
- **The script now applies the same rule to every wiring.**
  - It always uses version A. Version B runs only behind `--striatal-search`.
  - It accepts an atlas version (`0` for A1) or `pm<seed>` (for A4), and records the atlas identity in the JSON.
- **Check (b)** now covers all 14 Stage 4 regions. **Check (a)** now requires each change to exceed 0.01, as (c) does.
  - The post-trunk and end-of-training checks use these criteria.
  - v2 was re-run with them: `drive_levels_v2_final.txt`.
- **Corrected:** the Thal_VA range, the missing STN level in version B, and the scoping of the thalamic drive.
- **For the pre-launch code review:**
  - the dopamine-lesion test must also remove the tonic drive from VTA/SNc;
  - the levels are saved in every checkpoint.


## Stage 4 — training code and pilot driver (2026-12-22; before any training; for pre-launch review)

- **Code:**
  - `brain_sim/stage4.py`: session tasks, choice, V/δ, the rule, the trunk/branch training, evaluation, network checks,
    η₀, and the pilot summary.
  - `brain_sim/scripts/stage4_pilot.sh`: the pilot driver, with `dry`, `run` and `resume` modes, the STOP file, and a
    refusal to start with uncommitted code.
  - `brain_sim/model.py` gains a plastic-weight hook (`plastic_edges`, `plastic_dW`; None = off; no effect on older
    runs).
  - Tests: `brain_sim/tests/test_stage4.py` (8 tests, all passing; 175 in the full suite):
    - the eligibility window is exactly 10-67 steps;
    - session design and bandit bounds;
    - 2,400 session batches;
    - scoring from the 4th trial after a reversal;
    - 20 plastic glutamate tracts;
    - Dale's law (weights stay ≥ 0) under a huge η;
    - η = 0 gives the same result as rule-off;
    - lesions remove the tonic drive and restore it afterwards.
- **Implementation choices** where the preregistration left a detail open: `stage4.IMPLEMENTATION_NOTES`, items 1-11.
  The main ones:
  - Option identity is coded on 4 visual (side × option) channels. The targets are at ring directions 4 (left) and 0
    (right). Go is at step 15 and the choice at step 24.
  - Extra auditory channels: rule cues and reward.
  - V's online update is normalised LMS with a_V = 0.3, preset (type 3). g = 1.
  - η₀ = the median over the plastic tracts of 0.01·mean|W|/mean|e|, for a reward of 1 with V = 0, measured on the
    trunk.
  - The session loss is cross-entropy at the choice step plus (r − V)², both averaged over the batch.
  - Battery and session draws use separate generators, so all arms see the same trials. Evaluation seeds the network
    noise, so all arms see the same noise.
  - The rule's δ-shuffle and scrambled-feedback conditions are implemented for the main-run tests. The pilot does not
    use them.
- **Dry run:**
  - A stopped-and-resumed branch is **bit-identical** to an uninterrupted one.
  - The whole pipeline runs: trunk, checks, η₀, 4 branches, end checks, summary.
  - In the dry run (4 trunk steps at large learning rates), check (a) failed on a 0.008 Thal_MD_R change, against the
    0.01 minimum. The driver stops on this in `run` mode, so it is a live gate.
- **Measured cost:** one training session batch (16 sessions, rule on) takes 28.5 s with 2 threads.
- **Pilot time:**
  - Trunk: about 16,000 × 1.0-1.1 s ≈ 4.5-5 h.
  - Branches, four in parallel at 2 threads each: about 5,600 battery steps × 1.5 s plus 2,400 session batches × about
    30-35 s ≈ 23-26 h.
  - Validation and checks: about 1 h.
  - **Total about 1.2 days.**

**Pre-launch review (2026-12-22): proceed, nothing invalidates the pilot.** Fixes applied before launch:
- **δ-shuffle (main-run condition c).** It now takes another session's δ at the same trial, so a session never gets
  its own δ. Before, it could draw the true δ.
- **Dopamine lesion.** It now also removes δ from the rule automatically. Before, it removed only the tonic drive.
- Smaller fixes:
  - η₀ measurement now seeds the network noise;
  - `run` mode clears any leftover `STAGE4_DRY`;
  - the window wording in note 6 is corrected;
  - A3 − A2 battery is reported, as a description only.
- The dry pipeline and the stop/resume comparison were re-run at the launch commit and saved
  (`_runs/stage4/pilot_dry/`, `resume_check.txt`).

**Open, for the user before the main run:**
- **(1) Scrambled feedback (condition d).** As coded, it keeps the link between choice and reward: the outcome comes
  from a permuted trial but uses the chosen option's probability. So a working network may not fall to ≤ 55 %, and a
  seed would fail that bar for the wrong reason.
  - Proposed: reward delivered independently of the choice, at a matched rate. This follows contingency-degradation
    designs.
  - The definition sets a bar's control, so it needs the user's approval.
- **(2) Both pilot criteria straddle the final learning-rate drop (steps 23,000-24,000).**
  - The battery is compared with the trunk, which is before the drop. In the Stage 1 reserve, the same schedule gave
    +1 point from 16,000 to 24,000.
  - The enough-sessions window (80 % → 100 %) contains the whole drop, so a gain of ≥ 2 points there may come from the
    drop rather than from unfinished learning.
  - The rules are applied as preregistered.
- **(3) The sign test is stronger than the real signal.** It uses a 5-step pulse, but training injects δ for 1 step
  at g = 1. The rule reads δ directly, so the pilot is unaffected. Recorded.

## Stage 4 — user decisions during the pilot, amendment, and main-run code (2026-12-22, before any branch result)

The pilot (seed 7) started at 13:17 on commit fdf946c; its trunk was still running when this was written. This
section was written and committed **before any branch result existed**.

**Safety.**
- The pilot imports code from the main working tree (`brain_sim` is not installed as a package). That tree stays at
  fdf946c and is not edited while the pilot runs, so its later branches load fdf946c.
- All new work is in a separate worktree (`../Brain-stage4-main`, branch `stage-4-main-run`).
- The main run will run from a pinned checkout of the reviewed commit, separate from the worktree where the drafts
  are edited.

**Decision A1: scrambled feedback (main run only; the bar stays ≤ 55 %).**
- Reward is delivered independently of the choice and of the hidden correct option, at a matched rate.
- Implementation: a yoked control. The reward input, and the δ computed from it, are the outcomes the same network
  received on the same test sessions in the intact condition ("on"), in a random order within each session.
  - So the reward rate is exactly matched, and reward carries no information about the current choice or the current
    correct option.
  - This follows contingency-degradation designs, in which reward comes at a matched rate but independently of the
    response.

**Amendment A2 to the enough-sessions criterion (dated 2026-12-22, before any branch result).**
- The preregistered criterion stays.
- If "enough sessions" is the **only** failed condition, the same gain is computed over an equal-length window that
  ends before the learning-rate drop.
  - The drop begins at step 23,000. The window is 1,600 steps long, so it runs from 21,400 to 23,000.
  - The gain is measured on the same 2,048 validation sessions per task.
  - If that gain is below 2 points, the condition counts as met. Both numbers are reported.
  - The ≥ 0.63 part still uses the score at step 24,000.
- If the needed checkpoints don't exist, stop.
  - A watcher copies the pilot A2 state at steps 21,000 and 23,000 (the pilot saves every 500 steps).
  - Step 21,400 is rebuilt from the 21,000 copy by deterministic replay. Resume is bit-identical in tests at the same
    thread count.
- Also reported: each A3 branch's battery score against the A2 branch's, since both went through the same drop.

**Decision A3: automatic start of the main run** (A2 + A3, seeds 0-6), by
`brain_sim/scripts/stage4_after_pilot.py`, only if ALL of these hold:
1. η was chosen by the preregistered rule, with the battery within 2 points of the trunk.
2. "Enough sessions" is met, including by the amendment.
3. Checks b (no Stage 4 region silent) and c (dopamine sign test) pass on the trunk and at the end of training, for A2
   and for the chosen A3. Check a (the chain) is reported.
   - Note: the running pilot's driver (fdf946c) stops on any of a, b or c at the post-trunk check, which is stricter.
4. A3 beats A2 on reversal, on the same 512 validation sessions. This is a futility check, not evidence.
   - Superseded by the user's amendment of 2026-12-22 (see "pilot result" below): A3 must beat A2 by >= 2 points.
5. The estimated time for A2 + A3 is ≤ 5 days.
   - The estimate comes from a benchmark of the real workload under main-run contention: 7 processes at 1 thread each,
     covering a battery step, session batches with the rule on and off, and per-session evaluation cost.
   - It sums the phases: trunk, A3 branch, A2 branch, and the tests.
   - The job queue overlaps the phases, so this is an upper bound. It excludes the descriptive lesion map.

Otherwise it stops and writes the reason to `pilot/gate.json`. No bar or design choice is changed based on the pilot.

**Main run** (`brain_sim/scripts/stage4_main.py`): a job queue under caffeinate, 7 slots at 1 thread each (fewer if
the benchmark's memory needs it).
- Per seed: trunk → post-trunk check → A3 and A2 branches → end-of-training checks → tests.
- Stop rule: if any check finds a Stage 4 region silent (b) or the sign test fails (c), it touches the STOP file
  (trainings save their state), ends its test jobs and exits.
- It is resumable, and the STOP file stops it cleanly.
- **Tests:** 2,048 sessions per task, `TEST_SEED`, the same for both arms.
  - A3: on, off, δ-shuffle, scrambled feedback, Caudate+Putamen+NAc lesion, dopamine lesion (VTA/SNc silenced, tonic
    drive removed, δ removed from the rule).
  - A2: on, scrambled feedback, the two lesions.
  - Plus the battery (match family, delays 4-30), intact and with the striatal lesion.
  - The descriptive lesion map (Habenula, GPi, Amygdala, Hippocampus) runs afterwards, with `--map`.
- **Bars:** `stage4.seed_bars` codes them per seed, and `main_summary` writes the pass rates.
  - Dopamine: A3 on ≥ off, δ-shuffle and A2 + 5 points each, and ≥ 0.63.
  - Lesion: ≥ 50 % of the distance above chance on both tasks, battery drop ≤ 5 points, A3 deficit − A2 deficit ≥ 5
    points (on reversal).
  - Validity: scrambled feedback ≤ 0.55 in both arms.
- **Not in the automatic run:** the descriptive reference "A2 with online gradient steps under a reward-only loss".
  It is descriptive, has no bar, and is not yet implemented. It will be proposed separately after the main run.

**A5: was the striatal bias kept? No.**
- Version A has no striatal bias. At rest the striatum is at 0.676 (94 % of units active), and its response to a +0.5
  input is 0.046, on untrained v2, seeds 0-2 and 7.
- The bias was dropped because at bias −2 Putamen is silent in all four seeds, which breaks user decision 6. At that
  bias the striatum rests at 0.10, with a response of 0.122.
- The bias is the first candidate for attempt 2. The pilot's post-trunk check reports the trained striatum's rest and
  response.

**Reviewer check on the main-run code (2026-12-22): revise. Mechanical fixes applied:**
1. **Leftover dry setting.** Both scripts refuse to run unless `STAGE4_DRY` and `--dry` go together. A leftover
   setting can therefore no longer turn the main run into a tiny one.
2. **Restart after a failed check.** A check counts as passed only if its JSON loads and b and c are true. On restart,
   any check that failed earlier stops the run, and a half-written check file is redone. Check JSON is written
   atomically. Tested: after a dry stop on a silent Thal_VA_R, a restart refuses to continue.
3. **Queue order.** All trunks, then all post-trunk checks, then all A3 branches, then all A2 branches, then the rest.
   At 7 slots each slot then runs trunk → A3 → A2 → tests, so the gate's per-seed time sum is exact rather than
   optimistic.
4. **Watcher.**
   - It now matches a pilot started with either `run` or `resume`.
   - It was tested against a stand-in "resumed" pilot: it took the snapshots at exactly the right steps and exited when
     the stand-in ended.
   - **If the pilot is ever stopped and resumed, restart the watcher too**, or the amendment loses its snapshots.
5. **Futility check.** A3 and A2 are both scored by the same `valid` call, on the same 512 sessions, at the same
   thread count. The strict ">" stays. (Superseded: margin >= 0.02, user amendment, see "pilot result" below.)
6. **Scrambled feedback.** The within-session order is a permutation with no fixed points, so no trial gets its own
   outcome.
   - Sources: Hammond 1980 (J Exp Anal Behav 34:297) showed, in rats, that a zero contingency at an unchanged reward
     probability lowers lever-pressing, and that this is not extinction. Balleine & Dickinson 1998 (Neuropharmacology
     37:407) review contingency learning.
   - Classic degradation adds free rewards on top of earned ones. Ours is closer to a yoked non-contingent control.
   - A network that uses only feedback should therefore score about 0.50, so condition (d) mainly tests that the correct
     option does not leak through another input.
7. **Gate errors.** An error in the gate is now written to `gate.json` (no launch).

**Not in the automatic run, to be done after it:**
- the descriptive "A2 with online gradient steps, reward-only loss" reference. It is the item that would help read a
  "both pass" outcome;
- the learning-speed reporting (steps to leave the plateau, steps to criterion), to be rebuilt from the training logs.

## Stage 4 — pilot result: preregistered stop at the post-trunk check (2026-12-22 17:43; seed 7; fdf946c)

The trunk finished its 16,000 battery steps (battery mean 0.951). The post-trunk check
failed a, b and c, so the pilot driver stopped as preregistered. No branch, eta
measurement or session training ran; no branch result exists. The watcher found no
pilot summary and did not launch the main run (gate.json: "the pilot did not reach its
summary"). It then crashed on logging that early-stop case (KeyError 'launch'), after
writing gate.json; fixed below.

Before training (drive_levels_v2_final, seed 7 = the pilot seed; corrected after review,
the first draft wrongly used seed 0) -> after the trunk (check_trunk.json):

| quantity | before (seed 7) | after |
|---|---|---|
| Thal_VA L / R rate (fraction active) | 0.256 (0.97) / 0.235 (1.00) | 0.000 (0.00) / 0.004 (0.03) |
| Thal_MD L / R | 0.157 (0.50) / 0.182 (0.41) | 0.001 (0.03) / 0.107 (0.09) |
| GPi L / R rate (fraction active) | 0.280 (1.00) / 0.228 (1.00) | 0.618 (0.34) / 0.481 (0.38) |
| SNr L / R rate | 0.317 / 0.348 | 0.820 / 0.607 |
| GPe L / R rate | 0.503 / 0.443 | 0.325 / 0.145 |
| STN_R rate | 0.393 | 0.617 |
| striatum rest / response to +0.5 | 0.676 / 0.046 (4-seed mean) | 0.807 / 0.012 |
| chain: GPi_L change for striatum +0.5 | -0.041 | -0.003 |
| chain: Thal_VA_L change for striatum +0.5 | +0.073 | 0.000 |
| VTA / SNc_L / SNc_R change for +0.5 drive | 0.059 / 0.061 / 0.065 | 0.006 / 0.035 / 0.047 |

- b fails: Thal_VA (both sides) and Thal_MD (both) silent. S1_L is newly silent too
  (VPL was silent before training).
- c fails on size only: every sign is right, but VTA moves 0.006-0.011 (< 0.01 needed at
  +-0.5; at +-0.8 it is 0.0097 and -0.0107).
- a fails: GPi/SNr move 0.002-0.005 and the thalamic targets do not move.
- Descriptive reading, not tested: the output nuclei (GPi, SNr) roughly doubled their
  rate during battery training and the thalamic relays they inhibit went silent; the
  battery does not need the basal-ganglia loop, so nothing in the loss keeps it working
  (passive drift); active suppression by the gradient is the other reading. One seed only.
- Further descriptive facts (reviewer): about two-thirds of GPi units are at zero and
  the rest fire hard, so failure a follows partly from b and the GPi split (a and b are
  not independent). GPe fell and STN_R rose, consistent with indirect-pathway
  disinhibition of GPi/SNr. Thal_VL (which has cerebellar input) survived at 0.22/0.35;
  VA and MD did not. Raphe left the silent list; S1_L joined it.
- Reviewer verdict on this result: escalate (a preregistered stop; the next step is the
  user's: a fix, whether this uses attempt 1 of 2, and the choice of attempt 2).
  No-training diagnostics the reviewer would approve: rebuild untrained seed 7 and match
  the drive-level entry; per-tract weight change; Thal_VA/MD input split by source
  before/after; battery lesions of the loop on trunk.final.pt; striatal input-output
  curve. There are no intermediate trunk checkpoints.

### User amendment to the gate (2026-12-22), committed after the stop above

The user asked that the main run start automatically only if A3 beats A2 on reversal by
at least 2 points (>= 0.02, same 512 validation sessions), else stop and report. When
this was committed no branch result existed or had been seen: the pilot had stopped at
its post-trunk check and never ran a branch. Implemented in
`scripts/stage4_after_pilot.py` (FUTILITY_MARGIN = 0.02; condition renamed
`A3_beats_A2_reversal_by_2`; gate.json reports A3_minus_A2). Dry-tested: the full dry
gate path on a copy of the dry pilot (A3-A2 = 0.000 -> stop, exit 3), and with stubbed
evaluations at differences 0.019 (stop), 0.020, 0.0201, 0.03 (launch) and -0.01 (stop).
The same commit fixes the watcher's logging crash on the early-stop path (launch now
False there; tested: exit 3 with the reason logged). The pilot and the watcher were not
touched (both had already exited).

## Stage 4 — user decisions after pilot stop 1 (2026-12-23)

1. The stop above is **"pilot stop 1"**, not attempt 1: no arm ran. One more pilot is
   allowed. If it also stops before the arms are compared, Stage 4 closes and is
   documented.
2. Run the five checks, plus (f) causal restoration of the GPi/SNr parameter groups and
   (g) timing from checkpoints. State whether the evidence fits drift or active
   suppression.
3. Preferred fix: slow homeostatic regulation of each region's activity. The same rule
   applies to every core region and every arm. No loss penalty and no freezing. Fixed
   before running: the target range, from the pre-training rates and not tuned; a time
   constant much slower than a session; and what is adjusted.
4. Overnight, pre-approved: one exploratory seed-7 trunk with this rule, one setting,
   if the checks don't contradict it and the reviewer approves the design. Log region
   rates and checks a-c every 1,000 steps. Success: a-c pass at the end, and the
   battery is within 2 points of 95.1 %.
5. No pilot and no main run, whatever the result.
6. Per-region striatal bias: low priority, report only.
7. Address in writing the risk that the trunk has no task that needs the loop.

## Stage 4 — pilot stop 1: no-training diagnostics (2026-12-23; seed 7 trunk; `scripts/stage4_diag_stop1.py`)

Output: `_runs/stage4/diag_stop1/diag.json`. Everything was read from saved or rebuilt
states. Nothing was trained.

- **i. Rebuild.** Untrained seed 7, rebuilt now, matches the drive-level entry: largest
  rate difference 0.005, which is rounding; a, b and c pass.
- **ii. Weights.** The median tract changed ×1.15 in mean |W|.
  - GPi→Thal_VA ×1.02/1.05 and SNr→Thal_VA ×1.02/1.04: below the median.
  - SNr→Thal_MD ×1.69/1.61, PFC→Thal_MD ×2.32/1.54, RF→Thal_MD ×2.12/1.76: above it.
  - Striatum→GPi ×1.11-1.27; striatum→SNr ×0.93-1.08.
  - Biases stayed near 0, except Thal_VA, whose bias went **up** (+0.13/+0.12), and
    Thal_MD_R (+0.09).
  - Adaptation gains hardly changed.
- **iii. Input split** (mean drive onto the target, before → after training):
  - Thal_VA_L: inhibition from GPi+SNr −1.58 → −3.80. Tonic +1.0, bias 0 → +0.13.
    Recurrence 0.21 → 0. The weights barely changed, so the extra inhibition comes from
    higher GPi/SNr **rates** (0.28 → 0.62, 0.32 → 0.82).
  - Thal_MD_L: SNr inhibition −0.76 → −3.91 (rate and weight both up).
  - Excitatory inputs (PFC, RF) are centred per target by feed-forward inhibition, so
    they add no mean drive.
  - GPi_L: striatal inhibition grew (−3.76 → −6.36), yet the GPi rate rose, and two
    thirds of its units fell to zero. With divisive normalisation, activity packed into
    a few units raises the region's mean output. So the rise is partly a reshaping
    (concentration), not more total drive.
- **iv. Battery lesions** on the trained trunk (intact 0.951):

  | lesioned | battery |
  |---|---|
  | VA+MD | 0.947 |
  | whole loop (striatum, GPe, GPi, SNr, STN, VA, MD) | 0.947 |
  | GPi+SNr only | **0.596** |

  The battery does not need the loop. But releasing the thalamus (removing GPi/SNr
  while VA/MD stay) costs 35 points: the trained network depends on VA/MD being silent.
- **v. Striatal input-output curve.** Linear around rest both before and after, so the
  striatum is not saturated at 0.81. Its gain fell about 4× (0.089 → 0.024 per unit of
  input). The thalamic response is exactly 0 at every input level after training.
- **f. Causal restoration** on the trained net, one group at a time (Thal_VA L/R,
  Thal_MD L/R rates):

  | restored to initial values | Thal_VA L / R | Thal_MD L / R | GPi |
  |---|---|---|---|
  | GPi/SNr biases (barely changed) | 0 / 0.004 | 0.001 / 0.107 | unchanged |
  | GPi/SNr input weights | 0 / 0.008 | 0.009 / 0.132 | 0.43 / 0.39, all units active again |
  | GPi/SNr output weights | 0 / 0.010 | **0.461 / 0.332** | unchanged |
  | (extra) GPi/SNr recurrence + adaptation | 0 / 0.004 | 0.004 / 0.110 | |

  No single group revives Thal_VA. The output weights revive Thal_MD, which fits the
  1.6-1.7× growth of SNr→MD. The input weights undo GPi's split but not VA's silence.
- **g. Timing.** No intermediate trunk checkpoints exist (only trunk.final/state at
  16,000), and trunk.jsonl holds only losses. When the silencing happened cannot be
  recovered without training.
- **h. (Extra) Bias gradient** of the battery loss.
  - At init it is small and of mixed sign for VA/MD (VA_L +0.0017, VA_R −0.0010,
    MD +0.0004). After training it is about 0, because silent units pass no gradient.

**Drift or active suppression? Mixed.**
- Against local suppression: VA's own excitability (bias) was pushed up; its input
  weights from GPi/SNr changed less than the median; the init gradients are mixed in
  sign.
- For suppression at the network level: the GPi/SNr output rates more than doubled;
  SNr→MD weights grew faster than the median; and the trained net needs the thalamus
  silent (−35 points when it is released).
- The best single reading: the network found a solution with VA/MD silenced by higher
  basal-ganglia output, and then adapted downstream to that silence. It is not a slow
  passive drift of the thalamus itself.
- One seed. The two readings cannot be fully separated without checkpoints.

**Does it contradict the homeostatic fix? No.**
- The failure is a shift in unit rates: GPi/SNr up and split, VA/MD down.
- A per-unit excitability rule that holds each unit near its own pre-training rate acts
  directly on that: it holds GPi/SNr units and VA/MD units near their set points.
- Risk: if backprop "wants" the thalamus silent, it could instead shrink the
  Thal→cortex weights, leaving VA active but disconnected. Checks a-c would not catch
  that. So the Thal_VA/MD→cortex and GPi/SNr→thalamus weights are logged at every
  check.

## Stage 4 — exploratory homeostatic rule: design (2026-12-23, fixed before running)

**Rule.** Each unit u has a non-learned excitability offset h_u, added to its input
current like the tonic drive. After every optimizer step:
h_u ← h_u + (r0_u − r̄_u) / τ
- r̄_u is the unit's mean rate over that step's batch (all trials, all time steps;
  detached).
- r0_u is its set point.
- h is fixed within a forward pass, frozen during evaluation and checks, and has no
  gradient.

**What is adjusted: intrinsic excitability, not synaptic scaling.**
- Biological basis, category 1:
  - Neurons regulate intrinsic excitability to stabilise firing: cultured cortical
    pyramidal cells (Desai, Rutherford & Turrigiano 1999, Nat Neurosci 2:515);
    stomatogastric neurons (Turrigiano, Abbott & Marder 1994, Science 264:974).
  - Outside cortex, striatal medium spiny neurons raise intrinsic excitability after
    dopamine depletion (Azdad et al. 2009, PLoS One 4:e6908).
  - Synaptic scaling (Turrigiano et al. 1998, Nature 391:892, checked: all of a
    neuron's excitatory inputs scale over about 48 h in cortical culture) also exists
    outside cortex: spinal neurons in culture, with a slow time course (O'Brien et al.
    1998, Neuron 21:1067).
  - A thalamic self-regulation exists (Kasten & Anderson 2015, J Neurophysiol 114:323),
    but it acts within about a minute. That is adaptation, not slow homeostasis, so it
    is not used here.
- Why not synaptic scaling here: feed-forward inhibition centres every excitatory tract
  per target (a known artifact, category 2). Multiplying a unit's excitatory weights
  therefore cannot change its mean drive. The offset is the form that can act in this
  model.
- The additive form, its gain and the per-step update are engineering choices
  (category 3).

**Set point (target range).**
- Each unit's own mean rate in the untrained network of the same seed and wiring.
  Measured once before training, on 4 full-difficulty battery batches of 128 (generator
  seed 5), with the same measure the update uses.
- A point set point, not a band: firing returns to "a precise, cell-autonomous set
  point" in vivo (Hengen et al. 2016, Cell 165:180, checked). The tolerance comes from τ.
- Units below 0.01 at init have no set point (h stays 0).
- Nothing is tuned. The shuffled wiring gets its own set points the same way.

**Time constant.** τ = 1,000 optimizer steps.
- In the branch a session is one optimizer step, so the rule is 1,000× slower than a
  session.
- Biology: scaling takes 24-48 h (Turrigiano 1998), against task sessions of minutes
  to hours.
- Over a 16,000-step trunk this is 16 time constants, enough to settle. Fixed now, one
  setting.

**Scope.** All 92 regions, the trunk and every arm, identical (decision 3). Off (τ
unset) means bit-identical to the old code. Tested: a dry trunk with periodic checks
gives the same weights as the pinned d546508 code. The checks restore the RNG, so they
do not change training.

**Overnight diagnostic (exploratory, decision 4).**
- Seed 7, atlas v2, version A drive levels, the same trunk recipe as pilot stop 1.
- `--homeo-tau 1000 --check-every 1000 --battery-every 4000`.
- Logged at every check: a-c, all region rates and fractions active, the striatal rest
  and response, the chain, the dopamine responses, mean h per region, and the
  thalamic/GPi/SNr tract weights.
- Success (fixed): a, b and c pass at step 16,000, and the battery is ≥ 0.931 (within
  2 points of 0.951). Reported whatever the outcome. No pilot or main run follows.
- It runs from a separate pinned checkout, so later edits cannot reach it.

**Reviewer round on the design (2026-12-23): proceed.** Recorded before launch, as
asked:
1. **Check b is not evidence.** The rule drives each unit back to its starting rate on
   the same batch and measure that b uses, so a b pass is the rule working. The result
   rests on a (the chain responds), c (the dopamine nuclei respond enough) and the
   battery bar. The striatal gain fell 4× in stop 1, and holding mean rates does not
   obviously restore gains.
2. **Convergence.** A silent unit's h rises only at r0/τ per step, about 2.5e-4 for VA.
   Undoing stop 1's extra inhibition would take about 9,000 steps, and the chained
   integrators can oscillate slowly. If a or c fail while the rate error is still
   shrinking at step 16,000, the reading is "not converged within the trunk", not "the
   rule fails". A longer run would be a new decision for the user.
3. **Windup.** The learned bias has the same form as h and Adam can outrun h, so
   backprop could cancel it. The checks now log per region the mean h, mean |h|, max |h|
   and mean bias. States are kept at steps 4,000, 8,000 and 12,000, for timing.
4. **Biological basis.** The sources show slow homeostasis in cortex, striatum, the
   stomatogastric ganglion and spinal neurons. None shows it in GPi/SNr, VA or MD,
   where the rule has to act, so category 1 there is an extrapolation. Two choices are
   mine, not the user's wording:
   - each **unit**, not each region: Hengen's set point is per cell, and only per-unit
     regulation undoes the GPi split;
   - all 92 regions, read as "every core region".
5. **The −35-point battery loss** when GPi/SNr are lesioned does not separate drift
   from suppression: any long-silent region frees its downstream weights. It is
   removed as evidence for suppression, so the reading is "mixed", leaning on the GPi/SNr
   rate rise only.
6. **After the run**, no-training lesions on the new trunk test whether VA/MD reach
   cortex: VA+MD, GPi+SNr, and GPi+SNr+VA+MD. Passing a-c does not show this.
- Run: from a pinned checkout, output in the main tree's `_runs/stage4/homeo_diag_s7`
  (new directory), with STAGE4_DRY unset. Off is still bit-identical, re-tested after
  the logging change.

## Stage 4 — exploratory homeostatic trunk: result (2026-12-23, seed 7, τ 1000, one setting)

**Fixed criterion: FAILED** (check a). Exploratory, one seed; the battery passing does not offset a.

| step 16,000 | untrained s7 | pilot stop 1 | homeo trunk |
|---|---|---|---|
| a / b / c | pass | fail / fail / fail | **fail** / pass / pass |
| battery | — | 0.951 | 0.947 (bar 0.931) |
| VA_L / MD_L rate | 0.256 / 0.157 | 0 / 0 | 0.375 / 0.243 (overshoot) |
| striatal rest / response to +0.5 | — / 0.044 | 0.807 / 0.012 | 0.733 / 0.0175 |
| GPi_L / VA_L / MD_L chain | −0.041 / 0.072 / 0.031 | −0.003 / 0 / 0 | −0.007 / 0.007 / 0.003 |

- a never passed in 16 checks (closest at 8k: MD 0.003/0.005). VA/MD revived by step 3,000.
- Set-point error flat at ~0.20 from 9k (also on the r0 measure: 0.264 / 0.215 / 0.203 / 0.201 at
  4k/8k/12k/16k), so not "still converging"; mean |h| rises ~0.11 per 1,000 steps (2.35 at 16k;
  per-unit max up to 21.7 in Putamen_L). Learned biases stay small (≤ 0.19).
- **h set to 0** on the final trunk: battery 0.947 → 0.201; VA/MD_L silent; GPi 0.71/0.64, SNr
  0.87/0.85. The direction (GPi/SNr up, VA/MD silent, as in stop 1) shows that training keeps
  pushing toward the stop-1 state and h pushes back; the network now depends on h.
- **Silent units** (mean rate < 0.01 excluding the first 4 steps, as region_stats): GPi 17 and 19
  of 32, SNr 16 and 17 — the per-unit rule did not undo the GPi split. Over active units only the
  chain is larger (GPi_R −0.039, SNr_R −0.024), so silent output units explain much of the GPi/SNr
  shortfall. VA_L (32/32 active, 0.007) and MD_L (31/32, 0.003) are weak with no silent units: a
  gain loss downstream too. The largest single loss is the striatum's own response (×0.38).
- **Lesions, no training** (256 trials; homeo vs pilot trunk): intact 0.947 / 0.951; VA+MD 0.875 /
  0.947; GPi+SNr 0.835 / 0.596; GPi+SNr+VA+MD 0.868 / 0.947. With the rule, VA/MD carry task
  information to cortex (−7.2 points).
- Reading: the rule holds region means but neither unit rates nor gains. Trunk reuse as the pilot
  trunk: no (criterion failed; decision 5).
- Reviewer: round 1 revise (per-unit failure, floor, overshoot — addressed above); round 2
  **escalate**: a trunk-task fix changes the preregistered recipe and needs a training run outside
  the sanctioned set; the draft's own rule (option 1 only if a-c pass but the lesion costs nothing)
  does not hold; Pasupathy & Miller 2005 is reward-learned reversal, not instructed choice, so no
  source for instructed pre-training was found; a rule+task run would need a task-without-rule
  control and a pre-fixed lesion bar.
- Files: `_runs/stage4/homeo_diag_s7/` (trunk.jsonl, post/lesions.json, post/units.json);
  scripts `stage4_homeo_lesions.py`, `stage4_homeo_units.py`.

**Attempt 2 (per-region striatal bias), report only: not accepted.** The bias was one shared value
before. Per region: Caudate −1.75, Putamen −2.0, NAc −2.0. With the joint rule: rest 0.116, response
0.130 (×2.9 vs 0.046), but Putamen falls silent (min active 0.03), b fails in all 4 seeds, a fails
in seeds 1 and 2. Untrained acceptance would not address the post-training failure anyway.
