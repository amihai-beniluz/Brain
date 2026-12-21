# Stage 3 closure package (2026-12-22)

## Summary: the decisions for you

Nothing in the atlas has been changed. Each proposal shows how many sources it rests on. **"1 abstract"** means one
abstract, with no full text read. Section 5 lists the few papers whose full text could change a decision.

**Decide now. These set the wiring Stage 4 starts from.**

| # | decision | my recommendation | evidence |
|---|---|---|---|
| D1 | Add the cortex -> striatum inputs: PFC -> Caudate, PFC -> Putamen, OFC -> Caudate, OFC -> NAc, Premotor -> Putamen, SMA -> Putamen | **add all six** | all A. PFC -> Caudate/Putamen and OFC -> NAc rest on 1 abstract each; Premotor/SMA -> Putamen rest on 1 abstract (Takada 1998). Their absence may explain why the basal ganglia did nothing in Stage 1 (dated correction) |
| D2 | Complete the basal ganglia loops: Caudate -> SNr, STN -> GPe, GPe -> GPi, SMA -> STN, NAc -> SNr, NAc -> GPe | **add all six** | all A. SMA -> STN, NAc -> SNr and NAc -> GPe rest on 1 abstract each. Needed for go/no-go selection and the hyperdirect stop route |
| D3 | How Stage 4 delivers the reward error: (i) an external dopamine signal, or (ii) computed in the circuit from dopamine neurons' inputs | **(ii)**, because the "dopamine does measurable work" test means more when dopamine neurons respond to their inputs. It can wait for the Stage 4 pre-registration | ROADMAP Stage 4 does not specify. Only if you pick (ii) do GPi -> Habenula (A, 2 sources), NAc -> SNc (A, 1 abstract) and Caudate -> SNc (A, 1 abstract) count as needed; until then they are listed as conditional |
| D4 | Habenula: remove NAc -> Habenula (U); add GPi -> Habenula (A); choose the sign of Habenula -> VTA from three options. (a) +1 (Dale). (b) Keep -1 as the net effect of LHb -> RMTg -> DA: an artifact of our method (type 2), because the model has no RMTg population. (c) Add an RMTg node | **remove + add; (b) unless D3 = (ii) and the error route matters, then (c)** | route A; sign of LHb rests on 1 abstract (Hong 2011) |
| D5 | Re-sign Amygdala -> VTA and Amygdala -> LC from +1 to -1 | **re-sign** | sign B, 1 abstract (Jongen-Relo 1998; brainstem injections, not at VTA or LC) |
| D6 | Remove the 11 edges with no supporting source, each with its paired addition | **remove, with the pairs**: Inf_Olive -> Vermis and Vermis -> Interposed (B, 1 abstract each), OFC -> Nuc_Basalis (B), GPi -> Habenula (A) | without the pairs, Vermis is isolated, and Habenula and Nuc_Basalis lose their only input |
| D7 | Stage 4 arms and seeds. Your three arms: original wiring, corrected wiring, corrected wiring + dopamine learning. ROADMAP's working rules also require a **path-matched shuffled-wiring arm** (with dopamine learning), a fourth arm. Fix the seed count, 5 or 7, in advance | **4 arms, 5 seeds**, fixed in the Stage 4 pre-registration. No extra seeds are added after seeing results | 4 arms × 5 seeds: about 4-5.5 days of training plus 1-1.5 days of evaluation. 3 arms × 5 seeds: about 3-4 days plus 1 day. 7 seeds: about 40% more. Up to about 2.5× more if true reversal needs long trials. Estimates, not measured (section 9). Dropping the shuffled arm would waive a working rule, and that would be recorded as your decision |

**Can wait until the stage that uses it:**
- **Stage 5:**
  - Interposed -> Inf_Olive: the nucleo-olivary arm of the olive error loop. Needed, A, 1 abstract.
  - Others optional.
- **Stage 6:** nothing in Stage 3 is needed. ROADMAP Stage 6 is short-term plasticity and BTSP. Hippocampal inputs and
  the Papez loop are optional.
- **The 34 cortico-cortical candidates.** If you decide them now, my recommendation is to add the 6 that are A-level
  with a strong pair between A areas (section 2c).
- New nodes, the diffuse modulatory design question, and record-only sign-level changes.

**Your two questions, one line each:**
- **Batch 2/3 count mismatch:** my arithmetic error in the report, not a misplaced edge. The totals were right. The
  current split is: dopamine A 5, B 2, C 1, not tested 1; basal ganglia A 18, B 3, U 3; cerebellum A 8, B 5, C 2,
  U 6.
- **GPi -> Thal_VL is more than a VLo naming issue.** Sakai 1996/2002 put pallidal terminals mainly in VApc and VLo
  (our Thal_VA), but also in VLc (our Thal_VL), with density falling from front to back. It is a weak real input
  ("A, weak"; optional).

**PFC -> Nuc_Basalis, checked against the locked table as you asked:**
- Our PFC row is 9, 9/46d, 9/46v, 46d, 46v and 10 (A), plus area 8 (C).
- Areas 9 and 10 extend onto the medial wall, which Ghashghaei & Barbas 2001 count as medial PFC, not lateral. The
  abstract does not say what rostral medial 9/10 send to the basal forebrain.
- So "contradicted" was too strong. It is now **U (no supporting source; the lateral part is contradicted, B)**, still
  a remove proposal.
- One more point: the Stage 1 lesion map found Nuc_Basalis carrying the Anti tasks (about 20 points, n = 1).
  Replacing its input with OFC -> Nuc_Basalis keeps it driven.

---

Evidence is in `brain/provenance.py` (`PROVENANCE`, `MISSING_PATHWAYS`, `_S`). Search queries are in
`brain_sim/stage3_search_queries/`. Cortical numbers come from `brain_sim/_runs/stage3/score_markov.json`
(sha256 dc5967c2…).

**Strength:** FLNe for cortico-cortical pairs (Markov 2014, Table S6). Subcortical sources give no quantitative
measure, so their strength is "none"; the source's own word ("dense", "minor") is quoted where there is one.

**Levels:**
- A = direct primate tracer.
- B = primate collation, a rodent tracer where primate data also exist, the LC rodent exception, or A evidence capped
  by a locked mapping row.
- C = rodent-only or cat-only fallback, a judgement, or a background statement only.
- U = no supporting source.

**Biological basis (CLAUDE.md):**
- Additions and removals match published primate anatomy (type 1, source per row).
- The four vermis joins in `builder.py` were an engineering fix (type 3).
- Option (b) for Habenula -> VTA is a method artifact (type 2).

## 0. Where Stage 3 stands

| part | connections | result |
|---|---|---|
| cortico-cortical (Markov) | 24 (12 testable) | 11 supported (1 weak-only), 1 indirect; 12 untestable (4 crossed, 8 target never injected) |
| subcortical, batches 1-4 | 90 | existence A 51, B 16, C 11, U 11, not tested 1 |

* **Subcortical sign levels,** after the transmitter search was written into the record: A 7, B 34, C 31, U 18.
* **Weak only:**
  - PFC->M1 "A, weak": its strongest A-area pair, 9->F1, is 4.5 × 10⁻⁵, and its strength comes from 8B, a C area.
  - V1->Parietal_Assoc.
  - STN->SNc.
  - M1->Caudate.
* **Graded territories, not conflicts:** GPi->Thal_VL and Interposed/Dentate->Thal_VA.
* **Mixed sign:** Amygdala->PAG. Raphe and VTA outputs are mixed by cell type.
* **Indirect:** V1->Temporal_Assoc stays, labelled "indirect via V2/V4/MT" (your decision). Habenula->VTA is
  "indirect via RMTg".

## 1. Removals (11, all U)

"Core effect" gives in-degree and out-degree before -> after, if all 11 are removed and nothing is added.

| edge | evidence | sources | strength | recommendation | affects Stages 4-6 | core effect |
|---|---|---|---|---|---|---|
| PFC->Nuc_Basalis | U: no supporting source; lateral part contradicted (B); medial 9/10 not addressed | 2 abstracts (Ghashghaei 2001, Mesulam 1984) | none | remove, **with OFC->Nuc_Basalis (B) added** | none planned. Stage 1: the Nuc_Basalis lesion cost about 20 points on the Anti tasks (n = 1), so this touches a pathway that did measurable work | Nuc_Basalis in 1 -> 0 unless a replacement input is added |
| Cerebellar_Ctx_Motor<->Vermis, Cerebellar_Ctx_Sensory<->Vermis (4 edges) | U; engineering join in `builder.py` (type 3) | none | none | remove, **with Inf_Olive->Vermis and Vermis->Interposed (B) added**. Proposal P1: describe the cerebellum as olive -> cortex -> nuclei -> output, with no cortico-cortical join | 5 (cerebellar timing) | Vermis in 2 -> 0, out 2 -> 0, so **it leaves the core** unless both pairs are added; Cerebellar_Ctx_Motor in 3 -> 2, out 2 -> 1; Cerebellar_Ctx_Sensory in 2 -> 1, out 2 -> 1 |
| Thal_VA->Thal_VL, Thal_VL->Thal_VA | U (two of the 12 promoted sign-0 edges) | none | none | remove | 4: a VA/VL shortcut mixes basal ganglia and cerebellar thalamic channels | Thal_VA in 3 -> 2, out 3 -> 2; Thal_VL in 4 -> 3, out 2 -> 1 |
| Dentate->TRN, TRN->Dentate | U (searches recorded) | none | none | remove | 5 | Dentate in 2 -> 1, out 3 -> 2; TRN in 4 -> 3, out 4 -> 3 |
| Nuc_Accumbens->Habenula | U; the atlas lists glutamate for a striatal source | none | none | remove, **with GPi->Habenula (A) added** | 4 under D3 (ii) | Habenula in 1 -> 0; NAc out 2 -> 1 |
| Nuc_Basalis->RF | U (primate and rodent searches recorded) | none | none | remove | none planned | RF in 5 -> 4 |

* Raphe->RF was U before review. It is now C (rodent only, Vertes 1994), so it is kept.
* **Doubtful but supported, kept unless you decide otherwise:**
  - PFC->Amygdala, C: lateral PFC is negative (Ghashghaei 2002), and the medial area is unknown. An option is to
    replace it with Cingulate->Amygdala (B).
  - M1->Caudate, "A, weak".
  - Putamen->SNc, A, limited to a ventral compartment.

## 2. Additions

**Core effect, for every addition in 2a and 2b:**
- Both endpoints are already core nodes, so no node enters or leaves the core.
- Every addition changes the core edge set, and so the core fingerprint.
- The only membership effect is Vermis. It stays in the core only if Inf_Olive->Vermis or Vermis->Interposed is added
  when the vermis joins are removed.

### 2a. Needed for a planned stage

| edge | level | sources | strength (source word) | recommendation | stage and reason |
|---|---|---|---|---|---|
| PFC->Caudate | A | 1 abstract (Selemon & Goldman-Rakic 1985) | "longitudinal strip" | add (D1) | 4: corrected wiring; M1 is now the striatum's only neocortical input |
| PFC->Putamen | A | 1 abstract (Selemon 1985) | as above | add (D1) | 4 |
| OFC->Caudate | A | 2 (Haber 1995; Selemon 1985) | none | add (D1) | 4: value input to the striatum |
| OFC->Nuc_Accumbens | A | 1 abstract (Haber 1995) | none | add (D1) | 4 |
| Premotor_Ctx->Putamen | A | 1 abstract (Takada 1998) | none | add (D1) | 4: action selection |
| SMA->Putamen | A | 1 abstract (Takada 1998) | none | add (D1) | 4 |
| Caudate->SNr | A | 2 (Hedreen & DeLong 1991; Parent 1984) | "substantial" | add (D2) | 4: direct pathway from the associative striatum |
| STN->GPe | A | 2 (Sato 2000; Shink 1996) | none | add (D2) | 4: indirect-pathway loop |
| GPe->GPi | A | 2 (Hazrati 1990; Sato 2000) | none | add (D2) | 4: indirect pathway |
| SMA->STN | A | 1 abstract (Nambu 1996) | none | add (D2) | 4: hyperdirect stop route |
| Nuc_Accumbens->SNr | A | 1 abstract (Lynd-Balta & Haber 1994) | none | add (D2) | 4 |
| Nuc_Accumbens->GPe | A | 1 abstract (Haber 1990) | none | add (D2) | 4 |
| GPi->Habenula | A | 2 (Parent 1981; Hong 2008) | none | add (D4) | 4 under D3 (ii); also the replacement input for Habenula |
| Nuc_Accumbens->SNc | A | 1 abstract (Lynd-Balta 1994) | "much of pars compacta" | add if D3 = (ii) | 4 under D3 (ii): ventral striatum drives dopamine neurons |
| Caudate->SNc | A | 1 abstract (Hedreen 1991) | "portions of pars compacta" | add if D3 = (ii) | 4 under D3 (ii): striato-nigro-striatal loop |
| Interposed_Fastigial->Inf_Olive | A; sign -1 (rat nucleo-olivary GABA, Schwarz 1997, C) | 1 abstract (Gonzalo-Ruiz 1990) | none | add (Stage 5) | 5: ROADMAP names olive error signals; the olive now has no cerebellar input |
| Inf_Olive->Vermis | B | 1 abstract (Brodal 1981) | none | add with the vermis removals (D6) | keeps Vermis in the core |
| Vermis->Interposed_Fastigial | B | 1 abstract (Haines 1991) | none | add with the vermis removals (D6) | keeps Vermis in the core |
| OFC->Nuc_Basalis | B | 2 (Ghashghaei 2001; Mesulam 1984) | none | add with the PFC->Nuc_Basalis removal (D6) | keeps Nuc_Basalis driven (Stage 1 Anti finding) |

### 2b. Optional

| edge | level | sources | strength | recommendation | stage effect |
|---|---|---|---|---|---|
| Amygdala->Putamen | A | 1 abstract (Parent 1983) | "moderate" | optional | 4 |
| Amygdala->Caudate/Putamen (ventral) | B | 1 abstract (Fudge 2002) | none | hold | 4 |
| Cingulate->Nuc_Accumbens, Cingulate->Caudate/Putamen | B | 1 abstract each (Haber 1995; Selemon 1985) | none | hold | 4 |
| Temporal_Assoc->Caudate/Putamen | C | 1 abstract (Selemon 1985) | none | hold | none |
| GPe->Putamen | A | 2 (Parent 1983; Sato 2000) | "moderate" | optional | 4 (pallidostriatal feedback) |
| GPe->Caudate | B | 1 abstract (Sato 2000) | "16%" | hold | 4 |
| SNr->Thal_MD | B | 1 abstract (Ilinsky 1985) | none | hold | none |
| GPi->Thal_VL | A, weak | 3 (Sakai 1996, 2002; Sidibe 1997) | "minor" | optional | 4 (graded territory) |
| Interposed_Fastigial/Dentate->Thal_VA | B, weak | 1 abstract (Sakai 1996) | "minor" | hold | 5 |
| VTA->M1 | A, minor | 1 abstract (Williams 1998) | "lesser source" | hold | 4 |
| VTA->Cingulate | B | 1 abstract (Williams 1998) | "more robust" | optional | 4 |
| SNc->PFC | C | 1 abstract (Williams 1998) | none | hold | 4 |
| Interposed_Fastigial->Thal_VL | A | 2 (Asanuma 1983; Gonzalo-Ruiz 1990) | "dense" | optional (Dentate->Thal_VL already carries this channel) | 5 |
| SMA->Pontine_Nuclei | A | 1 abstract (Schmahmann 2004) | none | optional | 5 |
| Interposed_Fastigial->Pontine_Nuclei | A | 1 abstract (Gonzalo-Ruiz 1990) | none | optional | 5 |
| SMA->Red_Nucleus | A | 1 abstract (Burman 2000) | none | hold | 5 |
| Cingulate->Red_Nucleus, Parietal->Red_Nucleus, PFC->Red_Nucleus | B, B/C, C | 1 abstract (Burman 2000) | none | hold | none |
| Hippocampus->Thal_Ant | A | 1 abstract (Carmichael & Price 1995) | none | optional | 6 (not required by ROADMAP) |
| Thal_Ant->Hippocampus | B (may end in presubiculum) | 1 abstract (Amaral & Cowan 1980) | none | hold | 6 |
| LC->Hippocampus, Raphe->Hippocampus, VTA->Hippocampus, Amygdala->Hippocampus, RF/PAG->Hippocampus | A | 1 abstract (Amaral & Cowan 1980) | none | optional | 6 |
| Nuc_Basalis->Hippocampus | B | 1 abstract (Amaral & Cowan 1980) | none | optional | 6 |
| PFC->Locus_Coeruleus | B | 2 (Arnsten 1984; Chiba 2001) | "densest medial to LC" | **optional, recommended**: LC's only atlas input is the amygdala (ROADMAP's example) | arousal; the Stage 1 amygdala-LC chain |
| Vermis->LC, Interposed/Dentate->LC, RF->LC | B, rodent only (LC exception) | 1 full text (Schwarz 2015) | ">1% of input" class | hold | none |
| Amygdala->Nuc_Basalis | B | 1 abstract (Price 1981) | "heavy" | optional | none |
| Amygdala->Raphe | A | 1 abstract (Price 1981) | none | hold | none |
| OFC->PAG | A | 1 abstract (An 1998) | none | hold | none |
| Cingulate->PAG, Cingulate->Amygdala, Cingulate->Raphe/LC | B | 1 abstract (An 1998); 2 (Carmichael 1995, Chiba 2001); 1 abstract (Chiba 2001) | none | hold | none |
| Habenula->RF | A | 1 abstract (Warren 2023) | none | hold | none |
| Temporal_Assoc->TRN | B | 1 abstract (Webster 1993) | none | hold | none |
| LC, Raphe, Basalis -> other cortex | see the grid in section 6 | | | design question | none planned |

### 2c. Cortico-cortical candidates (34), by strongest FLNe

None is needed for a planned stage. All matter for Stage 7, where the comparison wiring is shuffled from the chosen
atlas.

* **"strongest A-area pair":** the strongest pair in which both areas are A in the locked table.
* **"ms" = mapping-sensitive.**
* **"rev" = the reverse direction is already in the atlas.**
* **Recommendation rule:** add if the level is A, the edge is not ms, and the strongest A-area pair is ≥ 10⁻² (Markov's
  "strong" class); otherwise hold. This rule was chosen at closure, after the data were seen. It is a recommendation,
  not a pre-registered bar. OFC->Premotor only just passes (0.0124).
* **Caveat:** in Markov's data, 91% of non-atlas pairs with ≥ 3 testable pairs pass the presence rule, so "present" is
  weak evidence on its own.
* Every addition changes the core fingerprint, not its membership.

| # | edge | strongest FLNe (pair) | strongest A-area pair | pairs | frac ≥ 10⁻⁴ | level | ms | rev | recommendation | stage effect |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | SMA->Premotor_Ctx | 0.34 (F3->F2) | 0.34 (F3->F2) | 8 | 0.75 | A |  |  | **add** (A, strong A-area pair) | 4 (motor hierarchy; action selection), 7 |
| 2 | M1->Parietal_Assoc | 0.34 (F1->5) | none | 4 | 1.00 | B | **ms (primary only)** |  | hold (mapping-sensitive) | 7 |
| 3 | OFC->PFC | 0.21 (14->10) | 0.21 (14->10) | 42 | 0.86 | A |  | rev | **add** (A, strong A-area pair) | 7 |
| 4 | S1->Premotor_Ctx | 0.2 (2->F5) | 0.0058 (3->F2) | 12 | 0.58 | A |  |  | hold | 4 (motor hierarchy; action selection), 7 |
| 5 | Wernicke->Parietal_Assoc | 0.16 (TPt->7A) | none | 8 | 0.62 | B |  |  | hold | 7 |
| 6 | M1->Premotor_Ctx | 0.16 (F1->F2) | 0.16 (F1->F2) | 4 | 0.75 | A |  | rev | **add** (A, strong A-area pair) | 4 (motor hierarchy; action selection), 7 |
| 7 | Premotor_Ctx->PFC | 0.15 (F7->8B) | 0.055 (F7->9/46d) | 35 | 0.69 | A |  | rev | **add** (A, strong A-area pair) | 4 (motor hierarchy; action selection), 7 |
| 8 | Premotor_Ctx->S1 | 0.14 (F5->2) | none | 5 | 0.60 | B |  |  | hold | 7 |
| 9 | Cingulate->Premotor_Ctx | 0.14 (24d->F2) | none | 36 | 0.58 | B |  |  | hold | 4 (motor hierarchy; action selection), 7 |
| 10 | OFC->Premotor_Ctx | 0.13 (12->ProM) | 0.012 (12->F7) | 24 | 0.62 | A |  |  | **add** (A, strong A-area pair) | 4 (motor hierarchy; action selection), 7 |
| 11 | S1->M1 | 0.12 (2->F1) | 0.12 (2->F1) | 3 | 1.00 | A |  |  | **add** (A, strong A-area pair) | 4 (motor hierarchy; action selection), 7 |
| 12 | Broca->PFC | 0.12 (45B->8m) | 0.082 (44->9/46v) | 21 | 0.81 | B |  |  | hold | 7 |
| 13 | Premotor_Ctx->Parietal_Assoc | 0.12 (F2->5) | none | 20 | 0.55 | B |  |  | hold | 7 |
| 14 | Cingulate->Parietal_Assoc | 0.092 (23->7A) | none | 36 | 0.53 | B |  |  | hold | 7 |
| 15 | Premotor_Ctx->Cingulate | 0.081 (F7->24c) | none | 5 | 1.00 | B |  |  | hold | 7 |
| 16 | SMA->PFC | 0.066 (F6->8B) | 0.0097 (F6->9/46d) | 14 | 0.71 | A |  | rev | hold | 4 (motor hierarchy; action selection), 7 |
| 17 | SMA->Parietal_Assoc | 0.045 (F3->5) | none | 8 | 0.75 | B |  |  | hold | 7 |
| 18 | PFC->Cingulate | 0.043 (8B->24c) | none | 10 | 0.70 | B |  | rev | hold | 7 |
| 19 | PFC->Parietal_Assoc | 0.038 (8B->7m) | none | 40 | 0.53 | B |  | rev | hold | 7 |
| 20 | S1->Parietal_Assoc | 0.036 (2->5) | none | 12 | 0.42 | B | **ms (sensitivity only)** |  | hold (mapping-sensitive) | 7 |
| 21 | Broca->Premotor_Ctx | 0.035 (45A->F7) | 0.035 (45A->F7) | 12 | 0.58 | B |  |  | hold | 7 |
| 22 | PFC->Temporal_Assoc | 0.032 (10->STPr) | none | 50 | 0.56 | B | **ms (primary only)** | rev | hold (mapping-sensitive) | 7 |
| 23 | Temporal_Assoc->V1 | 0.027 (TEO->V1) | none | 14 | 0.86 | B |  | rev | hold | 7 |
| 24 | Parietal_Assoc->Cingulate | 0.026 (5->24c) | none | 10 | 0.80 | B |  |  | hold | 7 |
| 25 | OFC->Temporal_Assoc | 0.017 (12->STPr) | none | 30 | 0.53 | B | **ms (primary only)** |  | hold (mapping-sensitive) | 7 |
| 26 | OFC->S1 | 0.0076 (OPRO->2) | 0.0062 (12->2) | 6 | 0.67 | A |  |  | hold | 7 |
| 27 | Broca->Temporal_Assoc | 0.0065 (45B->TEpd) | none | 15 | 0.53 | B |  |  | hold | 7 |
| 28 | Wernicke->PFC | 0.0052 (PBc->8m) | none | 14 | 0.57 | B |  |  | hold | 7 |
| 29 | Entorhinal_Ctx->Parietal_Assoc | 0.0044 (ENTORHINAL->7A) | none | 4 | 0.50 | B | **ms (primary only)** |  | hold (mapping-sensitive) | 7 |
| 30 | Entorhinal_Ctx->Temporal_Assoc | 0.0039 (ENTORHINAL->STPr) | none | 5 | 0.60 | B | **ms (primary only)** | rev | hold (mapping-sensitive) | 7 |
| 31 | Broca->Parietal_Assoc | 0.0027 (44->7B) | none | 12 | 0.50 | B | **ms (primary only)** |  | hold (mapping-sensitive) | 7 |
| 32 | Entorhinal_Ctx->Premotor_Ctx | 0.0022 (ENTORHINAL->ProM) | none | 4 | 0.50 | B |  |  | hold | 7 |
| 33 | S1->Cingulate | 0.0022 (2->24c) | none | 3 | 0.67 | B |  |  | hold | 7 |
| 34 | Aud_Cortex->Parietal_Assoc | 0.0014 (LB->7B) | none | 12 | 0.42 | B | **ms (sensitivity only)** |  | hold (mapping-sensitive) | 7 |

## 3. Sign changes (these change the wiring)

| edge | atlas | proposed | evidence (sign level; sources) | recommendation | affects |
|---|---|---|---|---|---|
| Amygdala->VTA | +1 (Glu) | -1 | about 30-50% of central-nucleus brainstem projection cells are GAD67+ (B; 1 abstract, Jongen-Relo 1998; injection not at VTA) | re-sign (D5) | **4**: sign of the amygdala drive on dopamine |
| Amygdala->Locus_Coeruleus | +1 | -1 | as above (B; 1 abstract) | re-sign (D5) | the Stage 1 amygdala-LC chain; arousal |
| Amygdala->PAG | +1 | mixed: CeA partly GABA, basal nucleus Glu | B; 3 abstracts (Price 1981, An 1998, Jongen-Relo 1998) | keep +1 with the "mixed" flag; a real fix needs a split amygdala (section 4) | none planned |
| Habenula->VTA | -1 (Glu) | (a) +1; (b) keep -1, a type 2 method artifact (no RMTg population); (c) RMTg node | LHb glutamatergic (B; 1 abstract, Hong 2011); route LHb -> RMTg -> DA (A) | D4 | **4** under D3 (ii) |
| Habenula->Raphe | -1 (Glu) | same three options | LHb glutamatergic (B; 1 abstract, Hong 2011); the edge itself is rodent only (C; 1 abstract, Herkenham 1979) | follow D4 | none planned |
| Nuc_Accumbens->Habenula | +1 (Glu) | -1 if kept | striatal projection neurons GABAergic (B; Kita 2006, 1 abstract) | moot if removed | 4 |
| Interposed_Fastigial->Inf_Olive (new) | — | -1 | rat nucleo-olivary GABA (C; 1 abstract, Schwarz 1997) | -1 | 5 |

### 3a. Transmitter search for every C or U sign (record-only changes, now in `provenance.py`)

* Before the search there were 55 C/U signs. Six rose to B, leaving 49.
* The queries are in `brain_sim/stage3_search_queries/` (tx.json, tx2.json).
* These change sign *levels* in the record. They do not change the atlas sign, except where section 3 says so.

| class | edges | result | sign level now |
|---|---|---|---|
| cortical output to subcortex (M1 ×8, PFC ×5, OFC, S1->VPL, V1 ×2) | 17 | macaque VGluT1 terminals in STN (Mathai 2015) and in motor thalamus (Albaugh 2021) | **M1->STN, M1->Thal_VL: B**; the other 15 stay C (by class) |
| thalamocortical (Thal_VA ×2, Thal_VL, Thal_Ant, Thal_MD ×2, LGB, MGB, VPL) | 9 | no primate VGluT2 source names these nuclei; mouse MD is VGLUT2 (Zhao 2026, not added); Jones 2001 core/matrix names no nuclei in its abstract | C |
| Purkinje -> deep nuclei | 2 | macaque Purkinje cells GAD+ (Crook 2007, collaterals in cortex); gabazine in monkey dentate raises firing (Uematsu 2022) | **B** |
| SNr -> Thal_VA | 1 | no primate source found | C |
| deep nuclei -> red nucleus | 2 | rat: lateral-nucleus terminals in parvocellular RN carry glutamate (Schwarz 1997) | Dentate->RN **C** (rodent); Interposed->RN **C** (judgement) |
| climbing and mossy fibres (IO ×2, Pontine -> cerebellar cortex) | 3 | nothing citable | U |
| Red_Nucleus->Inf_Olive | 1 | Ruigrok 2023 found, not read | U |
| hippocampal outputs (-> NAc, Mammillary, Septal) | 3 | mouse: mainly glutamatergic, plus a SOM+ GABA projection to medial septum (Kinney 2025) | C |
| Septal->Hippocampus | 1 | rat: 23-77% ChAT+ (Amaral & Kurz 1985) | **C for the cholinergic part**; the rest is not shown |
| Mammillary->Thal_Ant, PAG->RF, RF->Thal_MD | 3 | nothing citable | U |
| VTA->RF, Raphe->RF, Nuc_Basalis->RF | 3 | cell types mixed or unknown | U |
| Amygdala -> NAc, VTA | 2 | monkey BLA projection neurons CaMKII+ pyramidal (McDonald 2021; a proxy marker); CeA brainstem projection partly GAD67+ (Jongen-Relo 1998) | **B** |
| edges proposed for removal (vermis ×4, Thal_VA<->VL, Dentate<->TRN) | 8 | not searched (removal proposed) | U |

## 4. New nodes (outside Stage 3)

| node | why | level | recommendation | affects |
|---|---|---|---|---|
| RMTg (GABA) | LHb -> RMTg -> DA is the primate route | A (route) | only if D4 = (c) | 4 |
| CM/PF (intralaminar thalamus) | GPi -> CM/PF (Sidibe 1997). The thalamostriatal input, the striatum's second major input, was not searched | A (input side only) | search thalamostriatal input in the Stage 4 pre-registration; decide then | 4 |
| CL | each deep cerebellar nucleus -> CL (Asanuma 1983) | A | hold | 5 |
| NRTP | dentate and interposed -> NRTP (Stanton 2001) | A | hold; consider for Stage 5 if the cerebellar loop is the timing mechanism | 5 |
| Superior colliculus, zona incerta | -> lateral MD (Erickson 2004) | A | hold | none |
| Split amygdala (CeA vs BLA) | opposite transmitters (sections 3, 3a) | B | hold; D5 is the cheaper fix | 4 |

## 5. Single-abstract proposals and full-text checks

**Every proposal in the tables above shows its source count, and "1 abstract" marks those resting on one.** Most
level-A grades here rest on abstracts.

* **Open access checked:** Europe PMC was checked for all single-source A papers, 23 in all.
  - Read in full: Schwarz 2015.
  - Free to read but blocked to automated fetching: Price & Amaral 1981 and Nambu 1996 (J Neurosci; PMC served only
    the abstract, the publisher returned 403), and Lévesque 2005 (PNAS; a bot check). **You can open these.**
  - Not open access: the other 19. They are Williams 1998, Stanton 1980, Burman 2000, Aggleton 2005, Rosene 1977,
    Lysakowski 1988, Porrino 1982, Vann 2007, Mesulam 1984, An 1998, Giguère 1988, Williamson 1993,
    Darian-Smith 1999, Conley 1990, Warren 2023, Künzle 1975, Sato 2000, Friedman 2002 and Parent 1983.
* **Recommended additions resting on one abstract:**
  - PFC->Caudate and PFC->Putamen (Selemon 1985);
  - OFC->NAc (Haber 1995);
  - Premotor/SMA->Putamen (Takada 1998);
  - SMA->STN (Nambu 1996);
  - NAc->SNr, NAc->SNc (Lynd-Balta 1994) and NAc->GPe (Haber 1990);
  - Caudate->SNc (Hedreen 1991);
  - Interposed->Inf_Olive (Gonzalo-Ruiz 1990);
  - Inf_Olive->Vermis (Brodal 1981) and Vermis->Interposed (Haines 1991).

**The few papers whose full text would change a decision (for you to try to get):**

| paper | open? | what to look for | decision it settles |
|---|---|---|---|
| Jongen-Rêlo & Amaral 1998, Eur J Neurosci 10:2924 | no | the brainstem injection sites: did any include VTA, LC or PAG? | D5 (re-sign Amygdala->VTA and ->LC) |
| Ghashghaei & Barbas 2001, Neuroscience 103:593 | no | do rostral medial areas 9/10 project to the basal forebrain? | PFC->Nuc_Basalis: remove or keep |
| Hong et al. 2011, J Neurosci 31:11457 | J Neurosci, free after 6 months | any direct LHb terminals on dopamine neurons, and the fraction that are glutamatergic | D4 (Habenula sign) |
| Selemon & Goldman-Rakic 1985, J Neurosci 5:776 | J Neurosci, free | which frontal areas were injected (9/46 vs 8) | D1: whether PFC->striatum rests on A or C areas |
| Lynd-Balta & Haber 1994, J Comp Neurol 345:562 | no | NAc terminals in SNc vs SNr | D2/D3 |

## 6. Grid: LC, raphe and nucleus basalis -> cortex and hippocampus (your named check)

Each cell gives: in atlas (level) / found (level, source) / searched, not found / background only.

| target | Locus_Coeruleus | Raphe | Nuc_Basalis |
|---|---|---|---|
| PFC | in atlas (A, Porrino 1982) | in atlas (A, Porrino 1982) | in atlas (B, Ghashghaei 2001) |
| OFC | searched: orbital injections label "dorsolateral pontine tegmentum", LC not named (Porrino 1982) | found A (Porrino 1982) | found B (Ghashghaei 2001; row cap) |
| Cingulate | found B (Porrino 1982) | found B (Porrino 1982) | found C (Ghashghaei 2001 "medial"; mapping judgement) |
| M1 | found B (Simonyan 2005; M1 vs premotor not separated) | found B (Simonyan 2005) | found B (Simonyan 2005; Tokuno 1993; row cap) |
| Premotor_Ctx, SMA | searched, not found | searched, not found | background C (Mesulam 1984) |
| S1 | searched, not found | searched, not found | background C |
| Parietal_Assoc | found C (Morrison 1986: dense NA fibres in area 7; origin not traced) | found C (Morrison 1986: 5-HT fibres in area 7) | background C |
| V1 | found C (Morrison 1986; Kosofsky 1984: DBH fibres; origin not traced) | found C (same papers: 5-HT fibres) | background C |
| Aud_Cortex | in atlas (C) | found C (Campbell 1987, 5-HT fibres) | in atlas (C) |
| Temporal_Assoc | found B (Webster 1993) | found B (Webster 1993) | found B (Webster 1993) |
| Entorhinal_Ctx | searched: abstract truncated (Insausti 1987) | same | found B (Insausti 1987; row cap) |
| Hippocampus | found A (Amaral & Cowan 1980) | found A (Amaral & Cowan 1980) | found B (Amaral & Cowan 1980; row cap) |
| Broca, Wernicke | searched, not found | searched, not found | background C |

"Searched, not found" covers one query per cell group (`grid.json`). The check is finished only to that depth.
Primate retrograde studies of premotor, SMA, S1 and language areas that list brainstem afferents were not found.

**Design note:** in the brain, LC, raphe and basalis innervate nearly all of cortex. In the model each reaches 2-4
targets. That is a design question for whichever stage uses neuromodulation, not an edge-by-edge addition.

## 7. Effect on the core and fingerprints (item 11)

* Any change alters the full-atlas and core fingerprints (version 0: 641740a0…dbca1a and 2e61cd5c…98b9). A new
  ATLAS_VERSION and new checkpoints are needed.
* **Removals without their pairs:**
  - Vermis is isolated and leaves the core.
  - Habenula and Nuc_Basalis lose their only input.
  - The paired additions in D6 prevent all three.
* **Degree changes from the removals are in section 1:** Vermis, cerebellar cortex ×2, Thal_VA, Thal_VL, Dentate,
  TRN, Habenula, NAc, Nuc_Basalis, RF and PFC.
* No node removal is proposed. Additions change edges only.

## 8. Rules applied (for the record)

* **Cat data:** "cat only", capped at C, used only when no primate data exist (your decision of 2026-12-22, logged
  after grading). It applies to M1->Inf_Olive, M1->TRN and TRN->VPL.
* **Rodent-only fallback:** C. The LC exception is B (Schwarz 2015).
* **Background statement only:** C.
* **PFC->M1:** "A, weak". **V1->Temporal_Assoc:** stays, labelled indirect.

## 9. Stage 4 arms and training time (estimate, not measured)

**Arms:**
1. original wiring;
2. corrected wiring;
3. corrected wiring + dopamine learning;
4. **path-matched shuffled wiring + dopamine learning.**

* Arm 4 is the shuffled-wiring control that ROADMAP's working rules require at every stage. It is shuffled from the
  corrected wiring with the same in- and out-degrees and signs.
* Arm 2 against arm 3 is the without-feature control: it isolates the mechanism.
* Arm 1 against arm 2 isolates the wiring.
* Arm 3 against arm 4 asks whether the brain's wiring helps the mechanism.
* Arm 1 must be retrained: Stage 1 networks can stand in only if tasks and recipe match, and Stage 4 adds true reversal
  and action-choice tasks.
* **Seed count fixed in advance** (ROADMAP: at least 5, every seed reported). No seeds are added after seeing results.

**Basis:**
- **Stage 1 recipe:** 24,000 steps, trials up to 64 steps, 32 units per region.
- **Measured throughput:**
  - two runs at 3 threads: 1.34 s/step each, about 1.5 steps/s for the machine;
  - seven runs (Stage 0): 6.0 s/step each, about 1.2 steps/s.
  - So the machine gives about 1.2-1.5 training steps per second in total.
- **Added cost:**
  - The corrected wiring adds about 15-20 region edges, roughly 5-10% more compute.
  - The three-factor rule's eligibility traces add a guessed 10-30% to the dopamine arms.
  - Together about 5-15%.

| arms × seeds | runs | training steps | training (wall) | evaluation + lesions | total |
|---|---|---|---|---|---|
| 3 × 5 | 15 | 360,000 | 67-83 h × 1.05-1.15 ≈ 3-4 days | about 1 day | about 4-5 days |
| **4 × 5 (recommended)** | 20 | 480,000 | 89-111 h × 1.05-1.15 ≈ **4-5.5 days** | about 1-1.5 days | **about 5-7 days** |
| 3 × 7 | 21 | 504,000 | 93-117 h × 1.05-1.15 ≈ 4-5.5 days | about 1-1.5 days | about 5.5-7 days |
| 4 × 7 | 28 | 672,000 | 124-156 h × 1.05-1.15 ≈ 5.5-7.5 days | about 1.5-2 days | about 7-9.5 days |

**The main unknown:**
- True reversal learned from reward, with no cue, may need several trials per episode. If episodes grow to
  100-170 steps, the cost per step rises about 1.6-2.6×.
- For 4 × 5, that means roughly 7-14 days of training.
- A timing dry run (one training step per arm at the final trial length, no training) would replace these estimates
  with measured numbers.
