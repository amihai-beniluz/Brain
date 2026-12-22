# Draft B1 — forgetting baseline (for the user's decision; nothing run)

2026-12-23, revised after one reviewer round (verdict: revise; all points addressed).

**Question.** How much does the network forget when it learns task groups one after
another, and how many examples does each new group need? This is the reference for
the ROADMAP goal ("learns more, forgets less"). It adds no feature, so it has no
without-feature control. In practice it is the without-feature arm of Stage 6.
Recommendation: approve the design now, and run it on whatever network enters
Stage 6. Stage 4 may still change the network (the homeostatic rule).

**Tasks and order.** Four blocks from the 23-task battery:
1. Go family (6)
2. Decision family (10)
3. Match family (4)
4. Added tasks: reversal and stop. Interval is trained but left out of every
   criterion and score, because it was never learned in Stage 1.

There are two orders, 1-2-3-4 and 4-3-2-1. Blocks differ in size and difficulty, so
two orders do not separate position from identity. A 4-order Latin square would, at
2× the cost. This limitation is stated rather than paid for.

**Rule cue.** Each task has its own rule-input channel. It is needed: go and anti use
the same stimuli. But a channel's input weights get no gradient while its task is not
trained (there is no weight decay), so each task keeps a few private parameters. The
measured forgetting is therefore a lower bound.
- Neuroscience uses the same set-up, cued task switching: an explicit cue for each
  task (Monsell 2003, Trends Cogn Sci 7:134).
- Interference studies with a context cue for each list (Barnes & Underwood 1959)
  are the closest sequential-learning analogue.

**Training per block.**
- The learning rate is held constant at the trunk's hold value, 3e-4. There is no
  warm-up restart, and the Adam state is kept across blocks.
- A fresh warm-up or an Adam reset would add optimizer-made forgetting. Both are
  method artifacts with no brain analogue (category 2), so they are avoided rather
  than reported.
- Shaping applies only to reversal and stop. Their ramp runs over the first 3,000
  steps of the block they first appear in.
- Criterion: every scored task in the block passes its Stage 1 bar (`task_passes`:
  0.95 for the Go family, 0.85 for the rest) on two consecutive validations. The
  block is capped at 6,000 steps.
- **A block that hits the cap** is recorded as not learned:
  - its examples-to-criterion is censored ("> 6,000"), and reported as the number of
    seeds that reached criterion plus the censored values;
  - its forgetting is reported but flagged, because forgetting of a block never
    learned is artificially small;
  - its savings and transfer are not computed.

**Measures** (fixed test sets, validation every 250 steps). Score = mean accuracy over
a block's scored tasks.
- Accuracy matrix R[i, j]: block j's score after training block i.
- Forgetting of block j = its best score before the last block minus its final score
  (Chaudhry et al. 2018, ECCV). Backward transfer = the mean final change on earlier
  blocks (Lopez-Paz & Ranzato 2017, NeurIPS).
- Examples to criterion (steps × 64 trials). Steps to leave the plateau: the first
  validation at which the block score has covered half the distance from its starting
  score to the bar. This is the Stage 1 "time to halfway" definition.
- Transfer: examples to criterion after earlier blocks, against the same block
  learned from scratch. This is our own definition, not Lopez-Paz's accuracy-based
  version.
- Savings: after the last block, relearn the first block. Savings = 1 − (relearning
  examples / original examples). This is Ebbinghaus's measure.
- Readout or representation? Refit only the M1 readout on block 1 after block 4, with
  a fixed data budget. Do the same on the untrained network and on the network before
  block 1, as references. Recovery above those references means the information
  survived and only the readout drifted.

**Controls.**
- **Shuffled wiring**, path-length matched, in the same orders.
- **Interleaved**: all blocks mixed, for as many steps as that seed's sequential run
  in order 1-2-3-4. This is the no-forgetting reference.
- **From scratch**: one block per run. The first block of each sequential order is
  already a from-scratch run, so only blocks 2 and 3 need new runs.
- No rest control: without weight decay the weights do not change unless trained.

**Seeds.** 5, the same in every arm.

**Pre-registration (if approved).**
- Test: final mean forgetting, atlas against shuffled.
- Two-sided permutation test, stratified by order, with the seed (averaged over both
  orders) as the unit. 5 against 5. α = 0.05.
- Minimum effect of interest: 5 points of forgetting. With 5 seeds only a large
  effect can be detected, which is stated.
- Everything else is descriptive.

**Time** (measured: 4.88 s per step with 7 runs in parallel at 1 thread each; HANDOFF
timing check).

| item | steps (upper bound) |
|---|---|
| sequential runs, atlas + shuffled, 2 orders × 5 seeds | 20 × 24,000 = 480,000 |
| interleaved, 2 wirings × 5 seeds | 10 × 24,000 = 240,000 |
| from scratch, blocks 2 and 3 (atlas) | 10 × 6,000 = 60,000 |
| savings relearning | 20 × 6,000 = 120,000 |
| validation every 250 steps | about +10 % |

That is about 990,000 steps, about **8 days** on 7 slots. Without the shuffled
interleaved arm and with the savings capped at 3,000 steps, it is about 6.5 days.
Block 4 may often hit its cap, so treat the upper bound as realistic. This is above a
5-day budget: the user decides the scope (for example, savings only for order
1-2-3-4).

**How animal and human studies measure this.**
- *Retroactive interference*: learn A-B, then A-C, then test A-B, against a group
  that does not learn the second list, with the order counterbalanced (Barnes &
  Underwood 1959, J Exp Psychol 58:97; PubMed checked). The same design first showed
  catastrophic interference in networks (McCloskey & Cohen 1989, Psychol Learn Motiv
  24:109; a book chapter, not on PubMed, not read).
- *Savings*: relearning is faster than first learning, even after recall has failed
  (Ebbinghaus 1885, a book, not read; replicated by Murre & Dros 2015, PLoS One
  10:e0120644, checked).
- *Motor A-B-A*:
  - Brashers-Krug, Shadmehr & Bizzi 1996 (Nature 382:252) reported that learning B
    soon after A erases A's savings, but not hours later.
  - Caithness et al. 2004 (J Neurosci 24:8662, checked) failed to replicate this.
  - Krakauer et al. 2005 (J Neurosci 25:473, abstract re-read) found resistance to
    interference only under conditions: at 24 h with washout blocks, or after doubled
    initial training.
  - So consolidation is contested. Our design has no consolidation interval.
- *Forward transfer*: monkeys learn each new problem of a kind faster ("learning
  sets", Harlow 1949, Psychol Rev 56:51, checked).
- *Substrate*, for later mechanisms: spines formed during learning survive new
  learning (Yang, Pan & Gan 2009, Nature 462:920, checked).
- The battery's source also trained these tasks one after another, and used a
  continual-learning method for it (Yang et al. 2019, Nat Neurosci 22:297; abstract
  checked).
