<!-- Copied from the session scratchpad on 2026-12-22; amended by the user decision recorded in HANDOFF.md ("Stage 3 — user decision on cortical results and subcortical plan"). -->
# Stage 3 — source plan for the 90 subcortical connections (proposal, nothing graded)

## Order and size
- Batch 1, dopamine (9): Amygdala→VTA, Habenula→VTA, Putamen→SNc, SNc→Caudate, SNc→Putamen, STN→SNc, VTA→Nuc_Accumbens, VTA→PFC, VTA→RF.
- Batch 2, basal ganglia (24): striatum→GPe/GPi/SNr, GPe→STN/SNr, STN→GPi/SNr, GPi/SNr→Thal_VA, M1→Caudate/Putamen/STN, Raphe→striatum, Amygdala/Hippocampus→Nuc_Accumbens, Nuc_Accumbens→GPi/Habenula, Thal_VA↔Thal_VL, Thal_VA→M1/SMA.
- Batch 3, cerebellum (21): pons, inferior olive, cerebellar cortex, nuclei, red nucleus, Thal_VL, TRN, M1. 6 of them are crossed.
- Batch 4 (36, after you approve): thalamocortical relays, LC, nucleus basalis, raphe, PAG, amygdala–PFC, the Papez loop.
- The reviewer checks each batch, and I report each batch to you before the next one starts.

## Sources per batch (bibliographic details checked in PubMed; each claim is read in the abstract or text before it is used)
- **Dopamine:**
  - Haber, Fudge & McFarland 2000 (J Neurosci 20:2369; striatonigrostriatal spiral);
  - Lynd-Balta & Haber 1994 (J Comp Neurol 345:562; Neuroscience 59:625);
  - Fudge & Haber 2000 (Neuroscience 97:479; amygdala → dopamine cells);
  - Williams & Goldman-Rakic 1998 (Cereb Cortex 8:321; mesofrontal dopamine);
  - Matsumoto & Hikosaka 2007 (Nature 447:1111; habenula → dopamine). This one is physiological, so it can give level B at most unless a tracer study is found.
- **Basal ganglia:**
  - Parent & Hazrati 1995 I and II (Brain Res Rev 20:91, 20:128; review, level B);
  - Smith, Bevan et al. 1998 (Neuroscience 86:353; microcircuitry);
  - Nambu et al. 1996 (J Neurosci 16:2671; M1/SMA → STN, primate tracer);
  - Ilinsky & Kultas-Ilinsky 1987 (GPi/SNr → VA: definitional).
- **Cerebellum:**
  - Kelly & Strick 2003 (J Neurosci 23:8432; M1 → pons → cerebellum → dentate → thalamus → M1, transneuronal virus in primates);
  - Asanuma, Thach & Jones 1983 (Brain Res 286: three papers on the deep nuclei → VL, brainstem and red nucleus);
  - Schmahmann & Pandya 1997 (J Neurosci 17:438; cortex → pons);
  - Voogd & Glickstein 1998 (zones; citation level);
  - rodent olivocerebellar sources only where primate data are missing.
- **Rodent fallback:** Allen mouse atlas (Oh 2014) and Schwarz 2015 for LC (the LC rodent-only exception).

## Scoring rules carried over unchanged
- Levels A/B/C/U, the mapping cap from the locked name rows, the conflict rule, Dale's-principle sign levels, and definitional tags.
- Without FLNe there is no strength threshold. Allen projection volume is recorded when used.
- Contradicted needs a primate tracer study that injected the relevant structure and reports no label.

## Expected problems, flagged now
- A few atlas edges look anatomically doubtful: TRN→Dentate, Dentate→TRN, Cerebellar_Ctx_Motor→Vermis, and Vermis↔cerebellar cortex. TRN projects only into the thalamus, and cerebellar cortical zones are not known to project to each other.
- These will probably end up U, or as remove proposals for your decision.
- The weak base rate seen in cortex (91 % "present") is likely in the subcortex too. Since there are no non-connection data, the plan reports how many edges rest on a single source.

## Not in this plan
- No grading until you approve.
- No atlas changes. Every add, remove or re-sign goes to you as a proposal.

## Amendments (user decision, 2026-12-22; committed before any grading)
1. **Missing pathways.** Each batch also lists major primate pathways absent from the atlas, with a source and level, as proposals only. Checked first:
   * PFC→Caudate, OFC→Caudate, OFC→Nuc_Accumbens, Premotor_Ctx→Putamen, SMA→Putamen;
   * STN→GPe, GPe→GPi;
   * GPi→Thal_MD and SNr→Thal_MD.

   **All of these are absent from both the core and the full atlas** (checked 2026-12-22). In Stage 1 the striatum's only neocortical input was **M1** (M1→Caudate and M1→Putamen). Its other inputs were Amygdala→Nuc_Accumbens and Hippocampus→Nuc_Accumbens, Raphe→Caudate/Putamen, SNc→Caudate/Putamen and VTA→Nuc_Accumbens. The full atlas adds only Olfactory_Tubercle→Nuc_Accumbens.
2. **Transsynaptic tracing** (for example Kelly & Strick 2003) does not prove a direct edge on its own. A direct edge needs a conventional tracer source, or a stated argument from survival time, in which case it is capped at B.
3. **Rodent fallback beyond LC** is allowed only when no primate data are found. It is labelled "rodent only" and capped at C. The LC exception stays as written: Schwarz 2015, level B.
4. **Cerebellar nuclei → Thal_VL are definitional,** like GPi/SNr → Thal_VA. In the core that is Dentate→Thal_VL, already in `DEFINITIONAL_EDGES`. There is no Interposed_Fastigial→Thal_VL edge in the core or the atlas, so the locked table needs no change.
5. **Doubtful list, extended** with three more connections, plus one route question:
   * Thal_VA↔Thal_VL;
   * Nuc_Accumbens→Habenula (possibly via the ventral pallidum, which is not an atlas region);
   * M1→Caudate;
   * Habenula→VTA: check whether the route runs via the RMTg (not an atlas region; `indirect via` applies), and check the sign.

## How the batches run (user decision)
* Batches 1–3 run in sequence without waiting for the user. The reviewer checks each batch, and work stops only if the reviewer escalates.
* Then one short report: counts per level, doubtful edges, missing pathways, single-source count.
* Batch 4 waits for the user's approval.
* Every report shows strength next to grade.
