# Brain — working agreement

## Experiment review

After every experiment result and before starting any run, call the `reviewer`
subagent. Address its issues. Report to the user only with its Hebrew summary,
or when it escalates.

Diagnostics that need no training and don't change the model
(decoding, lesions, re-evaluation) may run without asking the
user, if the reviewer approves. New training runs and fixes
need the user's decision.
## Roadmap

Follow `ROADMAP.md` (repo root): its stage order, its working rules
(shuffled-wiring and without-feature controls, ≥ 5 seeds, pre-registration in
HANDOFF.md, fixed bars, one branch per stage, master unchanged without
approval) and its open questions.
