"""
CNS graph builder.

Assembles the central-nervous-system connectome as a ``networkx`` DiGraph via the
``build_*`` pathway methods, enforces bilateral symmetry, validates connectivity,
and pins anatomical positions. Static data tables live in ``data.py``; the 3-D HTML
export lives in ``html_export.py`` (mixed in via ``HtmlExportMixin``).
"""
import re

import networkx as nx

from . import data
from .html_export import HtmlExportMixin


class CnsGraphBuilder(HtmlExportMixin):
    # Static data tables (defined in data.py) bound as class attributes so that
    # every ``self.<NAME>`` reference throughout the build/validation methods keeps
    # resolving exactly as before.
    MIDLINE = data.MIDLINE
    NODE_METADATA = data.NODE_METADATA
    REGION_COLORS = data.REGION_COLORS
    REGION_LEVELS = data.REGION_LEVELS
    REGION_X_OFFSET = data.REGION_X_OFFSET
    SYSTEM_REGISTRY = data.SYSTEM_REGISTRY
    SYSTEM_EXTRA_NODES = data.SYSTEM_EXTRA_NODES
    SYSTEM_DESCRIPTIONS = data.SYSTEM_DESCRIPTIONS
    BRAIN_STATES = data.BRAIN_STATES
    NODE_NETWORK = data.NODE_NETWORK
    NETWORK_COLORS = data.NETWORK_COLORS
    NETWORK_NAMES = data.NETWORK_NAMES
    NETWORK_ORDER = data.NETWORK_ORDER
    NETWORK_DESCRIPTIONS = data.NETWORK_DESCRIPTIONS
    anatomical_coords = data.anatomical_coords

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
        self.add_node_smart("Premotor_Ctx",          S, "Cortex",       (45, 1340,  260))
        self.add_node_smart("SMA",                   S, "Cortex",       ( 8, 1360,  260))
        self.add_node_smart("Internal_Capsule",      S, "Diencephalon", (35,  890,  100))
        self.add_node_smart("Cerebral_Peduncle",     S, "Brainstem",    (25,  570,  -30))
        self.add_node_smart("Red_Nucleus",           S, "Brainstem",    (12,  555,  -90))
        self.add_node_smart("Medullary_Pyramid",     S, "Brainstem",    (15,  290,  -25))
        self.add_node_smart("Pyramidal_Decussation", S, "Brainstem",    ( 0,  250,  -20),
                            is_bilateral=False)
        self.add_node_smart("Ant_Horn",              S, "Spinal_Cord",  (15,  100,  -20))
        self.add_node_smart("Target_Muscles",        S, "Peripheral",   ( 0,    0,    0),
                            is_bilateral=False)

        # Premotor/SMA: higher-order motor-planning cortex upstream of M1. Real
        # anatomy gives the primary cortical execution hub (M1) its own upstream
        # planning layer, so intent-driven action selection can be modeled
        # upstream of the corticospinal tract itself.
        self._bi("Premotor_Ctx", "M1",
                 "Premotor Corticocortical Drive",              sign=+1, nt="Glutamate")
        self._bi("SMA", "M1",
                 "Supplementary Motor Corticocortical Drive",   sign=+1, nt="Glutamate")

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
        self.add_node_smart("Septal_Nuclei",  S, "Limbic",       (15,  870, 150))

        # ── Diencephalic relay and hypothalamic nuclei ────────────────────────
        self.add_node_smart("Mammillary_Bodies", S, "Diencephalon",
                            (0, 750, 210), is_bilateral=False)
        self.add_node_smart("Thal_Ant",      S, "Diencephalon", (15, 790, 120))
        self.add_node_smart("Habenula",      S, "Diencephalon", (10, 770, 160))
        self.add_node_smart("PVN",           S, "Diencephalon", (12, 730, 190))
        self.add_node_smart("Supraoptic_Nuc",S, "Diencephalon", (16, 725, 185))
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

        # ── Septohippocampal loop (hippocampal theta pacemaker) ───────────────
        self._bi("Septal_Nuclei", "Hippocampus",
                 "Septohippocampal Pathway (Theta Pacemaker)", sign=0, nt="ACh")
        self._bi("Hippocampus",   "Septal_Nuclei",
                 "Hippocamposeptal Feedback (Fornix)",         sign=+1, nt="Glutamate")

        # ── Habenula: limbic-forebrain afferent (efferents to VTA/Raphe are
        #    wired in build_aras_neuromodulators, where those targets exist) ──
        self._bi("Nuc_Accumbens", "Habenula",
                 "Stria Medullaris — Limbic-Habenular Afferents", sign=+1, nt="Glutamate")

        # ── Hypothalamic magnocellular coupling (PVN / Supraoptic Nucleus) ────
        # Local coupling between the two magnocellular neurosecretory nuclei;
        # Supraoptic_Nuc's projection to the posterior pituitary is wired in
        # build_autonomic_endocrine_system (where Post_Pituitary exists), mirroring
        # the existing PVN → Post_Pituitary edge.
        self._bi("PVN", "Supraoptic_Nuc",
                 "Hypothalamic Magnocellular Coupling (Osmoregulatory)", sign=0, nt="Glutamate")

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
        self._bi("PFC", "Premotor_Ctx",
                 "Prefronto-Premotor Planning Drive",          sign=+1, nt="Glutamate")
        self._bi("PFC", "SMA",
                 "Prefronto-SMA Planning Drive",               sign=+1, nt="Glutamate")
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

        # ── Corpus callosum: homotopic interhemispheric coupling ───────────────
        # Cross edges (L↔R) between homotopic association areas model the callosal
        # commissure. This is the real interhemispheric bridge the association cortex
        # was missing, so its functional-system subgraph becomes honestly connected
        # (rather than two mirror-image hemispheres) — see validate_system_connectivity.
        self._cross("PFC",            "PFC",
                    "Corpus Callosum — Prefrontal (Genu)",    sign=+1, nt="Glutamate")
        self._cross("Parietal_Assoc", "Parietal_Assoc",
                    "Corpus Callosum — Parietal (Trunk)",     sign=+1, nt="Glutamate")
        self._cross("Temporal_Assoc", "Temporal_Assoc",
                    "Corpus Callosum — Temporal (Splenium)",  sign=+1, nt="Glutamate")
        # SMA is heavily interconnected across the midline for bimanual motor
        # coordination — a well-documented callosal pathway distinct from the
        # association-cortex commissures above.
        self._cross("SMA", "SMA",
                    "Corpus Callosum — Supplementary Motor (Bimanual Coordination)",
                    sign=+1, nt="Glutamate")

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

        # Functional paradigm (for the neuro-inspired-AI reading of this atlas):
        # the basal ganglia are an RL-BASED GATING / ACTION-SELECTION loop — a learned
        # router over cortical action channels, trained by the dopaminergic reward-
        # prediction-error signal (SNc/VTA), not a bilateral integration hub. There is
        # deliberately NO interhemispheric commissure here: the left and right selection
        # loops stay separate islands in validate_system_connectivity and close only
        # indirectly through the cortical workspace (cortico-striato-thalamo-cortical
        # loop). Contrast with build_cerebellar_system (a supervised predictive
        # controller bridged by the midline Vermis).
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
        self._bi("Thal_VA", "SMA",
                 "Thalamocortical Excitation — VA to SMA", sign=+1, nt="Glutamate")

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

        # Functional paradigm (for the neuro-inspired-AI reading of this atlas):
        # the cerebellum is a SUPERVISED PREDICTIVE CONTROLLER (forward model). It is
        # wired as a parallel feed-forward adapter on the cortical loop — pontine
        # nuclei = input projection/encoder, cerebellar cortex = wide nonlinear hidden
        # layer, dentate→thalamus = output projection/decoder — trained by the inferior
        # olive's climbing fibers acting as a per-Purkinje-cell supervised error signal.
        # Contrast with build_basal_ganglia (an RL-based gating/selection loop).
        self.add_node_smart("Pontine_Nuclei",         S, "Brainstem", (20, 420,  -50))
        self.add_node_smart("Cerebellar_Ctx_Motor",   S, "Brainstem", (40, 400, -200))
        self.add_node_smart("Cerebellar_Ctx_Sensory", S, "Brainstem", (45, 380, -220))
        self.add_node_smart("Dentate",                S, "Brainstem", (25, 410, -180))
        self.add_node_smart("Interposed_Fastigial",   S, "Brainstem", (15, 410, -170))
        self.add_node_smart("Inf_Olive",              S, "Brainstem", (10, 310,  -40))
        # Vermis (midline spinocerebellum): the commissural bridge that ties the two
        # otherwise-crossed hemispheric cortico-cerebellar loops into one circuit.
        self.add_node_smart("Vermis",                 S, "Brainstem", ( 0, 400, -210),
                            is_bilateral=False)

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

        # Guillain-Mollaret triangle (dentato-rubro-olivary loop): Dentate → Red
        # Nucleus (crosses back via the SCP, same decussation as Dentate → Thal_VL)
        # → Inferior Olive (ipsilateral, central tegmental tract) → back to
        # Cerebellar_Ctx_Motor (olivocerebellar climbing fibers, already wired
        # above) → Dentate (Purkinje inhibition, already wired above), closing
        # the timing/error-correction loop implicated in palatal tremor.
        self._cross("Dentate", "Red_Nucleus",
                    "Dentatorubral Tract (Superior Cerebellar Peduncle)", sign=+1, nt="Glutamate")
        self._bi("Red_Nucleus", "Inf_Olive",
                 "Central Tegmental Tract (Rubro-Olivary Fibers)", sign=+1, nt="Glutamate")

        # Vermis commissural coupling: both hemispheric cortical zones project to the
        # midline vermis and receive its return projection. Reciprocal so the vermis is
        # not a ghost sink, and — being an in-system midline hub reached by both L and R
        # cortex — it merges the two crossed hemi-loops into a single connected circuit.
        self._to_m("Cerebellar_Ctx_Motor",   "Vermis",
                   "Vermal Commissural Fibers — Motor",   sign=0, nt="Glutamate")
        self._to_m("Cerebellar_Ctx_Sensory", "Vermis",
                   "Vermal Commissural Fibers — Sensory", sign=0, nt="Glutamate")
        self._from_m("Vermis", "Cerebellar_Ctx_Motor",
                     "Vermal Coordinating Return — Motor",   sign=0, nt="Glutamate")
        self._from_m("Vermis", "Cerebellar_Ctx_Sensory",
                     "Vermal Coordinating Return — Sensory", sign=0, nt="Glutamate")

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
        self.add_node_smart("Baroreceptors",     S, "Peripheral",   ac["Baroreceptors"])
        self.add_node_smart("CVLM",              S, "Brainstem",    ac["CVLM"])
        self.add_node_smart("RVLM",              S, "Brainstem",    ac["RVLM"])
        self.add_node_smart("Chemoreceptors",    S, "Peripheral",   ac["Chemoreceptors"])
        self.add_node_smart("Respiratory_Center",S, "Brainstem",    ac["Respiratory_Center"])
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

        # ── Midline systemic visceral effector pool ───────────────────────────
        # Previously never add_node_smart'd — it only ever appeared as a _to_m/
        # _from_m edge endpoint, so it was auto-created by networkx with no
        # label/description/color/region (the exact ghost-node bug class this
        # project guards against). It is the convergence point for sympathetic,
        # sacral-parasympathetic, and vagal output, so give it real metadata.
        self.add_node_smart("Visceral_Organs", S, "Peripheral",
                            ac["Visceral_Organs"], is_bilateral=False)

        # ── Midline pituitary structures ──────────────────────────────────────
        self.add_node_smart("Post_Pituitary", S, "Diencephalon",
                            ac["Post_Pituitary"], is_bilateral=False)
        self.add_node_smart("Ant_Pituitary",  S, "Diencephalon",
                            ac["Ant_Pituitary"], is_bilateral=False)

        # ── Midline epithalamic endocrine gland (circadian output) ───────────
        self.add_node_smart("Pineal_Gland",   S, "Diencephalon",
                            ac["Pineal_Gland"], is_bilateral=False)

        # ── Sympathetic (Fight/Flight) pathway ────────────────────────────────
        # Hypothalamospinal: LHA → IML (ipsilateral)
        self._bi("LHA", "IML",
                 "Hypothalamospinal Tract", sign=+1, nt="Glutamate")
        # Circadian sympathetic drive: PVN → IML, the distinct hypothalamospinal
        # channel that (via Symp_Chain → Pineal_Gland below) relays the SCN's
        # day/night signal into pineal melatonin release.
        self._bi("PVN", "IML",
                 "Hypothalamospinal Tract — Circadian Sympathetic Drive", sign=+1, nt="Glutamate")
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
        # Superior cervical ganglion (part of the sympathetic chain) is the
        # sole source of pineal innervation — closing the SCN → PVN → IML →
        # Symp_Chain → Pineal_Gland circadian-to-melatonin pathway.
        self._to_m("Symp_Chain", "Pineal_Gland",
                   "Postganglionic Noradrenergic Innervation (Superior Cervical Ganglion)",
                   sign=+1, nt="Norepinephrine")

        # ── Baroreflex (arterial blood-pressure negative feedback) ────────────
        # Carotid sinus / aortic arch stretch afferents → NTS → CVLM (inhibitory
        # interneuron) → RVLM (tonic sympathetic driver) → IML. The CVLM→RVLM
        # sign inversion is the required negative-feedback step: rising pressure
        # excites the CVLM, which silences the RVLM's tonic drive to the
        # sympathetic preganglionic column, lowering blood pressure.
        self._bi("Baroreceptors", "NTS",
                 "Baroreceptor Afferents (CN IX Carotid Sinus / CN X Aortic Arch)",
                 sign=+1, nt="Glutamate")
        self._bi("NTS", "CVLM",
                 "Baroreflex — Solitario-CVLM Excitation", sign=+1, nt="Glutamate")
        self._bi("CVLM", "RVLM",
                 "Baroreflex — CVLM Inhibition of RVLM",   sign=-1, nt="GABA")
        self._bi("RVLM", "IML",
                 "Bulbospinal Sympathoexcitatory Pathway", sign=+1, nt="Glutamate")

        # ── Chemoreflex / respiratory drive ───────────────────────────────────
        # Carotid-body chemoreceptors → NTS → medullary respiratory rhythm
        # generator → anterior horn (phrenic/intercostal motor neurons),
        # mirroring the baroreflex above but driving ventilation instead of
        # blood pressure. PAG provides volitional/defensive modulation
        # (breath-holding, vocalization) from its midline source.
        self._bi("Chemoreceptors", "NTS",
                 "Chemoreceptor Afferents (CN IX Carotid Body / Central Medullary Sensors)",
                 sign=+1, nt="Glutamate")
        self._bi("NTS", "Respiratory_Center",
                 "Solitario-Respiratory Relay", sign=+1, nt="Glutamate")
        self._bi("Respiratory_Center", "Ant_Horn",
                 "Bulbospinal Respiratory Drive (Phrenic/Intercostal)", sign=+1, nt="Glutamate")
        self._from_m("PAG", "Respiratory_Center",
                     "Periaqueductal Respiratory Modulation (Vocalization/Defense)",
                     sign=0, nt="Glutamate")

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
        # Magnocellular PVN and Supraoptic axons both project directly to the
        # posterior pituitary (neurohypophysis) for systemic hormone release.
        self._to_m("PVN", "Post_Pituitary",
                   "Axonal Transport (ADH/Oxytocin)", sign=+1, nt="ADH")
        self._to_m("Supraoptic_Nuc", "Post_Pituitary",
                   "Axonal Transport (ADH/Oxytocin) — Supraoptic", sign=+1, nt="ADH")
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
        # Gustatory relay: NTS → VPM thalamus → Insula (anatomically correct
        # thalamic relay). Thal_VPM is a real bilateral nucleus (built in
        # build_sensory_and_pain_systems / build_trigeminal_pathway), so the
        # ipsilateral _bi helper is correct here — _to_m would treat it as
        # midline and spawn a bare "Thal_VPM" ghost node with no metadata
        # (it already projects onward to S1 and Vestibular_Ctx elsewhere, so
        # no extra downstream edge is needed to avoid a ghost sink).
        self._bi("NTS", "Thal_VPM", "NTS to VPM", sign=+1, nt="Glutamate")
        self._bi("Thal_VPM", "Insula", "VPM to Gustatory Cortex", sign=+1, nt="Glutamate")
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
        self.add_node_smart("PPN_LDT",          S, "Brainstem",    (12, 460, -35))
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

        # ── Pedunculopontine / Laterodorsal Tegmental Nuclei (cholinergic ARAS) ─
        # RF is midline, so bilateral PPN_LDT must converge via _to_m (not _bi,
        # which would create ghost RF_L/RF_R nodes).
        self._to_m("PPN_LDT", "RF",
                   "Cholinergic Ascending Arousal Input", sign=0, nt="ACh")
        self._to_m("PPN_LDT", "VTA",
                   "Cholinergic Drive to VTA (Reward Salience Gating)", sign=+1, nt="ACh")

        # ── Habenula efferents (afferent from Nuc_Accumbens wired in
        #    build_limbic_system, where Habenula is created) — lateral habenula
        #    drives the RMTg to net-inhibit dopaminergic and serotonergic tone.
        self._to_m("Habenula", "VTA",
                   "Habenulo-Tegmental Tract (Fasciculus Retroflexus; net inhibitory via RMTg)",
                   sign=-1, nt="Glutamate")
        self._to_m("Habenula", "Raphe",
                   "Habenulo-Raphe Projection (net inhibitory serotonergic modulation)",
                   sign=-1, nt="Glutamate")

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
        # VOR and postural outputs: Vestibular_Nuclei is bilateral, not midline,
        # so broadcasting from it with _from_m would spawn a bare "Vestibular_
        # Nuclei" ghost node with no metadata. The anatomically correct wiring
        # is wired with the right helpers elsewhere: the VOR path (bilateral
        # source → midline CN_III_VI_Nuclei) uses _to_m in
        # build_connectivity_patches, and the postural path (bilateral →
        # bilateral) uses _bi in build_functional_system_patches.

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
        # Jaw-jerk (masseter) reflex: the mesencephalic nucleus' jaw-spindle
        # afferents synapse monosynaptically onto the trigeminal motor nucleus
        # (built in build_cranial_motor_system), the only muscle-stretch reflex
        # arc entirely contained within a single CNS nucleus.
        self._bi("Trigeminal_Mes_Nuc", "Trigeminal_Motor_Nuc",
                 "Jaw-Jerk Reflex (Monosynaptic)", sign=+1, nt="Glutamate")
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
        # CN_III_VI_Nuclei is a real midline singleton (no _L/_R variant was
        # ever add_node_smart'd), so broadcasting from it must use _from_m.
        # Using _bi here would spawn ghost "CN_III_VI_Nuclei_L/_R" nodes with
        # no metadata, duplicating the real midline node — exactly the bug
        # class this project otherwise guards against.
        self.add_node_smart("Eye_Muscles", S, "Peripheral", (45, 580, 320))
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

        # PPN/LDT → TRN: thalamic cholinergic arousal gating. Added here (rather
        # than in build_aras_neuromodulators, where PPN_LDT is created) because
        # TRN does not exist until build_csf_and_gating_systems runs.
        self._bi("PPN_LDT", "TRN",
                 "Thalamic Cholinergic Arousal Drive", sign=0, nt="ACh")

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

    def build_atlas_v1_corrections(self):
        """
        Atlas version 1 (Stage 3 closure, user decisions of 2026-12-22).

        Every change is listed here, edge by edge, so the diff can be checked
        against the decision list. Evidence for each is in brain/provenance.py
        and brain_sim/STAGE3_CLOSURE_PACKAGE.md. Biological basis (CLAUDE.md):
        additions are type 1 (primate tracer anatomy, source per line);
        removals take out edges for which no source was found (they are
        recorded as "no source found", not as disproved).
        Must run last in the build order (after every node exists).
        """
        # ── D6: removals, no source found (10 connections, 20 directed edges) ──
        removals = []
        for side in ("_L", "_R"):
            removals += [
                # Vermis commissural joins: engineering bridge (type 3), no source
                ("Cerebellar_Ctx_Motor" + side, "Vermis"),
                ("Cerebellar_Ctx_Sensory" + side, "Vermis"),
                ("Vermis", "Cerebellar_Ctx_Motor" + side),
                ("Vermis", "Cerebellar_Ctx_Sensory" + side),
                # "Bridge A": intrathalamic VA<->VL coupling, no source
                ("Thal_VA" + side, "Thal_VL" + side),
                ("Thal_VL" + side, "Thal_VA" + side),
                # "Bridge B": Dentate<->TRN, no source
                ("Dentate" + side, "TRN" + side),
                ("TRN" + side, "Dentate" + side),
                # ARAS schematic coupling, no source (primate and rodent searches)
                ("Nuc_Basalis" + side, "RF"),
                # PFC -> basal forebrain: no supporting source; lateral part
                # contradicted (Ghashghaei & Barbas 2001)
                ("PFC" + side, "Nuc_Basalis" + side),
            ]
        for src, dst in removals:
            if not self.G.has_edge(src, dst):
                raise RuntimeError(f"atlas v1: edge to remove is missing: {src} -> {dst}")
            self.G.remove_edge(src, dst)
        # Nuc_Accumbens -> Habenula (U) is NOT removed: its replacement,
        # GPi -> Habenula, was skipped overnight as a conservative call. Its effect
        # is net excitatory in primate physiology (Hong & Hikosaka 2013, sign level
        # B; stimulation may recruit passing fibres), but its transmitter has not
        # been shown (Hong & Hikosaka 2008); rodent EP -> LHb terminals co-release
        # glutamate and GABA (Shabel et al. 2014). Open for the user's decision.

        # ── D1: corticostriatal inputs (type 1) ────────────────────────────────
        self._bi("PFC", "Caudate", "Corticostriatal — PFC to Caudate (Selemon & Goldman-Rakic 1985)",
                 sign=+1, nt="Glutamate")
        self._bi("PFC", "Putamen", "Corticostriatal — PFC to Putamen (Selemon & Goldman-Rakic 1985)",
                 sign=+1, nt="Glutamate")
        self._bi("OFC", "Caudate", "Corticostriatal — OFC to Caudate (Haber et al. 1995)",
                 sign=+1, nt="Glutamate")
        self._bi("OFC", "Nuc_Accumbens", "Corticostriatal — OFC to NAc core (Haber et al. 1995)",
                 sign=+1, nt="Glutamate")
        self._bi("Premotor_Ctx", "Putamen", "Corticostriatal — Premotor to Putamen (Takada et al. 1998)",
                 sign=+1, nt="Glutamate")
        self._bi("SMA", "Putamen", "Corticostriatal — SMA to Putamen (Takada et al. 1998)",
                 sign=+1, nt="Glutamate")

        # ── D2: basal ganglia loops (type 1) ───────────────────────────────────
        self._bi("Caudate", "SNr", "Striatonigral — Caudate to SNr (Hedreen & DeLong 1991)",
                 sign=-1, nt="GABA")
        self._bi("STN", "GPe", "Subthalamo-Pallidal Excitation to GPe (Sato et al. 2000)",
                 sign=+1, nt="Glutamate")
        self._bi("GPe", "GPi", "Pallido-Pallidal Inhibition GPe to GPi (Hazrati et al. 1990)",
                 sign=-1, nt="GABA")
        self._bi("SMA", "STN", "Hyperdirect — SMA to STN (Nambu et al. 1996)",
                 sign=+1, nt="Glutamate")
        self._bi("Nuc_Accumbens", "SNr", "Ventral Striatonigral — NAc to SNr (Lynd-Balta & Haber 1994)",
                 sign=-1, nt="GABA")
        self._bi("Nuc_Accumbens", "GPe", "Ventral Striatopallidal — NAc to GPe (Haber et al. 1990)",
                 sign=-1, nt="GABA")
        # D2 addition: closes the PFC loop (no other basal ganglia route back
        # to PFC exists in the atlas: GPi and SNr reach only Thal_VA -> M1/SMA)
        self._bi("SNr", "Thal_MD", "Nigrothalamic Output to MD (Ilinsky et al. 1985)",
                 sign=-1, nt="GABA")

        # ── D6: paired additions (type 1) ──────────────────────────────────────
        # Climbing fibres to the vermis (zone A; Brodal 1981). Bilateral olive ->
        # midline vermis, as the atlas models the vermis as one midline node.
        self._to_m("Inf_Olive", "Vermis", "Olivocerebellar Climbing Fibres to Vermis (Brodal 1981)",
                   sign=+1, nt="Glutamate")
        # Vermal Purkinje cells -> fastigial (medial) nucleus (Haines 1991)
        self._from_m("Vermis", "Interposed_Fastigial",
                     "Vermal Purkinje Projection to Fastigial Nucleus (Haines 1991)",
                     sign=-1, nt="GABA")
        # Orbitofrontal -> basal forebrain (Ghashghaei & Barbas 2001; Mesulam & Mufson 1984)
        self._bi("OFC", "Nuc_Basalis", "Orbitofrontal Input to Basal Forebrain (Ghashghaei & Barbas 2001)",
                 sign=+1, nt="Glutamate")

    def build_atlas_v2_corrections(self):
        """
        Atlas version 2 (Stage 4 branch, user decision of 2026-12-22, item 7).

        GPi -> Habenula is added as +1 (sign level B) and Nuc_Accumbens -> Habenula
        (level U, no source found) is removed. Biological basis, type 1:
        - existence: habenula HRP injections label rostral GPi in squirrel monkey
          (Parent et al. 1981); antidromically identified LHb-projecting
          "GPb" neurons in macaque (Hong & Hikosaka 2008);
        - sign: GPb/GPi stimulation excites LHb at short latency in macaque
          (Hong & Hikosaka 2013), level B; stimulation may also recruit passing
          fibres, and the transmitter is not shown in primates. Rodent
          entopeduncular -> LHb terminals co-release glutamate and GABA (Shabel et
          al. 2014, background). Transmitter is recorded as Glutamate (the net
          effect), labelled as such.
        Must run after build_atlas_v1_corrections.
        """
        for side in ("_L", "_R"):
            src, dst = "Nuc_Accumbens" + side, "Habenula" + side
            if not self.G.has_edge(src, dst):
                raise RuntimeError(f"atlas v2: edge to remove is missing: {src} -> {dst}")
            self.G.remove_edge(src, dst)
        self._bi("GPi", "Habenula",
                 "Pallidohabenular — GPi (GPb) to LHb, net excitatory (Hong & Hikosaka 2008, 2013); "
                 "transmitter not shown in primates",
                 sign=+1, nt="Glutamate")

    def build_cranial_motor_system(self):
        """
        Cranial nerve motor pathways: corticobulbar control of facial, tongue,
        and masticatory muscles.

        M1 projects bilaterally via the corticobulbar tract to CN VII (facial nucleus),
        CN XII (hypoglossal nucleus), and the CN V motor nucleus in the brainstem;
        each nucleus drives its peripheral muscle group via lower motor neuron efferents.
        """
        S = "Motor & Pyramidal"

        self.add_node_smart("Facial_Nuc_VII",    S, "Brainstem",  (18, 440, -60))
        self.add_node_smart("Hypoglossal_Nuc_XII", S, "Brainstem", (12, 340, -50))
        self.add_node_smart("Trigeminal_Motor_Nuc", S, "Brainstem", (22, 400, -55))
        self.add_node_smart("Facial_Muscles",    S, "Peripheral", (50, 700, 350))
        self.add_node_smart("Tongue_Muscles",    S, "Peripheral", (20, 650, 350))
        self.add_node_smart("Masticatory_Muscles", S, "Peripheral", (40, 680, 340))

        self._bi("M1",               "Facial_Nuc_VII",      "Corticobulbar Tract — CN VII",   sign=+1, nt="Glutamate")
        self._bi("Facial_Nuc_VII",   "Facial_Muscles",      "Peripheral Motor Output — CN VII", sign=+1, nt="ACh")
        self._bi("M1",               "Hypoglossal_Nuc_XII", "Corticobulbar Tract — CN XII",   sign=+1, nt="Glutamate")
        self._bi("Hypoglossal_Nuc_XII", "Tongue_Muscles",   "Peripheral Motor Output — CN XII", sign=+1, nt="ACh")
        self._bi("M1",               "Trigeminal_Motor_Nuc", "Corticobulbar Tract — CN V",    sign=+1, nt="Glutamate")
        self._bi("Trigeminal_Motor_Nuc", "Masticatory_Muscles", "Peripheral Motor Output — CN V", sign=+1, nt="ACh")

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
        "Masticatory_Muscles",
        # Endocrine / exocrine gland effectors
        "Thyroid", "Salivary_Glands", "Pineal_Gland",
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

