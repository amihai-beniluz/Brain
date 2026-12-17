"""
Where does the match task's information get lost?

``match`` needs three things to be present at probe time: what the first item
was (held across the delay), what the second item is (on screen now), and the
comparison between them. If the first two are decodable but the comparison is
not, the network has the ingredients and cannot combine them. If the first item
is already gone by probe time, nothing downstream can help.

This module answers that with a linear read-out, which is the right tool: a
ridge decoder trained on half the trials and scored on the other half tells you
whether the information is present *in a form a downstream region could use*,
rather than whether it is present in principle.
"""
from __future__ import annotations

from typing import Dict, List, Sequence, Tuple

import torch

from .model import BrainRNN
from .tasks import N_ITEMS, TaskBattery, TaskTiming

# Bilateral pairs, decoded together: a hemisphere on its own is an arbitrary
# half of the population the atlas actually provides.
PROBE_REGIONS: Dict[str, Tuple[str, ...]] = {
    "Temporal_Assoc": ("Temporal_Assoc_L", "Temporal_Assoc_R"),
    "PFC": ("PFC_L", "PFC_R"),
    "M1": ("M1_L", "M1_R"),
}


# Event keys bounding each decoding window.
WINDOWS: Dict[str, Tuple[str, str]] = {
    "probe": ("probe_on", "probe_off"),
    "response": ("scored_on", "go_off"),
}


def ridge_decode(X: torch.Tensor, y: torch.Tensor, n_classes: int,
                 ridge: float = 1e-2) -> float:
    """Fit on the first half of the trials, score on the held-out second half."""
    n_train = X.shape[0] // 2
    Xd = torch.cat([X, torch.ones(X.shape[0], 1)], dim=1)
    Xtr, Xte = Xd[:n_train], Xd[n_train:]
    Ytr = torch.nn.functional.one_hot(y[:n_train], n_classes).float()
    gram = Xtr.T @ Xtr + ridge * torch.eye(Xd.shape[1])
    W = torch.linalg.solve(gram, Xtr.T @ Ytr)
    return ((Xte @ W).argmax(dim=1) == y[n_train:]).float().mean().item()


@torch.no_grad()
def probe_time_decoding(model: BrainRNN, trials: int = 512, seed: int = 4242,
                        timing: TaskTiming = None,
                        window: str = "probe") -> List[Dict]:
    """
    Decode item 1, item 2 and same/different from each region's activity in the
    probe window of ``match`` trials.

    The probe window is the moment of truth: item 2 has just appeared, item 1 is
    whatever survived the delay, and the comparison has to happen here if it is
    going to happen at all. Rates are averaged over the six probe steps.

    ``window="response"`` averages instead over the scored response window
    (``scored_on:go_off``), to tell a comparison that is absent from one that
    is merely formed late.
    """
    if window not in WINDOWS:
        raise ValueError(f"window must be one of {sorted(WINDOWS)}")
    lo_key, hi_key = WINDOWS[window]
    model.eval()
    battery = TaskBattery(timing or TaskTiming())
    gen = torch.Generator().manual_seed(seed)
    # No catch trials here: we are asking what is represented at probe time, and
    # a catch trial's probe window is identical anyway.
    batch = battery.sample(trials, tasks=["match"], generator=gen,
                           catch_fraction=0.0)

    wanted: List[str] = []
    for pair in PROBE_REGIONS.values():
        wanted.extend(r for r in pair if r in model.sim.index)
    traces = model.region_rates(batch.visual, batch.auditory, wanted)

    same = (batch.item == batch.probe_item).long()
    rows: List[Dict] = []
    for name, pair in PROBE_REGIONS.items():
        present = [r for r in pair if r in traces]
        if not present:
            continue
        feats = []
        for r in present:
            t = traces[r]
            # Every trial has its own probe window, so slice per trial.
            per_trial = torch.stack([
                t[i, ev[lo_key]:ev[hi_key], :].mean(dim=0)
                for i, ev in enumerate(batch.events)
            ])
            feats.append(per_trial)
        X = torch.cat(feats, dim=1)
        rows.append({
            "region": name,
            "units": X.shape[1],
            "item1": ridge_decode(X, batch.item, N_ITEMS),
            "item2": ridge_decode(X, batch.probe_item, N_ITEMS),
            "same": ridge_decode(X, same, 2),
        })
    return rows


def print_decoding_table(rows: Sequence[Dict]) -> None:
    print(f"  {'region':<16}{'units':>6}{'item 1':>10}{'item 2':>10}{'same/diff':>12}")
    print("  " + "-" * 54)
    for r in rows:
        print(f"  {r['region']:<16}{r['units']:>6}{r['item1']:>9.1%}"
              f"{r['item2']:>10.1%}{r['same']:>12.1%}")
    print(f"  chance:        item 1 / item 2 = {1 / N_ITEMS:.1%},  "
          f"same/diff = 50.0%")


def regress_out(X: torch.Tensor, y: torch.Tensor, n_classes: int) -> torch.Tensor:
    """
    Remove what a linear code of ``y`` explains from ``X``: subtract each class's
    mean, estimated on the first (training) half only, the same split
    :func:`ridge_decode` uses. Equivalent to least squares on a one-hot ``y``.
    """
    n_train = X.shape[0] // 2
    out = X.clone()
    for c in range(n_classes):
        tr = (y[:n_train] == c)
        if tr.any():
            out[y == c] -= X[:n_train][tr].mean(dim=0)
    return out


@torch.no_grad()
def match_timecourse(model: BrainRNN, trials: int = 512, seed: int = 4242,
                     noise_seed: int = 0, timing: TaskTiming = None,
                     ridges: Sequence[float] = (1e-2, 1.0, 10.0)) -> Dict:
    """
    Absent or late? One noise-seeded pass over ``match`` trials, decoded both
    in the probe window and in the scored response window, plus step by step
    from ``probe_on`` to ``go_off`` (aligned to probe onset).

    Item 2 is contaminated by item 1 (on same trials they are equal), so it is
    also decoded on *different* trials only (``item2_diff``, effective chance
    1/7, the main measure) and after regressing out each (item 1, same) group
    mean (``item2_resid``). Removing item 1 alone is not enough: a
    match-boosted item-1 code would still leak item 2 through same trials.

    Also returns behaviour on the *same* trials (logits rebuilt from the M1
    rates of this pass), a label-shuffled same/diff control, and same/diff at
    several ridge strengths.

    Caveat built into the readout: the model's answer is a linear function of
    M1 rates averaged over ``scored_on:go_off``, so M1 same/diff in the
    response window should track behaviour by construction — it is a pipeline
    check, not evidence. Temporal_Assoc and PFC are the real test.
    """
    from .tasks import accuracy
    model.eval()
    timing = timing or TaskTiming()
    battery = TaskBattery(timing)
    gen = torch.Generator().manual_seed(seed)
    batch = battery.sample(trials, tasks=["match"], generator=gen,
                           catch_fraction=0.0)
    assert all(ev["scored_on"] >= 0 for ev in batch.events)

    wanted: List[str] = []
    for pair in PROBE_REGIONS.values():
        wanted.extend(r for r in pair if r in model.sim.index)
    for r in model.readout_regions:
        if r not in wanted:
            wanted.append(r)
    torch.manual_seed(noise_seed)   # the step noise uses the global RNG
    traces = model.region_rates(batch.visual, batch.auditory, wanted)

    # Behaviour on these exact trials, from this exact pass.
    m1 = torch.cat([traces[r] for r in model.readout_regions], dim=-1)
    logits = model.readout(m1)
    correct = accuracy(logits, batch)
    behaviour = correct.mean().item()
    behaviour_test = correct[trials // 2:].mean().item()

    same = (batch.item == batch.probe_item).long()
    shuffled = same[torch.randperm(trials, generator=torch.Generator()
                                   .manual_seed(seed + 1))]
    span = timing.probe + timing.response
    diff = same == 0

    def feats(pair, lo_of, hi_of):
        return torch.cat([torch.stack([
            traces[r][i, lo_of(ev):hi_of(ev), :].mean(dim=0)
            for i, ev in enumerate(batch.events)]) for r in pair
            if r in traces], dim=1)

    windows = {
        "probe": (lambda ev: ev["probe_on"], lambda ev: ev["probe_off"]),
        "response": (lambda ev: ev["scored_on"], lambda ev: ev["go_off"]),
    }
    out: Dict = {"behaviour": behaviour, "behaviour_test": behaviour_test,
                 "same_rate": same.float().mean().item(),
                 "windows": {}, "timecourse": {}, "ridges": list(ridges),
                 "timing": timing}
    for wname, (lo, hi) in windows.items():
        rows = []
        for name, pair in PROBE_REGIONS.items():
            X = feats(pair, lo, hi)
            rows.append({
                "region": name, "units": X.shape[1],
                "item1": ridge_decode(X, batch.item, N_ITEMS),
                "item2": ridge_decode(X, batch.probe_item, N_ITEMS),
                "same": ridge_decode(X, same, 2),
                "same_by_ridge": [ridge_decode(X, same, 2, ridge=k)
                                  for k in ridges],
                "same_shuffled": ridge_decode(X, shuffled, 2),
                "item2_diff_by_ridge": [
                    ridge_decode(X[diff], batch.probe_item[diff], N_ITEMS,
                                 ridge=k) for k in ridges],
                "item2_resid": ridge_decode(
                    regress_out(X, batch.item * 2 + same, 2 * N_ITEMS),
                    batch.probe_item, N_ITEMS, ridge=1.0),
            })
        out["windows"][wname] = rows
    for name, pair in PROBE_REGIONS.items():
        tc = {"item1": [], "item2": [], "item2_diff": [], "same": []}
        for k in range(span):
            X = feats(pair, lambda ev, k=k: ev["probe_on"] + k,
                      lambda ev, k=k: ev["probe_on"] + k + 1)
            tc["item1"].append(ridge_decode(X, batch.item, N_ITEMS))
            tc["item2"].append(ridge_decode(X, batch.probe_item, N_ITEMS))
            tc["item2_diff"].append(ridge_decode(X[diff], batch.probe_item[diff],
                                                 N_ITEMS, ridge=1.0))
            tc["same"].append(ridge_decode(X, same, 2, ridge=1.0))
        out["timecourse"][name] = tc
    return out


def print_timecourse_report(rep: Dict) -> None:
    T = rep["timing"]
    print(f"  behaviour on these trials: match = {rep['behaviour']:.1%} "
          f"(all), {rep['behaviour_test']:.1%} (held-out half); "
          f"same-trial rate {rep['same_rate']:.1%}; delays "
          f"{T.delay_min}-{T.delay_max}")
    rid = "/".join(f"{k:g}" for k in rep["ridges"])
    for wname, rows in rep["windows"].items():
        print(f"\n  [{wname} window]")
        print(f"  {'region':<16}{'item 1':>8}{'item 2':>8}{'same':>8}"
              f"   same @ ridge {rid:<12}{'shuffled':>9}"
              f"   it2|diff @ ridge {rid:<12}{'it2-grp':>8}")
        for r in rows:
            sr = " / ".join(f"{v:.1%}" for v in r["same_by_ridge"])
            print(f"  {r['region']:<16}{r['item1']:>8.1%}{r['item2']:>8.1%}"
                  f"{r['same']:>8.1%}   {sr:<26}{r['same_shuffled']:>8.1%}"
                  + "   " + " / ".join(f"{v:.1%}" for v in r["item2_diff_by_ridge"])
                  + f"{r['item2_resid']:>10.1%}")
    print(f"\n  [step by step from probe onset; probe = steps 0-{T.probe - 1}, "
          f"go at {T.probe}, scored from {T.probe + T.response_unscored}; "
          f"same/diff and item2_d (item 2, different trials) at ridge 1]")
    print("  it2|diff: item 2 on different trials only (chance ~14%); "
          "it2-grp: item 2 after removing (item 1, same) group means, ridge 1 "
          "(chance 12.5%)")
    span = T.probe + T.response
    print("  " + " " * 22 + "".join(f"{k:>4}" for k in range(span)))
    for name, tc in rep["timecourse"].items():
        for var in ("item1", "item2", "item2_diff", "same"):
            print(f"  {name:<15}{var[:7]:<7}"
                  + "".join(f"{v * 100:>4.0f}" for v in tc[var]))
