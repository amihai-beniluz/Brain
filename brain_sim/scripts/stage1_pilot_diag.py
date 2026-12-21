"""
No-training diagnostics on the Stage 1 pilot checkpoint (reviewer items D1-D5).

    python -m brain_sim.scripts.stage1_pilot_diag <ckpt> <out.json>

D1 reversal answers per round, cross-tabulated against stimulus, round 1, cue.
D2 held-out ridge decoding (all-region rates) of cue and current stimulus in
   reversal: pre-response part of round 2, and the scored windows of rounds 2-3.
D3 interval: first-response time vs click 2 / due step, slope of produced
   interval on true interval, first class, catch-trial first-speech time, and a
   descriptive re-score requiring 2 consecutive non-silent steps.
D4 RT Go / RT Anti catch failures: when (relative to trial start) and which class.
D5 re-evaluation of all 23 tasks at 1024 trials with a second trial seed.
Nothing here is a bar; everything is descriptive.
"""
from __future__ import annotations

import json
import sys
from collections import Counter

import torch

from brain_sim.battery import (ALL_TASKS, SILENT, N_DIR, Battery, BatteryTiming,
                               interval_tolerance, task_passes)
from brain_sim.run import load_checkpoint
from brain_sim.stage1 import evaluate_battery

SEED = 4242


@torch.no_grad()
def run_rates(model, batch):
    """Logits (B,T,C) and all-region rates (B,T,R*U)."""
    B, T, _ = batch.visual.shape
    x = batch.visual.new_zeros(B, model.n_regions, model.units)
    a = torch.zeros_like(x) if model.adaptation else None
    logits, rates = [], []
    for t in range(T):
        out = model.step(x, batch.visual[:, t], batch.auditory[:, t], a=a)
        x, a = out if model.adaptation else (out, None)
        r = model.rate(x)
        logits.append(model.readout(r.index_select(1, model.readout_idx).reshape(B, -1)))
        rates.append(r.reshape(B, -1))
    return torch.stack(logits, 1), torch.stack(rates, 1)


def ridge_acc(X, y, lam=1.0):
    """2-fold held-out accuracy of a ridge classifier, y in {0,1}."""
    n = len(y)
    idx = torch.randperm(n, generator=torch.Generator().manual_seed(0))
    accs = []
    for tr, te in ((idx[: n // 2], idx[n // 2:]), (idx[n // 2:], idx[: n // 2])):
        mu, sd = X[tr].mean(0), X[tr].std(0) + 1e-6
        Xt = torch.cat([(X[tr] - mu) / sd, torch.ones(len(tr), 1)], 1)
        Xe = torch.cat([(X[te] - mu) / sd, torch.ones(len(te), 1)], 1)
        t = y[tr].float() * 2 - 1
        tm = t.mean()                              # centred target: intercept unpenalised
        Xt, Xe = Xt[:, :-1], Xe[:, :-1]
        w = torch.linalg.solve(Xt.T @ Xt + lam * len(tr) * torch.eye(Xt.shape[1]), Xt.T @ (t - tm))
        accs.append(float(((Xe @ w + tm > 0).long() == y[te]).float().mean()))
    return sum(accs) / 2


def d1_d2(model, bat, gen, n=1024):
    batch = bat.sample(n, tasks=["reversal"], generator=gen, catch_fraction=0.0)
    logits, rates = run_rates(model, batch)
    L, F, U = bat.timing.round_len, bat.timing.round_fix, bat.timing.round_unscored
    rows = []
    for b in range(n):
        ev = batch.events[b]
        ans = []
        for k, start in enumerate(ev["rounds"]):
            lo, hi = start + F + U, start + L
            ans.append(int(logits[b, lo:hi].mean(0)[:N_DIR].argmax()))
        rows.append((ev["reverse"], ev["dirs"], ans))
    out = {}
    r1_ok = sum(a[0] == d[0] for _, d, a in rows) / n
    out["round1_correct"] = r1_ok
    tab = Counter()
    for rev, d, a in rows:
        for k in (1, 2):
            rel_stim = ("same" if a[k] == d[k] else
                        "opposite" if a[k] == (d[k] + 4) % 8 else "other")
            tab[(("reverse" if rev else "keep"), f"round{k + 1}", rel_stim,
                 "=r1ans" if a[k] == a[0] else "!=r1ans",
                 "stim=r1stim" if d[k] == d[0] else "stim!=r1stim")] += 1
    out["crosstab"] = {" | ".join(k): v for k, v in sorted(tab.items())}
    allans = [x for _, _, a in rows for x in a[1:]]
    for k in (1, 2):
        for cue in ("keep", "reverse"):
            sel = [a for rev, _, a in rows if rev == (cue == "reverse")]
            out[f"{cue}_round{k + 1}_P(ans=previous round answer)"] = (
                sum(a[k] == a[k - 1] for a in sel) / len(sel))
    out["frac_answers_0_or_4"] = sum(x in (0, 4) for x in allans) / len(allans)
    # simple summary: P(answer == stimulus) and P(answer == round-1 answer)
    for cue in ("keep", "reverse"):
        sel = [r for r in rows if r[0] == (cue == "reverse")]
        same = sum(a[k] == d[k] for _, d, a in sel for k in (1, 2)) / (2 * len(sel))
        rep = sum(a[k] == a[0] for _, d, a in sel for k in (1, 2)) / (2 * len(sel))
        out[f"{cue}_P(ans=stim)"] = same
        out[f"{cue}_P(ans=round1 answer)"] = rep
    # D2 decode
    cue_y = batch.cond.long()
    r2 = batch.events[0]["rounds"][1]
    dec = {}
    windows = {"round2_pre_response": (r2, r2 + F),
               "round2_scored": (r2 + F + U, r2 + L),
               "round3_scored": (r2 + L + F + U, r2 + 2 * L)}
    for name, (lo, hi) in windows.items():
        X = rates[:, lo:hi].mean(1)
        k = 1 if "round2" in name else 2
        stim_y = torch.tensor([int(ev["dirs"][k] == 4) for ev in batch.events])
        ans_y = torch.tensor([int(a[k] == 4) for _, _, a in rows]) if "scored" in name else None
        dec[name] = {"cue": ridge_acc(X, cue_y), "current_stim": ridge_acc(X, stim_y)}
        # behaviour in this window
        if "scored" in name:
            tgt = torch.tensor([(ev["dirs"][k] + (4 if ev["reverse"] else 0)) % 8
                                for ev in batch.events])
            dec[name]["behaviour_correct"] = float(
                (torch.tensor([a[k] for _, _, a in rows]) == tgt).float().mean())
            dec[name]["correct_answer_decodable"] = ridge_acc(X, (tgt == 4).long())
    out["decode"] = dec
    return out


def d3(model, bat, gen, n=1024):
    batch = bat.sample(n, tasks=["interval"], generator=gen, catch_fraction=0.15)
    logits = run_rates(model, batch)[0]
    pred = logits.argmax(-1)
    per_I, catch_rows, prod = {}, [], []
    two = Counter()
    for b in range(n):
        ev = batch.events[b]
        p = pred[b, :ev["n"]]
        spoke = (p != SILENT).nonzero().flatten().tolist()
        first = spoke[0] if spoke else None
        if batch.is_catch[b]:
            catch_rows.append(None if first is None else first - ev["click1"])
            continue
        I = int(batch.cond[b])
        c2, due = ev["click2"], ev["due"]
        d = per_I.setdefault(I, {"n": 0, "silent_all": 0, "before_c2": 0, "rel_due": [],
                                 "first_class": Counter()})
        d["n"] += 1
        if first is None:
            d["silent_all"] += 1
        else:
            if first < c2:
                d["before_c2"] += 1
            d["rel_due"].append(first - due)
            d["first_class"][int(p[first])] += 1
            if first >= c2:
                prod.append((I, first - c2))
        # 2 consecutive non-silent steps
        f2 = next((t for t in range(len(p) - 1) if p[t] != SILENT and p[t + 1] != SILENT), None)
        ok2 = f2 is not None and int(p[f2]) == 0 and abs(f2 - due) <= interval_tolerance(I)
        two[I] += int(ok2)
    summ = {}
    for I, d in sorted(per_I.items()):
        rd = d["rel_due"]
        rd_s = sorted(rd)
        summ[I] = {"n": d["n"], "never_spoke": d["silent_all"] / d["n"],
                   "spoke_before_click2": d["before_c2"] / d["n"],
                   "median_first_minus_due": rd_s[len(rd_s) // 2] if rd else None,
                   "early_beyond_tol": sum(x < -interval_tolerance(I) for x in rd) / d["n"],
                   "late_beyond_tol": sum(x > interval_tolerance(I) for x in rd) / d["n"],
                   "first_class": dict(d["first_class"].most_common(3)),
                   "acc_2consecutive": two[I] / d["n"]}
    if len(prod) > 2:
        x = torch.tensor([p[0] for p in prod], dtype=torch.float)
        y = torch.tensor([p[1] for p in prod], dtype=torch.float)
        slope = float(((x - x.mean()) * (y - y.mean())).sum() / ((x - x.mean()) ** 2).sum())
        icpt = float(y.mean() - slope * x.mean())
    else:
        slope = icpt = None
    cs = [c for c in catch_rows if c is not None]
    return {"per_interval": summ,
            "produced_vs_true": {"slope": slope, "intercept": icpt, "n": len(prod),
                                 "note": "produced = first response - click 2, for responses after click 2"},
            "catch": {"n": len(catch_rows), "stayed_silent": catch_rows.count(None) / max(1, len(catch_rows)),
                      "first_speech_after_click1_hist": dict(sorted(Counter(cs).items()))}}


def d4(model, bat, gen, n=1024):
    out = {}
    for task in ("rt_go", "rt_anti"):
        batch = bat.sample(n, tasks=[task], generator=gen, catch_fraction=1.0)
        pred = run_rates(model, batch)[0].argmax(-1)
        fails, cls, when = 0, Counter(), Counter()
        for b in range(n):
            nn = batch.events[b].get("n", pred.shape[1]) if isinstance(batch.events[b], dict) else pred.shape[1]
            m = batch.pre_mask[b]
            spoke = ((pred[b] != SILENT) & m).nonzero().flatten().tolist()
            if spoke:
                fails += 1
                cls[int(pred[b, spoke[0]])] += 1
                when[(spoke[0] // 10) * 10] += 1
        out[task] = {"n": n, "catch_success": 1 - fails / n,
                     "first_wrong_class": dict(cls.most_common()),
                     "first_wrong_step_by_decade": dict(sorted(when.items()))}
    return out


def d6_interval_decode(model, bat, gen, n=1024):
    """Decode interval I (short 4-7 vs long 9-12; and linear) from rates just after click 2."""
    batch = bat.sample(n, tasks=["interval"], generator=gen, catch_fraction=0.0)
    logits, rates = run_rates(model, batch)
    I = batch.cond.float()
    out = {}
    for name, (a, b) in {"click2+0..2": (0, 3), "click2+3..4": (3, 5)}.items():
        X = torch.stack([rates[i, batch.events[i]["click2"] + a:batch.events[i]["click2"] + b].mean(0)
                         for i in range(n)])
        sel = (I <= 7) | (I >= 9)
        out[name] = {"short_vs_long_acc": ridge_acc(X[sel], (I[sel] >= 9).long())}
        # linear ridge regression of I, 2-fold held-out R^2
        idx = torch.randperm(n, generator=torch.Generator().manual_seed(0))
        r2s = []
        for tr, te in ((idx[: n // 2], idx[n // 2:]), (idx[n // 2:], idx[: n // 2])):
            mu, sd = X[tr].mean(0), X[tr].std(0) + 1e-6
            Xt = torch.cat([(X[tr] - mu) / sd, torch.ones(len(tr), 1)], 1)
            Xe = torch.cat([(X[te] - mu) / sd, torch.ones(len(te), 1)], 1)
            Xt, Xe = Xt[:, :-1], Xe[:, :-1]
            im = I[tr].mean()                      # centred target: intercept unpenalised
            w = torch.linalg.solve(Xt.T @ Xt + len(tr) * torch.eye(Xt.shape[1]), Xt.T @ (I[tr] - im))
            pred = Xe @ w + im
            r2s.append(float(1 - ((pred - I[te]) ** 2).sum() / ((I[te] - I[te].mean()) ** 2).sum()))
        out[name]["R2_interval"] = sum(r2s) / 2
    # control: the same decode just before click 2 (I not yet available, but click-1 elapsed time = I)
    X = torch.stack([rates[i, batch.events[i]["click2"] - 1] for i in range(n)])
    sel = (I <= 7) | (I >= 9)
    out["click2-1 (elapsed time since click 1)"] = {
        "short_vs_long_acc": ridge_acc(X[sel], (I[sel] >= 9).long())}
    return out


def extra():
    """Reviewer round 2: D6 interval decode, D7 evaluation with adaptation zeroed."""
    ckpt, outp = sys.argv[2], sys.argv[3]
    torch.manual_seed(SEED)
    model, _ = load_checkpoint(ckpt)
    model.eval()
    bat = Battery(BatteryTiming())
    res = {"ckpt": ckpt, "seed": SEED}
    res["D6_interval_decode"] = d6_interval_decode(model, bat, torch.Generator().manual_seed(SEED + 1))
    print("D6 done", flush=True)
    res["D1_reversal_intact"] = {k: v for k, v in d1_d2(
        model, bat, torch.Generator().manual_seed(SEED + 2)).items() if k != "crosstab"}
    with torch.no_grad():
        model.adapt_gain_raw.fill_(-1e4)          # softplus -> 0: adaptation off at eval only
    assert float(model.adapt_gain().max()) < 1e-6
    res["D7_reversal_noadapt"] = {k: v for k, v in d1_d2(
        model, bat, torch.Generator().manual_seed(SEED + 2)).items() if k != "crosstab"}
    ev = evaluate_battery(model, trials=512, seed=SEED)
    res["D7_all_noadapt_512"] = {t: {**ev[t], "passes": task_passes(t, ev[t])} for t in ALL_TASKS}
    print("D7 done", flush=True)
    json.dump(res, open(outp, "w"), indent=1, default=str)


def d6_only():
    ckpt, outp = sys.argv[2], sys.argv[3]
    torch.manual_seed(SEED)
    model, _ = load_checkpoint(ckpt)
    model.eval()
    res = {"ckpt": ckpt, "seed": SEED, "D6_interval_decode": d6_interval_decode(
        model, Battery(BatteryTiming()), torch.Generator().manual_seed(SEED + 1))}
    json.dump(res, open(outp, "w"), indent=1)


def d3_only():
    """D3 (interval timing) on one checkpoint: d3 <ckpt> <out.json>."""
    ckpt, outp = sys.argv[2], sys.argv[3]
    torch.manual_seed(SEED)
    model, _ = load_checkpoint(ckpt)
    model.eval()
    res = {"ckpt": ckpt, "seed": SEED, "D3_interval": d3(
        model, Battery(BatteryTiming()), torch.Generator().manual_seed(SEED))}
    json.dump(res, open(outp, "w"), indent=1, default=str)


def main():
    if sys.argv[1] == "d3":
        return d3_only()
    if sys.argv[1] == "d6":
        return d6_only()
    if sys.argv[1] == "extra":
        return extra()
    ckpt, outp = sys.argv[1], sys.argv[2]
    torch.manual_seed(SEED)
    model, _ = load_checkpoint(ckpt)
    model.eval()
    bat = Battery(BatteryTiming())
    gen = torch.Generator().manual_seed(SEED)
    res = {"ckpt": ckpt, "seed": SEED}
    res["D1_D2_reversal"] = d1_d2(model, bat, gen)
    print("D1/D2 done", flush=True)
    res["D3_interval"] = d3(model, bat, gen)
    print("D3 done", flush=True)
    res["D4_rt_catch"] = d4(model, bat, gen)
    print("D4 done", flush=True)
    ev = evaluate_battery(model, trials=1024, seed=SEED)
    res["D5_reeval_1024"] = {t: {**{k: v for k, v in ev[t].items()},
                                 "passes": task_passes(t, ev[t])} for t in ALL_TASKS}
    print("D5 done", flush=True)
    json.dump(res, open(outp, "w"), indent=1, default=str)


if __name__ == "__main__":
    main()
