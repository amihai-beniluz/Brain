"""
Fast structural / initialisation tests for the simulation layer.

None of these train the network — the point is to catch the mistakes that would
otherwise only show up after a 1000-step run: a recording that references nodes
the atlas does not have, a weight whose sign contradicts the connectome, a
network that has already destroyed the stimulus by the time it reaches PFC, or
a lesion that does not actually silence anything.
"""
from __future__ import annotations

import json
import os
import tempfile

import pytest
import torch

from brain_sim.core import (DROP_GROUPS, DROP_NODES, DROP_REGIONS,
                            build_sim_graph)
from brain_sim.model import BrainRNN
from brain_sim.run import record_trial
from brain_sim.tasks import N_ITEMS, TaskBattery, accuracy

UNITS = 32
SEED = 0


@pytest.fixture(scope="module")
def sim():
    return build_sim_graph(verbose=False)


@pytest.fixture(scope="module")
def model(sim):
    torch.manual_seed(SEED)
    m = BrainRNN(sim, units=UNITS, seed=SEED)
    m.eval()
    return m


@pytest.fixture(scope="module")
def recording(sim, model):
    """One recorded trial, loaded back from JSON exactly as a viewer would."""
    with tempfile.TemporaryDirectory() as tmp:
        path = record_trial(model, task="recall", seed=3,
                            out=os.path.join(tmp, "rec.json"))
        with open(path) as fh:
            return json.load(fh)


# ── the pruned sub-network ───────────────────────────────────────────────────
def test_pruning_kept_and_dropped_the_right_systems(sim):
    for required in ("LGB_L", "LGB_R", "MGB_L", "MGB_R", "M1_L", "M1_R", "PFC_L"):
        assert required in sim.index, f"{required} was pruned away"
    for node, data in sim.graph.nodes(data=True):
        assert data.get("region") not in DROP_REGIONS, node
        assert data.get("group") not in DROP_GROUPS, node
        assert node not in DROP_NODES, node


def test_every_region_is_on_an_input_to_m1_path(sim):
    import networkx as nx
    sources = ["LGB_L", "LGB_R", "MGB_L", "MGB_R"]
    targets = ["M1_L", "M1_R"]
    for r in sim.regions:
        assert any(r == s or nx.has_path(sim.graph, s, r) for s in sources), \
            f"{r} is not reachable from any sensory relay"
        assert any(r == t or nx.has_path(sim.graph, r, t) for t in targets), \
            f"{r} cannot reach M1"


# ── requirement 1: recorded ids and edges all exist in the atlas ─────────────
def test_recorded_ids_and_edges_exist_in_the_atlas(recording):
    """
    The recording is checked against the *unpruned* atlas, not against the
    simulation's own sub-network: the whole point of keeping atlas node ids
    verbatim is that a recording can be laid over the real atlas later.
    """
    from brain_sim.core import build_full_atlas
    atlas = build_full_atlas().G

    assert recording["regions"], "recording has no regions"
    for region in recording["regions"]:
        assert region in atlas, f"recorded region {region!r} is not an atlas node"

    assert recording["edges"], "recording has no edges"
    for edge in recording["edges"]:
        assert atlas.has_edge(edge["src"], edge["dst"]), \
            f"recorded edge {edge['id']!r} is not an atlas edge"
        assert edge["id"] == f"{edge['src']}->{edge['dst']}"

    n_steps = recording["n_steps"]
    assert len(recording["rate"]) == n_steps
    assert len(recording["flow"]) == n_steps
    assert all(len(row) == len(recording["regions"]) for row in recording["rate"])
    assert all(len(row) == len(recording["edges"]) for row in recording["flow"])
    for phase in ("item", "delay", "probe", "go"):
        start, end = recording["events"][phase]
        assert 0 <= start < end <= n_steps, f"bad {phase} window"


# ── requirement 2: weight signs match the atlas ──────────────────────────────
def test_weight_signs_match_the_atlas(sim, model):
    """
    Excitatory tracts must never deliver a negative weight and inhibitory tracts
    must never deliver a positive one, whatever the learnable parameter does.
    Modulatory tracts are exempt: they are a gain, not drive.
    """
    W = model.effective_tract_weights().detach()
    atlas = sim.graph
    for i, edge in enumerate(sim.edges):
        block = W[i]
        atlas_sign = int(atlas.edges[edge.src, edge.dst]["sign"])
        assert edge.atlas_sign == atlas_sign, f"{edge.key} sign drifted from atlas"

        if edge.sign > 0:
            assert (block >= 0).all(), f"{edge.key} is excitatory but has negative weights"
        elif edge.sign < 0:
            assert (block <= 0).all(), f"{edge.key} is inhibitory but has positive weights"
        else:
            assert atlas_sign == 0, f"{edge.key} is modulatory but the atlas disagrees"


def test_only_sign_zero_glutamate_is_reinterpreted(sim):
    """The one licensed deviation from the atlas, and nothing else."""
    for edge in sim.edges:
        if edge.sign == edge.atlas_sign:
            continue
        assert (edge.atlas_sign, edge.neurotransmitter, edge.sign) == \
            (0, "Glutamate", 1), f"unexpected sign override on {edge.key}"
    # Atlas v0 had 12 such edges (8 vermis joins, 4 Thal_VA<->Thal_VL); all were
    # removed in atlas v1 (no source found), so the rule now matches nothing.
    from brain.version import ATLAS_VERSION
    promoted = sum(e.sign != e.atlas_sign for e in sim.edges)
    assert promoted == {0: 12, 1: 0, 2: 0}[ATLAS_VERSION], f"{promoted} promoted edges"


def test_signs_survive_a_gradient_step(sim):
    """A parameter pushed negative must not flip an excitatory tract's sign."""
    torch.manual_seed(SEED)
    m = BrainRNN(sim, units=UNITS, seed=SEED)
    with torch.no_grad():
        m.W_tract.mul_(-3.0)          # force every magnitude parameter negative
    W = m.effective_tract_weights().detach()
    for i, edge in enumerate(sim.edges):
        if edge.sign > 0:
            assert (W[i] >= 0).all(), f"{edge.key} flipped sign"
        elif edge.sign < 0:
            assert (W[i] <= 0).all(), f"{edge.key} flipped sign"


# ── requirement 3: item identity is decodable from PFC_L at init ─────────────
def _ridge_decode(X: torch.Tensor, y: torch.Tensor, n_classes: int) -> float:
    """Train a ridge decoder on the first half, score it on the second."""
    n_train = X.shape[0] // 2
    ones = torch.ones(X.shape[0], 1)
    Xd = torch.cat([X, ones], dim=1)
    Xtr, Xte = Xd[:n_train], Xd[n_train:]
    Ytr = torch.nn.functional.one_hot(y[:n_train], n_classes).float()
    gram = Xtr.T @ Xtr + 1e-2 * torch.eye(Xd.shape[1])
    W = torch.linalg.solve(gram, Xtr.T @ Ytr)
    return ((Xte @ W).argmax(dim=1) == y[n_train:]).float().mean().item()


@pytest.mark.parametrize("seed", [0, 1])
def test_item_identity_is_decodable_from_pfc_at_init(sim, seed):
    """
    With untrained weights the stimulus still has to *arrive*: if feed-forward
    inhibition or divisive normalisation were wrong the network would saturate
    and PFC_L would carry no information about which of the eight items is on
    screen. Decoded from the response window of ``now`` trials, where the item
    is visible throughout, so this measures propagation and not memory.
    """
    torch.manual_seed(seed)
    model = BrainRNN(sim, units=UNITS, seed=seed)
    model.eval()
    battery = TaskBattery()
    gen = torch.Generator().manual_seed(1000 + seed)
    batch = battery.sample(256, tasks=["now"], generator=gen, catch_fraction=0.0)

    with torch.no_grad():
        traces = model.region_rates(batch.visual, batch.auditory, ["PFC_L"])["PFC_L"]
    start, end = batch.events[0]["scored_on"], batch.events[0]["go_off"]
    X = traces[:, start:end, :].mean(dim=1)

    acc = _ridge_decode(X, batch.item, N_ITEMS)
    chance = 1.0 / N_ITEMS
    assert acc > 2 * chance, (
        f"PFC_L decoding {acc:.1%} is not clearly above chance {chance:.1%} - "
        f"the stimulus is not reaching prefrontal cortex at init"
    )


def test_network_does_not_saturate_at_init(sim, model):
    """The failure mode the two normalisers exist to prevent."""
    battery = TaskBattery()
    batch = battery.sample(8, generator=torch.Generator().manual_seed(5))
    with torch.no_grad():
        logits, rec = model(batch.visual, batch.auditory, record=True)
    rates = torch.tensor(rec.rates)
    assert torch.isfinite(logits).all(), "logits went non-finite"
    assert rates.max() < 10.0, f"rates blew up (max {rates.max():.2f})"
    assert rates.std() > 1e-3, "every unit collapsed to the same value"


# ── requirement 4: lesioned regions are silent ───────────────────────────────
def test_lesioned_regions_are_silent(sim, model):
    victims = ["PFC_L", "PFC_R", "Hippocampus_L", "VTA"]
    model.lesion(*victims)
    try:
        battery = TaskBattery()
        batch = battery.sample(4, generator=torch.Generator().manual_seed(11))
        with torch.no_grad():
            _, rec = model(batch.visual, batch.auditory, record=True)
        rates = torch.tensor(rec.rates)                # (steps, regions)
        for victim in victims:
            col = rates[:, sim.idx(victim)]
            assert float(col.abs().max()) == 0.0, f"{victim} still active"
        intact = [r for r in sim.regions if r not in victims]
        assert float(rates[:, [sim.idx(r) for r in intact]].abs().max()) > 0.0, \
            "lesion silenced the whole network, not just its targets"
    finally:
        model.heal()


def test_lesion_rejects_unknown_regions(model):
    with pytest.raises(KeyError):
        model.lesion("Not_A_Region")
    assert model.lesioned == [], "a failed lesion must not change the mask"


# ── task construction ────────────────────────────────────────────────────────
def test_trial_structure_matches_the_brief():
    battery = TaskBattery()
    batch = battery.sample(48, generator=torch.Generator().manual_seed(2))
    T = battery.timing
    assert (T.delay_min, T.delay_max) == (4, 30), "delays must be drawn from 4-30"
    for i, ev in enumerate(batch.events):
        delay = int(batch.delay[i])
        assert T.delay_min <= delay <= T.delay_max
        assert ev["item_off"] - ev["item_on"] == T.item == 6
        assert ev["delay_off"] - ev["delay_on"] == delay
        assert ev["probe_off"] - ev["probe_on"] == T.probe == 6
        if bool(batch.is_catch[i]):
            continue                      # checked by the catch-trial tests
        assert ev["go_off"] - ev["go_on"] == T.response == 14
        assert ev["scored_on"] - ev["go_on"] == T.response_unscored == 7
        # scored response window is the last 7 steps
        assert int(batch.post_mask[i].sum()) == 7
        # nothing is scored for the answer before "go"
        assert not bool(batch.post_mask[i, :ev["go_on"]].any())
        assert bool(batch.pre_mask[i, :ev["go_on"]].all())


def test_delays_cover_the_whole_four_to_thirty_range():
    """A uniform draw, not a narrow band dressed up as one."""
    battery = TaskBattery()
    batch = battery.sample(600, generator=torch.Generator().manual_seed(21))
    delays = batch.delay
    assert int(delays.min()) <= 5, f"shortest delay drawn was {int(delays.min())}"
    assert int(delays.max()) >= 29, f"longest delay drawn was {int(delays.max())}"
    assert 15.0 < float(delays.float().mean()) < 19.0, "draw is not uniform on 4-30"


def test_catch_trials_have_no_go_and_demand_silence_throughout():
    from brain_sim.tasks import GO_CHANNEL, SILENT
    battery = TaskBattery()
    batch = battery.sample(200, generator=torch.Generator().manual_seed(22))
    n_catch = int(batch.is_catch.sum())
    assert 0.10 * 200 <= n_catch <= 0.20 * 200, f"{n_catch}/200 catch trials"

    for i, ev in enumerate(batch.events):
        if not bool(batch.is_catch[i]):
            continue
        assert ev["go_on"] == -1 and ev["scored_on"] == -1
        # the "go" channel never fires
        assert float(batch.auditory[i, :, GO_CHANNEL].sum()) == 0.0
        # SILENT is the target for every step, and every step is scored
        assert bool((batch.target[i, :ev["go_off"]] == SILENT).all())
        assert bool(batch.pre_mask[i, :ev["go_off"]].all())
        assert int(batch.post_mask[i].sum()) == 0, "catch trials have no answer"
        assert int(batch.answer[i]) == SILENT


def test_catch_trials_are_scored_by_staying_silent():
    """catch_success must reward silence and punish a single spoken step."""
    from brain_sim.tasks import SILENT, catch_success
    battery = TaskBattery()
    batch = battery.sample(32, generator=torch.Generator().manual_seed(23))
    n_catch = int(batch.is_catch.sum())
    assert n_catch > 0

    silent = torch.full((batch.batch_size, batch.steps, 9), -5.0)
    silent[:, :, SILENT] = 5.0
    assert float(catch_success(silent, batch).mean()) == 1.0

    spoke = silent.clone()
    spoke[:, 3, SILENT] = -5.0          # one step of speech, on every trial
    spoke[:, 3, 0] = 5.0
    assert float(catch_success(spoke, batch).mean()) == 0.0


def test_accuracy_ignores_catch_trials():
    battery = TaskBattery()
    batch = battery.sample(32, generator=torch.Generator().manual_seed(24))
    perfect = torch.zeros(batch.batch_size, batch.steps, 9)
    for i in range(batch.batch_size):
        perfect[i, :, int(batch.answer[i])] = 10.0
    acc = accuracy(perfect, batch)
    assert float(acc[batch.is_catch].sum()) == 0.0, "catch trials must not score"
    assert float(acc[~batch.is_catch].mean()) == 1.0


def test_now_keeps_the_item_visible_and_recall_does_not():
    battery = TaskBattery()
    gen = torch.Generator().manual_seed(4)
    now = battery.sample(8, tasks=["now"], generator=gen, catch_fraction=0.0)
    recall = battery.sample(8, tasks=["recall"], generator=gen, catch_fraction=0.0)
    for i, ev in enumerate(now.events):
        assert now.visual[i, ev["go_on"]:ev["go_off"]].sum() > 0, \
            "now: item should stay visible while answering"
    for i, ev in enumerate(recall.events):
        assert recall.visual[i, ev["item_off"]:].sum() == 0, \
            "recall: item must disappear after the item phase"
        assert recall.answer[i] == recall.item[i]


def test_match_presents_a_second_item_in_the_probe_window():
    battery = TaskBattery()
    batch = battery.sample(32, tasks=["match"], generator=torch.Generator().manual_seed(6),
                           catch_fraction=0.0)
    seen_same, seen_diff = False, False
    for i, ev in enumerate(batch.events):
        probe = batch.visual[i, ev["probe_on"]:ev["probe_off"]]
        assert probe.sum() > 0, "match: probe window must show the second item"
        assert batch.visual[i, ev["delay_on"]:ev["delay_off"]].sum() == 0, \
            "match: nothing is shown during the delay"
        same = int(batch.item[i]) == int(batch.probe_item[i])
        assert int(batch.answer[i]) == (1 if same else 0)
        seen_same |= same
        seen_diff |= not same
    assert seen_same and seen_diff, "match trials should cover both answers"


def test_auditory_carries_cue_and_go_only():
    from brain_sim.tasks import CUE_CHANNEL, GO_CHANNEL, TASKS
    battery = TaskBattery()
    for task in TASKS:
        batch = battery.sample(4, tasks=[task],
                               generator=torch.Generator().manual_seed(8),
                               catch_fraction=0.0)
        for i, ev in enumerate(batch.events):
            aud = batch.auditory[i]
            assert aud[:ev["go_off"], CUE_CHANNEL[task]].all(), "cue must be on"
            assert aud[:ev["go_on"], GO_CHANNEL].sum() == 0, "go fired too early"
            assert aud[ev["go_on"]:ev["go_off"], GO_CHANNEL].all(), "go must be on"


# ── wiring of inputs and readout ─────────────────────────────────────────────
def test_sensory_inputs_and_readout_are_where_the_brief_says(model):
    assert model.visual_regions == ["LGB_L", "LGB_R"]
    assert model.auditory_regions == ["MGB_L", "MGB_R"]
    assert model.readout_regions == ["M1_L", "M1_R"]
    assert model.readout.in_features == 2 * UNITS


def test_no_dense_region_by_region_matrix(model):
    """Guards the index_add/bmm design against a regression into a dense N*N."""
    n, u = model.n_regions, model.units
    budget = (n * u) ** 2
    for name, p in model.named_parameters():
        assert p.numel() < budget / 4, f"{name} looks like a dense NxN matrix"
    assert model.W_tract.shape == (model.n_edges, u, u)
    assert model.W_rec.shape == (n, u, u)


# ── curriculum schedule (attempt 2 of the match fix) ─────────────────────────
def test_curriculum_widens_the_delay_range_and_ends_at_the_full_one():
    from brain_sim.run import curriculum_timing
    final = TaskBattery().timing
    first = curriculum_timing(1, 1000, final)
    mid = curriculum_timing(250, 1000, final)
    end = curriculum_timing(500, 1000, final)
    late = curriculum_timing(900, 1000, final)

    assert first.delay_min == final.delay_min, "the short end must never move"
    assert first.delay_max < mid.delay_max < end.delay_max, "range must widen"
    assert end.delay_max == final.delay_max, "must reach the full range"
    assert late.delay_max == final.delay_max, "and stay there"


# ── adaptation (attempt 3 of the match fix) ──────────────────────────────────
def test_adaptation_reduces_the_response_of_a_recently_active_unit(sim):
    """
    The mechanism has to actually adapt: driven with a constant input, a network
    with adaptation must end up quieter than the same network without it.
    """
    torch.manual_seed(SEED)
    plain = BrainRNN(sim, units=UNITS, seed=SEED, adaptation=False)
    adapt = BrainRNN(sim, units=UNITS, seed=SEED, adaptation=True)
    adapt.load_state_dict(plain.state_dict(), strict=False)
    plain.noise = adapt.noise = 0.0          # deterministic comparison
    plain.eval(), adapt.eval()

    battery = TaskBattery()
    batch = battery.sample(4, tasks=["now"], generator=torch.Generator().manual_seed(31),
                           catch_fraction=0.0)
    with torch.no_grad():
        _, rec_plain = plain(batch.visual, batch.auditory, record=True)
        _, rec_adapt = adapt(batch.visual, batch.auditory, record=True)

    tail_plain = torch.tensor(rec_plain.rates)[-10:].mean()
    tail_adapt = torch.tensor(rec_adapt.rates)[-10:].mean()
    assert tail_adapt < tail_plain, (
        f"adaptation did not quieten the network "
        f"(plain {tail_plain:.4f} vs adapted {tail_adapt:.4f})"
    )
    assert float(adapt.adapt_gain().min()) >= 0.0, "adaptation must never excite"


def test_adaptation_off_by_default_changes_nothing(sim):
    torch.manual_seed(SEED)
    m = BrainRNN(sim, units=UNITS, seed=SEED)
    assert m.adaptation is False
    battery = TaskBattery()
    batch = battery.sample(2, generator=torch.Generator().manual_seed(32))
    with torch.no_grad():
        out = m(batch.visual, batch.auditory)
    assert out.shape == (2, batch.steps, 9)


# ── the decoding diagnosis itself ────────────────────────────────────────────
def test_probe_time_decoding_reports_all_three_regions(sim, model):
    """
    Cheap structural check on the diagnosis (not on its numbers): it must report
    item 1, item 2 and same/different for each of the three regions, decoded
    from held-out trials.
    """
    from brain_sim.diagnose import PROBE_REGIONS, probe_time_decoding
    rows = probe_time_decoding(model, trials=64, seed=33)
    assert [r["region"] for r in rows] == list(PROBE_REGIONS)
    for row in rows:
        assert row["units"] == 2 * UNITS, "both hemispheres should be decoded"
        for key in ("item1", "item2", "same"):
            assert 0.0 <= row[key] <= 1.0


def test_train_init_resumes_exact_weights(sim):
    """
    ``train(init=...)`` must start from the checkpoint's weights exactly: with
    zero steps the saved model is identical, parameter for parameter, buffers
    and adaptation flag included.
    """
    from brain_sim.run import load_checkpoint, save_checkpoint, train
    torch.manual_seed(SEED)
    src = BrainRNN(sim, units=UNITS, seed=SEED, adaptation=True)
    with torch.no_grad():
        for prm in src.parameters():
            prm.add_(0.01 * torch.randn_like(prm))   # not the fresh init
    with tempfile.TemporaryDirectory() as d:
        a, b = os.path.join(d, "a.pt"), os.path.join(d, "b.pt")
        save_checkpoint(a, src, SEED, {})
        train(seed=SEED, steps=0, sim=sim, init=a, out=b,
              evaluate_after=False)
        m_a, _ = load_checkpoint(a, sim)
        m_b, ck_b = load_checkpoint(b, sim)
    assert m_b.adaptation and ck_b["meta"]["init"] == a
    sa, sb = m_a.state_dict(), m_b.state_dict()
    assert sa.keys() == sb.keys()
    for k in sa:
        assert torch.equal(sa[k], sb[k]), k


def test_hold_schedule_shape():
    from brain_sim.run import hold_schedule_lambda
    f = hold_schedule_lambda(6000, 3e-3, warmup=900, decay_end=2500,
                             hold_lr=3e-4, final=1000)
    assert abs(f(0) - 1 / 25) < 1e-9
    assert abs(f(900) - 1.0) < 1e-9
    assert abs(f(2500) - 0.1) < 1e-9 and abs(f(4999) - 0.1) < 1e-9
    assert f(5500) < 0.1 and f(6000) < 1e-9


# ── stage 0: shuffled-wiring control ────────────────────────────────────────
def _degrees_by_sign(g):
    from collections import Counter
    out, inn = Counter(), Counter()
    for e in g.edges:
        out[(e.src, e.sign)] += 1
        inn[(e.dst, e.sign)] += 1
    return out, inn


@pytest.fixture(scope="module")
def shuffled(sim):
    from brain_sim.core import shuffle_sim_graph
    return shuffle_sim_graph(sim, seed=3)


def test_shuffle_keeps_regions_edge_count_and_sign_counts(sim, shuffled):
    assert shuffled.regions == sim.regions
    assert shuffled.n_edges == sim.n_edges == shuffled.graph.number_of_edges()
    for s in (-1, 0, 1):
        assert (sum(e.sign == s for e in shuffled.edges)
                == sum(e.sign == s for e in sim.edges))


def test_shuffle_keeps_every_regions_in_and_out_degree_per_sign(sim, shuffled):
    assert _degrees_by_sign(shuffled) == _degrees_by_sign(sim)
    for r in sim.regions:
        assert shuffled.graph.in_degree(r) == sim.graph.in_degree(r), r
        assert shuffled.graph.out_degree(r) == sim.graph.out_degree(r), r


def test_shuffle_has_no_self_loops_or_duplicates(shuffled):
    pairs = [(e.src, e.dst) for e in shuffled.edges]
    assert len(set(pairs)) == len(pairs)
    assert all(s != d for s, d in pairs)


def test_shuffle_actually_rewires(sim, shuffled):
    """Only the 36 frozen edges at LGB/MGB/M1 plus a few interior ones survive."""
    atlas = {(e.src, e.dst) for e in sim.edges}
    kept = sum((e.src, e.dst) in atlas for e in shuffled.edges)
    assert kept < 36 + 0.25 * (sim.n_edges - 36), f"{kept} atlas edges survived"


def test_shuffle_keeps_inputs_readout_and_the_on_path_rule(shuffled):
    import networkx as nx
    from brain_sim.core import on_input_to_m1_path
    assert on_input_to_m1_path(shuffled.graph)
    m = BrainRNN(shuffled, units=8, seed=SEED)
    assert m.visual_regions == ["LGB_L", "LGB_R"]
    assert m.auditory_regions == ["MGB_L", "MGB_R"]
    assert m.readout_regions == ["M1_L", "M1_R"]


def test_shuffle_is_deterministic_and_seed_dependent(sim, shuffled):
    from brain_sim.core import shuffle_sim_graph
    again = shuffle_sim_graph(sim, seed=3)
    assert [e.key for e in again.edges] == [e.key for e in shuffled.edges]
    other = shuffle_sim_graph(sim, seed=4)
    assert [e.key for e in other.edges] != [e.key for e in shuffled.edges]


def test_shuffled_model_has_the_same_number_of_weights(sim, shuffled):
    a = BrainRNN(sim, units=8, seed=SEED)
    b = BrainRNN(shuffled, units=8, seed=SEED)
    assert ({k: v.shape for k, v in a.named_parameters()}
            == {k: v.shape for k, v in b.named_parameters()})


def test_shuffled_checkpoint_reloads_on_its_own_wiring(sim):
    """train(wiring_seed=...) saves the wiring; load_checkpoint rebuilds it."""
    from brain_sim.run import load_checkpoint, train
    with tempfile.TemporaryDirectory() as d:
        out = os.path.join(d, "s.pt")
        m = train(seed=5, steps=2, sim=sim, out=out, wiring_seed=5,
                  evaluate_after=False, log_every=1000)
        m2, ck = load_checkpoint(out)        # rebuilt from the atlas + seed
    assert ck["wiring"]["kind"] == "shuffled" and ck["wiring"]["seed"] == 5
    assert ck["dt_ms"] == 30.0            # Stage 2: one step = 30 ms (metadata)
    assert [e.key for e in m2.sim.edges] == [e.key for e in m.sim.edges]
    assert [e.key for e in m2.sim.edges] != [e.key for e in sim.edges]
    for k, v in m.state_dict().items():
        assert torch.equal(v, m2.state_dict()[k]), k


def test_shuffle_freezes_every_edge_at_inputs_and_readout(sim, shuffled):
    from brain_sim.core import TERMINAL_REGIONS
    assert TERMINAL_REGIONS == {"LGB_L", "LGB_R", "MGB_L", "MGB_R", "M1_L", "M1_R"}
    touch = lambda g: sorted((e.src, e.dst, e.sign) for e in g.edges
                             if e.src in TERMINAL_REGIONS or e.dst in TERMINAL_REGIONS)
    assert touch(shuffled) == touch(sim)
    assert len(touch(sim)) > 0


def test_shuffle_rewires_the_interior(sim, shuffled):
    from brain_sim.core import TERMINAL_REGIONS
    inner = lambda g: {(e.src, e.dst) for e in g.edges
                       if e.src not in TERMINAL_REGIONS and e.dst not in TERMINAL_REGIONS}
    a, b = inner(sim), inner(shuffled)
    assert len(a) == len(b)
    assert len(a & b) < 0.25 * len(a), f"{len(a & b)} of {len(a)} interior edges survived"
