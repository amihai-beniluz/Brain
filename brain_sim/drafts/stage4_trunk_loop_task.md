# Stage 4 — the trunk has no task that needs the loop (decision 7; written risk analysis)

2026-12-23, revised after one reviewer round (verdict: revise; points addressed). This
is for your decision. No change is made.

**The risk.**
- Diagnostic iv: lesioning the whole basal-ganglia loop costs the trained trunk only
  0.4 points, so the battery does not use the loop.
- Nothing in the loss keeps the loop working. In pilot stop 1, GPi/SNr output rose and
  VA/MD went silent. The cause reads as "mixed" on one seed.
- The homeostatic rule is designed to keep the loop's units active (the overnight run
  will show whether it does). It cannot make the loop useful: backprop could still
  disconnect VA/MD downstream. That is why the Thal→cortex weights are logged.

**How neuroscience handles it.** Animals are shaped before reversal or bandit tests.
The first discrimination is learned by trial and error from reward, and only later
reversed (Izquierdo et al. 2017, Neuroscience 345:12, review, title checked). Every
group gets the same pre-training.

**Options.**

| option | trunk gets | loop carries load? | effect on the comparison |
|---|---|---|---|
| 0. current | battery only | no | none |
| 1. instructed choice | sessions in the Stage 4 format; the correct option is shown by a visible cue | not guaranteed: cortex→M1 can solve it | equal for both arms. Trains the choice readout, so reversal scores may rise in both arms and the gap may shrink. Less like animal shaping (no reward learning) |
| 2. reward-learned fixed choice | sessions with a fixed correct option learned from reward | more likely | **trains scored content**: prob_reversal already includes sessions with 0 reversals, and the bandit is the second scored task. This is pre-training on the test, not shaping. Faithful to animal shaping, but not acceptable under the preregistration |

**Effects any loop-using trunk task has on preregistered quantities:**
- **Lesion bar:** A3's striatal-lesion deficit must exceed A2's by ≥ 5 points. A trunk
  task that loads the loop raises the lesion deficit in both arms, which can shrink
  that margin.
- **Dopamine/V in the trunk:** if the error signal and V run during option 1, reward
  becomes fully predicted, so the error signal sits near 0. The trunk would then learn
  its dopamine-nucleus and reward-input weights in that regime, shared by both arms
  but shaping what A3's rule later receives. If adopted, the error signal stays off in
  the trunk, as now.
- **Enough-sessions check and learning-speed reports:** they change meaning once the
  trunk contains sessions. A2's "< 2 points over the last 20 %" would then measure
  something that began before the branch.
- **Other wirings:** A1 (v0) and A4 (shuffled) need their own trunks. A "loop lesion
  costs ≥ X" trunk check must be defined for them too, or it cannot be identical
  across arms.
- **Decision 5:** a changed trunk means the overnight homeostatic trunk cannot serve
  as the pilot's trunk.

**Assessment.**
- Option 2 is ruled out: it trains scored content.
- Option 1 is safe for the preregistration but may not engage the loop. Only a lesion
  test after the trunk shows whether it does: "a loop lesion costs ≥ X points on the
  trunk choice task", with X fixed before any run.
- Recommendation: keep the trunk unchanged for the second (last) pilot, unless the
  homeostatic trunk passes a-c but the loop lesion still costs nothing. In that case,
  option 1 with that lesion check is the candidate, decided by you before the pilot.
