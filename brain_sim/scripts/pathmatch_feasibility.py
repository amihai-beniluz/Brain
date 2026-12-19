"""Feasibility check (no training, no library change): can a degree- and sign-preserving
interior shuffle also match the atlas path lengths?  Rule proposed for Stage 1:
  min in->M1 == atlas (4); |mean in->M1 - atlas| <= 0.15; |hops from in - atlas| <= 0.15.
Constrained chain: start from the atlas, propose the same swaps as shuffle_sim_graph,
accept only if the rule and the on-path rule still hold. Report rewiring achieved."""
import random, statistics as st, sys, time
import networkx as nx
sys.path.insert(0, __import__("os").path.join(__import__("os").path.dirname(__file__), "..", ".."))
from brain_sim.core import build_sim_graph, on_input_to_m1_path, TERMINAL_REGIONS, shuffle_sim_graph

SRC = ["LGB_L", "LGB_R", "MGB_L", "MGB_R"]; DST = ["M1_L", "M1_R"]
TOL = 0.15


def metrics(G, regions):
    d_in = {}
    for s in SRC:
        for r, d in nx.single_source_shortest_path_length(G, s).items():
            d_in[r] = min(d, d_in.get(r, 99))
    R = G.reverse(copy=False)
    d_out = {}
    for t in DST:
        for r, d in nx.single_source_shortest_path_length(R, t).items():
            d_out[r] = min(d, d_out.get(r, 99))
    pair = []
    for s in SRC:
        L = nx.single_source_shortest_path_length(G, s)
        pair += [L.get(t, 99) for t in DST]
    return dict(min=min(pair), mean=st.mean(pair),
                hin=st.mean(d_in[r] for r in regions if r in d_in),
                hout=st.mean(d_out[r] for r in regions if r in d_out),
                rec=nx.reciprocity(G))


def ok(m, a):
    return m["min"] == a["min"] and abs(m["mean"] - a["mean"]) <= TOL and abs(m["hin"] - a["hin"]) <= TOL


def graph(regions, edges):
    G = nx.DiGraph(); G.add_nodes_from(regions); G.add_edges_from((s, d) for s, d, _ in edges); return G


def run(sim, seed, a, target_per_edge=10, max_props=200000):
    rng = random.Random(seed)
    edges = [[e.src, e.dst, e.sign] for e in sim.edges]
    present = {(s, d) for s, d, _ in edges}
    movable = [i for i, (s, d, _) in enumerate(edges) if s not in TERMINAL_REGIONS and d not in TERMINAL_REGIONS]
    by_sign = {}
    for i in movable: by_sign.setdefault(edges[i][2], []).append(i)
    target = target_per_edge * len(movable)
    acc = props = valid = 0
    while acc < target and props < max_props:
        props += 1
        i = movable[rng.randrange(len(movable))]; pool = by_sign[edges[i][2]]; j = pool[rng.randrange(len(pool))]
        a_, b = edges[i][0], edges[i][1]; c, d = edges[j][0], edges[j][1]
        if i == j or a_ == d or c == b or (a_, d) in present or (c, b) in present:
            continue
        valid += 1
        edges[i][1], edges[j][1] = d, b
        G = graph(sim.regions, edges)
        if on_input_to_m1_path(G) and ok(metrics(G, sim.regions), a):
            present -= {(a_, b), (c, d)}; present |= {(a_, d), (c, b)}; acc += 1
        else:
            edges[i][1], edges[j][1] = b, d
    G = graph(sim.regions, edges)
    atl = {(e.src, e.dst) for e in sim.edges}
    kept = sum((edges[i][0], edges[i][1]) in atl for i in movable)
    return dict(acc=acc, target=target, valid=valid, props=props, kept=kept, n=len(movable), m=metrics(G, sim.regions))


if __name__ == "__main__":
    sim = build_sim_graph(verbose=False)
    a = metrics(sim.graph, sim.regions)
    print(f"atlas (unrounded): mean in->M1 {a['mean']!r} hops from in {a['hin']!r}")
    print(f"atlas: min {a['min']} mean in->M1 {a['mean']:.2f} hops from in {a['hin']:.2f} hops to M1 {a['hout']:.2f} rec {a['rec']:.3f}")
    print("plain shuffles (current control) meeting the rule:",
          sum(ok(metrics(shuffle_sim_graph(sim, s).graph, sim.regions), a) for s in range(7)), "/ 7")
    print("seed  accepted/target  accept-rate(valid)  interior kept/189  min mean  hin  hout  rec   time")
    for s in range(7):
        t = time.time(); r = run(sim, s, a); m = r["m"]
        print(f"  {s}   {r['acc']:5d}/{r['target']}      {r['acc']/max(r['valid'],1):6.3f}          "
              f"{r['kept']:3d}/{r['n']} ({100*r['kept']/r['n']:.0f}%)   {m['min']}  {m['mean']:.2f} {m['hin']:.2f} {m['hout']:.2f} {m['rec']:.3f}  {time.time()-t:.0f}s",
              flush=True)
