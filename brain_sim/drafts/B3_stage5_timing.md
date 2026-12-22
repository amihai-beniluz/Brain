# Draft B3 — Stage 5 (timing): mechanisms, atlas needs, blockers (for the user's decision)

2026-12-23. One page. No training, model or atlas change. The activity and chain check
asked for first was run without training, on seed 7 untrained and on the pilot-stop-1
trunk. Output: `_runs/stage4/diag_stop1/b3_timing_chain.json`.

**Starting point.** Stage 1 failed interval reproduction (31 %): the network answers
after a fixed time and does not time the interval.

## Activity and chain check (no training)

| region (L side) | untrained rate (fraction active) | after the trunk |
|---|---|---|
| Pontine_Nuclei | 0.40 (0.94) | 0.59 (0.62) |
| Cerebellar_Ctx_Motor | 0.45 (0.84) | 0.63 (0.78) |
| Inf_Olive | 0.42 (0.97) | 0.68 (**0.38**) |
| Vermis | 0.42 (0.97) | 0.69 (0.53) |
| Dentate | 0.22 (1.00) | 0.22 (0.81) |
| Interposed_Fastigial | 0.38 (1.00) | **0.07** (0.94) |
| Thal_VL | 0.30 (0.88) | 0.22 (0.56) |
| Thal_VA / Thal_MD | 0.26 / 0.16 | **0.00 / 0.00 (silent)** |
| SMA / Premotor / M1 | 0.45 / 0.45 / 0.47 | 0.56 / 0.55 / 0.61 |

Chain: a +0.5 input to the source, then the mean change downstream.

| injected into | untrained | after the trunk |
|---|---|---|
| Pontine_Nuclei → cerebellar cortex | < 0.005 (nothing) | nothing |
| Cerebellar_Ctx_Motor → Dentate (inhibitory) | −0.082; Thal_VL −0.036 | −0.017; VL nothing |
| Dentate → Thal_VL | +0.020 | nothing |
| Putamen → GPi → Thal_VA | −0.017 → +0.029 | nothing |
| SMA → anything | nothing | nothing |

**Reading.**
1. Excitatory links pass almost no mean signal. Feed-forward-inhibition centring sets
   every excitatory tract's mean to zero per target (a known artifact, category 2).
   Only inhibitory links (Purkinje→nucleus, striatum→GPi) and nonlinear effects carry a
   mean change. Excitatory tracts can still carry patterns across units; this check
   measures only the mean.
2. Training shrinks every response further: the self-response to +0.5 falls about 3×.
3. **Blockers** for timing:
   - Thal_VA/MD are silent (pilot stop 1);
   - Interposed_Fastigial is near silent (0.07);
   - Inf_Olive has 38 % of units active, which weakens any climbing-fibre teaching
     signal;
   - the excitatory mossy-fibre path (Pontine→cerebellar cortex) transmits no mean
     change;
   - Raphe is silent (only matters for serotonin-based timing accounts, not proposed).

## Candidate mechanisms

| mechanism | evidence (checked on PubMed) | atlas / model need | blocked by |
|---|---|---|---|
| **A. Cerebellar granule-cell time code + climbing-fibre learning** (sub-second) | Different granule cells are active at different times of the stimulus; lesions confirm (Medina et al. 2000, J Neurosci 20:5516). Cerebellar patients time poorly (Ivry & Keele 1989, J Cogn Neurosci 1:136; lateral vs medial dissociation, Ivry, Keele & Diener 1988, Exp Brain Res 73:167) | A granule expansion inside cerebellar cortex (draft B2 option b); a climbing-fibre error rule at parallel-fibre→Purkinje synapses; Pontine→granule mossy input (exists) | Inf_Olive partly silent; the excitatory pontine path transmits no mean |
| **B. Cortico-striatal coincidence detection** ("striatal beat frequency", seconds) | Matell & Meck 2004, Cogn Brain Res 21:139 (review/model) | Cortex→striatum inputs (added in atlas v2); dopamine at reward time (Stage 4) | VA/MD silent; striatal gain down 4× |
| **C. Population clock in striatum / frontal cortex** | Striatal population code for time that scales with the interval (Mello, Soares & Paton 2015, Curr Biol 25:1113). Frontal responses scale in time with the produced interval; in RNN models the degree of scaling is set by the strength of external input (Wang et al. 2018, Nat Neurosci 21:102). State-dependent networks (Buonomano & Maass 2009, Nat Rev Neurosci 10:113) | None new: recurrent cortex plus a tonic input that sets speed (e.g. from thalamus) | The thalamic input to frontal cortex (VA/MD) is silent |
| **D. Dopamine sets clock speed** | Activating or suppressing dopamine neurons shifts timing judgments (Soares, Atallah & Paton 2016, Science 354:1273) | Dopamine→striatum modulation (exists, Stage 4) | VTA's response is near zero after the trunk |
| **E. Ramp to threshold in premotor / SMA** | Ramping activity before self-timed actions in rodent M2 (Murakami et al. 2014, Nat Neurosci 17:1574) | None new | None in activity; SMA→anything transmits no mean |

## Recommendation

- **Do not design Stage 5 training until Stage 4's loop problem is resolved.** Four of
  the five mechanisms rely on regions or pathways that are silent or flat after the
  trunk.
- Mechanism C needs no atlas change and directly tests the thalamic-input idea (the
  Wang 2018 model). It is the cheapest first candidate once VA/MD stay active (e.g.
  under the homeostatic rule).
- Mechanism A is the most specific to the atlas, but needs model work: the granule
  expansion and the climbing-fibre rule. Plan it with draft B2.
- Task design must follow how neuroscience handles timing:
  - interval reproduction with the intervals trained and the intervals tested kept
    apart, to test generalisation (the Stage 1b problem);
  - scalar variability, where the error grows with the interval, as the signature to
    check;
  - lesion tests matched to the patient and animal studies above: the cerebellar
    lesion should affect sub-second timing, the striatal lesion should affect
    suprasecond timing.
- **Fix the excitatory mean-transmission artifact before Stage 5.** It affects every
  chain check. That is a model change and needs your decision.
