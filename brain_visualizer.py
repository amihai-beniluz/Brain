"""
CNS Graph Builder — Part 1: Core class structure.
Build methods (auditory, motor, etc.) will be added in subsequent chunks.
"""
import json
import re
import networkx as nx


class CnsGraphBuilder:
    # ── Anatomical classification ─────────────────────────────────────────────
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
        # Spinal CSF space
        "Spinal_Canal",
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
        "Internal_Capsule":         ("Internal Capsule", "IC",
            "Compact white-matter corridor between thalamus and basal ganglia carrying all major ascending and descending fiber tracts."),
        "Cerebral_Peduncle":        ("Cerebral Peduncle", "",
            "Midbrain white-matter bundle containing corticospinal, corticobulbar, and corticopontine tracts descending from cortex."),
        "Red_Nucleus":              ("Red Nucleus", "RN",
            "Midbrain tegmental nucleus receiving cerebellar and cortical input; contributes to limb coordination via the rubrospinal tract."),
        "Medullary_Pyramid":        ("Medullary Pyramid", "",
            "Ventral medullary bulge formed by the corticospinal tract just before its partial decussation."),
        "Pyramidal_Decussation":    ("Pyramidal Decussation", "",
            "Caudal medullary crossing where ~85% of corticospinal fibers decussate to form the contralateral lateral corticospinal tract."),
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
        "PVN":                      ("Paraventricular Nucleus", "PVN",
            "Hypothalamic nucleus integrating autonomic, neuroendocrine, and limbic signals; releases CRH into the hypophyseal portal system."),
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
        "Brainstem":    "#FB8C00",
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
            "hemiballismus.",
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
        "Facial_Nuc_VII": "SMN", "Hypoglossal_Nuc_XII": "SMN",
        "Facial_Muscles": "SMN", "Tongue_Muscles": "SMN",
        # Cerebellar Network — coordination, timing, motor-error correction.
        "Pontine_Nuclei": "CB", "Cerebellar_Ctx_Motor": "CB",
        "Cerebellar_Ctx_Sensory": "CB", "Dentate": "CB",
        "Interposed_Fastigial": "CB", "Inf_Olive": "CB",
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
        "RF": "ANS", "PAG": "ANS",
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
        "SCN": "LIM", "VTA": "LIM", "Raphe": "LIM",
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
            "The salience network — anchored by the insula and dorsal anterior "
            "cingulate with amygdala and ventral striatal input — detects the most "
            "behaviorally relevant internal and external events and switches control "
            "between the default-mode and executive networks. Overactivity biases the "
            "brain toward threat and underlies anxiety.",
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
        "PVN":               ( 5,  -2,  -6),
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
        # === Autonomic & Endocrine ===
        "IML":               ( 8, -25,  -75),
        "Symp_Chain":        (15, -20,  -85),
        "Prevertebral_G":    ( 5, -10,  -75),
        "Adrenal_Medulla":   (18,   0,  -65),
        "Adrenal_Cortex":    (20,   2,  -63),
        "Thyroid":           (10,  35,  -45),
        "NTS":               ( 8, -42,  -42),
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
        "Facial_Muscles":        (32,  22, -32),
        "Tongue_Muscles":        ( 8,  32, -42),
        "CN_III_VI_Nuclei":      ( 0, -14, -22),
    }

    # ─────────────────────────────────────────────────────────────────────────
    def __init__(self):
        self.G = nx.DiGraph()

    # ── Node creation ─────────────────────────────────────────────────────────

    def add_node_smart(self, base_name, system_name, region, coords_3d,
                       is_bilateral=True):
        """
        Primary node-creation entry point.

        Parameters
        ----------
        base_name   : str   Short, underscore-separated anatomical name.
                            For bilateral nodes this becomes the stem:
                            e.g. "M1" → "M1_L" and "M1_R".
        system_name : str   Functional system label (used for grouping / colour in UI).
        region      : str   Anatomical region key — must be in REGION_COLORS.
        coords_3d   : tuple (x, y, z) base position.
                            x = absolute lateral offset (≥ 0).
                            For bilateral nodes _L gets  -x,  _R gets +x.
                            For midline nodes x is ignored (forced to 0).
        is_bilateral: bool  True  → create base_name_L and base_name_R.
                            False → create a single midline node named base_name.

        Returns
        -------
        tuple of node name(s) that were created/updated.
        """
        color = self.REGION_COLORS.get(region, "#757575")
        level = self.REGION_LEVELS.get(region, 3)
        bx, by, bz = coords_3d

        meta = self.NODE_METADATA.get(base_name, ("", "", ""))
        full_name   = meta[0] or base_name.replace("_", " ")
        abbrev      = meta[1]
        description = meta[2] if len(meta) > 2 else ""
        display_label = f"{full_name} ({abbrev})" if abbrev else full_name

        def _add(name, nx_coord):
            if name.endswith("_L"):
                side = " — L"
            elif name.endswith("_R"):
                side = " — R"
            else:
                side = ""
            self.G.add_node(
                name,
                label=display_label + side,
                description=description,
                group=system_name,
                color=color,
                region=region,
                level=level,
                title=f"{display_label}{side} | System: {system_name} | Region: {region}",
                x=float(nx_coord),
                y=float(by),
                z=float(bz),
            )

        if is_bilateral:
            lateral = max(abs(bx), 30)   # enforce minimum separation
            _add(base_name + "_L", -lateral)
            _add(base_name + "_R", +lateral)
            return base_name + "_L", base_name + "_R"
        else:
            _add(base_name, 0.0)
            return (base_name,)

    # ── Edge creation ─────────────────────────────────────────────────────────

    def add_path_edge(self, src, dst, tract_name, sign=0, neurotransmitter="Unknown"):
        """Add a single directed edge (idempotent; later call wins on data)."""
        effect = {1: "Excitatory", -1: "Inhibitory", 0: "Modulatory"}.get(sign, "Unknown")
        _desc_map = {
            ("Glutamate",       +1): "Glutamatergic excitatory projection depolarizing the postsynaptic neuron.",
            ("GABA",            -1): "GABAergic inhibitory projection hyperpolarizing and suppressing the postsynaptic neuron.",
            ("Dopamine",         0): "Dopaminergic modulatory projection modifying synaptic gain and reward-related plasticity.",
            ("Serotonin",        0): "Serotonergic modulatory projection regulating mood, arousal, and synaptic efficacy.",
            ("Norepinephrine",   0): "Noradrenergic modulatory projection gating arousal and attention via adrenergic receptors.",
            ("ACh",             +1): "Cholinergic excitatory projection activating nicotinic receptors at the neuromuscular junction.",
            ("ACh",              0): "Cholinergic modulatory projection activating muscarinic receptors for parasympathetic or cortical effects.",
            ("Histamine",        0): "Histaminergic modulatory projection promoting wakefulness via cortical H1 receptors.",
            ("CRH",             +1): "Corticotropin-releasing hormone signal activating the anterior pituitary to release ACTH.",
            ("ACTH",            +1): "ACTH hormonal signal stimulating cortisol synthesis and release from the adrenal cortex.",
            ("TSH",             +1): "Thyroid-stimulating hormone signal promoting thyroid hormone synthesis and secretion.",
            ("ADH",             +1): "Vasopressin (ADH) or oxytocin systemic release regulating water balance and social behavior.",
            ("Cortisol",        -1): "Glucocorticoid negative feedback attenuating HPA axis activity at the hypothalamus and hippocampus.",
            ("Epinephrine",     +1): "Catecholamine systemic release mediating the acute fight-or-flight cardiovascular stress response.",
        }
        description = _desc_map.get(
            (neurotransmitter, sign),
            f"{neurotransmitter}-mediated {effect.lower()} signal transmission.",
        )
        self.G.add_edge(
            src, dst,
            label=tract_name,
            description=description,
            title=f"{tract_name} | NT: {neurotransmitter} | {effect}",
            sign=sign,
            neurotransmitter=neurotransmitter,
        )

    # ── Bilateral edge helpers ────────────────────────────────────────────────
    # All four helpers silently append a side tag to tract_name so edges stay
    # distinguishable in the tooltip.

    def _bi(self, src, dst, label, sign=0, nt="Unknown"):
        """Ipsilateral: L→L and R→R."""
        self.add_path_edge(src + "_L", dst + "_L", label + " (L)", sign, nt)
        self.add_path_edge(src + "_R", dst + "_R", label + " (R)", sign, nt)

    def _cross(self, src, dst, label, sign=0, nt="Unknown"):
        """Contralateral / decussating: L→R and R→L."""
        self.add_path_edge(src + "_L", dst + "_R", label + " (L→R)", sign, nt)
        self.add_path_edge(src + "_R", dst + "_L", label + " (R→L)", sign, nt)

    def _to_m(self, src, dst_mid, label, sign=0, nt="Unknown"):
        """Bilateral source → midline target (both sides converge)."""
        self.add_path_edge(src + "_L", dst_mid, label + " (L)", sign, nt)
        self.add_path_edge(src + "_R", dst_mid, label + " (R)", sign, nt)

    def _from_m(self, src_mid, dst, label, sign=0, nt="Unknown"):
        """Midline source -> bilateral targets (broadcasts to both sides)."""
        self.add_path_edge(src_mid, dst + "_L", label + " (->L)", sign, nt)
        self.add_path_edge(src_mid, dst + "_R", label + " (->R)", sign, nt)

    # ── Pathway analysis ─────────────────────────────────────────────────────

    def get_pathway_properties(self, source, target):
        """
        Shortest directed path from source → target with net-sign computation.
        Accepts fully suffixed node names (e.g. "M1_L", "Ant_Horn_R").
        Returns None if no path exists.
        """
        try:
            path = nx.shortest_path(self.G, source, target)
        except (nx.NetworkXNoPath, nx.NodeNotFound):
            return None

        net_sign, edges, untagged = 1, [], []
        for u, v in zip(path[:-1], path[1:]):
            data = self.G.edges[u, v]
            sign = data.get("sign", 0)
            edges.append({
                "from": u, "to": v,
                "tract": data.get("label", ""),
                "sign": sign,
                "neurotransmitter": data.get("neurotransmitter", "Unknown"),
            })
            if sign in (1, -1):
                net_sign *= sign
            else:
                untagged.append((u, v))

        return {
            "path":           path,
            "edges":          edges,
            "net_sign":       net_sign,
            "interpretation": {1: "Net Excitatory (+1)", -1: "Net Inhibitory (-1)"}.get(
                                  net_sign, f"Net sign = {net_sign}"),
            "untagged_edges": untagged,
            "complete":       not untagged,
        }

    # ── Functional-system lookup ──────────────────────────────────────────────

    def get_system_nodes(self, system_name):
        """
        Return the concrete node ids that make up a functional system.

        ``system_name`` must be a key of ``SYSTEM_REGISTRY``. The constituent
        nodes are resolved live from the graph by matching each node's ``group``
        attribute against the group labels registered for the system, so the
        result automatically includes every _L / _R bilateral variant and stays
        in sync with the build_* methods. Returns a sorted list of node ids
        (empty if the system is unknown or the graph has not been built yet).
        """
        groups = set(self.SYSTEM_REGISTRY.get(system_name, ()))
        extras = self.SYSTEM_EXTRA_NODES.get(system_name, ())
        if not groups and not extras:
            return []
        result = {
            n for n, a in self.G.nodes(data=True) if a.get("group") in groups
        }
        # Promote shared 'Hub' nodes into this system (see SYSTEM_EXTRA_NODES),
        # expanding each base name to its midline / _L / _R variants that exist.
        for base in extras:
            for cand in (base, base + "_L", base + "_R"):
                if cand in self.G:
                    result.add(cand)
        return sorted(result)

    def get_all_system_nodes(self):
        """Map every registered system name to its list of constituent node ids."""
        return {name: self.get_system_nodes(name) for name in self.SYSTEM_REGISTRY}

    def validate_system_connectivity(self):
        """
        Audit the internal structural integrity of every functional system.

        For each system in ``SYSTEM_REGISTRY`` this builds the induced sub-graph
        of that system's own nodes and only the edges whose *both* endpoints
        belong to the system (the same isolation rule the HTML overlay uses), then
        reports how that sub-graph splits into connected components.

        The global graph is fully connected, so any system that fractures into
        more than one component here is missing internal ("intra-system") wiring —
        exactly the gaps to patch by adding edges. Nodes that land in a size-1
        component are flagged as 'Disconnected Orphans': they belong to the system
        but reach the rest of it only by passing through nodes of other systems.

        Returns
        -------
        dict  system_name -> list of components (each a sorted list of node ids),
              ordered largest component first.
        """
        undirected = self.G.to_undirected()
        results = {}

        print("\n" + "=" * 70)
        print("FUNCTIONAL SYSTEM CONNECTIVITY AUDIT")
        print("=" * 70)

        for name in self.SYSTEM_REGISTRY:
            nodes = self.get_system_nodes(name)
            # Induced sub-graph: system nodes + only intra-system edges (both
            # endpoints in the system). networkx.subgraph does exactly this.
            sub = undirected.subgraph(nodes)
            components = sorted(
                (sorted(c) for c in nx.connected_components(sub)),
                key=len, reverse=True,
            )
            results[name] = components

            orphans = [c[0] for c in components if len(c) == 1]
            status = "OK" if len(components) <= 1 else f"{len(components)} ISLANDS"
            print(f"\n[{status}] {name}  "
                  f"({len(nodes)} nodes, {sub.number_of_edges()} intra-system edges)")

            if not nodes:
                print("    (no nodes — system not built?)")
                continue

            for i, comp in enumerate(components, 1):
                print(f"    Cluster {i} ({len(comp)} nodes): [{', '.join(comp)}]")

            if orphans:
                print(f"    !! Disconnected Orphans ({len(orphans)}): "
                      f"[{', '.join(orphans)}]")

        # ── Summary ───────────────────────────────────────────────────────────
        fractured = {n: c for n, c in results.items() if len(c) > 1}
        print("\n" + "-" * 70)
        if fractured:
            print(f"[X] {len(fractured)} system(s) have internal wiring gaps:")
            for n, c in fractured.items():
                print(f"      {n}: {len(c)} clusters")
        else:
            print("[OK] Every system forms a single internally connected circuit.")
        print("=" * 70)

        return results

    # ── Graph statistics ──────────────────────────────────────────────────────

    def report_bilateral_stats(self):
        """
        Counts bilateral pairs (nodes sharing a _L/_R stem) and midline nodes,
        then prints a summary including the full midline node list.
        """
        pairs, midline_nodes = set(), []
        for n in self.G.nodes():
            if n.endswith("_L") and (n[:-2] + "_R") in self.G.nodes():
                pairs.add(n[:-2])
            elif not (n.endswith("_L") or n.endswith("_R")):
                midline_nodes.append(n)

        lines = [
            f"Bilateral pairs : {len(pairs):4d}  ({len(pairs)*2} nodes)",
            f"Midline nodes   : {len(midline_nodes):4d}",
            f"Total nodes     : {self.G.number_of_nodes()}",
            f"Total edges     : {self.G.number_of_edges()}",
            "",
            "Midline node list:",
        ] + [f"  {n}" for n in sorted(midline_nodes)]
        report = "\n".join(lines)
        print(report)
        return report

    # ── Connectivity verification ─────────────────────────────────────────────

    def verify_connectedness(self):
        components = list(nx.connected_components(self.G.to_undirected()))
        print(f"\n[Verification] Isolated islands: {len(components)}")
        if len(components) == 1:
            print("[OK] Graph is fully connected.")
        else:
            print("[X]  Split detected:")
            for i, c in enumerate(components):
                sample = sorted(c)[:3]
                print(f"     Island {i+1}: {sample}… ({len(c)} nodes)")

    # ── 3-D interactive export ────────────────────────────────────────────────

    def generate_interactive_html(self, filename="cns_mainframe_complete.html"):
        """
        Produces a self-contained 3-D force-directed HTML atlas.
        Requires internet access to load 3d-force-graph from the unpkg CDN.
        """
        # Resolve a node id (possibly _L/_R suffixed) to its functional network.
        def _net_of(node_id):
            base = re.sub(r"_(L|R)$", "", node_id)
            return self.NODE_NETWORK.get(base)

        nodes_data = [
            {
                "id": n,
                "name": a.get("label", n),
                "group": a.get("group", "Unknown"),
                "color": a.get("color", "#757575"),
                "region": a.get("region", "Brainstem"),
                "description": a.get("description", ""),
                # Functional-network membership (one of the 8 BRAIN_STATES keys) or
                # null; drives per-edge particle speed in the Brain State Engine.
                "net": _net_of(n),
                "x":  a.get("x",  0),
                "y":  a.get("y",  0),
                "z":  a.get("z",  0),
                # fx/fy/fz pin the node in the force simulation so anatomical
                # positions are preserved and physics cannot displace them.
                "fx": a.get("fx", a.get("x", 0)),
                "fy": a.get("fy", a.get("y", 0)),
                "fz": a.get("fz", a.get("z", 0)),
            }
            for n, a in self.G.nodes(data=True)
        ]
        # Colour convention: Green = Excitatory (+1), Red = Inhibitory (-1),
        # muted blue-grey = Modulatory (0).
        edge_colors = {1: "#43A047", -1: "#E53935", 0: "#666688"}
        links_data = [
            {
                "source": s,
                "target": d,
                "label": a.get("label", ""),
                "description": a.get("description", ""),
                "nt": a.get("neurotransmitter", "Unknown"),
                "sign": a.get("sign", 0),
                "color": edge_colors.get(a.get("sign", 0), "#666688"),
            }
            for s, d, a in self.G.edges(data=True)
        ]

        graph_json = json.dumps({"nodes": nodes_data, "links": links_data})
        nn, ne = len(nodes_data), len(links_data)

        # Brain State Engine data, injected verbatim as the JS BRAIN_STATES const.
        brain_states_json = json.dumps(self.BRAIN_STATES)

        # Functional-network colour/label metadata for the overlay + dynamic legend.
        network_colors_json = json.dumps(self.NETWORK_COLORS)
        network_order_json = json.dumps(self.NETWORK_ORDER)
        network_names_json = json.dumps(self.NETWORK_NAMES)
        network_legend_rows = "".join(
            f'<div class="netrow" data-net="{ab}" '
            f'onclick="highlightNetwork(this.dataset.net)">'
            f'<span class="netdot" style="background:{self.NETWORK_COLORS[ab]}"></span>'
            f'<span class="netlbl">{ab}</span>'
            f'<span class="netname">{self.NETWORK_NAMES.get(ab, ab)}</span>'
            f'<span class="netbar"><i style="background:{self.NETWORK_COLORS[ab]}"></i></span>'
            f'</div>'
            for ab in self.NETWORK_ORDER
        )
        # Functional-network overlay: map each network abbreviation → its member
        # node ids (derived from each node's resolved `net`), plus the per-network
        # description. Drives the clickable legend rows (highlightNetwork in JS).
        network_nodes = {ab: [] for ab in self.NETWORK_ORDER}
        for nd in nodes_data:
            if nd["net"] in network_nodes:
                network_nodes[nd["net"]].append(nd["id"])
        network_nodes = {ab: ids for ab, ids in network_nodes.items() if ids}
        network_nodes_json = json.dumps(network_nodes)
        network_descriptions_json = json.dumps({
            ab: self.NETWORK_DESCRIPTIONS.get(ab, "") for ab in network_nodes
        })

        # Pre-build a compact search index with only the fields needed for filtering.
        # We do this in Python so the JS never has to worry about library mutations to gd.
        search_index = json.dumps([
            {"id": n, "name": a.get("label", n)}
            for n, a in self.G.nodes(data=True)
        ])

        # Functional-system overlay: map each system name → its node ids, and
        # pre-render the clickable buttons for the panel. Only systems that
        # actually resolved to nodes are emitted (guards against empty groups).
        system_nodes = {
            name: nodes for name, nodes in self.get_all_system_nodes().items() if nodes
        }
        systems_json = json.dumps(system_nodes)
        # Only emit descriptions for systems that actually rendered a button.
        system_descriptions_json = json.dumps({
            name: self.SYSTEM_DESCRIPTIONS.get(name, "")
            for name in system_nodes
        })
        system_buttons = "".join(
            f'<button class="sysbtn" onclick="highlightSystem(this.dataset.sys)" '
            f'data-sys="{name}">{name} '
            f'<span class="syscount">{len(nodes)}</span></button>'
            for name, nodes in system_nodes.items()
        )

        html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <title>CNS 3D Anatomical Atlas</title>
  <style>
    *{{margin:0;padding:0;box-sizing:border-box}}
    body{{background:#0d0d1a;color:#e0e0e0;font-family:Tahoma,sans-serif;overflow:hidden}}
    #gc{{width:100vw;height:100vh}}
    #panel{{position:fixed;top:12px;left:12px;background:rgba(8,8,24,.88);
            padding:14px;border-radius:10px;max-width:380px;
            height:auto;min-height:20vh;max-height:90vh;
            overflow-y:auto;z-index:100;border:1px solid #2a2a4a;
            transition:height 0.3s ease}}
    #panel h2{{font-size:14px;color:#fff;margin-bottom:8px}}
    #detail{{font-size:12px;color:#aaa;line-height:1.6}}
    .nd{{color:#bbb;font-size:11px;line-height:1.5;display:block;margin-top:5px}}
    #stats{{position:fixed;bottom:12px;left:12px;background:rgba(8,8,24,.88);
             padding:10px 14px;border-radius:10px;z-index:100;
             border:1px solid #2a2a4a;font-size:11px;color:#666}}
    #legend{{position:fixed;bottom:12px;right:12px;background:rgba(8,8,24,.88);
              padding:8px 14px;border-radius:10px;z-index:100;border:1px solid #2a2a4a}}
    #legend h3{{font-size:12px;color:#ccc;margin-bottom:7px}}
    .li{{display:flex;align-items:center;margin:3px 0;font-size:11px;color:#bbb}}
    .dot{{width:10px;height:10px;border-radius:50%;margin-right:8px;flex-shrink:0}}
    .sq{{width:10px;height:4px;border-radius:1px;margin-right:8px;flex-shrink:0}}
    hr.sep{{border:none;border-top:1px solid #2a2a4a;margin:7px 0}}
    #hint{{position:fixed;bottom:12px;left:12px;font-size:10px;color:#444}}
    #search-bar{{position:fixed;top:12px;left:50%;transform:translateX(-50%);
                 z-index:200;display:flex;flex-direction:column;align-items:stretch;width:320px}}
    #search-input{{width:100%;padding:8px 14px;border-radius:8px;border:1px solid #2a2a4a;
                   background:rgba(8,8,24,.94);color:#e0e0e0;font-size:13px;outline:none;
                   font-family:Tahoma,sans-serif}}
    #search-input:focus{{border-color:#4a4a8a;background:rgba(8,8,24,.98)}}
    #search-input::placeholder{{color:#444}}
    #search-dropdown{{width:100%;background:rgba(8,8,24,.97);border:1px solid #2a2a4a;
                      border-top:none;border-radius:0 0 8px 8px;max-height:220px;
                      overflow-y:auto;display:none}}
    .si{{padding:7px 14px;cursor:pointer;font-size:12px;color:#ccc;
         border-bottom:1px solid #111128}}
    .si:last-child{{border-bottom:none}}
    .si:hover,.si.active{{background:#1a1a3a;color:#fff}}
    .si-id{{color:#555;font-size:10px;margin-left:5px}}
    #systems h3{{font-size:12px;color:#ccc;margin:4px 0 7px}}
    #sysbtns{{display:flex;flex-wrap:wrap;gap:5px}}
    .sysbtn{{background:#14142e;color:#cfcfe6;border:1px solid #2a2a4a;
             border-radius:6px;padding:5px 9px;font-size:11px;cursor:pointer;
             font-family:Tahoma,sans-serif;transition:background .15s,border-color .15s}}
    .sysbtn:hover{{background:#20204a;border-color:#4a4a8a}}
    .sysbtn.active{{background:#3a3a7a;border-color:#8a8ad0;color:#fff}}
    .syscount{{color:#777;font-size:9px;margin-left:3px}}
    .sysbtn.active .syscount{{color:#cfcfe6}}
    #sysclear{{background:none;border:none;color:#6a6a9a;font-size:10px;
               cursor:pointer;margin-top:7px;padding:0;text-decoration:underline}}
    #sysclear:hover{{color:#aaa}}
    .sys-desc{{font-size:12px;color:#aaa;line-height:1.6;margin:6px 0 8px}}
    .sys-nodes{{font-size:10px;color:#666;line-height:1.5;margin-top:8px;word-break:break-word}}
    #resetview{{position:fixed;bottom:28px;left:50%;transform:translateX(-50%);
                z-index:150;background:#14142e;color:#cfcfe6;border:1px solid #2a2a4a;
                border-radius:6px;padding:7px 14px;font-size:12px;cursor:pointer;
                font-family:Tahoma,sans-serif;transition:background .15s,border-color .15s}}
    #resetview:hover{{background:#20204a;border-color:#4a4a8a}}
    #brainstate{{position:fixed;top:12px;right:12px;background:rgba(8,8,24,.88);
                 padding:9px 14px;border-radius:10px;max-width:320px;width:320px;
                 max-height:calc(100vh - 24px);overflow-y:auto;z-index:100;
                 border:1px solid #2a2a4a}}
    #brainstate h3{{font-size:12px;color:#ccc;margin:4px 0 7px}}
    #state-select{{width:100%;padding:7px 10px;border-radius:6px;border:1px solid #2a2a4a;
                   background:#14142e;color:#e0e0e0;font-size:12px;
                   font-family:Tahoma,sans-serif;outline:none;cursor:pointer}}
    #state-select:focus{{border-color:#4a4a8a}}
    #state-info{{margin-top:8px}}
    .state-hz{{font-size:12px;color:#8a8ad0;font-weight:bold;margin-bottom:4px}}
    .state-desc{{font-size:11px;color:#aaa;line-height:1.5}}
    #colormode{{display:flex;align-items:center;flex-wrap:wrap;gap:5px;margin-top:11px}}
    .cmlbl{{font-size:11px;color:#888;margin-right:2px}}
    .cmbtn{{background:#14142e;color:#cfcfe6;border:1px solid #2a2a4a;border-radius:6px;
            padding:4px 9px;font-size:11px;cursor:pointer;font-family:Tahoma,sans-serif;
            transition:background .15s,border-color .15s}}
    .cmbtn:hover{{background:#20204a;border-color:#4a4a8a}}
    .cmbtn.active{{background:#3a3a7a;border-color:#8a8ad0;color:#fff}}
    #netlegend{{margin-top:12px}}
    #netlegend h3{{font-size:12px;color:#ccc;margin:4px 0 7px}}
    .nlhint{{font-size:9px;color:#666;font-weight:normal}}
    .netrow{{display:flex;align-items:center;gap:7px;margin:3px 0;font-size:11px;
             color:#bbb;transition:opacity .2s,background .15s;cursor:pointer;
             padding:2px 5px;border-radius:5px;border:1px solid transparent}}
    .netrow:hover{{background:#20204a}}
    .netrow.active{{background:#3a3a7a;border-color:#8a8ad0}}
    .netrow.active .netlbl,.netrow.active .netname{{color:#fff}}
    .netdot{{width:11px;height:11px;border-radius:50%;flex-shrink:0}}
    .netlbl{{width:34px;font-weight:bold;color:#ddd;flex-shrink:0}}
    .netname{{flex:1;color:#999;font-size:10px;white-space:nowrap;overflow:hidden;
              text-overflow:ellipsis}}
    .netbar{{width:46px;height:5px;background:#1a1a30;border-radius:3px;
             overflow:hidden;flex-shrink:0}}
    .netbar > i{{display:block;height:100%;width:0;border-radius:3px;transition:width .2s}}
    .netrow.hot .netlbl{{color:#fff}}
    .netrow.hot .netdot{{animation:netpulse 1.1s ease-in-out infinite}}
    @keyframes netpulse{{0%,100%{{transform:scale(1);opacity:1}}
                         50%{{transform:scale(1.4);opacity:.75}}}}
  </style>
</head>
<body>
  <div id="search-bar">
    <input id="search-input" type="text" placeholder="&#128269; Search nodes..." autocomplete="off" spellcheck="false">
    <div id="search-dropdown"></div>
  </div>
  <div id="panel">
    <h2>CNS 3D Anatomical Atlas</h2>
    <div id="detail">Hover a node or edge for details.</div>
    <hr class="sep">
    <div id="systems">
      <h3>Functional Systems</h3>
      <div id="sysbtns">{system_buttons}</div>
      <button id="sysclear" onclick="clearHighlight()">Show all / reset</button>
    </div>
  </div>
  <div id="brainstate">
    <h3>Brain State Engine</h3>
    <select id="state-select"></select>
    <div id="state-info"></div>
    <div id="colormode">
      <span class="cmlbl">Colour nodes by:</span>
      <button class="cmbtn active" data-mode="region" onclick="setColorMode('region')">Regions</button>
      <button class="cmbtn" data-mode="network" onclick="setColorMode('network')">Networks</button>
    </div>
    <div id="netlegend">
      <h3>Functional Networks <span class="nlhint">bar = activity</span></h3>
      {network_legend_rows}
    </div>
  </div>
  <div id="stats">Nodes: {nn} &nbsp;&bull;&nbsp; Edges: {ne}</div>
  <div id="legend">
    <h3>Brain Regions</h3>
    <div class="li"><div class="dot" style="background:#E53935"></div>Cortex</div>
    <div class="li"><div class="dot" style="background:#8E24AA"></div>Limbic</div>
    <div class="li"><div class="dot" style="background:#1E88E5"></div>Diencephalon</div>
    <div class="li"><div class="dot" style="background:#FB8C00"></div>Brainstem</div>
    <div class="li"><div class="dot" style="background:#FFB300"></div>Spinal Cord</div>
    <div class="li"><div class="dot" style="background:#00E676"></div>Ventricles</div>
    <div class="li"><div class="dot" style="background:#757575"></div>Peripheral</div>
    <hr class="sep">
    <div class="li"><div class="sq" style="background:#43A047"></div>Excitatory</div>
    <div class="li"><div class="sq" style="background:#E53935"></div>Inhibitory</div>
    <div class="li"><div class="sq" style="background:#666688"></div>Modulatory</div>
  </div>
  <button id="resetview" onclick="resetView()">&#8635; Reset View</button>
  <div id="hint">Left-drag: rotate &nbsp; Scroll: zoom &nbsp; Right-drag: pan &nbsp;&bull;&nbsp; Click node: focus &nbsp; Click empty: reset &nbsp;&bull;&nbsp; Nodes locked</div>
  <div id="gc"></div>

  <script src="https://unpkg.com/d3@7/dist/d3.min.js"></script>
  <script src="https://unpkg.com/3d-force-graph@1/dist/3d-force-graph.min.js"></script>
  <script>
      const gd = {graph_json};
      const det = document.getElementById('detail');

      // Search index: a plain snapshot of id+name, built before the graph library
      // can mutate gd.nodes (d3-force replaces source/target strings with object
      // refs and may add phantom entries that lack our custom properties).
      const searchableNodes = {search_index};

      // Functional-system overlay data: system name → array of member node ids.
      // Exported from SYSTEM_REGISTRY via get_all_system_nodes() so the JS never
      // has to re-derive membership. Used by highlightSystem() below.
      const systemNodes = {systems_json};

      // System name → clinical description (educational overlay). Rendered in the
      // side panel by highlightSystem(). Exported from SYSTEM_DESCRIPTIONS.
      const systemDescriptions = {system_descriptions_json};

      // Brain State Engine: network-activity presets exported from BRAIN_STATES.
      const BRAIN_STATES = {brain_states_json};

      // Functional-network colour-coding overlay metadata.
      const NETWORK_COLORS = {network_colors_json};
      const NETWORK_ORDER  = {network_order_json};
      const NETWORK_NAMES  = {network_names_json};

      // Functional-network overlay data: network abbreviation → member node ids,
      // and network abbreviation → clinical description. Drive highlightNetwork().
      const networkNodes = {network_nodes_json};
      const networkDescriptions = {network_descriptions_json};

      // Colour mode ('region' = anatomical region colours + sign-coloured edges,
      // the default that preserves the Red=Inhibitory / Green=Excitatory key;
      // 'network' = nodes/edges tinted by functional network, brightness = current
      // activity). curAct holds the per-network activity, animated on state change
      // and read by the colour accessors + the dynamic legend.
      let colorMode = 'region';
      const curAct = {{}};
      NETWORK_ORDER.forEach(k => {{ curAct[k] = BRAIN_STATES['Normal_Awake'][k]; }});

      // Blend a #RRGGBB toward the app background (#0d0d1a) by factor t (0=bg,1=full).
      // Used so low-activity networks fade out and high-activity ones burn bright.
      function blendHex(hex, t) {{
        if (typeof hex !== 'string' || hex[0] !== '#' || hex.length < 7) return hex;
        t = Math.max(0, Math.min(1, t));
        const br = 13, bgc = 13, bb = 26;
        const r = Math.round(br  + (parseInt(hex.slice(1, 3), 16) - br)  * t);
        const g = Math.round(bgc + (parseInt(hex.slice(3, 5), 16) - bgc) * t);
        const b = Math.round(bb  + (parseInt(hex.slice(5, 7), 16) - bb)  * t);
        return '#' + [r, g, b].map(v => v.toString(16).padStart(2, '0')).join('');
      }}

      // ── Focus + Context state ─────────────────────────────────────────────────
      // Rather than poke undocumented internal THREE handles (which share cached
      // materials across same-coloured elements and caused opacity to bleed onto
      // unrelated nodes/links), we drive the highlight entirely through the library's
      // own colour accessors. three-forcegraph derives each element's material
      // opacity as (globalOpacity × alpha-of-returned-colour) and rebuilds materials
      // per element — so returning an rgba() colour gives correct, isolated per-node
      // and per-link opacity. These bindings must exist before the graph is created,
      // because the accessors below run during the very first render.
      let highlightActive = false;
      const highlightNodes = new Set();   // node ids kept fully visible
      const highlightLinks = new Set();   // link objects kept fully visible

      // Convert a #RRGGBB hex to rgba() with the given alpha; pass anything else through.
      function withAlpha(hex, a) {{
        if (typeof hex !== 'string' || hex[0] !== '#' || hex.length < 7) return hex;
        const r = parseInt(hex.slice(1, 3), 16);
        const g = parseInt(hex.slice(3, 5), 16);
        const b = parseInt(hex.slice(5, 7), 16);
        return `rgba(${{r}},${{g}},${{b}},${{a}})`;
      }}
      // Base (pre-dimming) colour of a node: its anatomical region colour in
      // 'region' mode, or its functional-network colour tinted by current activity
      // in 'network' mode.
      function baseNodeColor(n) {{
        if (colorMode === 'network') {{
          const net = n.net;
          const act = (net && curAct[net] !== undefined) ? curAct[net] : 0;
          return blendHex(NETWORK_COLORS[net] || '#888888', 0.2 + 0.8 * act);
        }}
        return n.color;
      }}
      // Base colour of a link: its sign colour (Excitatory/Inhibitory/Modulatory) in
      // 'region' mode, or — in 'network' mode — the colour of the more active of its
      // two endpoint networks (matching the particle-speed priority rule), tinted by
      // that activity.
      function baseLinkColor(l) {{
        if (colorMode === 'network') {{
          const nets = l.nets || [];
          if (!nets.length) return '#33334d';
          let best = nets[0], bestA = curAct[nets[0]] || 0;
          if (nets.length === 2) {{
            const a2 = curAct[nets[1]] || 0;
            if (a2 > bestA) {{ best = nets[1]; bestA = a2; }}
          }}
          return blendHex(NETWORK_COLORS[best] || '#888888', 0.15 + 0.85 * bestA);
        }}
        return l.color;
      }}
      // Per-element colour: full base colour when no focus is active or the element is
      // in the focus set; a faint 0.1-alpha version otherwise (Focus + Context dimming).
      const nodeColorAcc = n => {{
        const base = baseNodeColor(n);
        return (!highlightActive || highlightNodes.has(n.id)) ? base : withAlpha(base, 0.1);
      }};
      const linkColorAcc = l => {{
        const base = baseLinkColor(l);
        return (!highlightActive || highlightLinks.has(l)) ? base : withAlpha(base, 0.1);
      }};
      // Suppress flow particles on links outside the focus set to reduce visual noise.
      const linkParticlesAcc = l => (l.sign !== 0 && (!highlightActive || highlightLinks.has(l))) ? 2 : 0;

      // window.Graph makes the instance reachable from any scope (search handlers,
      // browser console, etc.) — const/let are script-scoped only.
      window.Graph = ForceGraph3D({{ controlType: 'orbit' }})(document.getElementById('gc'))
        .width(window.innerWidth)
        .height(window.innerHeight)
        .backgroundColor('#0d0d1a')
        .graphData(gd)
        .nodeId('id').nodeLabel(n=>n.name).nodeColor(nodeColorAcc)
        .nodeVal(1.5).nodeOpacity(0.92)
        // Lock nodes in their calculated anatomical positions: dragging is
        // strictly forbidden so the structural integrity of the atlas is
        // preserved. The whole graph stays rotatable / zoomable via the orbit
        // controls; only per-node displacement is disabled here.
        .enableNodeDrag(false)
        .linkSource('source').linkTarget('target').linkLabel(l=>l.label)
        .linkColor(linkColorAcc).linkOpacity(0.55).linkWidth(0.8)
        .linkDirectionalArrowLength(5).linkDirectionalArrowRelPos(1)
        .linkDirectionalParticles(linkParticlesAcc)
        .linkDirectionalParticleSpeed(0.005).linkDirectionalParticleWidth(2)
        .onNodeHover(n=>{{
          document.body.style.cursor=n?'pointer':'default';
          if(n){{
            let h=`<b style="color:#fff">${{n.name}}</b><br>`;
            h+=`Region: <span style="color:${{n.color}}">${{n.region}}</span><br>`;
            h+=`System: ${{n.group}}`;
            if(n.description) h+=`<span class="nd">${{n.description}}</span>`;
            h+=`<br><span style="color:#555;font-size:10px">x=${{n.x.toFixed(0)}} y=${{n.y.toFixed(0)}} z=${{n.z.toFixed(0)}}</span>`;
            det.innerHTML=h;
          }}else{{
            det.innerHTML='Hover a node or edge for details.';
          }}
        }})
        .onLinkHover(l=>{{
          if(!l)return;
          const eff=l.sign===1?'<span style="color:#43A047">Excitatory</span>':l.sign===-1?'<span style="color:#E53935">Inhibitory</span>':'<span style="color:#888">Modulatory</span>';
          const s=typeof l.source==='object'?l.source.name:l.source;
          const t=typeof l.target==='object'?l.target.name:l.target;
          let h=`<b style="color:#fff">${{l.label||'Connection'}}</b><br>${{s}}&rarr;${{t}}<br>NT:${{l.nt}} &nbsp;${{eff}}`;
          if(l.description) h+=`<span class="nd">${{l.description}}</span>`;
          det.innerHTML=h;
        }})
        // Focus + Context: a node click highlights it and replaces any prior focus;
        // a background (empty-scene) click clears the focus entirely.
        .onNodeClick(n=>{{ showNodeDetail(n); highlightNode(n.id); }})
        .onBackgroundClick(()=>clearHighlight());

      // All nodes carry fx/fy/fz so the simulation cannot displace them.
      // IMPORTANT: the 'link' force must NOT be removed — 3d-force-graph relies
      // on d3.forceLink to resolve each link's source/target string id into the
      // actual node object. Without it, link.source stays a string, link.source.x
      // is undefined, and no edges render. We keep the link force but set its
      // strength to 0 so it performs id→object resolution without pulling the
      // (already pinned) nodes. Charge/positional forces are removed as they are
      // redundant once every node is pinned.
      Graph.d3Force('charge', null);
      Graph.d3Force('x',      null);
      Graph.d3Force('y',      null);
      Graph.d3Force('z',      null);
      const linkForce = Graph.d3Force('link');
      if (linkForce) linkForce.strength(0);

      // ── Brain State Engine ────────────────────────────────────────────────────
      // Every node carries a `net` (one of the 8 BRAIN_STATES networks, or null).
      // We classify each edge by its endpoints' networks, then drive its directional
      // particle speed from the selected state's activity for that network. Edges
      // touching no network flow at a fixed 'Ambient' speed.
      const SPEED_SCALE   = 0.008;  // maps conceptual speed → renderer particle speed
      const AMBIENT_SPEED = 0.1;    // fixed conceptual speed for non-network edges

      // id → network lookup, snapshotted before d3-force replaces the string
      // source/target ids on links with live node object references.
      const netById = {{}};
      gd.nodes.forEach(n => {{ netById[n.id] = n.net || null; }});

      // Classify each edge once: record its endpoints' networks and a readable
      // network_type (the shared network, '(mixed)', or 'Ambient').
      function classifyEdges() {{
        Graph.graphData().links.forEach(l => {{
          const a = netById[linkEndId(l.source)] || null;
          const b = netById[linkEndId(l.target)] || null;
          l.nets = [a, b].filter(Boolean);
          l.network_type = (!a && !b) ? 'Ambient'
            : (a && b && a !== b) ? '(mixed)'
            : (a || b);
        }});
      }}

      // Conceptual particle speed for an edge under state `st`:
      //   endpoints share a network       → that network's activity
      //   endpoints in different networks → the higher-activity network (priority)
      //   only one endpoint has a network → that network's activity
      //   neither endpoint has a network  → fixed AMBIENT_SPEED
      // Network edges use the requested formula: 0.1 + activity * 2.0.
      function edgeConceptualSpeed(l, st) {{
        const nets = l.nets || [];
        if (!nets.length) return AMBIENT_SPEED;
        const act = (nets.length === 2)
          ? (nets[0] === nets[1] ? st[nets[0]] : Math.max(st[nets[0]], st[nets[1]]))
          : st[nets[0]];
        return 0.1 + act * 2.0;
      }}

      const stateSelect = document.getElementById('state-select');
      const stateInfo   = document.getElementById('state-info');
      let stateAnim = null;

      // Re-apply the colour accessors so three-forcegraph recomputes node/link (and
      // hence particle) colours from the current colorMode + curAct.
      function refreshColors() {{
        Graph.nodeColor(Graph.nodeColor()).linkColor(Graph.linkColor());
      }}

      // Dynamic legend: fill each network's activity bar, fade inactive rows, and
      // make highly-active (>=0.7) networks pulse — the live "which system is firing"
      // indicator that gives the particle flow its meaning.
      function updateNetworkLegend() {{
        NETWORK_ORDER.forEach(net => {{
          const row = document.querySelector(`.netrow[data-net="${{net}}"]`);
          if (!row) return;
          const act = curAct[net] !== undefined ? curAct[net] : 0;
          const bar = row.querySelector('.netbar > i');
          if (bar) bar.style.width = (act * 100).toFixed(0) + '%';
          row.style.opacity = (0.35 + 0.65 * act).toFixed(3);
          row.classList.toggle('hot', act >= 0.7);
        }});
      }}

      // Switch anatomical-region vs functional-network colouring of the graph.
      function setColorMode(mode) {{
        colorMode = mode;
        document.querySelectorAll('.cmbtn').forEach(b =>
          b.classList.toggle('active', b.dataset.mode === mode));
        refreshColors();
      }}
      window.setColorMode = setColorMode;

      // Apply a brain state: retarget every edge's particle speed and each network's
      // activity, then tween both (easeInOutQuad, 600 ms) so speed, node/edge colour
      // (in network mode) and the legend all transition together, fluid and seamless.
      function applyBrainState(stateName) {{
        const st = BRAIN_STATES[stateName];
        if (!st) return;
        const links = Graph.graphData().links;
        links.forEach(l => {{
          l._speedFrom = (l._speed !== undefined) ? l._speed : edgeConceptualSpeed(l, st);
          l._speedTo   = edgeConceptualSpeed(l, st);
        }});
        const prevAct = {{}};
        NETWORK_ORDER.forEach(k => {{ prevAct[k] = (curAct[k] !== undefined) ? curAct[k] : st[k]; }});
        if (stateInfo) {{
          stateInfo.innerHTML =
            `<div class="state-hz">${{st.Hz}}</div>` +
            `<div class="state-desc">${{st.Description}}</div>`;
        }}
        if (stateSelect && stateSelect.value !== stateName) stateSelect.value = stateName;

        if (stateAnim) cancelAnimationFrame(stateAnim);
        const dur = 600, t0 = performance.now();
        function step(now) {{
          const p = Math.min(1, (now - t0) / dur);
          const e = p < 0.5 ? 2 * p * p : 1 - Math.pow(-2 * p + 2, 2) / 2;
          links.forEach(l => {{
            l._speed = l._speedFrom + (l._speedTo - l._speedFrom) * e;
          }});
          Graph.linkDirectionalParticleSpeed(l => (l._speed || AMBIENT_SPEED) * SPEED_SCALE);
          NETWORK_ORDER.forEach(k => {{ curAct[k] = prevAct[k] + (st[k] - prevAct[k]) * e; }});
          updateNetworkLegend();
          if (colorMode === 'network') refreshColors();
          if (p < 1) stateAnim = requestAnimationFrame(step);
        }}
        stateAnim = requestAnimationFrame(step);
      }}
      window.applyBrainState = applyBrainState;

      // Populate the dropdown from BRAIN_STATES and start in a neutral waking state.
      (function initBrainStates() {{
        classifyEdges();
        Object.keys(BRAIN_STATES).forEach(name => {{
          const opt = document.createElement('option');
          opt.value = name;
          opt.textContent = name.replace(/_/g, ' ');
          stateSelect.appendChild(opt);
        }});
        const DEFAULT_STATE = 'Normal_Awake';
        stateSelect.value = DEFAULT_STATE;
        stateSelect.addEventListener('change', e => applyBrainState(e.target.value));
        applyBrainState(DEFAULT_STATE);
      }})();

      // ── Focus + Context highlighting ──────────────────────────────────────────
      // The colour accessors above read highlightActive / highlightNodes / highlightLinks.
      // After mutating those sets we call refreshHighlight(), which re-assigns each
      // accessor to force three-forcegraph to recompute colours + material opacity for
      // every element (the canonical refresh idiom). This is purely a colour repaint —
      // node positions and the camera are untouched, so the focus persists through any
      // rotate / zoom / pan until it is explicitly cleared.
      function linkEndId(e) {{ return (e && e.id !== undefined) ? e.id : e; }}

      function refreshHighlight() {{
        Graph.nodeColor(Graph.nodeColor())
             .linkColor(Graph.linkColor())
             .linkDirectionalParticles(Graph.linkDirectionalParticles());
      }}

      // Highlight one node by id: the node itself, its immediate neighbours, and the
      // links directly connecting them stay fully visible; all else dims to 0.1.
      // Re-callable — the sets are rebuilt from scratch, so a new selection cleanly
      // replaces any previous focus.
      // Remove the 'active' marker from both overlay pickers (the functional-system
      // button strip and the functional-network legend rows) so at most one
      // selection is ever shown as active.
      function clearOverlaySelection() {{
        document.querySelectorAll('.sysbtn.active, .netrow.active')
                .forEach(el => el.classList.remove('active'));
      }}

      function highlightNode(nodeId) {{
        clearOverlaySelection();
        highlightNodes.clear();
        highlightLinks.clear();
        highlightNodes.add(nodeId);
        Graph.graphData().links.forEach(l => {{
          const s = linkEndId(l.source), t = linkEndId(l.target);
          if (s === nodeId || t === nodeId) {{
            highlightNodes.add(s);
            highlightNodes.add(t);
            highlightLinks.add(l);
          }}
        }});
        highlightActive = true;
        refreshHighlight();
      }}

      // Highlight a whole functional system by name. Every member node stays at
      // full opacity while all others dim to 0.1; only the edges *internal* to the
      // system (both endpoints are members) are kept lit, so the selection isolates
      // that functional circuit and makes its information flow easy to trace.
      // Re-callable: the sets are rebuilt from scratch, replacing any prior focus.
      function highlightSystem(systemName) {{
        const ids = systemNodes[systemName];
        if (!ids || !ids.length) return;
        const idSet = new Set(ids);
        highlightNodes.clear();
        highlightLinks.clear();
        ids.forEach(id => highlightNodes.add(id));
        Graph.graphData().links.forEach(l => {{
          const s = linkEndId(l.source), t = linkEndId(l.target);
          if (idSet.has(s) && idSet.has(t)) highlightLinks.add(l);
        }});
        highlightActive = true;
        refreshHighlight();
        // Reflect the active system in the button strip (and clear any network row).
        clearOverlaySelection();
        document.querySelectorAll('.sysbtn').forEach(b =>
          b.classList.toggle('active', b.dataset.sys === systemName));
        // Educational overlay: system name as an <h2>, its clinical description
        // (12px / #aaa), then the isolation hint and the member-node list.
        const desc = systemDescriptions[systemName] || '';
        det.innerHTML =
          `<h2>${{systemName}}</h2>` +
          (desc ? `<div class="sys-desc">${{desc}}</div>` : '') +
          `<span class="nd">${{ids.length}} nodes isolated — faded elements lie ` +
          `outside this functional circuit. Click empty space or "Show all" to reset.</span>` +
          `<div class="sys-nodes">${{ids.join(', ')}}</div>`;
      }}

      // Highlight a whole functional network by abbreviation. Mirrors highlightSystem:
      // every member node stays lit, only edges internal to the network are kept, and
      // the side panel reveals the network's full name and clinical description. The
      // clicked legend row is marked active. Re-callable, replacing any prior focus.
      function highlightNetwork(netAbbr) {{
        const ids = networkNodes[netAbbr];
        if (!ids || !ids.length) return;
        const idSet = new Set(ids);
        highlightNodes.clear();
        highlightLinks.clear();
        ids.forEach(id => highlightNodes.add(id));
        Graph.graphData().links.forEach(l => {{
          const s = linkEndId(l.source), t = linkEndId(l.target);
          if (idSet.has(s) && idSet.has(t)) highlightLinks.add(l);
        }});
        highlightActive = true;
        refreshHighlight();
        // Reflect the active network in the legend (and clear any system button).
        clearOverlaySelection();
        document.querySelectorAll('.netrow').forEach(r =>
          r.classList.toggle('active', r.dataset.net === netAbbr));
        // Educational overlay: full network name as an <h2>, its clinical description,
        // then the isolation hint and the member-node list.
        const fullName = NETWORK_NAMES[netAbbr] || netAbbr;
        const desc = networkDescriptions[netAbbr] || '';
        det.innerHTML =
          `<h2>${{fullName}} <span style="color:#8a8ad0;font-size:13px">(${{netAbbr}})</span></h2>` +
          (desc ? `<div class="sys-desc">${{desc}}</div>` : '') +
          `<span class="nd">${{ids.length}} nodes isolated — faded elements lie ` +
          `outside this functional network. Click empty space or "Show all" to reset.</span>` +
          `<div class="sys-nodes">${{ids.join(', ')}}</div>`;
      }}
      window.highlightNetwork = highlightNetwork;

      // Clear focus: empty the sets and repaint everything back to full visibility.
      function clearHighlight() {{
        clearOverlaySelection();
        if (!highlightActive) return;
        highlightActive = false;
        highlightNodes.clear();
        highlightLinks.clear();
        refreshHighlight();
      }}

      function showNodeDetail(n) {{
        let h = `<b style="color:#fff">${{n.name}}</b><br>`;
        h += `Region: <span style="color:${{n.color}}">${{n.region}}</span><br>`;
        h += `System: ${{n.group}}`;
        if (n.description) h += `<span class="nd">${{n.description}}</span>`;
        det.innerHTML = h;
      }}

      // ── Camera framing ────────────────────────────────────────────────────────
      // PERFECT_CAM is the "perfect" default view that frames the whole atlas
      // (looking down the +z axis at the graph's centre). It is computed once from
      // the node bounding box so it stays correct regardless of the coordinate
      // scale. The Reset View button restores exactly this pose.
      let PERFECT_CAM = null;   // {{ pos:{{x,y,z}}, center:{{x,y,z}}, dist }}

      function computePerfectCamera() {{
        const nodes = Graph.graphData().nodes;
        if (!nodes.length) return null;
        let minX=Infinity,maxX=-Infinity,minY=Infinity,maxY=-Infinity,minZ=Infinity,maxZ=-Infinity;
        nodes.forEach(n => {{
          minX=Math.min(minX,n.x); maxX=Math.max(maxX,n.x);
          minY=Math.min(minY,n.y); maxY=Math.max(maxY,n.y);
          minZ=Math.min(minZ,n.z); maxZ=Math.max(maxZ,n.z);
        }});
        const center = {{ x:(minX+maxX)/2, y:(minY+maxY)/2, z:(minZ+maxZ)/2 }};
        const radius = Math.max(maxX-minX, maxY-minY, maxZ-minZ);
        const dist   = radius * 1.6;                       // frame the full atlas
        return {{ pos: {{ x:center.x, y:center.y, z:center.z + dist }}, center, dist }};
      }}

      // Restore the camera to the original 'perfect' coordinate view (the pose
      // before the initial 25% / 10% adjustments below).
      function resetView() {{
        if (!PERFECT_CAM) PERFECT_CAM = computePerfectCamera();
        if (!PERFECT_CAM) return;
        Graph.cameraPosition(PERFECT_CAM.pos, PERFECT_CAM.center, 1000);
      }}
      window.resetView = resetView;

      // הגדרת מגבלות המצלמה כדי למנוע התהפכות בציר ה-X
      setTimeout(() => {{
        const controls = Graph.controls();
        if (controls) {{
            controls.minPolarAngle = 0;
            controls.maxPolarAngle = Math.PI;
            controls.enableDamping = true;
            controls.dampingFactor = 0.1;
        }}

        // Initial camera: start from the perfect framing, then pull 25% further
        // out (distance ×1.25) and lower the camera 10% on the Y-axis so the atlas
        // is viewed slightly from above. Reset View returns to PERFECT_CAM.
        PERFECT_CAM = computePerfectCamera();
        if (PERFECT_CAM) {{
          const c = PERFECT_CAM.center, d = PERFECT_CAM.dist;
          Graph.cameraPosition(
            {{ x: c.x, y: c.y - d * 0.10, z: c.z + d * 1.25 }},
            c,
            0
          );
        }}
      }}, 200);

      // ── Search bar ────────────────────────────────────────────────────────────
      // DEBUG 1 — fires at page load; check browser console immediately on open
      console.log('Search Index:', searchableNodes);

      const searchInput    = document.getElementById('search-input');
      const searchDropdown = document.getElementById('search-dropdown');

      // Bail out loudly if the DOM elements are missing (would cause silent failure)
      if (!searchInput || !searchDropdown) {{
        console.error('[Search] DOM elements not found — searchInput:', searchInput, 'searchDropdown:', searchDropdown);
      }}

      let activeIdx = -1;
      let filteredNodes = [];

      function focusNode(node) {{
        searchInput.value = node.name;
        searchDropdown.style.display = 'none';
        activeIdx = -1;
        const live = Graph.graphData().nodes.find(n => n.id === node.id);
        if (!live) return;
        const dist = 120;
        const mag = Math.hypot(live.x || 1, live.y || 1, live.z || 1);
        const ratio = 1 + dist / mag;
        Graph.cameraPosition(
          {{ x: live.x * ratio, y: live.y * ratio, z: live.z * ratio }},
          live,
          1000
        );
        showNodeDetail(live);
        // Search selection drives the same persistent Focus + Context highlight as a
        // manual node click; this also replaces any highlight from a prior selection.
        highlightNode(live.id);
      }}

      function renderDropdown() {{
        searchDropdown.innerHTML = '';
        filteredNodes.forEach((n, i) => {{
          const div = document.createElement('div');
          div.className = 'si';
          div.innerHTML = n.name + (n.name !== n.id
            ? `<span class="si-id">${{n.id}}</span>` : '');
          div.addEventListener('mousedown', e => {{ e.preventDefault(); focusNode(n); }});
          searchDropdown.appendChild(div);
        }});
      }}

      searchInput.addEventListener('input', (e) => {{
        // DEBUG 2 — fires on every keystroke
        console.log('Input detected:', e.target.value);
        const q = e.target.value.trim().toLowerCase();
        activeIdx = -1;
        if (!q) {{ searchDropdown.style.display = 'none'; return; }}
        console.log('[Search] q=', q, '| pool:', searchableNodes.length, '| sample:', searchableNodes[0]);
        filteredNodes = searchableNodes.filter(n =>
          (n.id  || '').toLowerCase().includes(q) ||
          (n.name || '').toLowerCase().includes(q)
        ).slice(0, 14);
        console.log('[Search] hits:', filteredNodes.length);
        if (!filteredNodes.length) {{ searchDropdown.style.display = 'none'; return; }}
        renderDropdown();
        searchDropdown.style.display = 'block';
      }});

      searchInput.addEventListener('keydown', e => {{
        const items = searchDropdown.querySelectorAll('.si');
        if (e.key === 'ArrowDown') {{
          e.preventDefault();
          activeIdx = Math.min(activeIdx + 1, items.length - 1);
          items.forEach((el, i) => el.classList.toggle('active', i === activeIdx));
        }} else if (e.key === 'ArrowUp') {{
          e.preventDefault();
          activeIdx = Math.max(activeIdx - 1, 0);
          items.forEach((el, i) => el.classList.toggle('active', i === activeIdx));
        }} else if (e.key === 'Enter') {{
          const target = activeIdx >= 0 ? filteredNodes[activeIdx] : filteredNodes[0];
          if (target) focusNode(target);
        }} else if (e.key === 'Escape') {{
          searchDropdown.style.display = 'none';
          searchInput.blur();
        }}
      }});

      searchInput.addEventListener('blur', () => {{
        setTimeout(() => {{ searchDropdown.style.display = 'none'; }}, 150);
      }});
      
      window.addEventListener('resize', () => {{
          if (window.Graph) {{
            window.Graph.width(window.innerWidth).height(window.innerHeight);
          }}
      }});
  </script>
</body>
</html>"""

        with open(filename, "w", encoding="utf-8") as f:
            f.write(html)
        print(f"[+] 3D Atlas '{filename}' written ({nn} nodes, {ne} edges).")
        
    # ── Build methods — Part 2: Visual & Auditory pathways ───────────────────

    def build_visual_pathway_bilateral(self):
        """
        Bilateral retino-geniculo-striate pathway with correct nasal/temporal
        chiasmatic routing, plus non-image-forming projections.

        Anatomy:
          Temporal retinal fibers stay ipsilateral (Retina_L → LGB_L).
          Nasal retinal fibers cross at Optic_Chiasma (midline) and project to
          the contralateral LGB (_to_m + _from_m pattern).
          Each LGB projects ipsilaterally to V1 via the optic radiations.
        """
        S = "Visual"
        self.add_node_smart("Retina",    S, "Peripheral",   (80, 590,  310))
        self.add_node_smart("LGB",       S, "Diencephalon", (30, 700, -130))
        self.add_node_smart("V1",        S, "Cortex",       (30, 1200, -380))
        self.add_node_smart("SC",        S, "Brainstem",    (12, 540, -110))
        self.add_node_smart("Pretectal", S, "Brainstem",    (12, 555, -100))
        self.add_node_smart("EW",        S, "Brainstem",    (10, 540,  -70))
        self.add_node_smart("Ciliary_G", S, "Peripheral",   (52, 560,  305))
        self.add_node_smart("SCN",       S, "Diencephalon", (10, 680,  210))
        self.add_node_smart("Optic_Chiasma", S, "Diencephalon",
                            (0, 630, 280), is_bilateral=False)

        # Temporal fibers — ipsilateral, never cross
        self._bi("Retina", "LGB",
                 "Optic Nerve — Temporal Fibers (ipsilateral)",
                 sign=+1, nt="Glutamate")

        # Nasal fibers — converge on chiasma, then fan out to contralateral LGB
        self._to_m("Retina", "Optic_Chiasma",
                   "Optic Nerve — Nasal Fibers",
                   sign=+1, nt="Glutamate")
        self._from_m("Optic_Chiasma", "LGB",
                     "Optic Tract — Crossed Nasal Fibers",
                     sign=+1, nt="Glutamate")

        # Geniculo-striate (optic radiations) — strictly ipsilateral
        self._bi("LGB", "V1", "Optic Radiations", sign=+1, nt="Glutamate")

        # Retinohypothalamic tract (circadian entrainment)
        self._bi("Retina", "SCN",
                 "Retinohypothalamic Tract", sign=+1, nt="Glutamate")

        # Retinotectal tract (reflexive saccades)
        self._bi("Retina", "SC",
                 "Retinotectal Tract", sign=+1, nt="Glutamate")

        # Pupillary light reflex: Retina → Pretectal → EW → Ciliary_G
        # Direct (ipsilateral): Pretectal → EW same side.
        # Consensual (bilateral): Pretectal → Posterior_Commissure (midline) → both EW nuclei,
        # modelling the crossed projection that drives the contralateral pupil.
        self.add_node_smart("Posterior_Commissure", S, "Brainstem",
                            (0, 550, -95), is_bilateral=False)

        self._bi("Retina",    "Pretectal",
                 "Retinopretectal Tract", sign=+1, nt="Glutamate")
        self._bi("Pretectal", "EW",
                 "Pretectooculomotor Fibers (direct)")
        self._to_m("Pretectal", "Posterior_Commissure",
                   "Pretectal Commissural Fibers (consensual)")
        self._from_m("Posterior_Commissure", "EW",
                     "Posterior Commissure — Bilateral EW Drive")
        self._bi("EW", "Ciliary_G",
                 "CN III Parasympathetic Drive", sign=+1, nt="ACh")
        # Ciliary ganglion → intrinsic eye muscles (pupillary sphincter / ciliary
        # muscle): postganglionic parasympathetic efferent completing the reflex.
        self._bi("Ciliary_G", "Eye_Muscles",
                 "Postganglionic Parasympathetic — Pupillary/Ciliary Efferent",
                 sign=+1, nt="ACh")

    def build_auditory_pipeline(self):
        """
        Bilateral ascending auditory pathway from cochlea to cortex.

        Key crossing point: cochlear nuclei project to BOTH superior olivary
        complexes via the trapezoid body (most fibers cross, some stay ipsilateral),
        giving each SOC — and every station above — bilateral input.
        From the SOC upward, connections are predominantly ipsilateral.
        """
        S = "Auditory & Language"
        self.add_node_smart("Cochlear_Nerve",          S, "Peripheral",   (72, 390, -35))
        self.add_node_smart("Spiral_Ganglion",         S, "Peripheral",   (60, 392, -50))
        self.add_node_smart("Dorsal_Cochlear_Nucleus", S, "Brainstem",    (55, 405, -70))
        self.add_node_smart("Ventral_Cochlear_Nucleus",S, "Brainstem",    (50, 395, -60))
        self.add_node_smart("Trapezoid_N",             S, "Brainstem",    (32, 390, -55))
        self.add_node_smart("SOC",             S, "Brainstem",    (32, 380, -45))
        self.add_node_smart("Nucleus_of_Lateral_Lemniscus", S, "Brainstem", (22, 445, -70))
        self.add_node_smart("IC",              S, "Brainstem",    (12, 510, -90))
        self.add_node_smart("MGB",             S, "Diencephalon", (28, 710, -80))
        self.add_node_smart("Aud_Cortex",      S, "Cortex",       (80, 1150, -30))
        self.add_node_smart("Wernicke",        S, "Cortex",       (80, 1180, -80))
        self.add_node_smart("Broca",           S, "Cortex",       (70, 1380, 220))

        # First-order neurons: cochlear nerve relays through the spiral ganglion,
        # which then bifurcates into DCN and VCN — strictly ipsilateral
        self._bi("Cochlear_Nerve", "Spiral_Ganglion",
                 "Cochlear Nerve — to Spiral Ganglion", sign=+1, nt="Glutamate")
        self._bi("Spiral_Ganglion", "Dorsal_Cochlear_Nucleus",
                 "Afferent Acoustic Fibers — to DCN", sign=+1, nt="Glutamate")
        self._bi("Spiral_Ganglion", "Ventral_Cochlear_Nucleus",
                 "Afferent Acoustic Fibers — to VCN", sign=+1, nt="Glutamate")

        # DCN → Trapezoid Body — predominantly crossed (dorsal acoustic stria)
        self._cross("Dorsal_Cochlear_Nucleus", "Trapezoid_N",
                    "Trapezoid Body — DCN Crossed (dorsal acoustic stria)",
                    sign=+1, nt="Glutamate")

        # VCN → Trapezoid Body — both crossed (dominant) and ipsilateral for ILD computation
        self._cross("Ventral_Cochlear_Nucleus", "Trapezoid_N",
                    "Trapezoid Body — VCN Crossed (dominant)",
                    sign=+1, nt="Glutamate")
        self._bi("Ventral_Cochlear_Nucleus", "Trapezoid_N",
                 "Trapezoid Body — VCN Ipsilateral",
                 sign=+1, nt="Glutamate")

        # Trapezoid → SOC — each SOC now holds bilateral cochlear input
        self._bi("Trapezoid_N", "SOC",
                 "Binaural Integration Drive", sign=+1, nt="Glutamate")

        # SOC → NLL → IC via the lateral lemniscus. The Nucleus of the Lateral
        # Lemniscus (NLL) is an obligatory pontine relay embedded in the tract:
        # ipsilateral main ascent, with crossing lemniscal fibers to the
        # contralateral IC.
        self._bi("SOC", "Nucleus_of_Lateral_Lemniscus",
                 "Lateral Lemniscus — SOC to NLL", sign=+1, nt="Glutamate")
        self._bi("Nucleus_of_Lateral_Lemniscus", "IC",
                 "Lateral Lemniscus — NLL to IC (ipsilateral)", sign=+1, nt="Glutamate")
        self._cross("Nucleus_of_Lateral_Lemniscus", "IC",
                    "Commissure of Inferior Colliculus (crossed lemniscal fibers)",
                    sign=+1, nt="Glutamate")

        # IC → MGB → Aud_Cortex — all ipsilateral from here
        self._bi("IC",        "MGB",       "Brachium of Inferior Colliculus",
                 sign=+1, nt="Glutamate")
        self._bi("MGB",       "Aud_Cortex", "Acoustic Radiation",
                 sign=+1, nt="Glutamate")

        # Language processing chain (left-dominant in vivo; modelled bilaterally)
        self._bi("Aud_Cortex", "Wernicke", "Short Association Fibers")
        self._bi("Wernicke",   "Broca",    "Arcuate Fasciculus")
        # Broca → M1: motor planning for speech articulation drives the primary
        # motor cortex (frontal aslant / corticocortical projection).
        self._bi("Broca",      "M1",
                 "Speech Motor Planning",                      sign=+1, nt="Glutamate")

    def build_motor_pipeline(self):
        """
        Descending motor pathway: M1 → corticospinal tract → Pyramidal Decussation → Ant_Horn.

        Anatomy:
          The corticospinal tract descends ipsilaterally through the internal capsule,
          cerebral peduncle, and medullary pyramid before decussating.
          _to_m marks the bilateral pyramids converging on the midline Pyramidal_Decussation
          landmark node; _cross then routes each pyramid to the *contralateral* anterior horn
          (the actual crossed projection of the lateral CST).
          Red_Nucleus is included as a representative brainstem motor nucleus receiving
          corticorubral input and projecting rubrospinally.
        """
        S = "Motor"

        self.add_node_smart("M1",                    S, "Cortex",       (50, 1350,  220))
        self.add_node_smart("Internal_Capsule",      S, "Diencephalon", (35,  890,  100))
        self.add_node_smart("Cerebral_Peduncle",     S, "Brainstem",    (25,  570,  -30))
        self.add_node_smart("Red_Nucleus",           S, "Brainstem",    (12,  555,  -90))
        self.add_node_smart("Medullary_Pyramid",     S, "Brainstem",    (15,  290,  -25))
        self.add_node_smart("Pyramidal_Decussation", S, "Brainstem",    ( 0,  250,  -20),
                            is_bilateral=False)
        self.add_node_smart("Ant_Horn",              S, "Spinal_Cord",  (15,  100,  -20))
        self.add_node_smart("Target_Muscles",        S, "Peripheral",   ( 0,    0,    0),
                            is_bilateral=False)

        # Ipsilateral descent through the neuraxis
        self._bi("M1",                "Internal_Capsule",
                 "Corticospinal Tract — Corona Radiata",          sign=+1, nt="Glutamate")
        self._bi("Internal_Capsule",  "Cerebral_Peduncle",
                 "Corticospinal Tract — Posterior Limb IC",       sign=+1, nt="Glutamate")
        self._bi("Cerebral_Peduncle", "Medullary_Pyramid",
                 "Corticospinal Tract — Basis Pontis to Pyramid", sign=+1, nt="Glutamate")

        # Corticorubral projection → Red Nucleus (brainstem motor nucleus) → rubrospinal
        self._bi("M1",          "Red_Nucleus", "Corticorubral Tract", sign=+1, nt="Glutamate")
        self._bi("Red_Nucleus", "Ant_Horn",    "Rubrospinal Tract",   sign=+1, nt="Glutamate")

        # Pyramidal Decussation — midline landmark: bilateral pyramids converge here
        self._to_m("Medullary_Pyramid", "Pyramidal_Decussation",
                   "Corticospinal Tract — Pre-Decussation Convergence", sign=+1, nt="Glutamate")

        # Corticospinal split at the caudal medulla:
        #   ~80% decussate → contralateral Lateral Corticospinal Tract (L Pyramid → R Ant_Horn).
        #   ~20% descend uncrossed → ipsilateral Anterior Corticospinal Tract (crosses later
        #        at the segmental level; modelled here as the direct L→L / R→R descent).
        self._cross("Medullary_Pyramid", "Ant_Horn",
                    "Pyramidal Decussation — Lateral CST (crossed, ~80%)",
                    sign=+1, nt="Glutamate")
        self._bi("Medullary_Pyramid", "Ant_Horn",
                 "Anterior Corticospinal Tract — Uncrossed (~20%)",
                 sign=+1, nt="Glutamate")

        # Encode the 80/20 fiber split as machine-readable edge weights.
        for _u, _v in (("Medullary_Pyramid_L", "Ant_Horn_R"),
                       ("Medullary_Pyramid_R", "Ant_Horn_L")):
            self.G.edges[_u, _v]["weight"] = 0.8          # lateral (crossed) tract
        for _u, _v in (("Medullary_Pyramid_L", "Ant_Horn_L"),
                       ("Medullary_Pyramid_R", "Ant_Horn_R")):
            self.G.edges[_u, _v]["weight"] = 0.2          # anterior (uncrossed) tract

        # Corticospinal output from the midline decussation landmark to the
        # anterior horn (broadcast to both sides). The 80/20 crossed/uncrossed
        # split above carries the fiber-level detail; this edge gives the
        # Pyramidal_Decussation node its downstream continuation so it is not a
        # ghost sink.
        self._from_m("Pyramidal_Decussation", "Ant_Horn",
                     "Corticospinal Output", sign=+1, nt="Glutamate")

        # Alpha motor neuron → effector pool
        self._to_m("Ant_Horn", "Target_Muscles",
                   "Lower Motor Neuron — Alpha Efferent", sign=+1, nt="ACh")

    def build_somatosensory_pipeline(self):
        """
        DCML pathway: DRG → Dorsal Column → DC Nuclei → Medial Lemniscal Decussation → VPL → S1.

        Anatomy:
          First-order neurons ascend ipsilaterally in the dorsal columns and synapse in
          the nucleus gracilis / cuneatus (DC_Nuclei) at the caudal medulla.
          Second-order axons (internal arcuate fibers) cross at the Medial_Lemniscal_Decussation
          midline node (_to_m to converge, _from_m to disperse as the contralateral medial
          lemniscus) and ascend to VPL thalamus.
          Third-order neurons project ipsilaterally (post-crossing) to S1.
        """
        S = "Somatosensory"

        self.add_node_smart("DRG",                          S, "Peripheral",   (50,   80,   10))
        self.add_node_smart("Dorsal_Column",                S, "Spinal_Cord",  (15,  130,  -15))
        self.add_node_smart("DC_Nuclei",                    S, "Brainstem",    (18,  320,  -40))
        self.add_node_smart("Medial_Lemniscal_Decussation", S, "Brainstem",    ( 0,  330,  -35),
                            is_bilateral=False)
        self.add_node_smart("VPL",                          S, "Diencephalon", (25,  760,  -45))
        self.add_node_smart("S1",                           S, "Cortex",       (40, 1380,  150))

        # First-order neuron: ipsilateral ascent in the dorsal columns
        self._bi("DRG",           "Dorsal_Column",
                 "Primary Afferent — Dorsal Root",          sign=+1, nt="Glutamate")
        self._bi("Dorsal_Column", "DC_Nuclei",
                 "DCML — Ipsilateral Dorsal Column Ascent", sign=+1, nt="Glutamate")

        # Second-order neuron: internal arcuate fibers decussate at the medial lemniscal decussation
        self._to_m("DC_Nuclei", "Medial_Lemniscal_Decussation",
                   "Internal Arcuate Fibers — Entering Decussation", sign=+1, nt="Glutamate")
        self._from_m("Medial_Lemniscal_Decussation", "VPL",
                     "Medial Lemniscus — Post-Decussation Ascent",   sign=+1, nt="Glutamate")

        # Third-order neuron: thalamocortical radiation (ipsilateral after crossing)
        self._bi("VPL", "S1",
                 "Thalamocortical Radiation — Somatosensory", sign=+1, nt="Glutamate")


    def build_limbic_system(self):
        """
        Limbic system: Papez circuit, amygdala fear circuit, and key hypothalamic nuclei.

        Papez circuit: Hippocampus → Fornix → Mammillary_Bodies → Thal_Ant
                       → Cingulate → Entorhinal_Ctx → Hippocampus.
        Amygdala drives hypothalamic arousal/fear and receives PFC top-down control.
        Nucleus Accumbens (ventral striatum) bridges limbic motivation and basal ganglia.
        """
        S = "Limbic"

        # ── Archicortical / limbic cortex ─────────────────────────────────────
        self.add_node_smart("Hippocampus",    S, "Limbic",       (40,  950,  80))
        self.add_node_smart("Amygdala",       S, "Limbic",       (45, 1000, 200))
        self.add_node_smart("Entorhinal_Ctx", S, "Limbic",       (38,  900, 100))
        self.add_node_smart("Cingulate",      S, "Cortex",       (25, 1300, 100))
        self.add_node_smart("Nuc_Accumbens",  S, "Limbic",       (22,  870, 250))

        # ── Diencephalic relay and hypothalamic nuclei ────────────────────────
        self.add_node_smart("Mammillary_Bodies", S, "Diencephalon",
                            (0, 750, 210), is_bilateral=False)
        self.add_node_smart("Thal_Ant",      S, "Diencephalon", (15, 790, 120))
        self.add_node_smart("PVN",           S, "Diencephalon", (12, 730, 190))
        self.add_node_smart("LHA",           S, "Diencephalon", (18, 720, 170))
        self.add_node_smart("VMN",           S, "Diencephalon", (14, 715, 150))

        # ── Papez circuit ─────────────────────────────────────────────────────
        self._to_m("Hippocampus",    "Mammillary_Bodies",
                   "Fornix",                           sign=+1, nt="Glutamate")
        self._from_m("Mammillary_Bodies", "Thal_Ant",
                     "Mammillothalamic Tract",         sign=+1, nt="Glutamate")
        self._bi("Thal_Ant",   "Cingulate",
                 "Thalamocortical Fibers",             sign=+1, nt="Glutamate")
        self._bi("Cingulate",  "Hippocampus",
                 "Cingulum",                           sign=+1, nt="Glutamate")
        self._bi("Entorhinal_Ctx", "Hippocampus",
                 "Perforant Path",                     sign=+1, nt="Glutamate")
        self._bi("Hippocampus",    "Entorhinal_Ctx",
                 "Hippocampal Efferents",              sign=+1, nt="Glutamate")

        # ── Amygdala circuits ─────────────────────────────────────────────────
        self._bi("Amygdala",    "LHA",
                 "Limbic-Hypothalamic Fear/Hunger Drive", sign=+1, nt="Glutamate")
        self._bi("Hippocampus", "VMN",
                 "Fornix-Hypothalamic Satiety Pathway",   sign=+1, nt="Glutamate")

        # ── SCN (bilateral, defined in visual pathway) → PVN ─────────────────
        self._bi("SCN", "PVN",
                 "Circadian-Hypothalamic Drive",       sign=0, nt="GABA")

        # ── Ventral striatum ──────────────────────────────────────────────────
        self._bi("Amygdala",    "Nuc_Accumbens",
                 "Amygdalo-Striatal Projection",       sign=+1, nt="Glutamate")
        self._bi("Hippocampus", "Nuc_Accumbens",
                 "Hippocampo-Striatal Projection",     sign=+1, nt="Glutamate")

    def build_higher_cortical_areas(self):
        """
        Prefrontal, parietal, and temporal association cortex with thalamic relays.

        Dorsal stream  : V1 → Parietal_Assoc  (where/how pathway).
        Ventral stream : V1 → Temporal_Assoc  (what pathway).
        PFC integrates both streams and from Thal_MD; sends motor planning to M1.
        OFC receives olfactory and MD-thalamic input for reward evaluation.

        Depends on: build_visual_pathway_bilateral, build_auditory_pipeline,
                    build_motor_pipeline, build_somatosensory_pipeline,
                    build_limbic_system (Amygdala, Entorhinal_Ctx).
        """
        S = "Higher Cortical"

        self.add_node_smart("PFC",            S, "Cortex",       (50, 1390, 300))
        self.add_node_smart("Parietal_Assoc", S, "Cortex",       (42, 1310, -80))
        self.add_node_smart("Temporal_Assoc", S, "Cortex",       (68, 1200,  60))
        self.add_node_smart("OFC",            S, "Cortex",       (45, 1370, 330))
        self.add_node_smart("Thal_MD",        S, "Diencephalon", (22,  775, 115))

        # ── Dorsal and ventral visual streams ──────────────────────────────────
        self._bi("V1", "Temporal_Assoc",
                 "Ventral Visual Stream (What)",       sign=+1, nt="Glutamate")
        self._bi("V1", "Parietal_Assoc",
                 "Dorsal Visual Stream (Where)",       sign=+1, nt="Glutamate")

        # ── Auditory and somatosensory association ─────────────────────────────
        self._bi("Aud_Cortex", "Temporal_Assoc",
                 "Auditory Association Pathways",      sign=+1, nt="Glutamate")
        self._bi("S1",         "Temporal_Assoc",
                 "Somatosensory Association Pathways", sign=+1, nt="Glutamate")

        # ── Polymodal convergence onto PFC ─────────────────────────────────────
        self._bi("Temporal_Assoc", "PFC",
                 "Polymodal Sensory Integration",      sign=+1, nt="Glutamate")
        self._bi("Parietal_Assoc", "PFC",
                 "Spatial Attention Integration",      sign=+1, nt="Glutamate")

        # ── Hippocampal gateway via entorhinal cortex ──────────────────────────
        self._bi("Temporal_Assoc", "Entorhinal_Ctx",
                 "Entorhinal Cortex Gateway",          sign=+1, nt="Glutamate")

        # ── Thalamo-prefrontal drive and Layer-VI feedback ─────────────────────
        self._bi("Thal_MD", "PFC",
                 "Thalamocortical MD Drive",                  sign=+1, nt="Glutamate")
        self._bi("PFC",     "Thal_MD",
                 "Corticothalamic MD Feedback (Layer VI)",     sign=+1, nt="Glutamate")
        self._bi("Thal_MD", "OFC",
                 "MD Thalamocortical OFC Projection",         sign=+1, nt="Glutamate")

        # ── PFC top-down projections ───────────────────────────────────────────
        self._bi("PFC", "Amygdala",
                 "Uncinate Fasciculus",                        sign=+1, nt="Glutamate")
        self._bi("PFC", "M1",
                 "Motor Planning Signals",                     sign=+1, nt="Glutamate")
        self._bi("PFC", "OFC",
                 "Medial-Orbital PFC Connection",              sign=+1, nt="Glutamate")
        # OFC → Amygdala: orbitofrontal valuation feeds affective/limbic
        # processing (uncinate fasciculus), reflecting its role in
        # affective decision-making.
        self._bi("OFC", "Amygdala",
                 "Orbitofrontal-Limbic Projection",            sign=+1, nt="Glutamate")

        # ── Cingulate integration ──────────────────────────────────────────────
        self._bi("Cingulate", "PFC",
                 "Cingulo-Prefrontal Executive Drive",         sign=+1, nt="Glutamate")

    def build_basal_ganglia(self):
        """
        Basal ganglia direct, indirect, and hyperdirect pathways.

        Direct pathway (movement facilitation, net disinhibitory):
          M1/PFC → Putamen/Caudate (+) → GPi (−) → Thal_VA (−) → M1 (+)
        Indirect pathway (movement suppression):
          Striatum (−) → GPe (−) → STN (−) → GPi (+) → Thal_VA (−)
        Hyperdirect pathway (fastest brake on movement):
          M1 (+) → STN (+) → GPi (−) → Thal_VA
        SNc: dopamine gates striatal D1 (direct) and D2 (indirect) receptors.
        SNr: second major BG output; gates saccades via SC.

        Depends on: build_motor_pipeline (M1, SC),
                    build_limbic_system (Nuc_Accumbens).
        """
        S = "Basal Ganglia"

        self.add_node_smart("Caudate",  S, "Diencephalon", (30,  850, 140))
        self.add_node_smart("Putamen",  S, "Diencephalon", (38,  840, 160))
        self.add_node_smart("GPi",      S, "Diencephalon", (28,  815, 135))
        self.add_node_smart("GPe",      S, "Diencephalon", (33,  820, 148))
        self.add_node_smart("STN",      S, "Diencephalon", (20,  760, 105))
        self.add_node_smart("SNc",      S, "Brainstem",    (18,  570, -55))
        self.add_node_smart("SNr",      S, "Brainstem",    (22,  565, -65))
        self.add_node_smart("Thal_VA",  S, "Diencephalon", (16,  785, 115))
        self.add_node_smart("Thal_VL",  S, "Diencephalon", (20,  780, 108))

        # ── Corticostriatal inputs ─────────────────────────────────────────────
        self._bi("M1",  "Putamen",
                 "Corticostriatal — Motor to Putamen",     sign=+1, nt="Glutamate")
        self._bi("M1",  "Caudate",
                 "Corticostriatal — Motor to Caudate",     sign=+1, nt="Glutamate")

        # ── Direct pathway ─────────────────────────────────────────────────────
        self._bi("Putamen", "GPi",
                 "Direct Pathway — GABA Inhibition",       sign=-1, nt="GABA")
        self._bi("Caudate",  "GPi",
                 "Caudate Direct Pathway — GABA",          sign=-1, nt="GABA")
        self._bi("GPi",     "Thal_VA",
                 "Disinhibitory GPi-Thalamic Output",      sign=-1, nt="GABA")
        self._bi("Thal_VA", "M1",
                 "Thalamocortical Excitation — VA to M1",  sign=+1, nt="Glutamate")

        # ── Indirect pathway ───────────────────────────────────────────────────
        self._bi("Putamen", "GPe",
                 "Indirect Pathway — Putamen to GPe",      sign=-1, nt="GABA")
        self._bi("Caudate",  "GPe",
                 "Indirect Pathway — Caudate to GPe",      sign=-1, nt="GABA")
        self._bi("GPe",     "STN",
                 "Pallido-Subthalamic Inhibition",         sign=-1, nt="GABA")
        self._bi("STN",     "GPi",
                 "Subthalamo-Pallidal Excitation",         sign=+1, nt="Glutamate")

        # ── Hyperdirect pathway ────────────────────────────────────────────────
        self._bi("M1",  "STN",
                 "Hyperdirect Corticosubthalamic Pathway", sign=+1, nt="Glutamate")

        # ── SNc dopaminergic nigrostriatal modulation ──────────────────────────
        self._bi("SNc", "Putamen",
                 "Dopaminergic Nigrostriatal — Putamen",   sign=0,  nt="Dopamine")
        self._bi("SNc", "Caudate",
                 "Dopaminergic Nigrostriatal — Caudate",   sign=0,  nt="Dopamine")
        self._bi("Putamen", "SNc",
                 "Striatonigral GABAergic Inhibition",     sign=-1, nt="GABA")
        self._bi("STN",     "SNc",
                 "Subthalamo-Nigral Excitation",           sign=+1, nt="Glutamate")

        # ── SNr outputs (second major BG output nucleus) ───────────────────────
        self._bi("Putamen", "SNr",
                 "Striato-Nigral Direct — GABA",           sign=-1, nt="GABA")
        self._bi("STN",     "SNr",
                 "Subthalamo-Nigral Excitation to SNr",    sign=+1, nt="Glutamate")
        self._bi("GPe",     "SNr",
                 "Pallido-Nigral GABAergic Collateral",    sign=-1, nt="GABA")
        self._bi("SNr",     "Thal_VA",
                 "Nigrothalamic Output",                   sign=-1, nt="GABA")
        self._bi("SNr",     "SC",
                 "SNr Saccadic Gating",                    sign=-1, nt="GABA")

        # ── Cerebellar-loop thalamic relay ─────────────────────────────────────
        # Dentate → Thal_VL input added when cerebellar system is built.
        self._bi("Thal_VL", "M1",
                 "Cerebellothalamic Thalamocortical Projection", sign=+1, nt="Glutamate")

        # ── Ventral striatum → GPi (limbic-motor interface) ────────────────────
        self._bi("Nuc_Accumbens", "GPi",
                 "Ventral Striatal Output",                sign=-1, nt="GABA")

    def build_cerebellar_system(self):
        """
        Cerebellar feedback loops: cortico-ponto-cerebellar and olivocerebellar pathways.

        Corticopontine fibers descend ipsilaterally from M1 and cross at the pons via
        the MCP to reach the contralateral cerebellar cortex (Motor zone).
        Purkinje cells of the lateral cerebellar cortex (neocerebellar loop) inhibit
        the Dentate nucleus; Dentate axons cross in the SCP decussation and excite the
        contralateral Thal_VL, closing the cerebello-thalamo-cortical motor loop.
        The Inferior Olive sends climbing-fiber error signals that cross to reach both
        motor and sensory cerebellar cortex.
        Spinocerebellar Purkinje cells of the intermediate / vermis zone inhibit the
        Interposed & Fastigial nuclei; these project via the SCP to the contralateral
        Red Nucleus (rubrocerebellospinal output).
        """
        S = "Feedback & Control"

        self.add_node_smart("Pontine_Nuclei",         S, "Brainstem", (20, 420,  -50))
        self.add_node_smart("Cerebellar_Ctx_Motor",   S, "Brainstem", (40, 400, -200))
        self.add_node_smart("Cerebellar_Ctx_Sensory", S, "Brainstem", (45, 380, -220))
        self.add_node_smart("Dentate",                S, "Brainstem", (25, 410, -180))
        self.add_node_smart("Interposed_Fastigial",   S, "Brainstem", (15, 410, -170))
        self.add_node_smart("Inf_Olive",              S, "Brainstem", (10, 310,  -40))

        # M1 → Pontine Nuclei (Corticopontine) — ipsilateral
        self._bi("M1", "Pontine_Nuclei",
                 "Corticopontine Tracts", sign=+1, nt="Glutamate")

        # Pontine Nuclei → Cerebellar Cortex Motor (MCP) — crosses to contralateral hemisphere
        self._cross("Pontine_Nuclei", "Cerebellar_Ctx_Motor",
                    "Middle Cerebellar Peduncle (Pontocerebellar)", sign=+1, nt="Glutamate")

        # Cerebellar Cortex Motor → Dentate — ipsilateral Purkinje inhibition (GABAergic)
        self._bi("Cerebellar_Ctx_Motor", "Dentate",
                 "Purkinje Inhibition", sign=-1, nt="GABA")

        # Dentate → Thal_VL (SCP) — crosses back to contralateral thalamus
        self._cross("Dentate", "Thal_VL",
                    "Cerebellothalamic Tract (SCP)", sign=+1, nt="Glutamate")

        # Inferior Olive → Cerebellar Cortex Motor & Sensory (Olivocerebellar) — crosses
        self._cross("Inf_Olive", "Cerebellar_Ctx_Motor",
                    "Olivocerebellar Tract — Motor", sign=+1, nt="Glutamate")
        self._cross("Inf_Olive", "Cerebellar_Ctx_Sensory",
                    "Olivocerebellar Tract — Sensory", sign=+1, nt="Glutamate")

        # Cerebellar Cortex Sensory → Interposed & Fastigial — ipsilateral Purkinje inhibition (GABAergic)
        self._bi("Cerebellar_Ctx_Sensory", "Interposed_Fastigial",
                 "Spinocerebellar Purkinje Inhibition", sign=-1, nt="GABA")

        # Interposed & Fastigial → Red Nucleus (SCP) — crosses to contralateral red nucleus
        self._cross("Interposed_Fastigial", "Red_Nucleus",
                    "Interposito-Rubral Tract (SCP)", sign=+1, nt="Glutamate")

        # M1 → Inferior Olive (Cortico-olivary) — ipsilateral descending motor-error signal
        self._bi("M1", "Inf_Olive",
                 "Cortico-Olivary Fibers", sign=+1, nt="Glutamate")

    def build_autonomic_endocrine_system(self):
        """
        Autonomic nervous system and HPA endocrine axis.

        Sympathetic (Fight/Flight):
          LHA → IML → Symp_Chain / Prevertebral_G / Adrenal_Medulla → Visceral_Organs.
        HPA Axis (Stress):
          PVN → Ant_Pituitary → Adrenal_Cortex / Thyroid;
          negative cortisol feedback to PVN and Hippocampus.
        Posterior Pituitary:
          PVN → Post_Pituitary (ADH/Oxytocin systemic release).
        Parasympathetic (Rest/Digest):
          Visceral_Organs → NTS (vagal afferent); Dorsal_Vagus_Nuc → Visceral_Organs.
        Taste/Visceral cortical pathway:
          NTS ↔ Salivatory_Nuclei; NTS → Insula → PFC.
        """
        S = "Autonomic & Endocrine"

        # Positions are sourced from the anatomical_coords dictionary (MNI-scaled)
        # rather than hardcoded here, so every node — including Salivary_Glands —
        # is placed by assign_anatomical_positions with the correct MNI scaling.
        ac = self.anatomical_coords

        # ── Bilateral nodes ───────────────────────────────────────────────────
        self.add_node_smart("IML",               S, "Spinal_Cord",  ac["IML"])
        self.add_node_smart("Symp_Chain",        S, "Peripheral",   ac["Symp_Chain"])
        self.add_node_smart("Prevertebral_G",    S, "Peripheral",   ac["Prevertebral_G"])
        self.add_node_smart("Adrenal_Medulla",   S, "Peripheral",   ac["Adrenal_Medulla"])
        self.add_node_smart("Adrenal_Cortex",    S, "Peripheral",   ac["Adrenal_Cortex"])
        self.add_node_smart("Thyroid",           S, "Peripheral",   ac["Thyroid"])
        self.add_node_smart("NTS",               S, "Brainstem",    ac["NTS"])
        self.add_node_smart("Dorsal_Vagus_Nuc",  S, "Brainstem",    ac["Dorsal_Vagus_Nuc"])
        self.add_node_smart("Nucleus_Ambiguus",  S, "Brainstem",    ac["Nucleus_Ambiguus"])
        self.add_node_smart("Salivatory_Nuclei", S, "Brainstem",    ac["Salivatory_Nuclei"])
        self.add_node_smart("Salivary_Glands",   S, "Peripheral",   ac["Salivary_Glands"])
        self.add_node_smart("Insula",            S, "Cortex",       ac["Insula"])

        # ── Sacral parasympathetic outflow (S2–S4) ────────────────────────────
        self.add_node_smart("Sacral_Parasympathetic_Nucleus", S, "Spinal_Cord",
                            ac["Sacral_Parasympathetic_Nucleus"])
        self.add_node_smart("Pelvic_Splanchnic_Nerves",       S, "Peripheral",
                            ac["Pelvic_Splanchnic_Nerves"])

        # ── Gustatory afferent nerves (special sensory taste) ─────────────────
        self.add_node_smart("CN_VII", S, "Peripheral", ac["CN_VII"])
        self.add_node_smart("CN_IX",  S, "Peripheral", ac["CN_IX"])
        self.add_node_smart("CN_X",   S, "Peripheral", ac["CN_X"])

        # ── Midline cardiac target ────────────────────────────────────────────
        self.add_node_smart("Heart", S, "Peripheral",
                            ac["Heart"], is_bilateral=False)

        # ── Midline pituitary structures ──────────────────────────────────────
        self.add_node_smart("Post_Pituitary", S, "Diencephalon",
                            ac["Post_Pituitary"], is_bilateral=False)
        self.add_node_smart("Ant_Pituitary",  S, "Diencephalon",
                            ac["Ant_Pituitary"], is_bilateral=False)

        # ── Sympathetic (Fight/Flight) pathway ────────────────────────────────
        # Hypothalamospinal: LHA → IML (ipsilateral)
        self._bi("LHA", "IML",
                 "Hypothalamospinal Tract", sign=+1, nt="Glutamate")
        # Preganglionic cholinergic outputs from IML
        self._bi("IML", "Symp_Chain",
                 "Preganglionic Sympathetic Fibers", sign=+1, nt="ACh")
        self._bi("IML", "Prevertebral_G",
                 "Splanchnic Nerves", sign=+1, nt="ACh")
        self._bi("IML", "Adrenal_Medulla",
                 "Sympathoadrenal Preganglionic Pathway", sign=+1, nt="ACh")
        # Postganglionic outputs converge on midline Visceral_Organs
        self._to_m("Symp_Chain", "Visceral_Organs",
                   "Postganglionic Noradrenergic Drive", sign=+1, nt="Norepinephrine")
        self._to_m("Prevertebral_G", "Visceral_Organs",
                   "Postganglionic Splanchnic Output", sign=+1, nt="Norepinephrine")
        self._to_m("Adrenal_Medulla", "Visceral_Organs",
                   "Systemic Epinephrine/Norepinephrine Release", sign=+1, nt="Epinephrine")

        # ── HPA Axis (Stress) ─────────────────────────────────────────────────
        # Parvocellular PVN → anterior pituitary via hypophyseal portal
        self._to_m("PVN", "Ant_Pituitary",
                   "Hypophyseal Portal System (CRH/TRH)", sign=+1, nt="CRH")
        # Anterior pituitary → peripheral glands via blood
        self._from_m("Ant_Pituitary", "Adrenal_Cortex",
                     "ACTH via Systemic Circulation", sign=+1, nt="ACTH")
        self._from_m("Ant_Pituitary", "Thyroid",
                     "TSH via Systemic Circulation", sign=+1, nt="TSH")
        # Negative feedback: cortisol → PVN and Hippocampus
        self._bi("Adrenal_Cortex", "PVN",
                 "Cortisol Negative Feedback Loop", sign=-1, nt="Cortisol")
        self._bi("Adrenal_Cortex", "Hippocampus",
                 "Glucocorticoid Receptor Activation (Stress Dampening)", sign=-1, nt="Cortisol")

        # ── Posterior Pituitary (ADH / Oxytocin) ──────────────────────────────
        # Magnocellular PVN axons project directly to the posterior pituitary
        self._to_m("PVN", "Post_Pituitary",
                   "Axonal Transport (ADH/Oxytocin)", sign=+1, nt="ADH")
        self.add_path_edge("Post_Pituitary", "Visceral_Organs",
                           "Vasopressin/Oxytocin Systemic Release", sign=+1, neurotransmitter="ADH")

        # ── Parasympathetic (Rest/Digest) ─────────────────────────────────────
        # Vagal afferent: visceral and cardiac organs fan out to bilateral NTS
        self._from_m("Visceral_Organs", "NTS",
                     "Vagal Afferent — Digestive Sensory Feedback", sign=+1, nt="Glutamate")
        self.add_path_edge("Heart", "NTS_L",
                           "Cardiac Vagal Afferent Feedback (L)", sign=+1, neurotransmitter="Glutamate")
        self.add_path_edge("Heart", "NTS_R",
                           "Cardiac Vagal Afferent Feedback (R)", sign=+1, neurotransmitter="Glutamate")

        # Dorsal_Vagus_Nuc — drives digestive organs (gut, pancreas, liver)
        self._bi("LHA", "Dorsal_Vagus_Nuc",
                 "Autonomic Parasympathetic — Digestive Drive", sign=+1, nt="Glutamate")
        self._bi("VMN", "Dorsal_Vagus_Nuc",
                 "Autonomic Visceral Balance — Digestive", sign=+1, nt="Glutamate")
        self._to_m("Dorsal_Vagus_Nuc", "Visceral_Organs",
                   "Cranial Nerve X — Preganglionic to Gut", sign=+1, nt="ACh")

        # Nucleus_Ambiguus — cardiac parasympathetic (decoupled from digestive control)
        self._bi("LHA", "Nucleus_Ambiguus",
                 "Cardiac Parasympathetic Drive", sign=+1, nt="Glutamate")
        self._to_m("Nucleus_Ambiguus", "Heart",
                   "Vagal Cardiac Efferent (CN X Cardiac Branches)", sign=+1, nt="ACh")

        # ── Sacral parasympathetic outflow (S2–S4) ────────────────────────────
        # Descending hypothalamic drive → sacral preganglionic nucleus → pelvic
        # splanchnic nerves → pelvic viscera (bladder, distal colon, genitalia).
        self._bi("LHA", "Sacral_Parasympathetic_Nucleus",
                 "Descending Autonomic Drive — Sacral", sign=+1, nt="Glutamate")
        self._bi("Sacral_Parasympathetic_Nucleus", "Pelvic_Splanchnic_Nerves",
                 "Preganglionic Parasympathetic Fibers (S2–S4)", sign=+1, nt="ACh")
        self._to_m("Pelvic_Splanchnic_Nerves", "Visceral_Organs",
                   "Pelvic Splanchnic — Parasympathetic to Pelvic Viscera", sign=+1, nt="ACh")

        # ── Gustatory afferents: CN VII / IX / X converge on the NTS ───────────
        # Three special-sensory taste nerves (anterior tongue, posterior tongue,
        # epiglottis/pharynx) synapse in the rostral (gustatory) NTS.
        self._bi("CN_VII", "NTS",
                 "Chorda Tympani — Anterior Tongue Taste (CN VII)", sign=+1, nt="Glutamate")
        self._bi("CN_IX", "NTS",
                 "Glossopharyngeal — Posterior Tongue Taste (CN IX)", sign=+1, nt="Glutamate")
        self._bi("CN_X", "NTS",
                 "Vagal — Epiglottic/Pharyngeal Taste (CN X)", sign=+1, nt="Glutamate")

        # ── Taste / visceral sensory cortical pathway ─────────────────────────
        # NTS ↔ Salivatory_Nuclei (reflex arc for salivation / lacrimation)
        self._bi("NTS", "Salivatory_Nuclei",
                 "Taste/Visceral Reflex Loop", sign=+1, nt="Glutamate")
        # Salivatory nuclei → salivary glands: secretomotor parasympathetic
        # command completing the salivation reflex.
        self._bi("Salivatory_Nuclei", "Salivary_Glands",
                 "Secretomotor Parasympathetic Efferent", sign=+1, nt="ACh")
        # Gustatory relay: NTS → VPM thalamus → Insula (anatomically correct thalamic relay)
        self._to_m("NTS", "Thal_VPM", "NTS to VPM", sign=+1, nt="Glutamate")
        self._bi("Thal_VPM", "Insula", "VPM to Gustatory Cortex", sign=+1, nt="Glutamate")
        # The _to_m above feeds the midline Thal_VPM node; give it a downstream
        # thalamocortical output to primary somatosensory cortex (S1) so it is
        # not a ghost sink (the bilateral Thal_VPM_L/R already project to S1).
        self._from_m("Thal_VPM", "S1",
                     "VPM Thalamocortical — Somatosensory", sign=+1, nt="Glutamate")
        # Insula → PFC (salience network / conscious interoception)
        self._bi("Insula", "PFC",
                 "Salience Network Integration", sign=+1, nt="Glutamate")

    def build_aras_neuromodulators(self):
        """
        ARAS and neuromodulator systems: noradrenergic (LC), serotonergic (Raphe),
        cholinergic (Nuc_Basalis), histaminergic (Tuberomammillary), dopaminergic (VTA),
        and brainstem core reticular formation (PAG, RF).
        """
        S = "ARAS"

        # ── Bilateral nodes ───────────────────────────────────────────────────
        self.add_node_smart("Locus_Coeruleus",  S, "Brainstem",    (15, 450, -40))
        self.add_node_smart("Nuc_Basalis",      S, "Brainstem",    (20, 850, 180))
        self.add_node_smart("Tuberomammillary", S, "Diencephalon", (12, 700, 160))

        # ── Midline nodes ─────────────────────────────────────────────────────
        self.add_node_smart("Raphe", S, "Brainstem", (0, 440, -50), is_bilateral=False)
        self.add_node_smart("VTA",   S, "Brainstem", (0, 560, -40), is_bilateral=False)
        self.add_node_smart("RF",    S, "Brainstem", (0, 480, -30), is_bilateral=False)
        self.add_node_smart("PAG",   S, "Brainstem", (0, 530, -80), is_bilateral=False)

        # ── Noradrenergic (Locus Coeruleus) ───────────────────────────────────
        self._bi("Locus_Coeruleus", "PFC",
                 "Noradrenergic Arousal Fibers",        sign=0,  nt="Norepinephrine")
        self._bi("Locus_Coeruleus", "Aud_Cortex",
                 "Noradrenergic Cortical Arousal",      sign=0,  nt="Norepinephrine")
        self._bi("Amygdala", "Locus_Coeruleus",
                 "Limbic LC Arousal Drive",             sign=+1, nt="Glutamate")
        self._to_m("Locus_Coeruleus", "RF",
                   "Noradrenergic Brainstem Arousal",   sign=0,  nt="Norepinephrine")
        # RF outputs — resolve the reticular formation as a source, not a sink:
        #  (a) Ascending reticular activating system (ARAS): RF → thalamus
        #      (mediodorsal relay used here as the representative diffuse/arousal
        #      thalamic target) → maintains cortical arousal.
        #  (b) Reticulospinal tract: RF → anterior horn for postural/motor control.
        self._from_m("RF", "Thal_MD",
                     "ARAS Ascending Arousal",            sign=+1, nt="Glutamate")
        self._from_m("RF", "Ant_Horn",
                     "Reticulospinal Tract",              sign=+1, nt="Glutamate")

        # ── Serotonergic (Raphe) ──────────────────────────────────────────────
        self._from_m("Raphe", "PFC",
                     "Serotonergic Ascending Fibers",   sign=0,  nt="Serotonin")
        self._from_m("Raphe", "Putamen",
                     "Serotonergic Striatal Modulation",sign=0,  nt="Serotonin")
        self._from_m("Raphe", "Caudate",
                     "Serotonergic Striatal Modulation",sign=0,  nt="Serotonin")
        self._to_m("PFC", "Raphe",
                   "Cortical Raphe Modulation",         sign=+1, nt="Glutamate")

        # ── Cholinergic (Nucleus Basalis of Meynert) ──────────────────────────
        self._bi("Nuc_Basalis", "PFC",
                 "Cholinergic Cortical Arousal",        sign=0,  nt="ACh")
        self._bi("Nuc_Basalis", "Aud_Cortex",
                 "Cholinergic Sensory Gating",          sign=0,  nt="ACh")
        self._bi("PFC", "Nuc_Basalis",
                 "Cortical Feedback to Basal Forebrain",sign=+1, nt="Glutamate")

        # ── Histaminergic (Tuberomammillary) ──────────────────────────────────
        self._bi("Tuberomammillary", "PFC",
                 "Histaminergic Arousal Drive",         sign=0,  nt="Histamine")
        self._bi("SCN", "Tuberomammillary",
                 "Circadian Sleep-Wake Drive",          sign=0,  nt="GABA")

        # ── Dopaminergic (VTA) ────────────────────────────────────────────────
        self._from_m("VTA", "Nuc_Accumbens",
                     "Mesolimbic Dopaminergic Pathway", sign=0,  nt="Dopamine")
        self._from_m("VTA", "PFC",
                     "Mesocortical Dopaminergic Pathway",sign=0, nt="Dopamine")
        self._to_m("Amygdala", "VTA",
                   "Limbic Drive to VTA",               sign=+1, nt="Glutamate")

        # ── Brainstem core: PAG → RF (both midline → plain edge) ──────────────
        self.add_path_edge("PAG", "RF",
                           "PAG-Reticular Defense & Arousal",
                           sign=+1, neurotransmitter="Glutamate")

    def build_sensory_and_pain_systems(self):
        """
        Olfactory and vestibular ascending pathways plus descending pain modulation.
        """
        # ── Olfactory nodes ────────────────────────────────────────────────────
        S_olf = "Olfactory"
        self.add_node_smart("Olfactory_Receptors", S_olf, "Peripheral",   (30, 1050, 350))
        self.add_node_smart("Olfactory_Bulb",      S_olf, "Limbic",       (25, 1000, 320))
        self.add_node_smart("Olfactory_Tract",     S_olf, "Limbic",       (20,  950, 300))
        self.add_node_smart("Olfactory_Trigone",   S_olf, "Limbic",       (18,  930, 290))
        self.add_node_smart("Olfactory_Tubercle",  S_olf, "Limbic",       (22,  920, 280))
        self.add_node_smart("Piriform_Ctx",        S_olf, "Cortex",       (40, 1100, 250))

        # ── Vestibular nodes ───────────────────────────────────────────────────
        S_ves = "Vestibular"
        self.add_node_smart("Vestibular_Nerve",    S_ves, "Peripheral",   (60,  420,  -20))
        self.add_node_smart("Vestibular_Ganglion", S_ves, "Peripheral",   (45,  425,  -25))
        self.add_node_smart("Vestibular_Nuclei",   S_ves, "Brainstem",    (20,  430,  -30))
        self.add_node_smart("Thal_VPM",          S_ves, "Diencephalon", (22,  750,  -35))
        self.add_node_smart("Vestibular_Ctx",    S_ves, "Cortex",       (55, 1250,   50))

        # ── Pain modulation nodes ──────────────────────────────────────────────
        self.add_node_smart("Post_Horn", "Somatosensory", "Spinal_Cord", (18, 120, -30))
        self.add_node_smart("RVM", "Autonomic & Endocrine", "Brainstem",
                            (0, 400, -70), is_bilateral=False)

        # ── Olfactory Pathway ──────────────────────────────────────────────────
        self._bi("Olfactory_Receptors", "Olfactory_Bulb",
                 "Olfactory Nerve (CN I)",                      sign=+1, nt="Glutamate")
        self._bi("Olfactory_Bulb",      "Olfactory_Tract",
                 "Mitral Cell Axons",                           sign=+1, nt="Glutamate")
        # Tract terminates at the Olfactory Trigone, which splits into three striae
        self._bi("Olfactory_Tract",     "Olfactory_Trigone",
                 "Olfactory Tract — to Trigone",                sign=+1, nt="Glutamate")
        # Lateral stria → Primary Olfactory Cortex (Piriform / Amygdala)
        self._bi("Olfactory_Trigone",   "Piriform_Ctx",
                 "Lateral Olfactory Stria — Piriform Cortex",  sign=+1, nt="Glutamate")
        self._bi("Olfactory_Trigone",   "Amygdala",
                 "Lateral Olfactory Stria — Amygdaloid",        sign=+1, nt="Glutamate")
        # Anterior commissure (anterior limb): the medial olfactory stria carries
        # commissural fibres between the *olfactory cortices* of the two hemispheres,
        # NOT bulb-to-trigone. The anatomically correct wiring links the contralateral
        # olfactory trigones (anterior olfactory nucleus territory) across the midline.
        self._cross("Olfactory_Trigone", "Olfactory_Trigone",
                    "Medial Olfactory Stria (Anterior Commissure)", sign=+1, nt="Glutamate")
        # Intermediate stria → Olfactory Tubercle (anterior perforated substance)
        self._bi("Olfactory_Trigone",   "Olfactory_Tubercle",
                 "Intermediate Olfactory Stria",                sign=+1, nt="Glutamate")
        # Direct olfactory projection to entorhinal cortex (memory / limbic entry point)
        self._bi("Olfactory_Trigone",   "Entorhinal_Ctx",
                 "Olfactory Stria — Entorhinal Projection",     sign=+1, nt="Glutamate")
        # Olfactory Tubercle integrates with ventral striatum
        self._bi("Olfactory_Tubercle",  "Nuc_Accumbens",
                 "Olfactostriatal Projection",                  sign=+1, nt="Glutamate")
        # Piriform cortex uniquely bypasses thalamus en route to PFC
        self._bi("Piriform_Ctx",        "PFC",
                 "Olfactofrontal Pathway (Thalamus-Bypassing)", sign=+1, nt="Glutamate")
        self._bi("Piriform_Ctx",        "Thal_MD",
                 "Piriform-MD Thalamic Relay",                  sign=+1, nt="Glutamate")

        # ── Vestibular Pathway ─────────────────────────────────────────────────
        self.add_node_smart("CN_III_VI_Nuclei",     S_ves, "Brainstem",   (10,  510,  -90), is_bilateral=False)
        self.add_node_smart("Vestibulospinal_Tract", S_ves, "Spinal_Cord", (15,  200,  -25), is_bilateral=True)

        # First-order neurons relay through the vestibular (Scarpa's) ganglion
        self._bi("Vestibular_Nerve",    "Vestibular_Ganglion",
                 "Vestibular Nerve — to Scarpa's Ganglion",   sign=+1, nt="Glutamate")
        self._bi("Vestibular_Ganglion", "Vestibular_Nuclei",
                 "Afferent Vestibular Fibers",                sign=+1, nt="Glutamate")
        self._bi("Vestibular_Nuclei", "Thal_VPM",
                 "Vestibulothalamic Tract",                   sign=+1, nt="Glutamate")
        # Vestibulocerebellar projection → fastigial nucleus (via juxtarestiform body)
        # for balance and postural control. Interposed_Fastigial (built earlier in
        # build_cerebellar_system) represents the fastigial nucleus in this model.
        self._bi("Vestibular_Nuclei", "Interposed_Fastigial",
                 "Vestibulocerebellar Fibers (Juxtarestiform Body)", sign=+1, nt="Glutamate")
        self._bi("Thal_VPM",          "Vestibular_Ctx",
                 "Thalamocortical Vestibular Projection",     sign=+1, nt="Glutamate")
        self._bi("Vestibular_Ctx",    "Parietal_Assoc",
                 "Vestibular Spatial Integration",            sign=+1, nt="Glutamate")
        # VOR: bilateral Vestibular_Nuclei → midline CN_III_VI_Nuclei
        self._from_m("Vestibular_Nuclei", "CN_III_VI_Nuclei",
                     "Vestibulo-Ocular Reflex",               sign=+1, nt="Glutamate")
        # Postural: bilateral Vestibular_Nuclei → bilateral Vestibulospinal_Tract
        self._from_m("Vestibular_Nuclei", "Vestibulospinal_Tract",
                     "Vestibulospinal Tract",                 sign=+1, nt="Glutamate")

        # ── Descending Pain Modulation ─────────────────────────────────────────
        # Limbic and cortical drive converge on midline PAG
        self._to_m("Amygdala", "PAG",
                   "Limbic PAG Drive",                        sign=+1, nt="Glutamate")
        self._to_m("PFC",      "PAG",
                   "Cortical Pain Modulation",                sign=+1, nt="Glutamate")
        # Midbrain descending relay: PAG → RVM (both midline, plain edge)
        self.add_path_edge("PAG", "RVM",
                           "PAG-RVM Descending Pathway",
                           sign=+1, neurotransmitter="Glutamate")
        # PAG drives midbrain defense via bilateral SC
        self._from_m("PAG",   "SC",
                     "Midbrain Defense Response",             sign=+1, nt="Glutamate")
        # Spinal gate: RVM suppresses nociceptive input at the dorsal horn
        self._from_m("RVM",   "Post_Horn",
                     "Descending Pain Modulation",            sign=-1, nt="Serotonin")
        # Parallel direct serotonergic analgesia from Raphe
        self._from_m("Raphe", "Post_Horn",
                     "Descending Serotonergic Analgesia",     sign=-1, nt="Serotonin")


    def build_trigeminal_pathway(self):
        """
        Trigeminal sensory pathway (CN V): afferents → three brainstem nuclei →
        Trigeminal Lemniscus → VPM thalamus → primary somatosensory cortex (S1).

        Mesencephalic nucleus — proprioception of jaw muscles and periodontal ligament.
        Principal nucleus     — discriminative touch of the face.
        Spinal nucleus        — pain and temperature of the face.

        Second-order axons collect in the Trigeminal_Lemniscus, decussate, and
        ascend contralaterally to Thal_VPM, from which third-order neurons project
        to S1 (primary somatosensory cortex).
        """
        S = "Trigeminal"

        self.add_node_smart("Trigeminal_Nerve",          S, "Peripheral",   (35, 490, -85))
        self.add_node_smart("Trigeminal_Ganglion",       S, "Peripheral",   (26, 495, -90))
        self.add_node_smart("Trigeminal_Mes_Nuc",        S, "Brainstem",    (12, 520, -95))
        self.add_node_smart("Trigeminal_Principal_Nuc",  S, "Brainstem",    (18, 460, -80))
        self.add_node_smart("Trigeminal_Spinal_Nuc",     S, "Brainstem",    (20, 370, -70))
        self.add_node_smart("Trigeminal_Lemniscus",      S, "Brainstem",    (14, 490, -75))
        # Thal_VPM is also defined in build_sensory_and_pain_systems;
        # re-declaring here makes build_trigeminal_pathway call-order independent.
        self.add_node_smart("Thal_VPM", S, "Diencephalon", (22, 750, -35))

        # CN V primary afferents enter each nucleus according to modality.
        # Epicritic touch and pain/temperature first-order cell bodies sit in the
        # trigeminal (Gasserian) ganglion; jaw-proprioceptive afferents bypass it,
        # since their cell bodies uniquely reside in the mesencephalic nucleus (CNS).
        self._bi("Trigeminal_Nerve", "Trigeminal_Mes_Nuc",
                 "CN V — Proprioceptive Afferents (ganglion-bypassing)", sign=+1, nt="Glutamate")
        self._bi("Trigeminal_Nerve", "Trigeminal_Ganglion",
                 "CN V — Afferents to Gasserian Ganglion",   sign=+1, nt="Glutamate")
        self._bi("Trigeminal_Ganglion", "Trigeminal_Principal_Nuc",
                 "CN V — Epicritic Touch Afferents",         sign=+1, nt="Glutamate")
        self._bi("Trigeminal_Ganglion", "Trigeminal_Spinal_Nuc",
                 "CN V — Nociceptive / Temperature Afferents", sign=+1, nt="Glutamate")

        # Second-order neurons converge on the Trigeminal Lemniscus
        self._bi("Trigeminal_Mes_Nuc",       "Trigeminal_Lemniscus",
                 "Mesencephalic Trigeminothalamic Fibers",    sign=+1, nt="Glutamate")
        self._bi("Trigeminal_Principal_Nuc", "Trigeminal_Lemniscus",
                 "Principal Trigeminothalamic Tract",         sign=+1, nt="Glutamate")
        self._bi("Trigeminal_Spinal_Nuc",    "Trigeminal_Lemniscus",
                 "Spinal Trigeminothalamic Tract",            sign=+1, nt="Glutamate")

        # Trigeminal lemniscus decussates to contralateral VPM
        self._cross("Trigeminal_Lemniscus", "Thal_VPM",
                    "Trigeminal Lemniscus — Contralateral VPM Ascent", sign=+1, nt="Glutamate")

        # VPM → S1 thalamocortical projection (facial somatosensory)
        self._bi("Thal_VPM", "S1",
                 "VPM Thalamocortical — Facial Somatosensory",  sign=+1, nt="Glutamate")

    def build_csf_and_gating_systems(self):
        """
        CSF ventricular plumbing (all midline) and corticothalamic gating loops via TRN.
        """
        # ── CSF / Ventricular system (all midline) ────────────────────────────
        S_csf = "Ventricles"
        self.add_node_smart("Choroid_Plexus", S_csf, "Ventricles", (0,  750,  -50), is_bilateral=False)
        self.add_node_smart("Lat_Ventricles", S_csf, "Ventricles", (0,  760,  -40), is_bilateral=False)
        self.add_node_smart("Foramen_Monro",  S_csf, "Ventricles", (0,  720,    0), is_bilateral=False)
        self.add_node_smart("Third_Vent",     S_csf, "Ventricles", (0,  700,   20), is_bilateral=False)
        self.add_node_smart("Sylvian_Aq",     S_csf, "Ventricles", (0,  550,  -40), is_bilateral=False)
        self.add_node_smart("Fourth_Vent",    S_csf, "Ventricles", (0,  420,  -50), is_bilateral=False)
        self.add_node_smart("Foramina_LM",    S_csf, "Ventricles", (0,  400,  -60), is_bilateral=False)
        self.add_node_smart("Subarachnoid",   S_csf, "Ventricles", (0, 1000,    0), is_bilateral=False)
        self.add_node_smart("Arachnoid_Gran", S_csf, "Ventricles", (0, 1450,    0), is_bilateral=False)
        self.add_node_smart("Venous_Sinuses", S_csf, "Ventricles", (0, 1500,    0), is_bilateral=False)

        self.add_path_edge("Choroid_Plexus", "Lat_Ventricles",  "CSF Production")
        self.add_path_edge("Lat_Ventricles", "Foramen_Monro",   "Ventricular Drainage")
        self.add_path_edge("Foramen_Monro",  "Third_Vent",      "Fluid Inflow")
        self.add_path_edge("Third_Vent",     "Sylvian_Aq",      "Midbrain Channel")
        self.add_path_edge("Sylvian_Aq",     "Fourth_Vent",     "Lower Brainstem Inflow")
        self.add_path_edge("Fourth_Vent",    "Foramina_LM",     "Ventricular Exit")
        self.add_path_edge("Foramina_LM",    "Subarachnoid",    "CNS Perfusion")
        self.add_path_edge("Subarachnoid",   "Arachnoid_Gran",  "One-Way Valve Drainage")
        self.add_path_edge("Arachnoid_Gran", "Venous_Sinuses",  "Venous Reabsorption")

        # ── Corticothalamic Gating (TRN) ──────────────────────────────────────
        self.add_node_smart("TRN", "Feedback & Control", "Diencephalon", (28, 770, -20), is_bilateral=True)

        # Somatosensory gating loop
        self._bi("S1",  "VPL", "Corticothalamic Feedback (Layer VI)", sign=+1, nt="Glutamate")
        self._bi("S1",  "TRN", "Corticoreticular Collaterals",         sign=+1, nt="Glutamate")
        self._bi("TRN", "VPL", "GABAergic Reciprocal Inhibition",     sign=-1, nt="GABA")

        # Visual gating loop
        self._bi("V1",  "LGB", "Corticothalamic Visual Feedback",     sign=+1, nt="Glutamate")
        self._bi("V1",  "TRN", "Visual Corticoreticular Drive",       sign=+1, nt="Glutamate")
        self._bi("TRN", "LGB", "GABAergic Visual Gating",             sign=-1, nt="GABA")

        # Motor gating loop
        self._bi("M1",  "Thal_VL", "Corticothalamic Motor Feedback",  sign=+1, nt="Glutamate")
        self._bi("M1",  "TRN",     "Motor Corticoreticular Drive",    sign=+1, nt="Glutamate")
        self._bi("TRN", "Thal_VL", "GABAergic Motor Gating",         sign=-1, nt="GABA")

        # ── Final Patching ────────────────────────────────────────────────────
        self._to_m("M1", "Venous_Sinuses", "Metabolic Drainage")

        self.add_node_smart("Spinal_Canal", "Ventricles", "Spinal_Cord", (0, 200, -30), is_bilateral=False)
        self.add_path_edge("Fourth_Vent", "Spinal_Canal", "Central Canal Spine Continuity")


    def build_spinothalamic_pathway(self):
        """
        Spinothalamic tract: pain and temperature signals cross in the spinal cord
        (Post_Horn → contralateral tract) and ascend to VPL thalamus.
        """
        S = "Somatosensory"
        self.add_node_smart("Spinothalamic_Tract", S, "Brainstem",    (12, 300, -35), is_bilateral=True)
        self.add_node_smart("Thal_VPL",            S, "Diencephalon", (25, 760, -50), is_bilateral=True)

        self._cross("Post_Horn", "Spinothalamic_Tract",
                    "Spinal Decussation (Anterior White Commissure)", sign=+1, nt="Glutamate")
        self._bi("Spinothalamic_Tract",  "Thal_VPL",
                 "Spinothalamic Ascent",    sign=+1, nt="Glutamate")


    def build_connectivity_patches(self):
        """
        Close four pre-existing wiring gaps that leave isolated islands.

        Root causes:
          Island 2 — real midline CN_III_VI_Nuclei had no edges; the VOR wiring used
                      _from_m with a bilateral source (wrong helper), creating ghost nodes.
          Island 3 — ghost Vestibular_Nuclei / CN_III_VI_Nuclei_L/R nodes from same bug;
                      Vestibulospinal_Tract_L/R needed a downstream effector target.
          Islands 4&5 — Spinothalamic_Tract_L/R + Thal_VPL_L/R dangled because
                        _to_m was used against a bilateral Spinothalamic_Tract target
                        (creating a ghost midline node) and Thal_VPL lacked a cortical output.
        """
        S = "Motor & Pyramidal"

        # ── Fix 1: Eye_Muscles — downstream effector for CN III/VI nuclei ──────
        # _bi uses CN_III_VI_Nuclei_L/R (ghost nodes that live in island 3).
        # After fix 3 merges island 3 into island 1, Eye_Muscles_L/R follow.
        self.add_node_smart("Eye_Muscles", S, "Peripheral", (45, 580, 320))
        self._bi("CN_III_VI_Nuclei", "Eye_Muscles",
                 "Motor Output to Eye", sign=+1, nt="ACh")
        # Efferent output from the *real* midline CN_III_VI_Nuclei node (the _bi
        # above wires the _L/_R variants). Broadcasting midline → Eye_Muscles_L/R
        # gives the midline nucleus its downstream effector so it is not a ghost sink.
        self._from_m("CN_III_VI_Nuclei", "Eye_Muscles",
                     "Oculomotor/Abducens Efferents", sign=+1, nt="ACh")

        # ── Fix 2: Vestibulospinal tract → postural effectors ────────────────
        # Must use _to_m (bilateral → midline); _bi would create new ghost nodes.
        # Pulls Vestibulospinal_Tract_L/R → Target_Muscles (island 1), which
        # transitively drags the ghost Vestibular_Nuclei and CN_III_VI_Nuclei_L/R
        # (island 3) into island 1 as well.
        self._to_m("Vestibulospinal_Tract", "Target_Muscles",
                   "Vestibulospinal Output", sign=+1, nt="Glutamate")

        # ── Fix 3: Correct VOR path — real Vestibular_Nuclei_L/R → CN_III_VI_Nuclei ─
        # _to_m(bilateral src, midline dst) is the anatomically correct helper here.
        # Connects real midline CN_III_VI_Nuclei (island 2) to island 1.
        self._to_m("Vestibular_Nuclei", "CN_III_VI_Nuclei",
                   "Vestibulo-Ocular Reflex", sign=+1, nt="Glutamate")

        # ── Fix 4: Spinothalamic completion — Thal_VPL → S1 ─────────────────
        # Connects Thal_VPL_L/R (and the Spinothalamic_Tract_L/R they receive from)
        # to S1_L/R in island 1; resolves islands 4 and 5.
        self._bi("Thal_VPL", "S1",
                 "Thalamocortical Pain Projection", sign=+1, nt="Glutamate")

        # ── Fix 5: Superior Colliculus efferents — restore sensorimotor output ─
        # SC previously had only afferents (Retina, SNr, PAG) and no efferents,
        # leaving it a functional sink. Two canonical colliculo-motor outputs are
        # wired here, after CN_III_VI_Nuclei (built in build_sensory_and_pain_systems)
        # and Target_Muscles (built in build_motor_pipeline) already exist — so no
        # ghost nodes are auto-created by add_edge.

        # (a) Saccadic system: SC → CN_III_VI_Nuclei (oculomotor/abducens complex).
        # Bilateral SC converges on the midline oculomotor complex → _to_m is the
        # correct helper (mirrors the VOR wiring in Fix 3). This initiates saccades;
        # CN_III_VI_Nuclei already drives Eye_Muscles downstream (Fix 1).
        self._to_m("SC", "CN_III_VI_Nuclei",
                   "Tecto-Oculomotor Projection (Saccade Command)",
                   sign=+1, nt="Glutamate")

        # (b) Tectospinal tract: a dedicated descending motor tract, kept separate
        # from the *ascending sensory* Spinothalamic_Tract (targeting the bilateral
        # Spinothalamic_Tract with _to_m would spawn a ghost midline node — the exact
        # bug documented above). The tract decussates in the dorsal tegmentum, so the
        # SC → Tectospinal_Tract projection is crossed (_cross); the tract then
        # converges on the midline Target_Muscles pool (_to_m) to drive reflexive
        # head/neck orienting toward visual stimuli.
        self.add_node_smart("Tectospinal_Tract", "Motor & Pyramidal", "Spinal_Cord",
                            (7, 260, -60), is_bilateral=True)
        self._cross("SC", "Tectospinal_Tract",
                    "Tectospinal Decussation (Dorsal Tegmental)",
                    sign=+1, nt="Glutamate")
        self._to_m("Tectospinal_Tract", "Target_Muscles",
                   "Tectospinal Output (Head/Neck Orienting)",
                   sign=+1, nt="Glutamate")

    def build_functional_system_patches(self):
        """
        Close the remaining *intra-system* wiring gaps flagged by
        validate_system_connectivity(), so each functional system consolidates
        into as few connected components as possible.

        These edges are all anatomically genuine; they were simply absent because
        the previous wiring only ever crossed *between* systems. Combined with the
        SYSTEM_EXTRA_NODES hub promotions (Visceral_Organs/PVN → Autonomic,
        CN_III_VI_Nuclei → Motor), they merge the fragmented islands.

        Motor:  no new edge needed — the CN_III_VI_Nuclei → Eye_Muscles efferents
                already exist (build_connectivity_patches, Fix 1); promoting
                CN_III_VI_Nuclei into the Motor system turns them into internal
                edges, so the extraocular muscles are no longer orphans.
        """
        # ── Autonomic: Insular (visceromotor) cortex → vagal complex (NTS) ─────
        # The insula is the interoceptive/visceromotor cortex; its descending
        # projection to the NTS closes the central-autonomic loop and pulls the
        # Insula nodes into the Autonomic circuit (they previously reached it only
        # via the Thal_VPM relay, which belongs to another system).
        self._bi("Insula", "NTS",
                 "Insular-Vagal Descending Visceromotor Projection",
                 sign=+1, nt="Glutamate")

        # ── Autonomic/Limbic interface: PVN → vagal complex (dorsal vagal nuc.) ─
        # The paraventricular nucleus drives parasympathetic outflow via the dorsal
        # motor nucleus of the vagus. With PVN promoted into the Autonomic system,
        # this edge links the HPA/endocrine island (PVN → Ant_Pituitary, etc.) to
        # the main vagal/visceral cluster.
        self._bi("PVN", "Dorsal_Vagus_Nuc",
                 "Paraventricular-Vagal Autonomic Drive",
                 sign=+1, nt="Glutamate")

        # ── Limbic side of the same interface: amygdala → PVN ──────────────────
        # The central amygdala's projection to the PVN is the canonical limbic
        # drive of the HPA stress axis. It gives PVN (primary group = Limbic) an
        # internal Limbic edge, dissolving its 'Disconnected Orphan' status there.
        self._bi("Amygdala", "PVN",
                 "Amygdalo-Hypothalamic Stress Drive",
                 sign=+1, nt="Glutamate")

        # ══ Bridge Patches — final system consolidation ═══════════════════════

        # ── Patch 1 — Vestibular: nuclei → cortex and → vestibulospinal tract ──
        # The vestibular nuclei previously reached the cortex only through the
        # Thal_VPM relay (a Trigeminal-group node) and drove the vestibulospinal
        # tract via a mis-typed _from_m (ghost source). Direct bilateral edges pull
        # Vestibular_Ctx_L/R and Vestibulospinal_Tract_L/R into the one cluster.
        self._bi("Vestibular_Nuclei", "Vestibular_Ctx",
                 "Vestibulo-Cortical Projection", sign=+1, nt="Glutamate")
        self._bi("Vestibular_Nuclei", "Vestibulospinal_Tract",
                 "Lateral Vestibulospinal Tract", sign=+1, nt="Glutamate")

        # ── Patch 3 — ARAS: converge neuromodulatory nuclei on the RF hub ──────
        # PAG→RF and Locus_Coeruleus→RF already exist; add VTA and Raphe as
        # requested. Tuberomammillary and Nuc_Basalis are added here too (beyond
        # the four you listed) so the ARAS collapses to a *single* cluster — they
        # were the two remaining orphans. Direction is schematic: it marks shared
        # membership in the ascending reticular activating system, not a literal
        # afferent to the reticular formation.
        self.add_path_edge("VTA", "RF",
                           "Dopaminergic Arousal Coupling", sign=0, neurotransmitter="Dopamine")
        self.add_path_edge("Raphe", "RF",
                           "Serotonergic Arousal Coupling", sign=0, neurotransmitter="Serotonin")
        self._to_m("Tuberomammillary", "RF",
                   "Histaminergic Arousal Coupling", sign=0, nt="Histamine")
        self._to_m("Nuc_Basalis", "RF",
                   "Cholinergic Arousal Coupling", sign=0, nt="ACh")

        # ── Patch 4 — Motor: cortico-oculomotor drive merges the eye complex ───
        # With CN_III_VI_Nuclei promoted into Motor, this M1 → oculomotor complex
        # edge links it (and its Eye_Muscles) to the main corticospinal cluster,
        # taking Motor to a single component.
        self._to_m("M1", "CN_III_VI_Nuclei",
                   "Cortico-Oculomotor Projection", sign=+1, nt="Glutamate")

        # ── Patch 5 — Autonomic: NTS → RVM folds the RVM into the main cluster ─
        # The solitary nucleus (visceral afferent hub) drives the rostral
        # ventromedial medulla, the last Autonomic orphan.
        self._to_m("NTS", "RVM",
                   "Solitario-Ventromedial Medullary Relay", sign=+1, nt="Glutamate")

        # ── Bridge A — Basal Ganglia: Thal_VA ↔ Thal_VL (per hemisphere) ───────
        # Reciprocal coupling between the two adjacent ventral motor thalamic
        # nuclei absorbs each Thal_VL orphan into its hemisphere's BG cluster,
        # taking Basal Ganglia to its anatomical floor of 2 (ipsilateral L / R).
        self._bi("Thal_VA", "Thal_VL",
                 "Intrathalamic VA→VL Coupling", sign=0, nt="Glutamate")
        self._bi("Thal_VL", "Thal_VA",
                 "Intrathalamic VL→VA Coupling", sign=0, nt="Glutamate")

        # ── Bridge B — Cerebellar: Dentate ↔ TRN (per hemisphere) ─────────────
        # The dentate nucleus (deep cerebellar output) reciprocally engages the
        # thalamic reticular gate; this absorbs each TRN orphan into its
        # hemisphere's cerebellar cluster, taking Cerebellar to 2 (L / R).
        self._bi("Dentate", "TRN",
                 "Dentato-Reticular Thalamic Drive", sign=+1, nt="Glutamate")
        self._bi("TRN", "Dentate",
                 "Reticular-Thalamic Feedback", sign=-1, nt="GABA")

    def build_cranial_motor_system(self):
        """
        Cranial nerve motor pathways: corticobulbar control of facial and tongue muscles.

        M1 projects bilaterally via the corticobulbar tract to CN VII (facial nucleus)
        and CN XII (hypoglossal nucleus) in the brainstem; each nucleus drives its
        peripheral muscle group via lower motor neuron efferents.
        """
        S = "Motor & Pyramidal"

        self.add_node_smart("Facial_Nuc_VII",    S, "Brainstem",  (18, 440, -60))
        self.add_node_smart("Hypoglossal_Nuc_XII", S, "Brainstem", (12, 340, -50))
        self.add_node_smart("Facial_Muscles",    S, "Peripheral", (50, 700, 350))
        self.add_node_smart("Tongue_Muscles",    S, "Peripheral", (20, 650, 350))

        self._bi("M1",               "Facial_Nuc_VII",      "Corticobulbar Tract — CN VII",   sign=+1, nt="Glutamate")
        self._bi("Facial_Nuc_VII",   "Facial_Muscles",      "Peripheral Motor Output — CN VII", sign=+1, nt="ACh")
        self._bi("M1",               "Hypoglossal_Nuc_XII", "Corticobulbar Tract — CN XII",   sign=+1, nt="Glutamate")
        self._bi("Hypoglossal_Nuc_XII", "Tongue_Muscles",   "Peripheral Motor Output — CN XII", sign=+1, nt="ACh")

    # ── Symmetry enforcement ──────────────────────────────────────────────────

    def enforce_symmetry(self):
        """
        Enforce anatomical symmetry across all nodes:
          - _L/_R pairs: mirror x about zero, force y and z to match (_L is canonical).
          - MIDLINE nodes: force x to 0.
        """
        nodes = dict(self.G.nodes(data=True))

        # Midline nodes must sit on x=0
        for name in self.MIDLINE:
            if name in self.G.nodes:
                self.G.nodes[name]["x"]  = 0.0
                self.G.nodes[name]["fx"] = 0.0

        # Bilateral pairs
        for l_name, l_attrs in nodes.items():
            if not l_name.endswith("_L"):
                continue
            r_name = l_name[:-2] + "_R"
            if r_name not in nodes:
                continue

            x_l = l_attrs.get("x", 0.0)
            lateral = abs(x_l) if abs(x_l) >= 1.0 else 50.0   # fallback when x was 0

            y_val = float(l_attrs.get("y", 0.0))
            z_val = float(l_attrs.get("z", 0.0))

            self.G.nodes[l_name].update({"x": -lateral, "fx": -lateral})
            self.G.nodes[r_name].update({
                "x": +lateral, "fx": +lateral,
                "y": y_val,    "fy": y_val,
                "z": z_val,    "fz": z_val,
            })

    def verify_symmetry(self):
        """
        Audit all _L/_R pairs for remaining asymmetry and print warnings.
        Returns a list of node names belonging to asymmetric pairs.
        """
        nodes = dict(self.G.nodes(data=True))
        asymmetric = []

        for l_name, l_attrs in nodes.items():
            if not l_name.endswith("_L"):
                continue
            r_name = l_name[:-2] + "_R"
            if r_name not in nodes:
                continue

            r_attrs = nodes[r_name]
            x_l, x_r = l_attrs.get("x", 0.0), r_attrs.get("x", 0.0)
            y_l, y_r = l_attrs.get("y", 0.0), r_attrs.get("y", 0.0)
            z_l, z_r = l_attrs.get("z", 0.0), r_attrs.get("z", 0.0)

            issues = []
            if abs(abs(x_l) - abs(x_r)) > 1e-6:
                issues.append(f"  x: {l_name}={x_l:.2f}  {r_name}={x_r:.2f}")
            if abs(y_l - y_r) > 1e-6:
                issues.append(f"  y: {l_name}={y_l:.2f}  {r_name}={y_r:.2f}")
            if abs(z_l - z_r) > 1e-6:
                issues.append(f"  z: {l_name}={z_l:.2f}  {r_name}={z_r:.2f}")

            if issues:
                stem = l_name[:-2]
                print(f"[WARN] Asymmetry in pair '{stem}':")
                for msg in issues:
                    print(msg)
                asymmetric.extend([l_name, r_name])

        if not asymmetric:
            print("[OK] All bilateral pairs are symmetric.")
        else:
            print(f"\n[!] {len(asymmetric) // 2} asymmetric pair(s) — node names above.")

        return asymmetric

    def verify_edge_symmetry(self):
        """
        Detect edges that exist on one side (_L or _R) but lack their symmetric counterpart.

        For each edge (u, v) the "opposite" endpoint is computed by flipping _L↔_R;
        midline nodes map to themselves.  If both endpoints are midline the edge has no
        bilateral counterpart and is skipped.  Otherwise, if the opposite edge is absent
        a warning is printed.

        Returns a list of (existing_edge, missing_counterpart) tuples.
        """
        def _opp(name):
            if name.endswith("_L"):
                return name[:-2] + "_R"
            if name.endswith("_R"):
                return name[:-2] + "_L"
            return name  # midline — its own opposite

        mismatches = []
        for u, v in self.G.edges():
            u_opp = _opp(u)
            v_opp = _opp(v)

            # Both endpoints are midline — no bilateral counterpart exists
            if u_opp == u and v_opp == v:
                continue

            # The counterpart edge is the edge itself (e.g. midline→midline already handled)
            if (u_opp, v_opp) == (u, v):
                continue

            if not self.G.has_edge(u_opp, v_opp):
                print(
                    f"[EDGE MISMATCH] Edge ({u}, {v}) exists but its symmetric "
                    f"counterpart ({u_opp}, {v_opp}) is missing."
                )
                mismatches.append(((u, v), (u_opp, v_opp)))

        if not mismatches:
            print("[OK] All edges have symmetric counterparts.")
        else:
            print(f"\n[!] {len(mismatches)} lopsided edge(s) found.")

        return mismatches

    def _sides(self, base):
        """Return the node names for ``base`` that actually exist in the graph:
        its _L / _R variants and/or a bare midline node."""
        return [base + suf for suf in ("_L", "_R", "") if (base + suf) in self.G]

    # Structures that must NEVER be directly wired together. Each entry is
    # (base_a, base_b, scope):
    #   scope="cross" — only cross-hemisphere edges are forbidden (A_L↔B_R, A_R↔B_L);
    #   scope="any"   — any direct edge between the two structures is forbidden,
    #                   regardless of side (ipsi- or contralateral).
    # Base names are given without the _L/_R suffix; midline structures match as-is.
    FORBIDDEN_EDGES = [
        # Commissural olfactory fibres connect the olfactory *cortices*, never the
        # bulb to the contralateral trigone. Guards against reintroducing the old
        # anatomically-incorrect Medial Olfactory Stria cross edge.
        ("Olfactory_Trigone", "Olfactory_Bulb", "cross"),
    ]

    # Nodes that are *allowed* to be terminal (out_degree == 0). These are the
    # genuine end-effectors and fluid-drainage sinks where a pathway legitimately
    # leaves the modeled CNS. Any other node with no outgoing edge is a "ghost
    # sink" — an orphan where a pathway dead-ends before reaching an effector,
    # i.e. the anatomical model is incomplete there (see
    # ``validate_graph_connectivity``). Base names are given without the _L/_R
    # suffix; both sides are covered by a single entry.
    TERMINAL_NODES = frozenset({
        # Skeletal / smooth-muscle effectors
        "Target_Muscles", "Eye_Muscles", "Facial_Muscles", "Tongue_Muscles",
        # Endocrine / exocrine gland effectors
        "Thyroid", "Salivary_Glands",
        # Systemic visceral effector pools (single-compartment)
        "Visceral_Organs", "Heart",
        # Task-requested effector groupings — listed so the guard stays correct
        # if/when they are added under these names.
        "Pituitary_Glands", "Endocrine_Organs",
        # Fluid-drainage sinks: CSF / venous blood leaves the modeled system here
        "Venous_Sinuses", "Spinal_Canal",
    })

    def verify_no_forbidden_edges(self, forbidden_pairs=None):
        """
        Anatomical integrity guard: assert that no direct edge connects any pair of
        structures that should never be wired together.

        ``forbidden_pairs`` defaults to ``self.FORBIDDEN_EDGES``. Direction is ignored
        (both (u, v) and (v, u) are checked). Returns the list of offending edges as
        (u, v) tuples and prints a report.
        """
        if forbidden_pairs is None:
            forbidden_pairs = self.FORBIDDEN_EDGES

        violations = []
        for base_a, base_b, scope in forbidden_pairs:
            for a in self._sides(base_a):
                for b in self._sides(base_b):
                    if scope == "cross":
                        # Only opposite-hemisphere pairs count as forbidden here.
                        opposite = (
                            (a.endswith("_L") and b.endswith("_R")) or
                            (a.endswith("_R") and b.endswith("_L"))
                        )
                        if not opposite:
                            continue
                    for u, v in ((a, b), (b, a)):
                        if self.G.has_edge(u, v):
                            print(
                                f"[FORBIDDEN EDGE] ({u}, {v}) exists but is "
                                f"anatomically forbidden [{base_a}↔{base_b}, {scope}]."
                            )
                            violations.append((u, v))

        if not violations:
            print(f"[OK] No forbidden edges present ({len(forbidden_pairs)} rule(s) checked).")
        else:
            print(f"\n[!] {len(violations)} forbidden edge(s) found.")

        return violations

    def validate_graph_connectivity(self, terminal_nodes=None, strict=False):
        """
        Architectural integrity guard against 'ghost sinks'.

        Every node must either project to at least one other node
        (out_degree > 0) or be an explicitly-sanctioned terminal end-effector.
        A node with out_degree == 0 whose base name is not in ``terminal_nodes``
        is an *orphan*: a point where a pathway dead-ends before reaching a
        legitimate effector, i.e. the anatomical model is incomplete there.

        ``terminal_nodes`` defaults to ``self.TERMINAL_NODES``. The _L/_R suffix
        is stripped before matching, so a single base entry covers both sides.
        Returns the list of orphan node names and prints a report. When
        ``strict`` is True, raises ``ValueError`` after reporting if any orphan
        is found (off by default so the audit can run without halting the build).
        """
        if terminal_nodes is None:
            terminal_nodes = self.TERMINAL_NODES

        orphans = []
        for node in self.G.nodes():
            if self.G.out_degree(node) != 0:
                continue
            base = node[:-2] if node.endswith(("_L", "_R")) else node
            if base in terminal_nodes:
                continue
            orphans.append(node)
            print(
                f"[GHOST SINK] '{node}' has out_degree 0 but is not a sanctioned "
                f"terminal node (base '{base}'); pathway dead-ends here."
            )

        if not orphans:
            print(
                f"[OK] No ghost sinks: every non-terminal node has an outgoing "
                f"edge ({len(terminal_nodes)} terminal rule(s) checked)."
            )
        else:
            print(f"\n[!] {len(orphans)} orphan/ghost-sink node(s) found.")
            if strict:
                raise ValueError(
                    f"Graph connectivity check failed: {len(orphans)} ghost "
                    f"sink(s): {', '.join(orphans)}"
                )

        return orphans

    def assign_anatomical_positions(self):
        """
        Assign fixed 3D anatomical positions from ``anatomical_coords``.

        Coordinate convention (MNI-inspired, scaled for the 3-D viewer):
          lat  — absolute lateral distance from midline;
                 _L nodes receive −lat, _R nodes +lat, midline nodes 0.
          ap   — anterior (+) / posterior (−).
          si   — superior (+) / inferior (−).

        A uniform scale factor (COORD_SCALE) converts the human-readable
        MNI-unit entries in ``anatomical_coords`` to graph display units.

        ``fx``/``fy``/``fz`` are set equal to ``x``/``y``/``z`` so that the
        3d-force-graph library treats every node as pinned and the force
        simulation does not displace them from their anatomical positions.
        """
        COORD_SCALE = 5.0   # mm-ish → graph display units (5× spread for longer edges)

        for name, attrs in self.G.nodes(data=True):
            base = name[:-2] if name.endswith(("_L", "_R")) else name
            coords = self.anatomical_coords.get(base)

            if coords is None:
                # Graceful fallback for nodes not yet in anatomical_coords:
                # keep existing position but still pin it.
                x = float(attrs.get("x", 0.0))
                y = float(attrs.get("y", 0.0))
                z = float(attrs.get("z", 0.0))
            else:
                lat, ap, si = coords
                lat_s = abs(lat) * COORD_SCALE
                # Rotate −90° about the x-axis so the anatomy stands upright in
                # the viewer: three.js uses y = screen-up, z = toward-viewer, so
                # we map the superior-inferior axis to y (superior up) and the
                # anterior-posterior axis to z. This is the rotation
                #   (y, z) = (si, −ap)
                # that keeps the graph a proper (non-mirrored) rotation.
                y     =  si * COORD_SCALE
                z     = -ap * COORD_SCALE

                # Midline structures (or CSF nodes flagged as Ventricles) stay
                # at x = 0 regardless of their anatomical_coords lateral entry.
                region = attrs.get("region", "")
                if base in self.MIDLINE or region == "Ventricles":
                    x = 0.0
                elif name.endswith("_L"):
                    x = -lat_s
                elif name.endswith("_R"):
                    x = +lat_s
                else:
                    x = 0.0  # singleton non-midline (edge case)

            self.G.nodes[name].update({
                "x": x, "y": y, "z": z,
                "fx": x, "fy": y, "fz": z,
            })


if __name__ == "__main__":
    # יצירת מופע של בונה הגרף
    b = CnsGraphBuilder()

    # 1. בניית כל המערכות (Pipelines)
    print("Building neural pathways...")
    b.build_visual_pathway_bilateral()
    b.build_auditory_pipeline()
    b.build_motor_pipeline()
    b.build_somatosensory_pipeline()
    b.build_limbic_system()
    b.build_higher_cortical_areas()
    b.build_basal_ganglia()
    b.build_cerebellar_system()
    b.build_autonomic_endocrine_system()
    b.build_aras_neuromodulators()
    b.build_sensory_and_pain_systems()
    b.build_spinothalamic_pathway()
    b.build_csf_and_gating_systems()
    b.build_cranial_motor_system()
    b.build_trigeminal_pathway()
    b.build_connectivity_patches()
    b.build_functional_system_patches()

    # 2. אימות תקינות הגרף
    b.verify_connectedness()

    # 3. הצגת סטטיסטיקה של הקודקודים
    report = b.report_bilateral_stats()

    # 4. אכיפת סימטריה ואימות לפני הייצוא
    print("\nEnforcing symmetry...")
    b.enforce_symmetry()

    print("Assigning anatomical positions...")
    b.assign_anatomical_positions()

    print("\nVerifying symmetry...")
    b.verify_symmetry()

    print("\nVerifying edge symmetry...")
    b.verify_edge_symmetry()

    print("\nVerifying no forbidden edges...")
    b.verify_no_forbidden_edges()

    print("\nValidating graph connectivity (ghost-sink audit)...")
    b.validate_graph_connectivity()

    print("\nAuditing per-system internal connectivity...")
    b.validate_system_connectivity()

    # 5. יצירת האטלס התלת-ממדי כקובץ HTML
    output_filename = "cns_complete_atlas.html"
    b.generate_interactive_html(output_filename)

    print(f"\n[+] Success! The atlas has been generated: {output_filename}")
    print("[+] You can now open this file in any web browser.")