"""
Region-to-area matching table for Stage 3 (atlas validation).

Matches each simulation-core atlas region to the areas of the Markov et al.
(2014) 91-area macaque parcellation (cortex), or to the structure names used in
primate source papers (subcortex). Pure data, no behaviour.

Pre-registration (brain_sim/HANDOFF.md, "Stage 3 — pre-registration", its
addition sections and the 2026-12-22 amendment): this table is fixed, reviewed
and committed before any connection data are downloaded, and it is not changed
after scores are seen. Any later change is reported with both versions.

Matching rule (applied to every row):
* the atlas definition (brain/data.py NODE_METADATA) decides;
* an area outside the definition is matched only if a cited source places it
  there, or, when the atlas has no other region for it, as a labelled
  judgement call (mapping confidence C) that is listed in JUDGEMENT_AREAS;
  judgement areas in PFC, Temporal_Assoc and Parietal_Assoc form the
  SENSITIVITY_SET that is scored both ways (user decision, 2026-12-22);
* every one of Markov's 91 areas is accounted for exactly once; no area
  belongs to two regions; where regions overlap the area goes to the region
  its source names;
* cortical area names come from the table cells of Markov et al. 2014
  (J Comp Neurol 522:225, same M132 atlas), names only. The FLNe file may spell
  them differently (e.g. 8l, Core, ENTO); aliases are resolved by name only.

Mapping confidence per area (amendment 7a: an edge's level cannot exceed it):
* A: the area-to-region claim was read in a source (abstract or text), or the
  atlas definition names the same area, or the region and the source structure
  are the same named structure;
* B: a source is cited but the specific claim was not read in the text;
* C: judgement call, no source.
"""

# ── Sources (all looked up in PubMed / Europe PMC, 2026-12-21/22) ─────────────
# key: (reference, what was checked)
SOURCES = {
    "Markov2014JCN": ("Markov et al. 2014, J Comp Neurol 522:225-259, doi 10.1002/cne.23458",
                      "area names only (table cells)"),
    "Matelli1991":   ("Matelli, Luppino & Rizzolatti 1991, J Comp Neurol 311:445, doi 10.1002/cne.903110402",
                      "abstract: F1 = area 4; mesial F3 (caudal) and F6 (rostral); dorsal F2 (caudal) and F7 (rostral)"),
    "Rizzolatti1998": ("Rizzolatti, Luppino & Matelli 1998, Electroencephalogr Clin Neurophysiol 106:283, doi 10.1016/s0013-4694(98)00022-4",
                       "citation: motor cortex as a mosaic of areas (abstract); F4/F5 as ventral premotor not read in text"),
    "Petrides1999":  ("Petrides & Pandya 1999, Eur J Neurosci 11:1011, doi 10.1046/j.1460-9568.1999.00518.x",
                      "abstract: dorsolateral prefrontal areas 9, 46, 9/46 in human and macaque (area 8 not in the claim read)"),
    "Petrides2002":  ("Petrides & Pandya 2002, Eur J Neurosci 16:291, doi 10.1046/j.1460-9568.2001.02090.x",
                      "abstract: macaque homologue of human area 45, below 9/46v"),
    "Petrides2005":  ("Petrides, Cadoret & Mackey 2005, Nature 435:1235, doi 10.1038/nature03628",
                      "abstract: macaque area 44, architectonically comparable to human area 44 (Broca)"),
    "Petrides2009":  ("Petrides & Pandya 2009, PLoS Biol 7:e1000170, doi 10.1371/journal.pbio.1000170",
                      "abstract: homologues of areas 44 and 45 (45A, 45B) of Broca's region in the macaque"),
    "Carmichael1994": ("Carmichael & Price 1994, J Comp Neurol 346:366, doi 10.1002/cne.903460305",
                       "abstract: orbital and medial prefrontal areas; Walker's 10-14 subdivided (OPro/OPAI not in the part read)"),
    "Vogt2005":      ("Vogt 2005, Nat Rev Neurosci 6:533, doi 10.1038/nrn1704",
                      "citation: four-region cingulate model (abstract); area list not read in text"),
    "KaasHackett2000": ("Kaas & Hackett 2000, PNAS 97:11793, doi 10.1073/pnas.97.22.11793",
                        "abstract: core (AI, R, RT), belt, lateral parabelt (rostral and caudal); MGv projects to the core"),
    "Galaburda1983": ("Galaburda & Pandya 1983, J Comp Neurol 221:169, doi 10.1002/cne.902210206",
                      "citation: superior temporal region fields (abstract); Tpt as Wernicke homologue not read in text"),
    "Kaas1983":      ("Kaas 1983, Physiol Rev 63:206, doi 10.1152/physrev.1983.63.1.206",
                      "citation: first somatosensory area; no abstract in PubMed"),
    "LewisVanEssen2000": ("Lewis & Van Essen 2000, J Comp Neurol 428:112",
                          "citation: architectonically defined parietal areas incl. VIP, LIP (abstract); "
                          "their placement in the superior parietal lobule not read"),
    "Felleman1991":  ("Felleman & Van Essen 1991, Cereb Cortex 1:1, doi 10.1093/cercor/1.1.1-a",
                      "citation: area list (TEO, TE, STP, MT, ...) not read in text"),
    "Witter1991":    ("Witter & Amaral 1991, J Comp Neurol 307:437, doi 10.1002/cne.903070308",
                      "abstract: hippocampal formation = dentate gyrus, CA1-CA3, subiculum; entorhinal cortex"),
    "Ilinsky1987":   ("Ilinsky & Kultas-Ilinsky 1987, J Comp Neurol 262:331, doi 10.1002/cne.902620303",
                      "abstract: VA = basal ganglia territory: VAmc (nigral), VAdc (= VLo of Olszewski) and VApc (pallidal); "
                      "VL = cerebellar territory, 'does not receive basal ganglia projections': area X, VPLo, VLc, VLps; "
                      "VM (VLm) an intermediate zone"),
    "Mesulam1983":   ("Mesulam, Mufson, Levey & Wainer 1983, J Comp Neurol 214:170, doi 10.1002/cne.902140206",
                      "citation: septal area, diagonal band nuclei, nucleus basalis (title); no abstract in PubMed"),
    "Haber2000":     ("Haber, Fudge & McFarland 2000, J Neurosci 20:2369, doi 10.1523/JNEUROSCI.20-06-02369.2000",
                      "citation: striatal shell / dorsolateral striatum (title)"),
    "Voogd1998":     ("Voogd & Glickstein 1998, Trends Neurosci 21:370, doi 10.1016/s0166-2236(98)01318-6",
                      "citation: cerebellar anatomy; vermal / intermediate / lateral zones not read in text"),
    "SARM2021":      ("Hartig et al. 2021, NeuroImage 235:117996, doi 10.1016/j.neuroimage.2021.117996",
                      "abstract: Subcortical Atlas of the Rhesus Macaque, 210 primary ROIs, Paxinos nomenclature"),
    "AtlasDescription": ("brain/data.py NODE_METADATA description of the region", "the atlas's own definition"),
}

# ── Markov et al. 2014: the 91 areas of the M132 atlas ───────────────────────
MARKOV_AREAS = (
    "1", "2", "3", "5", "9", "10", "11", "12", "13", "14", "23", "25", "31", "32", "44",
    "24a", "24b", "24c", "24d", "29/30", "45A", "45B", "46d", "46v",
    "7A", "7B", "7m", "7op", "8B", "8L", "8m", "8r", "9/46d", "9/46v",
    "AIP", "CORE", "DP", "ENTORHINAL", "F1", "F2", "F3", "F4", "F5", "F6", "F7",
    "FST", "Gu", "INSULA", "IPa", "LB", "LIP", "MB", "MIP", "MST", "MT",
    "OPAI", "OPRO", "PBc", "PBr", "PERIRHINAL", "PGa", "PIP", "PIRIFORM",
    "Parainsula", "Pro.St.", "ProM", "SII", "STPc", "STPi", "STPr", "SUBICULUM",
    "TEMPORAL_POLE", "TEO", "TEOm", "TEa/ma", "TEa/mp", "TEad", "TEav", "TEpd",
    "TEpv", "TH/TF", "TPt", "V1", "V2", "V3", "V3A", "V4", "V4t", "V6", "V6A", "VIP",
)

# ── Core cortical regions → Markov areas ─────────────────────────────────────
# region: ({area: mapping confidence}, source keys, note)
CORTICAL_AREA_MAP = {
    "V1": ({"V1": "A"}, ("AtlasDescription",),
           "atlas: Brodmann 17 = Markov V1 (same area)"),
    "S1": ({"1": "A", "2": "A", "3": "A"}, ("AtlasDescription", "Kaas1983"),
           "atlas: Brodmann 3, 1, 2 (same areas)"),
    "M1": ({"F1": "A"}, ("Matelli1991",), "F1 = area 4"),
    "Premotor_Ctx": ({"F2": "A", "F7": "A", "F4": "B", "F5": "B", "ProM": "C"},
                     ("Matelli1991", "Rizzolatti1998", "AtlasDescription"),
                     "atlas: lateral area 6. Dorsal F2/F7 (Matelli 1991, abstract); ventral F4/F5 (Rizzolatti 1998, "
                     "not read in text); ProM: judgement"),
    "SMA": ({"F3": "A", "F6": "A"}, ("Matelli1991", "AtlasDescription"),
            "atlas: medial area 6. F3 and F6 are the mesial area-6 fields"),
    "PFC": ({"9": "A", "9/46d": "A", "9/46v": "A", "46d": "A", "46v": "A", "10": "A",
             "8B": "C", "8L": "C", "8m": "C", "8r": "C"},
            ("Petrides1999", "AtlasDescription"),
            "atlas: Brodmann 9/46/10. Area 8: judgement call with no source read; the atlas has no FEF "
            "or other area-8 region"),
    "OFC": ({"11": "A", "12": "A", "13": "A", "14": "A", "OPRO": "B", "OPAI": "C"},
            ("Carmichael1994", "AtlasDescription"),
            "atlas: ventral prefrontal. Orbital areas; medial 25/32 go to Cingulate (user-approved); 10 to PFC "
            "(atlas names 10). OPAI (orbital agranular insula) here rather than Insula: judgement"),
    "Cingulate": ({a: "B" for a in ("23", "24a", "24b", "24c", "24d", "25", "29/30", "31", "32")},
                  ("Vogt2005", "AtlasDescription"),
                  "atlas: medial cortex. 24c/24d (cingulate motor areas) stay here, not in SMA (medial area 6)"),
    "Broca": ({"44": "A", "45A": "A", "45B": "A"}, ("Petrides2005", "Petrides2009", "Petrides2002"),
              "human-specific region: edges capped at level B (pre-registration)"),
    "Aud_Cortex": ({"CORE": "B", "LB": "B", "MB": "B"}, ("KaasHackett2000", "AtlasDescription"),
                   "atlas: Brodmann 41/42, read as core and belt (Kaas & Hackett name core/belt/parabelt; the "
                   "41/42 = core + belt equivalence was not read, hence B). Rostral parabelt left unmatched"),
    "Wernicke": ({"TPt": "B", "PBc": "C"}, ("Galaburda1983", "AtlasDescription"),
                 "human-specific region: capped at level B. Atlas: 'left posterior superior temporal'; the caudal "
                 "parabelt lies on the posterior STG, so PBc is added as a judgement call"),
    "Parietal_Assoc": ({"5": "B", "7m": "B", "AIP": "B", "LIP": "B", "MIP": "B", "VIP": "B", "PIP": "B",
                        "V6A": "B", "7A": "C", "7B": "C"},
                       ("LewisVanEssen2000", "AtlasDescription"),
                       "atlas: superior parietal lobule / dorsal stream. LIP, AIP and VIP lie in the intraparietal "
                       "sulcus, not strictly the superior lobule; they are admitted through the definition's "
                       "dorsal-stream clause (B, placement not read). 7A/7B are macaque inferior parietal lobule; "
                       "the atlas has no other parietal region, so they are a judgement call (sensitivity set). "
                       "Opercular 7op goes with SII (unmatched)"),
    "Temporal_Assoc": ({"TEO": "B", "TEOm": "B", "TEpd": "B", "TEpv": "B", "TEad": "B", "TEav": "B",
                        "TEa/ma": "B", "TEa/mp": "B",
                        "STPr": "C", "STPi": "C", "STPc": "C", "IPa": "C", "PGa": "C", "TEMPORAL_POLE": "C"},
                       ("Felleman1991", "AtlasDescription"),
                       "atlas: inferior temporal, ventral stream endpoint. TE/TEO areas: B. Superior temporal "
                       "sulcus polysensory areas and the temporal pole lie outside the definition; the atlas has "
                       "no other region for them, so they are a judgement call (sensitivity set)"),
    "Entorhinal_Ctx": ({"ENTORHINAL": "A"}, ("Witter1991",), "area 28"),
    "Hippocampus": ({"SUBICULUM": "A"}, ("Witter1991",),
                    "only the subiculum is in Markov's parcellation; CA fields and dentate gyrus are not, "
                    "so a missing subiculum connection is 'not tested' for Hippocampus (amendment 7c)"),
}

# ── Judgement calls (mapping confidence C) ───────────────────────────────────
JUDGEMENT_AREAS = {
    "PFC": ("8B", "8L", "8m", "8r"),
    "Temporal_Assoc": ("STPr", "STPi", "STPc", "IPa", "PGa", "TEMPORAL_POLE"),
    "Parietal_Assoc": ("7A", "7B"),
    "OFC": ("OPAI",),
    "Premotor_Ctx": ("ProM",),
    "Wernicke": ("PBc",),
}

# Areas removed in the second scoring (user decision, 2026-12-22).
SENSITIVITY_SET = {r: JUDGEMENT_AREAS[r] for r in ("PFC", "Temporal_Assoc", "Parietal_Assoc")}

# ── Markov areas matched to atlas regions outside the core (not scored now) ──
NONCORE_AREA_MAP = {
    "Insula":       ("INSULA", "Gu", "Parainsula"),
    "Piriform_Ctx": ("PIRIFORM",),
}

# ── Markov areas with no atlas region: (areas, reason) ───────────────────────
UNMATCHED_AREAS = {
    "extrastriate visual": (("V2", "V3", "V3A", "V4", "V4t", "MT", "MST", "FST", "V6", "DP", "Pro.St."),
                            "the atlas has no extrastriate visual region"),
    "parietal operculum":  (("SII", "7op"), "the atlas has no second somatosensory region"),
    "parahippocampal":     (("PERIRHINAL", "TH/TF"), "the atlas has no perirhinal or parahippocampal region"),
    "rostral auditory parabelt": (("PBr",),
                                  "outside both candidate definitions: Aud_Cortex is 41/42 (core and belt); Wernicke "
                                  "is posterior superior temporal, and PBr is rostral"),
}

# ── Core subcortical regions → structure names in primate sources ───────────
# region: (names, mapping confidence, source keys, note). Fixed before any source
# is read for scoring. "A" here means the region and the source structure are
# the same named structure, or the claim was read in an abstract.
SUBCORTICAL_NAME_MAP = {
    "Amygdala":      ("amygdaloid complex: basolateral, central, medial and cortical nuclei", "A", ("SARM2021",), ""),
    "Caudate":       ("caudate nucleus (head, body, tail)", "A", ("SARM2021", "Haber2000"), ""),
    "Putamen":       ("putamen", "A", ("SARM2021", "Haber2000"), ""),
    "Nuc_Accumbens": ("nucleus accumbens (core and shell), ventral striatum", "A", ("SARM2021", "Haber2000"), ""),
    "GPe":           ("external globus pallidus (GPe)", "A", ("SARM2021",), ""),
    "GPi":           ("internal globus pallidus (GPi)", "A", ("SARM2021",), ""),
    "SNc":           ("substantia nigra pars compacta (A9)", "A", ("SARM2021",), ""),
    "SNr":           ("substantia nigra pars reticulata", "A", ("SARM2021",), ""),
    "STN":           ("subthalamic nucleus", "A", ("SARM2021",), ""),
    "VTA":           ("ventral tegmental area (A10)", "A", ("SARM2021",), ""),
    "Thal_MD":       ("mediodorsal nucleus: MDmc, MDpc, MDdc/MDmf", "A", ("SARM2021",), ""),
    "Thal_VA":       ("basal ganglia territory: VAmc, VAdc and VApc (Ilinsky); VA and VLo (Olszewski); "
                      "VA and VLa (Jones / Hirai-Jones)", "A", ("Ilinsky1987",),
                      "defined by input (atlas: basal-ganglia-recipient). VM (VLm) is in neither VA nor VL. A "
                      "thalamic name not listed in the Thal_VA / Thal_VL rows leaves the edge not tested. "
                      "Jones names: VLa pallidal-recipient, VLp cerebellar-recipient (convention as reported by the "
                      "reviewer; not read in a source here), so a source that uses the Jones names gets mapping "
                      "confidence B; Ilinsky and Olszewski names keep A"),
    "Thal_VL":       ("cerebellar territory: VL (Ilinsky); area X, VPLo, VLc, VLps (Olszewski); "
                      "VLp (Jones / Hirai-Jones)", "A", ("Ilinsky1987",),
                      "defined by input (atlas: cerebellar-recipient). A source that uses the Jones name VLp "
                      "gets mapping confidence B"),
    "Thal_Ant":      ("anterior nuclei: AV, AM, AD", "A", ("SARM2021",), ""),
    "LGB":           ("lateral geniculate nucleus (LGN)", "A", ("SARM2021",), ""),
    "MGB":           ("medial geniculate complex: MGv, MGd, MGm", "A", ("SARM2021", "KaasHackett2000"), ""),
    "VPL":           ("ventral posterolateral nucleus (VPL, caudal part)", "A", ("SARM2021",),
                      "VPLo belongs to Thal_VL (Ilinsky 1987)"),
    "TRN":           ("thalamic reticular nucleus", "A", ("SARM2021",), ""),
    "Habenula":      ("medial and lateral habenula", "A", ("SARM2021",), ""),
    "Mammillary_Bodies": ("medial and lateral mammillary nuclei", "A", ("SARM2021",), ""),
    "Septal_Nuclei": ("medial septal nucleus and diagonal band nuclei (Ch1, Ch2); lateral septum", "B",
                      ("Mesulam1983", "SARM2021"), ""),
    "Nuc_Basalis":   ("nucleus basalis of Meynert (Ch4)", "B", ("Mesulam1983", "SARM2021"), ""),
    "Hippocampus":   ("hippocampal formation: dentate gyrus, CA1-CA3, subiculum", "A", ("Witter1991",),
                      "Markov data reach only the subiculum (see CORTICAL_AREA_MAP)"),
    "Locus_Coeruleus": ("locus coeruleus (A6)", "A", ("SARM2021",), ""),
    "Raphe":         ("raphe nuclei: dorsal, median and caudal raphe (B1-B9)", "A", ("SARM2021",), ""),
    "RF":            ("brainstem reticular formation (medullary, pontine, mesencephalic)", "A", ("SARM2021",), ""),
    "PAG":           ("periaqueductal gray", "A", ("SARM2021",), ""),
    "Red_Nucleus":   ("red nucleus: magnocellular and parvocellular parts", "A", ("SARM2021",), ""),
    "Inf_Olive":     ("inferior olivary complex: principal, dorsal and medial accessory olives", "A", ("SARM2021",), ""),
    "Pontine_Nuclei": ("basilar pontine nuclei", "A", ("SARM2021",), ""),
    "Dentate":       ("dentate nucleus", "A", ("SARM2021",), ""),
    "Interposed_Fastigial": ("interposed (emboliform, globose) and fastigial nuclei", "A", ("SARM2021",), ""),
    "Cerebellar_Ctx_Motor":   ("lateral hemisphere cerebellar cortex", "B", ("Voogd1998", "AtlasDescription"), ""),
    "Cerebellar_Ctx_Sensory": ("intermediate (paravermal) cerebellar cortex", "B", ("Voogd1998",),
                               "the atlas description says 'intermediate and vermal'; vermal cortex goes to Vermis "
                               "so no structure is in two regions. Atlas unchanged; listed as a proposal"),
    "Vermis":        ("vermal cerebellar cortex", "B", ("Voogd1998", "AtlasDescription"), ""),
}

# ── Edges whose existence follows from how the regions are defined ───────────
# (user decision, 2026-12-22): Thal_VA and Thal_VL are defined by their input, so
# these edges are tagged "definitional", not independently validated.
DEFINITIONAL_EDGES = {
    ("GPi", "Thal_VA"): "Thal_VA is defined as the pallidal/nigral-recipient territory",
    ("SNr", "Thal_VA"): "Thal_VA is defined as the pallidal/nigral-recipient territory",
    ("Dentate", "Thal_VL"): "Thal_VL is defined as the cerebellar-recipient territory",
}
