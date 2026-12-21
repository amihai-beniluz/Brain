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
    "Kita2006": ("16775143", "Kita et al. 2006, J Neurosci 26:6554", "macaque", "physiology (putamen stimulation, pharmacology) + background statement",
                 "GPe and GPi receive heavy GABAergic innervation from the neostriatum; GPe gives GABAergic input to GPe and GPi; "
                 "responses of pallidal neurons to putamen stimulation in awake monkeys, with GABA-A antagonist (gabazine) "
                 "infusion under STN blockade"),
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
    "Hazrati1992": ("1450912", "Hazrati & Parent 1992, Brain Res 592:213", "squirrel monkey", "PHA-L, biocytin anterograde",
                    "fibres from the head of the caudate arborize in the dorsal third of the pallidum; fibres from the "
                    "postcommissural putamen form bands in the pallidum (segments not separated in the abstract)"),
    "Levesque2005": ("16087877", "Levesque & Parent 2005, PNAS 102:11888", "squirrel monkey", "single-axon BDA reconstruction",
                     "24 of 27 striatal axons arborized in GPe, GPi and SNr (caudate vs putamen not separated in the abstract)"),
    "Sidibe1997": ("9183697", "Sidibe, Bevan, Bolam & Smith 1997, J Comp Neurol 382:323", "squirrel monkey", "BDA retrograde-anterograde",
                   "ventrolateral GPi injections: retrograde cells in postcommissural putamen, terminals in rostral VLp and CM; "
                   "dorsal GPi: retrograde cells in body of caudate; dorsal and rostromedial GPi: dense terminals in VApc, "
                   "VLd, PF; rostromedial GPi labels ventral striatum and VM"),
    "Swain2020": ("31808567", "Swain et al. 2020, J Comp Neurol 528:1436", "macaque", "EM immunocytochemistry (background statement)",
                  "VApc and CM receive GABAergic projections from GPi and glutamatergic (vGluT1) inputs from motor cortices"),
    "Sato2000GPe": ("10660885", "Sato, Lavallee, Levesque & Parent 2000, J Comp Neurol 417:17", "macaque", "single-axon BDA reconstruction",
                    "GPe neuron types: GPi+STN+SNr (13%), GPi+STN (18%), STN+SNr (53%), striatum (16%)"),
    "Sato2000STN": ("10888744", "Sato, Parent, Levesque & Parent 2000, J Comp Neurol 424:142", "macaque", "single-axon BDA reconstruction",
                    "STN neuron types: SNr+GPi+GPe (21%), SNr+GPe (3%), GPi+GPe (48%), GPe only (11%), toward striatum (17%)"),
    "Shink1996": ("8783253", "Shink, Bevan, Bolam & Smith 1996, Neuroscience 73:335", "squirrel monkey", "BDA + EM GABA immunogold",
                  "GPi injections: retrograde cells in STN and GPe; labelled terminals in STN resemble GPe boutons and are "
                  "GABA-immunoreactive; terminals in GPe (from STN) non-immunoreactive for GABA"),
    "Hazrati1990": ("2085730", "Hazrati, Parent, Mitchell & Haber 1990, Brain Res 533:171", "squirrel and rhesus monkey", "PHA-L anterograde",
                    "GPe injections label fibres with large varicosities around GPi cell bodies; reciprocal GPi->GPe"),
    "Haber1990": ("19189717", "Haber, Lynd, Klein & Groenewegen 1990, J Comp Neurol 293:282", "rhesus monkey", "3H amino acids, PHA-L anterograde",
                  "ventral striatum terminates in ventral pallidum, subcommissural GP, rostral pole of GPe and rostromedial GPi; "
                  "non-extrapyramidal targets: BNST, basalis, lateral hypothalamus, medial thalamus (habenula not named)"),
    "Fudge2002": ("11958868", "Fudge, Kunishio, Walsh, Richard & Haber 2002, Neuroscience 110:257", "macaque", "retrograde tracers",
                  "amygdala innervates the entire ventromedial striatum (incl. shell); basal and accessory basal nuclei the major source"),
    "Friedman2002": ("12209848", "Friedman, Aggleton & Saunders 2002, J Comp Neurol 450:345", "macaque", "anterograde + retrograde",
                     "amygdala (mainly basal nucleus) projects to nucleus accumbens; subiculum is the major hippocampal source, "
                     "plus prosubiculum, adjacent CA1 and uncal CA3, via the fornix"),
    "Kunzle1975": ("50112", "Kunzle 1975, Brain Res 88:195", "macaque", "anterograde autoradiography",
                   "area 4 projects bilaterally to the putamen (most extensive field); 'very few area 4 efferents seemed to "
                   "terminate in the caudate nucleus'"),
    "Takada1998": ("9628410", "Takada et al. 1998, Exp Brain Res 120:114", "macaque", "anterograde tracers after ICMS",
                   "dense MI input zones in lateral putamen, SMA in medial putamen; PMd/PMv forelimb in dorsomedial putamen"),
    "Tokuno1999": ("10821638", "Tokuno, Inase, Nambu, Akazawa, Miyachi & Takada 1999, Neurosci Lett 269:33", "macaque", "anterograde tracers",
                   "MI distal and proximal forelimb subregions project to segregated zones of the ipsilateral putamen"),
    "Nambu1996": ("8786443", "Nambu, Takada, Inase & Tokuno 1996, J Neurosci 16:2671", "macaque", "anterograde tracers after ICMS",
                  "direct inputs from MI mostly to lateral STN, from SMA to medial STN"),
    "Parent1983": ("6664490", "Parent, Mackey & De Bellefeuille 1983, Neuroscience 10:1137", "squirrel monkey", "fluorescent retrograde",
                   "caudate and putamen injections label many cells in intralaminar nuclei, SNc, midbrain raphe nuclei and central "
                   "tegmentum; moderate putamen-labelled cells in GPe, pulvinar, LD, basolateral amygdala"),
    "Mori1985": ("3907415", "Mori et al. 1985, Anat Embryol 173:1", "rat, cat, monkey", "5-HT immunohistochemistry",
                 "serotonin-immunoreactive varicose fibres throughout the caudate and putamen of the monkey"),
    "Ilinsky1985": ("4056098", "Ilinsky, Jouandet & Goldman-Rakic 1985, J Comp Neurol 236:315", "rhesus monkey", "3H-leucine anterograde + retrograde dyes",
                    "medial SN projects to VAmc and MDmc; lateral SN to posterior VAmc and MDmf/MDpc/MDdc (SN compartment not "
                    "named in the abstract)"),
    "SchellStrick1984": ("6199485", "Schell & Strick 1984, J Neurosci 4:539", "macaque", "WGA-HRP retrograde",
                         "SMA input largely from VLo; motor cortex from VPLo; arcuate premotor from area X (Olszewski)"),
    "Shindo1995": ("7673471", "Shindo, Shima & Tanji 1995, J Comp Neurol 357:98", "macaque", "multiple retrograde labels",
                   "SMA injections label VLo, VLm, VLc, not VPLo; MI injections label VLo, VLc and VPLo"),
    "Sakai2002": ("12088388", "Sakai, Inase & Tanji 2002, Somatosens Mot Res 19:139", "macaque", "retrograde + double anterograde",
                  "BDA injected into the GPi, WGA-HRP into contralateral cerebellar nuclei; pallidal label densest in VA and VLo, "
                  "cerebellar label in VPLo and X; 'interdigitating foci of pallidal and cerebellar label were also observed "
                  "particularly in ... (VLo) and ... (VLc)'; MI- and SMA-projecting neurons coincide with pallidal label in VLo and VLc"),
    "KultasIlinsky2003": ("12541315", "Kultas-Ilinsky et al. 2003, J Comp Neurol 457:133", "rhesus monkey", "BDA anterograde + retrograde",
                          "M1 injections: anterograde and retrograde labelling in VL, VA, CM and CL, among others"),
    "Hong2013": ("24294200", "Hong & Hikosaka 2013, Front Hum Neurosci 7:778", "macaque", "electrical stimulation, recording",
                 "GPb/GPi stimulation excites LHb at short latency; ventral pallidum stimulation inhibits LHb; striatal "
                 "effects have longer latencies, possibly via GPb or VP"),
    "Parent1981": ("7470948", "Parent, Gravel & Boucher 1981, Brain Res Bull 6:23", "rat, cat, squirrel monkey", "HRP retrograde",
                   "habenula injections in monkey label mainly lateral hypothalamus, plus LPO, SI, diagonal band, septum, "
                   "and rostral GPi (striatum not named)"),
    "Selemon1985": ("2983048", "Selemon & Goldman-Rakic 1985, J Neurosci 5:776", "rhesus monkey", "anterograde",
                    "dorsolateral and dorsomedial frontal cortex project centrally in caudate and putamen; orbitofrontal, "
                    "anterior cingulate and superior temporal to ventromedial caudate and putamen"),
    "Haber1995": ("7623116", "Haber, Kunishio, Mizobuchi & Lynd-Balta 1995, J Neurosci 15:4851", "macaque", "retrograde + anterograde",
                  "OFC projects to the medial edge of the caudate and the core of nucleus accumbens; medial ventral striatum "
                  "injections label areas 13a/13b, 32 and 25"),
    "Hong2008": ("19038227", "Hong & Hikosaka 2008, Neuron 60:720", "macaque", "antidromic identification",
                 "LHb-projecting neurons in the dorsal and ventral borders of GPi"),
    "Lindenbach2022": ("35914634", "Lindenbach et al. 2022, Behav Brain Res 434:114028", "rat", "optogenetics (background)",
                       "the ventral subiculum -> NAc pathway is glutamatergic"),
    "Pare1990": ("1705469", "Pare, Hazrati, Parent & Steriade 1990, Brain Res 535:139", "cat", "tracing + physiology (background)",
                 "'in agreement with previous data indicating that nigrothalamic cells are GABAergic'"),
    # batch 3
    "Tolbert1979": ("113235", "Tolbert, Bantli & Bloedel 1979, Exp Brain Res 36:563", "monkey", "3H-leucine anterograde + HRP",
                    "lateral hemisphere injections: anterogradely labelled Purkinje axons and terminals in ventrolateral dentate"),
    "GonzaloRuiz1990": ("2289174", "Gonzalo-Ruiz & Leichnetz 1990, Brain Res Bull 25:919", "Cebus monkey", "HRP implant (antero + retro)",
                        "interpositus efferents: contralateral VPLo, VLc, CL; magnocellular (less parvicellular) red nucleus; ... "
                        "contralateral NRTP and basilar pontine nuclei, and dorsal (DAO) and medial (MAO) accessory olivary nuclei; "
                        "heaviest retrograde label in Purkinje cells of paramedian cortex lateral to the vermis, lobules IV-VIII"),
    "Haines1991": ("1665319", "Haines 1991, Anat Embryol 184:255", "squirrel monkey", "lesion + silver degeneration",
                   "x zone (1.7-2.5 mm off midline, lobules IV-VI) projects to medial posterior interposed nucleus; A zone to medial nucleus"),
    "Stanton1980": ("6772694", "Stanton 1980, J Comp Neurol 190:699", "macaque", "lesion + anterograde degeneration",
                    "dentate projects topographically to parvocellular red nucleus and VL-Vim; interpositus anterior to "
                    "magnocellular red nucleus and VL-Vim"),
    "Asanuma1983b": ("6189561", "Asanuma, Thach & Jones 1983, Brain Res 286:237", "macaque", "anterograde + retrograde",
                     "dentate and interpositus inputs to VPLo, VLc, VLps, X are contralateral and dense; fastigial input "
                     "restricted, bilateral; each deep nucleus also projects to CL; strong interconnection of the cell-sparse "
                     "zone with area 4 (thalamocortical cells and corticothalamic terminals)"),
    "Asanuma1983a": ("6189562", "Asanuma, Thach & Jones 1983, Brain Res 286:267", "macaque", "anterograde",
                     "topographic cerebellothalamic terminations in VPLo, VLc, VLps and X"),
    "Xiong2010": ("19909786", "Xiong, Nagao & Kakei 2010, Neurosci Lett 468:282", "cynomolgus monkey", "retrograde tracers",
                  "combined injections in lobulus petrosus and crus I/II label double-labelled pontine and principal olivary "
                  "neurons (side not stated)"),
    "Nagao1997": ("9184995", "Nagao, Kitamura, Nakamura, Kitazawa & Kawato 1997, J Comp Neurol 382:480", "Macaca fuscata", "WGA-HRP, Fast Blue retrograde",
                  "ventral paraflocculus injections label numerous contralateral pontine neurons; climbing fibre sources to "
                  "FL and VP completely contralateral (dorsal cap, VLO, MAO)"),
    "Kelly2003": ("12968006", "Kelly & Strick 2003, J Neurosci 23:8432", "cebus monkey", "transneuronal rabies / H129",
                  "M1 arm area projects via the pons to granule cells in lobules IV-VI; area 46 to Crus II"),
    "Burman2000": ("10867653", "Burman, Darian-Smith & Darian-Smith 2000, J Comp Neurol 423:179", "macaque", "retrograde from IO and cord; anterograde from cortex",
                   "rubro-olivary neurons in the parvocellular nucleus; corticorubral terminals from ipsilateral area 4 "
                   "(densest), SMA, area 24, area 8, posterior parietal"),
    "Ralston1994": ("7534317", "Ralston 1994, J Comp Neurol 350:657", "macaque", "degeneration + WGA-HRP anterograde, EM",
                    "about 90% of corticorubral axons end in the parvocellular red nucleus; M1 hand-area terminals studied"),
    "Ambardekar2003": ("12732248", "Ambardekar et al. 2003, Neuroscience 118:1033", "macaque", "receptor autoradiography (background)",
                       "intrinsic thalamic GABAergic systems in primate motor thalamus are local circuit neurons and axons of the "
                       "reticular thalamic nucleus"),
    "SaintCyr1983": ("6196684", "Saint-Cyr 1983, Neuroscience 10:667", "cat", "HRP retrograde + autoradiography",
                     "cortico-olivary projection from layer V of areas 4 and 6, mainly ipsilateral, to caudal MAO and rostral PO/DAO"),
    "Apps2000": ("10722998", "Apps & Lee 2000, J Comp Neurol 419:193", "cat", "retrograde beads after physiological mapping",
                 "paravermal C1 zone (lobule V, paramedian lobule) receives climbing fibres from rostromedial DAO"),
    "Kobayashi2020": ("31846755", "Kobayashi et al. 2020, Neuroscience 426:88", "mouse", "background statement",
                      "GABAergic inputs from Purkinje cells to the cerebellar nuclei"),
    "Bhagwandin2024": ("38962882", "Bhagwandin et al. 2024, J Comp Neurol 532:e25652", "31 mammal species incl. primates", "VGLUT2 immunolocalization (background)",
                       "vesicular glutamate transporter 2 is 'a known marker of core thalamocortical axon terminals'; 31 species; "
                       "'In primate primary motor cortex ... the core thalamocortical projections terminated throughout layer 3'"),
    "Kase2026": ("41889992", "Kase et al. 2026, bioRxiv 2025.09.12.675921 (preprint)", "macaque", "recording (background statement)",
                 "'In primates, glutamatergic Cb efferents from the deep cerebellar nuclei and GABAergic BG efferents from "
                 "the GPi terminate in distinct subregions of VL'"),
    "Schmahmann2004": ("15368534", "Schmahmann, Rosene & Pandya 2004, J Comp Neurol 478:248", "rhesus monkey", "isotope anterograde after physiological mapping",
                       "M1 and SMA injections: 'Each motor region has unique terminations in the ipsilateral basis pontis and "
                       "nucleus reticularis tegmenti pontis'"),
    "Brodal1981": ("7276256", "Brodal & Brodal 1981, J Comp Neurol 201:375", "macaque", "HRP retrograde",
                   "olivocerebellar projection 'appears to be purely crossed'; intermediate anterior lobe and paramedian lobule "
                   "-> rostral DAO (C1, C3) or rostral MAO (C2); lateral cerebellum -> principal olive (D1, D2); vermal "
                   "lobules -> caudal MAO (zone A); 'relatively sparse data' on afferents to the monkey olive"),
    "Whitworth1986": ("3754784", "Whitworth & Haines 1986, Brain Res 372:55", "squirrel monkey", "WGA-HRP retrograde",
                      "anterior lobe injections label the contralateral inferior olive; intermediate areas -> rostral MAO "
                      "subgroup a and medial DAO; lateral parts -> principal olive"),
    "Stanton2001": ("11241384", "Stanton, Gonzalez & Jia 2001, J Comp Neurol 432:169", "macaque", "degeneration + 3H amino acid anterograde",
                    "dentate and interpositus anterior project to the nucleus reticularis tegmenti pontis (RTP); M1 also "
                    "projects somatotopically to RTP"),
    "Ambardekar1999": ("10501458", "Ambardekar et al. 1999, Neuroscience 93:1339", "rhesus monkey",
                       "TRN lesion + receptor autoradiography", "anterodorsal TRN lesions reduce GABA-B binding in MD and in "
                       "VAdc/VAmc (nuclei receiving input from that TRN sector); no change elsewhere"),
    "Sakai1996": ("8725303", "Sakai, Inase & Tanji 1996, J Comp Neurol 368:215", "Macaca fuscata", "double anterograde (WGA-HRP + BDA)",
                  "dense single label in VApc and VLo after GPi injections, in VPLo and X after cerebellar injections; 'The "
                  "pallidothalamic territory included VApc, VLo, and ... (VLc)', density decreasing anterior to posterior; "
                  "'Occasional patches of pallidal label were found in VPLo and nucleus X'; the cerebellothalamic territory "
                  "extends anteriorly 'to include VLo and VApc also'"),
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


# ── Batch 2: basal ganglia (24 connections) ───────────────────────────────────
_STRIATAL_SIGN = "striatal projection neurons GABAergic (Kita 2006 primate background sentence, B)"
_CORT_SIGN = ("cortical projection neurons glutamatergic: primate source shows vGluT1 corticothalamic terminals in VApc "
              "(Swain 2020), extrapolated across neuron classes (judgement), C")
PROVENANCE.update({
    "Amygdala->Nuc_Accumbens|same": dict(
        outcome="supported", existence="A", sign_level="C", sign=+1, atlas_sign=+1, strength="none (no quantitative measure)",
        sources=_src("Fudge2002", "Friedman2002", "Liu2021"), flags=["mixed region (source is basal nuclei, glutamatergic)"],
        note="Retrograde (Fudge) and anterograde + retrograde (Friedman) in macaque; basal and accessory basal nuclei "
             "the main source. Sign: BLA projection neurons glutamatergic per a mouse background sentence (C)."),
    "Caudate->GPe|same": dict(
        outcome="supported", existence="B", sign_level="B", sign=-1, atlas_sign=-1, strength="none (no quantitative measure)",
        sources=_src("Hazrati1992", "Levesque2005", "Kita2006"), flags=[],
        note="Caudate head projects to the dorsal pallidum (Hazrati 1992) but segments are not separated in the "
             "abstract; single striatal axons reach GPe (Levesque 2005) but caudate vs putamen not separated. "
             "Together B. Sign: " "striatal GABA (B)."),
    "Caudate->GPi|same": dict(
        outcome="supported", existence="A", sign_level="B", sign=-1, atlas_sign=-1, strength="none (no quantitative measure)",
        sources=_src("Sidibe1997", "Hazrati1992", "Kita2006"), flags=[],
        note="Dorsal GPi BDA injections retrogradely label cells in the body of the caudate (Sidibe 1997). Sign B."),
    "GPe->SNr|same": dict(
        outcome="supported", existence="A", sign_level="B", sign=-1, atlas_sign=-1, strength="none (no quantitative measure)",
        sources=_src("Sato2000GPe", "Kita2006"), flags=["single source (existence)"],
        note="Single-axon reconstruction: 66% of GPe neurons project to SNr (types 1 and 3). Sign: GPe neurons GABAergic "
             "(primate background sentence, B)."),
    "GPe->STN|same": dict(
        outcome="supported", existence="A", sign_level="A", sign=-1, atlas_sign=-1, strength="none (no quantitative measure)",
        sources=_src("Sato2000GPe", "Shink1996"), flags=[],
        note="Single-axon reconstruction (84% of GPe neurons reach STN); Shink 1996: GPe-like terminals in STN are "
             "GABA-immunoreactive (EM, A)."),
    "GPi->Thal_VA|same": dict(
        outcome="supported", existence="A", sign_level="B", sign=-1, atlas_sign=-1, strength="none (no quantitative measure)",
        sources=_src("Sidibe1997", "Sakai2002", "Swain2020"), flags=["definitional"],
        note="Anterograde BDA from dorsal and rostromedial GPi: dense terminals in VApc (Thal_VA row). Definitional: "
             "Thal_VA is defined as the pallidal/nigral-recipient territory, so this is not independent validation. "
             "Note: Sidibe also reports ventrolateral GPi terminals in rostral VLp, which the Jones row puts in "
             "Thal_VL (see missing pathways). Sign: GPi -> VApc GABAergic (primate EM background, B)."),
    "Hippocampus->Nuc_Accumbens|same": dict(
        outcome="supported", existence="A", sign_level="C", sign=+1, atlas_sign=+1, strength="none (no quantitative measure)",
        sources=_src("Friedman2002", "Lindenbach2022"), flags=["single source (existence)"],
        note="Anterograde + retrograde in macaque: subiculum the main source, plus prosubiculum, CA1, uncal CA3. "
             "Hippocampus has partial coverage, but here the source names the subiculum, so the edge is tested. "
             "Sign: vSub->NAc glutamatergic in rat (C)."),
    "M1->Caudate|same": dict(
        outcome="supported", existence="A", sign_level="C", sign=+1, atlas_sign=+1, strength="none (no quantitative measure)",
        sources=_src("Kunzle1975", "Swain2020"), flags=["doubtful (user list)", "weak", "single source"],
        note="Anterograde autoradiography: 'very few area 4 efferents seemed to terminate in the caudate nucleus'. "
             "Present but weak; the main M1 striatal target is the putamen. Sign: cortical glutamate, extrapolated across neuron classes from Swain 2020 (judgement, C)."),
    "M1->Putamen|same": dict(
        outcome="supported", existence="A", sign_level="C", sign=+1, atlas_sign=+1, strength="none (no quantitative measure)",
        sources=_src("Kunzle1975", "Takada1998", "Tokuno1999", "Swain2020"), flags=[],
        note="Three anterograde studies in macaque; the most extensive area 4 terminal field is in the putamen. Sign C "
             "(cortical glutamate extrapolated across neuron classes, judgement)."),
    "M1->STN|same": dict(
        outcome="supported", existence="A", sign_level="C", sign=+1, atlas_sign=+1, strength="none (no quantitative measure)",
        sources=_src("Nambu1996", "Swain2020"), flags=["single source (existence)"],
        note="Anterograde tracers after ICMS: MI -> lateral STN (somatotopic). Sign C (extrapolated across neuron classes)."),
    "Nuc_Accumbens->GPi|same": dict(
        outcome="supported", existence="A", sign_level="B", sign=-1, atlas_sign=-1, strength="none (no quantitative measure)",
        sources=_src("Haber1990", "Sidibe1997", "Kita2006"), flags=["minor (most ventral striatal output goes to VP)"],
        note="Ventral striatum terminates in the rostromedial GPi (anterograde, Haber 1990); rostromedial GPi "
             "injections label ventral striatum (Sidibe 1997). Sign B."),
    "Nuc_Accumbens->Habenula|same": dict(
        outcome="U (no source)", existence="U", sign_level="B", sign=-1, atlas_sign=+1, strength="none (no quantitative measure)",
        sources=_src("Haber1990", "Parent1981", "Hong2013", "Kita2006"),
        flags=["doubtful (user list)", "remove or route proposal", "re-sign proposal (+1 -> -1) if kept",
               "atlas transmitter wrong (glutamate for a striatal source)"],
        note="No source shows a direct NAc -> habenula projection. Haber 1990 lists ventral striatal non-extrapyramidal "
             "targets (BNST, basalis, lateral hypothalamus, medial thalamus) without the habenula; Parent 1981 "
             "habenula HRP injections in monkey do not name the striatum (absence in an abstract, not proof of "
             "absence). Hong 2013 (physiology, latency argument): VP stimulation inhibits LHb; striatal effects have "
             "longer latencies, 'possibly' via GPb or VP. Two speculative routes, neither shown by tracing: via GPb, "
             "which lies within GPi (NAc->GPi is in the atlas; GPi->Habenula is a level-A missing pathway), or via VP "
             "(no atlas region). Sign: striatal neurons GABAergic (B), so the atlas glutamate +1 is wrong for any direct edge; "
             "a VP route would also be inhibitory at the last step (VP -> LHb inhibition, physiology)."),
    "Putamen->GPe|same": dict(
        outcome="supported", existence="B", sign_level="B", sign=-1, atlas_sign=-1, strength="none (no quantitative measure)",
        sources=_src("Hazrati1992", "Levesque2005", "Kita2006"), flags=[],
        note="Putamen -> pallidum bands (Hazrati 1992, segments not separated); striatal single axons reach GPe "
             "(Levesque 2005, caudate vs putamen not separated); pallidal responses to putamen stimulation are tested with a GABA-A antagonist in GPe "
             "neurons (Kita 2006, physiology). No tracer source read that names putamen and GPe together: B."),
    "Putamen->GPi|same": dict(
        outcome="supported", existence="A", sign_level="B", sign=-1, atlas_sign=-1, strength="none (no quantitative measure)",
        sources=_src("Sidibe1997", "Kita2006"), flags=[],
        note="Ventrolateral GPi injections retrogradely label the postcommissural putamen (Sidibe 1997). Sign B."),
    "Putamen->SNr|same": dict(
        outcome="supported", existence="B", sign_level="B", sign=-1, atlas_sign=-1, strength="none (no quantitative measure)",
        sources=_src("Haber2000", "LyndBalta1994a", "Levesque2005", "Kita2006"), flags=[],
        note="Haber 2000 (collation): each striatal region, incl. DLS, has 'a ventral region that receives a specific "
             "striatonigral projection' (ventral SN = SNr); Levesque 2005: striatal axons arborize in SNr. Context only, not "
             "support: Lynd-Balta 1994a 'ventrolateral SN' is in neither the SNc nor the SNr row. No single read source "
             "names putamen and SNr: B, consistent with Putamen->SNc."),
    "Raphe->Caudate|mid": dict(
        outcome="supported", existence="A", sign_level="B", sign=0, atlas_sign=0, strength="none (no quantitative measure)",
        sources=_src("Parent1983", "Mori1985"), flags=["single source (existence)", "mixed (raphe has non-5-HT neurons)"],
        note="Fluorescent retrograde from caudate in squirrel monkey labels many midbrain raphe cells. Sign: 5-HT fibres "
             "throughout monkey striatum (Mori 1985); 5-HT identity of the labelled raphe cells not shown, so B."),
    "Raphe->Putamen|mid": dict(
        outcome="supported", existence="A", sign_level="B", sign=0, atlas_sign=0, strength="none (no quantitative measure)",
        sources=_src("Parent1983", "Mori1985"), flags=["single source (existence)", "mixed (raphe has non-5-HT neurons)"],
        note="As Raphe->Caudate (putamen injections)."),
    "SNr->Thal_VA|same": dict(
        outcome="supported", existence="B", sign_level="C", sign=-1, atlas_sign=-1, strength="none (no quantitative measure)",
        sources=_src("Ilinsky1985", "Pare1990"), flags=["definitional"],
        note="Anterograde 3H-leucine into SN labels VAmc (Thal_VA row). The abstract says 'substantia nigra' without "
             "naming pars reticulata, so B by the mapping cap. Definitional, like GPi->Thal_VA. Sign: nigrothalamic "
             "cells GABAergic (cat background sentence, C)."),
    "STN->GPi|same": dict(
        outcome="supported", existence="A", sign_level="A", sign=+1, atlas_sign=+1, strength="none (no quantitative measure)",
        sources=_src("Sato2000STN", "Shink1996", "Smith1990", "Smith1988"), flags=[],
        note="Single-axon reconstruction: 69% of STN neurons reach GPi; GPi injections label STN cells (Shink 1996). "
             "STN glutamatergic (A)."),
    "STN->SNr|same": dict(
        outcome="supported", existence="A", sign_level="A", sign=+1, atlas_sign=+1, strength="none (no quantitative measure)",
        sources=_src("Smith1990", "Sato2000STN", "Smith1988"), flags=["minor (24% of STN neurons)"],
        note="PHA-L: subthalamonigral fibres form plexuses along the base of pars reticulata; single axons: 24% of STN "
             "neurons reach SNr. Sign A."),
    "Thal_VA->M1|same": dict(
        outcome="supported", existence="A", sign_level="C", sign=+1, atlas_sign=+1, strength="none (no quantitative measure)",
        sources=_src("Bhagwandin2024", "Shindo1995", "Sakai2002", "KultasIlinsky2003"), flags=[],
        note="MI injections label VLo (Olszewski VLo is in the Thal_VA row) and VA (Kultas-Ilinsky 2003); MI-projecting "
             "neurons coincide with pallidal label in VLo (Sakai 2002). Sign: thalamocortical terminals glutamatergic "
             "(VGLUT2 marker of core thalamocortical terminals, general statement extrapolated to motor thalamus, C)."),
    "Thal_VA->SMA|same": dict(
        outcome="supported", existence="A", sign_level="C", sign=+1, atlas_sign=+1, strength="none (no quantitative measure)",
        sources=_src("Bhagwandin2024", "SchellStrick1984", "Shindo1995", "Sakai2002"), flags=[],
        note="SMA input largely from VLo (Schell & Strick 1984; Shindo 1995). Sign C, as Thal_VA->M1."),
    "Thal_VA->Thal_VL|same": dict(
        outcome="U (no source)", existence="U", sign_level="U", sign=None, atlas_sign=0, strength="none (no quantitative measure)",
        sources=[], flags=["doubtful (user list)", "remove proposal (no source, not a contradiction)", "promoted edge (sign 0 -> +1)"],
        note="No source found for a direct VA -> VL projection. Searches (PubMed): '(thalamic nuclei OR thalamus)[ti] AND "
             "(intrathalamic[ti] OR interconnect*[ti]) AND (monkey OR primate OR macaque)' returned nothing relevant; "
             "none of the thalamic tracer abstracts read (Ilinsky 1985, Schell & Strick 1984, Shindo 1995, Sakai 2002, "
             "Kultas-Ilinsky 2003, Asanuma 1983) reports one. The remove proposal rests on absence of a source, not on "
             "a contradiction. Atlas sign 0 with glutamate, one of the 12 promoted edges."),
    "Thal_VL->Thal_VA|same": dict(
        outcome="U (no source)", existence="U", sign_level="U", sign=None, atlas_sign=0, strength="none (no quantitative measure)",
        sources=[], flags=["doubtful (user list)", "remove proposal (no source, not a contradiction)", "promoted edge (sign 0 -> +1)"],
        note="As Thal_VA->Thal_VL (same searches)."),
})


# ── Batch 3: cerebellum (21 connections) ─────────────────────────────────────
PROVENANCE.update({
    "Cerebellar_Ctx_Motor->Dentate|same": dict(
        outcome="supported", existence="B", sign_level="C", sign=-1, atlas_sign=-1, strength="none (no quantitative measure)",
        sources=_src("Tolbert1979", "Kobayashi2020"), flags=["single source (existence)"],
        note="Anterograde from lateral hemisphere: Purkinje terminals in ventrolateral dentate (A evidence, capped at B "
             "by the Cerebellar_Ctx_Motor row). Sign: Purkinje cells GABAergic (mouse background, C)."),
    "Cerebellar_Ctx_Sensory->Interposed_Fastigial|same": dict(
        outcome="supported", existence="B", sign_level="C", sign=-1, atlas_sign=-1, strength="none (no quantitative measure)",
        sources=_src("GonzaloRuiz1990", "Haines1991", "Kobayashi2020"), flags=[],
        note="Interpositus HRP labels Purkinje cells in paramedian cortex lateral to the vermis (lobules IV-VIII); x zone "
             "-> medial posterior interposed (degeneration). Capped at B by the row. Sign C."),
    "Cerebellar_Ctx_Motor->Vermis|mid": dict(
        outcome="U (no source)", existence="U", sign_level="U", sign=None, atlas_sign=0, strength="none (no quantitative measure)", sources=[],
        flags=["doubtful (user list)", "remove proposal (no source, not a contradiction)", "promoted edge (sign 0 -> +1)", "see proposal P1", "side: n/a (midline)"],
        note="No source found for cortico-cortical fibres between hemisphere and vermis; Purkinje axons project to "
             "nuclei (records above). No dedicated primate search was run for such a projection; the corticonuclear "
             "and olivocerebellar abstracts read (Tolbert 1979, Haines 1991, Gonzalo-Ruiz 1990, Brodal 1981) report "
             "Purkinje output to nuclei only. Counter-argument: parallel fibres run several mm along a folium and "
             "cross the vermis/paravermis border, an intrinsic glutamatergic coupling between Vermis and "
             "Cerebellar_Ctx_Sensory (not a projection; no source read for it). Origin: builder.py comments show these "
             "four edges were added to join the two hemi-loops into one circuit, an engineering fix with no biological "
             "basis (type 3). Effect of removal: Vermis keeps no core edge unless Vermis->Interposed_Fastigial and/or "
             "Inf_Olive->Vermis (missing list, both B) are added, so it would leave the core (item 11). Atlas sign 0, promoted to +1."),
    "Cerebellar_Ctx_Sensory->Vermis|mid": dict(
        outcome="U (no source)", existence="U", sign_level="U", sign=None, atlas_sign=0, strength="none (no quantitative measure)", sources=[],
        flags=["doubtful (user list)", "remove proposal (no source, not a contradiction)", "promoted edge (sign 0 -> +1)", "see proposal P1", "side: n/a (midline)"], note="As Cerebellar_Ctx_Motor->Vermis."),
    "Vermis->Cerebellar_Ctx_Motor|mid": dict(
        outcome="U (no source)", existence="U", sign_level="U", sign=None, atlas_sign=0, strength="none (no quantitative measure)", sources=[],
        flags=["doubtful (user list)", "remove proposal (no source, not a contradiction)", "promoted edge (sign 0 -> +1)", "see proposal P1", "side: n/a (midline)"], note="As above."),
    "Vermis->Cerebellar_Ctx_Sensory|mid": dict(
        outcome="U (no source)", existence="U", sign_level="U", sign=None, atlas_sign=0, strength="none (no quantitative measure)", sources=[],
        flags=["doubtful (user list)", "remove proposal (no source, not a contradiction)", "promoted edge (sign 0 -> +1)", "see proposal P1", "side: n/a (midline)"], note="As above."),
    "Dentate->Red_Nucleus|cross": dict(
        outcome="supported", existence="A", sign_level="U", sign=None, atlas_sign=+1, strength="none (no quantitative measure)",
        sources=_src("Stanton1980"), flags=["side not stated (atlas/textbook)", "single source"],
        note="Anterograde degeneration in macaque: dentate -> parvocellular red nucleus via the brachium conjunctivum "
             "(crossing not stated in the abstract). Sign: no source read (U)."),
    "Dentate->TRN|same": dict(
        outcome="U (no source)", existence="U", sign_level="U", sign=None, atlas_sign=+1, strength="none (no quantitative measure)", sources=[],
        flags=["doubtful (user list)", "remove proposal (no source, not a contradiction)"],
        note="Cerebellothalamic sources read (Asanuma 1983a/b, Stanton 1980, Gonzalo-Ruiz 1990) list VPLo, VLc, VLps, X, "
             "CL, red nucleus, RTP, pons and olive, not TRN (absence in an abstract, not proof). Searches: "
             "'(dentatorubral OR dentatothalamic OR cerebellothalamic OR cerebellorubral) AND monkey'; '(reticular "
             "nucleus OR reticular thalamic) AND (ventral lateral OR VL OR motor thalamus) AND monkey' found no "
             "dentate -> TRN report."),
    "Dentate->Thal_VL|cross": dict(
        outcome="supported", existence="A", sign_level="B", sign=+1, atlas_sign=+1, strength="none (no quantitative measure)",
        sources=_src("Kase2026", "Asanuma1983b", "Asanuma1983a", "Stanton1980"), flags=["sign source is a preprint", "side stated (contralateral)", "definitional"],
        note="Dense contralateral dentate input to VPLo, VLc, VLps and X (Thal_VL row). Definitional: Thal_VL is "
             "defined as the cerebellar-recipient territory. Sign: primate deep cerebellar efferents to VL glutamatergic (preprint background statement, B)."),
    "Inf_Olive->Cerebellar_Ctx_Motor|cross": dict(
        outcome="supported", existence="B", sign_level="U", sign=None, atlas_sign=+1, strength="none (no quantitative measure)",
        sources=_src("Brodal1981", "Whitworth1986", "Xiong2010", "Nagao1997"), flags=["side stated (crossed)"],
        note="HRP in lateral cerebellum labels the principal olive, and the projection 'appears to be purely crossed' "
             "(Brodal 1981); lateral lobules IV-V -> contralateral principal olive (Whitworth 1986). A evidence, capped "
             "at B by the row. Sign U."),
    "Inf_Olive->Cerebellar_Ctx_Sensory|cross": dict(
        outcome="supported", existence="B", sign_level="U", sign=None, atlas_sign=+1, strength="none (no quantitative measure)",
        sources=_src("Brodal1981", "Whitworth1986"), flags=["side stated (crossed)"],
        note="Intermediate anterior lobe and paramedian lobule injections label rostral DAO (C1, C3) or rostral MAO (C2), "
             "purely crossed (Brodal 1981, macaque HRP); intermediate lobules IV-V -> contralateral rostral MAO and "
             "medial DAO (Whitworth 1986). A evidence, capped at B by the Cerebellar_Ctx_Sensory row. The earlier cat "
             "fallback (Apps 2000) is no longer used because primate data exist."),
    "Interposed_Fastigial->Red_Nucleus|cross": dict(
        outcome="supported", existence="A", sign_level="U", sign=None, atlas_sign=+1, strength="none (no quantitative measure)",
        sources=_src("Stanton1980", "GonzaloRuiz1990"), flags=["side not stated (atlas/textbook)", "interposed only (no fastigial source)"],
        note="Interpositus anterior -> magnocellular red nucleus (degeneration, macaque); interpositus HRP -> "
             "magnocellular RN (Cebus). Sign U."),
    "M1->Inf_Olive|same": dict(
        outcome="supported", existence="C", sign_level="C", sign=+1, atlas_sign=+1, strength="none (no quantitative measure)",
        sources=_src("SaintCyr1983", "Swain2020"), flags=["non-primate only (cat, treated as rodent-only fallback; alternative U)", "single source", "side stated (mainly ipsilateral, cat)"],
        note="No primate source found (searches: cortico-olivary/corticoolivary AND monkey/primate; 'inferior olive AND "
             "(motor cortex OR precentral) AND (monkey OR macaque)'; Brodal 1981 notes 'relatively sparse data' on "
             "afferents to the monkey olive). Cat treated as the rodent-only fallback (cap C; alternative reading U, "
             "for the user at closure). Cat: area 4 and 6 "
             "layer V -> mainly ipsilateral MAO and PO/DAO. Cap C. Sign: cortical glutamate (C)."),
    "M1->Pontine_Nuclei|same": dict(
        outcome="supported", existence="A", sign_level="C", sign=+1, atlas_sign=+1, strength="none (no quantitative measure)",
        sources=_src("Schmahmann2004", "Kelly2003", "Swain2020"), flags=["side stated (ipsilateral)"],
        note="Conventional anterograde isotope tracer from physiologically mapped M1 (Schmahmann 2004): terminations "
             "in the ipsilateral basis pontis. Kelly & Strick 2003 (transneuronal) is supporting only and not counted "
             "(amendment 2). Sign C (cortical glutamate extrapolated across neuron classes)."),
    "M1->Red_Nucleus|same": dict(
        outcome="supported", existence="A", sign_level="C", sign=+1, atlas_sign=+1, strength="none (no quantitative measure)",
        sources=_src("Burman2000", "Ralston1994", "Swain2020"), flags=["side stated (ipsilateral)"],
        note="Anterograde: densest corticorubral input from ipsilateral area 4 (Burman); M1 hand area -> RN (Ralston). Sign C."),
    "M1->Thal_VL|same": dict(
        outcome="supported", existence="A", sign_level="C", sign=+1, atlas_sign=+1, strength="none (no quantitative measure)",
        sources=_src("Asanuma1983b", "KultasIlinsky2003", "Swain2020"), flags=["side not stated (atlas/textbook)"],
        note="Corticothalamic terminations from area 4 in VPLo-VLc (Asanuma); BDA from M1 labels VL. Sign C."),
    "Pontine_Nuclei->Cerebellar_Ctx_Motor|cross": dict(
        outcome="supported", existence="B", sign_level="U", sign=None, atlas_sign=+1, strength="none (no quantitative measure)",
        sources=_src("Nagao1997", "Xiong2010", "Kelly2003"), flags=["side stated (contralateral, ventral paraflocculus; placing it in the lateral hemisphere row is a judgement)"],
        note="Ventral paraflocculus injections label numerous contralateral pontine neurons; crus I/II injections label "
             "pontine neurons. Capped at B by the row. Sign U."),
    "Red_Nucleus->Inf_Olive|same": dict(
        outcome="supported", existence="A", sign_level="U", sign=None, atlas_sign=+1, strength="none (no quantitative measure)",
        sources=_src("Burman2000"), flags=["side not stated (atlas/textbook)", "single source"],
        note="Retrograde tracer in the inferior olive labels parvocellular rubro-olivary neurons (macaque). Side not "
             "stated in the abstract. Sign U."),
    "TRN->Dentate|same": dict(
        outcome="U (no source)", existence="U", sign_level="U", sign=None, atlas_sign=-1, strength="none (no quantitative measure)", sources=[],
        flags=["doubtful (user list)", "remove proposal (no source, not a contradiction)"],
        note="No source found for a TRN projection outside the thalamus. Searches: '(thalamic reticular nucleus OR "
             "reticular nucleus of the thalamus) AND monkey AND (anterograde OR retrograde OR PHA-L)'; the interpositus "
             "afferent abstract read (Gonzalo-Ruiz 1990, retrograde) names no TRN source."),
    "TRN->Thal_VL|same": dict(
        outcome="supported", existence="C", sign_level="B", sign=-1, atlas_sign=-1, strength="none (no quantitative measure)",
        sources=_src("Ambardekar2003", "Ambardekar1999"), flags=["background statement only (existence)", "mapping not specific to Thal_VL", "side not stated"],
        note="Only a primate background statement: TRN axons are one of the intrinsic GABAergic systems of the motor "
             "thalamus, which covers VA as well as VL. The one TRN lesion study read (Ambardekar 1999) lesioned only the "
             "anterodorsal TRN sector and shows effects in MD and VAdc/VAmc (Thal_VA); it says nothing about VL either way. No tracer source found (search: 'Ilinsky IA AND Ambardekar AV AND "
             "Kultas-Ilinsky K AND reticular'). Existence C (background statement, mapping not specific). Sign B."),
    "Thal_VL->M1|same": dict(
        outcome="supported", existence="A", sign_level="C", sign=+1, atlas_sign=+1, strength="none (no quantitative measure)",
        sources=_src("Bhagwandin2024", "SchellStrick1984", "Shindo1995", "Asanuma1983b"), flags=[],
        note="M1 input largely from VPLo (Schell & Strick); MI injections label VLc and VPLo (Shindo). Sign C, as Thal_VA->M1."),
})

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
    "batch2": [
        # user-named checks (all absent from core and full atlas)
        ("PFC->Caudate", "A", "Selemon1985", "dorsolateral frontal cortex (read as areas 9/46, A in the locked table; "
         "'dorsomedial frontal' has no area numbers and is not used) projects centrally in the caudate"),
        ("PFC->Putamen", "A", "Selemon1985", "same strip continues through the internal capsule into the putamen"),
        ("OFC->Caudate", "A", "Haber1995, Selemon1985", "OFC -> medial edge of caudate (anterograde)"),
        ("OFC->Nuc_Accumbens", "A", "Haber1995", "OFC -> core of nucleus accumbens (anterograde); 13a/13b labelled retrogradely"),
        ("Premotor_Ctx->Putamen", "A", "Takada1998", "PMd/PMv forelimb -> dorsomedial putamen"),
        ("SMA->Putamen", "A", "Takada1998", "SMA -> medial putamen"),
        ("STN->GPe", "A", "Sato2000STN, Shink1996", "all four STN pallidal types reach GPe"),
        ("GPe->GPi", "A", "Hazrati1990, Sato2000GPe", "GPe fibres with large varicosities around GPi somata"),
        ("SNr->Thal_MD", "B", "Ilinsky1985", "SN -> MDmc, MDmf, MDpc, MDdc (SN compartment not named)"),
        ("GPi->Thal_MD", "not found", "-", "no primate source read; Sidibe 1997 GPi targets are VApc, VLd, VLp, CM, PF, VM"),
        # other gaps found while reading
        ("GPi->Thal_VL", "A, weak (minor input; graded territories, not a naming issue)", "Sakai1996, Sakai2002, Sidibe1997",
         "Sakai 1996/2002 (Olszewski names): pallidal territory = VApc, VLo and VLc, density falling anterior to "
         "posterior, occasional patches in VPLo and X; VLc is in the Thal_VL row (A). Sidibe 1997: rostral VLp (Jones, B). "
         "The locked split follows the dominant input, not an exclusive one (Ilinsky 1987's 'no basal ganglia input' is "
         "too strong). Lock unchanged; definitional tags kept with that note."),
        ("Dentate->Thal_VA", "A, weak", "Sakai1996", "cerebellothalamic territory extends anteriorly into VLo and VApc "
         "(Thal_VA row), with density falling toward the front"),
        ("GPi->Habenula", "A", "Parent1981, Hong2008", "habenula HRP labels rostral GPi in monkey; antidromic LHb-projecting GPi neurons"),
        ("SMA->STN", "A", "Nambu1996", "SMA -> medial STN (hyperdirect)"),
        ("GPe->Putamen", "A", "Parent1983, Sato2000GPe", "moderate putamen-labelled cells in GPe (retrograde)"),
        ("GPe->Caudate", "B", "Sato2000GPe", "16% of GPe neurons target the striatum (sub-target not named)"),
        ("Amygdala->Putamen", "A", "Parent1983", "moderate putamen-labelled cells in basolateral amygdala (retrograde)"),
        ("Amygdala->Caudate/Putamen (ventral)", "B", "Fudge2002", "amygdala innervates the entire ventromedial striatum, "
         "which includes ventral caudate and putamen (sub-target not named)"),
        ("Nuc_Accumbens->GPe", "A", "Haber1990", "ventral striatum terminates in the rostral pole of GPe"),
        ("Cingulate->Nuc_Accumbens", "B", "Haber1995", "areas 32 and 25 labelled from medial ventral striatum (Cingulate rows B)"),
        ("Cingulate->Caudate/Putamen", "B", "Selemon1985", "anterior cingulate -> ventromedial caudate and putamen"),
        ("Temporal_Assoc->Caudate/Putamen", "C", "Selemon1985", "superior temporal -> ventromedial caudate and putamen "
         "(STP areas are judgement-level C in the Temporal row)"),
    ],
    "batch3": [
        ("Interposed_Fastigial->Thal_VL", "A", "Asanuma1983b, GonzaloRuiz1990", "interpositus -> contralateral VPLo/VLc "
         "(dense); fastigial bilateral, restricted"),
        ("Dentate->NRTP", "no atlas region, not an add candidate", "Stanton2001", "dentate and interpositus -> NRTP "
         "(NRTP is not in the basilar Pontine_Nuclei row)"),
        ("Interposed_Fastigial->Inf_Olive", "A", "GonzaloRuiz1990", "interpositus -> DAO and MAO (nucleo-olivary)"),
        ("Dentate->Thal_CL (intralaminar)", "no atlas region, not an add candidate", "Asanuma1983b", "each deep nucleus projects to CL"),
        ("SMA->Red_Nucleus", "A", "Burman2000", "corticorubral terminals from SMA"),
        ("Cingulate->Red_Nucleus", "B", "Burman2000", "area 24 (Cingulate row B)"),
        ("PFC->Red_Nucleus", "C", "Burman2000", "area 8 (PFC row C)"),
        ("Parietal_Assoc->Red_Nucleus", "B or C (posterior parietal areas not numbered)", "Burman2000", "posterior parietal"),
        ("SMA->Pontine_Nuclei", "A", "Schmahmann2004", "SMA -> ipsilateral basis pontis"),
        ("Vermis->Interposed_Fastigial", "B", "Haines1991", "A zone (vermis) -> medial (fastigial) nucleus; Vermis row B. "
         "Without it (and Inf_Olive->Vermis), removing the four doubtful vermis edges isolates Vermis (item 11)"),
        ("Inf_Olive->Vermis", "B", "Brodal1981", "vermal lobules V, VII, VIII receive from caudal MAO (zone A); Vermis row B; "
         "would give Vermis an input"),
        ("Interposed_Fastigial->Pontine_Nuclei", "A", "GonzaloRuiz1990", "interpositus -> contralateral basilar pontine nuclei "
         "(especially dorsal and peduncular)"),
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
