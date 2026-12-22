"""
Stage 4: dopamine-gated three-factor rule on corticostriatal synapses.

The specification is the HANDOFF pre-registration (revision 4, additions (a)-(f),
and the drive-rule sections of 2026-12-22). The details it left open are listed in
IMPLEMENTATION_NOTES below, written before any run.

Pieces:
  * session tasks: ``prob_reversal`` and the restless bandit (30 trials of 70 steps);
  * the deterministic choice readout, reward, V and delta;
  * the rule: per-session plastic weights on the glutamatergic striatal-input
    tracts, ``dW = eta * delta * e`` with a flat eligibility window of 10-67 steps;
  * training: a battery-only trunk, then branches with 30 % session batches,
    backprop cut in non-overlapping 4-trial windows;
  * evaluation of session tasks and the network checks (silence, chain, sign).
"""
from __future__ import annotations

import argparse
import json
import math
import os
import time
from dataclasses import dataclass
from typing import Dict, List, Optional, Sequence, Tuple

import torch
import torch.nn as nn
import torch.nn.functional as F

from .battery import (ALL_TASKS, CH_FIX, MATCH_FAMILY, N_AUDITORY as N_AUD_BATTERY, N_CLASSES,
                      N_VISUAL as N_VIS_BATTERY, Battery, BatteryTiming, ring)
from .core import atlas_identity, build_sim_graph, shuffle_sim_graph
from .model import DT_MS, BrainRNN
from .run import hold_schedule_lambda, trial_loss
from .stage1 import EVAL_SEED, RECIPE, evaluate_battery, summarize

IMPLEMENTATION_NOTES = """
1. Inputs. Two visual targets, left (ring direction 4) and right (direction 0), are
   shown on steps 10-24. Which option sits on which side is random per trial.
   Option identity: 4 extra visual channels, one per (side, option) conjunction:
   8 + 2*side + option. Fixation (battery channel 8) is on for steps 0-14; "go" is
   fixation off at step 15. Three extra auditory channels: rule cue prob_reversal
   (36), rule cue bandit (37), both on for the whole trial; reward (38), set to r
   on step 45 only. Battery trials leave all of them at 0. Input noise: the
   battery's (0.1), on every channel and step.
2. Choice. Step 24 (the 25th step): the argmax of the M1 readout over the two
   target classes (directions 4 and 0). Deterministic; no efference copy.
3. Reward. Bernoulli with the chosen option's probability, from a per-session
   generator, so every arm and condition sees the same draws for the same choice.
4. V and delta. V = w_V . r_NAc + b_V on the 64 NAc rates (both sides) at step 24.
   delta = r - V. delta (detached) enters VTA and SNc (both sides) as a uniform
   current g * delta on step 45, in every arm; g = 1 (preset). Online update in
   every arm and session: normalised LMS, dw = a_V * delta * r_NAc / (|r_NAc|^2 + 1),
   db = a_V * delta / (|r_NAc|^2 + 1), a_V = 0.3 (preset, type 3; it does not
   depend on eta). Per session, from the trained values.
5. Loss in session batches: cross-entropy over the 9 classes at step 24 toward the
   correct option's direction (reversal: the 0.8 option; bandit: the currently
   better arm), excluding the first trial after each reversal, plus (r - V)^2 on
   every trial, each averaged over the batch. Battery batches use the Stage 1 loss.
6. Gradient windows: backward and state detach just before the reward step (45)
   of trials 4, 8, ..., 28, so windows are non-overlapping and hold 4 rewards
   (the first holds 5 choices and 4 rewards, 325 steps; the last 2 rewards and 1 choice). One optimizer step per session batch.
7. The rule (A3/A4): plastic tracts = edges whose target is Caudate, Putamen or
   Nuc_Accumbens and whose transmitter is glutamate. Eligibility at the reward
   step t: e = sum over d = 10..67 of post(t-d) outer pre(t-d), with post the
   target's rates and pre the source's rates (the window crosses into the
   previous trial; it starts empty at session start). dW += eta * delta * e,
   then clamped so the tract's total weight stays >= 0 (Dale). dW is per session,
   zero at session start, never differentiated; backprop sees it as a constant.
8. eta0 (pilot): from the trunk network, on 16 reversal sessions with the rule off:
   eta0 = median over plastic tracts of 0.01 * mean|W_k| / mean|e_k|, i.e. a reward
   of 1 with V = 0 changes a typical tract by 1 % of its mean |W|.
9. Batches: 64 battery trials (the Stage 1 recipe, shaping over the first 8,000
   steps); session batches of 16 sessions, 8 per task. In the branch, step i is a
   session batch when floor(0.3 i) > floor(0.3 (i-1)), i counted from the branch
   start (2,400 of 8,000). Battery and session draws use separate generators, so
   every arm sees the same trials.
10. Scoring. Reversal: per session, accuracy from the 4th trial after each reversal
   to the block end, then the mean over sessions with >= 1 reversal. Bandit: per
   session, the fraction of better-arm choices on trials 6-30, then the mean.
11. Lesions in session tests: a lesion silences the region's output; the dopamine
   lesion also removes the tonic drive from VTA/SNc and removes delta from the rule.
"""

# ── constants ────────────────────────────────────────────────────────────────
N_TRIALS = 30
TRIAL = 70
S_CUE, S_GO, S_CHOICE, S_REWARD = 10, 15, 24, 45
CUE_END = 25                    # cues on for steps 10..24
MIN_BLOCK, P_GOOD = 8, 0.8
DIR = (4, 0)                    # side 0 = left (direction 4), side 1 = right (direction 0)
N_VISUAL = N_VIS_BATTERY + 4
CH_RULE_REV, CH_RULE_BANDIT, CH_REWARD = N_AUD_BATTERY, N_AUD_BATTERY + 1, N_AUD_BATTERY + 2
N_AUDITORY = N_AUD_BATTERY + 3
INPUT_NOISE = BatteryTiming().input_noise
WINDOW_TRIALS = 4
ELIG_MIN, ELIG_MAX = 10, 67
G_DELTA = 1.0
A_V = 0.3
TRUNK_STEPS, BRANCH_STEPS = 16_000, 8_000
TOTAL_STEPS = TRUNK_STEPS + BRANCH_STEPS
SESSION_SHARE = 0.3
SESSIONS_PER_BATCH = 16
SHAPING_STEPS = 8_000
STRIATUM = ("Caudate", "Putamen", "Nuc_Accumbens")
STAGE4_REGIONS = ("Caudate", "Putamen", "Nuc_Accumbens", "GPe", "GPi", "SNr", "STN", "VTA", "SNc",
                  "Thal_VA", "Thal_VL", "Thal_MD", "PFC", "M1")
# Version A levels for atlas v2 (HANDOFF "Stage 4 - final drive rule").
LEVELS_V2 = {"GPe": 4.0, "GPi": 4.0, "SNr": 4.0, "STN": 1.0, "VTA": 2.0, "SNc": 2.0, "Dentate": 1.0,
             "Interposed_Fastigial": 2.0, "Thal_VA": 1.0, "Thal_VL": 0.5, "Thal_MD": 0.0}
VALID_SEED, TEST_SEED = 424_242, 777_000

DRY = bool(os.environ.get("STAGE4_DRY"))
if DRY:                         # pipeline test only: tiny run, never used for results
    TRUNK_STEPS, BRANCH_STEPS = 4, 6
    TOTAL_STEPS = TRUNK_STEPS + BRANCH_STEPS
    N_TRIALS, MIN_BLOCK, SESSIONS_PER_BATCH, SHAPING_STEPS = 8, 2, 2, 2


def base_of(r: str) -> str:
    return r[:-2] if r.endswith(("_L", "_R")) else r


def tonic_for(sim, levels: Dict[str, float]) -> Dict[str, float]:
    return {r: float(lv) for b, lv in levels.items() if lv
            for r in (b, b + "_L", b + "_R") if r in sim.index}


def make_model(sim, seed: int, levels: Dict[str, float]) -> BrainRNN:
    return BrainRNN(sim, seed=seed, adaptation=True, n_classes=N_CLASSES, n_visual=N_VISUAL,
                    n_auditory=N_AUDITORY, tonic=tonic_for(sim, levels))


class ValueHead(nn.Module):
    """V = w . r_NAc + b, on both NAc populations at the choice step."""

    def __init__(self, sim, units: int):
        super().__init__()
        self.regions = [r for r in ("Nuc_Accumbens_L", "Nuc_Accumbens_R") if r in sim.index]
        self.register_buffer("idx", torch.tensor(sim.indices(self.regions), dtype=torch.long))
        self.lin = nn.Linear(len(self.regions) * units, 1)
        nn.init.zeros_(self.lin.weight)
        nn.init.constant_(self.lin.bias, 0.5)

    def features(self, rates: torch.Tensor) -> torch.Tensor:
        return rates.index_select(1, self.idx).reshape(rates.shape[0], -1)


def plastic_edges(sim) -> List[int]:
    return [i for i, e in enumerate(sim.edges)
            if base_of(e.dst) in STRIATUM and e.neurotransmitter == "Glutamate"]


# ── sessions ─────────────────────────────────────────────────────────────────
@dataclass
class Session:
    task: str                       # "prob_reversal" | "bandit"
    p: torch.Tensor                 # (30, 2) reward probability per option
    correct: torch.Tensor           # (30,) the option the loss teaches (and scoring uses)
    reversals: List[int]            # first trial of each new block (reversal only)
    side: torch.Tensor              # (30,) side of option 0
    uniforms: torch.Tensor          # (30,) reward draws


def _randint(g, lo, hi):            # inclusive
    return lo + int(torch.randint(hi - lo + 1, (1,), generator=g))


def make_reversal(g) -> Session:
    k = _randint(g, 0, 2)
    while True:
        cand = torch.arange(MIN_BLOCK, N_TRIALS - MIN_BLOCK + 1)
        pts = sorted(cand[torch.randperm(len(cand), generator=g)[:k]].tolist()) if k else []
        b = [0] + pts + [N_TRIALS]
        if all(b[i + 1] - b[i] >= MIN_BLOCK for i in range(len(b) - 1)):
            break
    good = torch.zeros(N_TRIALS, dtype=torch.long)
    gopt = _randint(g, 0, 1)
    for i in range(len(b) - 1):
        good[b[i]:b[i + 1]] = gopt
        gopt = 1 - gopt
    p = torch.full((N_TRIALS, 2), 1 - P_GOOD)
    p[torch.arange(N_TRIALS), good] = P_GOOD
    return Session("prob_reversal", p, good, pts, torch.randint(2, (N_TRIALS,), generator=g),
                   torch.rand(N_TRIALS, generator=g))


def make_bandit(g, sd=0.05, lo=0.1, hi=0.9) -> Session:
    p = 0.2 + 0.6 * torch.rand(2, generator=g)
    rows = []
    for _ in range(N_TRIALS):
        rows.append(p.clone())
        p = p + sd * torch.randn(2, generator=g)
        p = torch.where(p > hi, 2 * hi - p, p)
        p = torch.where(p < lo, 2 * lo - p, p)
    P = torch.stack(rows)
    return Session("bandit", P, (P[:, 1] > P[:, 0]).long(), [],
                   torch.randint(2, (N_TRIALS,), generator=g), torch.rand(N_TRIALS, generator=g))


def make_sessions(n: int, seed: int, task: Optional[str] = None) -> List[Session]:
    """``task`` None = half and half (first half reversal)."""
    g = torch.Generator().manual_seed(seed)
    out = []
    for i in range(n):
        t = task or ("prob_reversal" if i < n // 2 else "bandit")
        out.append(make_reversal(g) if t == "prob_reversal" else make_bandit(g))
    return out


def scored_reversal(s: Session, t: int) -> bool:
    for j, p in enumerate(s.reversals):
        end = s.reversals[j + 1] if j + 1 < len(s.reversals) else N_TRIALS
        if p + 3 <= t < end:
            return True
    return False


def loss_included(s: Session, t: int) -> bool:
    return t not in s.reversals


def trial_inputs(sessions: Sequence[Session], trial: int, noise_gen) -> Tuple[torch.Tensor, torch.Tensor]:
    """(B, 70, N_VISUAL), (B, 70, N_AUDITORY) without the reward channel."""
    B = len(sessions)
    vis = torch.zeros(B, TRIAL, N_VISUAL)
    aud = torch.zeros(B, TRIAL, N_AUDITORY)
    rings = [ring(d, 1.0) for d in DIR]
    for b, s in enumerate(sessions):
        side0 = int(s.side[trial])
        vis[b, S_CUE:CUE_END, :N_VIS_BATTERY] = rings[0] + rings[1]
        for opt in (0, 1):
            side = side0 if opt == 0 else 1 - side0
            vis[b, S_CUE:CUE_END, N_VIS_BATTERY + 2 * side + opt] = 1.0
        aud[b, :, CH_RULE_REV if s.task == "prob_reversal" else CH_RULE_BANDIT] = 1.0
    aud[:, :S_GO, CH_FIX] = 1.0
    vis += INPUT_NOISE * torch.randn(vis.shape, generator=noise_gen)
    aud += INPUT_NOISE * torch.randn(aud.shape, generator=noise_gen)
    return vis, aud


def pad_battery(batch):
    """Battery batch -> Stage 4 input widths (extra channels zero)."""
    B, T, _ = batch.visual.shape
    v = torch.zeros(B, T, N_VISUAL)
    a = torch.zeros(B, T, N_AUDITORY)
    v[..., :N_VIS_BATTERY] = batch.visual
    a[..., :N_AUD_BATTERY] = batch.auditory
    batch.visual, batch.auditory = v, a
    return batch


class PaddedModel(nn.Module):
    """Wraps a Stage 4 model so battery code (8 / 36 channels) can call it."""

    def __init__(self, model):
        super().__init__()
        self.m = model

    def forward(self, visual, auditory, record=False):
        B, T, _ = visual.shape
        v = visual.new_zeros(B, T, N_VISUAL)
        a = visual.new_zeros(B, T, N_AUDITORY)
        v[..., :visual.shape[-1]] = visual
        a[..., :auditory.shape[-1]] = auditory
        return self.m(v, a, record=record)


def derangement(n: int, gen) -> torch.Tensor:
    """A random permutation with no fixed points (so a yoked outcome never comes from the same trial)."""
    while True:
        p = torch.randperm(n, generator=gen)
        if not bool((p == torch.arange(n)).any()):
            return p


def eligibility(buf_pre: List[torch.Tensor], buf_post: List[torch.Tensor]) -> Optional[torch.Tensor]:
    """
    ``buf_*[-1]`` is the current step t (the reward step). Returns
    sum over d = ELIG_MIN..ELIG_MAX of post(t-d) outer pre(t-d), shape (B, K, U, U),
    or None if no step is old enough yet.
    """
    n = len(buf_pre)
    lo, hi = max(0, n - 1 - ELIG_MAX), n - 1 - ELIG_MIN
    if hi < lo:
        return None
    return torch.einsum("dbki,dbkj->bkij", torch.stack(buf_post[lo:hi + 1]), torch.stack(buf_pre[lo:hi + 1]))


# ── running sessions ─────────────────────────────────────────────────────────
@dataclass
class RuleConfig:
    on: bool = False
    eta: float = 0.0
    delta_mode: str = "true"        # "true" | "shuffle" (delta from a random trial's sign/size) | "none"
    scramble: bool = False          # yoked feedback: see run_sessions(yoke=...)


def run_sessions(model: BrainRNN, vhead: ValueHead, sessions: Sequence[Session], rule: RuleConfig,
                 noise_seed: int, train: bool = False, plastic: Optional[List[int]] = None,
                 yoke: Optional[torch.Tensor] = None) -> Dict:
    """
    Run a batch of sessions step by step. Scrambled feedback (``rule.scramble``,
    user decision 2026-12-22): the reward input and delta come from ``yoke`` (B, 30),
    the outcomes the same network received on the same sessions in the intact
    condition, in a random within-session order. So reward is independent of the
    current choice and of the hidden correct option, at an exactly matched rate
    (a yoked non-contingent control; contingency degradation: Hammond 1980, J Exp Anal
    Behav 34:297; Balleine & Dickinson 1998, Neuropharmacology 37:407). With ``train`` the session loss is
    backpropagated in 4-trial windows (gradients accumulate; the caller steps the
    optimizer). Returns choices, rewards, deltas and the loss parts.
    """
    B = len(sessions)
    U = model.units
    dev = model.bias.device
    noise_gen = torch.Generator().manual_seed(noise_seed)
    sim = model.sim
    x = torch.zeros(B, model.n_regions, U)
    a = torch.zeros_like(x)
    # V: trained parameters + per-session online change
    dw = torch.zeros(B, vhead.lin.in_features)
    db = torch.zeros(B)
    da_rows = [sim.idx(r) for r in ("VTA", "SNc_L", "SNc_R") if r in sim.index]
    # rule
    K_idx = plastic if plastic is not None else plastic_edges(sim)
    use_rule = rule.on and rule.delta_mode != "none"
    if use_rule:
        k_t = torch.tensor(K_idx, dtype=torch.long)
        src = torch.tensor([sim.idx(sim.edges[k].src) for k in K_idx])
        dst = torch.tensor([sim.idx(sim.edges[k].dst) for k in K_idx])
        model.plastic_edges = k_t
        model.plastic_dW = torch.zeros(B, len(K_idx), U, U)
        buf_pre: List[torch.Tensor] = []
        buf_post: List[torch.Tensor] = []
    n_ce = sum(loss_included(s, t) for s in sessions for t in range(N_TRIALS))
    n_v = B * N_TRIALS
    choices = torch.zeros(B, N_TRIALS, dtype=torch.long)
    rewards = torch.zeros(B, N_TRIALS)
    deltas = torch.zeros(B, N_TRIALS)
    if rule.scramble and (yoke is None or tuple(yoke.shape) != (B, N_TRIALS)):
        raise ValueError("scrambled feedback needs yoke (B, N_TRIALS) from the intact condition")
    scr_perm = torch.stack([derangement(N_TRIALS, noise_gen) for _ in range(B)]) if rule.scramble else None
    ce_sum = 0.0
    v_sum = 0.0
    window_loss = x.new_zeros(())
    hist_delta: List[torch.Tensor] = []
    corr_dir = torch.zeros(B, dtype=torch.long)
    V = r_t = None
    try:
        for trial in range(N_TRIALS):
            vis, aud = trial_inputs(sessions, trial, noise_gen)
            for s in range(TRIAL):
                if s == S_REWARD:
                    if train and trial % WINDOW_TRIALS == 0 and trial > 0:
                        if window_loss.requires_grad:
                            window_loss.backward()
                        window_loss = x.new_zeros(())
                        x, a = x.detach(), a.detach()
                    si = torch.zeros_like(x)
                    for row in da_rows:
                        si[:, row] = G_DELTA * deltas[:, trial].view(B, 1)
                    model.step_input = si
                else:
                    model.step_input = None
                aud_t = aud[:, s]
                if s == S_REWARD:
                    aud_t = aud_t.clone()
                    aud_t[:, CH_REWARD] += r_t
                x, a = model.step(x, vis[:, s], aud_t, a=a)
                r = model.rate(x)
                if use_rule:
                    rd = r.detach()
                    buf_pre.append(rd.index_select(1, src))
                    buf_post.append(rd.index_select(1, dst))
                    if len(buf_pre) > ELIG_MAX + 1:
                        buf_pre.pop(0)
                        buf_post.pop(0)
                if s == S_CHOICE:
                    m1 = r.index_select(1, model.readout_idx).reshape(B, -1)
                    logits = model.readout(m1)
                    side0 = torch.stack([ss.side[trial] for ss in sessions])
                    pick_right = logits[:, DIR[1]] > logits[:, DIR[0]]      # side 1
                    chosen_side = pick_right.long()
                    choice = torch.where(chosen_side == side0, 0, 1)        # option index
                    choices[:, trial] = choice
                    p_ch = torch.stack([ss.p[trial, c] for ss, c in zip(sessions, choice.tolist())])
                    u = torch.stack([ss.uniforms[trial] for ss in sessions])
                    rew = (u < p_ch).float()
                    rewards[:, trial] = rew
                    if rule.scramble:
                        r_t = yoke[torch.arange(B), scr_perm[:, trial]].float()
                        rewards[:, trial] = r_t          # what the network actually received
                    else:
                        r_t = rew
                    feats = vhead.features(r)
                    V = vhead.lin(feats).squeeze(-1) + (dw * feats.detach()).sum(-1) + db
                    delta = (r_t - V).detach()
                    deltas[:, trial] = delta
                    # online V update (normalised LMS), every arm
                    nrm = feats.detach().pow(2).sum(-1) + 1.0
                    dw = dw + (A_V * delta / nrm).view(B, 1) * feats.detach()
                    db = db + A_V * delta / nrm
                    hist_delta.append(delta)
                    if train:
                        sides_correct = torch.stack([ss.side[trial] if int(ss.correct[trial]) == 0
                                                     else 1 - ss.side[trial] for ss in sessions])
                        corr_dir = torch.tensor([DIR[int(sd)] for sd in sides_correct])
                        inc = torch.tensor([loss_included(ss, trial) for ss in sessions], dtype=torch.float)
                        ce = F.cross_entropy(logits, corr_dir, reduction="none")
                        lce = (ce * inc).sum() / max(n_ce, 1)
                        lv = (r_t - V).pow(2).sum() / n_v
                        window_loss = window_loss + lce + lv
                        ce_sum += float(lce) * max(n_ce, 1)
                        v_sum += float(lv) * n_v
                if s == S_REWARD and use_rule:
                    d_gate = deltas[:, trial]
                    if rule.delta_mode == "shuffle":
                        # delta of another session at the same trial (a cyclic shift by a random
                        # nonzero offset, so never the session's own delta)
                        off = 1 + int(torch.randint(max(B - 1, 1), (1,), generator=noise_gen))
                        d_gate = d_gate.roll(off % B if B > 1 else 0)
                    e = eligibility(buf_pre, buf_post)
                    if e is not None:
                        dW = model.plastic_dW + rule.eta * d_gate.view(B, 1, 1, 1) * e
                        W_eff = model.effective_tract_weights().detach().index_select(0, k_t)
                        model.plastic_dW = torch.maximum(dW, -W_eff.unsqueeze(0))
        if train and window_loss.requires_grad:
            window_loss.backward()
    finally:
        model.step_input = None
        model.plastic_dW = None
        model.plastic_edges = None
    return {"choices": choices, "rewards": rewards, "deltas": deltas,
            "ce": ce_sum / max(n_ce, 1), "v": v_sum / n_v}


def score(sessions: Sequence[Session], choices: torch.Tensor) -> Dict[str, float]:
    rev, rev_first, rev_later, ban = [], [], [], []
    for s, ch in zip(sessions, choices):
        if s.task == "prob_reversal":
            if not s.reversals:
                continue
            ok = [float(ch[t] == s.correct[t]) for t in range(N_TRIALS) if scored_reversal(s, t)]
            if not ok:
                continue
            rev.append(sum(ok) / len(ok))
            for j, p in enumerate(s.reversals):
                end = s.reversals[j + 1] if j + 1 < len(s.reversals) else N_TRIALS
                okj = [float(ch[t] == s.correct[t]) for t in range(p + 3, end)]
                if okj:
                        (rev_first if j == 0 else rev_later).append(sum(okj) / len(okj))
        else:
            ok = [float(s.p[t, ch[t]] >= s.p[t, 1 - ch[t]]) for t in range(5, N_TRIALS)]
            ban.append(sum(ok) / len(ok))
    m = lambda v: sum(v) / len(v) if v else float("nan")
    sd = lambda v: (sum((q - m(v)) ** 2 for q in v) / max(len(v) - 1, 1)) ** 0.5 if v else float("nan")
    return {"reversal": m(rev), "reversal_n": len(rev), "reversal_se": sd(rev) / max(len(rev), 1) ** 0.5,
            "reversal_first": m(rev_first), "reversal_later": m(rev_later),
            "bandit": m(ban), "bandit_n": len(ban), "bandit_se": sd(ban) / max(len(ban), 1) ** 0.5}


@torch.no_grad()
def evaluate_sessions(model, vhead, n: int, seed: int, rule: RuleConfig, batch: int = 128,
                      task: Optional[str] = None, lesion: Sequence[str] = (),
                      yoke: Optional[Dict[str, torch.Tensor]] = None) -> Dict:
    """
    n sessions per task (or of ``task``), same sessions for every arm (seeded).
    ``out["_rewards"][task]`` is the (n, 30) outcome tensor, the yoke for a later
    scrambled-feedback run of the same network (``yoke=``).
    """
    tasks = [task] if task else ["prob_reversal", "bandit"]
    saved_tonic = model.tonic.clone()
    rng = torch.get_rng_state()
    if any(base_of(r) in ("VTA", "SNc") for r in lesion):
        # dopamine lesion: the rule reads delta directly, so remove delta from it too
        rule = RuleConfig(on=rule.on, eta=rule.eta, delta_mode="none", scramble=rule.scramble)
    if lesion:
        model.lesion(*lesion)
        for r in lesion:            # a silenced region also loses its tonic drive
            model.tonic[model.sim.idx(r)] = 0.0
    try:
        out = {"_rewards": {}}
        for ti, t in enumerate(tasks):
            S = make_sessions(n, seed + 7919 * ti, task=t)
            ch, rw = [], []
            for i in range(0, n, batch):
                part = S[i:i + batch]
                torch.manual_seed(seed + 31 * i + ti)          # same network noise for every arm
                y = yoke[t][i:i + batch] if rule.scramble else None
                res = run_sessions(model, vhead, part, rule, noise_seed=seed + 31 * i + ti, yoke=y)
                ch.append(res["choices"])
                rw.append(res["rewards"])
            out["_rewards"][t] = torch.cat(rw)
            out["reward_rate_" + t] = float(out["_rewards"][t].mean())
            out.update({k: v for k, v in score(S, torch.cat(ch)).items()
                        if (t == "prob_reversal") == k.startswith("reversal")})
        return out
    finally:
        model.heal()
        model.tonic.copy_(saved_tonic)
        torch.set_rng_state(rng)


# ── eta0 ─────────────────────────────────────────────────────────────────────
@torch.no_grad()
def measure_eta0(model, vhead, seed: int = 99) -> Dict:
    """eta0 = median_k 0.01 * mean|W_k| / mean|e_k| over 16 reversal sessions (rule off)."""
    sim = model.sim
    K_idx = plastic_edges(sim)
    src = torch.tensor([sim.idx(sim.edges[k].src) for k in K_idx])
    dst = torch.tensor([sim.idx(sim.edges[k].dst) for k in K_idx])
    S = make_sessions(16, seed, task="prob_reversal")
    torch.manual_seed(seed)
    noise_gen = torch.Generator().manual_seed(seed)
    x = torch.zeros(16, model.n_regions, model.units)
    a = torch.zeros_like(x)
    pre_b, post_b, es = [], [], []
    for trial in range(N_TRIALS):
        vis, aud = trial_inputs(S, trial, noise_gen)
        for s in range(TRIAL):
            x, a = model.step(x, vis[:, s], aud[:, s], a=a)
            r = model.rate(x)
            pre_b.append(r.index_select(1, src))
            post_b.append(r.index_select(1, dst))
            pre_b, post_b = pre_b[-(ELIG_MAX + 1):], post_b[-(ELIG_MAX + 1):]
            e = eligibility(pre_b, post_b) if s == S_REWARD else None
            if e is not None:
                es.append(e.abs().mean((0, 2, 3)))
    e_mean = torch.stack(es).mean(0)
    W = model.effective_tract_weights().index_select(0, torch.tensor(K_idx)).abs().mean((1, 2))
    ratio = 0.01 * W / e_mean
    return {"eta0": float(ratio.median()), "per_tract": ratio.tolist(), "n_tracts": len(K_idx)}


# ── network checks (silence, chain, sign) on a given model ───────────────────
@torch.no_grad()
def network_checks(model, min_effect: float = 0.01) -> Dict:
    from .scripts import stage4_tonic_levels as L
    sim = model.sim
    b = pad_battery(Battery(BatteryTiming()).sample(128, generator=torch.Generator().manual_seed(5)))
    base = L.run(model, b)
    st = L.region_stats(sim, base)
    silent = sorted(r for r, (mu, act) in st.items() if mu < 0.01 or act < 0.10)
    need = [r for x in STAGE4_REGIONS for r in L.regions_of(sim, x)]
    stri = [r for x in STRIATUM for r in L.regions_of(sim, x)]
    chain = {}
    for c in (+0.5, -0.5):
        d = (L.run(model, b, {r: c for r in stri}, 20, 40) - base)[:, 25:40].mean((0, 1, 3))
        chain[c] = {r: float(d[sim.idx(r)]) for r in stri + ["GPi_L", "GPi_R", "SNr_L", "SNr_R", "Thal_VA_L",
                                                              "Thal_VA_R", "Thal_MD_L", "Thal_MD_R"]}
    da = {}
    for dl in (+0.5, -0.5, +0.8, -0.8):
        d = (L.run(model, b, {"VTA": dl, "SNc_L": dl, "SNc_R": dl}, 20, 25) - base)[:, 20:30].mean((0, 1, 3))
        da[dl] = {r: float(d[sim.idx(r)]) for r in ("VTA", "SNc_L", "SNc_R")}
    m_ = min_effect
    a_ok = all(chain[0.5][r] < -m_ and chain[-0.5][r] > m_ for r in ("GPi_L", "GPi_R", "SNr_L", "SNr_R")) and \
        all(chain[0.5][r] > m_ and chain[-0.5][r] < -m_ for r in ("Thal_VA_L", "Thal_VA_R", "Thal_MD_L", "Thal_MD_R"))
    b_ok = not any(r in silent for r in need)
    c_ok = all((v[r] > 0) == (dl > 0) and abs(v[r]) > m_ for dl, v in da.items() for r in v)
    stri_rest = sum(st[r][0] for r in stri) / len(stri)
    stri_resp = sum(chain[0.5][r] for r in stri) / len(stri)
    return {"pass": a_ok and b_ok and c_ok, "a": a_ok, "b": b_ok, "c": c_ok, "silent": silent,
            "silent_needed": [r for r in need if r in silent],
            "rates": {r: [round(st[r][0], 3), round(st[r][1], 2)] for r in need},
            "striatum_rest": stri_rest, "striatum_response_plus05": stri_resp,
            "chain": chain, "dopamine": {str(k): v for k, v in da.items()}}


# ── training ─────────────────────────────────────────────────────────────────
def is_session_step(step: int) -> bool:
    """Global step (1-based). Session batches only in the branch."""
    if step <= TRUNK_STEPS:
        return False
    i = step - TRUNK_STEPS
    return math.floor(SESSION_SHARE * i) > math.floor(SESSION_SHARE * (i - 1))


def build(seed: int, wiring: str, levels: Dict[str, float]):
    if wiring == "v2":
        sim = build_sim_graph(verbose=False)
    elif wiring == "v0":
        sim = build_sim_graph(verbose=False, version=0)
    elif wiring.startswith("pm"):
        sim = shuffle_sim_graph(build_sim_graph(verbose=False), seed, match_paths=True)
    else:
        raise ValueError(wiring)
    torch.manual_seed(seed)
    model = make_model(sim, seed, levels)
    vhead = ValueHead(sim, model.units)
    return sim, model, vhead


def save_state(path, step, model, vhead, opt, sched, gens, extra):
    torch.save({"step": step, "model": model.state_dict(), "vhead": vhead.state_dict(),
                "opt": opt.state_dict(), "sched": sched.state_dict(),
                "gens": {k: g.get_state() for k, g in gens.items()},
                "torch_rng": torch.get_rng_state(), "tonic": dict(model.tonic_levels),
                "atlas": atlas_identity(model.sim), **extra}, path + ".tmp")
    os.replace(path + ".tmp", path)


# ── slow homeostatic excitability (user decision 2026-12-23; exploratory) ─────
HOMEO_MIN_RATE = 0.01       # units below this at init have no set point (silent at baseline)
HOMEO_SETPOINT_BATCHES = 4  # full-difficulty battery batches (generator seed 5) for the set point


@torch.no_grad()
def homeo_setpoint(model) -> torch.Tensor:
    """Each unit's own mean rate in the untrained network: over all steps and trials of
    HOMEO_SETPOINT_BATCHES battery batches of 128 at full difficulty (the same measure the
    update uses during training). Restores the global RNG, so training noise is unchanged."""
    from .scripts import stage4_tonic_levels as L
    rng = torch.get_rng_state()
    try:
        g = torch.Generator().manual_seed(5)
        bat = Battery(BatteryTiming())
        acc = torch.zeros(model.n_regions, model.units)
        for _ in range(HOMEO_SETPOINT_BATCHES):
            acc += L.run(model, pad_battery(bat.sample(128, generator=g))).mean((0, 1))
        return acc / HOMEO_SETPOINT_BATCHES
    finally:
        torch.set_rng_state(rng)


@torch.no_grad()
def homeostasis_update(model, r0: torch.Tensor, tau: float) -> Dict[str, float]:
    """h_u += (r0_u - rbar_u) / tau for every unit with a set point; rbar_u is the unit's
    detached mean rate over the optimizer step just taken (all steps, all trials)."""
    acc, n = model.rate_track
    rbar = acc / max(n, 1)
    mask = (r0 >= HOMEO_MIN_RATE).float()
    model.homeo.add_(mask * (r0 - rbar) / tau)
    model.rate_track = None
    err = (mask * (rbar - r0)).abs().sum() / mask.sum()
    return {"homeo_mean_abs_err": float(err), "homeo_mean_abs_h": float(model.homeo.abs().mean())}


@torch.no_grad()
def periodic_check(model, step: int, with_battery: bool) -> Dict:
    """Checks a-c and all region rates, RNG-neutral (training noise unchanged)."""
    from .scripts import stage4_tonic_levels as L
    rng = torch.get_rng_state()
    was = model.training
    try:
        model.eval()
        c = network_checks(model)
        b = pad_battery(Battery(BatteryTiming()).sample(128, generator=torch.Generator().manual_seed(5)))
        st = L.region_stats(model.sim, L.run(model, b))
        row = {"step": step, "kind": "check", "a": c["a"], "b": c["b"], "c": c["c"], "silent": c["silent"],
               "silent_needed": c["silent_needed"], "striatum_rest": c["striatum_rest"],
               "striatum_response_plus05": c["striatum_response_plus05"], "chain": c["chain"],
               "dopamine": c["dopamine"],
               "region_rates": {r: [round(mu, 4), round(act, 3)] for r, (mu, act) in st.items()},
               "homeo_by_region": {r: round(float(model.homeo[model.sim.idx(r)].mean()), 4)
                                   for r in model.sim.regions},
               "homeo_abs_max_by_region": {r: [round(float(model.homeo[model.sim.idx(r)].abs().mean()), 4),
                                               round(float(model.homeo[model.sim.idx(r)].abs().max()), 4)]
                                           for r in model.sim.regions},
               "bias_by_region": {r: round(float(model.bias[model.sim.idx(r)].mean()), 4)
                                  for r in model.sim.regions}}
        W = model.effective_tract_weights().abs().mean((1, 2))
        watch = ("GPi", "SNr", "Thal_VA", "Thal_MD")
        row["tract_mean_abs_w"] = {f"{e.src}->{e.dst}": round(float(W[k]), 5) for k, e in
                                   enumerate(model.sim.edges) if base_of(e.src) in watch}
        if with_battery:
            row["battery_mean"] = battery_mean(model)
        return row
    finally:
        torch.set_rng_state(rng)
        model.train(was)


def train(seed: int, out_dir: str, *, wiring: str = "v2", levels: Optional[Dict[str, float]] = None,
          arm: str = "trunk", eta: float = 0.0, start_from: Optional[str] = None,
          stop_at: Optional[int] = None, state_every: int = 500, eval_at: Sequence[int] = (),
          stop_file: Optional[str] = None, log_every: int = 50, n_valid: int = 512,
          lr: float = RECIPE["lr"], homeo_tau: Optional[float] = None, check_every: int = 0,
          battery_every: int = 0, keep_at: Sequence[int] = ()) -> Optional[str]:
    """
    ``arm`` "trunk" runs global steps 1..TRUNK_STEPS (battery only). Any other arm
    ("A2", "A3", ...) loads ``start_from`` (the trunk state) and runs to
    ``stop_at`` (default TOTAL_STEPS); the rule is on when ``eta`` > 0.
    Resumes from ``<out_dir>/<arm>.state.pt`` if present. Returns the final path,
    or None on a clean stop.
    """
    levels = dict(LEVELS_V2 if levels is None else levels)
    os.makedirs(out_dir, exist_ok=True)
    tag = arm if eta == 0 or arm == "trunk" else f"{arm}_eta{eta:.3g}"
    state_path = os.path.join(out_dir, f"{tag}.state.pt")
    log_path = os.path.join(out_dir, f"{tag}.jsonl")
    sim, model, vhead = build(seed, wiring, levels)
    params = list(model.parameters()) + list(vhead.parameters())
    opt = torch.optim.Adam(params, lr=lr)
    hold = RECIPE["hold"] if not DRY else dict(warmup=1, decay_end=3, hold_lr=3e-4, final=2)
    sched = torch.optim.lr_scheduler.LambdaLR(opt, hold_schedule_lambda(
        TOTAL_STEPS, lr, int(hold["warmup"]), int(hold["decay_end"]), float(hold["hold_lr"]), int(hold["final"])))
    gens = {"battery": torch.Generator().manual_seed(seed + 1),
            "sessions": torch.Generator().manual_seed(seed + 2)}
    end = TRUNK_STEPS if arm == "trunk" else (stop_at or TOTAL_STEPS)
    src = state_path if os.path.exists(state_path) else start_from
    step0 = 0
    r0 = None
    if homeo_tau and not src:
        r0 = homeo_setpoint(model)
    if src:
        st = torch.load(src, map_location="cpu", weights_only=False)
        model.load_state_dict(st["model"])
        vhead.load_state_dict(st["vhead"])
        opt.load_state_dict(st["opt"])
        sched.load_state_dict(st["sched"])
        for k, g in gens.items():
            g.set_state(st["gens"][k])
        torch.set_rng_state(st["torch_rng"])
        step0 = st["step"]
        assert st["tonic"] == model.tonic_levels, "tonic levels differ from the saved state"
        if "homeo" in st:
            model.homeo.copy_(st["homeo"])
        assert bool(homeo_tau) == ("homeo_r0" in st), "homeostasis setting differs from the saved state"
        r0 = st.get("homeo_r0")
        print(f"[state] {tag}: from {src} at step {step0}", flush=True)
    rule = RuleConfig(on=eta > 0, eta=eta)
    plastic = plastic_edges(sim)
    meta = {"stage": 4, "seed": seed, "wiring": wiring, "arm": arm, "eta": eta, "levels": levels,
            "atlas": atlas_identity(sim), "plastic_tracts": len(plastic), "dt_ms": DT_MS, "lr": lr,
            "trunk_steps": TRUNK_STEPS, "total_steps": TOTAL_STEPS, "session_share": SESSION_SHARE,
            "dry": DRY, "homeo_tau": homeo_tau}
    print(f"[train] {json.dumps(meta)}", flush=True)
    bat = Battery(BatteryTiming())
    t0 = time.time()
    acc_b, n_b = 0.0, 0
    for step in range(step0 + 1, end + 1):
        bat.shaping = min(1.0, (step - 1) / SHAPING_STEPS)
        model.train()
        opt.zero_grad(set_to_none=True)
        if r0 is not None:
            model.rate_track = [torch.zeros(model.n_regions, model.units), 0]
        if is_session_step(step):
            sess_seed = int(torch.randint(2 ** 31 - 1, (1,), generator=gens["sessions"]))
            S = make_sessions(SESSIONS_PER_BATCH, sess_seed)
            res = run_sessions(model, vhead, S, rule, noise_seed=sess_seed + 1, train=True, plastic=plastic)
            row = {"step": step, "kind": "session", "ce": res["ce"], "v": res["v"],
                   **{k: v for k, v in score(S, res["choices"]).items() if not k.endswith(("_n", "_se"))}}
        else:
            batch = pad_battery(bat.sample(RECIPE["batch_size"], generator=gens["battery"]))
            parts = trial_loss(model(batch.visual, batch.auditory), batch)
            parts["loss"].backward()
            row = {"step": step, "kind": "battery", "loss": float(parts["loss"])}
        torch.nn.utils.clip_grad_norm_(params, 1.0)
        opt.step()
        sched.step()
        if r0 is not None:
            row.update(homeostasis_update(model, r0, homeo_tau))
        if check_every and (step % check_every == 0 or step == end):
            chk = periodic_check(model, step, bool(battery_every) and (step % battery_every == 0 or step == end))
            with open(log_path, "a") as fh:
                fh.write(json.dumps(chk, default=float) + "\n")
            print(f"[check] {tag} step {step}: a={chk['a']} b={chk['b']} c={chk['c']} "
                  f"silent_needed={chk['silent_needed']} battery={chk.get('battery_mean')}", flush=True)
        if step % log_every == 0 or row["kind"] == "session" and step % 10 == 0:
            row["sec"] = round(time.time() - t0, 1)
            row["lr"] = sched.get_last_lr()[0]
            with open(log_path, "a") as fh:
                fh.write(json.dumps(row) + "\n")
            if step % log_every == 0:
                print(f"  {tag} step {step}/{end} {row} ", flush=True)
        if step in eval_at:
            ev = evaluate_sessions(model, vhead, n_valid, VALID_SEED, rule)
            ev.pop("_rewards")
            with open(log_path, "a") as fh:
                fh.write(json.dumps({"step": step, "kind": "valid", **ev}) + "\n")
            print(f"[valid] {tag} step {step}: {ev}", flush=True)
        stop = stop_file and os.path.exists(stop_file)
        if step % state_every == 0 or stop or step == end:
            save_state(state_path, step, model, vhead, opt, sched, gens, {"meta": meta, **homeo_extra(model, r0)})
        if step in keep_at:
            save_state(os.path.join(out_dir, f"{tag}.step{step}.pt"), step, model, vhead, opt, sched, gens,
                       {"meta": meta, **homeo_extra(model, r0)})
        if stop and step < end:
            print(f"[state] {tag}: clean stop at step {step}", flush=True)
            return None
    final = os.path.join(out_dir, f"{tag}.final.pt")
    save_state(final, end, model, vhead, opt, sched, gens, {"meta": meta, **homeo_extra(model, r0)})
    print(f"[train] {tag}: saved {final} ({time.time() - t0:.0f}s)", flush=True)
    return final


def homeo_extra(model, r0) -> Dict:
    return {} if r0 is None else {"homeo": model.homeo.clone(), "homeo_r0": r0}


def load(path: str):
    st = torch.load(path, map_location="cpu", weights_only=False)
    meta = st["meta"]
    sim, model, vhead = build(meta["seed"], meta["wiring"], meta["levels"])
    model.load_state_dict(st["model"])
    if "homeo" in st:
        model.homeo.copy_(st["homeo"])
    vhead.load_state_dict(st["vhead"])
    return model, vhead, meta, st


def battery_mean(model) -> float:
    return summarize(evaluate_battery(PaddedModel(model), trials=256))["mean_all"]


def _valid_rows(path: str) -> Dict[int, Dict]:
    rows = {}
    with open(path) as fh:
        for line in fh:
            r = json.loads(line)
            if r.get("kind") == "valid":
                rows[r["step"]] = r
    return rows


def pilot_summary(d: str, eta0: float) -> Dict:
    """
    Applies the preset rules (HANDOFF revision 4, Pilot, and addition (f)):
      selection: highest post-reversal accuracy among eta values whose battery mean is
      within 2 points of the trunk's; values within 1 point tie and go to the smaller;
      none qualifies -> stop.
      enough sessions: A2 at 100 % of phase 2 >= 0.63 and gain from 80 % to 100 % < 2 points.
      end-of-training checks: stop if any check fails.
    """
    trunk = json.load(open(os.path.join(d, "check_trunk.json")))
    tb = trunk["battery_mean"]
    e80 = TRUNK_STEPS + int(0.8 * BRANCH_STEPS)
    out = {"eta0": eta0, "trunk_battery": tb, "trunk_checks_pass": trunk["pass"],
           "trunk_striatum": [trunk["striatum_rest"], trunk["striatum_response_plus05"]], "arms": {}}
    a2v = _valid_rows(os.path.join(d, "A2.jsonl"))
    a2c = json.load(open(os.path.join(d, "check_A2.json")))
    out["arms"]["A2"] = {"valid_80": a2v.get(e80), "valid_100": a2v.get(TOTAL_STEPS),
                         "battery": a2c["battery_mean"], "checks_pass": a2c["pass"],
                         "silent_needed": a2c["silent_needed"],
                         "striatum": [a2c["striatum_rest"], a2c["striatum_response_plus05"]]}
    r100 = a2v[TOTAL_STEPS]["reversal"]
    r80 = a2v[e80]["reversal"]
    out["enough_sessions"] = {"A2_reversal_100": r100, "A2_reversal_80": r80,
                              "pass": r100 >= 0.63 and (r100 - r80) < 0.02}
    cands = []
    for f in (1 / 3, 1.0, 3.0):
        eta = eta0 * f
        tag = f"A3_eta{eta:.3g}"
        v = _valid_rows(os.path.join(d, f"{tag}.jsonl"))[TOTAL_STEPS]
        c = json.load(open(os.path.join(d, f"check_{tag}.json")))
        out["arms"][tag] = {"eta": eta, "valid_100": v, "battery": c["battery_mean"],
                            "battery_change": c["battery_mean"] - tb, "checks_pass": c["pass"],
                            "silent_needed": c["silent_needed"],
                            "striatum": [c["striatum_rest"], c["striatum_response_plus05"]]}
        out["arms"][tag]["battery_minus_A2"] = c["battery_mean"] - a2c["battery_mean"]   # descriptive
        if abs(c["battery_mean"] - tb) <= 0.02:
            cands.append((eta, v["reversal"]))
    chosen = None
    if cands:
        best = max(r for _, r in cands)
        chosen = min(eta for eta, r in cands if best - r <= 0.01)
    out["chosen_eta"] = chosen
    out["end_checks_pass"] = all(x["checks_pass"] for x in out["arms"].values())
    out["stop"] = [k for k, ok in (("no eta qualifies", chosen is not None),
                                   ("enough-sessions criterion", out["enough_sessions"]["pass"]),
                                   ("end-of-training checks", out["end_checks_pass"]),
                                   ("post-trunk checks", trunk["pass"])) if not ok]
    return out


# ── main-run tests and bars ──────────────────────────────────────────────────
STRIATUM_LESION = ("Caudate_L", "Caudate_R", "Putamen_L", "Putamen_R", "Nuc_Accumbens_L", "Nuc_Accumbens_R")
DOPAMINE_LESION = ("VTA", "SNc_L", "SNc_R")
MAP_LESIONS = {"lesion_habenula": ("Habenula_L", "Habenula_R"), "lesion_gpi": ("GPi_L", "GPi_R"),
               "lesion_amygdala": ("Amygdala_L", "Amygdala_R"),
               "lesion_hippocampus": ("Hippocampus_L", "Hippocampus_R")}
N_TEST = 2048 if not DRY else 8


def conditions_for(eta: float, descriptive_map: bool = False) -> Dict[str, Tuple[RuleConfig, Tuple[str, ...]]]:
    """Test conditions (pre-registration revision 4): name -> (rule, lesion)."""
    on = RuleConfig(on=eta > 0, eta=eta)
    c = {"on": (on, ())}
    if eta > 0:
        c["off"] = (RuleConfig(on=False), ())
        c["shuffle"] = (RuleConfig(on=True, eta=eta, delta_mode="shuffle"), ())
    c["scramble"] = (RuleConfig(on=on.on, eta=eta, scramble=True), ())
    c["lesion_striatum"] = (on, STRIATUM_LESION)
    c["lesion_dopamine"] = (on, DOPAMINE_LESION)
    if descriptive_map:
        c.update({k: (on, v) for k, v in MAP_LESIONS.items()})
    return c


def match_battery(model, lesion: Sequence[str] = ()) -> float:
    """Battery score for the lesion bar: match family at the trained delays (4-30)."""
    if lesion:
        model.lesion(*lesion)
    try:
        res = evaluate_battery(PaddedModel(model), trials=512, tasks=MATCH_FAMILY)
        return sum(res[t]["acc"] for t in MATCH_FAMILY) / len(MATCH_FAMILY)
    finally:
        model.heal()


def run_tests(state: str, out: str, eta: float, n: int = N_TEST, descriptive_map: bool = False) -> Dict:
    """All conditions on TEST_SEED sessions (the same for every arm). Resumable per condition."""
    model, vhead, meta, st = load(state)
    res = json.load(open(out)) if os.path.exists(out) else {}
    res.update({"state": state, "step": st["step"], "eta": eta, "arm": meta["arm"], "seed": meta["seed"],
                "n_sessions_per_task": n})
    yoke_path = out + ".yoke.pt"
    for name, (rule, lesion) in conditions_for(eta, descriptive_map).items():
        if name in res:
            continue
        t0 = time.time()
        yoke = torch.load(yoke_path) if rule.scramble else None
        ev = evaluate_sessions(model, vhead, n, TEST_SEED, rule, lesion=lesion, yoke=yoke)
        rw = ev.pop("_rewards")
        if name == "on":
            torch.save(rw, yoke_path)
        ev["sec"] = round(time.time() - t0, 1)
        res[name] = ev
        with open(out + ".tmp", "w") as fh:
            json.dump(res, fh, indent=1, default=float)
        os.replace(out + ".tmp", out)
        print(f"[test] {meta['arm']} s{meta['seed']} {name}: {ev}", flush=True)
    for key, lesion in (("battery_intact", ()), ("battery_lesion_striatum", STRIATUM_LESION)):
        if key not in res:
            res[key] = match_battery(model, lesion)
            with open(out + ".tmp", "w") as fh:
                json.dump(res, fh, indent=1, default=float)
            os.replace(out + ".tmp", out)
    return res


def seed_bars(a3: Dict, a2: Dict) -> Dict:
    """Pre-registered bars for one seed (revision 4; margins user-fixed)."""
    r = lambda d, c, k="reversal": d[c][k]
    on = r(a3, "on")
    dopa = {"vs_off": on - r(a3, "off"), "vs_shuffle": on - r(a3, "shuffle"), "vs_A2": on - r(a2, "on"),
            "A3_on": on}
    dopa["pass"] = min(dopa["vs_off"], dopa["vs_shuffle"], dopa["vs_A2"]) >= 0.05 and on >= 0.63
    les = {}
    for task, key in (("reversal", "reversal"), ("bandit", "bandit")):
        above = r(a3, "on", key) - 0.5
        cut = r(a3, "on", key) - r(a3, "lesion_striatum", key)
        les[task] = {"above_chance": above, "cut": cut, "pass": above > 0 and cut >= 0.5 * above}
    les["battery_drop"] = a3["battery_intact"] - a3["battery_lesion_striatum"]
    d3 = r(a3, "on") - r(a3, "lesion_striatum")
    d2 = r(a2, "on") - r(a2, "lesion_striatum")
    les["A3_minus_A2_deficit"] = d3 - d2
    les["pass"] = les["reversal"]["pass"] and les["bandit"]["pass"] and les["battery_drop"] <= 0.05 \
        and les["A3_minus_A2_deficit"] >= 0.05
    valid = {"A3_scramble": r(a3, "scramble"), "A2_scramble": r(a2, "scramble")}
    valid["pass"] = valid["A3_scramble"] <= 0.55 and valid["A2_scramble"] <= 0.55
    return {"dopamine": dopa, "lesion": les, "validity": valid,
            "A2_on": r(a2, "on"), "A2_at_least_063": r(a2, "on") >= 0.63}


def main_summary(d: str, seeds: Sequence[int]) -> Dict:
    per, missing = {}, []
    for sd in seeds:
        f3, f2 = os.path.join(d, f"s{sd}", "test_A3.json"), os.path.join(d, f"s{sd}", "test_A2.json")
        try:
            per[sd] = seed_bars(json.load(open(f3)), json.load(open(f2)))
        except (FileNotFoundError, KeyError):
            missing.append(sd)
    k = lambda bar: sum(per[s][bar]["pass"] for s in per)
    return {"seeds": per, "missing": missing,
            "pass_rate": {b: f"{k(b)}/{len(seeds)}" for b in ("dopamine", "lesion", "validity")},
            "stage4_pass": not missing and all(per[s][b]["pass"] for s in per
                                               for b in ("dopamine", "lesion", "validity"))}


# ── timing benchmark under main-run contention ───────────────────────────────
def bench(state: str, eta: float) -> Dict:
    import resource
    model, vhead, meta, st = load(state)
    params = list(model.parameters()) + list(vhead.parameters())
    bat = Battery(BatteryTiming())
    g = torch.Generator().manual_seed(0)
    out = {}
    t = []
    for i in range(3):
        b = pad_battery(bat.sample(RECIPE["batch_size"], generator=g))
        t0 = time.time()
        trial_loss(model(b.visual, b.auditory), b)["loss"].backward()
        t.append(time.time() - t0)
    out["battery_step"] = sorted(t)[1]
    for key, rule in (("session_on", RuleConfig(on=True, eta=eta)), ("session_off", RuleConfig(on=False))):
        S = make_sessions(SESSIONS_PER_BATCH, 5)
        t0 = time.time()
        run_sessions(model, vhead, S, rule, noise_seed=6, train=True)
        out[key] = time.time() - t0
    model.zero_grad(set_to_none=True)
    with torch.no_grad():
        for key, rule in (("eval_on_per_session", RuleConfig(on=True, eta=eta)),
                          ("eval_off_per_session", RuleConfig(on=False))):
            S = make_sessions(128, 7, task="prob_reversal")      # the evaluation batch size
            t0 = time.time()
            run_sessions(model, vhead, S, rule, noise_seed=8)
            out[key] = (time.time() - t0) / 128
    out["max_rss_gb"] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 2 ** 30
    return out


def main(argv=None):
    p = argparse.ArgumentParser(prog="python -m brain_sim.stage4")
    sub = p.add_subparsers(dest="cmd", required=True)
    t = sub.add_parser("train")
    t.add_argument("--seed", type=int, required=True)
    t.add_argument("--out", required=True)
    t.add_argument("--arm", default="trunk")
    t.add_argument("--eta", type=float, default=0.0)
    t.add_argument("--start-from", default=None)
    t.add_argument("--stop-at", type=int, default=None)
    t.add_argument("--stop-file", default=None)
    t.add_argument("--eval-at", type=int, nargs="*", default=[])
    t.add_argument("--n-valid", type=int, default=512)
    t.add_argument("--state-every", type=int, default=500)
    t.add_argument("--homeo-tau", type=float, default=None, help="exploratory homeostatic rule (steps)")
    t.add_argument("--check-every", type=int, default=0)
    t.add_argument("--battery-every", type=int, default=0)
    t.add_argument("--keep-at", type=int, nargs="*", default=[])
    c = sub.add_parser("check")
    c.add_argument("--state", required=True)
    c.add_argument("--out", required=True)
    c.add_argument("--battery", action="store_true")
    e = sub.add_parser("eta0")
    e.add_argument("--state", required=True)
    e.add_argument("--out", required=True)
    v = sub.add_parser("valid")
    v.add_argument("--state", required=True)
    v.add_argument("--out", required=True)
    v.add_argument("--n", type=int, default=512)
    v.add_argument("--eta", type=float, default=0.0)
    tt = sub.add_parser("test")
    tt.add_argument("--state", required=True)
    tt.add_argument("--out", required=True)
    tt.add_argument("--eta", type=float, default=0.0)
    tt.add_argument("--n", type=int, default=N_TEST)
    tt.add_argument("--map", action="store_true")
    bn = sub.add_parser("bench")
    bn.add_argument("--state", required=True)
    bn.add_argument("--eta", type=float, required=True)
    bn.add_argument("--out", required=True)
    ms = sub.add_parser("main-summary")
    ms.add_argument("--dir", required=True)
    ms.add_argument("--seeds", type=int, nargs="+", default=list(range(7)))
    ps = sub.add_parser("pilot-summary")
    ps.add_argument("--dir", required=True)
    ps.add_argument("--eta0", type=float, required=True)
    a = p.parse_args(argv)
    if a.cmd == "test":
        run_tests(a.state, a.out, a.eta, a.n, a.map)
        return
    if a.cmd == "bench":
        r = bench(a.state, a.eta)
        json.dump(r, open(a.out, "w"))
        print(json.dumps(r))
        return
    if a.cmd == "main-summary":
        print(json.dumps(main_summary(a.dir, a.seeds), indent=1, default=float))
        return
    if a.cmd == "pilot-summary":
        print(json.dumps(pilot_summary(a.dir, a.eta0), indent=1, default=float))
        return
    if a.cmd == "train":
        r = train(a.seed, a.out, arm=a.arm, eta=a.eta, start_from=a.start_from, stop_at=a.stop_at,
                  stop_file=a.stop_file, eval_at=a.eval_at, n_valid=a.n_valid, state_every=a.state_every,
                  homeo_tau=a.homeo_tau, check_every=a.check_every, battery_every=a.battery_every,
                  keep_at=a.keep_at)
        raise SystemExit(0 if r else 75)
    model, vhead, meta, st = load(a.state)
    if a.cmd == "check":
        res = network_checks(model)
        res["step"] = st["step"]
        if a.battery:
            res["battery_mean"] = battery_mean(model)
    elif a.cmd == "eta0":
        res = measure_eta0(model, vhead)
    else:
        res = evaluate_sessions(model, vhead, a.n, VALID_SEED, RuleConfig(on=a.eta > 0, eta=a.eta))
        res.pop("_rewards")
        res.update({"step": st["step"], "eta": a.eta, "battery_mean": battery_mean(model)})
    with open(a.out + ".tmp", "w") as fh:
        json.dump(res, fh, indent=1, default=float)
    os.replace(a.out + ".tmp", a.out)
    print(json.dumps({k: v for k, v in res.items() if k not in ("chain", "rates", "per_tract")}, default=float))


if __name__ == "__main__":
    main()
