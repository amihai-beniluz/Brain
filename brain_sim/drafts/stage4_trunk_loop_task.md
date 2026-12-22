# Stage 4 — the trunk has no task that needs the loop (decision 7; written risk analysis)

2026-12-23. No change is proposed for the current design. This is for the user's
decision.

**The risk.**
- Diagnostic iv: the trained trunk loses 0.4 points when the whole basal-ganglia loop
  is lesioned, so the battery does not use the loop.
- Backprop therefore has no reason to keep the loop working. Pilot stop 1 shows it
  re-purposed GPi/SNr to keep VA/MD silent.
- The homeostatic rule keeps the loop's units active. It does not make the loop useful:
  backprop could still disconnect VA/MD downstream. This is why the Thal→cortex weights
  are logged.

**How neuroscience handles it.**
- Animals are shaped on simple operant tasks before reversal or bandit tasks: lever
  pressing, then one fixed discrimination, then reversals.
- The pre-training is the same for every group. Its content (a fixed
  stimulus-response-reward rule) never includes the reversal being tested.
  Examples: serial reversal studies in rodents and monkeys, which first train a single
  discrimination to criterion; Izquierdo et al. 2017, Neuroscience 345:12 (review, PMID 26979052,
  title checked).

**Options compared.**

| option | what the trunk gets | does the loop carry load? | head start for A2 or A3 on reversal? |
|---|---|---|---|
| 0. Current | battery only | no (lesion −0.4 points) | none |
| 1. Fixed cued choice | sessions in the Stage 4 format with one fixed correct option per session, signalled by a visible cue (no reward needed to know it) | only if the loop becomes the route: not guaranteed, since cortex→M1 can solve it | equal for both arms, since both branch from one trunk. But both learn the choice readout, so reversal scores rise for both and the gap may shrink (ceiling) |
| 2. Fixed reward-learned choice, no reversal | sessions where the correct option is fixed for the whole session and learned only from reward (bandit without change points, p = 0.8 / 0.2) | more likely: reward→value→choice is the loop's job | A3's rule is off in the trunk, so neither arm uses its plastic rule; both learn the same in-trunk value readout. Still equal, but it pre-trains the within-session value learning that A2 (backprop only) uses for reversal, which helps A2 |
| 3. Option 1 + the homeostatic rule | as 1 | as 1, with the units kept active | as 1 |

**Assessment.**
- Option 1 is closest to animal shaping, and it holds back the reward contingency that
  reversal tests.
- Option 2 makes the loop more likely to be used. But it also trains, before the
  arms split, the very skill the arms are compared on (learning from reward within a
  session).
- Neither option guarantees that the loop is used. Only a lesion test after the trunk
  can show that: the loop lesion should cost points on the trunk's own choice task.
- If adopted, add it as a fixed, preregistered trunk check: "loop lesion costs ≥ X
  points on the trunk choice task", with X fixed before any run.

**Recommendation:** option 1 only if the homeostatic trunk passes a-c but the loop
lesion still costs nothing. Otherwise keep the trunk unchanged. Either way, this is a
design change that needs your decision before the second (last) pilot.
