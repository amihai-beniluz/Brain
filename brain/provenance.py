"""
Stage 3: source records for atlas connections (one record per merged connection).

Keys are "Source->Target|kind", kind in {same, cross, mid}, as in HANDOFF.md
(114 connections = 225 core edges with _L/_R merged).

Fields per record:
  outcome     supported | contradicted | "absent, <3 pairs" | "indirect via X" |
              "possibly indirect via X (leg untested)" | not tested | U (no source found)
  existence   A/B/C/U level for existence and direction (pre-registration levels;
              capped by mapping confidence of the locked name rows, by the
              transsynaptic cap B and the rodent-only cap C, user amendments)
  sign_level  A/B/C/U for the transmitter of the projection neurons (Dale)
  sign        sign implied by the sign source (+1 / -1 / 0), or None
  atlas_sign  sign stored in the atlas
  strength    quantitative strength if any (FLNe for cortex; None otherwise)
  sources     list of (PMID, reference, species, method, what was read)
  flags       list of short flags (doubtful, re-sign proposal, mixed, definitional,
              single source, rodent only, ...)
  note        free text

"Read" means the claim was read in the PubMed abstract unless stated otherwise.
Records are written batch by batch (STAGE3_SUBCORTICAL_PLAN.md); cortical
records come from brain_sim/scripts/stage3_markov_score.py (score_markov.json).
"""

_S = {
    "Fudge2000": ("10828531", "Fudge & Haber 2000, Neuroscience 97:479", "macaque", "tract tracing (method not stated in abstract)",
                  "central nucleus of the amygdala projects to midbrain dopamine cells; medial subdivision 'throughout the dorsal tier'"),
    "Hong2011": ("21832176", "Hong et al. 2011, J Neurosci 31:11457", "macaque", "anatomic tracing + electrophysiology",
                 "LHb neurons largely glutamatergic; LHb excites the GABAergic RMTg, which projects near DA somata and inhibits DA neurons"),
    "LyndBalta1994a": ("7962700", "Lynd-Balta & Haber 1994, J Comp Neurol 345:562", "macaque", "anterograde tracers",
                       "ventral striatum innervates medial pars reticulata and much of pars compacta; sensorimotor striatum "
                       "innervates a limited ventrolateral SN and avoids the dopaminergic dorsal pars compacta"),
    "LyndBalta1994b": ("7516506", "Lynd-Balta & Haber 1994, Neuroscience 59:625", "macaque", "retrograde tracers (LY-dextran, WGA-HRP)",
                       "injections in dorsolateral and ventral striatum label midbrain DA neurons (dorsal and ventral tiers, "
                       "which include VTA, SNc and retrorubral cells)"),
    "LyndBalta1994c": ("7516505", "Lynd-Balta & Haber 1994, Neuroscience 59:609", "macaque", "retrograde tracers",
                       "injections in nucleus accumbens, ventral caudate and rostral ventral putamen label the medial "
                       "densocellular ventral tier; neurons projecting to ventral striatum lie in both tiers"),
    "Haber2000": ("10704511", "Haber, Fudge & McFarland 2000, J Neurosci 20:2369", "macaque", "collection of retrograde and anterograde studies",
                  "DLS receives input from a broad expanse of DA cells and has a confined input to SN; ventromedial striatum "
                  "projects to a wide range of DA cells; central striatum receives from and projects to a wide range of SN; "
                  "'The SNS projection from each striatal region contains three substantia nigra components: a dorsal group "
                  "of nigrostriatal projecting cells, a central region containing both nigrostriatal projecting cells and its "
                  "reciprocal striatonigral terminal fields, and a ventral region that receives a specific striatonigral "
                  "projection'"),
    "Smith1990": ("2332533", "Smith, Hazrati & Parent 1990, J Comp Neurol 294:306", "squirrel monkey", "PHA-L anterograde",
                  "subthalamonigral fibres mostly along the base of pars reticulata; a few ascend along pars compacta cell columns"),
    "Parent1987": ("3435830", "Parent & Smith 1987, Brain Res 436:296", "squirrel monkey", "retrograde (WGA-HRP, NY, FB)",
                   "subthalamonigral projection labelled from substantia nigra injections"),
    "Smith1988": ("2900056", "Smith & Parent 1988, Brain Res 453:353", "squirrel monkey", "immunohistochemistry",
                  "virtually all STN cell bodies glutamate-immunoreactive, not GABA"),
    "Kita2006": ("16775143", "Kita et al. 2006, J Neurosci 26:6554", "macaque", "physiology (background statement)",
                 "GPe and GPi receive heavy GABAergic innervation from the neostriatum; GPe gives GABAergic input to GPe and GPi"),
    "Williams1998": ("9651129", "Williams & Goldman-Rakic 1998, Cereb Cortex 8:321", "macaque", "retrograde fluorochromes + TH immunohistochemistry",
                     "injections in areas 46, 8B/6M, 12, 4, 24, PL, IL. Per group (abstract): 'The dorsal frontal cortex (areas 46, "
                     "8B/6M and 4) receive DA projections primarily from ... A9 cells dorsal to the SN pars compacta (i.e. A9 "
                     "dorsalis), the RRA and to a lesser extent from the A10 parabrachial pigmented nucleus (PBPG) and linear "
                     "nuclei'; 'the ventromedial PL and IL exhibit a significantly more robust input from the PBPG and midline "
                     "linear VTA nuclei'; area 24 from neurons 'between these laterally and medially concentrated "
                     "populations'. Area 12 is not described per injection."),
    "Beckstead1979": ("314832", "Beckstead, Domesick & Nauta 1979, Brain Res 175:191", "rat", "anterograde autoradiography",
                      "VTA efferents descend to medial midbrain tegmentum, central grey, raphe, parabrachial nuclei and LC; "
                      "ascend massively to nucleus accumbens"),
    "Liu2021": ("33421491", "Liu et al. 2021, Neurosci Lett 745:135621", "mouse", "background statement",
                "the central amygdala consists almost exclusively of GABAergic medium spiny neurons"),
}


def _src(*keys):
    return [_S[k] for k in keys]


PROVENANCE = {
    # ── Batch 1: dopamine (reviewed: see HANDOFF) ─────────────────────────────
    "Amygdala->VTA|mid": dict(
        outcome="supported", existence="B", sign_level="C", sign=-1, atlas_sign=+1, strength="none (no quantitative measure)",
        sources=_src("Fudge2000", "Liu2021"),
        flags=["single source (existence)", "re-sign proposal (+1 -> -1)", "mixed region (BLA glutamatergic, CeA GABAergic)"],
        note="Primate projection is from the central nucleus to the dorsal tier. B by the mapping cap: the dorsal tier "
             "contains A10 but also dorsal SNc and A8, so it is not the VTA (A10) row alone (same reason as "
             "VTA->Nuc_Accumbens). Sign: the source names the central nucleus as origin (mixed-region rule: transmitter "
             "of the named neurons); its projection neurons are GABAergic per one background sentence in a mouse paper "
             "(sign level C). The re-sign proposal changes dynamics and rests on sign level C only."),
    "Habenula->VTA|mid": dict(
        outcome="indirect via RMTg", existence="not tested (direct edge)", route_level="A", sign_level="B", sign=+1, atlas_sign=-1, strength="none (no quantitative measure)",
        sources=_src("Hong2011"),
        flags=["doubtful (route)", "single source", "re-sign or route proposal", "RMTg has no atlas region"],
        note="Primate data show LHb -> RMTg (GABA) -> DA neurons. LHb neurons are largely glutamatergic, so a direct "
             "edge would be +1 under Dale; the atlas edge is glutamate with sign -1, i.e. the net effect of the route. "
             "route_level A is for LHb->RMTg->DA, not for the atlas edge, which is not tested and not counted as A. "
             "Hong 2011 does not rule out a direct LHb->DA projection; the label follows rule 7b only. Options for the "
             "user at closure: (a) re-sign to +1 (habenula would excite VTA in the simulation instead of inhibiting it); "
             "(b) keep -1 and record a Dale exception (net-effect sign); (c) add an RMTg node (new region, outside "
             "Stage 3). Habenula->Raphe (atlas -1 with glutamate) has the same problem (later batch)."),
    "Putamen->SNc|same": dict(
        outcome="supported", existence="B", sign_level="B", sign=-1, atlas_sign=-1, strength="none (no quantitative measure)",
        sources=_src("LyndBalta1994a", "Haber2000", "Kita2006"),
        flags=["doubtful (target compartment)"],
        note="Lynd-Balta 1994a: sensorimotor striatum (putamen) projects to a limited ventrolateral SN and avoids the "
             "dopaminergic dorsal pars compacta ('ventrolateral SN' alone is in neither the SNc nor SNr row). The "
             "positive statement is Haber 2000 (collation of primate tracer studies, hence B): for each striatal region, "
             "including DLS, 'a central region containing both nigrostriatal projecting cells and its reciprocal "
             "striatonigral terminal fields', i.e. terminals within the territory of nigrostriatal (ventral-tier) cells. "
             "Terminal fields among DA cells, synapses on them not shown. Sign: striatal projection neurons GABAergic "
             "(Kita 2006 background sentence about striatopallidal neurons, applied to striatonigral neurons, B)."),
    "SNc->Caudate|same": dict(
        outcome="supported", existence="A", sign_level="B", sign=0, atlas_sign=0, strength="none (no quantitative measure)",
        sources=_src("LyndBalta1994c", "LyndBalta1994b", "Haber2000"),
        flags=[],
        note="Retrograde tracer in ventral caudate labels the ventral tier (SNc). Dopaminergic identity is from the "
             "tier definition, no TH co-labelling stated: sign B."),
    "SNc->Putamen|same": dict(
        outcome="supported", existence="A", sign_level="B", sign=0, atlas_sign=0, strength="none (no quantitative measure)",
        sources=_src("LyndBalta1994b", "LyndBalta1994c", "Haber2000"),
        flags=[],
        note="Retrograde tracers in dorsolateral and rostral ventral putamen label midbrain DA tiers; DLS receives a "
             "broad DA input. Sign B as above."),
    "STN->SNc|same": dict(
        outcome="supported", existence="A", sign_level="A", sign=+1, atlas_sign=+1, strength="none (no quantitative measure)",
        sources=_src("Smith1990", "Parent1987", "Smith1988"),
        flags=["weak (mostly to SNr; few fibres along SNc cell columns)"],
        note="Anterograde PHA-L in squirrel monkey: subthalamonigral fibres mostly at the base of SNr, a few along SNc "
             "cell columns. STN neurons glutamatergic (A)."),
    "VTA->Nuc_Accumbens|mid": dict(
        outcome="supported", existence="B", sign_level="B", sign=0, atlas_sign=0, strength="none (no quantitative measure)",
        sources=_src("LyndBalta1994c", "LyndBalta1994b", "Beckstead1979"),
        flags=[],
        note="Primate retrograde tracing from nucleus accumbens labels both DA tiers, but VTA is not named separately "
             "(tier mapping), so B. Rat anterograde data (Beckstead 1979) show a massive VTA -> accumbens projection; "
             "rodent tracer evidence is level B under the pre-registration when primate data exist (the C cap of "
             "amendment 3 applies only to the rodent-only fallback). Does not change the grade."),
    "VTA->PFC|mid": dict(
        outcome="supported", existence="A", sign_level="A", sign=0, atlas_sign=0, strength="none (no quantitative measure)",
        sources=_src("Williams1998"),
        flags=["single source", "minor (A10 is a lesser source for dorsal PFC)"],
        note="Retrograde + TH in macaque. Rests on area 46 (PFC mapping A) alone: the dorsal frontal group (46, 8B/6M, 4) "
             "receives DA input 'to a lesser extent' from A10 PBPG and linear nuclei (8B maps to PFC at C only)."),
    "VTA->RF|mid": dict(
        outcome="supported", existence="C", sign_level="U", sign=None, atlas_sign=0, strength="none (no quantitative measure)",
        sources=_src("Beckstead1979"),
        flags=["rodent only", "single source", "mapping judgement (medial midbrain tegmentum = RF)",
               "mixed (VTA has DA, GABA and glutamate neurons)"],
        note="Primate searches (PubMed, title/abstract): 'ventral tegmental area efferent* AND (monkey OR primate OR "
             "macaque OR cat)', 'dopamine AND reticular formation AND projection*'; no primate source found, so the "
             "rodent-only fallback applies (cap C). Rat VTA efferents descend to the 'medial half of the midbrain "
             "tegmentum'; central grey, raphe and LC are separate atlas regions, so only the medial midbrain tegmentum "
             "can count as RF, a judgement. Transmitter not stated."),
}

# Major primate pathways absent from the atlas (proposals only; user decides at closure).
# Listed under the user's amendment 1 (2026-12-22). Only level-A entries meet the pre-registered rule for
# subcortical add candidates (clarification 2); B entries are listings, not add candidates.
# VTA->OFC was dropped: Williams 1998 does not describe the area 12 injection separately.
# Each add/re-sign proposal must state its effect on core membership and the core fingerprint (item 11) at closure.
MISSING_PATHWAYS = {
    "batch1": [
        ("Nuc_Accumbens->SNc", "A", "LyndBalta1994a", "ventral striatum innervates much of pars compacta"),
        ("Nuc_Accumbens->SNr", "A", "LyndBalta1994a", "ventral striatum innervates medial pars reticulata"),
        ("Caudate->SNr", "B", "Haber2000", "central striatum projects to a wide range of SN; the atlas striatonigral "
         "direct pathway comes only from Putamen (no Caudate->SNr)"),
        ("Caudate->SNc", "B", "Haber2000", "central striatum projects to a wide range of SN (central striatum ~ caudate)"),
        ("VTA->M1", "A, minor", "Williams1998", "area 4 is in the dorsal frontal group: A10 PBPG/linear a lesser source"),
        ("VTA->Cingulate", "B", "Williams1998", "PL and IL (areas 32, 25; Cingulate mapping B) get 'significantly more "
         "robust input from the PBPG and midline linear VTA nuclei'"),
        ("SNc->PFC", "C", "Williams1998", "dorsal frontal cortex (46) gets DA input 'primarily' from A9 dorsalis, cells "
         "'dorsal to the SN pars compacta'; placing them in the SNc row is a judgement with no source, hence C "
         "(locked scale: judgement = C)"),
    ],
}


LEVELS = ("A", "B", "C", "U")


def level_counts(records=None):
    """Count existence levels. Any existence value that is not exactly A/B/C/U (e.g. 'not tested (direct
    edge)') counts as 'not tested'; route_level is never counted."""
    records = PROVENANCE if records is None else records
    out = {k: 0 for k in LEVELS + ("not tested",)}
    for r in records.values():
        out[r["existence"] if r["existence"] in LEVELS else "not tested"] += 1
    return out
