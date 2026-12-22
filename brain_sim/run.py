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

from .core import build_sim_graph, shuffle_sim_graph, SimGraph
from .diagnose import (PREMOTOR_REGIONS, PROBE_REGIONS,
                       cross_delay_decoding, match_timecourse,
                       print_cross_delay_report, print_decoding_table,
                       print_timecourse_report, probe_time_decoding)
from .model import DT_MS, BrainRNN
from .tasks import (CATCH_FRACTION, N_CLASSES, TASKS, TaskBattery, TaskTiming,
                    accuracy, catch_success, silence_rate)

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
        "dt_ms": DT_MS,
        "noise": model.noise,
        "seed": seed,
        "adaptation": bool(model.adaptation),
        "n_classes": model.readout.out_features,
        "io": {"n_visual": model.n_visual, "n_auditory": model.n_auditory},
        # Fixed tonic drive (Stage 4); absent or empty in earlier checkpoints.
        "tonic": dict(getattr(model, "tonic_levels", {})),
        "regions": list(model.sim.regions),
        "wiring": _wiring_of(model.sim),
        # Atlas version and fingerprints (Stage 3); reuse the run's own record if present.
        "atlas": meta.get("atlas") or _atlas_identity(model.sim),
        "meta": meta,
    }, path)


_ATLAS_ID_CACHE: Dict = {}


def _atlas_identity(sim: SimGraph) -> Dict:
    key = id(sim)
    if key not in _ATLAS_ID_CACHE:
        from .core import atlas_identity
        _ATLAS_ID_CACHE[key] = atlas_identity(sim)
    return _ATLAS_ID_CACHE[key]


def _wiring_of(sim: SimGraph) -> Dict:
    """Which wiring a model was built on: the atlas, or a seeded shuffle."""
    kind = sim.graph.graph.get("wiring", "atlas")
    out = {"kind": kind, "seed": sim.graph.graph.get("wiring_seed"),
           "edges": [e.key for e in sim.edges]}
    if sim.graph.graph.get("match_paths"):
        out["match_paths"] = True
    return out


def load_checkpoint(path: str, sim: Optional[SimGraph] = None):
    """
    Rebuild a checkpoint's network. A shuffled-wiring checkpoint is rebuilt
    from its wiring seed (``shuffle_sim_graph`` is deterministic) and its edge
    list must match the stored one; checkpoints without a ``wiring`` entry
    predate stage 0 and are atlas-wired. The atlas version comes from the
    checkpoint's ``atlas`` block; checkpoints without one predate Stage 3 closure
    and are atlas version 0.
    """
    ckpt = torch.load(path, map_location="cpu")
    wiring = ckpt.get("wiring", {"kind": "atlas"})
    version = ckpt.get("atlas", {}).get("atlas_version", 0)
    sim = sim or build_sim_graph(verbose=False, version=version)
    if wiring["kind"] == "shuffled" and sim.graph.graph.get("wiring") != "shuffled":
        sim = shuffle_sim_graph(sim, int(wiring["seed"]),
                                match_paths=bool(wiring.get("match_paths", False)))
    if list(sim.regions) != list(ckpt["regions"]):
        raise RuntimeError("checkpoint was trained on a different sub-network")
    if "edges" in wiring and [e.key for e in sim.edges] != wiring["edges"]:
        raise RuntimeError("checkpoint was trained on a different wiring")
    io = ckpt.get("io", {})       # absent before stage 1: the one-hot I/O
    model = BrainRNN(sim, units=ckpt["units"], alpha=ckpt["alpha"],
                     noise=ckpt["noise"], n_classes=ckpt.get("n_classes", N_CLASSES),
                     seed=ckpt["seed"],
                     adaptation=bool(ckpt.get("adaptation", False)),
                     tonic=ckpt.get("tonic") or None,
                     **({"n_visual": io["n_visual"], "n_auditory": io["n_auditory"]}
                        if io else {}))
    model.load_state_dict(ckpt["state_dict"])
    model.eval()
    return model, ckpt


# ── evaluation ───────────────────────────────────────────────────────────────
@torch.no_grad()
def evaluate(model: BrainRNN, timing: TaskTiming, trials: int = 256,
             seed: int = 9_999, batch_size: int = 64,
             catch_fraction: float = CATCH_FRACTION) -> Dict[str, float]:
    """
    Per-task accuracy on freshly sampled trials.

    Accuracy is measured on non-catch trials only; catch trials are scored
    separately by whether the network stayed silent for the whole trial, and
    the silence figure covers every scored pre-"go" step of both kinds.
    """
    model.eval()
    # Deterministic: the step noise uses the global RNG, and the per-task trial
    # seed used to be ``seed + hash(task) % 1000``, which changes with every
    # process because Python randomises string hashes. Both made evals
    # unrepeatable between runs.
    torch.manual_seed(seed)
    battery = TaskBattery(timing, catch_fraction=catch_fraction)
    out: Dict[str, float] = {}
    all_catch: List[torch.Tensor] = []
    for task in TASKS:
        hits, n_scored, silence_hits, silence_steps = 0.0, 0, 0.0, 0
        gen = torch.Generator().manual_seed(seed + 101 * TASKS.index(task))
        done = 0
        while done < trials:
            take = min(batch_size, trials - done)
            batch = battery.sample(take, tasks=[task], generator=gen)
            logits = model(batch.visual, batch.auditory)
            hits += accuracy(logits, batch).sum().item()
            n_scored += int((~batch.is_catch).sum())
            pred = logits.argmax(dim=-1)
            silence_hits += float(((pred == 8) & batch.pre_mask).sum())
            silence_steps += int(batch.pre_mask.sum())
            all_catch.append(catch_success(logits, batch))
            done += take
        out[task] = hits / max(n_scored, 1)
        out[f"{task}_silence"] = silence_hits / max(silence_steps, 1)
    catch = torch.cat(all_catch) if all_catch else torch.zeros(0)
    out["catch"] = float(catch.mean()) if catch.numel() else float("nan")
    out["catch_n"] = float(catch.numel())
    return out


def _fmt_eval(name: str, res: Dict[str, float]) -> str:
    cells = "  ".join(f"{t}={res[t]:6.1%}" for t in TASKS)
    sil = "  ".join(f"{t}={res[t + '_silence']:5.1%}" for t in TASKS)
    catch = f"catch={res['catch']:5.1%}" if res["catch"] == res["catch"] else "catch=  n/a"
    return (f"  {name:<22} {cells}   | silent-before-go  {sil}   | "
            f"{catch} (n={int(res['catch_n'])})")


# ── training ─────────────────────────────────────────────────────────────────
def curriculum_timing(step: int, steps: int, final: TaskTiming,
                      warmup: float = 0.5) -> TaskTiming:
    """
    Delay range for a curriculum run: start at the shortest delays and widen the
    upper bound linearly until ``warmup`` of training has elapsed, then train on
    the full range for the rest. The lower bound never moves, so short delays
    are never dropped and the network cannot forget them.
    """
    if warmup <= 0:
        return final
    frac = min(1.0, step / max(1.0, steps * warmup))
    span = final.delay_max - final.delay_min
    hi = final.delay_min + int(round(frac * span))
    return final.with_delay(final.delay_min, max(final.delay_min, hi))


def hold_schedule_lambda(steps: int, max_lr: float, warmup: int,
                         decay_end: int, hold_lr: float, final: int):
    """
    LR multiplier (of ``max_lr``) for the "hold" schedule: linear warm-up from
    max_lr/25 to max_lr over ``warmup`` steps, cosine decay to ``hold_lr`` by
    ``decay_end``, hold at ``hold_lr`` until ``steps - final``, then cosine
    anneal to ~0 over the last ``final`` steps. Keeps a moderate learning rate
    for a long stretch instead of reaching low rates only at the very end.
    """
    import math
    lo = 1 / 25
    hold = hold_lr / max_lr
    anneal_start = steps - final
    if not (0 < warmup < decay_end <= anneal_start < steps):
        raise ValueError("need 0 < warmup < decay_end <= steps - final < steps")

    def f(i: int) -> float:              # i = number of scheduler steps taken
        if i < warmup:
            return lo + (1 - lo) * i / warmup
        if i < decay_end:
            t = (i - warmup) / (decay_end - warmup)
            return hold + (1 - hold) * 0.5 * (1 + math.cos(math.pi * t))
        if i < anneal_start:
            return hold
        t = min(1.0, (i - anneal_start) / final)
        return hold * 0.5 * (1 + math.cos(math.pi * t))
    return f


# Post-go loss of the shared plateau (match answered at chance between its
# two candidates); see HANDOFF "Training logs".
PLATEAU_ENTER = 0.26
PLATEAU_LEAVE = 0.20


def train(seed: int = 0, steps: int = 1000, batch_size: int = 64,
          lr: float = 3e-3, grad_clip: float = 1.0, out: Optional[str] = None,
          sim: Optional[SimGraph] = None, log_every: int = 50,
          tasks: Optional[Sequence[str]] = None,
          curriculum: bool = False, adaptation: bool = False,
          init: Optional[str] = None, data_seed: Optional[int] = None,
          evaluate_after: bool = True, schedule: str = "onecycle",
          hold: Optional[Dict[str, float]] = None,
          checkpoint_every: int = 0,
          wiring_seed: Optional[int] = None) -> BrainRNN:
    """
    Train one seed. With ``init``, continue from that checkpoint instead of a
    fresh network: weights (including adaptation gains) and the adaptation
    flag come from the checkpoint, the optimiser and the OneCycle schedule
    start fresh (checkpoints store no optimiser state), and the data stream
    defaults to a different seed so the first batches of the original run are
    not replayed.

    ``schedule="hold"`` uses :func:`hold_schedule_lambda` with ``hold``
    (warmup, decay_end, hold_lr, final). Plateau tracking: an EMA of the
    post-go loss (weight 0.01 per step) is logged; the first steps where it
    falls below PLATEAU_ENTER (on the plateau) and then below PLATEAU_LEAVE
    (left it) are printed as ``[plateau]`` lines and stored in the checkpoint.
    ``checkpoint_every`` > 0 writes a safety copy to ``<out>.partial.pt``;
    only the final checkpoint is ever scored.

    ``wiring_seed`` replaces the atlas tracts with a degree- and
    sign-preserving shuffle (:func:`shuffle_sim_graph`); weights and data
    streams are seeded exactly as for the atlas model of the same ``seed``.
    """
    sim = sim or build_sim_graph(verbose=True)
    if wiring_seed is not None and not init:
        sim = shuffle_sim_graph(sim, wiring_seed)
        print(f"[wiring] shuffled, wiring seed {wiring_seed} "
              f"(restarts {sim.graph.graph['restarts']}, "
              f"swaps {sim.graph.graph['swaps']})")
    torch.manual_seed(seed)
    if init:
        model, init_ckpt = load_checkpoint(init, sim)
        if init_ckpt["seed"] != seed:
            raise ValueError(f"--init checkpoint has seed {init_ckpt['seed']}, "
                             f"not {seed}")
        adaptation = bool(model.adaptation)
    else:
        model = BrainRNN(sim, seed=seed, adaptation=adaptation)
    final_timing = TaskTiming()
    battery = TaskBattery(final_timing)
    if data_seed is None:
        data_seed = seed + 1 + (10_000 if init else 0)
    gen = torch.Generator().manual_seed(data_seed)

    opt = torch.optim.Adam(model.parameters(), lr=lr)
    # steps=0 (load and save only) is allowed; OneCycleLR needs >= 1 step.
    if steps <= 0:
        sched = None
    elif schedule == "onecycle":
        sched = torch.optim.lr_scheduler.OneCycleLR(opt, max_lr=lr,
                                                    total_steps=steps)
    elif schedule == "hold":
        h = hold or {}
        sched = torch.optim.lr_scheduler.LambdaLR(opt, hold_schedule_lambda(
            steps, lr, int(h["warmup"]), int(h["decay_end"]),
            float(h["hold_lr"]), int(h["final"])))
    else:
        raise ValueError(f"unknown schedule {schedule!r}")
    out = out or os.path.join(RUN_DIR, f"seed{seed}.pt")
    post_ema: Optional[float] = None
    plateau: Dict[str, Optional[int]] = {"entered": None, "left": None}

    print(f"[train] seed={seed} steps={steps} batch={batch_size} lr={lr} "
          f"curriculum={curriculum} adaptation={adaptation} "
          f"init={init} data_seed={data_seed} schedule={schedule} "
          f"hold={hold} wiring={_wiring_of(model.sim)['kind']} "
          f"params={sum(p.numel() for p in model.parameters()):,}")
    model.train()
    for step in range(1, steps + 1):
        if curriculum:
            battery.timing = curriculum_timing(step, steps, final_timing)
        batch = battery.sample(batch_size, tasks=tasks, generator=gen)
        logits = model(batch.visual, batch.auditory)
        parts = trial_loss(logits, batch)
        opt.zero_grad(set_to_none=True)
        parts["loss"].backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), grad_clip)
        opt.step()
        sched.step()
        post = parts["post"].item()
        post_ema = post if post_ema is None else 0.99 * post_ema + 0.01 * post
        if plateau["entered"] is None and step > 200 and post_ema < PLATEAU_ENTER:
            plateau["entered"] = step
            print(f"[plateau] seed {seed} on the plateau at step {step} "
                  f"(post EMA {post_ema:.3f}, lr {sched.get_last_lr()[0]:.2e})",
                  flush=True)
        if (plateau["entered"] is not None and plateau["left"] is None
                and post_ema < PLATEAU_LEAVE):
            plateau["left"] = step
            print(f"[plateau] seed {seed} left the plateau at step {step} "
                  f"(post EMA {post_ema:.3f}, lr {sched.get_last_lr()[0]:.2e})",
                  flush=True)
        if checkpoint_every and step % checkpoint_every == 0 and step < steps:
            save_checkpoint(out + ".partial.pt", model, seed,
                            {"steps_done": step, "partial": True})
            model.train()
        if step % log_every == 0 or step == 1:
            acc = accuracy(logits.detach(), batch)
            per = {t: acc[batch.task == i].mean().item()
                   for i, t in enumerate(TASKS) if (batch.task == i).any()}
            msg = "  ".join(f"{t}={v:5.1%}" for t, v in per.items())
            print(f"  step {step:>4}/{steps}  loss {parts['loss'].item():.4f} "
                  f"(pre {parts['pre'].item():.3f} post {parts['post'].item():.3f} "
                  f"ema {post_ema:.3f}) "
                  f"lr {sched.get_last_lr()[0]:.2e}  "
                  f"d<={battery.timing.delay_max:<2}  {msg}", flush=True)

    battery.timing = final_timing
    if steps > 0:
        print(f"[plateau] seed {seed}: entered at step {plateau['entered']}, "
              f"left at step {plateau['left']}", flush=True)
    save_checkpoint(out, model, seed, {"steps": steps, "batch_size": batch_size,
                                       "lr": lr, "curriculum": curriculum,
                                       "adaptation": adaptation, "init": init,
                                       "data_seed": data_seed,
                                       "schedule": schedule, "hold": hold,
                                       "plateau": plateau})
    print(f"[train] saved {out}")
    if not evaluate_after:
        return model

    print("[eval] fresh trials")
    print(_fmt_eval("delay 4-30 (trained)", evaluate(model, TaskTiming())))
    print(_fmt_eval("delay 35-45 (unseen)",
                    evaluate(model, TaskTiming().with_delay(35, 45))))
    return model


# ── lesion sweep ─────────────────────────────────────────────────────────────
def lesion_sweep(model: BrainRNN, trials: int = 128,
                 panel: Optional[Dict[str, Sequence[str]]] = None,
                 seed: int = 9_999) -> List[Dict]:
    panel = panel or LESION_PANEL
    timing = TaskTiming()
    rows: List[Dict] = []

    model.heal()
    base = evaluate(model, timing, trials=trials, seed=seed)
    rows.append({"name": "intact", "regions": [], **{t: base[t] for t in TASKS}})

    for name, regions in panel.items():
        present = [r for r in regions if r in model.sim.index]
        if not present:
            continue
        model.lesion(*present)
        res = evaluate(model, timing, trials=trials, seed=seed)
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
    t.add_argument("--curriculum", action="store_true",
                   help="short delays first, widening to the full range")
    t.add_argument("--adaptation", action="store_true",
                   help="activity-dependent adaptation on every unit")
    t.add_argument("--schedule", default="onecycle", choices=["onecycle", "hold"])
    t.add_argument("--hold", type=float, nargs=4, default=None,
                   metavar=("WARMUP", "DECAY_END", "HOLD_LR", "FINAL"),
                   help="parameters for --schedule hold")
    t.add_argument("--checkpoint-every", type=int, default=0)
    t.add_argument("--shuffle-wiring", action="store_true",
                   help="shuffled-wiring control: degree- and sign-preserving "
                        "rewiring of the tracts, wiring seed = --seed")
    t.add_argument("--init", default=None,
                   help="continue from this checkpoint (fresh optimiser and "
                        "schedule; adaptation taken from the checkpoint)")

    e = sub.add_parser("eval", help="evaluate a checkpoint on fresh trials")
    e.add_argument("--ckpt", required=True)
    e.add_argument("--trials", type=int, default=256)

    l = sub.add_parser("lesion", help="lesion sweep over the default panel")
    l.add_argument("--ckpt", required=True)
    l.add_argument("--trials", type=int, default=128)
    l.add_argument("--regions", nargs="*", default=None,
                   help="lesion exactly these regions instead of the panel")

    d = sub.add_parser("decode", help="probe-time decoding diagnosis for match")
    d.add_argument("--ckpt", required=True)
    d.add_argument("--trials", type=int, default=512)
    d.add_argument("--window", default="probe", choices=["probe", "response"])
    d.add_argument("--timecourse", action="store_true",
                   help="one seeded pass: both windows, step-by-step decode, "
                        "behaviour on the same trials, shuffled control")
    d.add_argument("--cross-delay", action="store_true",
                   help="fit item-1 and same/diff decoders on delays 4-30, "
                        "test on 35-45 (lost vs drifted)")
    d.add_argument("--with-premotor", action="store_true",
                   help="add Premotor and SMA rows to --timecourse")
    d.add_argument("--train-delay", type=int, nargs=2, default=(4, 30),
                   metavar=("MIN", "MAX"), help="fit range for --cross-delay")
    d.add_argument("--test-delay", type=int, nargs=2, default=(35, 45),
                   metavar=("MIN", "MAX"), help="test range for --cross-delay")
    d.add_argument("--delay", type=int, nargs=2, default=None,
                   metavar=("MIN", "MAX"),
                   help="delay range for --timecourse (default: trained 4-30)")

    r = sub.add_parser("record", help="dump one trial as JSON")
    r.add_argument("--ckpt", required=True)
    r.add_argument("--task", default="recall", choices=list(TASKS))
    r.add_argument("--seed", type=int, default=7)
    r.add_argument("--out", default=None)

    a = p.parse_args(argv)

    if a.cmd == "train":
        train(seed=a.seed, steps=a.steps, batch_size=a.batch_size, lr=a.lr,
              out=a.out, curriculum=a.curriculum, adaptation=a.adaptation,
              init=a.init, schedule=a.schedule,
              hold=(dict(zip(("warmup", "decay_end", "hold_lr", "final"), a.hold))
                    if a.hold else None),
              checkpoint_every=a.checkpoint_every,
              wiring_seed=a.seed if a.shuffle_wiring else None)
        return

    model, ckpt = load_checkpoint(a.ckpt)

    if a.cmd == "eval":
        print(f"[eval] {a.ckpt} (seed {ckpt['seed']})")
        print(_fmt_eval("delay 4-30 (trained)",
                        evaluate(model, TaskTiming(), trials=a.trials)))
        print(_fmt_eval("delay 35-45 (unseen)",
                        evaluate(model, TaskTiming().with_delay(35, 45),
                                 trials=a.trials)))
    elif a.cmd == "lesion":
        panel = ({" ".join(a.regions): tuple(a.regions)} if a.regions else None)
        print(f"[lesion] {a.ckpt} (seed {ckpt['seed']}), {a.trials} trials/task")
        print_lesion_table(lesion_sweep(model, trials=a.trials, panel=panel))
    elif a.cmd == "decode" and a.cross_delay:
        print(f"[decode --cross-delay] {a.ckpt} (seed {ckpt['seed']}) — "
              f"match trials, {a.trials} per delay range")
        print_cross_delay_report(cross_delay_decoding(
            model, trials=a.trials, train_delay=tuple(a.train_delay),
            test_delay=tuple(a.test_delay)))
    elif a.cmd == "decode" and a.timecourse:
        print(f"[decode --timecourse] {a.ckpt} (seed {ckpt['seed']}) — match "
              f"trials, held-out half of {a.trials} trials")
        timing = TaskTiming().with_delay(*a.delay) if a.delay else None
        regions = ({**PROBE_REGIONS, **PREMOTOR_REGIONS} if a.with_premotor
                   else None)
        print_timecourse_report(match_timecourse(model, trials=a.trials,
                                                 timing=timing, regions=regions))
    elif a.cmd == "decode":
        print(f"[decode] {a.ckpt} (seed {ckpt['seed']}) — match trials, "
              f"{a.window} window, held-out half of {a.trials} trials")
        print_decoding_table(probe_time_decoding(model, trials=a.trials,
                                                 window=a.window))
    elif a.cmd == "record":
        record_trial(model, task=a.task, seed=a.seed, out=a.out)


if __name__ == "__main__":
    main()
