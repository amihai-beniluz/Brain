# Draft B2 — region-size proportions (for the user's decision; nothing changed)

2026-12-23, revised after one reviewer round (verdict: revise; points addressed).
Now: 32 units in every region (92 regions, 2,944 units).

**Premise and its biological basis.**
- A rate unit stands for a population, not a neuron. So it is not given that the
  number of units should follow the number of neurons.
- The defensible quantity is how many independent signals a region can carry. Neuron
  count is only a proxy for it.
- Every scaling rule below (log, power ¼, tiers) is an engineering choice with no
  biological derivation (category 3).
- Other multi-area models mostly use one size per area, or scale only the cortical
  areas. This is the usual practice, cited from general knowledge, not re-checked.

## Real neuron counts (adult human; per side where the model has L/R nodes)

| region | neurons | source (abstract checked on PubMed unless marked) | confidence |
|---|---|---|---|
| whole brain / cerebral cortex / cerebellum | 86 / 16 / 69 × 10⁹ | Azevedo et al. 2009, J Comp Neurol 513:532 | high |
| neocortex only (stereology) | 19-23 × 10⁹ | Pakkenberg & Gundersen 1997, J Comp Neurol 384:312 | high |
| one cortical node (26 nodes) | about 10⁸-10⁹ (cortex total split by area); no per-area count checked | — | low (it sets the top of every rule) |
| cerebellar granule / Purkinje / dentate (both sides) | 101 × 10⁹ / 30.5 × 10⁶ / 5.0 × 10⁶, i.e. about 2.5 × 10⁶ per dentate | Andersen, Korbo & Pakkenberg 1992, J Comp Neurol 326:549 (5 elderly men) | high (same source for all three) |
| hippocampus, one side | granule 15, CA1 16, CA3-2 2.7, subiculum 4.5 (× 10⁶) | West & Gundersen 1990, J Comp Neurol 296:1 | high |
| amygdala, one side | 12.2 × 10⁶ | Schumann & Amaral 2005, J Comp Neurol 491:320 | high |
| mediodorsal thalamus, one side | about 6 × 10⁶ (controls) | Neuroscience 2014;279:253 (Down syndrome vs controls; authors not recorded; Kreczmanski 2007 also counts MD, not read) | medium |
| striatum (caudate / putamen / NAc) | order 10⁸; no total in any abstract | Kreczmanski et al. 2007, Brain 130:678 (paywalled, not read) | low; sits on the 10⁸ tier boundary |
| STN, one side | 2.7-5.5 × 10⁵, range across studies | Bokulić et al. 2021, Front Neuroanat (PMC8712451) | medium |
| GPe, GPi | GPe > GPi ≈ STN ≈ SNc in every species | Hardman et al. 2002, J Comp Neurol 445:238 (human counts not read) | ratio only |
| substantia nigra (both sides) | 5.5 × 10⁵ pigmented + 2.6 × 10⁵ non-pigmented | Pakkenberg et al. 1991, JNNP 54:30 | high (sidedness assumed total) |
| dorsal raphe | 2.35 × 10⁵ | Baker, Halliday & Törk 1990, J Comp Neurol 301:147 | high |
| locus coeruleus, one side | order 10⁴ (number not in the abstract) | Mouton et al. 1994, J Chem Neuroanat 7:185 | low |
| LGN | 0.6-1.2 × 10⁶ (old single-subject counts) | table in Dorph-Petersen et al. 2009, Acta Neuropathol | low-medium |

Range: about 5 decades from LC to a large cortical area, and about 6.5 with the whole
cerebellum.

## Scaling options

Measured cost (HANDOFF Stage 0 timing, uniform sizes; s/step): 32 units 0.98, 64
units 2.65 (2.7×), 128 units 8.51 (8.7×). A 7-seed run costs about 10-11 h now.

| option | rule | sizes | padded cost (measured) | ragged cost (Σ U_src·U_dst on the real 237 edges) |
|---|---|---|---|---|
| 0. keep | 32 everywhere | 32 | 1× | 1× |
| 1. linear | ∝ neurons | — | impossible (LC 1 unit if cortex is 50,000) | — |
| 2. log | 8 + 12·log₁₀(N / 2×10⁴) | 8 … 64 | about 2.7× (padded to 64) | not computed: cortex near 60, so likely about 2-3× |
| 3. power ¼ | ∝ N^0.25, LC = 8 | 8 … 120 | about 8× | higher still |
| 4. tiers | 16 for nuclei below 10⁶; 32; 64 for cortex | 16 / 32 / 64 (3,312 units) | about 2.7× | **1.53×**, but a ragged implementation (about one day, must reproduce option 0 exactly) |

Other costs grow with size:
- the per-session plastic weights (B × K × U × U) in Stage 4;
- the memory for backprop through time.

## What changes besides sizes

**The shuffled control stops being matched.**
- A tract has U_src × U_dst weights.
- A degree-preserving shuffle that moves a cortex-to-cortex edge onto a nucleus
  changes the parameter count. That breaks the ROADMAP rule of the same number of
  units and connections.
- The shuffle would have to preserve the source and target size classes of each
  edge, or the total parameter count.

**Everything tuned at 32 units must be re-derived:**
- the init (true fan-in = the sum of source sizes, not U·(in-degree + 1));
- W_rec's 0.3/√U;
- the summed drive and modulatory gain, which grow with source size (large cortical
  sources would saturate the tanh gain, and LC at 16 units would weaken);
- the readout width (M1 at 64 changes readout capacity) and the 64-unit NAc value
  readout;
- the Stage 4 η and reward gain g;
- the drive levels;
- the silence criteria (with 16 units, 10 % means 2 units);
- the homeostatic set points.

Old checkpoints will not load. Lesion maps from Stages 1-4 cannot be compared across
the change. The atlas lives on master (`brain/`), so storing sizes there needs your
approval.

**Expected effect:** option 4 doubles cortex and halves most nuclei. The ROADMAP's
main problem is that subcortex does no work. Bigger cortex should make the battery
easier, and is expected to make the subcortical regions do **less**. Size does not
address pilot stop 1.

## Cerebellum, separately

It holds about 80 % of all neurons, almost all of them granule cells. Choices:
- (a) Size its nodes from the Purkinje and nuclear counts, which fall in the middle
  tier.
- (b) A fixed random granule expansion feeding the Purkinje units (Marr 1969, J
  Physiol 202:437, PMID 5784296, checked; Albus 1971 not re-checked).

(b) is a **new mechanism**, not a size choice. It belongs to Stage 5 (timing, draft B3)
and needs its own with/without and shuffled tests on at least 5 seeds.

## Recommendation

- Keep option 0 through Stage 4 and Stage 5. This agrees with the ROADMAP open
  question "before Stage 7".
- If sizes change later, test option 4 as a feature of its own: with and without
  sizes, against a size-matched shuffle, on at least 5 seeds, recorded as a failure if
  it does not help.
- Do it at the Stage 6/7 boundary, with your approval for the master change.
- Keep cerebellar choice (b) separate, inside Stage 5.
