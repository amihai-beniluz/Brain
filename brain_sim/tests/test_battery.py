"""
Stage 1 tests: the task battery, its scoring and criterion, the path-matched
shuffle, the new I/O, and learning-speed logging. Nothing here trains beyond
two tiny optimiser steps on a throwaway model.
"""
from __future__ import annotations

import os
import tempfile
from collections import Counter

import pytest
import torch

from brain_sim import battery as bt
from brain_sim.battery import (ALL_TASKS, CH_CLICK, CH_FIX, CH_KEEP, CH_REVERSE,
                               CH_RULE, CH_STOP, N_AUDITORY, N_DIR, SILENT,
                               Battery, BatteryTiming, TASK_INDEX)
from brain_sim.core import (TERMINAL_REGIONS, build_sim_graph, meets_path_rule,
                            on_input_to_m1_path, path_metrics, shuffle_sim_graph)


def sample(task, n=256, seed=0, timing=None, catch=None, noise=False):
    return Battery(timing).sample(n, tasks=[task],
                                  generator=torch.Generator().manual_seed(seed),
                                  catch_fraction=catch, noise=noise)


@pytest.fixture(scope="module")
def sim():
    return build_sim_graph(verbose=False)


@pytest.fixture(scope="module")
def pm(sim):
    return shuffle_sim_graph(sim, seed=0, match_paths=True)


# ── structure ────────────────────────────────────────────────────────────────
def test_there_are_20_yang_tasks_and_3_added():
    assert len(bt.YANG_TASKS) == 20 and len(bt.ADDED_TASKS) == 3
    assert len(set(ALL_TASKS)) == 23 and len(bt.DELAY_TASKS) == 11
    assert N_AUDITORY == 8 + 1 + 23 + 4 and CH_STOP == N_AUDITORY - 1


@pytest.mark.parametrize("task", ALL_TASKS)
def test_lengths_rule_cue_and_masks(task):
    b = sample(task, n=128)
    assert b.steps <= 64
    assert sample(task, n=64, timing=BatteryTiming().with_delay(35, 45)).steps <= 79
    for i in range(b.batch_size):
        n = b.events[i]["n"]
        rule = b.auditory[i, :n, CH_RULE:CH_RULE + 23]
        assert torch.all(rule[:, TASK_INDEX[task]] == 1)
        assert rule.sum() == n, "exactly one rule channel, all trial"
        assert not (b.pre_mask[i] & b.post_mask[i]).any()
        assert torch.all(b.target[i][b.pre_mask[i]] == SILENT)
        if b.is_catch[i]:
            assert b.pre_mask[i, :n].all() and not b.post_mask[i].any()
            assert torch.all(b.auditory[i, :n, CH_FIX] == 1), "catch: fixation never off"


@pytest.mark.parametrize("task", ALL_TASKS)
def test_catch_fraction_is_15_percent(task):
    b = sample(task, n=200, catch=None)
    assert int(b.is_catch.sum()) == 30


def test_mixed_batch_covers_every_task():
    b = Battery().sample(64, generator=torch.Generator().manual_seed(3))
    assert set(b.task.tolist()) == set(range(23))


def test_rings_enter_lgb_and_mgb_only_as_8_direction_tuning():
    r = bt.ring(2, 1.0)
    assert int(r.argmax()) == 2 and abs(float(r[2]) - 0.8) < 1e-6
    assert float(r[1]) == pytest.approx(float(r[3])) and float(r[1]) < 0.15
    b = sample("go", n=200)
    for i in range(200):
        if b.is_catch[i]:
            continue
        ev = b.events[i]
        ch = b.visual[i] if ev["mod"] == 1 else b.auditory[i, :, :N_DIR]
        other = b.auditory[i, :, :N_DIR] if ev["mod"] == 1 else b.visual[i]
        assert int(ch[ev["go"]].argmax()) == ev["theta"] and other.abs().sum() == 0


# ── task logic ───────────────────────────────────────────────────────────────
def test_go_and_anti_answers_and_fixation_off_at_go():
    for task, shift in (("go", 0), ("anti", 4), ("dly_go", 0), ("dly_anti", 4)):
        b = sample(task)
        for i in range(b.batch_size):
            if b.is_catch[i]:
                continue
            ev = b.events[i]
            go = ev["go"]
            assert b.auditory[i, go - 1, CH_FIX] == 1 and b.auditory[i, go:, CH_FIX].sum() == 0
            assert b.windows[i] == [(go + 7, go + 14, (ev["theta"] + shift) % 8)]
            stim = b.visual[i] if ev["mod"] == 1 else b.auditory[i, :, :N_DIR]
            on_at_go = stim[go].abs().sum() > 0
            assert on_at_go == (not task.startswith("dly"))


def test_rt_tasks_keep_fixation_and_the_stimulus_is_the_go():
    b = sample("rt_anti")
    for i in range(b.batch_size):
        ev = b.events[i]
        n = ev["n"]
        assert torch.all(b.auditory[i, :n, CH_FIX] == 1)
        stim = b.visual[i, :n].abs().sum(1) + b.auditory[i, :n, :N_DIR].abs().sum(1)
        if b.is_catch[i]:
            assert stim.sum() == 0
        else:
            go = ev["go"]
            assert stim[:go].sum() == 0 and torch.all(stim[go:] > 0)
            assert go == 4 + ev["delay"] and 4 <= ev["delay"] <= 30
            assert b.pre_mask[i, :go].all() and b.post_mask[i, go + 7:go + 14].all()


def test_dm_answer_is_the_stronger_relevant_stimulus():
    for task in bt.DM_TASKS:
        b = sample(task)
        for i in range(b.batch_size):
            if b.is_catch[i]:
                continue
            ev = b.events[i]
            ev_sum = sum(ev["coh"][m] for m in ev["relevant"])
            want = ev["theta1"] if ev_sum > 0 else ev["theta2"]
            assert b.windows[i][0][2] == want
            d = (ev["theta2"] - ev["theta1"]) % 8
            assert 2 <= d <= 6, "90-270 degrees apart"
        if task.startswith("ctx"):
            assert ev["mods"] == [1, 2] and len(ev["relevant"]) == 1


def test_match_family_respond_rule_and_balance():
    for task in bt.MATCH_FAMILY:
        b = sample(task, n=400)
        conds = Counter()
        for i in range(b.batch_size):
            if b.is_catch[i]:
                continue
            ev = b.events[i]
            same = (ev["theta1"] == ev["theta2"] if task in ("dms", "dnms")
                    else bt.category(ev["theta1"]) == bt.category(ev["theta2"]))
            assert ev["match"] == same == bool(b.cond[i])
            respond = same if task in ("dms", "dmc") else not same
            assert b.windows[i][0][2] == (ev["theta2"] if respond else SILENT)
            conds[same] += 1
        assert 0.4 < conds[True] / sum(conds.values()) < 0.6
        assert bool(b.classes9[0])


def test_stop_trials_quarter_tone_after_go_and_silent_answer():
    b = sample("stop", n=800)
    n_go = int((~b.is_catch).sum())
    stops = int(((b.cond == 1) & ~b.is_catch).sum())
    assert 0.20 < stops / n_go < 0.30
    for i in range(b.batch_size):
        ev = b.events[i]
        if b.cond[i] == 1:
            k = ev["stop_at"] - ev["go"]
            assert 1 <= k <= 4 and b.auditory[i, ev["stop_at"] - 1, CH_STOP] == 0
            assert torch.all(b.auditory[i, ev["stop_at"]:ev["n"], CH_STOP] == 1)
            assert b.windows[i][0][2] == SILENT
        else:
            assert b.auditory[i, :, CH_STOP].sum() == 0


def test_reversal_rounds_cue_and_mapping():
    b = sample("reversal", n=200)
    for i in range(b.batch_size):
        ev = b.events[i]
        rev = ev["reverse"]
        assert b.cond[i] == int(rev)
        cue = b.auditory[i, :, CH_REVERSE if rev else CH_KEEP]
        cue_on = ev["rounds"][0] + 13
        assert cue[:cue_on].sum() == 0 and torch.all(cue[cue_on:] == 1), "cue on to trial end"
        assert b.auditory[i, :, CH_KEEP if rev else CH_REVERSE].sum() == 0
        assert all(d in (0, 4) for d in ev["dirs"])
        if b.is_catch[i]:
            assert b.windows[i] == []
            continue
        assert len(b.windows[i]) == 2, "rounds 2-3 scored"
        for (lo, hi, ans), d in zip(b.windows[i], ev["dirs"][1:]):
            assert ans == ((d + 4) % 8 if rev else d)
        r1 = ev["rounds"][0]
        assert torch.all(b.target[i, r1 + 4:r1 + 13] == ev["dirs"][0]), "round 1: default"
        assert [hi - lo for lo, hi, _ in b.windows[i]] == [2, 2]
        assert b.windows[i][0][0] == ev["rounds"][1] + 4 + 7, "7 unscored steps"


def test_interval_clicks_and_due_step():
    b = sample("interval", n=200)
    for i in range(b.batch_size):
        ev = b.events[i]
        clicks = b.auditory[i, :, CH_CLICK].nonzero().flatten().tolist()
        if b.is_catch[i]:
            assert clicks == [ev["click1"]]
            continue
        I = clicks[1] - clicks[0]
        assert 4 <= I <= 12 and b.cond[i] == I and ev["due"] == clicks[1] + I
        assert torch.all(b.target[i, ev["due"]:ev["n"]] == 0)


# ── scoring ──────────────────────────────────────────────────────────────────
def _logits_from(classes):
    """(T,) class ids -> (1, T, 9) one-hot logits."""
    t = torch.full((1, len(classes), 9), -5.0)
    for k, c in enumerate(classes):
        t[0, k, c] = 5.0
    return t


def test_interval_scoring_onset_window():
    b = sample("interval", n=40, catch=0.0)
    i = 0
    due, n = b.events[i]["due"], b.events[i]["n"]
    one = lambda: type(b)(**{**b.__dict__, **{k: getattr(b, k)[i:i + 1] for k in
                             ("visual", "auditory", "target", "pre_mask", "post_mask",
                              "task", "is_catch", "cond", "delay", "onset", "classes9")},
                             "windows": b.windows[i:i + 1], "events": b.events[i:i + 1]})
    bb = one()
    T = bb.steps
    tol = bt.interval_tolerance(int(bb.cond[0]))
    for start, ok in ((due, 1), (due - tol, 1), (due + tol, 1), (due + tol + 1, 0),
                      (due - tol - 1, 0)):
        cls = [SILENT] * start + [0] * (T - start)
        assert bt.trial_correct(_logits_from(cls), bb)[0] == ok, start
    cls = [SILENT] * (due - 5) + [3] + [SILENT] * 4 + [0] * (T - due)
    assert bt.trial_correct(_logits_from(cls), bb)[0] == 0, "spoke early"
    assert bt.trial_correct(_logits_from([SILENT] * T), bb)[0] == 0


def test_match_family_scores_silence_over_9_classes():
    b = sample("dms", n=64, catch=0.0)
    T = b.steps
    logits = torch.full((64, T, 9), -5.0)
    logits[:, :, SILENT] = 5.0                     # always silent
    ok = bt.trial_correct(logits, b)
    assert torch.equal(ok, (b.cond == 0).float()), "silent = right on non-match only"
    g = sample("go", n=64, catch=0.0)
    lg = torch.full((64, g.steps, 9), -5.0)
    lg[:, :, SILENT] = 5.0
    lg[:, :, 0] = 4.0
    assert torch.equal(bt.trial_correct(lg, g),
                       torch.tensor([float(w[0][2] == 0) for w in g.windows])), \
        "Go family ignores class 8"


def test_criterion_bars():
    good = {"acc": 0.96, "silence": 0.96, "catch": 0.9, "acc_match": 0.9,
            "acc_nonmatch": 0.9, "acc_keep": 0.9, "acc_reverse": 0.9,
            "acc_go": 0.9, "acc_stop": 0.9}
    assert bt.task_passes("go", good)
    assert not bt.task_passes("go", {**good, "acc": 0.94})
    assert bt.task_passes("dm1", {**good, "acc": 0.86})
    assert not bt.task_passes("dms", {**good, "acc_nonmatch": 0.84})
    assert not bt.task_passes("stop", {**good, "acc_stop": 0.5})
    assert not bt.task_passes("dm1", {**good, "silence": 0.94})
    assert not bt.task_passes("dm1", {**good, "catch": 0.84})
    per = {t: dict(good) for t in ALL_TASKS}
    assert bt.learns_battery(per)["learned"]
    per["dm1"]["acc"] = per["dm2"]["acc"] = 0.5
    assert bt.learns_battery(per)["learned"], "18/20 is enough"
    per["dms"]["acc"] = 0.5
    assert not bt.learns_battery(per)["learned"]
    per = {t: dict(good) for t in ALL_TASKS}
    per["interval"]["acc"] = 0.5
    assert not bt.learns_battery(per)["learned"], "all 3 added tasks needed"


@pytest.mark.parametrize("task", bt.DM_TASKS)
def test_dm_ideal_observer_reaches_95_percent(task):
    assert bt.ideal_observer(task, trials=3000, seed=1) >= 0.95


# ── path-matched shuffle ─────────────────────────────────────────────────────
def test_pathmatched_meets_the_rule_and_rewires(sim, pm):
    atlas = path_metrics(sim.graph, sim.regions)
    m = path_metrics(pm.graph, pm.regions)
    assert meets_path_rule(m, atlas) and on_input_to_m1_path(pm.graph)
    inner = lambda g: {(e.src, e.dst) for e in g.edges
                       if e.src not in TERMINAL_REGIONS and e.dst not in TERMINAL_REGIONS}
    kept = len(inner(sim) & inner(pm))
    assert kept <= 0.25 * len(inner(sim)), "at least 75 % of interior edges rewired"
    # Atlas v0: 189 interior edges -> 1890 swaps, 25 kept (the Stage 1 feasibility table).
    # Atlas v1: 201 interior edges -> 2010 swaps; 25 kept (regenerated at Stage 3 closure).
    # Atlas v2: 201 interior edges -> 2010 swaps; 34 kept (regenerated on the Stage 4 branch).
    assert pm.graph.graph["swaps"] == 10 * len(inner(sim))
    from brain.version import ATLAS_VERSION
    assert (ATLAS_VERSION, kept, pm.graph.graph["swaps"]) == (2, 34, 2010), "reproduces the v2 shuffle"


def test_pathmatched_keeps_degrees_signs_and_terminals(sim, pm):
    def deg(g):
        out, inn = Counter(), Counter()
        for e in g.edges:
            out[(e.src, e.sign)] += 1
            inn[(e.dst, e.sign)] += 1
        return out, inn
    assert deg(pm) == deg(sim) and pm.regions == sim.regions
    pairs = [(e.src, e.dst) for e in pm.edges]
    assert len(set(pairs)) == len(pairs) and all(s != d for s, d in pairs)
    touch = lambda g: sorted((e.src, e.dst, e.sign) for e in g.edges
                             if e.src in TERMINAL_REGIONS or e.dst in TERMINAL_REGIONS)
    assert touch(pm) == touch(sim)


def test_pathmatched_is_deterministic_and_seed_dependent(sim, pm):
    again = shuffle_sim_graph(sim, seed=0, match_paths=True)
    assert [e.key for e in again.edges] == [e.key for e in pm.edges]
    other = shuffle_sim_graph(sim, seed=1, match_paths=True)
    assert [e.key for e in other.edges] != [e.key for e in pm.edges]


# ── model I/O, checkpoints, learning speed ───────────────────────────────────
def test_new_io_model_runs_and_old_default_is_unchanged(sim):
    from brain_sim.model import BrainRNN
    from brain_sim.stage1 import make_model
    m = make_model(sim, 0)
    assert m.W_visual.shape[1] == 8 and m.W_auditory.shape[1] == 36
    b = Battery().sample(4, generator=torch.Generator().manual_seed(0))
    assert m(b.visual, b.auditory).shape == (4, b.steps, 9)
    old = BrainRNN(sim, seed=0)
    assert old.W_visual.shape[1] == 8 and old.W_auditory.shape[1] == 4


def test_pathmatched_checkpoint_reloads_and_rng_is_restored_around_evals(sim):
    from brain_sim.run import load_checkpoint
    from brain_sim.stage1 import train_battery
    with tempfile.TemporaryDirectory() as d:
        a, b = os.path.join(d, "a.pt"), os.path.join(d, "b.pt")
        ma = train_battery(seed=2, pathmatched=True, out=a, steps=3, batch_size=4,
                           sim=sim, log_every=1, eval_every=1, eval_trials=2,
                           checkpoint_every=0, hold=dict(warmup=1, decay_end=2,
                                                         hold_lr=3e-4, final=1))
        mb = train_battery(seed=2, pathmatched=True, out=b, steps=3, batch_size=4,
                           sim=sim, log_every=1, eval_every=0, checkpoint_every=0,
                           hold=dict(warmup=1, decay_end=2, hold_lr=3e-4, final=1))
        m2, ck = load_checkpoint(a)
        import json
        speed = json.load(open(a.replace(".pt", ".speed.json")))
    assert ck["wiring"] == {**ck["wiring"], "kind": "shuffled", "seed": 2, "match_paths": True}
    assert [e.key for e in m2.sim.edges] == [e.key for e in ma.sim.edges]
    for k, v in ma.state_dict().items():
        assert torch.equal(v, m2.state_dict()[k]), k
        assert torch.equal(v, mb.state_dict()[k]), f"evals changed training: {k}"
    assert len(speed["blocks"]) == 3 and len(speed["evals"]) == 3
    assert "time_to_halfway" in speed and "steps_to_criterion" in speed


def test_learning_speed_measures():
    from brain_sim.stage1 import steps_to_criterion, time_to_halfway
    blocks = [{"step": s, "battery_mean": v} for s, v in
              ((50, .1), (100, .1), (150, .2), (200, .25), (250, .4), (300, .56), (350, .7))]
    assert time_to_halfway(blocks) == 300          # midpoint (0.25 + 0.85) / 2 = 0.55
    assert time_to_halfway(blocks[:5]) == 12_000
    assert time_to_halfway([{"step": 200, "battery_mean": 0.9}]) == 200
    ev = lambda s, l: {"step": s, "criterion": {"learned": l}}
    assert steps_to_criterion([ev(500, False), ev(1000, True)]) == 1000
    assert steps_to_criterion([ev(500, False)]) == 12_000


# ── input-to-readout latency (reviewer, 2026-12-20) ──────────────────────────
LATENCY = 4     # min in->M1 hops; measured on untrained atlas and path-matched models


def test_readout_latency_is_four_steps(sim, pm):
    """The readout sees an auditory change no earlier than LATENCY steps later.

    Atlas: exactly LATENCY with fixation input alone (as in Stage 1).
    Path-matched shuffle (atlas v1, seed 0): with fixation alone the change
    never reaches M1 at initialisation, because the shortest route runs
    Aud_Cortex -> TRN -(inhibitory)-> Thal_VL and Thal_VL is silent at init
    (rectified units, nothing to inhibit). With a visual stimulus on, as in
    every task, it arrives (step 18 for seed 0), never before LATENCY. Recorded
    at Stage 3 closure (atlas v1); in v0 the seed-0 shuffle reached M1 at LATENCY.
    """
    from brain_sim.stage1 import make_model

    def first_change(g, visual_on):
        m = make_model(g, 0)
        m.noise = 0.0
        m.eval()
        v = torch.zeros(1, 40, 8)
        if visual_on:
            v[0, 5:, 0] = 1
        a = torch.zeros(1, 40, N_AUDITORY)
        a[0, :, CH_FIX] = 1
        a2 = a.clone()
        a2[0, 10:, CH_FIX] = 0
        with torch.no_grad():
            d = (m(v, a) - m(v, a2)).abs().amax(-1)[0]
        nz = (d > 1e-9).nonzero()
        return int(nz[0]) if len(nz) else None

    assert first_change(sim, visual_on=False) == 10 + LATENCY
    assert first_change(sim, visual_on=True) == 10 + LATENCY
    t = first_change(pm, visual_on=True)
    assert t is not None and t >= 10 + LATENCY
    assert t == 15, "measured on the Stage 4 branch (atlas v2, seed-0 shuffle; v1 gave 18); a change means drift"


@pytest.mark.parametrize("task", ALL_TASKS)
def test_no_answer_is_trained_before_its_go_can_reach_the_readout(task):
    """Every trained answer step comes >= LATENCY steps after the go it depends on."""
    b = sample(task, n=64, catch=0.0)
    for i in range(b.batch_size):
        fix = b.auditory[i, :, CH_FIX]
        post = b.post_mask[i].nonzero().flatten().tolist()
        if task in ("rt_go", "rt_anti"):
            go = b.events[i]["go"]
            assert all(t >= go + LATENCY for t in post)
        elif task == "interval":
            assert all(t >= b.events[i]["click2"] + LATENCY for t in post)
        else:
            for t in post:              # most recent fixation-off before t
                off = max(k for k in range(1, t + 1) if fix[k - 1] == 1 and fix[k] == 0)
                assert t >= off + LATENCY, (t, off)


def test_interval_tolerance_is_scalar_with_a_one_step_floor():
    tol = {I: bt.interval_tolerance(I) for I in range(4, 17)}
    assert [tol[I] for I in range(4, 10)] == [1] * 6
    assert [tol[I] for I in (10, 11, 12)] == [2, 2, 2]
    assert [tol[I] for I in (14, 15, 16)] == [2, 3, 3]
    b = sample("interval", n=200, catch=0.0)
    for i in range(b.batch_size):
        due, t = int(b.onset[i]), bt.interval_tolerance(int(b.cond[i]))
        m = ~(b.pre_mask[i] | b.post_mask[i])
        band = m[:b.events[i]["n"]].nonzero().flatten().tolist()
        assert band == list(range(due - t, due + t)), "loss skips the tolerance band"



def _shaped(task, shaping, n=400, seed=0):
    return Battery(shaping=shaping).sample(n, tasks=[task], catch_fraction=0.0, noise=False,
                                           generator=torch.Generator().manual_seed(seed))


def test_shaping_easy_end():
    b = _shaped("stop", 0.0)
    ks = {ev["stop_at"] - ev["go"] for ev in b.events if "stop_at" in ev}
    assert ks == {1}
    b = _shaped("interval", 0.0)
    assert set(b.cond.tolist()) == {4, 12}
    # a constant-latency policy (answer at click 2 + L) scores at most 50 % at c = 0
    for L in range(1, 20):
        hit = sum(abs(L - int(I)) <= bt.interval_tolerance(int(I)) for I in b.cond)
        assert hit / len(b.cond) <= 0.5 + 0.05
    b = _shaped("interval", 0.5, n=2000)
    ext = float(((b.cond == 4) | (b.cond == 12)).float().mean())
    assert 0.5 < ext < 0.7      # 0.5 extremes + 0.5 x 2/9 from the full range
    b = _shaped("reversal", 0.0)
    assert b.cond.sum() == 0, "no reverse trials at shaping 0"
    b = _shaped("reversal", 0.5)
    frac = float(b.cond.float().mean())
    assert 0.15 < frac < 0.35


def test_shaping_full_equals_default():
    for task in ("stop", "interval", "reversal"):
        a = _shaped(task, 1.0, n=64, seed=3)
        d = Battery().sample(64, tasks=[task], catch_fraction=0.0, noise=False,
                             generator=torch.Generator().manual_seed(3))
        assert torch.equal(a.auditory, d.auditory) and torch.equal(a.target, d.target)
    b = _shaped("stop", 1.0, n=2000)
    assert {ev["stop_at"] - ev["go"] for ev in b.events if "stop_at" in ev} == {1, 2, 3, 4}
    assert set(_shaped("interval", 1.0, n=2000).cond.tolist()) == set(range(4, 13))


def test_stop_and_resume_bit_identical(tmp_path):
    from brain_sim.stage1 import train_battery
    hold = dict(warmup=2, decay_end=4, hold_lr=3e-4, final=2)
    kw = dict(seed=0, steps=8, batch_size=8, log_every=2, eval_every=4, eval_trials=8,
              shaping_steps=6, hold=hold, checkpoint_every=0)
    full = train_battery(out=str(tmp_path / "a.pt"), **kw)
    assert train_battery(out=str(tmp_path / "b.pt"), stop_after=5, state_every=3, **kw) is None
    states = sorted(p.name for p in tmp_path.glob("b.state.*.pt"))
    assert states == ["b.state.3.pt", "b.state.5.pt"]
    resumed = train_battery(out=str(tmp_path / "b.pt"), resume=True, state_every=3, **kw)
    for (k, v), (_, w) in zip(full.state_dict().items(), resumed.state_dict().items()):
        assert torch.equal(v, w), k
    import json
    sa = json.load(open(tmp_path / "a.speed.json"))
    sb = json.load(open(tmp_path / "b.speed.json"))
    assert [r["loss"] for r in sa["blocks"]] == [r["loss"] for r in sb["blocks"]]
    assert sa["evals"] == sb["evals"]
