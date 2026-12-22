"""
Atlas → simulation graph.

Builds the full CNS connectome in memory with exactly the pipeline order used by
``brain/__main__.py``, then reduces it to the sub-network this simulation stage
actually needs:

1. **Keep** cortex, thalamus, basal ganglia, limbic, cerebellum and the
   neuromodulatory nuclei. **Drop** muscles, organs, ventricles, spinal cord,
   the olfactory system, and ``Thal_VPM``/``Thal_VPL``.
2. **Keep only regions that lie on a directed path from a sensory relay
   (``LGB``/``MGB``) to primary motor cortex (``M1``)** — i.e. the intersection
   of "reachable from a thalamic input relay" and "can reach M1". Anything that
   cannot carry the stimulus towards the motor output is dead weight for a
   sensory→motor task.

Atlas node ids are preserved verbatim (``"PFC_L"`` stays ``"PFC_L"``) so that a
recording made here can be dropped straight onto the 3-D atlas later.

The HTML export is never touched: nothing here calls ``generate_interactive_html``.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Sequence, Tuple

import networkx as nx

from brain.builder import CnsGraphBuilder

# ── Build order, copied from brain/__main__.py:main() ─────────────────────────
# Kept as data (not a call into __main__) so that importing this module can
# never trigger the HTML export that ``python -m brain`` performs.
BUILD_METHODS: Tuple[str, ...] = (
    "build_visual_pathway_bilateral",
    "build_auditory_pipeline",
    "build_motor_pipeline",
    "build_somatosensory_pipeline",
    "build_limbic_system",
    "build_higher_cortical_areas",
    "build_basal_ganglia",
    "build_cerebellar_system",
    "build_autonomic_endocrine_system",
    "build_aras_neuromodulators",
    "build_sensory_and_pain_systems",
    "build_spinothalamic_pathway",
    "build_csf_and_gating_systems",
    "build_cranial_motor_system",
    "build_trigeminal_pathway",
    "build_connectivity_patches",
    "build_functional_system_patches",
    "build_atlas_v1_corrections",
    "build_atlas_v2_corrections",
)
# Version corrections, in order: version v applies the first v of these.
VERSION_METHODS = ("build_atlas_v1_corrections", "build_atlas_v2_corrections")

# ── Stage-1 pruning rules ─────────────────────────────────────────────────────
# Regions dropped wholesale. "Peripheral" is where the atlas parks every muscle,
# gland, visceral organ and sensory ganglion; Spinal_Cord and Ventricles are
# dropped by name in the brief.
DROP_REGIONS = frozenset({"Peripheral", "Spinal_Cord", "Ventricles"})

# The olfactory system ("smell") and the CSF plumbing live in their own groups.
DROP_GROUPS = frozenset({"Olfactory", "Ventricles"})

# Endocrine organs that the atlas files under Diencephalon rather than
# Peripheral, plus the two thalamic nuclei named explicitly in the brief.
DROP_NODES = frozenset({
    "Ant_Pituitary",
    "Post_Pituitary",
    "Pineal_Gland",
    "Thal_VPM_L",
    "Thal_VPM_R",
    "Thal_VPL_L",
    "Thal_VPL_R",
})

# Sensory entry points and the motor exit that define the retained path set.
VISUAL_INPUT_REGIONS: Tuple[str, ...] = ("LGB_L", "LGB_R")
AUDITORY_INPUT_REGIONS: Tuple[str, ...] = ("MGB_L", "MGB_R")
READOUT_REGIONS: Tuple[str, ...] = ("M1_L", "M1_R")


@dataclass(frozen=True)
class SimEdge:
    """One atlas tract, as the simulation sees it."""
    src: str
    dst: str
    sign: int             # simulation sign: +1 excite, -1 inhibit, 0 modulate
    atlas_sign: int       # sign exactly as stored in the atlas
    neurotransmitter: str
    label: str

    @property
    def key(self) -> str:
        """Stable id used in recordings: ``"PFC_L->M1_L"``."""
        return f"{self.src}->{self.dst}"


@dataclass
class SimGraph:
    """The pruned connectome plus the index bookkeeping the model needs."""
    graph: nx.DiGraph
    regions: List[str]
    edges: List[SimEdge]
    index: Dict[str, int] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not self.index:
            self.index = {r: i for i, r in enumerate(self.regions)}

    # ── convenience accessors ────────────────────────────────────────────────
    @property
    def n_regions(self) -> int:
        return len(self.regions)

    @property
    def n_edges(self) -> int:
        return len(self.edges)

    def idx(self, region: str) -> int:
        return self.index[region]

    def indices(self, regions: Sequence[str]) -> List[int]:
        return [self.index[r] for r in regions]

    def in_degree(self, region: str) -> int:
        return self.graph.in_degree(region)

    def group(self, region: str) -> str:
        return self.graph.nodes[region].get("group", "")

    def anatomical_region(self, region: str) -> str:
        return self.graph.nodes[region].get("region", "")

    def groups(self) -> Dict[str, List[str]]:
        """Functional group → member region ids, sorted."""
        out: Dict[str, List[str]] = {}
        for r in self.regions:
            out.setdefault(self.group(r), []).append(r)
        return {k: sorted(v) for k, v in sorted(out.items())}

    def summary(self) -> str:
        return (f"SimGraph: {self.n_regions} regions, {self.n_edges} edges "
                f"({sum(e.sign > 0 for e in self.edges)} excitatory, "
                f"{sum(e.sign < 0 for e in self.edges)} inhibitory, "
                f"{sum(e.sign == 0 for e in self.edges)} modulatory)")


def build_full_atlas(version: int = None) -> CnsGraphBuilder:
    """Run the ``brain`` build pipeline in memory. No file is written.

    ``version`` selects the atlas version (default: the current one). Version v
    applies the first v correction methods in VERSION_METHODS: version 0 is the
    pre-Stage-3 atlas (Stage 0-2 checkpoints and the Stage 4 original-wiring arm),
    version 1 the Stage 3 closure, version 2 the Stage 4 GPi -> Habenula change.
    """
    from brain.version import ATLAS_VERSION
    version = ATLAS_VERSION if version is None else int(version)
    if not 0 <= version <= len(VERSION_METHODS):
        raise ValueError(f"unknown atlas version {version}")
    skip = set(VERSION_METHODS[version:])
    methods = tuple(m for m in BUILD_METHODS if m not in skip)
    b = CnsGraphBuilder()
    for name in methods:
        getattr(b, name)()
    b.atlas_version = version
    # Same post-build steps main() performs before exporting; both are pure
    # graph operations (symmetry enforcement + coordinate assignment).
    b.enforce_symmetry()
    b.assign_anatomical_positions()
    return b


def _simulation_sign(atlas_sign: int, neurotransmitter: str) -> int:
    """
    Map an atlas sign onto the sign the simulation uses.

    The atlas labels a handful of glutamatergic tracts ``sign=0`` ("Modulatory")
    where the biology is plainly excitatory — glutamate is the brain's excitatory
    transmitter. Treating those as modulatory gain terms would silently delete
    real drive from the network, so the simulation promotes them to ``+1``.
    This re-interpretation is local to ``brain_sim``; the atlas is unchanged.
    """
    if atlas_sign == 0 and neurotransmitter == "Glutamate":
        return 1
    return atlas_sign


def build_sim_graph(verbose: bool = True, version: int = None) -> SimGraph:
    """Build the atlas (``version``, default current) and reduce it to the stage-1 simulation sub-network."""
    builder = build_full_atlas(version)
    G: nx.DiGraph = builder.G.copy()
    n_full, e_full = G.number_of_nodes(), G.number_of_edges()

    # ── step 1: drop the systems this stage does not simulate ────────────────
    drop = [
        n for n, d in G.nodes(data=True)
        if d.get("region") in DROP_REGIONS
        or d.get("group") in DROP_GROUPS
        or n in DROP_NODES
    ]
    G.remove_nodes_from(drop)
    n_kept, e_kept = G.number_of_nodes(), G.number_of_edges()

    # ── step 2: keep only what lies on an LGB/MGB → M1 path ──────────────────
    sources = [r for r in VISUAL_INPUT_REGIONS + AUDITORY_INPUT_REGIONS if r in G]
    targets = [r for r in READOUT_REGIONS if r in G]
    missing = ([r for r in VISUAL_INPUT_REGIONS + AUDITORY_INPUT_REGIONS if r not in G]
               + [r for r in READOUT_REGIONS if r not in G])
    if missing:
        raise RuntimeError(f"Atlas is missing required endpoint(s): {missing}")

    downstream = set(sources)
    for s in sources:
        downstream |= nx.descendants(G, s)
    upstream = set(targets)
    for t in targets:
        upstream |= nx.ancestors(G, t)

    on_path = downstream & upstream
    H: nx.DiGraph = G.subgraph(on_path).copy()

    regions = sorted(H.nodes())
    edges = []
    for src, dst, data in sorted(H.edges(data=True), key=lambda e: (e[0], e[1])):
        atlas_sign = int(data.get("sign", 0))
        nt = data.get("neurotransmitter", "Unknown")
        edges.append(SimEdge(
            src=src,
            dst=dst,
            sign=_simulation_sign(atlas_sign, nt),
            atlas_sign=atlas_sign,
            neurotransmitter=nt,
            label=data.get("label", ""),
        ))

    H.graph["atlas_version"] = builder.atlas_version
    sim = SimGraph(graph=H, regions=regions, edges=edges)

    if verbose:
        promoted = sum(1 for e in edges if e.sign != e.atlas_sign)
        print(f"[core] full atlas            : {n_full} regions, {e_full} edges")
        print(f"[core] after system pruning  : {n_kept} regions, {e_kept} edges "
              f"(dropped {len(drop)} nodes)")
        print(f"[core] on LGB/MGB -> M1 path : {sim.n_regions} regions, "
              f"{sim.n_edges} edges")
        print(f"[core] signs                 : "
              f"+1 {sum(e.sign > 0 for e in edges)} | "
              f"-1 {sum(e.sign < 0 for e in edges)} | "
              f" 0 {sum(e.sign == 0 for e in edges)}  "
              f"({promoted} sign-0 Glutamate tracts promoted to +1)")

    return sim


def atlas_identity(sim: "SimGraph" = None) -> Dict:
    """Atlas version and fingerprints, for checkpoints and run metadata.

    ``sim`` is the simulation core actually used (atlas or shuffled); its edge
    fingerprint is stored as ``wiring``. ``core`` is the unshuffled atlas core.
    """
    from brain.version import ATLAS_VERSION, edge_fingerprint, graph_fingerprints
    version = ATLAS_VERSION if sim is None else sim.graph.graph.get("atlas_version", ATLAS_VERSION)
    atlas_sim = build_sim_graph(verbose=False, version=version)
    full = graph_fingerprints(build_full_atlas(version).G)
    fp = lambda g: edge_fingerprint((e.src, e.dst, e.atlas_sign, e.neurotransmitter) for e in g.edges)
    out = {"atlas_version": version, "full": full["full"], "nodes": full["nodes"],
           "core": fp(atlas_sim)}
    if sim is not None:
        out["wiring"] = fp(sim)
    return out


# ── shuffled-wiring control (stage 0) ─────────────────────────────────────────
def on_input_to_m1_path(graph: nx.DiGraph) -> bool:
    """True if every node lies on a directed LGB/MGB -> M1 path (the pruning rule)."""
    sources = [r for r in VISUAL_INPUT_REGIONS + AUDITORY_INPUT_REGIONS if r in graph]
    targets = [r for r in READOUT_REGIONS if r in graph]
    down, up = set(sources), set(targets)
    for s in sources:
        down |= nx.descendants(graph, s)
    for t in targets:
        up |= nx.ancestors(graph, t)
    return set(graph.nodes()) <= (down & up)


TERMINAL_REGIONS = frozenset(VISUAL_INPUT_REGIONS + AUDITORY_INPUT_REGIONS
                             + READOUT_REGIONS)


def shuffle_sim_graph(sim: SimGraph, seed: int, swaps_per_edge: int = 10,
                      max_restarts: int = 100,
                      frozen: frozenset = TERMINAL_REGIONS,
                      match_paths: bool = False,
                      max_proposals: int = 200_000) -> SimGraph:
    """
    Degree- and sign-preserving random rewiring of ``sim`` (shuffled-wiring
    control).

    Directed double-edge swaps ``a->b, c->d  =>  a->d, c->b`` are made only
    between edges of the same simulation sign, so every region keeps its in-
    and out-degree *per sign class* (excitatory / inhibitory / modulatory).
    That implies the same total in/out degree, the same number of edges (and
    so the same number of weights), and the same sign multiset. Swaps that
    would create a self-loop or a duplicate edge are rejected. Each edge keeps
    its neurotransmitter and label (they travel with its sign).

    Every edge into or out of a ``frozen`` region (default: the input relays
    LGB, MGB and the readout M1) is kept exactly as in the atlas; only the
    interior edges are swapped, and a swap of two interior edges only creates
    interior edges, so how the senses enter and how M1 is driven are
    unchanged. Regions and their order are unchanged. The result must satisfy the same rule the atlas pruning
    enforces: every region on a directed LGB/MGB -> M1 path. A draw that fails
    it is discarded and the swap chain restarts (sub-seed ``seed*1000+k``), as
    is a draw that completed fewer than ``swaps_per_edge * n_edges`` swaps;
    the number of restarts is stored on the graph (``graph.graph``).
    Deterministic in ``seed``.

    ``match_paths=True`` (the Stage 1 standard control) instead runs the
    constrained chain of :func:`_path_matched_shuffle`, which also keeps the
    atlas path lengths (:func:`meets_path_rule`).
    """
    import random
    if match_paths:
        return _path_matched_shuffle(sim, seed, swaps_per_edge, frozen, max_proposals)
    base = [(e.src, e.dst, e) for e in sim.edges]
    for k in range(max_restarts):
        rng = random.Random(seed * 1000 + k)
        edges = [[s, d, e] for s, d, e in base]
        present = {(s, d) for s, d, _ in edges}
        by_sign: Dict[int, List[int]] = {}
        movable = [i for i, (s_, d_, _) in enumerate(edges)
                   if s_ not in frozen and d_ not in frozen]
        for i in movable:
            by_sign.setdefault(edges[i][2].sign, []).append(i)
        target = swaps_per_edge * len(movable)
        done = tries = 0
        while done < target and tries < 50 * target:
            tries += 1
            i = movable[rng.randrange(len(movable))]
            pool = by_sign[edges[i][2].sign]
            j = pool[rng.randrange(len(pool))]
            a, b = edges[i][0], edges[i][1]
            c, d = edges[j][0], edges[j][1]
            if i == j or a == d or c == b or (a, d) in present or (c, b) in present:
                continue
            present -= {(a, b), (c, d)}
            present |= {(a, d), (c, b)}
            edges[i][1], edges[j][1] = d, b
            done += 1
        H = nx.DiGraph()
        H.add_nodes_from(sim.graph.nodes(data=True))
        for s_, d_, e in edges:
            H.add_edge(s_, d_, sign=e.atlas_sign, neurotransmitter=e.neurotransmitter,
                       label=e.label)
        if done < target or not on_input_to_m1_path(H):
            continue        # too few swaps, or the on-path rule broke: redraw
        H.graph.update({"wiring": "shuffled", "wiring_seed": seed,
                        "atlas_version": sim.graph.graph.get("atlas_version"),
                        "frozen": sorted(frozen),
                        "restarts": k, "swaps": done})
        new_edges = [SimEdge(src=s_, dst=d_, sign=e.sign, atlas_sign=e.atlas_sign,
                             neurotransmitter=e.neurotransmitter, label=e.label)
                     for s_, d_, e in sorted(edges, key=lambda t: (t[0], t[1]))]
        return SimGraph(graph=H, regions=list(sim.regions), edges=new_edges)
    raise RuntimeError(f"no valid shuffle for seed {seed} in {max_restarts} restarts")


# ── path-length-matched shuffle (stage 1 standard control) ───────────────────
PATH_RULE_TOL = 0.15


def path_metrics(graph: nx.DiGraph, regions: Sequence[str]) -> Dict[str, float]:
    """
    Path-length summary of a wiring, against the input relays and M1:

    ``min`` / ``mean``  shortest path over the 4x2 (LGB/MGB) -> M1 pairs;
    ``hin``             mean over regions of the hop count from the nearest relay;
    ``hout``            mean over regions of the hop count to the nearest M1;
    ``rec``             reciprocity.
    """
    import statistics as st
    srcs = [r for r in VISUAL_INPUT_REGIONS + AUDITORY_INPUT_REGIONS if r in graph]
    dsts = [r for r in READOUT_REGIONS if r in graph]
    d_in: Dict[str, int] = {}
    for s in srcs:
        for r, d in nx.single_source_shortest_path_length(graph, s).items():
            d_in[r] = min(d, d_in.get(r, 99))
    rev = graph.reverse(copy=False)
    d_out: Dict[str, int] = {}
    for t in dsts:
        for r, d in nx.single_source_shortest_path_length(rev, t).items():
            d_out[r] = min(d, d_out.get(r, 99))
    pair = []
    for s in srcs:
        lengths = nx.single_source_shortest_path_length(graph, s)
        pair += [lengths.get(t, 99) for t in dsts]
    return dict(min=min(pair), mean=st.mean(pair),
                hin=st.mean(d_in[r] for r in regions if r in d_in),
                hout=st.mean(d_out[r] for r in regions if r in d_out),
                rec=nx.reciprocity(graph))


def meets_path_rule(m: Dict[str, float], atlas: Dict[str, float],
                    tol: float = PATH_RULE_TOL) -> bool:
    """The Stage 1 rule: same min in->M1, mean in->M1 and hops-from-in within tol."""
    return (m["min"] == atlas["min"] and abs(m["mean"] - atlas["mean"]) <= tol
            and abs(m["hin"] - atlas["hin"]) <= tol)


def _path_matched_shuffle(sim: SimGraph, seed: int, swaps_per_edge: int,
                          frozen: frozenset, max_proposals: int) -> SimGraph:
    """
    Constrained chain from the atlas: the same degree- and sign-preserving
    interior swaps as the plain shuffle, each accepted only if the on-path rule
    and the path rule (:func:`meets_path_rule`, against the atlas's own
    unrounded values) still hold, until ``swaps_per_edge`` accepted swaps per
    interior edge. Same proposal stream as
    ``scripts/pathmatch_feasibility.py`` (``random.Random(seed)``), so the
    seeds reproduce its table. No restarts: a seed that does not reach the
    target raises, and that is reported before training.
    """
    import random
    atlas = path_metrics(sim.graph, sim.regions)
    rng = random.Random(seed)
    edges = [[e.src, e.dst, e] for e in sim.edges]
    present = {(s, d) for s, d, _ in edges}
    movable = [i for i, (s_, d_, _) in enumerate(edges)
               if s_ not in frozen and d_ not in frozen]
    by_sign: Dict[int, List[int]] = {}
    for i in movable:
        by_sign.setdefault(edges[i][2].sign, []).append(i)
    target = swaps_per_edge * len(movable)

    def as_graph() -> nx.DiGraph:
        g = nx.DiGraph()
        g.add_nodes_from(sim.regions)
        g.add_edges_from((s_, d_) for s_, d_, _ in edges)
        return g

    accepted = proposals = valid = 0
    while accepted < target and proposals < max_proposals:
        proposals += 1
        i = movable[rng.randrange(len(movable))]
        pool = by_sign[edges[i][2].sign]
        j = pool[rng.randrange(len(pool))]
        a, b = edges[i][0], edges[i][1]
        c, d = edges[j][0], edges[j][1]
        if i == j or a == d or c == b or (a, d) in present or (c, b) in present:
            continue
        valid += 1
        edges[i][1], edges[j][1] = d, b
        g = as_graph()
        if on_input_to_m1_path(g) and meets_path_rule(path_metrics(g, sim.regions), atlas):
            present -= {(a, b), (c, d)}
            present |= {(a, d), (c, b)}
            accepted += 1
        else:
            edges[i][1], edges[j][1] = b, d
    if accepted < target:
        raise RuntimeError(f"path-matched shuffle, seed {seed}: only {accepted} of "
                           f"{target} swaps accepted in {max_proposals} proposals")
    H = nx.DiGraph()
    H.add_nodes_from(sim.graph.nodes(data=True))
    for s_, d_, e in edges:
        H.add_edge(s_, d_, sign=e.atlas_sign, neurotransmitter=e.neurotransmitter,
                   label=e.label)
    m = path_metrics(H, sim.regions)
    assert on_input_to_m1_path(H) and meets_path_rule(m, atlas)
    atlas_pairs = {(e.src, e.dst) for e in sim.edges}
    kept = sum((edges[i][0], edges[i][1]) in atlas_pairs for i in movable)
    H.graph.update({"wiring": "shuffled", "wiring_seed": seed, "match_paths": True,
                    "atlas_version": sim.graph.graph.get("atlas_version"),
                    "frozen": sorted(frozen), "restarts": 0, "swaps": accepted,
                    "proposals": proposals, "valid_proposals": valid,
                    "interior_kept": kept, "interior_edges": len(movable),
                    "path_metrics": m})
    new_edges = [SimEdge(src=s_, dst=d_, sign=e.sign, atlas_sign=e.atlas_sign,
                         neurotransmitter=e.neurotransmitter, label=e.label)
                 for s_, d_, e in sorted(edges, key=lambda t: (t[0], t[1]))]
    return SimGraph(graph=H, regions=list(sim.regions), edges=new_edges)


if __name__ == "__main__":  # pragma: no cover - manual inspection helper
    g = build_sim_graph()
    print()
    for grp, members in g.groups().items():
        print(f"  {grp:<22} {len(members):>3}  {', '.join(members)}")
