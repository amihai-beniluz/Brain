"""
Stage 4, pilot stop 1: no-training diagnostics on the saved seed-7 trunk (user
decision 2026-12-23, items 2 i-v, f, g; reviewer-approved). Reads states only;
changes no saved file and trains nothing.

  i   rebuild untrained seed 7 and compare with the drive-level entry for seed 7
  ii  per-tract weight change (mean |W| after / before) on the loop and thalamic tracts,
      plus bias and adaptation-gain change for the loop regions
  iii input split for Thal_VA/Thal_MD (and GPi/SNr): mean contribution of every source
      (tracts by sign, recurrence, bias, tonic, adaptation), before vs after
  iv  battery score of the trained trunk with the loop or VA/MD lesioned
  v   striatal input-output curve around rest, before vs after
  f   causal restoration on the trained net: GPi/SNr biases, then their input weights,
      then their output weights, set back to initial values one group at a time
  g   intermediate checkpoints: listed if present
  h   (drift vs active suppression) gradient of the battery loss w.r.t. the thalamic and
      GPi/SNr biases, at init and after training

    python -m brain_sim.scripts.stage4_diag_stop1 --trunk PATH --out JSON
"""
import argparse
import copy
import glob
import json
import os

import torch

from brain_sim import stage4 as S
from brain_sim.battery import Battery, BatteryTiming
from brain_sim.run import trial_loss
from brain_sim.scripts import stage4_tonic_levels as L

LOOP = ["Caudate", "Putamen", "Nuc_Accumbens", "GPe", "GPi", "SNr", "STN", "Thal_VA", "Thal_MD", "Thal_VL",
        "VTA", "SNc"]
TARGETS = ["Thal_VA_L", "Thal_VA_R", "Thal_MD_L", "Thal_MD_R", "GPi_L", "GPi_R", "SNr_L", "SNr_R"]


def regs(sim, bases):
    return [r for b in bases for r in L.regions_of(sim, b)]


def battery_batch():
    return S.pad_battery(Battery(BatteryTiming()).sample(128, generator=torch.Generator().manual_seed(5)))


@torch.no_grad()
def input_split(model, b, targets):
    """Mean (over trials, steps >= 4, units) of each additive term in the step equation."""
    rates = L.run(model, b)                                    # (B, T, N, U)
    sim = model.sim
    W = model.effective_tract_weights()
    beta = model.adapt_beta
    out = {}
    # adaptation trace rebuilt from the rates (same recursion as the model)
    a = torch.zeros_like(rates[:, 0])
    a_tr = []
    for t in range(rates.shape[1]):
        a_tr.append(a)
        a = (1 - beta) * a + beta * rates[:, t]
    a_tr = torch.stack(a_tr, 1)
    r_prev = torch.cat([torch.zeros_like(rates[:, :1]), rates[:, :-1]], 1)[:, 4:]
    for tgt in targets:
        j = sim.idx(tgt)
        row = {"rate": float(rates[:, 4:, j].mean())}
        terms = {}
        for e, ed in enumerate(sim.edges):
            if ed.dst != tgt:
                continue
            src = r_prev[:, :, sim.idx(ed.src)]                     # (B, T, U)
            raw = float((src @ W[e].T).mean())
            kind = {1: "exc", -1: "inh", 0: "mod"}[int(model.edge_sign[e])]
            terms[f"{ed.src}->{tgt} ({kind})"] = raw
        row["tracts_raw_mean"] = terms
        row["note"] = "excitatory tracts are centred per target (FFI), so their mean contribution is 0 after centring"
        row["recurrence"] = float((r_prev[:, :, j] @ model.W_rec[j].T).mean())
        row["bias"] = float(model.bias[j].mean())
        row["tonic"] = float(model.tonic[j].mean())
        row["adaptation"] = float(-(model.adapt_gain()[j] * a_tr[:, 4:, j]).mean())
        out[tgt] = row
    return out


def tract_change(m0, m1):
    sim = m0.sim
    W0, W1 = m0.effective_tract_weights().abs().mean((1, 2)), m1.effective_tract_weights().abs().mean((1, 2))
    loop = set(regs(sim, LOOP))
    ratios = (W1 / W0).tolist()
    rows = {f"{ed.src}->{ed.dst}": round(ratios[e], 3) for e, ed in enumerate(sim.edges)
            if ed.src in loop or ed.dst in loop}
    med_all = float(torch.tensor(ratios).median())
    bias = {r: [round(float(m0.bias[sim.idx(r)].mean()), 3), round(float(m1.bias[sim.idx(r)].mean()), 3)]
            for r in regs(sim, LOOP)}
    adapt = {r: [round(float(m0.adapt_gain()[sim.idx(r)]), 3), round(float(m1.adapt_gain()[sim.idx(r)]), 3)]
             for r in regs(sim, LOOP)}
    return {"median_ratio_all_tracts": med_all, "loop_tracts_ratio": rows,
            "bias_mean_before_after": bias, "adapt_gain_before_after": adapt}


@torch.no_grad()
def io_curve(model, b):
    sim = model.sim
    stri = regs(sim, S.STRIATUM)
    base = L.run(model, b)
    rows = {}
    for c in (-1.0, -0.5, -0.25, 0.25, 0.5, 1.0):
        d = (L.run(model, b, {r: c for r in stri}, 20, 40) - base)[:, 25:40].mean((0, 1, 3))
        rows[str(c)] = {k: round(float(sum(d[sim.idx(r)] for r in v) / len(v)), 4) for k, v in
                        {"striatum": stri, "GPi": regs(sim, ["GPi"]), "SNr": regs(sim, ["SNr"]),
                         "Thal_VA": regs(sim, ["Thal_VA"]), "Thal_MD": regs(sim, ["Thal_MD"])}.items()}
    return rows


def short_check(model):
    c = S.network_checks(model)
    return {"a": c["a"], "b": c["b"], "c": c["c"], "silent_needed": c["silent_needed"],
            "rates": {r: c["rates"][r] for r in ("Thal_VA_L", "Thal_VA_R", "Thal_MD_L", "Thal_MD_R",
                                                 "GPi_L", "GPi_R", "SNr_L", "SNr_R")},
            "striatum_response_plus05": c["striatum_response_plus05"],
            "chain_plus05": {r: round(v, 4) for r, v in c["chain"][0.5].items()
                             if r.startswith(("GPi", "SNr", "Thal"))},
            "VTA_plus05": c["dopamine"]["0.5"]["VTA"]}


def restore(m1, m0, group):
    m = copy.deepcopy(m1)
    sim = m.sim
    gs = [sim.idx(r) for r in regs(sim, ["GPi", "SNr"])]
    names = set(regs(sim, ["GPi", "SNr"]))
    with torch.no_grad():
        if group == "bias":
            for i in gs:
                m.bias[i] = m0.bias[i]
        elif group == "inputs":
            for e, ed in enumerate(sim.edges):
                if ed.dst in names:
                    m.W_tract[e] = m0.W_tract[e]
        elif group == "outputs":
            for e, ed in enumerate(sim.edges):
                if ed.src in names:
                    m.W_tract[e] = m0.W_tract[e]
        elif group == "recurrence+adapt":
            for i in gs:
                m.W_rec[i] = m0.W_rec[i]
                m.adapt_gain_raw[i] = m0.adapt_gain_raw[i]
    return m


def bias_grad(model, n_batches=4):
    sim = model.sim
    model.zero_grad(set_to_none=True)
    model.train()
    bat = Battery(BatteryTiming())
    bat.shaping = 1.0
    g = torch.Generator().manual_seed(11)
    for _ in range(n_batches):
        b = S.pad_battery(bat.sample(64, generator=g))
        (trial_loss(model(b.visual, b.auditory), b)["loss"] / n_batches).backward()
    out = {r: float(model.bias.grad[sim.idx(r)].mean()) for r in regs(sim, ["Thal_VA", "Thal_MD", "GPi", "SNr",
                                                                            "Thal_VL"])}
    model.zero_grad(set_to_none=True)
    model.eval()
    return out


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--trunk", required=True)
    p.add_argument("--drive-json", required=True, help="drive_levels_v2_final.txt")
    p.add_argument("--out", required=True)
    p.add_argument("--battery-trials", type=int, default=256)
    a = p.parse_args()
    m1, _, meta, st = S.load(a.trunk)
    _, m0, _ = S.build(meta["seed"], meta["wiring"], meta["levels"])
    m0.eval(); m1.eval()
    b = battery_batch()
    R = {"seed": meta["seed"], "trunk": a.trunk}

    # i
    c0 = S.network_checks(m0)
    ref = None
    for line in open(a.drive_json):
        if line.startswith("JSON"):
            ref = json.loads(line[4:])["A"]["checks"][str(meta["seed"])]
    diff = max(abs(c0["rates"][r][0] - ref["rates"][r][0]) for r in ref["rates"])
    R["i_rebuild"] = {"max_rate_diff_vs_drive_entry": diff, "a": c0["a"], "b": c0["b"], "c": c0["c"]}
    print("i", R["i_rebuild"], flush=True)
    # ii
    R["ii_tracts"] = tract_change(m0, m1)
    print("ii done", flush=True)
    # iii
    R["iii_input_split"] = {"before": input_split(m0, b, TARGETS), "after": input_split(m1, b, TARGETS)}
    print("iii done", flush=True)
    # v
    R["v_io_curve"] = {"before": io_curve(m0, b), "after": io_curve(m1, b)}
    print("v done", flush=True)
    # f
    R["f_restore"] = {"trained": short_check(m1)}
    for grp in ("bias", "inputs", "outputs", "recurrence+adapt"):
        R["f_restore"][grp] = short_check(restore(m1, m0, grp))
        print("f", grp, R["f_restore"][grp]["rates"], flush=True)
    # h
    R["h_bias_grad"] = {"before": bias_grad(m0), "after": bias_grad(m1),
                        "note": "d loss / d bias; positive = gradient descent lowers that region's drive"}
    print("h", R["h_bias_grad"], flush=True)
    # g
    d = os.path.dirname(a.trunk)
    R["g_checkpoints"] = sorted(os.path.basename(f) for f in glob.glob(os.path.join(d, "trunk*.pt")))
    # iv
    sim = m1.sim
    iv = {}
    for name, lz in (("intact", []), ("lesion_VA_MD", regs(sim, ["Thal_VA", "Thal_MD"])),
                     ("lesion_GPi_SNr", regs(sim, ["GPi", "SNr"])),
                     ("lesion_BG_loop", regs(sim, ["Caudate", "Putamen", "Nuc_Accumbens", "GPe", "GPi", "SNr",
                                                   "STN", "Thal_VA", "Thal_MD"]))):
        m1.lesion(*lz)
        torch.manual_seed(0)
        iv[name] = S.summarize(S.evaluate_battery(S.PaddedModel(m1), trials=a.battery_trials))["mean_all"]
        m1.heal()
        print("iv", name, iv[name], flush=True)
    R["iv_battery_lesions"] = iv
    json.dump(R, open(a.out, "w"), indent=1, default=float)
    print("wrote", a.out)


if __name__ == "__main__":
    main()
