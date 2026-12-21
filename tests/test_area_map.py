"""Structural checks on the Stage 3 region-to-area matching table (brain/area_map.py)."""
from collections import Counter

from brain import area_map as am
from brain_sim.core import build_sim_graph


def _base(n):
    return n[:-2] if n[-2:] in ("_L", "_R") else n


def _all_assigned():
    out = []
    for areas, _src, _note in am.CORTICAL_AREA_MAP.values():
        out += list(areas)
    for areas in am.NONCORE_AREA_MAP.values():
        out += list(areas)
    for areas, _reason in am.UNMATCHED_AREAS.values():
        out += list(areas)
    return out


def test_markov_has_91_distinct_areas():
    assert len(am.MARKOV_AREAS) == 91
    assert len(set(am.MARKOV_AREAS)) == 91


def test_every_area_accounted_for_exactly_once():
    assigned = _all_assigned()
    dup = [a for a, n in Counter(assigned).items() if n > 1]
    assert not dup, f"areas in more than one place: {dup}"
    assert set(assigned) == set(am.MARKOV_AREAS)


def test_every_core_region_has_a_row_and_sources_exist():
    core = {_base(r) for r in build_sim_graph(verbose=False).regions}
    rows = set(am.CORTICAL_AREA_MAP) | set(am.SUBCORTICAL_NAME_MAP)
    assert core == rows, (core - rows, rows - core)
    for region, (_areas, srcs, _note) in am.CORTICAL_AREA_MAP.items():
        assert srcs and all(s in am.SOURCES for s in srcs), region
    for region, (_names, conf, srcs, _note) in am.SUBCORTICAL_NAME_MAP.items():
        assert conf in ("A", "B", "C"), region
        assert srcs and all(s in am.SOURCES for s in srcs), region


def test_noncore_regions_exist_in_atlas_and_are_not_core():
    from brain_sim.core import build_full_atlas
    atlas = {_base(n) for n in build_full_atlas().G.nodes}
    core = {_base(r) for r in build_sim_graph(verbose=False).regions}
    for region in am.NONCORE_AREA_MAP:
        assert region in atlas and region not in core, region


def test_confidence_levels_and_judgement_sets_agree():
    for region, (areas, _s, _n) in am.CORTICAL_AREA_MAP.items():
        assert set(areas.values()) <= {"A", "B", "C"}, region
        c_areas = {a for a, c in areas.items() if c == "C"}
        assert c_areas == set(am.JUDGEMENT_AREAS.get(region, ())), region
    assert set(am.SENSITIVITY_SET) == {"PFC", "Temporal_Assoc", "Parietal_Assoc"}


def test_every_source_key_is_used():
    used = set()
    for _a, srcs, _n in am.CORTICAL_AREA_MAP.values():
        used |= set(srcs)
    for _nm, _c, srcs, _n in am.SUBCORTICAL_NAME_MAP.values():
        used |= set(srcs)
    unused = set(am.SOURCES) - used - {"Markov2014JCN"}  # names source, cited in the module text
    assert not unused, unused


def test_definitional_edges_are_core_edges():
    s = build_sim_graph(verbose=False)
    core = {(_base(e.src), _base(e.dst)) for e in s.edges}
    for edge in am.DEFINITIONAL_EDGES:
        assert edge in core, edge
