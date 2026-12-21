"""
Static anatomical and functional data tables for the CNS atlas.

These were previously class-level constants on ``CnsGraphBuilder``; they are pure
data with no behaviour, so they live here and are re-bound as class attributes in
``builder.py`` (keeping every ``self.NODE_METADATA`` reference working unchanged).
"""

# Midline structures have a single node at x=0.
# Every other structure is bilateral (creates _L / _R node pair).
MIDLINE = frozenset({
    # Visual
    "Optic_Chiasma",
    # Motor decussations
    "Pyramidal_Decussation",
    # Somatosensory decussation
    "Medial_Lemniscal_Decussation",
    # Brainstem midline nuclei
    "Raphe", "PAG", "RVM", "RF", "VTA", "CN_III_VI_Nuclei",
    # Limbic midline
    "Mammillary_Bodies",
    # Hypothalamo-pituitary axis (paired but lie on midline plane)
    "Post_Pituitary", "Ant_Pituitary",
    # CSF / ventricular system
    "Choroid_Plexus", "Lat_Ventricles", "Foramen_Monro", "Third_Vent",
    "Sylvian_Aq", "Fourth_Vent", "Foramina_LM",
    "Subarachnoid", "Arachnoid_Gran", "Venous_Sinuses",
    # Systemic effector pools (treated as single compartments)
    "Visceral_Organs", "Target_Muscles", "Heart",
    # Brainstem commissural / decussation landmarks
    "Posterior_Commissure",
    # Cerebellar midline (vermis / spinocerebellum) — commissural bridge between
    # the two otherwise-crossed cortico-cerebellar hemispheric loops.
    "Vermis",
    # Spinal CSF space
    "Spinal_Canal",
    # Unpaired epithalamic endocrine gland
    "Pineal_Gland",
})

# ── Node display metadata ─────────────────────────────────────────────────
# Tuple format: (full_name, abbreviation, description)
# abbreviation = "" means no useful short form; just show full_name.
NODE_METADATA = {
    # Visual pathway
    "Retina":                   ("Retina", "",
        "Light-sensitive tissue lining the posterior eye; photoreceptors (rods and cones) transduce photons into neural signals."),
    "LGB":                      ("Lateral Geniculate Body", "LGB",
        "Primary thalamic relay for visual information; receives retinotopic input and projects via optic radiations to V1."),
    "V1":                       ("Primary Visual Cortex", "V1",
        "First cortical visual area (Brodmann area 17); performs edge detection, orientation selectivity, and spatial frequency analysis."),
    "SC":                       ("Superior Colliculus", "SC",
        "Midbrain structure coordinating reflexive saccades and orienting responses to visual, auditory, and somatosensory stimuli."),
    "Pretectal":                ("Pretectal Nucleus", "",
        "Midbrain pretectal area mediating the pupillary light reflex by relaying retinal signals to the Edinger–Westphal nucleus."),
    "EW":                       ("Edinger–Westphal Nucleus", "EW",
        "Parasympathetic preganglionic nucleus of CN III; drives pupil constriction and lens accommodation via the ciliary ganglion."),
    "Ciliary_G":                ("Ciliary Ganglion", "",
        "Parasympathetic ganglion in the orbit relaying CN III signals to the constrictor pupillae and ciliary muscles of the eye."),
    "SCN":                      ("Suprachiasmatic Nucleus", "SCN",
        "Master circadian pacemaker in the anterior hypothalamus; entrains 24-hour biological rhythms via retinohypothalamic tract input."),
    "Optic_Chiasma":            ("Optic Chiasm", "",
        "Midline X-shaped structure where nasal retinal fibers from each eye decussate, enabling contralateral visual field representation."),
    "Posterior_Commissure":     ("Posterior Commissure", "",
        "Midline commissural bundle connecting pretectal nuclei bilaterally, mediating the consensual pupillary light reflex."),
    # Auditory & Language
    "Cochlear_Nerve":           ("Cochlear Nerve", "CN VIII",
        "Primary afferent nerve of hearing carrying tonotopically organized signals from cochlear inner hair cells to the brainstem."),
    "Spiral_Ganglion":          ("Spiral Ganglion", "",
        "Cochlear sensory ganglion coiled within the modiolus; its bipolar first-order neurons relay hair-cell signals via the cochlear nerve to the cochlear nuclei."),
    "Dorsal_Cochlear_Nucleus":  ("Dorsal Cochlear Nucleus", "DCN",
        "First central auditory relay; integrates spectral cues and sends predominantly crossed projections via the dorsal acoustic stria."),
    "Ventral_Cochlear_Nucleus": ("Ventral Cochlear Nucleus", "VCN",
        "Main cochlear relay nucleus providing bilateral input to superior olivary complexes for binaural sound localization."),
    "Trapezoid_N":              ("Trapezoid Body Nucleus", "",
        "Brainstem auditory crossing point containing the MNTB; critical for computing interaural level differences for sound localization."),
    "SOC":                      ("Superior Olivary Complex", "SOC",
        "First site of binaural convergence; computes interaural time and level differences (ITD/ILD) for sound localization."),
    "Nucleus_of_Lateral_Lemniscus": ("Nucleus of the Lateral Lemniscus", "NLL",
        "Pontine auditory relay embedded within the lateral lemniscus between the superior olive and inferior colliculus; processes temporal cues for sound localization."),
    "IC":                       ("Inferior Colliculus", "IC",
        "Major midbrain auditory integration hub that synthesizes ascending and descending auditory information and coordinates reflexes."),
    "MGB":                      ("Medial Geniculate Body", "MGB",
        "Thalamic relay for auditory information; projects tonotopically organized signals to primary auditory cortex."),
    "Aud_Cortex":               ("Primary Auditory Cortex", "A1",
        "Tonotopically organized cortex on Heschl's gyrus (Brodmann areas 41/42) processing frequency, timing, and acoustic features."),
    "Wernicke":                 ("Wernicke's Area", "",
        "Left posterior superior temporal language area essential for speech comprehension and semantic processing."),
    "Broca":                    ("Broca's Area", "",
        "Left inferior frontal gyrus (Brodmann areas 44/45) critical for speech production, syntactic processing, and verbal working memory."),
    # Motor pathway
    "M1":                       ("Primary Motor Cortex", "M1",
        "Precentral gyrus layer-V Betz cells generating corticospinal and corticobulbar commands for precise voluntary movements."),
    "Premotor_Ctx":             ("Premotor Cortex", "",
        "Lateral Brodmann area 6 anterior to M1; encodes movement preparation guided by external sensory cues and projects to M1 and directly to the corticospinal tract."),
    "SMA":                      ("Supplementary Motor Area", "SMA",
        "Medial Brodmann area 6 on the superior frontal gyrus; generates internally-driven movement sequences and bimanual coordination via direct corticospinal projections independent of M1."),
    "Internal_Capsule":         ("Internal Capsule", "IC",
        "Compact white-matter corridor between thalamus and basal ganglia carrying all major ascending and descending fiber tracts."),
    "Cerebral_Peduncle":        ("Cerebral Peduncle", "",
        "Midbrain white-matter bundle containing corticospinal, corticobulbar, and corticopontine tracts descending from cortex."),
    "Red_Nucleus":              ("Red Nucleus", "RN",
        "Midbrain tegmental nucleus receiving cerebellar and cortical input; contributes to limb coordination via the rubrospinal tract."),
    "Medullary_Pyramid":        ("Medullary Pyramid", "",
        "Ventral medullary bulge formed by the corticospinal tract just before its partial decussation."),
    "Pyramidal_Decussation":    ("Pyramidal Decussation", "",
        "Caudal medullary crossing where ~80% of corticospinal fibers decussate to form the contralateral lateral corticospinal tract."),
    "Ant_Horn":                 ("Anterior Horn", "",
        "Ventral spinal gray matter containing alpha and gamma motor neurons (lower motor neurons) that directly innervate skeletal muscle."),
    "Target_Muscles":           ("Target Muscles", "",
        "Skeletal muscle effector pool receiving lower motor neuron commands via the acetylcholine-mediated neuromuscular junction."),
    # Somatosensory pathway
    "DRG":                      ("Dorsal Root Ganglion", "DRG",
        "Cluster of pseudounipolar first-order somatosensory neurons whose peripheral axons innervate skin, muscles, and joints."),
    "Dorsal_Column":            ("Dorsal Column", "",
        "Ipsilateral ascending tracts (gracile and cuneate fasciculi) carrying fine touch, vibration, and proprioception to the medulla."),
    "DC_Nuclei":                ("Dorsal Column Nuclei", "",
        "Caudal medullary relay nuclei (nucleus gracilis and cuneatus) whose second-order axons decussate as internal arcuate fibers."),
    "Medial_Lemniscal_Decussation": ("Medial Lemniscal Decussation", "",
        "Midline crossing in the caudal medulla where internal arcuate fibers decussate to form the contralateral medial lemniscus."),
    "VPL":                      ("Ventral Posterolateral Nucleus", "VPL",
        "Somatotopically organized thalamic nucleus relaying discriminative touch and proprioception from the contralateral body to S1."),
    "S1":                       ("Primary Somatosensory Cortex", "S1",
        "Postcentral gyrus (Brodmann areas 3, 1, 2) encoding the body-surface homunculus; processes touch, pain, temperature, and proprioception."),
    # Limbic system
    "Hippocampus":              ("Hippocampus", "",
        "Medial temporal lobe structure essential for episodic and spatial memory encoding; exhibits long-term potentiation as a synaptic learning mechanism."),
    "Amygdala":                 ("Amygdala", "",
        "Almond-shaped limbic nucleus orchestrating fear conditioning, emotional memory consolidation, and rapid autonomic threat responses."),
    "Entorhinal_Ctx":           ("Entorhinal Cortex", "",
        "Hippocampal gateway cortex containing grid cells; mediates memory consolidation by linking neocortical representations to the hippocampus."),
    "Cingulate":                ("Cingulate Cortex", "",
        "Medial cortex integrating emotion, pain, attention, and conflict monitoring with motor and autonomic outputs."),
    "Nuc_Accumbens":            ("Nucleus Accumbens", "NAc",
        "Ventral striatal reward hub receiving dopaminergic VTA input; central to motivation, addiction, and reinforcement learning."),
    "Mammillary_Bodies":        ("Mammillary Bodies", "",
        "Diencephalic Papez-circuit relay nuclei receiving hippocampal fornix input and projecting to the anterior thalamus for memory processing."),
    "Thal_Ant":                 ("Anterior Thalamic Nucleus", "",
        "Papez circuit relay between mammillary bodies and cingulate cortex; critical for spatial navigation and episodic memory encoding."),
    "Septal_Nuclei":            ("Septal Nuclei", "",
        "Basal forebrain nuclei rostral to the hypothalamus providing cholinergic and GABAergic pacemaker input to the hippocampus via the fornix; drives hippocampal theta rhythm and is reciprocally innervated by hippocampal efferents."),
    "Habenula":                 ("Habenula", "",
        "Small epithalamic relay above the thalamus linking limbic forebrain (via the stria medullaris) to midbrain monoaminergic centers; its lateral division signals reward omission and negatively regulates dopaminergic and serotonergic tone via the fasciculus retroflexus."),
    "Pineal_Gland":             ("Pineal Gland", "",
        "Unpaired midline epithalamic endocrine gland synthesizing and releasing melatonin under sympathetic noradrenergic drive relayed from the suprachiasmatic nucleus via the PVN, spinal cord, and superior cervical ganglion; governs circadian and seasonal entrainment."),
    "PVN":                      ("Paraventricular Nucleus", "PVN",
        "Hypothalamic nucleus integrating autonomic, neuroendocrine, and limbic signals; releases CRH into the hypophyseal portal system."),
    "Supraoptic_Nuc":           ("Supraoptic Nucleus", "SON",
        "Hypothalamic magnocellular nucleus adjacent to the paraventricular nucleus; its neurons synthesize vasopressin and oxytocin and project axons directly into the posterior pituitary for systemic release."),
    "LHA":                      ("Lateral Hypothalamic Area", "LHA",
        "Hunger-promoting 'feeding center' containing orexin/hypocretin neurons that drive wakefulness, appetite, and sympathetic arousal."),
    "VMN":                      ("Ventromedial Nucleus", "VMN",
        "Satiety-promoting hypothalamic nucleus; bilateral lesions cause hyperphagia and disrupt reproductive and energy-balance regulation."),
    # Higher cortical areas
    "PFC":                      ("Prefrontal Cortex", "PFC",
        "Anterior frontal lobe (Brodmann 9/46/10) mediating working memory, executive planning, decision-making, and top-down attentional control."),
    "Parietal_Assoc":           ("Parietal Association Cortex", "",
        "Superior parietal lobule integrating visuospatial, proprioceptive, and motor signals for spatial attention and action (dorsal 'where/how' stream)."),
    "Temporal_Assoc":           ("Temporal Association Cortex", "",
        "Inferior temporal cortex processing object identity, faces, and semantic content; endpoint of the ventral 'what' visual stream."),
    "OFC":                      ("Orbitofrontal Cortex", "OFC",
        "Ventral prefrontal region encoding reward value and stimulus-reinforcement associations; critical for adaptive decision-making."),
    "Thal_MD":                  ("Mediodorsal Thalamic Nucleus", "MD",
        "Thalamic relay with reciprocal prefrontal connections regulating working memory gating, cognitive flexibility, and executive function."),
    # Basal ganglia
    "Caudate":                  ("Caudate Nucleus", "",
        "Dorsal striatum head receiving prefrontal input; contributes to cognitive and oculomotor aspects of basal ganglia loops."),
    "Putamen":                  ("Putamen", "",
        "Largest sensorimotor portion of the striatum receiving M1 and S1 input; central to direct and indirect pathways for motor control."),
    "GPi":                      ("Globus Pallidus Interna", "GPi",
        "Principal GABAergic output of the basal ganglia tonically inhibiting the thalamus; major deep brain stimulation target in Parkinson's disease."),
    "GPe":                      ("Globus Pallidus Externa", "GPe",
        "Intermediate basal ganglia nucleus in the indirect pathway; receives striatal inhibition and gates STN activity."),
    "STN":                      ("Subthalamic Nucleus", "STN",
        "Excitatory glutamatergic nucleus in the indirect and hyperdirect pathways; DBS target for Parkinson's disease motor symptoms."),
    "SNc":                      ("Substantia Nigra pars compacta", "SNc",
        "Dopaminergic midbrain nucleus projecting via the nigrostriatal tract; its degeneration causes the cardinal features of Parkinson's disease."),
    "SNr":                      ("Substantia Nigra pars reticulata", "SNr",
        "GABAergic basal ganglia output nucleus homologous to GPi; tonically suppresses superior colliculus saccades."),
    "Thal_VA":                  ("Ventral Anterior Thalamic Nucleus", "VA",
        "Basal ganglia-recipient thalamic nucleus relaying disinhibited motor signals back to premotor and supplementary motor cortex."),
    "Thal_VL":                  ("Ventral Lateral Thalamic Nucleus", "VL",
        "Cerebellar-recipient thalamic relay projecting to M1; integrates cerebellar timing signals into primary motor cortex output."),
    # Cerebellar system
    "Pontine_Nuclei":           ("Pontine Nuclei", "",
        "Large brainstem relay cluster receiving cortical input and projecting via the middle cerebellar peduncle to the contralateral cerebellar cortex."),
    "Cerebellar_Ctx_Motor":     ("Cerebellar Cortex — Motor Zone", "",
        "Lateral cerebellar hemisphere (three-layer cortex) processing motor coordination, timing, and error correction via Purkinje cell output."),
    "Cerebellar_Ctx_Sensory":   ("Cerebellar Cortex — Sensory Zone", "",
        "Intermediate and vermal cerebellar cortex integrating proprioceptive and vestibular feedback via spinocerebellar and vestibulocerebellar inputs."),
    "Dentate":                  ("Dentate Nucleus", "",
        "Largest deep cerebellar nucleus; receives Purkinje inhibition from the lateral hemisphere and drives Thal_VL via the superior cerebellar peduncle."),
    "Interposed_Fastigial":     ("Interposed & Fastigial Nuclei", "",
        "Deep cerebellar nuclei coordinating limb movement and postural tone via rubrospinal and vestibulospinal outputs through the SCP."),
    "Inf_Olive":                ("Inferior Olive", "",
        "Medullary climbing-fiber source conveying motor error signals to Purkinje cells; essential for cerebellar motor learning and timing calibration."),
    "Vermis":                   ("Cerebellar Vermis", "",
        "Midline cerebellar cortex (spinocerebellum) coordinating axial posture, balance, and gait; its commissural fibers bridge the two cerebellar hemispheres, tying together the otherwise-crossed left and right cortico-cerebellar loops."),
    # Autonomic & Endocrine
    "IML":                      ("Intermediolateral Cell Column", "IML",
        "Lateral horn (C8–L2) of the spinal cord containing preganglionic sympathetic neurons that drive the entire sympathetic nervous system."),
    "Symp_Chain":               ("Sympathetic Chain Ganglia", "",
        "Paravertebral ganglionic chain housing postganglionic noradrenergic neurons innervating skin, blood vessels, and sweat glands."),
    "Prevertebral_G":           ("Prevertebral Ganglia", "",
        "Celiac and mesenteric ganglia containing postganglionic neurons innervating abdominal viscera via splanchnic nerves."),
    "Adrenal_Medulla":          ("Adrenal Medulla", "",
        "Chromaffin cells acting as modified postganglionic sympathetic neurons; releases epinephrine and norepinephrine into the bloodstream during stress."),
    "Adrenal_Cortex":           ("Adrenal Cortex", "",
        "Steroid-producing cortex releasing cortisol in response to ACTH; mediates the HPA-axis glucocorticoid stress response."),
    "Thyroid":                  ("Thyroid Gland", "",
        "Endocrine gland releasing T3/T4 in response to TSH; regulates metabolic rate, thermogenesis, and CNS development."),
    "NTS":                      ("Nucleus Tractus Solitarius", "NTS",
        "Primary visceral afferent relay in the dorsal medulla receiving taste, cardiac, respiratory, and gastrointestinal vagal signals."),
    "Baroreceptors":            ("Carotid Sinus & Aortic Arch Baroreceptors", "",
        "Stretch-sensitive mechanoreceptors in the carotid sinus and aortic arch wall that transduce arterial blood pressure into afferent firing rate, carried centrally by CN IX and CN X to the nucleus tractus solitarius."),
    "CVLM":                     ("Caudal Ventrolateral Medulla", "CVLM",
        "Medullary GABAergic interneuron pool driven by the nucleus tractus solitarius; inhibits the rostral ventrolateral medulla to complete the baroreflex negative-feedback arc during blood-pressure elevation."),
    "RVLM":                     ("Rostral Ventrolateral Medulla", "RVLM",
        "Medullary premotor sympathetic nucleus providing tonic glutamatergic drive to spinal preganglionic neurons (IML); its inhibition by the CVLM lowers blood pressure during the baroreflex."),
    "Chemoreceptors":           ("Carotid Body Chemoreceptors", "",
        "Peripheral oxygen/CO2/pH-sensitive glomus cells at the carotid bifurcation; afferents via CN IX drive the central chemoreflex that sets ventilatory drive, complementing central medullary CO2 sensors."),
    "Respiratory_Center":       ("Medullary Respiratory Rhythm Generator", "",
        "Pre-Bötzinger complex and adjacent ventral/dorsal respiratory groups generating the intrinsic breathing rhythm; integrates chemoreceptor and higher-center input and drives phrenic/intercostal motor output."),
    "Dorsal_Vagus_Nuc":         ("Dorsal Motor Nucleus of Vagus", "",
        "Preganglionic parasympathetic nucleus of CN X projecting to thoracic and abdominal viscera for 'rest and digest' control."),
    "Nucleus_Ambiguus":         ("Nucleus Ambiguus", "",
        "Brainstem nucleus containing preganglionic cardiac parasympathetic neurons (CN X) and motor neurons for swallowing and phonation."),
    "Salivatory_Nuclei":        ("Salivatory Nuclei", "",
        "Superior and inferior salivatory nuclei providing parasympathetic innervation to salivary and lacrimal glands via CN VII and IX."),
    "Salivary_Glands":          ("Salivary Glands", "",
        "Parotid, submandibular, and sublingual exocrine glands; secretomotor effectors driven by parasympathetic postganglionic fibers to produce saliva."),
    "Sacral_Parasympathetic_Nucleus": ("Sacral Parasympathetic Nucleus", "S2–S4",
        "Preganglionic parasympathetic neurons in the lateral gray of sacral segments S2–S4; drives the pelvic viscera (bladder, distal colon, genitalia) via the pelvic splanchnic nerves."),
    "Pelvic_Splanchnic_Nerves": ("Pelvic Splanchnic Nerves", "",
        "Preganglionic parasympathetic fibers (S2–S4) supplying the hindgut, bladder, and reproductive organs; mediate defecation, micturition, and sexual arousal."),
    "CN_VII":                   ("Facial Nerve — Gustatory Afferents", "CN VII",
        "Special sensory (chorda tympani) taste fibers with geniculate-ganglion cell bodies conveying taste from the anterior two-thirds of the tongue to the NTS."),
    "CN_IX":                    ("Glossopharyngeal Nerve — Gustatory Afferents", "CN IX",
        "Special sensory taste fibers with inferior (petrosal) ganglion cell bodies conveying taste from the posterior third of the tongue to the NTS."),
    "CN_X":                     ("Vagus Nerve — Gustatory Afferents", "CN X",
        "Special sensory taste fibers with inferior (nodose) ganglion cell bodies conveying taste from the epiglottis and pharynx to the NTS."),
    "Insula":                   ("Insular Cortex", "",
        "Cortex buried within the lateral sulcus integrating interoceptive, gustatory, autonomic, and salience-network signals."),
    "Heart":                    ("Heart", "",
        "Cardiac muscle pump regulated by autonomic balance: sympathetic acceleration vs. vagal (parasympathetic) slowing."),
    "Post_Pituitary":           ("Posterior Pituitary", "",
        "Neurohypophysis storing and releasing vasopressin (ADH) and oxytocin directly from hypothalamic axon terminals into systemic circulation."),
    "Ant_Pituitary":            ("Anterior Pituitary", "",
        "Adenohypophysis releasing tropic hormones (ACTH, TSH, LH, FSH, GH, PRL) under hypothalamic releasing-factor control."),
    "Visceral_Organs":          ("Visceral Organs", "",
        "Collective pool of thoracic and abdominal organs (gut, lungs, bladder) receiving bilateral autonomic innervation."),
    # ARAS & Neuromodulators
    "Locus_Coeruleus":          ("Locus Coeruleus", "LC",
        "Primary noradrenergic nucleus in the dorsal pons; broadcasts norepinephrine broadly to cortex and spinal cord, gating arousal and attention."),
    "PPN_LDT":                  ("Pedunculopontine & Laterodorsal Tegmental Nuclei", "PPN/LDT",
        "Pontomesencephalic cholinergic nuclei of the ascending reticular activating system; drive thalamic arousal and REM-sleep generation and provide excitatory cholinergic input to midbrain dopaminergic nuclei."),
    "Nuc_Basalis":              ("Nucleus Basalis of Meynert", "NBM",
        "Basal forebrain cholinergic nucleus (Ch4) projecting broadly to neocortex; degeneration is a hallmark of Alzheimer's disease pathology."),
    "Tuberomammillary":         ("Tuberomammillary Nucleus", "TMN",
        "Sole source of histaminergic projections to the forebrain; strongly promotes wakefulness and is inhibited by sedating H1-antihistamines."),
    "Raphe":                    ("Raphe Nuclei", "",
        "Midline serotonergic brainstem nuclei (B1–B9) modulating mood, sleep–wake transitions, pain sensitivity, and appetite via widespread projections."),
    "VTA":                      ("Ventral Tegmental Area", "VTA",
        "Dopaminergic midbrain nucleus giving rise to the mesolimbic (reward) and mesocortical (executive function) dopaminergic pathways."),
    "RF":                       ("Reticular Formation", "RF",
        "Core brainstem network spanning medulla, pons, and midbrain; regulates arousal, consciousness, motor tone, and cardiovascular reflexes."),
    "PAG":                      ("Periaqueductal Gray", "PAG",
        "Midbrain gray surrounding the cerebral aqueduct; orchestrates descending pain modulation, defensive behaviors, and autonomic responses."),
    # Sensory & Pain
    "Olfactory_Receptors":      ("Olfactory Receptor Neurons", "",
        "Bipolar neurons in the nasal olfactory epithelium expressing odorant receptor proteins; primary afferents of CN I projecting through the cribriform plate."),
    "Olfactory_Bulb":           ("Olfactory Bulb", "",
        "First central olfactory relay; glomeruli receive convergent receptor-neuron input and mitral/tufted cells form the olfactory tract."),
    "Olfactory_Tract":          ("Olfactory Tract", "",
        "White-matter bundle of mitral and tufted cell axons projecting from the olfactory bulb toward the olfactory trigone."),
    "Olfactory_Trigone":        ("Olfactory Trigone", "",
        "Triangular junction where the olfactory tract divides into lateral, medial, and intermediate striae projecting to distinct olfactory targets."),
    "Olfactory_Tubercle":       ("Olfactory Tubercle", "",
        "Ventral striatal region integrating olfactory and reward signals; part of the mesolimbic dopamine circuit (anterior perforated substance)."),
    "Piriform_Ctx":             ("Piriform Cortex", "",
        "Primary olfactory paleocortex receiving direct olfactory bulb input without thalamic relay; projects to PFC and amygdala for odor evaluation."),
    "Vestibular_Nerve":         ("Vestibular Nerve", "CN VIII",
        "Afferent division of CN VIII carrying linear acceleration and rotational head-movement signals from utricle, saccule, and semicircular canals."),
    "Vestibular_Ganglion":      ("Vestibular (Scarpa's) Ganglion", "",
        "Sensory ganglion of CN VIII housing bipolar first-order neurons; relays head-motion and gravity signals from the labyrinth to the brainstem vestibular nuclei."),
    "Vestibular_Nuclei":        ("Vestibular Nuclei", "",
        "Four brainstem nuclei (superior, inferior, medial, lateral) integrating vestibular, visual, and proprioceptive signals for balance and VOR."),
    "Thal_VPM":                 ("Ventral Posteromedial Nucleus", "VPM",
        "Thalamic relay for facial somatosensation (CN V) and taste (via NTS); projects to orofacial S1 and gustatory insular cortex."),
    "Vestibular_Ctx":           ("Vestibular Cortex", "",
        "Parieto-insular cortex processing vestibular input for spatial orientation and multisensory integration with visual and proprioceptive signals."),
    "Post_Horn":                ("Posterior Horn", "",
        "Dorsal spinal gray matter housing interneurons and second-order neurons that process nociceptive, thermal, and mechanosensory signals."),
    "RVM":                      ("Rostral Ventromedial Medulla", "RVM",
        "Serotonergic medullary region mediating bidirectional descending pain modulation; off-cells inhibit and on-cells facilitate dorsal horn nociception."),
    # Trigeminal pathway
    "Trigeminal_Nerve":         ("Trigeminal Nerve", "CN V",
        "Largest cranial nerve with three divisions (V1 ophthalmic, V2 maxillary, V3 mandibular) carrying somatosensory signals from the face and head."),
    "Trigeminal_Ganglion":      ("Trigeminal (Gasserian) Ganglion", "",
        "Sensory ganglion in Meckel's cave housing pseudounipolar first-order cell bodies for facial touch, pain, and temperature; relays afferents to the principal and spinal trigeminal nuclei. Jaw-proprioceptive fibers bypass it, as their cell bodies lie in the mesencephalic nucleus."),
    "Trigeminal_Mes_Nuc":       ("Trigeminal Mesencephalic Nucleus", "",
        "Unique intra-brainstem sensory nucleus housing proprioceptive primary afferents from jaw muscles — the only sensory ganglion within the CNS."),
    "Trigeminal_Principal_Nuc": ("Trigeminal Principal Sensory Nucleus", "",
        "Main relay for discriminative epicritic touch of the face; homologous to the dorsal column nuclei of the trunk and limbs."),
    "Trigeminal_Spinal_Nuc":    ("Trigeminal Spinal Nucleus", "",
        "Elongated medullary/cervical nucleus processing facial pain, temperature, and crude touch; pars caudalis is homologous to the spinal dorsal horn."),
    "Trigeminal_Lemniscus":     ("Trigeminal Lemniscus", "",
        "Crossed ascending fiber bundle carrying all trigeminal second-order axons to contralateral VPM (analogous to the medial lemniscus for the body)."),
    # CSF & Ventricular system
    "Choroid_Plexus":           ("Choroid Plexus", "",
        "Specialized ependymal tissue producing ~500 mL/day of CSF from blood plasma via active ion transport within the ventricular system."),
    "Lat_Ventricles":           ("Lateral Ventricles", "",
        "C-shaped cavities within each cerebral hemisphere; the largest components of the ventricular system producing and containing CSF."),
    "Foramen_Monro":            ("Foramen of Monro", "",
        "Paired interventricular foramina connecting each lateral ventricle to the midline third ventricle for CSF drainage."),
    "Third_Vent":               ("Third Ventricle", "",
        "Midline diencephalic cavity flanked by the thalami; CSF passes caudally through the cerebral aqueduct of Sylvius."),
    "Sylvian_Aq":               ("Cerebral Aqueduct of Sylvius", "",
        "Narrow midbrain channel connecting the third and fourth ventricles; blockage causes non-communicating (obstructive) hydrocephalus."),
    "Fourth_Vent":              ("Fourth Ventricle", "",
        "Rhomboid fossa between the cerebellum and brainstem; CSF exits via the lateral foramina of Luschka and median foramen of Magendie."),
    "Foramina_LM":              ("Foramina of Luschka & Magendie", "",
        "Apertures in the fourth ventricle roof (two lateral Luschka + one median Magendie) allowing CSF to escape into the subarachnoid space."),
    "Subarachnoid":             ("Subarachnoid Space", "",
        "Fluid-filled space between the arachnoid and pia mater through which CSF circulates around the entire brain and spinal cord."),
    "Arachnoid_Gran":           ("Arachnoid Granulations", "",
        "Protrusions of arachnoid membrane into dural venous sinuses that absorb CSF by bulk flow into the venous drainage system."),
    "Venous_Sinuses":           ("Dural Venous Sinuses", "",
        "Endothelial-lined dural channels (superior sagittal, transverse, sigmoid, etc.) draining CSF and venous blood toward the jugular veins."),
    "TRN":                      ("Thalamic Reticular Nucleus", "TRN",
        "GABAergic shell surrounding the dorsal thalamus; selectively filters and gates thalamocortical transmission during attention and sleep spindles."),
    "Spinal_Canal":             ("Spinal Central Canal", "",
        "Ependyma-lined CSF-filled channel running the length of the spinal cord, continuous with the fourth ventricle above."),
    # Cranial motor & peripheral
    "Eye_Muscles":              ("Extraocular Muscles", "",
        "Six muscles per orbit innervated by CN III, IV, and VI executing saccades, smooth pursuit, vergence, and gaze-stabilization reflexes."),
    "Vestibulospinal_Tract":    ("Vestibulospinal Tract", "VST",
        "Descending spinal tract from vestibular nuclei regulating postural muscle tone, limb extensor reflexes, and head-body coordination."),
    "Facial_Nuc_VII":           ("Facial Nucleus", "CN VII",
        "Brainstem motor nucleus of the facial nerve; lower motor neurons directly innervate all ipsilateral muscles of facial expression."),
    "Hypoglossal_Nuc_XII":      ("Hypoglossal Nucleus", "CN XII",
        "Brainstem motor nucleus of the hypoglossal nerve; alpha motor neurons innervate intrinsic and extrinsic tongue muscles for speech and swallowing."),
    "Trigeminal_Motor_Nuc":     ("Trigeminal Motor Nucleus", "CN V",
        "Pontine branchial motor nucleus of CN V (mandibular division); lower motor neurons innervate the muscles of mastication and receive monosynaptic jaw-jerk reflex input from the mesencephalic nucleus."),
    "Masticatory_Muscles":      ("Muscles of Mastication", "",
        "Temporalis, masseter, and pterygoid muscles innervated by the trigeminal motor nucleus (CN V3); elevate, protrude, and laterally deviate the mandible for chewing."),
    "Facial_Muscles":           ("Facial Muscles", "",
        "Muscles of facial expression (orbicularis oris, zygomaticus, etc.) receiving CN VII commands for communication and emotional display."),
    "Tongue_Muscles":           ("Tongue Muscles", "",
        "Intrinsic and extrinsic tongue muscles innervated by CN XII performing articulation, swallowing, mastication, and taste positioning."),
    # Spinothalamic
    "Spinothalamic_Tract":      ("Spinothalamic Tract", "STT",
        "Contralateral ascending spinal tract (lateral: pain/temperature; anterior: crude touch) projecting from posterior horn to VPL/VPM thalamus."),
    "Thal_VPL":                 ("Ventral Posterolateral Nucleus — Pain", "VPL",
        "Thalamic relay for spinothalamic pain and temperature signals from the body; projects to somatosensory cortex for conscious pain localization."),
    "CN_III_VI_Nuclei":         ("Oculomotor & Abducens Nuclei", "CN III/VI",
        "Brainstem somatic motor nuclei controlling horizontal (CN VI) and vertical/torsional (CN III) eye movements via extraocular muscles."),
    "Tectospinal_Tract":        ("Tectospinal Tract", "TST",
        "Crossed descending tract from the superior colliculus (tectum) that decussates in the dorsal tegmentum and drives reflexive head and neck orienting toward salient visual, auditory, and somatosensory stimuli."),
}

# ── Region display properties ─────────────────────────────────────────────
REGION_COLORS = {
    "Cortex":       "#E53935",
    "Limbic":       "#8E24AA",
    "Diencephalon": "#1E88E5",
    "Brainstem":    "#F06292",
    "Spinal_Cord":  "#FFB300",
    "Ventricles":   "#00E676",
    "Peripheral":   "#757575",
}
REGION_LEVELS = {
    "Cortex":       0,
    "Limbic":       1,
    "Diencephalon": 2,
    "Brainstem":    3,
    "Spinal_Cord":  4,
    "Ventricles":   2,
    "Peripheral":   5,
}
# Lateral x-offset per region; Ventricles stay on x=0 (midline plumbing).
REGION_X_OFFSET = {
    "Cortex":       400,
    "Limbic":       240,
    "Diencephalon": 120,
    "Brainstem":     40,
    "Spinal_Cord":   60,
    "Peripheral":   320,
    "Ventricles":     0,
}

# ── Functional-system registry ────────────────────────────────────────────
# Maps a user-facing functional-system name to the set of internal ``group``
# labels (the ``S = "…"`` argument each build_* method passes to
# add_node_smart). get_system_nodes() resolves these groups back into the
# concrete node ids (including the _L/_R bilateral variants) that were created
# by those build_* methods — so the registry stays correct no matter how the
# builders evolve. Exposed to the HTML export to drive the "Systems" overlay.
SYSTEM_REGISTRY = {
    "Visual":            ("Visual",),
    "Auditory":          ("Auditory & Language",),
    "Motor":             ("Motor", "Motor & Pyramidal"),
    "Somatosensory":     ("Somatosensory", "Trigeminal"),
    "Limbic":            ("Limbic",),
    "Autonomic":         ("Autonomic & Endocrine",),
    "Basal Ganglia":     ("Basal Ganglia",),
    "Cerebellar":        ("Feedback & Control",),
    "Higher Cortical":   ("Higher Cortical",),
    "ARAS / Modulatory": ("ARAS",),
    "Olfactory":         ("Olfactory",),
    "Vestibular":        ("Vestibular",),
    "Ventricular (CSF)": ("Ventricles",),
}

# ── Multi-system 'Hub' membership ─────────────────────────────────────────
# Some nodes are shared relays/effectors that anatomically belong to more than
# one functional system but carry a single primary ``group`` label. Listing a
# node's *base name* here promotes it into an additional system so it counts as
# an internal member (and internal edge endpoint) of that system — without
# touching its primary group. get_system_nodes() unions these in, expanding a
# base name to whichever of ``base`` / ``base_L`` / ``base_R`` actually exist.
#   Visceral_Organs  → Autonomic : the midline effector pool that stitches the
#                      sympathetic, sacral, vagal and endocrine sub-circuits.
#   PVN              → Autonomic : the paraventricular nucleus is the master
#                      neuro-endocrine/autonomic hub (primary group is Limbic);
#                      promoting it bridges the HPA/endocrine island.
#   CN_III_VI_Nuclei → Motor     : the oculomotor/abducens complex driving the
#                      extraocular muscles (primary group is Vestibular).
#   Thal_VL          → Motor     : the cerebello-thalamo-cortical motor relay
#                      (primary group Basal Ganglia) — a shared thalamic bridge.
#   TRN              → Motor     : the thalamic reticular gate on motor thalamus
#                      (primary group Feedback & Control / Cerebellar).
# NOTE: promoting a node into Motor makes it a Motor-circuit member; it does
# NOT add intra-Basal-Ganglia or intra-Cerebellar edges, so it consolidates the
# Motor system only (see validate_system_connectivity, which induces each
# system's sub-graph independently).
SYSTEM_EXTRA_NODES = {
    "Autonomic": ("Visceral_Organs", "PVN"),
    "Motor":     ("CN_III_VI_Nuclei", "Thal_VL", "TRN"),
}

# ── System descriptions (educational overlay) ─────────────────────────────
# Concise clinical summary shown in the side panel when a functional system is
# selected. Keys must match SYSTEM_REGISTRY exactly; injected into the HTML
# export as the JS constant ``systemDescriptions``.
SYSTEM_DESCRIPTIONS = {
    "Visual":
        "The retino-geniculo-striate pathway carries visual input from the retina "
        "through the lateral geniculate nucleus to primary visual cortex (V1). "
        "Collateral branches drive the pupillary light reflex, reflexive saccades, "
        "and circadian entrainment. Lesions produce field-specific defects whose "
        "pattern localizes the injury along the pathway.",
    "Auditory":
        "The ascending auditory pathway conveys cochlear signals through the "
        "brainstem (cochlear nuclei, superior olive, inferior colliculus) and medial "
        "geniculate nucleus to auditory cortex, with binaural crossing enabling sound "
        "localization. Cortical language areas (Wernicke's and Broca's) support "
        "comprehension and speech. Central lesions rarely cause deafness because of "
        "bilateral representation.",
    "Motor":
        "The corticospinal and corticobulbar systems transmit voluntary motor commands "
        "from primary motor cortex through the internal capsule and pyramidal "
        "decussation to lower motor neurons. Upper motor neuron lesions cause spastic "
        "weakness, hyperreflexia, and a Babinski sign, whereas lower motor neuron "
        "lesions produce flaccid weakness with atrophy and fasciculations.",
    "Somatosensory":
        "Two parallel pathways carry body sensation: the dorsal column–medial lemniscus "
        "system for fine touch, vibration, and proprioception, and the spinothalamic "
        "tract for pain and temperature, both relaying through the VPL/VPM thalamus to "
        "S1. Because they decussate at different levels, a cord lesion dissociates "
        "modalities across the two sides of the body.",
    "Limbic":
        "The limbic system—Papez circuit, amygdala, hippocampus, and hypothalamic "
        "nuclei—governs emotion, episodic memory, and motivational drive. The "
        "hippocampus encodes new declarative memories while the amygdala assigns "
        "emotional salience and triggers autonomic responses. Damage produces amnesia, "
        "disinhibition, or altered fear and affect.",
    "Autonomic":
        "The autonomic nervous system regulates visceral organs, endocrine glands, and "
        "homeostasis through balanced sympathetic (fight-or-flight) and parasympathetic "
        "(rest-and-digest) outflow, integrated centrally by the hypothalamus and "
        "brainstem (NTS, vagal complex). It also drives the HPA stress axis via the "
        "paraventricular nucleus. Dysfunction causes orthostatic hypotension, "
        "arrhythmias, and neuroendocrine imbalance.",
    "Basal Ganglia":
        "The basal ganglia tune movement through balanced direct (facilitatory) and "
        "indirect (inhibitory) pathways modulated by nigrostriatal dopamine. Loss of "
        "dopaminergic input causes the hypokinetic rigidity of Parkinson's disease, "
        "while other circuit lesions produce hyperkinetic disorders such as chorea and "
        "hemiballismus. "
        "Architecturally, the basal ganglia form a recurrent gating / action-selection "
        "loop (a reinforcement-learning system trained by the dopaminergic reward-"
        "prediction-error signal of SNc/VTA), not a bilateral integration hub. This is "
        "why each hemisphere's basal ganglia remain a separate island in the connectome: "
        "there is no direct interhemispheric commissure between the two striata — by "
        "design, the left and right selection loops communicate only indirectly, closing "
        "through the cortical 'global workspace' via the cortico-striato-thalamo-cortical "
        "loop. The island is an anatomically faithful architectural feature, not a "
        "missing edge.",
    "Cerebellar":
        "The cerebellum coordinates movement timing, accuracy, and motor learning by "
        "comparing intended and actual motion through cortico-ponto-cerebellar and "
        "olivocerebellar loops, returning corrective signals via the dentate–thalamic "
        "pathway. Because its output influences the ipsilateral body, lesions cause "
        "same-sided ataxia, dysmetria, intention tremor, and dysarthria.",
    "Higher Cortical":
        "Association cortices (prefrontal, parietal, temporal, orbitofrontal) integrate "
        "sensory streams to support executive function, spatial attention, object "
        "recognition, and value-based decision-making. Prefrontal damage impairs "
        "planning, working memory, and social judgment; parietal damage can cause "
        "contralateral neglect.",
    "ARAS / Modulatory":
        "The ascending reticular activating system and diffuse neuromodulatory nuclei "
        "(noradrenergic locus coeruleus, serotonergic raphe, dopaminergic VTA, "
        "cholinergic and histaminergic centers) set global arousal, sleep–wake state, "
        "attention, and mood. Damage to the brainstem reticular core impairs "
        "consciousness and can produce coma.",
    "Olfactory":
        "Olfaction is the only sensory modality reaching the cortex without an "
        "obligatory thalamic relay: receptor neurons project via the olfactory bulb "
        "and tract directly to piriform cortex and the amygdala. This tight limbic "
        "linkage explains the strong emotional and memory associations of smell, and "
        "anosmia can be an early marker of neurodegenerative disease.",
    "Vestibular":
        "The vestibular system detects head motion and gravity through the labyrinth, "
        "relaying via the vestibular nuclei to drive the vestibulo-ocular reflex "
        "(gaze stabilization), vestibulospinal postural control, and cortical spatial "
        "orientation. Dysfunction causes vertigo, nystagmus, and imbalance.",
    "Ventricular (CSF)":
        "The ventricular system produces cerebrospinal fluid at the choroid plexus and "
        "circulates it through the ventricles and subarachnoid space before "
        "reabsorption at the arachnoid granulations. CSF provides buoyancy, cushioning, "
        "and waste clearance; obstruction of flow produces hydrocephalus with raised "
        "intracranial pressure.",
}

# ── Brain State Engine ────────────────────────────────────────────────────
# Large-scale functional networks used to animate the atlas. Each state assigns
# a 0–1 activity level to TWELVE networks plus a dominant EEG band (Hz) and a
# plain-language description. The eight association/attention networks
#   DMN, SN, ECN, LIM, FPN, DAN, VAN, AUD
# are complemented by four physiological networks that cover the somatomotor,
# cerebellar, autonomic and CSF machinery of the atlas so every node belongs to
# a network (no 'Ambient' fallback):
#   SMN – somatomotor drive (cortico-spinal + basal-ganglia gating + cranial motor)
#   CB  – cerebellar coordination / timing
#   ANS – autonomic + endocrine + ascending-arousal tone
#   CSF – bulk cerebrospinal-fluid / glymphatic flow (peaks in deep sleep)
# Injected verbatim into the HTML export as the JS constant ``BRAIN_STATES`` and
# consumed by applyBrainState() to set per-edge particle speed = 0.1 + act * 2.0.
BRAIN_STATES = {
    "High_Focus_Gamma": {"DMN": 0.1, "SN": 0.5, "ECN": 0.9, "LIM": 0.2, "FPN": 0.9, "DAN": 0.9, "VAN": 0.3, "AUD": 0.2, "SMN": 0.5, "CB": 0.6, "ANS": 0.5, "CSF": 0.1, "Hz": "30-100 (Gamma)", "Description": "High focus, complex problem solving."},
    "Anxiety_Beta":     {"DMN": 0.4, "SN": 0.9, "ECN": 0.5, "LIM": 0.9, "FPN": 0.6, "DAN": 0.7, "VAN": 0.9, "AUD": 0.8, "SMN": 0.7, "CB": 0.6, "ANS": 0.9, "CSF": 0.1, "Hz": "20-30 (Fast Beta)", "Description": "Hyper-vigilance, threat scanning, anxiety."},
    "Normal_Awake":     {"DMN": 0.4, "SN": 0.4, "ECN": 0.6, "LIM": 0.3, "FPN": 0.5, "DAN": 0.5, "VAN": 0.4, "AUD": 0.5, "SMN": 0.6, "CB": 0.6, "ANS": 0.5, "CSF": 0.2, "Hz": "12-20 (Beta)", "Description": "Routine daily function, external attention."},
    "Relaxed_Alpha":    {"DMN": 0.6, "SN": 0.3, "ECN": 0.3, "LIM": 0.2, "FPN": 0.2, "DAN": 0.2, "VAN": 0.2, "AUD": 0.3, "SMN": 0.3, "CB": 0.3, "ANS": 0.3, "CSF": 0.3, "Hz": "8-12 (Alpha)", "Description": "Relaxation, light meditation, zoning out."},
    "Twilight_Theta":   {"DMN": 0.8, "SN": 0.2, "ECN": 0.1, "LIM": 0.5, "FPN": 0.2, "DAN": 0.1, "VAN": 0.1, "AUD": 0.2, "SMN": 0.2, "CB": 0.2, "ANS": 0.3, "CSF": 0.4, "Hz": "4-8 (Theta)", "Description": "Hypnagogia, creativity, pre-sleep."},
    "Deep_Sleep":       {"DMN": 0.2, "SN": 0.1, "ECN": 0.1, "LIM": 0.2, "FPN": 0.1, "DAN": 0.1, "VAN": 0.1, "AUD": 0.1, "SMN": 0.1, "CB": 0.2, "ANS": 0.2, "CSF": 0.9, "Hz": "0.5-4 (Delta)", "Description": "Deep sleep, physical restoration & glymphatic clearance."},
    "REM_Dreaming":     {"DMN": 0.6, "SN": 0.5, "ECN": 0.2, "LIM": 0.9, "FPN": 0.1, "DAN": 0.1, "VAN": 0.2, "AUD": 0.3, "SMN": 0.3, "CB": 0.4, "ANS": 0.7, "CSF": 0.3, "Hz": "Mixed (Beta/Theta)", "Description": "Dreaming, intense emotions, logical inhibition, muscle atonia."},
    "Lucid_Dreaming":   {"DMN": 0.6, "SN": 0.5, "ECN": 0.3, "LIM": 0.9, "FPN": 0.6, "DAN": 0.1, "VAN": 0.2, "AUD": 0.3, "SMN": 0.4, "CB": 0.5, "ANS": 0.6, "CSF": 0.3, "Hz": "Mixed (Beta/Theta)", "Description": "Lucid state: emotional dreaming with restored FPN awareness."},
}

# ── Node → functional-network membership ──────────────────────────────────
# Assignment of every anatomical node to one of the twelve BRAIN_STATES
# networks. Keyed by BASE node name (the _L/_R suffix is stripped before lookup,
# so a single entry covers both hemispheres). This map covers 100% of the atlas
# — no node falls back to the 'Ambient' speed.
#   DMN – default-mode / internal-mentation core
#   SN  – salience (cortical interoception + threat)
#   ECN – executive control
#   LIM – limbic / motivational-emotional (+ reward/mood/circadian modulators)
#   FPN – frontoparietal
#   DAN – dorsal attention (visual-spatial + oculomotor orienting)
#   VAN – ventral attention (somatosensory / trigeminal / vestibular reorienting)
#   AUD – auditory / language
#   SMN – somatomotor (cortico-spinal + basal-ganglia gating + cranial motor)
#   CB  – cerebellar coordination / timing
#   ANS – autonomic + endocrine + ascending-arousal tone
#   CSF – bulk cerebrospinal-fluid / glymphatic flow
NODE_NETWORK = {
    # Default Mode Network
    "Hippocampus": "DMN", "Entorhinal_Ctx": "DMN", "Cingulate": "DMN",
    "Mammillary_Bodies": "DMN", "Thal_Ant": "DMN", "Temporal_Assoc": "DMN",
    "Piriform_Ctx": "DMN",
    # Salience Network
    "Insula": "SN", "Amygdala": "SN", "Nuc_Accumbens": "SN",
    # Executive Control Network
    "PFC": "ECN", "Thal_MD": "ECN", "OFC": "ECN",
    # Limbic Network
    "LHA": "LIM", "VMN": "LIM", "PVN": "LIM", "Nuc_Basalis": "LIM",
    "Olfactory_Bulb": "LIM", "Olfactory_Tubercle": "LIM",
    "Olfactory_Receptors": "LIM", "Olfactory_Tract": "LIM",
    "Olfactory_Trigone": "LIM",
    "Septal_Nuclei": "LIM", "Habenula": "LIM", "Supraoptic_Nuc": "LIM",
    # Frontoparietal Network
    "Parietal_Assoc": "FPN", "Caudate": "FPN",
    # Dorsal Attention Network (visual-spatial)
    "V1": "DAN", "LGB": "DAN", "SC": "DAN", "Retina": "DAN",
    "Optic_Chiasma": "DAN", "Eye_Muscles": "DAN", "CN_III_VI_Nuclei": "DAN",
    # Ventral Attention Network (somatic reorienting)
    "S1": "VAN", "VPL": "VAN", "Thal_VPL": "VAN", "Thal_VPM": "VAN",
    "Vestibular_Ctx": "VAN",
    # Auditory / Language Network
    "Aud_Cortex": "AUD", "Wernicke": "AUD", "Broca": "AUD", "MGB": "AUD",
    "IC": "AUD", "SOC": "AUD", "Cochlear_Nerve": "AUD",
    "Ventral_Cochlear_Nucleus": "AUD", "Dorsal_Cochlear_Nucleus": "AUD",
    "Trapezoid_N": "AUD", "Nucleus_of_Lateral_Lemniscus": "AUD",
    "Spiral_Ganglion": "AUD",
    # Somatomotor Network — cortico-spinal output, basal-ganglia motor gating,
    # cranial motor nuclei and effector muscles.
    "M1": "SMN", "Internal_Capsule": "SMN", "Cerebral_Peduncle": "SMN",
    "Red_Nucleus": "SMN", "Medullary_Pyramid": "SMN", "Pyramidal_Decussation": "SMN",
    "Ant_Horn": "SMN", "Target_Muscles": "SMN",
    "Putamen": "SMN", "GPi": "SMN", "GPe": "SMN", "STN": "SMN", "SNr": "SMN",
    "SNc": "SMN", "Thal_VA": "SMN", "Thal_VL": "SMN",
    "Premotor_Ctx": "SMN", "SMA": "SMN",
    "Facial_Nuc_VII": "SMN", "Hypoglossal_Nuc_XII": "SMN",
    "Facial_Muscles": "SMN", "Tongue_Muscles": "SMN",
    "Trigeminal_Motor_Nuc": "SMN", "Masticatory_Muscles": "SMN",
    # Cerebellar Network — coordination, timing, motor-error correction.
    "Pontine_Nuclei": "CB", "Cerebellar_Ctx_Motor": "CB",
    "Cerebellar_Ctx_Sensory": "CB", "Dentate": "CB",
    "Interposed_Fastigial": "CB", "Inf_Olive": "CB", "Vermis": "CB",
    # Autonomic / Arousal Network — sympathetic, parasympathetic, endocrine,
    # visceral effectors and the ascending brainstem neuromodulatory tone.
    "IML": "ANS", "Symp_Chain": "ANS", "Prevertebral_G": "ANS",
    "Adrenal_Medulla": "ANS", "Adrenal_Cortex": "ANS", "Thyroid": "ANS",
    "Post_Pituitary": "ANS", "Ant_Pituitary": "ANS", "Visceral_Organs": "ANS",
    "NTS": "ANS", "Dorsal_Vagus_Nuc": "ANS", "Nucleus_Ambiguus": "ANS",
    "Salivatory_Nuclei": "ANS", "Salivary_Glands": "ANS",
    "Sacral_Parasympathetic_Nucleus": "ANS", "Pelvic_Splanchnic_Nerves": "ANS",
    "CN_VII": "ANS", "CN_IX": "ANS", "CN_X": "ANS", "Heart": "ANS",
    "RVM": "ANS", "Locus_Coeruleus": "ANS", "Tuberomammillary": "ANS",
    "RF": "ANS", "PAG": "ANS", "PPN_LDT": "ANS",
    "Baroreceptors": "ANS", "CVLM": "ANS", "RVLM": "ANS",
    "Chemoreceptors": "ANS", "Respiratory_Center": "ANS",
    # CSF / Glymphatic Network — bulk cerebrospinal-fluid production and flow.
    "Choroid_Plexus": "CSF", "Lat_Ventricles": "CSF", "Foramen_Monro": "CSF",
    "Third_Vent": "CSF", "Sylvian_Aq": "CSF", "Fourth_Vent": "CSF",
    "Foramina_LM": "CSF", "Subarachnoid": "CSF", "Arachnoid_Gran": "CSF",
    "Venous_Sinuses": "CSF", "Spinal_Canal": "CSF",
    # Extend VAN — somatosensory (body + face) and vestibular ascending paths.
    "DRG": "VAN", "Dorsal_Column": "VAN", "DC_Nuclei": "VAN",
    "Medial_Lemniscal_Decussation": "VAN", "Post_Horn": "VAN",
    "Spinothalamic_Tract": "VAN",
    "Trigeminal_Nerve": "VAN", "Trigeminal_Ganglion": "VAN",
    "Trigeminal_Mes_Nuc": "VAN", "Trigeminal_Principal_Nuc": "VAN",
    "Trigeminal_Spinal_Nuc": "VAN", "Trigeminal_Lemniscus": "VAN",
    "Vestibular_Nerve": "VAN", "Vestibular_Ganglion": "VAN",
    "Vestibular_Nuclei": "VAN", "Vestibulospinal_Tract": "VAN",
    # Extend DAN — pupillary-reflex arc, collicular orienting, thalamic gate.
    "Pretectal": "DAN", "EW": "DAN", "Ciliary_G": "DAN",
    "Posterior_Commissure": "DAN", "Tectospinal_Tract": "DAN", "TRN": "DAN",
    # Extend LIM — circadian pacemaker and reward/mood neuromodulators.
    "SCN": "LIM", "VTA": "LIM", "Raphe": "LIM", "Pineal_Gland": "LIM",
}

# ── Functional-network display metadata ───────────────────────────────────
# A distinct, roughly evenly-spaced hue per network (CSF=blue, ANS=red follow
# the requested convention), the human-readable name, and the legend/graph
# display order. Exported to JS to drive the network colour-coding overlay and
# the dynamic activity legend.
NETWORK_COLORS = {
    "DMN": "#7E57C2",  # violet
    "SN":  "#FDD835",  # yellow
    "ECN": "#3949AB",  # indigo
    "LIM": "#EC407A",  # magenta
    "FPN": "#009688",  # teal
    "DAN": "#43A047",  # green
    "VAN": "#C0CA33",  # lime
    "AUD": "#9C27B0",  # purple
    "SMN": "#FB8C00",  # orange
    "CB":  "#00ACC1",  # cyan
    "ANS": "#E53935",  # red
    "CSF": "#1E88E5",  # blue
}
NETWORK_NAMES = {
    "DMN": "Default Mode",
    "SN":  "Salience",
    "ECN": "Executive Control",
    "LIM": "Limbic",
    "FPN": "Frontoparietal",
    "DAN": "Dorsal Attention",
    "VAN": "Ventral Attn / Somato",
    "AUD": "Auditory / Language",
    "SMN": "Somatomotor",
    "CB":  "Cerebellar",
    "ANS": "Autonomic / Arousal",
    "CSF": "CSF / Glymphatic",
}
NETWORK_ORDER = ["DMN", "SN", "ECN", "LIM", "FPN", "DAN",
                 "VAN", "AUD", "SMN", "CB", "ANS", "CSF"]

# ── Functional-network descriptions (educational overlay) ─────────────────
# Concise clinical summary shown in the side panel when a functional network
# is selected in the Brain State Engine legend. Keys must match NETWORK_ORDER
# exactly; injected into the HTML export as the JS constant ``networkDescriptions``.
NETWORK_DESCRIPTIONS = {
    "DMN":
        "The default-mode network — medial temporal, posterior cingulate, and "
        "medial prefrontal hubs — dominates during rest, mind-wandering, "
        "autobiographical memory, and self-referential thought. It deactivates "
        "when attention turns outward, and its dysregulation is implicated in "
        "depression, rumination, and Alzheimer's disease.",
    "SN":
        "The salience network — anchored by the insula, with amygdala and "
        "ventral striatal (nucleus accumbens) input — detects the most "
        "behaviorally relevant internal and external events and switches control "
        "between the default-mode and executive networks. (In fuller models the "
        "dorsal anterior cingulate is a third anchor alongside the insula; this "
        "atlas models cingulate cortex as a single undifferentiated Papez-circuit "
        "node tagged to the default-mode network instead, so it is not included "
        "here.) Overactivity biases the brain toward threat and underlies anxiety.",
    "ECN":
        "The executive control network — dorsolateral prefrontal cortex with "
        "mediodorsal thalamic and orbitofrontal partners — supports working memory, "
        "goal maintenance, planning, and top-down cognitive control. It ramps up "
        "during demanding tasks; prefrontal damage impairs judgment, flexibility, "
        "and the ability to hold and manipulate goals.",
    "LIM":
        "The limbic network — hypothalamic nuclei, basal forebrain, olfactory "
        "structures, and the reward/mood neuromodulators (VTA dopamine, raphe "
        "serotonin) with the SCN circadian pacemaker — drives motivation, emotion, "
        "appetite, and sleep–wake timing. Its imbalance shapes mood disorders, "
        "addiction, and disturbed circadian rhythms.",
    "FPN":
        "The frontoparietal network links lateral prefrontal and posterior parietal "
        "cortex (with caudate input) to provide flexible, moment-to-moment cognitive "
        "control — rapidly reconfiguring to implement task rules and adjust the other "
        "networks. It is central to fluid intelligence and adaptive, goal-directed "
        "behavior.",
    "DAN":
        "The dorsal attention network mediates voluntary, top-down orienting of "
        "spatial attention and gaze. Here it spans the retino-collicular visual "
        "pathway, oculomotor and pupillary-reflex nuclei, and the thalamic gate, "
        "directing the eyes and spotlight of attention to chosen locations. It is "
        "the goal-driven counterpart to the ventral system.",
    "VAN":
        "The ventral attention network triggers stimulus-driven reorienting toward "
        "unexpected but salient events — the brain's bottom-up 'circuit breaker.' "
        "Here it also carries the body's somatosensory, trigeminal, and vestibular "
        "afferents, the surprising touch, pain, or head-motion signal that "
        "reflexively captures attention.",
    "AUD":
        "The auditory / language network conveys cochlear signals through the "
        "brainstem and medial geniculate nucleus to auditory cortex, with binaural "
        "crossing enabling sound localization, and links Wernicke's and Broca's "
        "areas for comprehension and speech. Central lesions rarely cause deafness "
        "because of bilateral representation.",
    "SMN":
        "The somatomotor network executes voluntary movement — corticospinal output "
        "from M1, basal-ganglia gating of the direct/indirect pathways, and cranial "
        "motor nuclei driving the face and tongue. Upper motor neuron lesions cause "
        "spastic weakness and hyperreflexia; basal-ganglia dysfunction produces "
        "Parkinsonian rigidity or hyperkinetic movement disorders.",
    "CB":
        "The cerebellar network coordinates movement timing, accuracy, and motor "
        "learning by comparing intended with actual motion through cortico-ponto-"
        "cerebellar and olivocerebellar loops, returning corrective signals via the "
        "dentate–thalamic pathway. Lesions cause ipsilateral ataxia, dysmetria, "
        "intention tremor, and dysarthria.",
    "ANS":
        "The autonomic / arousal network regulates visceral organs, endocrine "
        "glands, and homeostasis through balanced sympathetic and parasympathetic "
        "outflow, the HPA stress axis, and the ascending brainstem neuromodulatory "
        "nuclei (locus coeruleus, raphe, PAG) that set global arousal. Dysfunction "
        "causes autonomic instability and disordered stress responses.",
    "CSF":
        "The CSF / glymphatic network produces cerebrospinal fluid at the choroid "
        "plexus and circulates it through the ventricles and subarachnoid space to "
        "the venous sinuses, providing buoyancy, cushioning, and metabolic waste "
        "clearance. This clearance peaks in deep sleep; obstruction of flow produces "
        "hydrocephalus with raised intracranial pressure.",
}

# ── Fixed anatomical coordinates ──────────────────────────────────────────
# Tuple: (lateral, anterior_posterior, superior_inferior) in MNI-inspired
# visualization units (scale 2.5 is applied in assign_anatomical_positions).
#   lateral  : absolute distance from midline (x); _L gets −lat, _R gets +lat.
#   ant_post : positive = frontal/anterior, negative = occipital/posterior.
#   sup_inf  : positive = superior/dorsal, negative = inferior/caudal.
# All midline nodes (see MIDLINE set) are automatically clamped to x = 0.
anatomical_coords = {
    # === Visual pathway ===
    "Retina":               (45,  78, -30),
    "LGB":                  (20, -25,  -5),
    "V1":                   (10, -95,  18),
    "SC":                   (10, -28, -15),
    "Pretectal":            ( 5, -24, -14),
    "EW":                   ( 5, -22, -18),
    "Ciliary_G":            (28,  65, -22),
    "SCN":                  ( 5,   5,  -8),
    "Optic_Chiasma":        ( 0,   8, -18),
    "Posterior_Commissure": ( 0,  -8, -14),
    # === Auditory & Language ===
    "Cochlear_Nerve":            (42, -18, -35),
    "Spiral_Ganglion":           (30, -20, -35),
    "Dorsal_Cochlear_Nucleus":   (15, -35, -35),
    "Ventral_Cochlear_Nucleus":  (15, -32, -33),
    "Trapezoid_N":               (10, -28, -32),
    "SOC":                       (12, -25, -32),
    "Nucleus_of_Lateral_Lemniscus": (11, -28, -25),
    "IC":                        (10, -30, -18),
    "MGB":                       (18, -28,  -7),
    "Aud_Cortex":                (52, -28,  14),
    "Wernicke":                  (52, -50,   8),
    "Broca":                     (48,  38,  18),
    # === Motor pathway ===
    "M1":                    (35,   0,  58),
    "Premotor_Ctx":          (33,  15,  55),
    "SMA":                   ( 8,   8,  62),
    "Internal_Capsule":      (20,  -8,   5),
    "Cerebral_Peduncle":     (14, -20, -22),
    "Red_Nucleus":           ( 8, -18, -20),
    "Medullary_Pyramid":     ( 8, -30, -48),
    "Pyramidal_Decussation": ( 0, -32, -52),
    "Ant_Horn":              ( 8, -22, -95),
    "Target_Muscles":        ( 0, -12, -120),
    # === Somatosensory ===
    "DRG":                           (28, -22, -100),
    "Dorsal_Column":                 ( 6, -25,  -90),
    "DC_Nuclei":                     (10, -38,  -48),
    "Medial_Lemniscal_Decussation":  ( 0, -36,  -49),
    "VPL":                           (18, -20,    4),
    "S1":                            (32, -15,   58),
    # === Limbic system ===
    "Hippocampus":       (28, -25, -10),
    "Amygdala":          (28,  -5, -15),
    "Entorhinal_Ctx":    (28, -32, -18),
    "Cingulate":         ( 5,  10,  38),
    "Nuc_Accumbens":     (12,  10, -14),
    "Mammillary_Bodies": ( 0, -10, -16),
    "Thal_Ant":          ( 8, -10,   8),
    "Septal_Nuclei":     ( 6,   8,  -8),
    "Habenula":          ( 5, -18,  14),
    "Pineal_Gland":      ( 0, -22,  16),
    "PVN":               ( 5,  -2,  -6),
    "Supraoptic_Nuc":    ( 7,  -3,  -7),
    "LHA":               ( 8,  -4, -10),
    "VMN":               ( 6,  -6, -10),
    # === Higher cortical ===
    "PFC":            (25,  55,  40),
    "Parietal_Assoc": (28, -50,  55),
    "Temporal_Assoc": (50, -25,   2),
    "OFC":            (25,  62, -10),
    "Thal_MD":        (10, -12,   8),
    # === Basal ganglia ===
    "Caudate":  (14,  12,   8),
    "Putamen":  (26,   2,   2),
    "GPi":      (18,  -2,  -4),
    "GPe":      (22,   0,  -2),
    "STN":      (12, -12,  -8),
    "SNc":      (10, -18, -26),
    "SNr":      (10, -20, -28),
    "Thal_VA":  (10,  -6,   8),
    "Thal_VL":  (14, -15,   6),
    # === Cerebellar system ===
    "Pontine_Nuclei":         (10, -25, -30),
    "Cerebellar_Ctx_Motor":   (35, -58, -28),
    "Cerebellar_Ctx_Sensory": (28, -55, -35),
    "Dentate":                (20, -52, -30),
    "Interposed_Fastigial":   (10, -48, -35),
    "Inf_Olive":              ( 8, -38, -48),
    "Vermis":                 ( 0, -55, -30),
    # === Autonomic & Endocrine ===
    "IML":               ( 8, -25,  -75),
    "Symp_Chain":        (15, -20,  -85),
    "Prevertebral_G":    ( 5, -10,  -75),
    "Adrenal_Medulla":   (18,   0,  -65),
    "Adrenal_Cortex":    (20,   2,  -63),
    "Thyroid":           (10,  35,  -45),
    "NTS":               ( 8, -42,  -42),
    "Baroreceptors":     (26, -30,  -46),
    "CVLM":              (10, -40,  -46),
    "RVLM":              (12, -37,  -49),
    "Chemoreceptors":    (24, -28,  -44),
    "Respiratory_Center":( 8, -41,  -43),
    "Dorsal_Vagus_Nuc":  ( 5, -42,  -44),
    "Nucleus_Ambiguus":  ( 6, -38,  -45),
    "Salivatory_Nuclei": ( 8, -28,  -33),
    "Salivary_Glands":   (48, -20,  -42),
    "Sacral_Parasympathetic_Nucleus": ( 8, -25,  -95),
    "Pelvic_Splanchnic_Nerves":       (15, -15, -100),
    "CN_VII":            (20, -30,  -40),
    "CN_IX":             (22, -34,  -42),
    "CN_X":              (18, -38,  -44),
    "Insula":            (42,   5,    8),
    "Heart":             ( 0,  15,  -70),
    "Post_Pituitary":    ( 0,  -2,  -22),
    "Ant_Pituitary":     ( 0,   2,  -24),
    "Visceral_Organs":   ( 0,   0,  -85),
    # === ARAS / Neuromodulators ===
    "Locus_Coeruleus":   ( 8, -38, -33),
    "PPN_LDT":           (10, -22, -22),
    "Nuc_Basalis":       (14,   5, -14),
    "Tuberomammillary":  ( 8,  -8, -14),
    "Raphe":             ( 0, -32, -30),
    "VTA":               ( 0, -18, -22),
    "RF":                ( 0, -28, -26),
    "PAG":               ( 0, -26, -18),
    # === Olfactory ===
    "Olfactory_Receptors": (12,  72, -30),
    "Olfactory_Bulb":      ( 8,  62, -28),
    "Olfactory_Tract":     ( 8,  50, -22),
    "Olfactory_Trigone":   ( 8,  42, -20),
    "Olfactory_Tubercle":  (10,  40, -18),
    "Piriform_Ctx":        (22,   5, -18),
    # === Vestibular ===
    "Vestibular_Nerve":  (38, -25, -33),
    "Vestibular_Ganglion": (28, -28, -34),
    "Vestibular_Nuclei": (12, -35, -35),
    "Thal_VPM":          (15, -18,   4),
    "Vestibular_Ctx":    (42, -22,  12),
    # === Pain / Spinothalamic ===
    "Post_Horn":           ( 8, -23,  -90),
    "RVM":                 ( 0, -38,  -45),
    "Spinothalamic_Tract": ( 8, -25,  -65),
    "Thal_VPL":            (18, -22,    2),
    # === Trigeminal pathway ===
    "Trigeminal_Nerve":          (22, -20, -30),
    "Trigeminal_Ganglion":       (18, -20, -32),
    "Trigeminal_Mes_Nuc":        ( 8, -22, -20),
    "Trigeminal_Principal_Nuc":  (10, -25, -30),
    "Trigeminal_Spinal_Nuc":     (10, -40, -42),
    "Trigeminal_Lemniscus":      ( 8, -28, -26),
    # === CSF / Ventricular system ===
    "Choroid_Plexus": ( 0, -15,   0),
    "Lat_Ventricles": ( 0,   0,  15),
    "Foramen_Monro":  ( 0,  -8,   4),
    "Third_Vent":     ( 0, -10,  -3),
    "Sylvian_Aq":     ( 0, -22, -18),
    "Fourth_Vent":    ( 0, -35, -30),
    "Foramina_LM":    ( 0, -38, -32),
    "Subarachnoid":   ( 0,   0,  32),
    "Arachnoid_Gran": ( 0,   0,  55),
    "Venous_Sinuses": ( 0,   0,  60),
    "Spinal_Canal":   ( 0, -22, -80),
    # === Gating (TRN) ===
    "TRN": (20, -18,  0),
    # === Cranial nerve nuclei / effectors / tracts ===
    "Eye_Muscles":           (28,  45, -23),
    "Vestibulospinal_Tract": ( 6, -22, -80),
    "Tectospinal_Tract":     ( 7, -24, -50),
    "Facial_Nuc_VII":        (10, -30, -33),
    "Hypoglossal_Nuc_XII":   ( 6, -42, -46),
    "Trigeminal_Motor_Nuc":  (10, -24, -28),
    "Facial_Muscles":        (32,  22, -32),
    "Tongue_Muscles":        ( 8,  32, -42),
    "Masticatory_Muscles":   (26,  28, -30),
    "CN_III_VI_Nuclei":      ( 0, -14, -22),
}
