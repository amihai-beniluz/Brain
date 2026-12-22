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
    "Shabel2014": ("25237099", "Shabel, Proulx, Piriz & Malinow 2014, Science 345:1494", "rat", "slice electrophysiology",
                   "entopeduncular -> LHb terminals co-release GABA and glutamate (background; rodent)"),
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
    # batch 4
    "Lysakowski1988": ("2836233", "Lysakowski, Standage & Benevento 1988, Exp Brain Res 69:651", "macaque", "double retrograde (fluorescent, HRP)",
                       "retrograde tracers in V1 and V4 label dorsal LGN cells; LGN cells projecting to V4 do not project to V1"),
    "Ichida2002": ("12442318", "Ichida & Casagrande 2002, J Comp Neurol 454:272", "owl monkey", "biotinylated dextran anterograde",
                   "V1 injections label corticogeniculate axons in all LGN layers"),
    "Scott2017": ("28685822", "Scott et al. 2017, J Comp Neurol 525:3488", "macaque", "retrograde + anterograde",
                  "AI and R receive nearly 90% of thalamic input from MGv; anterograde tracers show descending connections"),
    "Chand2015": ("26424892", "Chand & Jain 2015, J Neurosci 35:13475", "macaque", "tracers",
                  "thalamocortical connections from the hand and face representations in the ventroposterior nucleus to area 3b"),
    "DarianSmith1999": ("10414528", "Darian-Smith, Tan & Edwards 1999, J Comp Neurol 410:211", "macaque", "anterograde + retrograde",
                        "thalamocortical and corticothalamic pathways connecting VPLc with areas 3b and 1; CT terminal fields in VPLc "
                        "after tracer injections in 3b/1"),
    "Williamson1993": ("7507789", "Williamson, Ralston, Ralston, Milroy & Ohara 1993, Brain Res 631:175", "monkey", "WGA-HRP + EM",
                       "somatosensory cortex injections label terminals making asymmetric synapses onto TRN dendrites"),
    "Conley1990": ("12106049", "Conley & Diamond 1990, Eur J Neurosci 2:211", "galago", "WGA-HRP antero + retro",
                   "GLd connected reciprocally with the lateral 2/3 of caudal TRN; striate cortex projects to the same lateral tier"),
    "Giguere1988": ("2466057", "Giguere & Goldman-Rakic 1988, J Comp Neurol 277:195", "rhesus monkey", "WGA-HRP in MD (antero + retro)",
                    "MDmc labels cells and terminals in areas 11, 12, 13, 14; MDpc labels areas 46, 9 and 8B; reciprocal "
                    "corticothalamic cells labelled"),
    "Hannig2006": ("16292643", "Hannig & Jurgens 2006, Exp Brain Res 169:92", "squirrel monkey", "BDA anterograde",
                   "ventrolateral pontine vocalization area projects to the reticular formation, PAG and mediodorsal thalamic "
                   "nucleus; a PAG injection projects to the ventrolateral pontine area"),
    "Aggleton2005": ("16307594", "Aggleton, Vann & Saunders 2005, Eur J Neurosci 22:2519", "macaque", "anterograde + retrograde",
                     "dense projections from subiculum and prosubiculum to the medial mammillary nucleus via the fornix"),
    "Saunders2007": ("17372974", "Saunders & Aggleton 2007, Hippocampus 17:396", "rhesus monkey", "HRP in fornix (retrograde)",
                     "medial septum, nucleus of the diagonal band, dorsal raphe and others 'send projections through the fornix'"),
    "Vann2007": ("17880392", "Vann, Saunders & Aggleton 2007, Eur J Neurosci 26:1575", "macaque", "retrograde",
                 "retrograde tracers in anterior thalamus (AM, AV) label medial mammillary neurons; lateral mammillary -> AD"),
    "Shibata2003": ("14511340", "Shibata & Yukie 2003, Eur J Neurosci 18:1615", "monkey", "tracers",
                    "projections to retrosplenial areas 29 and 30 and posteroventral area 23b originate from the anterior nuclei"),
    "Rosene1977": ("410102", "Rosene & Van Hoesen 1977, Science 198:315", "rhesus monkey", "tract tracing",
                   "the subiculum sends subcortical efferents to the septum and diencephalon"),
    "Porrino1982": ("6121826", "Porrino & Goldman-Rakic 1982, J Comp Neurol 205:63", "rhesus monkey", "HRP retrograde",
                    "dorsolateral prefrontal and cingulate injections label VTA, medial SNc, retrorubral, central superior and "
                    "dorsal raphe, and locus coeruleus (bilateral); orbital injections label VTA, raphe and dorsolateral pontine "
                    "tegmentum; labelled neurons 'correspond both in location and morphology to the monoamine-containing neurons'"),
    "Kievit1975": ("1114317", "Kievit & Kuypers 1975, Science 187:660", "rhesus monkey", "HRP retrograde",
                   "frontal and parietal cortex injections label neurons in the substantia innominata"),
    "Mesulam1986": ("3516304", "Mesulam et al. 1986, Brain Res 367:301", "macaque", "ChAT + HRP retrograde",
                    "96% of nucleus basalis neurons projecting to neocortex contain ChAT; each cortical area receives most of "
                    "its cholinergic input from a different Ch4 sector"),
    "Mesulam1984": ("6538106", "Mesulam & Mufson 1984, Brain 107:253", "rhesus monkey", "tracing (Ch4 inputs)",
                    "Ch4 receives cortical input only from prepyriform, orbitofrontal, anterior insula, temporal pole, entorhinal "
                    "and medial temporal cortex; 'Most of the sensory, motor, and association areas in the frontal, parietal, "
                    "occipital and temporal lobes do not seem to project back to the Ch4 complex'; Ch4 is the major cholinergic "
                    "source 'for the entire neocortical surface'"),
    "Campbell1987": ("2887595", "Campbell, Lewis, Foote & Morrison 1987, J Comp Neurol 261:209", "cynomolgus monkey", "immunohistochemistry",
                     "ChAT-, serotonin-, DBH- and TH-immunoreactive fibres in primary auditory cortex"),
    "Price1981": ("6171630", "Price & Amaral 1981, J Neurosci 1:1242", "monkey", "3H amino acid autoradiography",
                  "central nucleus projects to basal nucleus of Meynert (heavy), midbrain central gray, raphe (collaterals), "
                  "parabrachial region; 'Only the ventral aspect of the adjacent locus coeruleus appears to receive a "
                  "substantial input'"),
    "JongenRelo1998": ("9758162", "Jongen-Relo & Amaral 1998, Eur J Neurosci 10:2924", "macaque", "retrograde + GAD67 in situ",
                       "after brainstem injections about half of retrogradely labelled cells in the medial central nucleus and about "
                       "30% in the lateral division were GAD67-positive: 'a sizeable component of the central nucleus projection to "
                       "the brainstem is GABAergic'"),
    "An1998": ("9826273", "An, Bandler, Ongur & Price 1998, J Comp Neurol 401:455", "macaque", "retrograde + anterograde",
               "PAG projections from medial areas 25, 32, 10m, dorsomedial 24b and 9, orbital 14c, 13a, Iai, 12o, 12l; also "
               "from the central nucleus and ventrolateral basal nucleus of the amygdala"),
    "Ghashghaei2002": ("12453496", "Ghashghaei & Barbas 2002, Neuroscience 115:1261", "rhesus monkey", "bidirectional, retrograde, anterograde",
                       "amygdala connections with orbitofrontal and medial prefrontal areas robust and bidirectional; with lateral "
                       "prefrontal areas 'sparse, unidirectional and ascending'; orbitofrontal axons terminate densely in the amygdala"),
    "Carmichael1995": ("8847421", "Carmichael & Price 1995, J Comp Neurol 363:615", "macaque", "tracers",
                       "orbital and medial wall areas connected with the amygdala; rostral subiculum projects to medial orbital areas "
                       "and to the anteromedial thalamic nucleus"),
    "Chiba2001": ("11146055", "Chiba, Kayahara & Nakano 2001, Brain Res 888:83", "Macaca fuscata", "BDA anterograde",
                  "IL and PL project to amygdala, MD, PAGdl, substantia innominata, dorsal raphe, LC and others"),
    "Arnsten1984": ("6466989", "Arnsten & Goldman-Rakic 1984, Brain Res 306:9", "rhesus monkey", "HRP pellets / 3H-leucine anterograde",
                    "labelled fibres 'in and adjacent to the LC and raphe nuclei only following the dorsolateral and dorsomedial "
                    "prefrontal cortical injections'; densest directly medial to LC; orbital, parietal, somatosensory and IT "
                    "injections did not label the LC/raphe region"),
    "Warren2023": ("37474798", "Warren, May et al. 2023, Exp Brain Res 241:2145", "macaque", "WGA-HRP retrograde",
                   "central mesencephalic reticular formation inputs include habenula, SNr, PAG, paralemniscal zone, parabrachial, "
                   "locus coeruleus and medullary RF"),
    "Webster1993": ("8408774", "Webster, Bachevalier & Ungerleider 1993, J Comp Neurol 335:73", "rhesus monkey", "retrograde + anterograde",
                    "TE and TEO receive inputs from basal nucleus of Meynert, dorsal and median raphe, locus coeruleus, reticular "
                    "formation; TE/TEO project to the reticular nucleus of the thalamus"),
    "Simonyan2005": ("15561430", "Simonyan & Jurgens 2005, Neuroscience 130:119", "rhesus monkey", "WGA-HRP retrograde",
                     "inferior motor cortex (larynx area) injections label basal nucleus of Meynert, pontine RF, median and dorsal "
                     "raphe, locus coeruleus"),
    "Kakei2001": ("11494250", "Kakei, Na & Shinoda 2001, J Comp Neurol 437:170", "cat", "BDA anterograde, single axons",
                  "motor cortex corticothalamic axons in TRN, VA-VL, CL, CM; layer VI axons give collaterals to TRN"),
    "Crabtree1996": ("8698882", "Crabtree 1996, J Comp Neurol 366:207", "cat", "WGA-HRP and dyes retrograde",
                     "injections in VB label TRN cells in a somatosensory sector; inner/intermediate/outer cells project to VPM, "
                     "VPLm, VPLl"),
    "Herkenham1979": ("226566", "Herkenham & Nauta 1979, J Comp Neurol 187:19", "rat", "3H amino acid autoradiography",
                      "the largest contingent of LHb efferents passes to median and dorsal raphe and adjacent tegmental reticular "
                      "formation"),
    "Insausti1987": ("3680636", "Insausti, Amaral & Cowan 1987, J Comp Neurol 264:396", "macaque", "WGA-HRP retrograde",
                     "entorhinal injections label medial septal nucleus, diagonal band, basal nucleus of Meynert (entorhinal is not "
                     "in the Hippocampus row)"),
    "Schwarz2015": ("26131933", "Schwarz et al. 2015, Nature 524:88 (full text PMC4587569 read)", "mouse", "monosynaptic rabies (EnvA, dG) from Dbh-Cre LC",
                    "LC-NE neurons receive input from many regions; inputs include central amygdala (>98% of striatum-like "
                    "amygdala input), deep cerebellar nuclei and Purkinje cells (ipsilateral medial zones), MRN, PGRN/GRN, IRN, "
                    "LRN, PVH, LH, BNST; dorsal raphe, PAG and pontine reticular nucleus excluded from counts (near injection)"),
    "Ghashghaei2001": ("11274781", "Ghashghaei & Barbas 2001, Neuroscience 103:593", "rhesus monkey", "neural tracers in orbitofrontal, medial and lateral PFC",
                       "ascending projections from diagonal band and nucleus basalis; posterior nucleus basalis projects "
                       "preferentially to lateral prefrontal areas; descending projections 'specific, originating mostly in the "
                       "posterior (limbic) component of medial and orbitofrontal cortices' to diagonal band and anterior nucleus "
                       "basalis; 'lateral prefrontal areas ... receive input from, but do not issue feedback projections to the "
                       "basal forebrain'"),
    "Amaral1980": ("6769979", "Amaral & Cowan 1980, J Comp Neurol 189:573", "cynomolgus monkey", "HRP retrograde in hippocampal formation",
                   "after injections involving Ammon's horn, dentate gyrus and subicular complex, labelled neurons in medial septal "
                   "nucleus and diagonal band, substantia innominata and basal nucleus of Meynert, anterior thalamic complex, VTA, "
                   "tegmental reticular fields, raphe (centralis superior, dorsal raphe), NRTP, central gray, locus coeruleus, "
                   "basolateral amygdala"),
    "Hedreen1991": ("2013650", "Hedreen & DeLong 1991, J Comp Neurol 304:569", "macaque", "HRP and 3H amino acids in neostriatum",
                    "'Injections in caudate nucleus and in putamen both gave rise to substantial projections to pallidum and to "
                    "substantia nigra'; the striatonigral projection from each injected area formed a band 'with scattered, dense "
                    "terminal fields occupying portions of pars compacta as well as pars reticularis'"),
    "Parent1984b": ("6744030", "Parent, Bouchard & Smith 1984, Brain Res 303:385", "squirrel monkey", "fluorescent retrograde double labelling + WGA-HRP",
                    "striatal neurons projecting to the substantia nigra 'occur mostly in the caudate nucleus'; about 10% double-labelled"),
    "Vertes1994": ("8176000", "Vertes & Kocsis 1994, J Comp Neurol 340:11", "rat", "PHA-L anterograde",
                   "dorsal raphe fibres terminate moderately to densely in mesencephalic reticular formation, nucleus pontis oralis "
                   "and caudalis, gigantocellular nucleus"),
    "Erickson2004": ("15541889", "Erickson, Melchitzky & Lewis 2004, Neuroscience 129:675", "cynomolgus monkey", "retrograde from lateral MD",
                     "subcortical afferents to lateral MD include superior colliculus, ventral midbrain, PAG and zona incerta"),
    "AmaralKurz1985": ("4056104", "Amaral & Kurz 1985, J Comp Neurol 240:37", "rat", "WGA-HRP retrograde + ChAT",
                       "the proportion of septal cells retrogradely labelled from the hippocampal formation that were also "
                       "ChAT-positive ranged from 22.8% to 77.4%"),
    "Kinney2025": ("41265456", "Kinney et al. 2025, Curr Biol 35:5853", "mouse", "viral tracing + physiology",
                   "hippocampal outputs mainly glutamatergic from subiculum and CA1; SOM+ GABAergic hippocampal neurons send "
                   "long-range projections to medial septum and supramammillary nucleus"),
    # closure transmitter search (queries: brain_sim/stage3_search_queries/tx.json, tx2.json)
    "Mathai2015": ("25681412", "Mathai et al. 2015, Brain 138:946", "rhesus monkey", "VGluT1 immunostaining, light and EM",
                   "vesicular glutamate transporter 1-positive (i.e. cortico-subthalamic) profiles in the dorsolateral STN"),
    "Albaugh2021": ("32337749", "Albaugh et al. 2021, Eur J Neurosci 53:2049", "rhesus monkey", "vGluT1/vGluT2 immunostaining, EM",
                    "glutamatergic inputs in ventral motor thalamus arise predominantly from corticothalamic (vGluT1) and "
                    "cerebellothalamic (vGluT2) terminals"),
    "Crook2007": ("17936513", "Crook et al. 2007, Neuroscience 149:834", "macaque", "immunohistochemistry",
                  "calbindin+/glutamic acid decarboxylase+ Purkinje cell collaterals innervate interneurons and DCN neurons"),
    "Uematsu2022": ("35031083", "Uematsu et al. 2022, Neuroscience 482:161", "macaque", "local gabazine / NBQX+CPP in dentate",
                    "gabazine reduced periodic activity and increased baseline firing in most dentate neurons"),
    "Schwarz1997": ("9133571", "Schwarz & Schmitz 1997, J Comp Neurol 381:320", "rat", "BDA in lateral nucleus + GABA/glutamate immunogold",
                    "lateral nucleus terminals in pontine nuclei, NRTP, parvocellular red nucleus and VL/VM: glutamate, no GABA; "
                    "the projection to the inferior olive 'is known to be predominantly GABAergic' (control)"),
    "McDonald2021": ("33410202", "McDonald & Mott 2021, J Comp Neurol 529:2450", "monkey", "immunohistochemistry",
                     "pyramidal projection neurons of the basolateral complex identified with CaMKII"),
    "Morrison1986": ("3950077", "Morrison & Foote 1986, J Comp Neurol 243:117", "squirrel and cynomolgus monkey", "DBH and 5-HT immunohistochemistry",
                     "NA and 5-HT fibres in areas 17, 18, inferotemporal (light NA, dense 5-HT) and parietal area 7 (dense NA); "
                     "origin not traced"),
    "Tokuno1993": ("8393892", "Tokuno & Tanji 1993, J Comp Neurol 333:199", "macaque", "fluorescent retrograde from M1 forelimb area",
                   "labelled neurons include the basal nucleus of Meynert (no topography)"),
}


def _src(*keys):
    return [_S[k] for k in keys]


PROVENANCE = {
    # ── Batch 1: dopamine (reviewed: see HANDOFF) ─────────────────────────────
    "Amygdala->VTA|mid": dict(
        outcome="supported", existence="B", sign_level="B", sign=-1, atlas_sign=+1, strength="none (no quantitative measure)",
        sources=_src("Fudge2000", "Liu2021", "JongenRelo1998"),
        flags=["single source (existence)", "re-sign proposal (+1 -> -1)", "mixed region (BLA glutamatergic, CeA GABAergic)"],
        note="Primate projection is from the central nucleus to the dorsal tier. B by the mapping cap: the dorsal tier "
             "contains A10 but also dorsal SNc and A8, so it is not the VTA (A10) row alone (same reason as "
             "VTA->Nuc_Accumbens). Sign: the source names the central nucleus as origin (mixed-region rule: transmitter "
             "of the named neurons). Sign level B: in macaque about half (medial CeA) and 30% (lateral CeA) of "
             "brainstem-projecting central-nucleus cells are GAD67+ (Jongen-Relo 1998, one abstract; injections in the "
             "brainstem, not at VTA); a mouse background sentence (Liu 2021) agrees. The remaining cells are not shown to "
             "be glutamatergic. Raised from C at closure (transmitter search, 2026-12-22)."),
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
        outcome="supported", existence="A", sign_level="B", sign=-1, atlas_sign=-1, strength="none (no quantitative measure)",
        sources=_src("Hedreen1991", "LyndBalta1994a", "Haber2000", "Kita2006"),
        flags=["limited compartment (Lynd-Balta 1994a: avoids dorsal pars compacta)"],
        note="Hedreen & DeLong 1991 (macaque): putamen injections give terminal fields in portions of pars compacta, and labelled compacta neurons sit in dense striatonigral fields: A. Lynd-Balta 1994a: sensorimotor striatum (putamen) projects to a limited ventrolateral SN and avoids the "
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
        outcome="supported", existence="A", sign_level="B", sign=+1, atlas_sign=+1, strength="none (no quantitative measure)",
        sources=_src("Fudge2002", "Friedman2002", "Liu2021", "McDonald2021"), flags=["mixed region (source is basal nuclei, glutamatergic)"],
        note="Retrograde (Fudge) and anterograde + retrograde (Friedman) in macaque; basal and accessory basal nuclei "
             "the main source. Sign: BLA projection neurons glutamatergic per a mouse background sentence (C).  [Transmitter search, closure 2026-12-22] Monkey basolateral projection neurons are CaMKII+ pyramidal cells (McDonald 2021). CaMKII is a proxy marker for excitatory pyramidal neurons, not a transmitter marker: B."),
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
        outcome="supported", existence="A", sign_level="B", sign=+1, atlas_sign=+1, strength="none (no quantitative measure)",
        sources=_src("Nambu1996", "Swain2020", "Mathai2015"), flags=["single source (existence)"],
        note="Anterograde tracers after ICMS: MI -> lateral STN (somatotopic). Sign C (extrapolated across neuron classes).  [Transmitter search, closure 2026-12-22] Macaque: VGluT1-positive (cortical) terminals in the dorsolateral STN (Mathai 2015): B."),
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
        outcome="supported", existence="A", sign_level="B", sign=-1, atlas_sign=-1, strength="none (no quantitative measure)",
        sources=_src("Hedreen1991", "Haber2000", "LyndBalta1994a", "Levesque2005", "Kita2006"), flags=[],
        note="Hedreen & DeLong 1991 (macaque, HRP/3H in putamen): substantial projections to the SN with dense terminal fields in pars reticularis and portions of pars compacta: A. Haber 2000 (collation): each striatal region, incl. DLS, has 'a ventral region that receives a specific "
             "striatonigral projection' (ventral SN = SNr); Levesque 2005: striatal axons arborize in SNr. Context only, not "
             "support: Lynd-Balta 1994a 'ventrolateral SN' is in neither the SNc nor the SNr row. "),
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
        outcome="supported", existence="B", sign_level="B", sign=-1, atlas_sign=-1, strength="none (no quantitative measure)",
        sources=_src("Tolbert1979", "Kobayashi2020", "Crook2007", "Uematsu2022"), flags=["single source (existence)"],
        note="Anterograde from lateral hemisphere: Purkinje terminals in ventrolateral dentate (A evidence, capped at B "
             "by the Cerebellar_Ctx_Motor row). Sign: Purkinje cells GABAergic (mouse background, C).  [Transmitter search, closure 2026-12-22] Macaque: Purkinje cells are calbindin+/GAD+ (Crook 2007; shown on their collaterals in the cortex, not their terminals in the nuclei); gabazine in the monkey dentate raises baseline firing, i.e. a tonic GABA-A input (Uematsu 2022): B."),
    "Cerebellar_Ctx_Sensory->Interposed_Fastigial|same": dict(
        outcome="supported", existence="B", sign_level="B", sign=-1, atlas_sign=-1, strength="none (no quantitative measure)",
        sources=_src("GonzaloRuiz1990", "Haines1991", "Kobayashi2020", "Crook2007", "Uematsu2022"), flags=[],
        note="Interpositus HRP labels Purkinje cells in paramedian cortex lateral to the vermis (lobules IV-VIII); x zone "
             "-> medial posterior interposed (degeneration). Capped at B by the row. Sign C.  [Transmitter search, closure 2026-12-22] Macaque: Purkinje cells are calbindin+/GAD+ (Crook 2007; shown on their collaterals in the cortex, not their terminals in the nuclei); gabazine in the monkey dentate raises baseline firing, i.e. a tonic GABA-A input (Uematsu 2022): B."),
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
        outcome="supported", existence="A", sign_level="C", sign=+1, atlas_sign=+1, strength="none (no quantitative measure)",
        sources=_src("Stanton1980", "Schwarz1997"), flags=['sign rodent only', "side not stated (atlas/textbook)", "single source"],
        note="Anterograde degeneration in macaque: dentate -> parvocellular red nucleus via the brachium conjunctivum "
             "(crossing not stated in the abstract). Sign: no source read (U).  [Transmitter search, closure 2026-12-22] Rat: lateral (dentate) nucleus terminals in parvocellular RN carry glutamate, not GABA, immunogold (Schwarz 1997): C, rodent only."),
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
        outcome="supported", existence="A", sign_level="C", sign=+1, atlas_sign=+1, strength="none (no quantitative measure)",
        sources=_src("Stanton1980", "GonzaloRuiz1990", "Schwarz1997"), flags=['sign judgement (extrapolated from the lateral nucleus, rat)', "side not stated (atlas/textbook)", "interposed only (no fastigial source)"],
        note="Interpositus anterior -> magnocellular red nucleus (degeneration, macaque); interpositus HRP -> "
             "magnocellular RN (Cebus). Sign U.  [Transmitter search, closure 2026-12-22] Rat data are for the lateral nucleus only (Schwarz 1997); applied to interpositus by judgement: C."),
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
        outcome="supported", existence="A", sign_level="B", sign=+1, atlas_sign=+1, strength="none (no quantitative measure)",
        sources=_src("Asanuma1983b", "KultasIlinsky2003", "Swain2020", "Albaugh2021"), flags=["side not stated (atlas/textbook)"],
        note="Corticothalamic terminations from area 4 in VPLo-VLc (Asanuma); BDA from M1 labels VL. Sign C.  [Transmitter search, closure 2026-12-22] Macaque: corticothalamic terminals in the cerebellar-receiving motor thalamus are vGluT1-positive (Albaugh 2021): B."),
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


# ── Batch 4: thalamic relays, MD, Papez, LC, basalis, raphe, PAG (36 connections) ──
PROVENANCE.update({
    "Amygdala->Locus_Coeruleus|same": dict(
        outcome="supported", existence="A", sign_level="B", sign=-1, atlas_sign=1, strength="none (no quantitative measure)",
        sources=_src("Price1981", "JongenRelo1998", "Schwarz2015"), flags=['single primate source (existence); mouse rabies supports', 're-sign proposal (+1 -> -1)', 'LC input (ROADMAP)'],
        note="Autoradiography from the central nucleus: 'only the ventral aspect of the adjacent locus coeruleus appears to receive a substantial input' (Price 1981). Mouse rabies: >98% of striatum-like amygdala input to LC is from the central amygdala (Schwarz 2015). Sign, by the batch 1 rule (transmitter of the named neurons): the source is the central nucleus; about half (medial CeA) and 30% (lateral CeA) of brainstem-projecting cells are GAD67+ (Jongen-Relo 1998, macaque). Injection sites there are 'the brainstem' (parabrachial, NTS, ambiguus, DMV named as targets), not LC, so B. The remaining cells are not shown to be glutamatergic. Proposed sign -1; atlas +1 (glutamate)."),
    "Amygdala->PAG|mid": dict(
        outcome="supported", existence="A", sign_level="B", sign=None, atlas_sign=1, strength="none (no quantitative measure)",
        sources=_src("Price1981", "An1998", "JongenRelo1998"), flags=['mixed by source nucleus', 're-sign or split proposal'],
        note='Central nucleus -> midbrain central gray (anterograde, Price 1981); PAG retrograde labels the central nucleus and the ventrolateral basal nucleus (An 1998). Sign mixed by source: the CeA component is in part GABAergic (Jongen-Relo 1998, brainstem injections not at PAG: B), while basal-nucleus projection neurons are glutamatergic (batch 1 rule). No single sign; atlas +1.'),
    "Habenula->Raphe|mid": dict(
        outcome="supported", existence="C", sign_level="B", sign=+1, atlas_sign=-1, strength="none (no quantitative measure)",
        sources=_src("Herkenham1979", "Hong2011"), flags=['rodent only', 'single source', 're-sign or Dale-exception proposal (as Habenula->VTA)'],
        note='No primate source found (searches: habenula AND raphe AND (monkey OR macaque OR primate); Warren 2023 shows habenula -> central mesencephalic RF, not raphe). Rat: the largest LHb contingent goes to median and dorsal raphe (C, rodent-only fallback). Sign: LHb neurons largely glutamatergic (Hong 2011, primate, B), so +1 under Dale; the atlas edge is glutamate with -1, the presumed net effect via local GABA neurons (no source read for that route).'),
    "Hippocampus->Mammillary_Bodies|mid": dict(
        outcome="supported", existence="A", sign_level="C", sign=+1, atlas_sign=1, strength="none (no quantitative measure)",
        sources=_src("Aggleton2005"), flags=['single source'],
        note='Anterograde + retrograde: dense projections from subicular layer III pyramidal cells to the medial mammillary nucleus via the fornix; a light contralateral projection (midline edge pair). Sign: pyramidal cells, glutamate inferred (C).'),
    "Hippocampus->Septal_Nuclei|same": dict(
        outcome="supported", existence="B", sign_level="C", sign=+1, atlas_sign=1, strength="none (no quantitative measure)",
        sources=_src("Rosene1977", "Kinney2025"), flags=['single source'],
        note='The subiculum sends subcortical efferents to the septum (Rosene & Van Hoesen 1977; method not stated in the abstract). A evidence, capped at B by the Septal_Nuclei row. Sign: pyramidal cells, glutamate inferred (C); a long-range GABAergic SOM+ hippocampo-septal component is described in mouse (Kinney 2025).'),
    "LGB->V1|same": dict(
        outcome="supported", existence="A", sign_level="C", sign=+1, atlas_sign=1, strength="none (no quantitative measure)",
        sources=_src("Lysakowski1988", "Bhagwandin2024"), flags=['single source (existence)'],
        note='Retrograde tracers in V1 label dorsal LGN cells (macaque). Sign: thalamocortical glutamate (VGLUT2 as a core terminal marker, Bhagwandin 2024; no read source classifies this nucleus as core, so extrapolated, C, as for the motor thalamus).'),
    "Locus_Coeruleus->Aud_Cortex|same": dict(
        outcome="supported", existence="C", sign_level="B", sign=0, atlas_sign=0, strength="none (no quantitative measure)",
        sources=_src("Campbell1987", "Porrino1982"), flags=['origin inferred (DBH fibres, LC not traced)'],
        note='DBH-immunoreactive (noradrenergic) fibres in monkey primary auditory cortex (Campbell 1987); the LC as their source is inferred, not traced; background-level evidence, C (precedent TRN->Thal_VL). Sign: noradrenergic (B).'),
    "Locus_Coeruleus->PFC|same": dict(
        outcome="supported", existence="A", sign_level="B", sign=0, atlas_sign=0, strength="none (no quantitative measure)",
        sources=_src("Porrino1982"), flags=['single source'],
        note='HRP in dorsolateral prefrontal cortex labels LC neurons bilaterally; labelled neurons correspond to monoamine neurons (sign B).'),
    "Locus_Coeruleus->RF|mid": dict(
        outcome="supported", existence="A", sign_level="B", sign=0, atlas_sign=0, strength="none (no quantitative measure)",
        sources=_src("Warren2023", "Porrino1982"), flags=['single source (existence)'],
        note='WGA-HRP in the central mesencephalic RF labels LC (macaque). Sign: LC neurons noradrenergic (B).'),
    "M1->TRN|same": dict(
        outcome="supported", existence="C", sign_level="C", sign=+1, atlas_sign=1, strength="none (no quantitative measure)",
        sources=_src("Kakei2001", "Swain2020"), flags=['cat only', 'single source'],
        note='No primate source found (searches: motor cortex AND thalamic reticular AND monkey; Kultas-Ilinsky 2003 M1 BDA abstract lists VL, VA, CM, CL, Pc, MD, LP, PuM, not TRN). Cat: layer VI motor corticothalamic axons give collaterals to TRN (cat only, C). Sign: cortical glutamate, extrapolated across neuron classes (judgement, C).'),
    "MGB->Aud_Cortex|same": dict(
        outcome="supported", existence="B", sign_level="C", sign=+1, atlas_sign=1, strength="none (no quantitative measure)",
        sources=_src("Scott2017", "Bhagwandin2024"), flags=['single source (existence)'],
        note='AI and R get about 90% of thalamic input from MGv (retrograde, macaque); A evidence capped at B by the Aud_Cortex row. Sign: thalamocortical glutamate (VGLUT2 as a core terminal marker, Bhagwandin 2024; no read source classifies this nucleus as core, so extrapolated, C, as for the motor thalamus).'),
    "Mammillary_Bodies->Thal_Ant|mid": dict(
        outcome="supported", existence="A", sign_level="U", sign=None, atlas_sign=1, strength="none (no quantitative measure)",
        sources=_src("Vann2007"), flags=['single source'],
        note='Retrograde tracers in AM/AV label medial mammillary neurons. Sign: no source read (U).'),
    "Nuc_Basalis->Aud_Cortex|same": dict(
        outcome="supported", existence="C", sign_level="A", sign=0, atlas_sign=0, strength="none (no quantitative measure)",
        sources=_src("Campbell1987", "Mesulam1984", "Mesulam1986"), flags=['origin inferred for this area'],
        note="ChAT fibres in monkey A1 (Campbell 1987); Ch4 is 'the major source of cholinergic innervation for the entire neocortical surface' (Mesulam 1984); A1 not traced specifically: background-level evidence, C (precedent TRN->Thal_VL; the Mesulam 1986 full text was not read). Sign: 96% of cortically projecting Ch4 neurons are ChAT+ (A)."),
    "Nuc_Basalis->PFC|same": dict(
        outcome="supported", existence="B", sign_level="A", sign=0, atlas_sign=0, strength="none (no quantitative measure)",
        sources=_src("Ghashghaei2001", "Kievit1975", "Mesulam1986", "Mesulam1984"), flags=[],
        note="Ghashghaei & Barbas 2001: the posterior nucleus basalis projects preferentially to lateral prefrontal areas (tracers in lateral PFC; A evidence, capped at B by the Nuc_Basalis row). Frontal cortex HRP labels substantia innominata (Kievit 1975; 'frontal' not specified as prefrontal); each cortical area has its own Ch4 sector (Mesulam 1986). B. Sign A."),
    "Nuc_Basalis->RF|mid": dict(
        outcome="U (no source)", existence="U", sign_level="U", sign=None, atlas_sign=0, strength="none (no quantitative measure)",
        sources=_src(), flags=['doubtful', 'remove proposal (no source, not a contradiction)'],
        note='No source found (search: nucleus basalis/substantia innominata AND brainstem/reticular AND descending AND projection). Ch4 is described as a cortical projection system (Mesulam 1984). Rodent fallback search: (substantia innominata OR basal forebrain OR nucleus basalis) AND (descending OR brainstem) AND projection AND rat AND (reticular OR pedunculopontine OR tegmentum) found no anterograde report of basalis -> RF.'),
    "OFC->Amygdala|same": dict(
        outcome="supported", existence="A", sign_level="C", sign=+1, atlas_sign=1, strength="none (no quantitative measure)",
        sources=_src("Ghashghaei2002", "Carmichael1995"), flags=[],
        note='Orbitofrontal axons terminate densely around the magnocellular basolateral nucleus and in the intercalated masses (anterograde). Sign: cortical glutamate, extrapolated across neuron classes (judgement, C).'),
    "PAG->RF|mid": dict(
        outcome="supported", existence="A", sign_level="U", sign=None, atlas_sign=1, strength="none (no quantitative measure)",
        sources=_src("Warren2023", "Hannig2006"), flags=[],
        note='cMRF retrograde labels PAG (Warren 2023); PAG injection projects to the ventrolateral pontine area (Hannig 2006). Sign U.'),
    "PFC->Amygdala|same": dict(
        outcome="supported", existence="C", sign_level="C", sign=+1, atlas_sign=1, strength="none (no quantitative measure)",
        sources=_src("Ghashghaei2002"), flags=['doubtful', 'lateral part negative (Ghashghaei 2002)', 'mapping judgement', 'remove or doubtful candidate'],
        note="Ghashghaei & Barbas 2002: medial prefrontal connections with the amygdala are robust and bidirectional; lateral prefrontal connections are 'sparse, unidirectional and ascending' (amygdala -> lateral PFC). No read source shows a PFC-row area (9, 46, 10) projecting to the amygdala; which medial areas project is not stated in the abstract, and PL/IL (Chiba 2001) are in the Cingulate row. Placement by judgement: C. Treated on the same footing as PFC->Nuc_Basalis (both lateral-PFC negative statements); here the medial part may fall in the PFC row, so not contradicted. Sign: cortical glutamate, extrapolated (C)."),
    "PFC->Nuc_Basalis|same": dict(
        outcome="U (no source)", existence="U", sign_level="C", sign=+1, atlas_sign=1, strength="none (no quantitative measure)",
        sources=_src("Ghashghaei2001", "Mesulam1984"),
        flags=["remove proposal (no supporting source; lateral part contradicted at B)", "medial 9/10 not addressed",
               "regraded at user request (2026-12-22): was 'contradicted, B'"],
        note="Ghashghaei & Barbas 2001 (tracers in lateral, medial and orbital PFC, rhesus): descending projections to the basal "
             "forebrain come 'mostly' from the posterior (limbic) medial and orbitofrontal cortex (areas 25, 32, 24 are in the "
             "Cingulate row; orbital areas in OFC); lateral prefrontal areas 'do not issue feedback projections'. Mesulam & "
             "Mufson 1984 agree (hedged). Locked table check: the PFC row is 9, 9/46d, 9/46v, 46d, 46v, 10 (A) and area 8 (C). "
             "Areas 9 and 10 extend onto the medial wall (Barbas's medial 9 and 10), which the study counts as medial PFC, not "
             "lateral; what rostral medial 9/10 send to the basal forebrain is not stated in the abstract. So 'contradicted' "
             "is too strong for the whole row: the lateral part is contradicted (B, row cap), the medial part has no "
             "supporting source, hence U. Still a remove proposal; OFC->Nuc_Basalis (B) is the replacement input."),
    "PFC->PAG|mid": dict(
        outcome="supported", existence="A", sign_level="C", sign=+1, atlas_sign=1, strength="none (no quantitative measure)",
        sources=_src("An1998"), flags=['single source'],
        note='Retrograde from PAG labels areas 9 and 10m; anterograde from 9 ends in the lateral column. Sign: cortical glutamate, extrapolated across neuron classes (judgement, C).'),
    "PFC->Raphe|mid": dict(
        outcome="supported", existence="B", sign_level="C", sign=+1, atlas_sign=1, strength="none (no quantitative measure)",
        sources=_src("Arnsten1984", "Chiba2001"), flags=[],
        note="Anterograde from dorsolateral and dorsomedial PFC: fibres 'in and adjacent to' the raphe nuclei (terminals in the nucleus not separated from adjacent ones): B. Sign: cortical glutamate, extrapolated across neuron classes (judgement, C)."),
    "PFC->Thal_MD|same": dict(
        outcome="supported", existence="A", sign_level="C", sign=+1, atlas_sign=1, strength="none (no quantitative measure)",
        sources=_src("Giguere1988"), flags=['single source'],
        note='MDpc injections retrogradely label corticothalamic cells in areas 46, 9, 8B. Sign: cortical glutamate, extrapolated across neuron classes (judgement, C).'),
    "RF->Thal_MD|mid": dict(
        outcome="supported", existence="C", sign_level="U", sign=None, atlas_sign=1, strength="none (no quantitative measure)",
        sources=_src("Hannig2006", "Erickson2004"), flags=['single source', 'mapping judgement (ventrolateral pontine vocalization area = RF)'],
        note='BDA in the ventrolateral pontine area (squirrel monkey) labels the mediodorsal nucleus. Whether this paralemniscal site counts as RF is a judgement (C). Erickson 2004 (MD retrograde) names SC, ventral midbrain, PAG, ZI, not RF. Sign U.'),
    "Raphe->PFC|mid": dict(
        outcome="supported", existence="A", sign_level="B", sign=0, atlas_sign=0, strength="none (no quantitative measure)",
        sources=_src("Porrino1982"), flags=['single source', 'mixed (raphe has non-5-HT neurons)'],
        note='HRP in dorsolateral PFC labels central superior and dorsal raphe neurons, likely serotonergic (B).'),
    "Raphe->RF|mid": dict(
        outcome="supported", existence="C", sign_level="U", sign=None, atlas_sign=0, strength="none (no quantitative measure)",
        sources=_src("Vertes1994"), flags=['rodent only', 'single source'],
        note='No primate source found (searches: raphe AND reticular formation AND (anterograde OR autoradiography) AND efferent; Warren 2023 sampled only the central mesencephalic RF). Rat PHA-L: dorsal raphe terminates moderately to densely in the mesencephalic RF, pontis oralis and caudalis, and gigantocellular nucleus (Vertes 1994): rodent-only fallback, C. Sign: the labelled DR cells are not shown to be serotonergic (U).'),
    "S1->TRN|same": dict(
        outcome="supported", existence="A", sign_level="B", sign=+1, atlas_sign=1, strength="none (no quantitative measure)",
        sources=_src("Williamson1993"), flags=['single source'],
        note='WGA-HRP in somatosensory cortex labels terminals on TRN dendrites (EM). Sign: asymmetric (excitatory-type) synapses (B).'),
    "S1->VPL|same": dict(
        outcome="supported", existence="A", sign_level="C", sign=+1, atlas_sign=1, strength="none (no quantitative measure)",
        sources=_src("DarianSmith1999"), flags=['single source'],
        note='Anterograde from areas 3b/1: corticothalamic terminal fields in VPLc. Sign: cortical glutamate, extrapolated across neuron classes (judgement, C).'),
    "Septal_Nuclei->Hippocampus|same": dict(
        outcome="supported", existence="B", sign_level="C", sign=0, atlas_sign=0, strength="none (no quantitative measure)",
        sources=_src("Amaral1980", "Saunders2007", "Insausti1987", "AmaralKurz1985"), flags=[],
        note="HRP in the hippocampal formation (Ammon's horn, dentate gyrus, subiculum) labels the medial septal nucleus and the nucleus of the diagonal band (Amaral & Cowan 1980, macaque); fornix HRP labels the same cells (Saunders 2007). A evidence, capped at B by the Septal_Nuclei row. Sign: in rat 23-77% of septohippocampal cells are ChAT+, the rest noncholinergic (Amaral & Kurz 1985, rodent); no primate transmitter source read (U); atlas 0 (ACh).  [Transmitter search, closure 2026-12-22] The C applies to the cholinergic component only (sign 0, as the atlas): 23-77% of septohippocampal cells are ChAT+ in rat (Amaral & Kurz 1985). The transmitter of the non-cholinergic part is not shown in any source read."),
    "TRN->LGB|same": dict(
        outcome="supported", existence="A", sign_level="B", sign=-1, atlas_sign=-1, strength="none (no quantitative measure)",
        sources=_src("Conley1990", "Ambardekar2003"), flags=['single source (existence)'],
        note='Galago: LGN reciprocally connected with the lateral tier of caudal TRN (WGA-HRP). Sign: TRN GABAergic (primate background, B).'),
    "TRN->VPL|same": dict(
        outcome="supported", existence="C", sign_level="B", sign=-1, atlas_sign=-1, strength="none (no quantitative measure)",
        sources=_src("Crabtree1996", "Ambardekar2003"), flags=['cat only'],
        note='No primate source found (searches: reticular nucleus AND somatosensory/ventroposterior AND monkey/primate). Cat: VB injections label a somatosensory TRN sector with a VPM/VPLm/VPLl map (C). Sign B.'),
    "Thal_Ant->Cingulate|same": dict(
        outcome="supported", existence="B", sign_level="C", sign=+1, atlas_sign=1, strength="none (no quantitative measure)",
        sources=_src("Shibata2003", "Bhagwandin2024"), flags=['single source (existence)'],
        note='Retrosplenial 29/30 and posteroventral 23b receive from the anterior nuclei (A evidence, Cingulate row cap B). Sign: thalamocortical, extrapolated (C).'),
    "Thal_MD->OFC|same": dict(
        outcome="supported", existence="A", sign_level="C", sign=+1, atlas_sign=1, strength="none (no quantitative measure)",
        sources=_src("Giguere1988", "Bhagwandin2024"), flags=['single source (existence)'],
        note='MDmc injections label terminals in areas 11, 12, 13, 14. Sign C (thalamocortical, MD not core).'),
    "Thal_MD->PFC|same": dict(
        outcome="supported", existence="A", sign_level="C", sign=+1, atlas_sign=1, strength="none (no quantitative measure)",
        sources=_src("Giguere1988", "Bhagwandin2024"), flags=['single source (existence)'],
        note='MDpc injections label terminals in areas 46, 9, 8B. Sign C.'),
    "V1->LGB|same": dict(
        outcome="supported", existence="A", sign_level="C", sign=+1, atlas_sign=1, strength="none (no quantitative measure)",
        sources=_src("Ichida2002", "Conley1990"), flags=[],
        note='V1 BDA labels corticogeniculate axons in all LGN layers (owl monkey). Sign: cortical glutamate, extrapolated across neuron classes (judgement, C).'),
    "V1->TRN|same": dict(
        outcome="supported", existence="A", sign_level="C", sign=+1, atlas_sign=1, strength="none (no quantitative measure)",
        sources=_src("Conley1990"), flags=['single source'],
        note='Galago: striate cortex projects to the lateral tier of TRN. Sign: cortical glutamate, extrapolated across neuron classes (judgement, C).'),
    "VPL->S1|same": dict(
        outcome="supported", existence="A", sign_level="C", sign=+1, atlas_sign=1, strength="none (no quantitative measure)",
        sources=_src("Chand2015", "DarianSmith1999", "Bhagwandin2024"), flags=[],
        note='Ventroposterior hand representation (VPL) -> area 3b (Chand 2015); TC neurons in VPLc labelled from 3b/1 (Darian-Smith 1999). Sign: thalamocortical glutamate (VGLUT2 as a core terminal marker, Bhagwandin 2024; no read source classifies this nucleus as core, so extrapolated, C, as for the motor thalamus).'),
})

# ── Cortico-cortical core connections (Markov et al. 2014 FLNe; scored by
#    brain_sim/scripts/stage3_markov_score.py, reviewed 2026-12-22). Sign: cortical
#    glutamate, extrapolated (C). Kept apart from PROVENANCE so the subcortical counts
#    stay as reported. ──
CORTICAL_PROVENANCE = {
    "Aud_Cortex->Temporal_Assoc|same": dict(outcome='supported', existence="B", sign_level="C", strength='strongest FLNe 0.0728 (LB->STPi), 15 testable pairs', flags=["cortico-cortical"], note='level B from TE pairs (all <= 3.9e-5); strength from STS areas (C); weak-only without the STS areas'),
    "Aud_Cortex->Wernicke|same": dict(outcome="not tested (Markov: no injected target area in the target's mapping)", existence="not tested", sign_level="C", strength="none (untestable)", flags=["cortico-cortical"], note=""),
    "Broca->M1|same": dict(outcome='supported', existence="B", sign_level="C", strength='strongest FLNe 0.000405 (44->F1), 3 testable pairs', flags=["cortico-cortical"], note='human-specific region: capped at B'),
    "Cingulate->Hippocampus|same": dict(outcome="not tested (Markov: no injected target area in the target's mapping)", existence="not tested", sign_level="C", strength="none (untestable)", flags=["cortico-cortical"], note=""),
    "Cingulate->PFC|same": dict(outcome='supported', existence="B", sign_level="C", strength='strongest FLNe 0.0937 (24c->8B), 63 testable pairs', flags=["cortico-cortical"], note=''),
    "Entorhinal_Ctx->Hippocampus|same": dict(outcome="not tested (Markov: no injected target area in the target's mapping)", existence="not tested", sign_level="C", strength="none (untestable)", flags=["cortico-cortical"], note=""),
    "Hippocampus->Entorhinal_Ctx|same": dict(outcome="not tested (Markov: no injected target area in the target's mapping)", existence="not tested", sign_level="C", strength="none (untestable)", flags=["cortico-cortical"], note=""),
    "PFC->M1|same": dict(outcome='supported', existence="A", sign_level="C", strength='strongest FLNe 0.00036 (8B->F1), 10 testable pairs', flags=["cortico-cortical"], note='A, weak: the only A-area pair 9->F1 is 4.5e-5; strength from 8B->F1 (C area); weak-only without area 8'),
    "PFC->OFC|same": dict(outcome="not tested (Markov: no injected target area in the target's mapping)", existence="not tested", sign_level="C", strength="none (untestable)", flags=["cortico-cortical"], note=""),
    "PFC->PFC|cross": dict(outcome="not tested (Markov: crossed (Markov injections are ipsilateral))", existence="not tested", sign_level="C", strength="none (untestable)", flags=["cortico-cortical"], note=""),
    "PFC->Premotor_Ctx|same": dict(outcome='supported', existence="A", sign_level="C", strength='strongest FLNe 0.116 (9->F7), 40 testable pairs', flags=["cortico-cortical"], note=''),
    "PFC->SMA|same": dict(outcome="not tested (Markov: no injected target area in the target's mapping)", existence="not tested", sign_level="C", strength="none (untestable)", flags=["cortico-cortical"], note=""),
    "Parietal_Assoc->PFC|same": dict(outcome='supported', existence="B", sign_level="C", strength='strongest FLNe 0.0345 (7m->9/46d), 70 testable pairs', flags=["cortico-cortical"], note=''),
    "Parietal_Assoc->Parietal_Assoc|cross": dict(outcome="not tested (Markov: crossed (Markov injections are ipsilateral))", existence="not tested", sign_level="C", strength="none (untestable)", flags=["cortico-cortical"], note=""),
    "Premotor_Ctx->M1|same": dict(outcome='supported', existence="A", sign_level="C", strength='strongest FLNe 0.402 (F2->F1), 5 testable pairs', flags=["cortico-cortical"], note=''),
    "S1->Temporal_Assoc|same": dict(outcome='supported', existence="B", sign_level="C", strength='strongest FLNe 0.000122 (3->TEO), 15 testable pairs', flags=["cortico-cortical"], note=''),
    "SMA->M1|same": dict(outcome='supported', existence="A", sign_level="C", strength='strongest FLNe 0.23 (F3->F1), 2 testable pairs', flags=["cortico-cortical"], note=''),
    "SMA->SMA|cross": dict(outcome="not tested (Markov: crossed (Markov injections are ipsilateral))", existence="not tested", sign_level="C", strength="none (untestable)", flags=["cortico-cortical"], note=""),
    "Temporal_Assoc->Entorhinal_Ctx|same": dict(outcome="not tested (Markov: no injected target area in the target's mapping)", existence="not tested", sign_level="C", strength="none (untestable)", flags=["cortico-cortical"], note=""),
    "Temporal_Assoc->PFC|same": dict(outcome='supported', existence="B", sign_level="C", strength='strongest FLNe 0.0348 (STPr->10), 98 testable pairs', flags=["cortico-cortical"], note=''),
    "Temporal_Assoc->Temporal_Assoc|cross": dict(outcome="not tested (Markov: crossed (Markov injections are ipsilateral))", existence="not tested", sign_level="C", strength="none (untestable)", flags=["cortico-cortical"], note=""),
    "V1->Parietal_Assoc|same": dict(outcome='supported', existence="B", sign_level="C", strength='strongest FLNe 2.68e-05 (V1->7m), 4 testable pairs', flags=["cortico-cortical", "weak-only"], note='weak-only (strongest < 1e-4); indirect via V2, V4, MT'),
    "V1->Temporal_Assoc|same": dict(outcome='indirect via X', existence="C", sign_level="C", strength='strongest FLNe 0 (V1->TEO), 5 testable pairs', flags=["cortico-cortical"], note='indirect via V2/V4/MT (direct: 5 pairs all zero); kept, labelled indirect (user decision)'),
    "Wernicke->Broca|same": dict(outcome="not tested (Markov: no injected target area in the target's mapping)", existence="not tested", sign_level="C", strength="none (untestable)", flags=["cortico-cortical"], note=""),
}


# ── Atlas v1 additions (user decisions 2026-12-22): 16 connections ──
PROVENANCE.update({
    "PFC->Caudate|same": dict(
        outcome="supported", existence="A", sign_level="C", sign=+1, atlas_sign=+1, strength="none (no quantitative measure)",
        sources=_src("Selemon1985"), flags=['added in atlas v1 (user decision 2026-12-22)', '1 abstract'],
        note='Dorsolateral frontal cortex projects in a longitudinal strip to the central caudate (anterograde, rhesus). Sign: cortical glutamate, extrapolated across neuron classes (C).'),
    "PFC->Putamen|same": dict(
        outcome="supported", existence="A", sign_level="C", sign=+1, atlas_sign=+1, strength="none (no quantitative measure)",
        sources=_src("Selemon1985"), flags=['added in atlas v1 (user decision 2026-12-22)', '1 abstract'],
        note='The same strip continues through the internal capsule into the putamen. Sign: cortical glutamate, extrapolated across neuron classes (C).'),
    "OFC->Caudate|same": dict(
        outcome="supported", existence="A", sign_level="C", sign=+1, atlas_sign=+1, strength="none (no quantitative measure)",
        sources=_src("Haber1995", "Selemon1985"), flags=['added in atlas v1 (user decision 2026-12-22)'],
        note='OFC -> medial edge of the caudate (anterograde). Sign: cortical glutamate, extrapolated across neuron classes (C).'),
    "OFC->Nuc_Accumbens|same": dict(
        outcome="supported", existence="A", sign_level="C", sign=+1, atlas_sign=+1, strength="none (no quantitative measure)",
        sources=_src("Haber1995"), flags=['added in atlas v1 (user decision 2026-12-22)', '1 abstract'],
        note='OFC -> core of the nucleus accumbens (anterograde). Sign: cortical glutamate, extrapolated across neuron classes (C).'),
    "Premotor_Ctx->Putamen|same": dict(
        outcome="supported", existence="A", sign_level="C", sign=+1, atlas_sign=+1, strength="none (no quantitative measure)",
        sources=_src("Takada1998"), flags=['added in atlas v1 (user decision 2026-12-22)', '1 abstract'],
        note='PMd/PMv forelimb -> dorsomedial putamen (anterograde after ICMS). Sign: cortical glutamate, extrapolated across neuron classes (C).'),
    "SMA->Putamen|same": dict(
        outcome="supported", existence="A", sign_level="C", sign=+1, atlas_sign=+1, strength="none (no quantitative measure)",
        sources=_src("Takada1998"), flags=['added in atlas v1 (user decision 2026-12-22)', '1 abstract'],
        note='SMA -> medial putamen (anterograde after ICMS). Sign: cortical glutamate, extrapolated across neuron classes (C).'),
    "Caudate->SNr|same": dict(
        outcome="supported", existence="A", sign_level="B", sign=-1, atlas_sign=-1, strength="none (no quantitative measure)",
        sources=_src("Hedreen1991", "Parent1984b", "Haber2000", "Kita2006"), flags=['added in atlas v1 (user decision 2026-12-22)'],
        note='Caudate injections give substantial SN projections with terminal fields in pars reticularis (Hedreen & DeLong 1991); striatonigral neurons mostly in the caudate (Parent 1984). Sign as Putamen->SNr (B).'),
    "STN->GPe|same": dict(
        outcome="supported", existence="A", sign_level="A", sign=+1, atlas_sign=+1, strength="none (no quantitative measure)",
        sources=_src("Sato2000STN", "Shink1996"), flags=['added in atlas v1 (user decision 2026-12-22)'],
        note='All four STN pallidal neuron types reach GPe (single-axon, Sato 2000). Sign as STN->GPi (A).'),
    "GPe->GPi|same": dict(
        outcome="supported", existence="A", sign_level="B", sign=-1, atlas_sign=-1, strength="none (no quantitative measure)",
        sources=_src("Hazrati1990", "Sato2000GPe", "Kita2006"), flags=['added in atlas v1 (user decision 2026-12-22)'],
        note='GPe fibres with large varicosities around GPi somata (Hazrati 1990; Sato 2000). Sign as GPe->SNr (B).'),
    "SMA->STN|same": dict(
        outcome="supported", existence="A", sign_level="B", sign=+1, atlas_sign=+1, strength="none (no quantitative measure)",
        sources=_src("Nambu1996", "Mathai2015"), flags=['added in atlas v1 (user decision 2026-12-22)', '1 abstract (existence)'],
        note='SMA -> medial STN (anterograde after ICMS; hyperdirect). Sign: VGluT1 cortical terminals in STN (Mathai 2015, B).'),
    "Nuc_Accumbens->SNr|same": dict(
        outcome="supported", existence="A", sign_level="B", sign=-1, atlas_sign=-1, strength="none (no quantitative measure)",
        sources=_src("LyndBalta1994a", "Kita2006"), flags=['added in atlas v1 (user decision 2026-12-22)', '1 abstract (existence)'],
        note='Ventral striatum innervates medial pars reticulata (anterograde). Sign as Nuc_Accumbens->GPi (B).'),
    "Nuc_Accumbens->GPe|same": dict(
        outcome="supported", existence="A", sign_level="B", sign=-1, atlas_sign=-1, strength="none (no quantitative measure)",
        sources=_src("Haber1990", "Kita2006"), flags=['added in atlas v1 (user decision 2026-12-22)', '1 abstract (existence)'],
        note='Ventral striatum terminates in the rostral pole of GPe. Sign as Nuc_Accumbens->GPi (B).'),
    "SNr->Thal_MD|same": dict(
        outcome="supported", existence="B", sign_level="C", sign=-1, atlas_sign=-1, strength="none (no quantitative measure)",
        sources=_src("Ilinsky1985", "Pare1990"), flags=['added in atlas v1 (user decision 2026-12-22)', '1 abstract (existence)', 'closes the PFC loop'],
        note='SN -> MDmc, MDmf, MDpc, MDdc (SN compartment not named, B). No other basal ganglia–thalamus–PFC route exists in the atlas (the NAc->Habenula->VTA->PFC dopamine route is not thalamic). Sign as SNr->Thal_VA (C).'),
    "Inf_Olive->Vermis|mid": dict(
        outcome="supported", existence="B", sign_level="U", sign=+1, atlas_sign=+1, strength="none (no quantitative measure)",
        sources=_src("Brodal1981"), flags=['added in atlas v1 (user decision 2026-12-22)', '1 abstract', 'side: n/a (midline)'],
        note='Vermal lobules V, VII, VIII receive from caudal MAO (zone A); Vermis row B. Sign as the other climbing-fibre edges (U).'),
    "Vermis->Interposed_Fastigial|mid": dict(
        outcome="supported", existence="B", sign_level="B", sign=-1, atlas_sign=-1, strength="none (no quantitative measure)",
        sources=_src("Haines1991", "Crook2007", "Uematsu2022"), flags=['added in atlas v1 (user decision 2026-12-22)', '1 abstract (existence)', 'side: n/a (midline)'],
        note='A zone (vermis) -> medial (fastigial) nucleus; Vermis row B. Sign: Purkinje cells GABAergic (B, as Cerebellar_Ctx->deep nuclei).'),
    "OFC->Nuc_Basalis|same": dict(
        outcome="supported", existence="B", sign_level="C", sign=+1, atlas_sign=+1, strength="none (no quantitative measure)",
        sources=_src("Ghashghaei2001", "Mesulam1984"), flags=['added in atlas v1 (user decision 2026-12-22)'],
        note='Posterior orbitofrontal cortex -> diagonal band and anterior nucleus basalis; Nuc_Basalis row B. Replaces PFC->Nuc_Basalis. Sign: cortical glutamate, extrapolated across neuron classes (C).'),
})

# ── Atlas v1 removals: no source found (not disproved). Records kept for history. ──
REMOVED_V1 = (
    "Cerebellar_Ctx_Motor->Vermis|mid", "Cerebellar_Ctx_Sensory->Vermis|mid",
    "Vermis->Cerebellar_Ctx_Motor|mid", "Vermis->Cerebellar_Ctx_Sensory|mid",
    "Thal_VA->Thal_VL|same", "Thal_VL->Thal_VA|same",
    "Dentate->TRN|same", "TRN->Dentate|same",
    "Nuc_Basalis->RF|mid", "PFC->Nuc_Basalis|same",
)
for _k in REMOVED_V1:
    PROVENANCE[_k]["flags"] = PROVENANCE[_k]["flags"] + ["removed in atlas v1: no source found (not disproved)"]

# Decisions recorded at closure (2026-12-22)
for _k in ("Habenula->VTA|mid", "Habenula->Raphe|mid"):
    PROVENANCE[_k]["flags"] = PROVENANCE[_k]["flags"] + [
        "net-effect exception (user decision D4b): atlas -1 kept for a glutamatergic source; stands for "
        "LHb -> RMTg (GABA) -> target. Method artifact, type 2: the model has no RMTg population"]
for _k in ("Amygdala->VTA|mid", "Amygdala->Locus_Coeruleus|same"):
    PROVENANCE[_k]["flags"] = PROVENANCE[_k]["flags"] + [
        "sign disputed (user decision D5, deferred): atlas +1 kept; revisit before the Stage 4 pre-registration "
        "(Amygdala is LC's only input, so a flip could silence LC)"]
PROVENANCE["Nuc_Accumbens->Habenula|same"]["flags"] = PROVENANCE["Nuc_Accumbens->Habenula|same"]["flags"] + [
    "kept in atlas v1 (open): its replacement GPi->Habenula was skipped overnight as a conservative call: "
    "net excitatory in primate physiology (Hong & Hikosaka 2013, sign level B; electrical stimulation may also recruit passing fibres); transmitter not shown (Hong & Hikosaka 2008); in rodents, entopeduncular->LHb terminals co-release glutamate and GABA (Shabel et al. 2014, background). User to decide whether level-B physiology is enough to add GPi->Habenula as +1"]

# ── Atlas v2 (Stage 4 branch, user decision 2026-12-22, item 7) ──
PROVENANCE["Nuc_Accumbens->Habenula|same"]["flags"] = PROVENANCE["Nuc_Accumbens->Habenula|same"]["flags"] + [
    "removed in atlas v2: no source found (not disproved); replaced by GPi->Habenula (user decision)"]
PROVENANCE["GPi->Habenula|same"] = dict(
    outcome="supported", existence="A", sign_level="B", sign=+1, atlas_sign=+1,
    strength="none (no quantitative measure)",
    sources=_src("Parent1981", "Hong2008", "Hong2013", "Shabel2014"),
    flags=["added in atlas v2 (user decision 2026-12-22)",
           "transmitter not shown in primates; recorded as Glutamate (net effect)"],
    note="Habenula HRP injections label rostral GPi in squirrel monkey (Parent 1981); antidromically identified "
         "LHb-projecting GPb neurons in macaque (Hong & Hikosaka 2008). Sign: GPb/GPi stimulation excites LHb at short "
         "latency (Hong & Hikosaka 2013, B; stimulation may recruit passing fibres). Rodent EP->LHb terminals co-release "
         "glutamate and GABA (Shabel 2014, background).")

# Deferred items and the stage by which each must be decided (user decision 2026-12-22)
DEFERRED = {
    "D3: reward error external (i) vs in-circuit (ii); NAc->SNc and Caudate->SNc": "Stage 4 pre-registration",
    "D5: Amygdala->VTA and Amygdala->LC sign": "before the Stage 4 pre-registration",
    "34 cortico-cortical add candidates": "before Stage 7",
    "Stage 5 cerebellar additions (Interposed->Inf_Olive, Interposed->Thal_VL, SMA/Interposed->Pontine, ...)": "Stage 5",
    "Stage 6 hippocampal additions (Hippocampus<->Thal_Ant; LC, raphe, VTA, basalis, amygdala -> hippocampus)": "Stage 6",
    "new node RMTg": "Stage 4 pre-registration (only if D4 moves to option c)",
    "new node CM/PF (thalamostriatal)": "Stage 4 pre-registration",
    "new nodes CL, NRTP": "Stage 5",
    "new nodes SC, ZI; amygdala split": "before Stage 7",
    "diffuse modulatory projections (LC, raphe, basalis -> all cortex)": "the stage that uses neuromodulation; at latest before Stage 7",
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
        ("Caudate->SNr", "A", "Hedreen1991, Parent1984b, Haber2000", "central striatum projects to a wide range of SN; the atlas striatonigral "
         "direct pathway comes only from Putamen (no Caudate->SNr)"),
        ("Caudate->SNc", "A", "Hedreen1991, Haber2000", "central striatum projects to a wide range of SN (central striatum ~ caudate)"),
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
        ("Interposed_Fastigial/Dentate->Thal_VA", "B, weak (nucleus not separated)", "Sakai1996", "cerebellothalamic territory extends anteriorly into VLo and VApc "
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
    "batch4": [
        # user-named checks
        ("PFC<->Thal_MD", "both directions already in the atlas", "Giguere1988", "graded A in batch 4"),
        ("PFC->Locus_Coeruleus", "B", "Arnsten1984, Chiba2001", "fibres 'in and adjacent to' LC from dorsolateral and dorsomedial "
         "PFC, densest medial to LC; orbital PFC does not project"),
        ("Locus_Coeruleus->Cingulate", "B", "Porrino1982", "anterior cingulate HRP labels LC (Cingulate row B)"),
        ("Locus_Coeruleus->Temporal_Assoc", "B", "Webster1993", "TE/TEO receive LC input (Temporal row B)"),
        ("Locus_Coeruleus->M1", "B", "Simonyan2005", "inferior motor (larynx) cortex labels LC; M1 vs premotor not separated"),
        ("Locus_Coeruleus->Hippocampus", "A", "Amaral1980", "hippocampal formation HRP labels locus coeruleus (macaque)"),
        ("Raphe->OFC", "A", "Porrino1982", "orbital HRP labels dorsal raphe and central superior nuclei"),
        ("Raphe->Cingulate", "B", "Porrino1982", "anterior cingulate HRP labels raphe (Cingulate row B)"),
        ("Raphe->Temporal_Assoc", "B", "Webster1993", "TE/TEO receive dorsal and median raphe input"),
        ("Raphe->M1", "B", "Simonyan2005", "larynx motor cortex labels median and dorsal raphe"),
        ("Raphe->Aud_Cortex", "C", "Campbell1987", "dense serotonin fibres in monkey A1 (origin not traced; background level)"),
        ("Raphe->Hippocampus", "A", "Amaral1980, Saunders2007", "hippocampal formation HRP labels centralis superior and dorsal raphe"),
        ("Nuc_Basalis->M1", "B", "Simonyan2005", "larynx motor cortex labels basal nucleus of Meynert"),
        ("Nuc_Basalis->Temporal_Assoc", "B", "Webster1993", "TE/TEO receive basal nucleus input"),
        ("Nuc_Basalis->all neocortex", "C (background)", "Mesulam1984, Mesulam1986", "Ch4 innervates 'the entire neocortical surface'"),
        ("Nuc_Basalis->Hippocampus", "B (row cap)", "Amaral1980", "hippocampal formation HRP labels substantia innominata and basal "
         "nucleus of Meynert; Nuc_Basalis row B"),
        # other gaps from sources read
        ("OFC->Nuc_Basalis", "B (row cap)", "Ghashghaei2001, Mesulam1984", "posterior orbitofrontal cortex -> diagonal band and anterior "
         "nucleus basalis; Nuc_Basalis row B"),
        ("Amygdala->Nuc_Basalis", "B (row cap)", "Price1981", "central nucleus -> basal nucleus of Meynert (heavy); Nuc_Basalis row B"),
        ("Amygdala->Raphe", "A", "Price1981", "central nucleus fibres give collaterals to the raphe nuclei"),
        ("OFC->PAG", "A", "An1998", "orbital 13a, Iai, 12o, 12l -> ventrolateral PAG column"),
        ("Cingulate->PAG", "B", "An1998", "areas 25, 32, 24b -> PAG (Cingulate row B)"),
        ("Cingulate->Amygdala", "B", "Carmichael1995, Chiba2001", "medial wall 24, 32 and PL/IL connected with the amygdala"),
        ("Cingulate->Raphe / LC", "B", "Chiba2001", "PL/IL -> dorsal raphe, LC"),
        ("Habenula->RF", "A", "Warren2023", "habenula labelled from the central mesencephalic RF"),
        ("VTA->Hippocampus", "A", "Amaral1980", "hippocampal formation HRP labels VTA"),
        ("Thal_Ant->Hippocampus", "B", "Amaral1980", "hippocampal formation HRP labels the anterior nuclear complex; termination "
         "may be presubicular (not in the Hippocampus row)"),
        ("Amygdala->Hippocampus", "A", "Amaral1980", "hippocampal formation HRP labels basolateral nucleus"),
        ("RF/PAG->Hippocampus", "A", "Amaral1980", "hippocampal formation HRP labels tegmental reticular fields and central gray"),
        ("Hippocampus->Thal_Ant", "A", "Carmichael1995", "rostral subiculum -> anteromedial thalamic nucleus"),
        ("Temporal_Assoc->TRN", "B", "Webster1993", "TE/TEO project to the thalamic reticular nucleus"),
        # LC inputs, named exception (rodent only, B). Monosynaptic rabies: EnvA-pseudotyped, glycoprotein-deleted virus
        # spreads one synapse from Dbh-Cre (noradrenergic) starter cells, which is the design argument required by amendment 2.
        ("Vermis->Locus_Coeruleus", "B, rodent only", "Schwarz2015", "Purkinje cells, enriched in ipsilateral medial zones, give "
         "direct input to LC-NE neurons; gephyrin+ contacts on TH+ dendrites"),
        ("Interposed_Fastigial/Dentate->Locus_Coeruleus", "B, rodent only", "Schwarz2015", "deep cerebellar nuclei contribute a "
         "significant fraction of direct input (nucleus not separated)"),
        ("RF->Locus_Coeruleus", "B, rodent only", "Schwarz2015", "midbrain reticular nucleus, paragigantocellular/gigantocellular, "
         "intermediate and lateral reticular nuclei among inputs"),
    ],
}


LEVELS = ("A", "B", "C", "U")


def level_counts(records=None):
    """Count existence levels of edges not contradicted (contradicted edges are counted apart). Any existence value that is not exactly A/B/C/U (e.g. 'not tested (direct
    edge)') counts as 'not tested'; route_level is never counted."""
    records = PROVENANCE if records is None else records
    out = {k: 0 for k in LEVELS + ("not tested", "contradicted")}
    for r in records.values():
        if r["outcome"] == "contradicted":
            out["contradicted"] += 1  # evidence against the edge, not support
        else:
            out[r["existence"] if r["existence"] in LEVELS else "not tested"] += 1
    return out
