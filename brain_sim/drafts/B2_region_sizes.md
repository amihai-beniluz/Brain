# Draft B2 — region-size proportions (for the user's decision; nothing changed)

2026-12-23. One page. No model or atlas change is proposed here.

**Now:** every region has 32 units, so the 92 regions hold 2,944 units. Real regions
differ by about 10⁶×.

## Real neuron counts (adult human, both sides unless stated)

| region (our nodes) | neurons | source | confidence |
|---|---|---|---|
| whole brain | 86 × 10⁹ | Azevedo et al. 2009, J Comp Neurol 513:532 (abstract checked) | high |
| cerebral cortex, all | 16 × 10⁹ (Azevedo); 19-23 × 10⁹ (stereology) | Azevedo 2009; Pakkenberg & Gundersen 1997, J Comp Neurol 384:312 (checked) | high |
| one cortical node (PFC, M1, V1 …; 26 nodes) | about 10⁸-10⁹, by area | cortex total split by area; per-area counts not verified | low |
| cerebellum, all | 69 × 10⁹ (Azevedo); 101 × 10⁹ granule cells (stereology) | Azevedo 2009; Andersen, Korbo & Pakkenberg 1992, J Comp Neurol 326:549 (checked) | high |
| Purkinje cells | 30.5 × 10⁶ | Andersen 1992 (checked) | high |
| dentate nucleus | 5.0 × 10⁶ | Andersen 1992 (checked) | medium |
| hippocampus (one side, by field) | granule cells 15 × 10⁶, CA1 16 × 10⁶, CA3-2 2.7 × 10⁶, subiculum 4.5 × 10⁶ | West & Gundersen 1990, J Comp Neurol 296:1 (checked) | high |
| amygdala (one side) | 12.2 × 10⁶ | Schumann & Amaral 2005, J Comp Neurol 491:320 (checked) | high |
| mediodorsal thalamus (one side) | about 6 × 10⁶ (controls) | Neuroscience 2014, 279:253 (checked) | medium |
| striatum (caudate, putamen, NAc) | order 10⁸; exact totals not in any abstract | Kreczmanski et al. 2007, Brain 130:678 (paywalled, not read) | low |
| subthalamic nucleus | 2.7-5.5 × 10⁵ | Bokulić et al. 2021, Front Neuroanat (PMC8712451), range across studies incl. Hardman 2002 | medium |
| GPe, GPi | GPe has more neurons than GPi, STN or SNc in every species | Hardman et al. 2002, J Comp Neurol 445:238 (abstract checked; human counts not read) | ratio only |
| substantia nigra | 5.5 × 10⁵ pigmented, 2.6 × 10⁵ non-pigmented | Pakkenberg et al. 1991, JNNP 54:30 (checked) | high |
| dorsal raphe | 2.35 × 10⁵ | Baker, Halliday & Törk 1990, J Comp Neurol 301:147 (checked) | high |
| locus coeruleus | order 10⁴ per side; the number is not in the abstract | Mouton et al. 1994, J Chem Neuroanat 7:185 (abstract checked) | low |
| LGN | 0.6-1.2 × 10⁶ (old single-subject counts) | table in Dorph-Petersen et al. 2009 (PMC2832194) | low-medium |

Range: about 2 × 10⁴ (LC) to about 10⁹ (a large cortical area), so about 5 decades.
Several counts come from elderly brains, and methods differ, which accounts for the
spread between Azevedo and stereology.

## Options for scaling the 32 units

| option | rule | sizes | compute cost* | comment |
|---|---|---|---|---|
| 0. keep | 32 everywhere | 32 | 1× | what all results so far used |
| 1. linear | units ∝ neurons | LC 1 unit if cortex 50,000 | impossible | — |
| 2. log-compressed | 8 + 12·log₁₀(N / 2×10⁴) | 8 (LC) … about 64 (cortex) | about 4× padded, about 1.5× ragged | keeps the rank order |
| 3. power ¼ | ∝ N^0.25, scaled so LC = 8 | 8 … about 120 | about 14× padded | stronger contrast |
| 4. minimum + 2 tiers | 16 for nuclei below 10⁶, 32 for 10⁶-10⁸, 64 for cortex | 16 / 32 / 64 | about 4× padded | simplest. The 16-unit floor keeps "≥ 10 % active" meaningful (2 units) |

\* The tract tensor is now (edges × U × U) with one U for all regions. Mixed sizes
either pad to the largest U (cost about (U_max / 32)²) or need a block-sparse
("ragged") implementation, which is about one day of engineering and must reproduce
option 0 exactly.

**Cerebellum, separately.** It holds about 80 % of all neurons, almost all of them
granule cells. Two choices:
- (a) Size its nodes by Purkinje and nuclear counts (30 × 10⁶ and 5 × 10⁶). They then
  fall in the same tier as large subcortical nuclei.
- (b) Model the granule layer as a fixed, untrained random expansion feeding Purkinje
  units. This is the Marr-Albus expansion recoding (Marr 1969, J Physiol 202:437, PMID 5784296 checked;
  Albus 1971 not re-checked). It costs memory, not training. It is
  the biologically meaningful use of the cerebellum's numbers, and it bears directly
  on Stage 5 timing (draft B3).

Linear or log scaling with granule cells included would make the cerebellum dominate
every cost.

## Effect on existing results

- Every trained result (Stages 0-4) and the drive levels assume 32 units. Any option
  other than 0 is a new model version. It needs fresh battery baselines and drive
  levels, and the silence criteria (mean < 0.01, < 10 % active) re-checked.
  Comparisons across the change are not valid.
- The weight init uses √(units·(in-degree + 1)) and must use the source size. The
  divisive normalisation and the feed-forward-inhibition centring are per region, so
  they carry over.
- The shuffled-wiring control keeps each region's size, so the atlas-versus-shuffled
  comparisons stay well defined.
- Bigger cortex nodes would probably make the battery easier: more capacity where the
  battery already runs. The subcortical loop would stay small. Size alone does not
  address the pilot-stop-1 failure.

**Recommendation:** keep option 0 through Stage 4. If sizes change, use option 4 with
cerebellum choice (b), as a new atlas-model version at a stage boundary, with its own
baselines.
