"""
Self-contained 3-D HTML atlas export.

``HtmlExportMixin`` is mixed into ``CnsGraphBuilder``. It serialises the built graph
to JSON, pre-renders the legend/system markup, and substitutes everything into
``template.html`` (the page's HTML/CSS/JS, kept out of Python so it needs no brace
escaping). Placeholders in the template have the form ``__TMPL_<name>__``.
"""
import json
import re
from pathlib import Path

_TEMPLATE_PATH = Path(__file__).with_name("template.html")
_PLACEHOLDER_RE = re.compile(r"__TMPL_(\w+)__")


class HtmlExportMixin:
    def generate_interactive_html(self, filename="cns_complete_atlas.html"):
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
        from .provenance import CORTICAL_PROVENANCE, PROVENANCE
        from .version import ATLAS_VERSION, connection_key, graph_fingerprints

        def _evidence(s, d):
            # Stage 3 provenance for core connections (tooltip text); empty otherwise.
            r = PROVENANCE.get(connection_key(s, d)) or CORTICAL_PROVENANCE.get(connection_key(s, d))
            if not r:
                return ""
            ex = r["existence"] if r["existence"] in ("A", "B", "C", "U") else "not tested"
            src = f"{len(r['sources'])} source(s)" if "sources" in r else r.get("strength", "")
            return f" [Evidence: existence {ex}, sign {r['sign_level']}; {r['outcome']}; {src}]"

        links_data = [
            {
                "source": s,
                "target": d,
                "label": a.get("label", ""),
                "description": a.get("description", "") + _evidence(s, d),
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

        # Substitute the pre-rendered values into template.html. A single regex pass
        # keeps inserted JSON from being re-scanned for further placeholders.
        substitutions = {
            "graph_json": graph_json,
            "nn": str(nn),
            "ne": str(ne),
            "brain_states_json": brain_states_json,
            "network_colors_json": network_colors_json,
            "network_order_json": network_order_json,
            "network_names_json": network_names_json,
            "network_legend_rows": network_legend_rows,
            "network_nodes_json": network_nodes_json,
            "network_descriptions_json": network_descriptions_json,
            "search_index": search_index,
            "systems_json": systems_json,
            "system_descriptions_json": system_descriptions_json,
            "system_buttons": system_buttons,
        }
        template = _TEMPLATE_PATH.read_text(encoding="utf-8")
        html = _PLACEHOLDER_RE.sub(lambda m: substitutions[m.group(1)], template)
        fp = graph_fingerprints(self.G)
        stamp = (f"<!-- atlas_version={ATLAS_VERSION} full_fingerprint={fp['full']} "
                 f"node_fingerprint={fp['nodes']} -->\n")
        html = stamp + html

        with open(filename, "w", encoding="utf-8") as f:
            f.write(html)
        print(f"[+] 3D Atlas '{filename}' written ({nn} nodes, {ne} edges).")
