"""
Stage 1 task battery: the 20 tasks of Yang et al. 2019 (Nat. Neurosci.
22:297-306), ported to this model's inputs and outputs, plus three added tasks
(interval reproduction, feedback-cued reversal, stop cue).

The pre-registration in HANDOFF.md ("Stage 1 — task battery") is the
specification; the places where it left a detail open are listed in
``IMPLEMENTATION_NOTES`` and in HANDOFF, written before any run.

Inputs (still only through the frozen sensory relays):

    LGB  visual   [0:8]   modality-1 ring, 8 directions
    MGB  auditory [0:8]   modality-2 ring, 8 directions
                  [8]     fixation (on = "do not answer yet")
                  [9:32]  rule cue, one channel per task (23), on all trial
                  [32]    click            (interval reproduction)
                  [33]    "keep" cue       (reversal)
                  [34]    "reverse" cue    (reversal)
                  [35]    stop tone        (stop cue)

A ring stimulus of strength ``s`` at direction ``k`` drives unit ``i`` with
``s * 0.8 * exp(-0.5 * (8 * dist / pi)**2)``, ``dist`` the circular angle
between ``i`` and ``k`` (Yang et al.'s tuning). Gaussian input noise of
``input_noise`` is added to every input channel at every step of a trial.

Output: the existing 9-class M1 readout. Classes 0-7 are directions, class 8
(``SILENT``) means fixate / no response.

Timeline in steps (single-stimulus and single-epoch tasks):

    | fixation 4 | stimulus 6 | delay 4-30 | response 14 (first 7 unscored) |

Two-stimulus tasks (the five Dly DM tasks and the DMS family):

    | fix 4 | stim 1, 6 | delay 4-30 | stim 2, 6 | delay 2, 4 | response 14 |

"Go" is fixation off. RT tasks keep fixation on and the stimulus itself, at
4 + (4-30) steps, is the go. Catch trials (15 %): go never arrives, and the
network must stay silent throughout.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, replace
from typing import Dict, List, Optional, Sequence, Tuple

import torch

# ── channels and classes ─────────────────────────────────────────────────────
N_DIR = 8
SILENT = 8
N_CLASSES = 9

YANG_TASKS: Tuple[str, ...] = (
    "go", "rt_go", "dly_go", "anti", "rt_anti", "dly_anti",
    "dm1", "dm2", "ctx_dm1", "ctx_dm2", "multsen_dm",
    "dly_dm1", "dly_dm2", "ctx_dly_dm1", "ctx_dly_dm2", "multsen_dly_dm",
    "dms", "dnms", "dmc", "dnmc",
)
ADDED_TASKS: Tuple[str, ...] = ("interval", "reversal", "stop")
ALL_TASKS: Tuple[str, ...] = YANG_TASKS + ADDED_TASKS
TASK_INDEX: Dict[str, int] = {t: i for i, t in enumerate(ALL_TASKS)}

DISPLAY = {
    "go": "Go", "rt_go": "RT Go", "dly_go": "Dly Go", "anti": "Anti",
    "rt_anti": "RT Anti", "dly_anti": "Dly Anti", "dm1": "DM1", "dm2": "DM2",
    "ctx_dm1": "Ctx DM1", "ctx_dm2": "Ctx DM2", "multsen_dm": "MultSen DM",
    "dly_dm1": "Dly DM1", "dly_dm2": "Dly DM2", "ctx_dly_dm1": "Ctx Dly DM1",
    "ctx_dly_dm2": "Ctx Dly DM2", "multsen_dly_dm": "MultSen Dly DM",
    "dms": "DMS", "dnms": "DNMS", "dmc": "DMC", "dnmc": "DNMC",
    "interval": "Interval", "reversal": "Reversal", "stop": "Stop cue",
}

GO_FAMILY = ("go", "rt_go", "dly_go", "anti", "rt_anti", "dly_anti")
MATCH_FAMILY = ("dms", "dnms", "dmc", "dnmc")
DM_TASKS = ("dm1", "dm2", "ctx_dm1", "ctx_dm2", "multsen_dm",
            "dly_dm1", "dly_dm2", "ctx_dly_dm1", "ctx_dly_dm2", "multsen_dly_dm")
# The 11 tasks of H3 primary 2 (held-out delays 35-45).
DELAY_TASKS = ("dly_go", "dly_anti", "dly_dm1", "dly_dm2", "ctx_dly_dm1",
               "ctx_dly_dm2", "multsen_dly_dm", "dms", "dnms", "dmc", "dnmc")
TWO_STIMULUS = DM_TASKS[5:] + MATCH_FAMILY

N_VISUAL = N_DIR
CH_FIX = N_DIR
CH_RULE = N_DIR + 1
CH_CLICK = CH_RULE + len(ALL_TASKS)       # 32
CH_KEEP = CH_CLICK + 1
CH_REVERSE = CH_CLICK + 2
CH_STOP = CH_CLICK + 3
N_AUDITORY = CH_STOP + 1                  # 36

# Per-condition labels (``cond``): match family 1 = match, 0 = non-match;
# reversal 0 = keep, 1 = reverse; stop 0 = go trial, 1 = stop trial;
# interval: the interval in steps.
COHERENCES = (0.06, 0.12, 0.24, 0.48)     # DM, chosen by ``ideal_observer``
STRENGTH_RANGE = (0.8, 1.2)
STOP_FRACTION = 0.25
# Interval reproduction (pre-data change, 2026-12-20): scalar-timing tolerance
# +-k x interval, at least +-1 step. Jazayeri & Shadlen 2010 scaled the reward
# window with the interval (k set by a staircase); k is fixed here at 0.2, the
# middle of the reported human Weber range, not a fitted value.
INTERVAL_K = 0.2


def interval_tolerance(interval: int) -> int:
    """Whole steps of tolerance: |onset - due| <= max(1, k * interval)."""
    return max(1, math.floor(INTERVAL_K * interval + 1e-9))
CATCH_FRACTION = 0.15

IMPLEMENTATION_NOTES = """
* Stop cue: the stop tone starts 1-4 steps after go (fixation off)
  and stays on to the end of the trial. This tests "tone present -> stay
  silent", not cancelling an answer already started (user decision A).
* Reversal (pre-data change, option b): rounds of 13 steps (stimulus on all
  13; fixation off for the last 9: 7 unscored, 2 scored, as in every other
  task); a 2-step cue between rounds 1 and 2;
  the 2 steps after each response window are not scored (return to fixation).
* Interval: fixation on all trial; click 1 at 4 + (4-20) steps; the answer
  (class 0) is due one interval after click 2 and is trained to the end of
  the trial (10 steps after the due step); scored correct within
  +-max(1, 0.2 x interval) steps (scalar timing, pre-data change), and the
  loss skips that band around the due step.
* DM: two stimuli 90-270 degrees apart; mean strength U(0.8, 1.2); strengths
  m(1 +- c), c from COHERENCES with a random sign. Ctx DM: the same two
  directions in both modalities, independent coherences. MultSen DM: both
  modalities, coherences of the same sign (congruent), independent sizes.
* Go family, DMS family, stop: modality 1 or 2 at random. Non-delayed
  stimuli stay on to the end of the trial.
* Input noise 0.1 on every channel.
"""


@dataclass(frozen=True)
class BatteryTiming:
    fixation: int = 4
    stim: int = 6
    delay_min: int = 4
    delay_max: int = 30
    stim2: int = 6
    delay2: int = 4
    response: int = 14
    response_unscored: int = 7
    interval_min: int = 4
    interval_max: int = 12
    lead_min: int = 4
    lead_max: int = 20
    interval_tail: int = 10
    round_len: int = 13          # pre-data change (b): 4 fixation + 7 unscored + 2 scored
    round_fix: int = 4
    round_unscored: int = 7
    cue_len: int = 2
    input_noise: float = 0.1

    @property
    def max_steps(self) -> int:
        return (self.fixation + self.stim + self.delay_max + self.stim2
                + self.delay2 + self.response)

    def with_delay(self, lo: int, hi: int) -> "BatteryTiming":
        return replace(self, delay_min=lo, delay_max=hi)

    def with_interval(self, lo: int, hi: int) -> "BatteryTiming":
        return replace(self, interval_min=lo, interval_max=hi)


@dataclass
class BatteryBatch:
    visual: torch.Tensor          # (B, T, 8)
    auditory: torch.Tensor        # (B, T, 36)
    target: torch.Tensor          # (B, T) long
    pre_mask: torch.Tensor        # (B, T) bool, silence required (loss + silence rate)
    post_mask: torch.Tensor       # (B, T) bool, answer steps (loss)
    task: torch.Tensor            # (B,) index into ALL_TASKS
    is_catch: torch.Tensor        # (B,) bool
    cond: torch.Tensor            # (B,) long, see above
    delay: torch.Tensor           # (B,) long, delay 1 (RT: the wait; -1 if none)
    onset: torch.Tensor           # (B,) long, interval: due step; else -1
    windows: List[List[Tuple[int, int, int]]]   # scored (lo, hi, answer) per trial
    classes9: torch.Tensor        # (B,) bool, argmax over all 9 classes
    events: List[Dict]

    @property
    def batch_size(self) -> int:
        return self.visual.shape[0]

    @property
    def steps(self) -> int:
        return self.visual.shape[1]


def ring(direction: int, strength: float) -> torch.Tensor:
    """Yang et al.'s tuning, sampled at the 8 preferred directions."""
    i = torch.arange(N_DIR, dtype=torch.float32)
    d = torch.minimum((i - direction).abs(), N_DIR - (i - direction).abs())
    dist = d * (2 * math.pi / N_DIR)
    return strength * 0.8 * torch.exp(-0.5 * (8 * dist / math.pi) ** 2)


def category(direction: int) -> int:
    """DMC categories: directions 0-3 vs 4-7."""
    return direction // (N_DIR // 2)


class Battery:
    """Samples trials of the Stage 1 battery."""

    def __init__(self, timing: Optional[BatteryTiming] = None,
                 catch_fraction: float = CATCH_FRACTION, shaping: float = 1.0):
        self.timing = timing or BatteryTiming()
        self.catch_fraction = catch_fraction
        # Reserve-run shaping (HANDOFF, Stage 1 reserve pre-registration):
        # 0 = easiest version of the three added tasks, 1 = the full task.
        # Evaluation always uses 1.
        self.shaping = shaping

    def sample(self, batch_size: int, tasks: Optional[Sequence[str]] = None,
               generator: Optional[torch.Generator] = None,
               catch_fraction: Optional[float] = None,
               noise: bool = True) -> BatteryBatch:
        tasks = list(tasks) if tasks else list(ALL_TASKS)
        cf = self.catch_fraction if catch_fraction is None else catch_fraction
        g = generator
        B = batch_size

        def randint(lo: int, hi: int) -> int:          # inclusive
            return lo + int(torch.randint(hi - lo + 1, (1,), generator=g).item())

        def uniform(lo: float, hi: float) -> float:
            return lo + (hi - lo) * float(torch.rand(1, generator=g).item())

        n_catch = int(round(B * cf))
        catch_at = set()
        if n_catch > 0:
            stride = B / n_catch
            catch_at = {min(B - 1, int((i + 0.5) * stride)) for i in range(n_catch)}
        offset = randint(0, len(tasks) - 1)

        trials = []
        for b in range(B):
            task = tasks[(offset + b) % len(tasks)]
            trials.append(self._trial(task, b in catch_at, randint, uniform))

        T = max(tr["n"] for tr in trials)
        vis = torch.zeros(B, T, N_VISUAL)
        aud = torch.zeros(B, T, N_AUDITORY)
        target = torch.full((B, T), SILENT, dtype=torch.long)
        pre = torch.zeros(B, T, dtype=torch.bool)
        post = torch.zeros(B, T, dtype=torch.bool)
        for b, tr in enumerate(trials):
            n = tr["n"]
            vis[b, :n] = tr["vis"]
            aud[b, :n] = tr["aud"]
            target[b, :n] = tr["target"]
            pre[b, :n] = tr["pre"]
            post[b, :n] = tr["post"]
            if noise and self.timing.input_noise:
                s = self.timing.input_noise
                vis[b, :n] += s * torch.randn(n, N_VISUAL, generator=g)
                aud[b, :n] += s * torch.randn(n, N_AUDITORY, generator=g)
        return BatteryBatch(
            visual=vis, auditory=aud, target=target, pre_mask=pre, post_mask=post,
            task=torch.tensor([TASK_INDEX[tr["task"]] for tr in trials]),
            is_catch=torch.tensor([tr["catch"] for tr in trials]),
            cond=torch.tensor([tr["cond"] for tr in trials]),
            delay=torch.tensor([tr["delay"] for tr in trials]),
            onset=torch.tensor([tr["onset"] for tr in trials]),
            windows=[tr["windows"] for tr in trials],
            classes9=torch.tensor([tr["task"] in MATCH_FAMILY + ("stop",)
                                   for tr in trials]),
            events=[tr["events"] for tr in trials],
        )

    # ── one trial ────────────────────────────────────────────────────────────
    def _trial(self, task: str, catch: bool, randint, uniform) -> Dict:
        T = self.timing
        if task in ("interval",):
            return self._interval(catch, randint)
        if task == "reversal":
            return self._reversal(catch, randint, uniform)

        rt = task in ("rt_go", "rt_anti")
        two = task in TWO_STIMULUS
        d = randint(T.delay_min, T.delay_max)
        f0 = T.fixation
        if rt:
            go = f0 + d
        elif two:
            go = f0 + T.stim + d + T.stim2 + T.delay2
        else:
            go = f0 + T.stim + d
        n = go + T.response
        vis = torch.zeros(n, N_VISUAL)
        aud = torch.zeros(n, N_AUDITORY)
        aud[:, CH_RULE + TASK_INDEX[task]] = 1.0
        aud[:n if (rt or catch) else go, CH_FIX] = 1.0

        def put(mod: int, lo: int, hi: int, direction: int, s: float) -> None:
            pat = ring(direction, s)
            if mod == 1:
                vis[lo:hi, :] += pat
            else:
                aud[lo:hi, :N_DIR] += pat

        cond = 0
        events: Dict = {"task": task, "go": -1 if catch else go, "n": n, "delay": d}
        respond = True
        s1_on, s1_off = f0, f0 + T.stim
        s2_on = f0 + T.stim + d
        s2_off = s2_on + T.stim2

        if task in GO_FAMILY or task == "stop":
            mod = randint(1, 2)
            theta = randint(0, N_DIR - 1)
            s = uniform(*STRENGTH_RANGE)
            if rt:
                if not catch:
                    put(mod, go, n, theta, s)
            elif task.startswith("dly"):
                put(mod, s1_on, s1_off, theta, s)
            else:
                put(mod, s1_on, n, theta, s)
            answer = (theta + N_DIR // 2) % N_DIR if "anti" in task else theta
            events.update(mod=mod, theta=theta)
            if task == "stop" and not catch:
                cond = 1 if uniform(0.0, 1.0) < STOP_FRACTION else 0
                if cond:
                    k = randint(1, 1 + round(3 * self.shaping))
                    aud[go + k:n, CH_STOP] = 1.0
                    respond = False
                    events["stop_at"] = go + k
        elif task in DM_TASKS:
            theta1 = randint(0, N_DIR - 1)
            theta2 = (theta1 + randint(2, 6)) % N_DIR
            m = uniform(*STRENGTH_RANGE)

            def coh() -> float:
                return COHERENCES[randint(0, len(COHERENCES) - 1)] * (1 if randint(0, 1) else -1)

            base = task.replace("dly_", "").replace("_dly", "")
            if base in ("dm1", "dm2"):
                mods = [1] if base == "dm1" else [2]
                c = {mods[0]: coh()}
                relevant = mods
            elif base in ("ctx_dm1", "ctx_dm2"):
                mods = [1, 2]
                c = {1: coh(), 2: coh()}
                relevant = [1] if base == "ctx_dm1" else [2]
            else:  # multsen: congruent signs, independent sizes
                mods = [1, 2]
                c1 = coh()
                c2 = abs(coh()) * (1 if c1 > 0 else -1)
                c = {1: c1, 2: c2}
                relevant = [1, 2]
            for mo in mods:
                s_a, s_b = m * (1 + c[mo]), m * (1 - c[mo])
                if two:
                    put(mo, s1_on, s1_off, theta1, s_a)
                    put(mo, s2_on, s2_off, theta2, s_b)
                else:
                    put(mo, s1_on, n, theta1, s_a)
                    put(mo, s1_on, n, theta2, s_b)
            evidence = sum(c[mo] for mo in relevant)
            answer = theta1 if evidence > 0 else theta2
            events.update(theta1=theta1, theta2=theta2, mean=m, coh=c,
                          relevant=relevant, mods=mods)
        else:  # DMS family
            mod = randint(1, 2)
            theta1 = randint(0, N_DIR - 1)
            match = randint(0, 1) == 1
            if task in ("dms", "dnms"):
                theta2 = theta1 if match else (theta1 + randint(1, N_DIR - 1)) % N_DIR
            else:
                cat = category(theta1) if match else 1 - category(theta1)
                theta2 = cat * (N_DIR // 2) + randint(0, N_DIR // 2 - 1)
            put(mod, s1_on, s1_off, theta1, uniform(*STRENGTH_RANGE))
            put(mod, s2_on, s2_off, theta2, uniform(*STRENGTH_RANGE))
            cond = int(match)
            respond = match if task in ("dms", "dmc") else not match
            answer = theta2
            events.update(mod=mod, theta1=theta1, theta2=theta2, match=match)

        target = torch.full((n,), SILENT, dtype=torch.long)
        pre = torch.zeros(n, dtype=torch.bool)
        post = torch.zeros(n, dtype=torch.bool)
        scored = go + T.response_unscored
        if catch:
            pre[:] = True
            windows: List[Tuple[int, int, int]] = []
            answer = SILENT
        else:
            pre[:go] = True
            final = answer if respond else SILENT
            target[go:n] = final
            post[scored:n] = True
            windows = [(scored, n, final)]
        return dict(task=task, catch=catch, cond=cond, delay=d, onset=-1, n=n,
                    vis=vis, aud=aud, target=target, pre=pre, post=post,
                    windows=windows, events=events)

    def _interval(self, catch: bool, randint) -> Dict:
        T = self.timing
        if self.shaping < 1.0 and randint(0, 999) >= round(1000 * self.shaping):
            # shaping: with P = 1 - c only the two extreme intervals, where a
            # fixed-latency answer cannot score; else the full range
            I = T.interval_min if randint(0, 1) == 0 else T.interval_max
        else:
            I = randint(T.interval_min, T.interval_max)
        c1 = T.fixation + randint(T.lead_min, T.lead_max)
        c2 = c1 + I
        due = c2 + I
        n = due + T.interval_tail
        vis = torch.zeros(n, N_VISUAL)
        aud = torch.zeros(n, N_AUDITORY)
        aud[:, CH_RULE + TASK_INDEX["interval"]] = 1.0
        aud[:, CH_FIX] = 1.0
        aud[c1, CH_CLICK] = 1.0
        target = torch.full((n,), SILENT, dtype=torch.long)
        pre = torch.zeros(n, dtype=torch.bool)
        post = torch.zeros(n, dtype=torch.bool)
        if catch:
            pre[:] = True
            onset = -1
        else:
            aud[c2, CH_CLICK] = 1.0
            target[due:] = 0
            tol = interval_tolerance(I)
            pre[:due - tol] = True
            post[due + tol:] = True
            onset = due
        return dict(task="interval", catch=catch, cond=I, delay=-1, onset=onset,
                    n=n, vis=vis, aud=aud, target=target, pre=pre, post=post,
                    windows=[],
                    events={"task": "interval", "click1": c1,
                            "click2": -1 if catch else c2, "due": onset, "n": n})

    def _reversal(self, catch: bool, randint, uniform) -> Dict:
        def uniform01() -> float:
            return uniform(0.0, 1.0)
        T = self.timing
        L, F = T.round_len, T.round_fix
        r1 = T.fixation
        cue = r1 + L
        r2 = cue + T.cue_len
        r3 = r2 + L
        n = r3 + L
        # shaping: reverse trials introduced gradually (P = 0.5 x shaping), as
        # reversals follow initial discrimination training in animals
        reverse = (randint(0, 1) == 1) if self.shaping >= 1.0 else (
            uniform01() < 0.5 * self.shaping)
        vis = torch.zeros(n, N_VISUAL)
        aud = torch.zeros(n, N_AUDITORY)
        aud[:, CH_RULE + TASK_INDEX["reversal"]] = 1.0
        aud[:, CH_FIX] = 1.0
        # reserve redesign: the keep/reverse cue stays on from its onset to the end of the trial
        aud[cue:n, CH_REVERSE if reverse else CH_KEEP] = 1.0
        target = torch.full((n,), SILENT, dtype=torch.long)
        pre = torch.ones(n, dtype=torch.bool)
        post = torch.zeros(n, dtype=torch.bool)
        windows: List[Tuple[int, int, int]] = []
        dirs = []
        for k, start in enumerate((r1, r2, r3)):
            direction = randint(0, 1) * (N_DIR // 2)
            dirs.append(direction)
            vis[start:start + L] += ring(direction, 1.0)
            if catch:
                continue
            resp = start + F
            aud[resp:start + L, CH_FIX] = 0.0
            ans = direction if (k == 0 or not reverse) else (direction + N_DIR // 2) % N_DIR
            target[resp:start + L] = ans
            pre[resp:min(n, start + L + 2)] = False     # response + 2 return steps
            post[resp + T.round_unscored:start + L] = True
            if k > 0:
                windows.append((resp + T.round_unscored, start + L, ans))
        return dict(task="reversal", catch=catch, cond=int(reverse), delay=-1,
                    onset=-1, n=n, vis=vis, aud=aud, target=target, pre=pre,
                    post=post, windows=windows,
                    events={"task": "reversal", "dirs": dirs, "reverse": reverse,
                            "rounds": (r1, r2, r3), "n": n})


# ── scoring ──────────────────────────────────────────────────────────────────
def trial_correct(logits: torch.Tensor, batch: BatteryBatch) -> torch.Tensor:
    """
    Per-trial correctness (catch trials score 0: use :func:`catch_success`).

    Windowed tasks: logits averaged over each scored window, argmax over the 8
    directions (or all 9 classes for the match family and stop cue); every
    window must be right. Interval: the first step whose 9-class argmax is not
    SILENT must be class 0 and within +-max(1, 0.2 x interval) steps of the
    due step (``interval_tolerance``).
    """
    out = torch.zeros(batch.batch_size)
    interval = TASK_INDEX["interval"]
    for b in range(batch.batch_size):
        if batch.is_catch[b]:
            continue
        if int(batch.task[b]) == interval:
            n = batch.events[b]["n"]
            pred = logits[b, :n].argmax(-1)
            spoke = (pred != SILENT).nonzero()
            if len(spoke):
                t = int(spoke[0])
                out[b] = float(int(pred[t]) == 0 and abs(t - int(batch.onset[b]))
                             <= interval_tolerance(int(batch.cond[b])))
            continue
        ok = True
        for lo, hi, ans in batch.windows[b]:
            mean = logits[b, lo:hi].mean(0)
            pred = int(mean.argmax()) if batch.classes9[b] else int(mean[:N_DIR].argmax())
            ok = ok and pred == ans
        out[b] = float(ok)
    return out


def responded(logits: torch.Tensor, batch: BatteryBatch) -> torch.Tensor:
    """
    Descriptive (not a bar): per non-catch trial with an answer due, 1 if
    class 8 does not win the window-averaged logits in any scored window.
    NaN for trials with no answer due (catch, no-go, stop, interval).
    """
    out = torch.full((batch.batch_size,), float("nan"))
    for b in range(batch.batch_size):
        wins = [w for w in batch.windows[b] if w[2] != SILENT]
        if batch.is_catch[b] or not wins:
            continue
        out[b] = float(all(int(logits[b, lo:hi].mean(0).argmax()) != SILENT
                           for lo, hi, _ in wins))
    return out


def silent_steps(logits: torch.Tensor, batch: BatteryBatch) -> Tuple[torch.Tensor, torch.Tensor]:
    """Per trial: (pre-go steps where SILENT wins, pre-go steps)."""
    win = (logits.argmax(-1) == SILENT) & batch.pre_mask
    return win.sum(1).float(), batch.pre_mask.sum(1).float()


def catch_success(logits: torch.Tensor, batch: BatteryBatch) -> torch.Tensor:
    """Per catch trial: SILENT wins at every step of the trial."""
    spoke = ((logits.argmax(-1) != SILENT) & batch.pre_mask).any(1)
    return (~spoke[batch.is_catch]).float()


# ── criterion (pre-registered bars, HANDOFF Stage 1 §3) ──────────────────────
COND_NAMES = {
    "dms": {1: "match", 0: "nonmatch"}, "dnms": {1: "match", 0: "nonmatch"},
    "dmc": {1: "match", 0: "nonmatch"}, "dnmc": {1: "match", 0: "nonmatch"},
    "reversal": {0: "keep", 1: "reverse"}, "stop": {0: "go", 1: "stop"},
}


def task_bar(task: str) -> float:
    return 0.95 if task in GO_FAMILY else 0.85


def task_passes(task: str, res: Dict[str, float]) -> bool:
    """One task's criterion: accuracy bar, per-condition bars, silence, catch."""
    def ok(v: float, bar: float) -> bool:      # a missing value (NaN) fails
        return v == v and v >= bar
    if not ok(res["acc"], task_bar(task)):
        return False
    for name in COND_NAMES.get(task, {}).values():
        if not ok(res[f"acc_{name}"], 0.85):
            return False
    return ok(res["silence"], 0.95) and ok(res["catch"], 0.85)


def learns_battery(per_task: Dict[str, Dict[str, float]]) -> Dict:
    yang = [t for t in YANG_TASKS if task_passes(t, per_task[t])]
    added = [t for t in ADDED_TASKS if task_passes(t, per_task[t])]
    return {"yang_passed": len(yang), "added_passed": len(added),
            "passed": yang + added,
            "learned": len(yang) >= 18 and len(added) == len(ADDED_TASKS)}


# ── DM ideal observer (computed before training) ─────────────────────────────
def ideal_observer(task: str, trials: int = 20000, seed: int = 0,
                   timing: Optional[BatteryTiming] = None) -> float:
    """
    Accuracy of an observer that knows both directions and the tuning curve
    and sees only the first 6 steps of each stimulus, on the noisy input the
    battery actually generates. A matched filter on each candidate direction
    estimates its strength (summed over the relevant modalities); the larger
    estimate is the answer. Non-delayed DM stimuli stay on longer than 6
    steps, so this is a lower bound for them.
    """
    timing = timing or BatteryTiming()
    bat = Battery(timing, catch_fraction=0.0)
    g = torch.Generator().manual_seed(seed)
    hit = n = 0
    while n < trials:
        batch = bat.sample(min(512, trials - n), tasks=[task], generator=g)
        for b in range(batch.batch_size):
            ev = batch.events[b]
            t1, t2 = ev["theta1"], ev["theta2"]
            on1 = timing.fixation
            two = task in TWO_STIMULUS
            on2 = on1 + timing.stim + ev["delay"] if two else on1
            e1 = e2 = 0.0
            for mo in ev["relevant"]:
                x = batch.visual[b] if mo == 1 else batch.auditory[b, :, :N_DIR]
                f1, f2 = ring(t1, 1.0), ring(t2, 1.0)
                e1 += float((x[on1:on1 + timing.stim] @ f1).sum() / f1.dot(f1))
                e2 += float((x[on2:on2 + timing.stim] @ f2).sum() / f2.dot(f2))
            truth = batch.windows[b][0][2]
            hit += int((t1 if e1 > e2 else t2) == truth)
        n += batch.batch_size
    return hit / n
