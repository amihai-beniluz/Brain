"""
Structural integrity tests for the CNS connectome graph.

The builder's own verify_*/validate_* methods are advisory (they print a report
but never fail the build), so a wiring regression — a ghost node from a
mismatched _bi/_to_m helper, a broken bilateral pair, a forbidden edge — could
previously only be caught by reading console output by hand. These tests turn
those same audits into hard pass/fail assertions.

Building the full graph is the expensive part, so it's done once per module
via a session-scoped fixture and shared across all tests.
"""
import networkx as nx
import pytest

from brain.builder import CnsGraphBuilder

BUILD_METHODS = [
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
]

# The basal ganglia are deliberately wired as two separate hemispheric islands
# (no interhemispheric commissure — see build_basal_ganglia's docstring). Every
# other functional system must consolidate into a single connected component.
EXPECTED_FRACTURED_SYSTEMS = {"Basal Ganglia"}


@pytest.fixture(scope="module")
def builder():
    b = CnsGraphBuilder()
    for name in BUILD_METHODS:
        getattr(b, name)()
    b.enforce_symmetry()
    b.assign_anatomical_positions()
    return b


def test_graph_is_fully_connected(builder):
    components = list(nx.connected_components(builder.G.to_undirected()))
    assert len(components) == 1, (
        f"Graph split into {len(components)} islands; expected a single "
        f"connected component."
    )


def test_no_bilateral_asymmetry(builder):
    asymmetric = builder.verify_symmetry()
    assert asymmetric == [], f"Asymmetric bilateral pairs: {asymmetric}"


def test_no_lopsided_edges(builder):
    mismatches = builder.verify_edge_symmetry()
    assert mismatches == [], f"Edges missing their symmetric counterpart: {mismatches}"


def test_no_forbidden_edges(builder):
    violations = builder.verify_no_forbidden_edges()
    assert violations == [], f"Anatomically forbidden edges present: {violations}"


def test_no_ghost_sinks(builder):
    orphans = builder.validate_graph_connectivity()
    assert orphans == [], f"Ghost-sink node(s) with no outgoing edge: {orphans}"


def test_every_node_has_metadata(builder):
    """Catches nodes created only as an implicit edge endpoint (add_edge auto-
    creates missing nodes with an empty attribute dict) rather than through
    add_node_smart — the exact bug class documented in build_connectivity_patches.

    Checking ``not a`` alone is insufficient: assign_anatomical_positions runs
    unconditionally over every node (ghosts included) before this test and
    back-fills x/y/z/fx/fy/fz, so a ghost's attribute dict is never actually
    empty by the time this assertion runs. Only add_node_smart ever sets
    ``label``, so its absence is what actually proves a node was never
    properly defined.
    """
    bare = [n for n, a in builder.G.nodes(data=True) if "label" not in a]
    assert bare == [], f"Node(s) never add_node_smart'd (no label): {bare}"


def test_system_connectivity(builder):
    results = builder.validate_system_connectivity()
    fractured = {name: comps for name, comps in results.items() if len(comps) > 1}
    assert set(fractured) == EXPECTED_FRACTURED_SYSTEMS, (
        f"Unexpected system fragmentation. Fractured systems: {sorted(fractured)}; "
        f"only {sorted(EXPECTED_FRACTURED_SYSTEMS)} are expected to split "
        f"(intentional — no interhemispheric basal-ganglia commissure)."
    )
