"""
Command line for the simulation layer.

    python -m brain_sim.run train  --seed 0
    python -m brain_sim.run eval   --ckpt brain_sim/_runs/seed0.pt
    python -m brain_sim.run lesion --ckpt brain_sim/_runs/seed0.pt
    python -m brain_sim.run record --ckpt brain_sim/_runs/seed0.pt --task recall

Nothing here writes into ``brain/`` or regenerates the HTML atlas. Checkpoints
and recordings land in ``brain_sim/_runs/`` (self-ignored by git).
"""
from __future__ import annotations

import argparse
import json
import os
from typing import Dict, List, Optional, Sequence

import torch
import torch.nn.functional as F

from .core import build_sim_graph, SimGraph
from .model import BrainRNN
from .tasks import (N_CLASSES, TASKS, TaskBattery, TaskTiming, accuracy,
                    silence_rate)

RUN_DIR = os.path.join(os.path.dirname(__file__), "_runs")

# Default lesion panel: bilateral pairs whose removal should say something about
# where the task actually lives — the sensory relays, the cortical hierarchy,
# the basal-ganglia loop, the cerebellum, and each neuromodulatory nucleus.
LESION_PANEL: Dict[str, Sequence[str]] = {
    "LGB (visual relay)":      ("LGB_L", "LGB_R"),
    "MGB (auditory relay)":    ("MGB_L", "MGB_R"),
    "V1":                      ("V1_L", "V1_R"),
    "Aud_Cortex":              ("Aud_Cortex_L", "Aud_Cortex_R"),
    "PFC":                     ("PFC_L", "PFC_R"),
    "Parietal_Assoc":          ("Parietal_Assoc_L", "Parietal_Assoc_R"),
    "Temporal_Assoc":          ("Temporal_Assoc_L", "Temporal_Assoc_R"),
    "Premotor + SMA":          ("Premotor_Ctx_L", "Premotor_Ctx_R", "SMA_L", "SMA_R"),
    "Thal_MD":                 ("Thal_MD_L", "Thal_MD_R"),
    "Thal_VA + Thal_VL":       ("Thal_VA_L", "Thal_VA_R", "Thal_VL_L", "Thal_VL_R"),
    "Striatum":                ("Caudate_L", "Caudate_R", "Putamen_L", "Putamen_R"),
    "GPi":                     ("GPi_L", "GPi_R"),
    "Hippocampus":             ("Hippocampus_L", "Hippocampus_R"),
    "Amygdala":                ("Amygdala_L", "Amygdala_R"),
    "Cerebellar cortex":       ("Cerebellar_Ctx_Motor_L", "Cerebellar_Ctx_Motor_R",
                                "Cerebellar_Ctx_Sensory_L", "Cerebellar_Ctx_Sensory_R"),
    "TRN":                     ("TRN_L", "TRN_R"),
    "VTA (dopamine)":          ("VTA",),
    "Raphe (serotonin)":       ("Raphe",),
    "Locus_Coeruleus (NE)":    ("Locus_Coeruleus_L", "Locus_Coeruleus_R"),
    "Nuc_Basalis (ACh)":       ("Nuc_Basalis_L", "Nuc_Basalis_R"),
}


# ── loss ─────────────────────────────────────────────────────────────────────
def trial_loss(logits: torch.Tensor, batch) -> Dict[str, torch.Tensor]:
    """
    Mean cross-entropy before "go" plus mean cross-entropy after it, weighted
    equally. Two separate means (rather than one over all scored steps) keep the
    long pre-"go" window from drowning out the seven steps that carry the answer
    — the delay can be 16 steps, the scored response is always 7.
    """
    B, T, C = logits.shape
    ce = F.cross_entropy(logits.reshape(B * T, C), batch.target.reshape(B * T),
                         reduction="none").reshape(B, T)
    pre = (ce * batch.pre_mask).sum() / batch.pre_mask.sum().clamp(min=1)
    post = (ce * batch.post_mask).sum() / batch.post_mask.sum().clamp(min=1)
    return {"loss": 0.5 * (pre + post), "pre": pre.detach(), "post": post.detach()}


# ── checkpoints ──────────────────────────────────────────────────────────────
def save_checkpoint(path: str, model: BrainRNN, seed: int, meta: Dict) -> None:
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    model.heal()
    torch.save({
        "state_dict": model.state_dict(),
        "units": model.units,
        "alpha": model.alpha,
        "noise": model.noise,
        "seed": seed,
        "regions": list(model.sim.regions),
        "meta": meta,
    }, path)


def load_checkpoint(path: str, sim: Optional[SimGraph] = None):
    ckpt = torch.load(path, map_location="cpu")
    sim = sim or build_sim_graph(verbose=False)
    if list(sim.regions) != list(ckpt["regions"]):
        raise RuntimeError("checkpoint was trained on a different sub-network")
    model = BrainRNN(sim, units=ckpt["units"], alpha=ckpt["alpha"],
                     noise=ckpt["noise"], n_classes=N_CLASSES, seed=ckpt["seed"])
    model.load_state_dict(ckpt["state_dict"])
    model.eval()
    return model, ckpt


# ── evaluation ───────────────────────────────────────────────────────────────
@torch.no_grad()
def evaluate(model: BrainRNN, timing: TaskTiming, trials: int = 256,
             seed: int = 9_999, batch_size: int = 64) -> Dict[str, float]:
    """Per-task accuracy on freshly sampled trials."""
    model.eval()
    battery = TaskBattery(timing)
    out: Dict[str, float] = {}
    for task in TASKS:
        hits, n, silence = 0.0, 0, 0.0
        gen = torch.Generator().manual_seed(seed + hash(task) % 1000)
        done = 0
        while done < trials:
            take = min(batch_size, trials - done)
            batch = battery.sample(take, tasks=[task], generator=gen)
            logits = model(batch.visual, batch.auditory)
            hits += accuracy(logits, batch).sum().item()
            silence += silence_rate(logits, batch).item() * take
            n += take
            done += take
        out[task] = hits / n
        out[f"{task}_silence"] = silence / n
    return out


def _fmt_eval(name: str, res: Dict[str, float]) -> str:
    cells = "  ".join(f"{t}={res[t]:6.1%}" for t in TASKS)
    sil = "  ".join(f"{t}={res[t + '_silence']:5.1%}" for t in TASKS)
    return f"  {name:<22} {cells}   | silent-before-go  {sil}"


# ── training ─────────────────────────────────────────────────────────────────
def train(seed: int = 0, steps: int = 1000, batch_size: int = 64,
          lr: float = 3e-3, grad_clip: float = 1.0, out: Optional[str] = None,
          sim: Optional[SimGraph] = None, log_every: int = 50,
          tasks: Optional[Sequence[str]] = None) -> BrainRNN:
    sim = sim or build_sim_graph(verbose=True)
    torch.manual_seed(seed)
    model = BrainRNN(sim, seed=seed)
    battery = TaskBattery()
    gen = torch.Generator().manual_seed(seed + 1)

    opt = torch.optim.Adam(model.parameters(), lr=lr)
    sched = torch.optim.lr_scheduler.OneCycleLR(opt, max_lr=lr, total_steps=steps)

    print(f"[train] seed={seed} steps={steps} batch={batch_size} lr={lr} "
          f"params={sum(p.numel() for p in model.parameters()):,}")
    model.train()
    for step in range(1, steps + 1):
        batch = battery.sample(batch_size, tasks=tasks, generator=gen)
        logits = model(batch.visual, batch.auditory)
        parts = trial_loss(logits, batch)
        opt.zero_grad(set_to_none=True)
        parts["loss"].backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), grad_clip)
        opt.step()
        sched.step()
        if step % log_every == 0 or step == 1:
            acc = accuracy(logits.detach(), batch)
            per = {t: acc[batch.task == i].mean().item()
                   for i, t in enumerate(TASKS) if (batch.task == i).any()}
            msg = "  ".join(f"{t}={v:5.1%}" for t, v in per.items())
            print(f"  step {step:>4}/{steps}  loss {parts['loss'].item():.4f} "
                  f"(pre {parts['pre'].item():.3f} post {parts['post'].item():.3f}) "
                  f"lr {sched.get_last_lr()[0]:.2e}  {msg}", flush=True)

    out = out or os.path.join(RUN_DIR, f"seed{seed}.pt")
    save_checkpoint(out, model, seed, {"steps": steps, "batch_size": batch_size,
                                       "lr": lr})
    print(f"[train] saved {out}")

    print("[eval] fresh trials")
    print(_fmt_eval("delay 6-16 (trained)", evaluate(model, TaskTiming())))
    print(_fmt_eval("delay 25-30 (long)",
                    evaluate(model, TaskTiming().with_delay(25, 30))))
    return model


# ── lesion sweep ─────────────────────────────────────────────────────────────
def lesion_sweep(model: BrainRNN, trials: int = 128,
                 panel: Optional[Dict[str, Sequence[str]]] = None
                 ) -> List[Dict]:
    panel = panel or LESION_PANEL
    timing = TaskTiming()
    rows: List[Dict] = []

    model.heal()
    base = evaluate(model, timing, trials=trials)
    rows.append({"name": "intact", "regions": [], **{t: base[t] for t in TASKS}})

    for name, regions in panel.items():
        present = [r for r in regions if r in model.sim.index]
        if not present:
            continue
        model.lesion(*present)
        res = evaluate(model, timing, trials=trials)
        rows.append({"name": name, "regions": present,
                     **{t: res[t] for t in TASKS},
                     **{f"d_{t}": res[t] - base[t] for t in TASKS}})
    model.heal()
    return rows


def print_lesion_table(rows: List[Dict]) -> None:
    head = f"  {'lesion':<24}" + "".join(f"{t:>12}" for t in TASKS)
    print(head)
    print("  " + "-" * (len(head) - 2))
    for row in rows:
        cells = "".join(f"{row[t]:>11.1%} " for t in TASKS)
        delta = ""
        if "d_now" in row:
            delta = "   (" + ", ".join(f"{row['d_' + t]:+.1%}" for t in TASKS) + ")"
        print(f"  {row['name']:<24}{cells}{delta}")


# ── recording ────────────────────────────────────────────────────────────────
@torch.no_grad()
def record_trial(model: BrainRNN, task: str = "recall", seed: int = 7,
                 out: Optional[str] = None) -> str:
    """
    Run one trial and dump everything a future atlas viewer would need:
    atlas region ids, the mean rate of each region at each step, the signed flow
    along each edge at each step, and the phase boundaries. No viewer is built.
    """
    model.eval()
    battery = TaskBattery()
    gen = torch.Generator().manual_seed(seed)
    batch = battery.sample(1, tasks=[task], generator=gen)
    logits, rec = model(batch.visual, batch.auditory, record=True)

    ev = batch.events[0]
    mean_logits = (logits[0][batch.post_mask[0]]).mean(dim=0)
    payload = {
        "format": "brain_sim.recording/1",
        "task": task,
        "seed": seed,
        "units_per_region": model.units,
        "n_steps": int(batch.steps),
        "regions": rec.regions,
        "region_meta": {
            r: {"group": model.sim.group(r),
                "anatomical_region": model.sim.anatomical_region(r)}
            for r in rec.regions
        },
        "edges": [
            {"id": e.key, "src": e.src, "dst": e.dst, "sign": e.sign,
             "atlas_sign": e.atlas_sign, "neurotransmitter": e.neurotransmitter,
             "label": e.label}
            for e in model.sim.edges
        ],
        "rate": rec.rates,     # [step][region] mean rate over the region's units
        "flow": rec.flows,     # [step][edge]   signed flow along the tract
        "events": {
            "item":  [ev["item_on"], ev["item_off"]],
            "delay": [ev["delay_on"], ev["delay_off"]],
            "probe": [ev["probe_on"], ev["probe_off"]],
            "go":    [ev["go_on"], ev["go_off"]],
            "scored_response": [ev["scored_on"], ev["go_off"]],
        },
        "trial": {
            "item": int(batch.item[0]), "probe_item": int(batch.probe_item[0]),
            "delay": int(batch.delay[0]), "answer": int(batch.answer[0]),
            "prediction": int(mean_logits[:8].argmax()),
            "lesioned": model.lesioned,
        },
    }
    out = out or os.path.join(RUN_DIR, f"recording_{task}.json")
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    with open(out, "w") as fh:
        json.dump(payload, fh)
    print(f"[record] {task}: answer={payload['trial']['answer']} "
          f"prediction={payload['trial']['prediction']} "
          f"delay={payload['trial']['delay']} -> {out} "
          f"({len(rec.regions)} regions x {batch.steps} steps, "
          f"{len(payload['edges'])} edges)")
    return out


# ── cli ──────────────────────────────────────────────────────────────────────
def main(argv: Optional[Sequence[str]] = None) -> None:
    p = argparse.ArgumentParser(prog="python -m brain_sim.run")
    sub = p.add_subparsers(dest="cmd", required=True)

    t = sub.add_parser("train", help="train one seed")
    t.add_argument("--seed", type=int, default=0)
    t.add_argument("--steps", type=int, default=1000)
    t.add_argument("--batch-size", type=int, default=64)
    t.add_argument("--lr", type=float, default=3e-3)
    t.add_argument("--out", default=None)

    e = sub.add_parser("eval", help="evaluate a checkpoint on fresh trials")
    e.add_argument("--ckpt", required=True)
    e.add_argument("--trials", type=int, default=256)

    l = sub.add_parser("lesion", help="lesion sweep over the default panel")
    l.add_argument("--ckpt", required=True)
    l.add_argument("--trials", type=int, default=128)
    l.add_argument("--regions", nargs="*", default=None,
                   help="lesion exactly these regions instead of the panel")

    r = sub.add_parser("record", help="dump one trial as JSON")
    r.add_argument("--ckpt", required=True)
    r.add_argument("--task", default="recall", choices=list(TASKS))
    r.add_argument("--seed", type=int, default=7)
    r.add_argument("--out", default=None)

    a = p.parse_args(argv)

    if a.cmd == "train":
        train(seed=a.seed, steps=a.steps, batch_size=a.batch_size, lr=a.lr,
              out=a.out)
        return

    model, ckpt = load_checkpoint(a.ckpt)

    if a.cmd == "eval":
        print(f"[eval] {a.ckpt} (seed {ckpt['seed']})")
        print(_fmt_eval("delay 6-16 (trained)",
                        evaluate(model, TaskTiming(), trials=a.trials)))
        print(_fmt_eval("delay 25-30 (long)",
                        evaluate(model, TaskTiming().with_delay(25, 30),
                                 trials=a.trials)))
    elif a.cmd == "lesion":
        panel = ({" ".join(a.regions): tuple(a.regions)} if a.regions else None)
        print(f"[lesion] {a.ckpt} (seed {ckpt['seed']}), {a.trials} trials/task")
        print_lesion_table(lesion_sweep(model, trials=a.trials, panel=panel))
    elif a.cmd == "record":
        record_trial(model, task=a.task, seed=a.seed, out=a.out)


if __name__ == "__main__":
    main()
