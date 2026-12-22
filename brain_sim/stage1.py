"""
Stage 1 driver: training, evaluation and lesions on the task battery.

    python -m brain_sim.stage1 train    --seed 0 [--pathmatched] --out ...
    python -m brain_sim.stage1 eval     --ckpt ... --out ....json
    python -m brain_sim.stage1 lesion   --ckpt ... --trial-seed A --out ....json
    python -m brain_sim.stage1 observer --out ....txt
    python -m brain_sim.stage1 bench    [--pathmatched]

The fixed recipe (HANDOFF Stage 1 §2) is the default of ``train``:
``--lr 3e-3 --adaptation --schedule hold --hold 900 2500 3e-4 1000
--steps 12000``, batch 64, data seed = seed + 1, wiring seed = seed.

Learning speed (HANDOFF §1d, §3 H4) is logged during training:
per-task training accuracy over each 50-step block (non-catch trials, scored as
in the evaluation), and a 256-trial-per-task evaluation every 500 steps. The
global RNG state is saved and restored around each evaluation, so the training
stream is the same with or without them.
"""
from __future__ import annotations

import argparse
import sys
import json
import os
import time
from typing import Dict, List, Optional, Sequence

import torch

from .battery import (ADDED_TASKS, ALL_TASKS, DELAY_TASKS, N_AUDITORY,
                      N_CLASSES, N_VISUAL, TASK_INDEX, YANG_TASKS, Battery,
                      BatteryTiming, COND_NAMES, catch_success, ideal_observer,
                      DM_TASKS, IMPLEMENTATION_NOTES, learns_battery,
                      responded, silent_steps, trial_correct)
from .core import SimGraph, build_sim_graph, shuffle_sim_graph
from .model import DT_MS, BrainRNN
from .run import (LESION_PANEL, hold_schedule_lambda, load_checkpoint,
                  save_checkpoint, trial_loss, _wiring_of)

# Reserve run (attempt 3; HANDOFF "Stage 1 reserve: pre-registration"):
# 24,000 steps, shaping of the three added tasks ramped linearly over the
# first SHAPING_STEPS steps; everything else as RECIPE.
RESERVE_STEPS = 24_000
SHAPING_STEPS = 8_000
RECIPE = dict(steps=12_000, lr=3e-3, batch_size=64, adaptation=True,
              hold=dict(warmup=900, decay_end=2500, hold_lr=3e-4, final=1000))
EVAL_SEED = 31_337            # checkpoint and final evaluations
LOG_EVERY = 50
EVAL_EVERY = 500
EVAL_TRIALS = 256
HALFWAY_FROM = 200
NEVER = 12_000


def make_model(sim: SimGraph, seed: int, adaptation: bool = True,
               tonic: Optional[Dict[str, float]] = None) -> BrainRNN:
    return BrainRNN(sim, seed=seed, adaptation=adaptation, n_classes=N_CLASSES,
                    n_visual=N_VISUAL, n_auditory=N_AUDITORY, tonic=tonic)


def wiring(seed: int, pathmatched: bool, sim: Optional[SimGraph] = None) -> SimGraph:
    sim = sim or build_sim_graph(verbose=False)
    return shuffle_sim_graph(sim, seed, match_paths=True) if pathmatched else sim


# ── evaluation ───────────────────────────────────────────────────────────────
@torch.no_grad()
def evaluate_battery(model: BrainRNN, timing: Optional[BatteryTiming] = None,
                     trials: int = 512, seed: int = EVAL_SEED,
                     tasks: Sequence[str] = ALL_TASKS,
                     batch_size: int = 128) -> Dict[str, Dict[str, float]]:
    """
    Per task: accuracy on non-catch trials, per-condition accuracy, silence
    before go (fraction of pre-go steps where SILENT wins, catch trials
    included), catch success, and the trial counts. Deterministic in ``seed``.
    """
    was_training = model.training
    model.eval()
    torch.manual_seed(seed)
    bat = Battery(timing or BatteryTiming())
    out: Dict[str, Dict[str, float]] = {}
    for task in tasks:
        gen = torch.Generator().manual_seed(seed + 101 * TASK_INDEX[task])
        hits: List[torch.Tensor] = []
        conds: List[torch.Tensor] = []
        catch: List[torch.Tensor] = []
        resp: List[torch.Tensor] = []
        sil_w = sil_n = 0.0
        done = 0
        while done < trials:
            take = min(batch_size, trials - done)
            batch = bat.sample(take, tasks=[task], generator=gen)
            logits = model(batch.visual, batch.auditory)
            ok = trial_correct(logits, batch)
            keep = ~batch.is_catch
            hits.append(ok[keep])
            conds.append(batch.cond[keep])
            catch.append(catch_success(logits, batch))
            r = responded(logits, batch)
            resp.append(r[~r.isnan()])
            w, n = silent_steps(logits, batch)
            sil_w += float(w.sum())
            sil_n += float(n.sum())
            done += take
        h, c, k = torch.cat(hits), torch.cat(conds), torch.cat(catch)
        res = {"acc": float(h.mean()) if h.numel() else float("nan"),
               "n": int(h.numel()),
               "silence": sil_w / max(sil_n, 1.0),
               "catch": float(k.mean()) if k.numel() else float("nan"),
               "catch_n": int(k.numel())}
        rr = torch.cat(resp)
        res["response_rate"] = float(rr.mean()) if rr.numel() else float("nan")
        if task == "interval":          # descriptive only, not a bar
            for I in sorted(set(c.tolist())):
                sel = h[c == I]
                res[f"acc_I{I}"] = float(sel.mean())
                res[f"n_I{I}"] = int(sel.numel())
        for code, name in COND_NAMES.get(task, {}).items():
            sel = h[c == code]
            res[f"acc_{name}"] = float(sel.mean()) if sel.numel() else float("nan")
            res[f"n_{name}"] = int(sel.numel())
        out[task] = res
    if was_training:
        model.train()
    return out


def summarize(per_task: Dict[str, Dict[str, float]]) -> Dict[str, float]:
    tasks = [t for t in ALL_TASKS if t in per_task]
    delay = [t for t in DELAY_TASKS if t in per_task]
    return {"mean_all": sum(per_task[t]["acc"] for t in tasks) / len(tasks),
            "mean_delay": (sum(per_task[t]["acc"] for t in delay) / len(delay)
                           if delay else float("nan"))}


def format_eval(per_task: Dict[str, Dict[str, float]]) -> str:
    lines = [f"  {'task':<16}{'acc':>7}{'silence':>9}{'catch':>7}{'resp':>7}   conditions"]
    for t in ALL_TASKS:
        if t not in per_task:
            continue
        r = per_task[t]
        conds = "  ".join(f"{name} {r['acc_' + name]:.1%}"
                          for name in COND_NAMES.get(t, {}).values())
        lines.append(f"  {t:<16}{r['acc']:>7.1%}{r['silence']:>9.1%}"
                     f"{r['catch']:>7.1%}{r['response_rate']:>7.1%}   {conds}")
    return "\n".join(lines)


# ── learning-speed measures (HANDOFF §3, H4) ─────────────────────────────────
def time_to_halfway(blocks: List[Dict], bar: float = 0.85,
                    start: int = HALFWAY_FROM, never: int = NEVER) -> int:
    """
    First logged step at which the battery-mean training accuracy (over the
    preceding 50-step block) exceeds the midpoint between its value at
    ``start`` and ``bar``; ``start`` if already >= bar there; ``never`` if never.
    """
    at = {b["step"]: b["battery_mean"] for b in blocks}
    if start not in at:
        return never
    v0 = at[start]
    if v0 >= bar:
        return start
    mid = v0 + (bar - v0) / 2
    for b in blocks:
        if b["step"] > start and b["battery_mean"] > mid:
            return b["step"]
    return never


def steps_to_criterion(evals: List[Dict], never: int = NEVER) -> int:
    for e in evals:
        if e["criterion"]["learned"]:
            return e["step"]
    return never


# ── training ─────────────────────────────────────────────────────────────────
def train_battery(seed: int = 0, pathmatched: bool = False,
                  out: Optional[str] = None, steps: int = RECIPE["steps"],
                  lr: float = RECIPE["lr"], batch_size: int = RECIPE["batch_size"],
                  adaptation: bool = RECIPE["adaptation"],
                  hold: Optional[Dict] = None, sim: Optional[SimGraph] = None,
                  log_every: int = LOG_EVERY, eval_every: int = EVAL_EVERY,
                  eval_trials: int = EVAL_TRIALS, checkpoint_every: int = 500,
                  grad_clip: float = 1.0, shaping_steps: int = 0,
                  state_every: int = 0, resume: bool = False,
                  stop_file: Optional[str] = None,
                  stop_after: Optional[int] = None) -> Optional[BrainRNN]:
    """
    Train on the battery. Stop/resume infrastructure (not part of any recipe):
    every ``state_every`` steps a full training state (weights, optimizer,
    scheduler, step, logs, RNG states; shaping follows from the step) is saved
    as ``<out>.state.<step>.pt``, keeping the last two. If ``stop_file``
    exists after a step, or the step equals ``stop_after`` (tests), the state
    is saved and the function returns None (CLI exit code 75). ``resume``
    continues from the latest saved state, bit-identically.
    """
    hold = dict(hold or RECIPE["hold"])
    sim = wiring(seed, pathmatched, sim)
    if pathmatched:
        gg = sim.graph.graph
        print(f"[wiring] path-matched shuffle, seed {seed}: {gg['swaps']} swaps, "
              f"interior kept {gg['interior_kept']}/{gg['interior_edges']}, "
              f"paths {gg['path_metrics']}", flush=True)
    torch.manual_seed(seed)
    model = make_model(sim, seed, adaptation)
    bat = Battery(BatteryTiming())
    data_seed = seed + 1
    gen = torch.Generator().manual_seed(data_seed)
    opt = torch.optim.Adam(model.parameters(), lr=lr)
    sched = torch.optim.lr_scheduler.LambdaLR(opt, hold_schedule_lambda(
        steps, lr, int(hold["warmup"]), int(hold["decay_end"]),
        float(hold["hold_lr"]), int(hold["final"])))
    out = out or os.path.join(os.path.dirname(__file__), "_runs", "stage1",
                              f"{'pm' if pathmatched else 'atlas'}_s{seed}.pt")
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    speed_path = out.replace(".pt", "") + ".speed.json"
    meta = {"stage": 1, "seed": seed, "pathmatched": pathmatched, "steps": steps,
            "lr": lr, "batch_size": batch_size, "adaptation": adaptation,
            "schedule": "hold", "hold": hold, "data_seed": data_seed,
            "eval_seed": EVAL_SEED, "eval_trials": eval_trials,
            "shaping_steps": shaping_steps, "dt_ms": DT_MS}
    from .core import atlas_identity
    meta["atlas"] = atlas_identity(sim)
    print(f"[train] {json.dumps(meta)} params="
          f"{sum(p.numel() for p in model.parameters()):,}", flush=True)

    blocks: List[Dict] = []
    evals: List[Dict] = []
    hits = torch.zeros(len(ALL_TASKS))
    counts = torch.zeros(len(ALL_TASKS))
    t0 = time.time()
    start = 1
    state_glob = out.replace(".pt", "") + ".state."

    def save_state(step: int) -> None:
        path = f"{state_glob}{step}.pt"
        torch.save({"step": step, "model": model.state_dict(), "opt": opt.state_dict(),
                    "sched": sched.state_dict(), "blocks": blocks, "evals": evals,
                    "hits": hits, "counts": counts, "gen": gen.get_state(),
                    "torch_rng": torch.get_rng_state(), "elapsed": time.time() - t0,
                    "meta": meta}, path + ".tmp")
        os.replace(path + ".tmp", path)
        for old in _state_files(state_glob)[:-2]:
            os.remove(old)
        print(f"[state] saved step {step} -> {path}", flush=True)

    if resume and not _state_files(state_glob):
        raise FileNotFoundError(f"--resume: no saved state matching {state_glob}*.pt")
    if resume:
        st = torch.load(_state_files(state_glob)[-1], map_location="cpu", weights_only=False)
        model.load_state_dict(st["model"])
        opt.load_state_dict(st["opt"])
        sched.load_state_dict(st["sched"])
        blocks, evals = st["blocks"], st["evals"]
        hits.copy_(st["hits"])
        counts.copy_(st["counts"])
        gen.set_state(st["gen"])
        torch.set_rng_state(st["torch_rng"])
        t0 = time.time() - st["elapsed"]
        start = st["step"] + 1
        print(f"[state] resumed from step {st['step']}", flush=True)
    model.train()
    for step in range(start, steps + 1):
        if shaping_steps:
            bat.shaping = min(1.0, (step - 1) / shaping_steps)
        batch = bat.sample(batch_size, generator=gen)
        logits = model(batch.visual, batch.auditory)
        parts = trial_loss(logits, batch)
        opt.zero_grad(set_to_none=True)
        parts["loss"].backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), grad_clip)
        opt.step()
        sched.step()

        ok = trial_correct(logits.detach(), batch)
        keep = ~batch.is_catch
        hits.index_add_(0, batch.task[keep], ok[keep])
        counts.index_add_(0, batch.task[keep], torch.ones(int(keep.sum())))

        if step % log_every == 0:
            acc = (hits / counts.clamp(min=1)).tolist()
            per = {t: acc[i] for i, t in enumerate(ALL_TASKS)}
            row = {"step": step, "loss": parts["loss"].item(),
                   "battery_mean": sum(acc) / len(acc), "per_task": per,
                   "lr": sched.get_last_lr()[0], "sec": round(time.time() - t0, 1)}
            blocks.append(row)
            hits.zero_()
            counts.zero_()
            print(f"  step {step:>5}/{steps} loss {row['loss']:.4f} "
                  f"(pre {parts['pre'].item():.3f} post {parts['post'].item():.3f}) "
                  f"lr {row['lr']:.2e} train-mean {row['battery_mean']:.1%} "
                  f"[{time.time() - t0:.0f}s]", flush=True)

        if eval_every and step % eval_every == 0:
            rng = torch.get_rng_state()
            res = evaluate_battery(model, trials=eval_trials)
            torch.set_rng_state(rng)
            crit = learns_battery(res)
            evals.append({"step": step, "per_task": res, "criterion": crit,
                          **summarize(res)})
            print(f"[ckpt-eval] step {step}: Yang {crit['yang_passed']}/20, added "
                  f"{crit['added_passed']}/3, learned={crit['learned']}, "
                  f"mean {summarize(res)['mean_all']:.1%}", flush=True)
            with open(speed_path, "w") as fh:
                json.dump({"meta": meta, "blocks": blocks, "evals": evals}, fh)
        if checkpoint_every and step % checkpoint_every == 0 and step < steps:
            save_checkpoint(out + ".partial.pt", model, seed,
                            {**meta, "steps_done": step, "partial": True})
            model.train()
        stop = (stop_file and os.path.exists(stop_file)) or step == stop_after
        if (state_every and step % state_every == 0 and step < steps) or (stop and step < steps):
            save_state(step)
        if stop and step < steps:
            print(f"[state] clean stop at step {step}", flush=True)
            return None

    speed = {"time_to_halfway": time_to_halfway(blocks, never=steps),
             "steps_to_criterion": steps_to_criterion(evals, never=steps)}
    print(f"[speed] seed {seed}: {speed}", flush=True)
    with open(speed_path, "w") as fh:
        json.dump({"meta": meta, "blocks": blocks, "evals": evals, **speed}, fh)
    save_checkpoint(out, model, seed, {**meta, **speed,
                                       "wiring_info": _wiring_info(sim)})
    print(f"[train] saved {out} ({time.time() - t0:.0f}s)", flush=True)
    return model


def _state_files(prefix: str) -> List[str]:
    import glob
    files = glob.glob(prefix + "*.pt")
    return sorted(files, key=lambda f: int(f[len(prefix):-3]))


def _wiring_info(sim: SimGraph) -> Dict:
    gg = sim.graph.graph
    keys = ("wiring", "wiring_seed", "match_paths", "swaps", "interior_kept",
            "interior_edges", "path_metrics")
    return {k: gg[k] for k in keys if k in gg}


# ── lesions ──────────────────────────────────────────────────────────────────
def lesion_battery(model: BrainRNN, trials: int = 1024, seed: int = EVAL_SEED,
                   panel: Optional[Dict[str, Sequence[str]]] = None) -> Dict:
    """Intact plus every panel lesion, per-task results at the trained delays."""
    panel = panel or LESION_PANEL
    model.heal()
    rows = {"intact": evaluate_battery(model, trials=trials, seed=seed)}
    for name, regions in panel.items():
        present = [r for r in regions if r in model.sim.index]
        if not present:
            continue
        model.lesion(*present)
        rows[name] = evaluate_battery(model, trials=trials, seed=seed)
        print(f"[lesion] {name}: mean {summarize(rows[name])['mean_all']:.1%}",
              flush=True)
    model.heal()
    return rows


# ── timing benchmark (forward + backward, no optimiser step, nothing saved) ──
def bench(pathmatched: bool = False, steps: int = 3, batch_size: int = 64,
          timing: Optional[BatteryTiming] = None,
          held_out: bool = False) -> Dict[str, float]:
    sim = wiring(0, pathmatched)
    model = make_model(sim, 0)
    timing = timing or (BatteryTiming().with_delay(35, 45) if held_out
                        else BatteryTiming())
    bat = Battery(timing)
    gen = torch.Generator().manual_seed(1)
    # the longest trials: every trial at the maximum delay
    long = timing.with_delay(timing.delay_max, timing.delay_max)
    bat_long = Battery(long)
    out = {}
    for name, b in (("mixed", bat), ("all_max_delay", bat_long)):
        secs = []
        for _ in range(steps):
            batch = b.sample(batch_size, generator=gen)
            t = time.time()
            logits = model(batch.visual, batch.auditory)
            trial_loss(logits, batch)["loss"].backward()
            model.zero_grad(set_to_none=True)
            secs.append(time.time() - t)
        out[f"{name}_T"] = batch.steps
        out[f"{name}_s_per_step"] = sorted(secs)[len(secs) // 2]
    with torch.no_grad():
        batch = bat.sample(128, tasks=["dms"], generator=gen)
        t = time.time()
        model(batch.visual, batch.auditory)
        out["eval_trials_per_s"] = 128 / (time.time() - t)
    return out


# ── cli ──────────────────────────────────────────────────────────────────────
def main(argv: Optional[Sequence[str]] = None) -> None:
    p = argparse.ArgumentParser(prog="python -m brain_sim.stage1")
    sub = p.add_subparsers(dest="cmd", required=True)
    t = sub.add_parser("train")
    t.add_argument("--seed", type=int, required=True)
    t.add_argument("--pathmatched", action="store_true")
    t.add_argument("--steps", type=int, default=RECIPE["steps"])
    t.add_argument("--out", default=None)
    t.add_argument("--shaping-steps", type=int, default=0)
    t.add_argument("--state-every", type=int, default=0)
    t.add_argument("--resume", action="store_true")
    t.add_argument("--stop-file", default=None)
    t.add_argument("--hold", nargs=4, type=float, default=None,
                   metavar=("WARMUP", "DECAY_END", "HOLD_LR", "FINAL"))
    e = sub.add_parser("eval")
    e.add_argument("--ckpt", required=True)
    e.add_argument("--trials", type=int, default=512)
    e.add_argument("--out", required=True)
    l = sub.add_parser("lesion")
    l.add_argument("--ckpt", required=True)
    l.add_argument("--trials", type=int, default=1024)
    l.add_argument("--trial-seed", type=int, required=True)
    l.add_argument("--out", required=True)
    o = sub.add_parser("observer")
    o.add_argument("--trials", type=int, default=20_000)
    o.add_argument("--out", required=True)
    bn = sub.add_parser("bench")
    bn.add_argument("--pathmatched", action="store_true")
    bn.add_argument("--steps", type=int, default=3)
    bn.add_argument("--held-out", action="store_true", help="delays 35-45 (T up to 79)")
    a = p.parse_args(argv)

    if a.cmd == "train":
        m = train_battery(seed=a.seed, pathmatched=a.pathmatched, steps=a.steps, out=a.out,
                          shaping_steps=a.shaping_steps, state_every=a.state_every,
                          resume=a.resume, stop_file=a.stop_file,
                          hold=(dict(warmup=int(a.hold[0]), decay_end=int(a.hold[1]),
                                     hold_lr=a.hold[2], final=int(a.hold[3]))
                                if a.hold else None))
        if m is None:
            sys.exit(75)
    elif a.cmd == "eval":
        model, ck = load_checkpoint(a.ckpt)
        trained = evaluate_battery(model, trials=a.trials)
        held = evaluate_battery(model, BatteryTiming().with_delay(35, 45),
                                trials=a.trials, tasks=DELAY_TASKS)
        interval = evaluate_battery(model, BatteryTiming().with_interval(14, 16),
                                    trials=a.trials, tasks=["interval"])
        res = {"ckpt": a.ckpt, "seed": ck["seed"], "wiring": ck["wiring"]["kind"],
               "match_paths": ck["wiring"].get("match_paths", False),
               "trained": trained, "criterion": learns_battery(trained),
               "held_out_35_45": held, "interval_14_16": interval["interval"],
               **summarize(trained),
               "mean_delay_35_45": summarize(held)["mean_delay"]}
        with open(a.out, "w") as fh:
            json.dump(res, fh, indent=1)
        print(format_eval(trained))
        print(f"criterion: {res['criterion']}")
        print(f"mean 23 tasks {res['mean_all']:.1%}; 11 delay tasks at 35-45 "
              f"{res['mean_delay_35_45']:.1%}")
    elif a.cmd == "lesion":
        model, ck = load_checkpoint(a.ckpt)
        rows = lesion_battery(model, trials=a.trials, seed=a.trial_seed)
        with open(a.out, "w") as fh:
            json.dump({"ckpt": a.ckpt, "trial_seed": a.trial_seed,
                       "trials": a.trials, "rows": rows}, fh)
    elif a.cmd == "observer":
        lines = ["DM ideal observer (matched filter, first 6 steps of each "
                 f"stimulus, input noise {BatteryTiming().input_noise}, "
                 f"{a.trials} trials per task, seed 0); bar >= 95 %"]
        for task in DM_TASKS:
            acc = ideal_observer(task, trials=a.trials)
            lines.append(f"  {task:<16} {acc:.4f}  {'ok' if acc >= 0.95 else 'BELOW BAR'}")
        lines.append(IMPLEMENTATION_NOTES)
        text = "\n".join(lines)
        print(text)
        os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)
        with open(a.out, "w") as fh:
            fh.write(text + "\n")
    elif a.cmd == "bench":
        print(json.dumps(bench(a.pathmatched, a.steps, held_out=a.held_out), indent=1))


if __name__ == "__main__":
    main()
