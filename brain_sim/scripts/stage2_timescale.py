"""
Stage 2 anchor 2 (no training, descriptive): intrinsic timescales of the saved
Stage 1 reserve networks, measured as in Murray et al. 2014 (Nat. Neurosci.
17:1661) and compared with their 50-350 ms range. Pre-registered in HANDOFF
("Stage 2 — pre-registration", revised after review).

Probe: an RT Go catch trial (fixation and rule channel on all trial, no
stimulus, input noise 0.1, model noise 0.05 as in evaluation).

    python brain_sim/scripts/stage2_timescale.py run <out.json>
    python brain_sim/scripts/stage2_timescale.py summary <in.json> <append-to.md>

Fit: R(k) = A[exp(-k/tau) + B] by least squares from the lag of maximum
decrease. scipy is not installed, so tau is found on a fine log grid with
(A, A*B) solved in closed form at each tau (exact least squares up to the grid
step; Murray used Levenberg-Marquardt).
"""
import json
import math
import os
import sys

import torch

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

CKPTS = {"atlas": "brain_sim/_runs/stage1/reserve/atlas_s0.pt",
         "pathmatched": "brain_sim/_runs/stage1/reserve/pm_s0.pt"}
TRIALS = 512
SEED = 4242
DISCARD = 20
T_PRIMARY = 48
T_STATIONARITY = 80
MAPPED = ("PFC", "OFC", "Cingulate", "Parietal_Assoc", "S1")   # Murray: LPFC, OFC, ACC, LIP, S1
REFERENCE = ("V1",)
MURRAY_MS = (50.0, 350.0)
TAU_OK = (1.0, None)          # upper bound = analysed window / 3, set per fit
CAP = 10
SILENT = 8
TAU_GRID = torch.logspace(math.log10(0.2), math.log10(200.0), 6000, dtype=torch.float64)


def probe(model, T, rule, seed):
    from brain_sim.battery import CH_FIX, CH_RULE, N_AUDITORY, N_VISUAL, TASK_INDEX, BatteryTiming
    g = torch.Generator().manual_seed(seed)
    s = BatteryTiming().input_noise
    vis = s * torch.randn(TRIALS, T, N_VISUAL, generator=g)
    aud = s * torch.randn(TRIALS, T, N_AUDITORY, generator=g)
    aud[:, :, CH_FIX] += 1.0
    aud[:, :, CH_RULE + TASK_INDEX[rule]] += 1.0
    torch.manual_seed(seed)                       # model noise draws
    B = TRIALS
    x = vis.new_zeros(B, model.n_regions, model.units)
    a = torch.zeros_like(x) if model.adaptation else None
    rates, cls = [], []
    with torch.no_grad():
        for t in range(T):
            out = model.step(x, vis[:, t], aud[:, t], a=a)
            x, a = out if model.adaptation else (out, None)
            r = model.rate(x)
            rates.append(r.clone())
            m1 = r.index_select(1, model.readout_idx).reshape(B, -1)
            cls.append(model.readout(m1).argmax(-1))
    return torch.stack(rates, 1), torch.stack(cls, 1)   # (B,T,N,U), (B,T)


def autocorr(X):
    """X (B, T, U): mean across-trial Pearson R at each lag k >= 1, dead count."""
    X = X.double()
    Xc = X - X.mean(0, keepdim=True)
    var = (Xc ** 2).sum(0)                                # (T, U)
    alive = var > 1e-12
    Z = Xc / var.clamp_min(1e-30).sqrt()
    C = torch.einsum("btu,bsu->tsu", Z, Z)                # (T, T, U) correlation
    T = X.shape[1]
    R = []
    for k in range(1, T):
        i = torch.arange(0, T - k)
        ok = alive[i] & alive[i + k]                       # (T-k, U)
        vals = C[i, i + k][ok]
        R.append(float(vals.mean()) if vals.numel() else float("nan"))
    dead = int((~alive).any(0).sum())
    return R, dead, int(alive.shape[1])


def fit(R, cap=None):
    k = torch.arange(1, len(R) + 1, dtype=torch.float64)
    y = torch.tensor(R, dtype=torch.float64)
    if cap:
        k, y = k[:cap], y[:cap]
    if torch.isnan(y).any() or len(y) < 4:
        return None
    d = y[:-1] - y[1:]
    start = int(torch.argmax(d))                           # lag index with max decrease
    k, y = k[start:], y[start:]
    if len(y) < 3:
        return None
    best = None
    for tau in TAU_GRID:
        e = torch.exp(-k / tau)
        M = torch.stack([e, torch.ones_like(e)], 1)
        sol = torch.linalg.lstsq(M, y.unsqueeze(1)).solution.squeeze(1)
        sse = float(((M @ sol - y) ** 2).sum())
        if best is None or sse < best[0]:
            best = (sse, float(tau), float(sol[0]), float(sol[1]))
    sse, tau, A, AB = best
    return {"tau": tau, "A": A, "B": AB / A if A else float("nan"),
            "start_lag": int(k[0]), "n_lags": len(y), "sse": sse}


def groups(model):
    names = list(model.sim.regions)
    out = {}
    for n in names:
        base = n[:-2] if n.endswith(("_L", "_R")) else n
        out.setdefault(base, []).append(n)
    return out


def analyse(rates, model, lo, hi):
    idx = {n: i for i, n in enumerate(model.sim.regions)}
    res = {}
    win = hi - lo
    for base, members in groups(model).items():
        X = torch.cat([rates[:, lo:hi, idx[m], :] for m in members], dim=-1)
        R, dead, n_units = autocorr(X)
        row = {"members": members, "units": n_units, "dead_units": dead, "R": R,
               "fit": fit(R), "fit_cap10": fit(R, CAP),
               "mean_var": float(rates[:, lo:hi, [idx[m] for m in members], :].double().var(0).mean())}
        if len(members) == 2:
            for m in members:
                Rm, _, _ = autocorr(rates[:, lo:hi, idx[m], :])
                row["fit_" + m[-1]] = fit(Rm)
        row["window"] = win
        res[base] = row
    return res


def accepted(f, win):
    return f is not None and TAU_OK[0] <= f["tau"] <= win / 3


def run(out):
    from brain_sim.run import load_checkpoint
    data = {"seed": SEED, "trials": TRIALS, "discard": DISCARD, "conditions": {}}
    for arm, ck in CKPTS.items():
        model, _ = load_checkpoint(ck)
        model.heal()
        for name, T, rule, spans in (("primary_rt_go_T48", T_PRIMARY, "rt_go", [(DISCARD, T_PRIMARY)]),
                                     ("secondary_rt_anti_T48", T_PRIMARY, "rt_anti", [(DISCARD, T_PRIMARY)]),
                                     ("stationarity_rt_go_T80", T_STATIONARITY, "rt_go",
                                      [(DISCARD, 48), (48, T_STATIONARITY)])):
            rates, cls = probe(model, T, rule, SEED)
            nonsilent = float((cls[:, DISCARD:] != SILENT).double().mean())
            cond = {"ckpt": ck, "T": T, "rule": rule, "m1_nonsilent_frac": nonsilent,
                    "spans": {f"{lo}-{hi}": analyse(rates, model, lo, hi) for lo, hi in spans}}
            if name.startswith("stationarity"):
                idx = {n: i for i, n in enumerate(model.sim.regions)}
                cond["var_per_step"] = {
                    b: [float(rates[:, t, [idx[m] for m in mem], :].double().var(0).mean())
                        for t in range(T)] for b, mem in groups(model).items()}
            data["conditions"][f"{arm}/{name}"] = cond
            print(f"[stage2] {arm} {name}: M1 non-silent {nonsilent:.1%}", flush=True)
    json.dump(data, open(out, "w"))


def summary(fin, md):
    d = json.load(open(fin))
    C = d["conditions"]
    L = ["", "## Stage 2 — anchor 2 result: intrinsic timescales of the saved networks "
         "(automated; not yet reviewed)", "",
         f"Descriptive (n = 1 per arm, no training). Probe: RT Go catch trial, {d['trials']} trials, "
         f"seed {d['seed']}, first {d['discard']} steps discarded. τ in steps; accepted in "
         f"[1, window/3]. Fit from the lag of maximum decrease (grid least squares).", ""]

    def tau_cell(f, win):
        if f is None:
            return "no fit"
        t = f"{f['tau']:.2f}"
        return t if accepted(f, win) else t + " (unreliable)"

    for key in ("atlas/primary_rt_go_T48", "pathmatched/primary_rt_go_T48",
                "atlas/secondary_rt_anti_T48", "pathmatched/secondary_rt_anti_T48"):
        c = C[key]
        res = c["spans"][f"{d['discard']}-{c['T']}"]
        L += [f"**{key}** (M1 non-silent on {c['m1_nonsilent_frac']:.1%} of analysed steps"
              + ("; > 5 %: not a fixation state, flagged" if c["m1_nonsilent_frac"] > 0.05 else "") + ")", "",
              "| region | τ full | τ lags ≤ 10 | τ L | τ R | start lag | R(1) | dead units |",
              "|---|---|---|---|---|---|---|---|"]
        for b in MAPPED + REFERENCE:
            r = res.get(b)
            if r is None:
                L.append(f"| {b} | not in model | | | | | | |")
                continue
            w = r["window"]
            f = r["fit"]
            L.append(f"| {b} | {tau_cell(f, w)} | {tau_cell(r['fit_cap10'], w)} | "
                     f"{tau_cell(r.get('fit_L'), w)} | {tau_cell(r.get('fit_R'), w)} | "
                     f"{f['start_lag'] if f else '-'} | {r['R'][0]:.3f} | {r['dead_units']}/{r['units']} |")
        L.append("")
    # band (atlas only)
    c = C["atlas/primary_rt_go_T48"]
    res = c["spans"][f"{d['discard']}-{c['T']}"]
    taus = {b: res[b]["fit"]["tau"] for b in MAPPED
            if b in res and accepted(res[b]["fit"], res[b]["window"])}
    if taus:
        lo, hi = MURRAY_MS[0] / min(taus.values()), MURRAY_MS[1] / max(taus.values())
        band = (f"dt_lo = 50 / {min(taus.values()):.2f} = {lo:.1f} ms, dt_hi = 350 / "
                f"{max(taus.values()):.2f} = {hi:.1f} ms → "
                + (f"band [{lo:.1f}, {hi:.1f}] ms" if lo <= hi
                   else "empty: no single dt maps the model's range onto Murray's"))
    else:
        band = "no accepted estimate in the mapped regions: no anchor-2 band"
    L += [f"**Anchor-2 band (atlas, primary):** {band}. Regions used: "
          + (", ".join(f"{b} {t:.2f}" for b, t in taus.items()) or "none") + ".", ""]
    # ordering, all regions with accepted fits
    for arm in ("atlas", "pathmatched"):
        c = C[f"{arm}/primary_rt_go_T48"]
        res = c["spans"][f"{d['discard']}-{c['T']}"]
        ok = sorted(((r["fit"]["tau"], b) for b, r in res.items() if accepted(r["fit"], r["window"])))
        L.append(f"*{arm}, all regions with an accepted τ, shortest to longest:* "
                 + ", ".join(f"{b} {t:.2f}" for t, b in ok) + ".")
        L.append("")
    # stationarity
    L += ["**Stationarity (T = 80, rt_go; information only).**", "",
          "| region | τ steps 20-48 | τ steps 48-80 | mean var 20-48 | mean var 48-80 |", "|---|---|---|---|---|"]
    for arm in ("atlas", "pathmatched"):
        c = C[f"{arm}/stationarity_rt_go_T80"]
        a, b2 = c["spans"]["20-48"], c["spans"]["48-80"]
        for b in MAPPED + REFERENCE:
            if b in a:
                L.append(f"| {arm} {b} | {tau_cell(a[b]['fit'], a[b]['window'])} | "
                         f"{tau_cell(b2[b]['fit'], b2[b]['window'])} | {a[b]['mean_var']:.4g} | {b2[b]['mean_var']:.4g} |")
        L.append(f"| {arm} M1 non-silent | {c['m1_nonsilent_frac']:.1%} (steps 20-80) | | | |")
    L.append("")
    open(md, "a").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    if sys.argv[1] == "run":
        run(sys.argv[2])
    else:
        summary(sys.argv[2], sys.argv[3])
