# Draft B1 — forgetting baseline (for the user's decision; nothing run)

2026-12-22. One page. No training, model or atlas change is proposed here.

**Question.** How much does the current network forget when it learns task groups one
after another, and how many examples does each new group need? This is the reference
that every later "learns more, forgets less" feature (ROADMAP goal) is measured against.
It adds no feature, so it has no "without-feature" control. The controls are below.

**Network.** Atlas v2 with the Stage 4 drive levels (version A); the battery recipe of
the Stage 4 trunk (loss, readout, noise, optimizer). No plastic rule. Note: in the
pilot this recipe silenced Thal_VA/MD and the basal-ganglia chain (one seed). The
baseline measures the network as it is, so that will not block it. But per-block
activity checks (b) are logged so we can see whether forgetting goes with silence.

**Task order.** Four blocks from the existing 23-task battery, each task with its own
rule channel. So the network is told which task it is doing ("task-incremental", the
easiest setting):
1. Go family (6): go, rt_go, dly_go, anti, rt_anti, dly_anti
2. Decision family (10): the five DM and five Dly DM tasks
3. Match family (4): dms, dnms, dmc, dnmc
4. Added (3): interval, reversal, stop (interval stays descriptive, as in Stage 1)

There are two orders, 1-2-3-4 and 4-3-2-1. Counterbalancing order is standard in
interference studies. Each block trains until every task in it passes its Stage 1 bar
(`task_passes`) on two consecutive validations, capped at 6,000 steps. The Adam state is
reset and the warm-up schedule restarts at each block (fixed now, not tuned).

**Measures (fixed test sets, validation every 250 steps).**
- Accuracy matrix R[i, j]: block j's score after training block i.
- Forgetting of block j: its best score before the last block minus its final score
  (Chaudhry et al. 2018, ECCV). Backward transfer: the mean change on old blocks
  (Lopez-Paz & Ranzato 2017, NeurIPS).
- Examples to criterion for each block (steps × batch size), and the steps to leave the
  plateau (ROADMAP rule).
- Forward transfer: the examples to criterion for block k after blocks 1..k-1, against
  the same block learned from scratch.
- Savings: after block 4, relearn block 1; savings = 1 − (relearning examples / original
  examples) (Ebbinghaus's measure).
- Readout versus representation: refit only the M1 readout on block 1 after block 4
  (diagnostic, no network change). Recovery with a refit readout means the information
  is still there and only the readout drifted. This was hinted in Stage 1b.

**Controls.**
- **Shuffled wiring**, path-length matched (ROADMAP standard), same orders: does the
  atlas forget less?
- **Interleaved**: all four blocks mixed, the same total examples as the sequential run.
  This is the "no forgetting" reference (it is the trunk recipe).
- **From scratch, per block**: needed for forward transfer.
- No "rest" control is needed: our weights do not change without training. Animal
  studies need one because time alone causes forgetting there.

**Seeds.** 5 per arm, the same seeds in every arm.
- Atlas: 2 orders × 5 = 10 runs. Shuffled: 10. Interleaved: 5 atlas + 5 shuffled.
- From scratch: 4 blocks × 5 seeds, atlas only. The shuffled forward-transfer
  comparison is optional (+20 short runs).

**Time estimate (upper bound, to be replaced by a benchmark before any run).**
- Pilot trunk: 1.0 s per battery step at 6 threads. Assume about 3 s per step under
  7-way parallelism at 1 thread each.
- Sequential runs: at most 24,000 steps. Interleaved: at most 24,000. From scratch:
  at most 6,000.
- Total ≤ (20 + 10) × 24,000 + 20 × 6,000 = 840,000 steps → about 4.2 days on 7 slots.
- Early stopping at criterion should cut this, probably to 2-3 days. Stage 1 learned
  the full battery in about 16,000 steps.
- The readout refits and savings runs are short (under 0.3 days).

**How animal and human studies measure the same thing.**
- *Retroactive interference*: learn list A-B, then A-C, then test A-B. Compare with a
  group that does not learn the second list, and counterbalance the order (Barnes &
  Underwood 1959, J Exp Psychol 58:97). The same A-B/A-C design first showed
  catastrophic interference in networks (McCloskey & Cohen 1989, Psychol Learn Motiv 24).
- *Savings*: relearning is faster than first learning even when recall has failed
  (Ebbinghaus 1885; replicated by Murre & Dros 2015, PLoS One 10:e0120644).
- *Motor A-B-A paradigms*: learning task B soon after task A erases A's savings. With
  hours between them it does not (Brashers-Krug, Shadmehr & Bizzi 1996, Nature 382:252;
  Krakauer et al. 2005, J Neurosci 25:473). Our design has no consolidation interval.
  That is a known difference, and a candidate feature later.
- *Forward transfer*: monkeys learn each new problem of the same kind faster ("learning
  sets", Harlow 1949, Psychol Rev 56:51). This corresponds to our examples-to-criterion
  across blocks.
- *Synaptic substrate*: spines formed during learning survive new learning, and their
  loss tracks forgetting (Yang, Pan & Gan 2009, Nature 462:920). This is a reference for
  a later mechanism, not for this baseline.
- The battery's source also trained these tasks one after another, and used a
  continual-learning method for it (Yang et al. 2019, Nat Neurosci 22:297; abstract
  checked). Plain sequential training is expected to forget. The baseline measures how
  much.

**Pre-registration (if approved).** These are descriptive baselines, with no pass/fail
bar. The one test is atlas against shuffled on final mean forgetting: 10 against 10
runs, two-sided permutation test.
