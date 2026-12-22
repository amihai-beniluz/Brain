"""Atlas version, fingerprints and provenance coverage (Stage 3 closure)."""
import os

import pytest

from brain.provenance import CORTICAL_PROVENANCE, PROVENANCE, REMOVED_V1
from brain.version import (ATLAS_VERSION, FINGERPRINTS, connection_key, edge_fingerprint,
                           graph_fingerprints)
from brain_sim.core import atlas_identity, build_full_atlas, build_sim_graph

ROOT = os.path.join(os.path.dirname(__file__), "..", "..")


@pytest.fixture(scope="module")
def sim():
    return build_sim_graph(verbose=False)


@pytest.fixture(scope="module")
def full():
    return build_full_atlas().G


def test_version_and_fingerprints_match(sim, full):
    fp = graph_fingerprints(full)
    fp["core"] = edge_fingerprint((e.src, e.dst, e.atlas_sign, e.neurotransmitter) for e in sim.edges)
    assert fp == FINGERPRINTS[ATLAS_VERSION]
    ident = atlas_identity(sim)
    assert ident["atlas_version"] == ATLAS_VERSION and ident["wiring"] == ident["core"]


def test_v1_counts(sim, full):
    assert ATLAS_VERSION == 1
    assert (full.number_of_nodes(), full.number_of_edges()) == (271, 533)
    assert (sim.n_regions, sim.n_edges) == (92, 237)


def test_every_core_connection_has_a_record(sim):
    keys = {connection_key(e.src, e.dst) for e in sim.edges}
    missing = sorted(k for k in keys if k not in PROVENANCE and k not in CORTICAL_PROVENANCE)
    assert not missing, missing
    assert not keys & set(REMOVED_V1), "a removed connection is still in the core"


def test_removed_edges_are_gone_and_kept_edge_stays(full):
    for k in REMOVED_V1:
        src, rest = k.split("->")
        dst, kind = rest.split("|")
        for s, d in full.edges():
            assert connection_key(s, d) != k, f"{s}->{d} should be removed"
    assert full.has_edge("Nuc_Accumbens_L", "Habenula_L"), "kept open: GPi->Habenula sign unclear"
    assert not full.has_edge("GPi_L", "Habenula_L")


def test_no_core_region_lost_all_inputs_or_outputs(sim):
    G = sim.graph
    no_in = sorted(n for n in sim.regions if G.in_degree(n) == 0)
    no_out = sorted(n for n in sim.regions if G.out_degree(n) == 0)
    assert no_in == ["MGB_L", "MGB_R"], no_in   # input relays, as in v0
    assert no_out == [], no_out


def test_committed_html_carries_current_fingerprint(full):
    with open(os.path.join(ROOT, "cns_complete_atlas.html"), encoding="utf-8") as fh:
        head = fh.readline()
    fp = graph_fingerprints(full)
    assert f"atlas_version={ATLAS_VERSION}" in head and fp["full"] in head


# ── atlas version 0 stays buildable (Stage 4 original-wiring arm; v0 checkpoints) ──
@pytest.fixture(scope="module")
def sim_v0():
    return build_sim_graph(verbose=False, version=0)


def test_v0_reproduces_its_fingerprints(sim_v0):
    full0 = build_full_atlas(0).G
    fp = graph_fingerprints(full0)
    fp["core"] = edge_fingerprint((e.src, e.dst, e.atlas_sign, e.neurotransmitter) for e in sim_v0.edges)
    assert fp == FINGERPRINTS[0]
    assert (full0.number_of_edges(), sim_v0.n_regions, sim_v0.n_edges) == (521, 92, 225)
    assert sum(e.sign != e.atlas_sign for e in sim_v0.edges) == 12
    assert atlas_identity(sim_v0)["atlas_version"] == 0


def test_v0_pathmatched_shuffle_reproduces_the_feasibility_table(sim_v0):
    from brain_sim.core import TERMINAL_REGIONS, shuffle_sim_graph
    pm0 = shuffle_sim_graph(sim_v0, seed=0, match_paths=True)
    inner = lambda g: {(e.src, e.dst) for e in g.edges
                       if e.src not in TERMINAL_REGIONS and e.dst not in TERMINAL_REGIONS}
    assert len(inner(sim_v0) & inner(pm0)) == 25 and pm0.graph.graph["swaps"] == 1890
    assert pm0.graph.graph["atlas_version"] == 0


@pytest.mark.parametrize("name", ["a6_s2.pt", "stage1/reserve/atlas_s0.pt", "stage1/reserve/pm_s0.pt"])
def test_v0_checkpoints_still_load(name):
    from brain_sim.run import load_checkpoint
    path = os.path.join(ROOT, "brain_sim", "_runs", name)
    if not os.path.exists(path):
        pytest.skip(f"{name} not on this machine (runs are gitignored)")
    model, ckpt = load_checkpoint(path)
    assert model.sim.graph.graph["atlas_version"] == 0
