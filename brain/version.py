"""
Atlas version and fingerprints (Stage 3).

The fingerprint of an edge set is the sha256 of the compact JSON of the sorted
list of [src, dst, atlas sign, neurotransmitter]; the node fingerprint is the
sha256 of the sorted list of [node, region, group]. Version 0 is the atlas every
Stage 0-2 checkpoint was trained on (recorded in HANDOFF before Stage 3 work);
version 1 applies the Stage 3 closure decisions (builder.build_atlas_v1_corrections);
version 2 adds GPi -> Habenula and removes NAc -> Habenula (Stage 4 branch,
builder.build_atlas_v2_corrections).
"""
import hashlib
import json
from typing import Dict, Iterable

ATLAS_VERSION = 2

# Expected fingerprints per version: full atlas edges, simulation-core edges, atlas nodes.
FINGERPRINTS: Dict[int, Dict[str, str]] = {
    0: {"full": "641740a0e9705a54daa2a480bdc8a4b0be1198e690d958d24fabbbae73dbca1a",
        "core": "2e61cd5c17ca9e0731eac549eadd1980d4d1aadab44d5d16df64cada9a3398b9",
        "nodes": "7303a74e0c720d9ccb04518ea0ebf65fab68e233f30448c707ce6d1bd3e8c591"},
    1: {"full": "63c451a14af31c76d9d31654ef56e4625a37337e9c8364dd6275afa8046629b2",
        "core": "7c08395aa532c31c2387109789669683298284b7e65022e70ae957d49d9ee2f7",
        "nodes": "7303a74e0c720d9ccb04518ea0ebf65fab68e233f30448c707ce6d1bd3e8c591"},
    2: {"full": "7ac67cc2c84e0df6a2e53b7d25874ce919e7f08be51d187105443e9a1f1c81ae",
        "core": "49dbe6888e71191fecb10db106ebde658d4cb4656a3a34fbe591b5e80ee30696",
        "nodes": "7303a74e0c720d9ccb04518ea0ebf65fab68e233f30448c707ce6d1bd3e8c591"},
}


def _sha(rows) -> str:
    return hashlib.sha256(json.dumps(sorted(rows), separators=(",", ":")).encode()).hexdigest()


def edge_fingerprint(edges: Iterable) -> str:
    """edges: iterable of (src, dst, atlas_sign, neurotransmitter)."""
    return _sha([[s, d, int(sg), nt] for s, d, sg, nt in edges])


def graph_fingerprints(G) -> Dict[str, str]:
    """Full-atlas edge and node fingerprints of a built atlas graph."""
    full = edge_fingerprint((s, d, a.get("sign", 0), a.get("neurotransmitter", "Unknown"))
                            for s, d, a in G.edges(data=True))
    nodes = _sha([[n, a.get("region"), a.get("group")] for n, a in G.nodes(data=True)])
    return {"full": full, "nodes": nodes}


def connection_key(src: str, dst: str) -> str:
    """Provenance key of a directed node edge: base names and kind (same, cross or mid)."""
    import re
    side = lambda n: (re.search(r"_(L|R)$", n) or [None, None])[1]
    base = lambda n: re.sub(r"_(L|R)$", "", n)
    a, b = side(src), side(dst)
    kind = "mid" if a is None or b is None else ("same" if a == b else "cross")
    return f"{base(src)}->{base(dst)}|{kind}"
