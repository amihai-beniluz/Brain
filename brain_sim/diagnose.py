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
                        timing: TaskTiming = None) -> List[Dict]:
    """
    Decode item 1, item 2 and same/different from each region's activity in the
    probe window of ``match`` trials.

    The probe window is the moment of truth: item 2 has just appeared, item 1 is
    whatever survived the delay, and the comparison has to happen here if it is
    going to happen at all. Rates are averaged over the six probe steps.
    """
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
                t[i, ev["probe_on"]:ev["probe_off"], :].mean(dim=0)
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
