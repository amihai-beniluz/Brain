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
