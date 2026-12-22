# Draft B3 — Stage 5 (timing): mechanisms, atlas needs, blockers (for the user's decision)

2026-12-23, revised after one reviewer round (verdict: revise; points addressed).
Nothing was trained or changed. The activity and chain check you asked for came
first. It uses seed 7 untrained and the pilot-stop-1 trunk. Output:
`_runs/stage4/diag_stop1/b3_timing_chain.json` (mean change) and
`b3_timing_chain_abs.json` (per-unit change).

**Starting point.** Stage 1 failed interval reproduction (31 %): the network answers
after a fixed time.

## Activity (rate, fraction of units active)

| region | untrained L / R | after the trunk L / R |
|---|---|---|
| Pontine_Nuclei | 0.40 (0.94) / similar | 0.59 (0.62) / similar |
| Cerebellar_Ctx_Motor | 0.45 (0.84) / similar | 0.63 (0.78) / **(0.44 active)** |
| Inf_Olive | 0.42 (0.97) | 0.68 (**0.38**) |
| Dentate | 0.22 (1.00) / similar | 0.22 (0.81) / **0.033 (0.31), near silent** |
| Interposed_Fastigial | 0.38 (1.00) | **0.07** (0.94) |
| Thal_VL | 0.30 (0.88) | 0.22 (0.56) |
| Thal_VA / Thal_MD | 0.26 / 0.16 | **0.00 / 0.00** (MD_R 0.107) |
| Parietal_Assoc | 0.45 | 0.17 |
| SMA / Premotor / M1 | 0.45 / 0.45 / 0.47 | 0.56 / 0.55 / 0.61 |

Raphe was silent before training and is active after the trunk.

## Chain: +0.5 into the source (both sides); downstream change, steps 25-40

Two measures:
- the **mean** change, which feed-forward-inhibition centring removes on excitatory
  tracts by construction;
- the **per-unit** change (mean |Δ|), which sees patterns.

| link | untrained, mean / per-unit | trunk, mean / per-unit |
|---|---|---|
| Pontine → Cerebellar_Ctx_Motor (exc) | ≈ 0 / **0.056-0.093** | ≈ 0 / 0.060 (L), 0.017 (R) |
| Cerebellar_Ctx_Motor → Dentate (inh) | −0.082 / — | −0.017 / — |
| Dentate → Thal_VL (exc) | +0.020 / 0.050-0.067 | +0.018 / 0.032 (R only: Dentate_R, which drives Thal_VL_L, did not respond, being near silent) |
| Dentate → Red_Nucleus (exc) | small / 0.10-0.13 | small / 0.047 |
| SMA → M1, STN, Putamen (exc) | ≈ 0 / 0.07-0.09 | ≈ 0 / 0.013-0.026 |
| Thal_VL → M1 (exc) | ≈ 0 / 0.045-0.081 | ≈ 0 / 0.033-0.037 |
| Putamen → GPi → Thal_VA | −0.017 → +0.029 | −0.0014 → 0 |

**Reading.**
- Excitatory links do carry patterns. They carry no mean, by the model's
  construction. So they are not blockers.
- Training shrinks the responses 2.7-4.7× (Pontine 0.179 → 0.066, Dentate 0.315 →
  0.067, Putamen 0.051 → 0.012). Part of this is the divisive normaliser: its slope
  falls about 2.3× when a region's rate rises from 0.4 to 0.6, as most of these did.
  Dentate's fall at an unchanged rate fits fewer active units instead.

**Blockers after the trunk:**
- Thal_VA/MD silent;
- Dentate_R near silent;
- Interposed_Fastigial low (0.07);
- Inf_Olive at 38 % of units active (weak teaching signal);
- VTA's response flat. SNc is reduced but responsive (0.035/0.047, down from
  0.061/0.065).

## Candidate mechanisms

| mechanism | evidence (checked on PubMed) | model need | blocked by |
|---|---|---|---|
| **A. Cerebellar granule time code + climbing-fibre learning** | A large simulation in which granule subsets are active at different times. Its predictions were confirmed by cerebellar-cortex lesions (Medina et al. 2000, J Neurosci 20:5516). The time code is the model's assumption, not a recording. Cerebellar patients time poorly (Ivry & Keele 1989, J Cogn Neurosci 1:136; Ivry, Keele & Diener 1988, Exp Brain Res 73:167) | granule expansion (draft B2 choice b) and a climbing-fibre error rule: new mechanisms | Dentate_R, Interposed, Inf_Olive |
| **B. Cortico-striatal coincidence detection** | Matell & Meck 2004, Cogn Brain Res 21:139 (review and model) | cortex→striatum (exists); dopamine at reward | VA/MD silent; striatal gain down 4× |
| **C. Population clock in striatum / frontal cortex** | A striatal population code for time that scales with the interval (Mello, Soares & Paton 2015, Curr Biol 25:1113). Frontal responses scale in time; in RNN models the strength of external input sets the speed, i.e. the produced interval (Wang et al. 2018, Nat Neurosci 21:102). State-dependent networks (Buonomano & Maass 2009, Nat Rev Neurosci 10:113) | none new: recurrent cortex plus a tonic input setting speed, e.g. thalamic | VA/MD silent |
| **D. Dopamine sets clock speed** | SNc dopamine activation or suppression shifts timing judgments (Soares, Atallah & Paton 2016, Science 354:1273) | SNc→striatum modulation (exists) | SNc reduced but responsive: the weakest blocker |
| **E. Ramp to threshold** | Ramping before self-timed actions in rodent M2 (Murakami et al. 2014, Nat Neurosci 17:1574) | none new | none in activity |

## Recommendation

- Design no Stage 5 training until Stage 4's loop problem is settled. B and C depend
  on VA/MD, A on the cerebellar nuclei.
- **C is the cheapest first candidate:** no atlas change, and it tests the
  thalamic-input idea from Wang 2018 directly. E and D need nothing new either.
- A is the most specific to the atlas, but it is new model work. Plan it together
  with draft B2.
- **Task design**, following neuroscience:
  - interval reproduction with the trained and tested intervals kept apart (the
    Stage 1b generalisation problem);
  - scalar variability (error grows with the interval) as the signature to check;
  - lesion predictions taken from the studies above.
- The split "cerebellum for sub-second, striatum for suprasecond" is contested, and
  the model has no fixed mapping from its time steps to those ranges. So lesion
  predictions are stated per mechanism, not per time range.
- **Escalation item, for your decision only:** the zero-mean centring makes every
  mean-based chain check blind to excitatory links.
  - Changing it would be a model change affecting every earlier stage. README says
    both normalisers are needed to prevent saturation.
  - The exact zero-mean subtraction is an engineering choice (category 3), even though
    feed-forward inhibition itself is biological.
  - I do not propose changing it. I propose that chain checks also report the
    per-unit measure, as done here.
