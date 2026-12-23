"""
Stage 4, exploratory homeostatic trunk: no-training follow-ups (reviewer, 2026-12-23).
  1. per-unit readout for GPi, SNr, Thal_VA, Thal_MD, striatum: r0, current rate (r0
     measure), h, silent now; chain response averaged over currently active units only
  2. per-unit set-point error with the r0 measure on the 4k/8k/12k/final states
  3. trunk.final with h set to 0: rates, checks, battery
Reads states only; trains nothing.
    python -m brain_sim.scripts.stage4_homeo_units --dir RUNDIR --out JSON
"""
import argparse, json, os
import torch
from brain_sim import stage4 as S
from brain_sim.battery import Battery, BatteryTiming
from brain_sim.scripts import stage4_tonic_levels as L

BASES = ["GPi", "SNr", "Thal_VA", "Thal_MD", "Caudate", "Putamen", "Nuc_Accumbens"]


@torch.no_grad()
def main():
    p = argparse.ArgumentParser(); p.add_argument("--dir", required=True); p.add_argument("--out", required=True)
    a = p.parse_args()
    R = {}
    m, _, meta, st = S.load(os.path.join(a.dir, "trunk.final.pt")); m.eval(); sim = m.sim
    r0 = st["homeo_r0"]; mask = r0 >= S.HOMEO_MIN_RATE
    b = S.pad_battery(Battery(BatteryTiming()).sample(128, generator=torch.Generator().manual_seed(5)))
    base = L.run(m, b)
    rate = base.mean((0, 1))
    stri = [r for x in S.STRIATUM for r in L.regions_of(sim, x)]
    dchain = (L.run(m, b, {r: 0.5 for r in stri}, 20, 40) - base)[:, 25:40].mean((0, 1))  # region x unit
    units = {}
    for bb in BASES:
        for r in L.regions_of(sim, bb):
            i = sim.idx(r); act = rate[i] >= 0.01; sp = mask[i]
            units[r] = {"n_setpoint": int(sp.sum()), "silent_now_with_setpoint": int((sp & ~act).sum()),
                        "mean_r0": float(r0[i].mean()), "mean_rate": float(rate[i].mean()),
                        "mean_abs_err_setpoint_units": float((r0[i] - rate[i])[sp].abs().mean()) if sp.any() else None,
                        "h_mean": float(m.homeo[i].mean()), "h_absmax": float(m.homeo[i].abs().max()),
                        "chain_all_units": float(dchain[i].mean()),
                        "chain_active_units": float(dchain[i][act].mean()) if act.any() else None}
    R["units_final"] = units
    err = {}
    for tag in ("step4000", "step8000", "step12000", "final"):
        mm, _, _, _ = S.load(os.path.join(a.dir, f"trunk.{tag}.pt")); mm.eval()
        cur = S.homeo_setpoint(mm)
        e = (r0 - cur)[mask]
        err[tag] = {"mean_abs_err": float(e.abs().mean()), "mean_signed_err": float(e.mean()),
                    "frac_setpoint_units_silent": float((cur[mask] < 0.01).float().mean()),
                    "homeo_mean_abs": float(mm.homeo.abs().mean())}
        print("err", tag, err[tag], flush=True)
    R["setpoint_error_r0_measure"] = err
    c1 = S.network_checks(m); torch.manual_seed(0)
    bat1 = S.summarize(S.evaluate_battery(S.PaddedModel(m), trials=256))["mean_all"]
    m.homeo.zero_()
    c0 = S.network_checks(m); torch.manual_seed(0)
    bat0 = S.summarize(S.evaluate_battery(S.PaddedModel(m), trials=256))["mean_all"]
    keep = lambda c: {k: c[k] for k in ("a", "b", "c", "silent_needed", "rates", "striatum_rest",
                                         "striatum_response_plus05", "chain")}
    R["with_h"] = dict(keep(c1), battery=bat1); R["h_zero"] = dict(keep(c0), battery=bat0)
    print("battery with h", bat1, "h=0", bat0, "checks h=0", c0["a"], c0["b"], c0["c"], c0["silent_needed"])
    json.dump(R, open(a.out, "w"), indent=1, default=float)
    print("wrote", a.out)


if __name__ == "__main__":
    main()
