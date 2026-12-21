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

Follow `brain_sim/ROADMAP.md`: its stage order, its working rules
(shuffled-wiring and without-feature controls, ≥ 5 seeds, pre-registration in
HANDOFF.md, fixed bars, one branch per stage, master unchanged without
approval) and its open questions.

## Biological basis of fixes and task designs

Every proposed fix to the model must state one of:
1. the mechanism that prevents this problem in a real brain, with a source;
2. that the problem is an artifact of our method (e.g. backprop, rate units)
   with no brain analogue; or
3. that it is an engineering fix with no biological basis, labelled as such.

Every task design must state how neuroscience experiments handle the same
issue.

