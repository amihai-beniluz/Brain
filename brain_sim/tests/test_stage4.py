import torch
import pytest

from brain_sim import stage4 as S


def test_eligibility_window_is_10_to_67_steps():
    B, K, U = 1, 1, 2
    for d, expect in ((9, 0.0), (10, 1.0), (67, 1.0), (68, 0.0)):
        n = 80
        pre = [torch.zeros(B, K, U) for _ in range(n)]
        post = [torch.zeros(B, K, U) for _ in range(n)]
        pre[n - 1 - d][0, 0, 0] = 1.0
        post[n - 1 - d][0, 0, 1] = 1.0
        buf_pre, buf_post = pre[-(S.ELIG_MAX + 1):], post[-(S.ELIG_MAX + 1):]
        e = S.eligibility(buf_pre, buf_post)
        assert float(e[0, 0, 1, 0]) == expect, d


def test_reversal_sessions_follow_the_design():
    g = torch.Generator().manual_seed(0)
    counts = {0: 0, 1: 0, 2: 0}
    for _ in range(600):
        s = S.make_reversal(g)
        counts[len(s.reversals)] += 1
        b = [0] + s.reversals + [S.N_TRIALS]
        assert all(b[i + 1] - b[i] >= S.MIN_BLOCK for i in range(len(b) - 1))
        for p in s.reversals:
            assert s.correct[p] != s.correct[p - 1]
        assert torch.allclose(s.p.max(1).values, torch.full((S.N_TRIALS,), S.P_GOOD))
    assert all(c > 150 for c in counts.values())


def test_bandit_probabilities_stay_in_bounds():
    g = torch.Generator().manual_seed(1)
    for _ in range(200):
        s = S.make_bandit(g)
        assert float(s.p.min()) >= 0.1 - 1e-6 and float(s.p.max()) <= 0.9 + 1e-6


def test_session_share_gives_2400_session_batches():
    n = sum(S.is_session_step(i) for i in range(1, S.TOTAL_STEPS + 1))
    assert n == 2400
    assert not any(S.is_session_step(i) for i in range(1, S.TRUNK_STEPS + 1))


def test_scoring_reversal_from_fourth_trial():
    s = S.make_reversal(torch.Generator().manual_seed(3))
    while len(s.reversals) != 1:
        s = S.make_reversal(torch.Generator().manual_seed(int(torch.randint(10**6, (1,)))))
    ch = s.correct.clone().unsqueeze(0)
    p = s.reversals[0]
    ch[0, p:p + 3] = 1 - ch[0, p:p + 3]            # wrong on trials 1-3 after reversal: not scored
    assert S.score([s], ch)["reversal"] == 1.0
    ch[0, p + 3] = 1 - ch[0, p + 3]
    assert S.score([s], ch)["reversal"] < 1.0


@pytest.fixture(scope="module")
def small():
    sim, model, vh = S.build(7, "v2", S.LEVELS_V2)
    return sim, model, vh


def test_twenty_plastic_glutamate_tracts(small):
    sim, _, _ = small
    k = S.plastic_edges(sim)
    assert len(k) == 20
    assert all(sim.edges[i].sign > 0 for i in k)


def test_rule_keeps_weights_nonnegative_and_eta0_changes_nothing(small, monkeypatch):
    sim, model, vh = small
    monkeypatch.setattr(S, "N_TRIALS", 4)
    monkeypatch.setattr(S, "MIN_BLOCK", 1)
    sess = S.make_sessions(2, 4)
    torch.manual_seed(0)
    r0 = S.run_sessions(model, vh, sess, S.RuleConfig(on=False), noise_seed=1)
    torch.manual_seed(0)
    r1 = S.run_sessions(model, vh, sess, S.RuleConfig(on=True, eta=0.0), noise_seed=1)
    assert torch.equal(r0["choices"], r1["choices"]) and torch.allclose(r0["deltas"], r1["deltas"])
    seen = {}
    orig = S.eligibility

    def spy(a, b):
        e = orig(a, b)
        seen["W"] = model.plastic_dW
        return e
    monkeypatch.setattr(S, "eligibility", spy)
    S.run_sessions(model, vh, sess, S.RuleConfig(on=True, eta=1e6), noise_seed=1)
    W = model.effective_tract_weights().detach().index_select(0, torch.tensor(S.plastic_edges(sim)))
    assert seen and float((W.unsqueeze(0) + seen["W"]).min()) >= -1e-6


def test_tonic_levels_and_lesion_restores_tonic(small, monkeypatch):
    sim, model, vh = small
    assert model.tonic_levels["VTA"] == 2.0 and model.tonic_levels["Thal_VL_L"] == 0.5
    assert "Thal_MD_L" not in model.tonic_levels
    monkeypatch.setattr(S, "N_TRIALS", 4)
    monkeypatch.setattr(S, "MIN_BLOCK", 1)
    before = model.tonic.clone()
    seen = {}
    orig = S.run_sessions

    def spy(m, *a, **k):
        seen["tonic_vta"] = float(m.tonic[sim.idx("VTA")].abs().sum())
        seen["mask"] = float(m.lesion_mask[sim.idx("VTA")])
        return orig(m, *a, **k)
    monkeypatch.setattr(S, "run_sessions", spy)
    S.evaluate_sessions(model, vh, 2, 5, S.RuleConfig(), task="prob_reversal", lesion=("VTA", "SNc_L", "SNc_R"))
    assert seen == {"tonic_vta": 0.0, "mask": 0.0}
    assert torch.equal(model.tonic, before) and model.lesioned == []


def test_scrambled_feedback_is_a_within_session_permutation_of_the_yoke(small, monkeypatch):
    sim, model, vh = small
    monkeypatch.setattr(S, "N_TRIALS", 6)
    monkeypatch.setattr(S, "MIN_BLOCK", 2)
    sess = S.make_sessions(4, 9)
    yoke = torch.tensor([[1, 0, 0, 1, 1, 0], [0, 0, 0, 0, 0, 1], [1, 1, 1, 1, 1, 1], [0, 1, 0, 1, 0, 1]]).float()
    torch.manual_seed(0)
    r = S.run_sessions(model, vh, sess, S.RuleConfig(scramble=True), noise_seed=2, yoke=yoke)
    assert torch.equal(r["rewards"].sort(1).values, yoke.sort(1).values)
    with pytest.raises(ValueError):
        S.run_sessions(model, vh, sess, S.RuleConfig(scramble=True), noise_seed=2)


def test_seed_bars():
    def arm(on, off=None, sh=None, scr=0.5, les=0.5, band=0.7, band_les=0.55, bat=0.99, bat_les=0.97):
        d = {"on": {"reversal": on, "bandit": band}, "scramble": {"reversal": scr, "bandit": 0.5},
             "lesion_striatum": {"reversal": les, "bandit": band_les},
             "battery_intact": bat, "battery_lesion_striatum": bat_les}
        if off is not None:
            d["off"] = {"reversal": off, "bandit": band}
            d["shuffle"] = {"reversal": sh, "bandit": band}
        return d
    good = S.seed_bars(arm(0.75, 0.65, 0.66, les=0.55), arm(0.66, les=0.64))
    assert good["dopamine"]["pass"] and good["lesion"]["pass"] and good["validity"]["pass"]
    bad = S.seed_bars(arm(0.75, 0.72, 0.66, scr=0.6), arm(0.66))
    assert not bad["dopamine"]["pass"] and not bad["validity"]["pass"]
