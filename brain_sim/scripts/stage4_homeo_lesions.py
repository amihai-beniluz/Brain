"""
Stage 4, exploratory homeostatic trunk: pre-stated no-training lesions (HANDOFF design,
reviewer reading 6). Battery score with VA+MD, GPi+SNr, and GPi+SNr+VA+MD lesioned.
Run on the homeostatic trunk and, for a matched comparison, on the pilot-stop-1 trunk.
Reads states only; trains nothing; writes one JSON.

    python -m brain_sim.scripts.stage4_homeo_lesions --trunk A.pt [B.pt ...] --out JSON
"""
import argparse
import json

import torch

from brain_sim import stage4 as S
from brain_sim.scripts import stage4_tonic_levels as L

SETS = (("intact", []), ("VA_MD", ["Thal_VA", "Thal_MD"]), ("GPi_SNr", ["GPi", "SNr"]),
        ("GPi_SNr_VA_MD", ["GPi", "SNr", "Thal_VA", "Thal_MD"]))


@torch.no_grad()
def main():
    p = argparse.ArgumentParser()
    p.add_argument("--trunk", nargs="+", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--battery-trials", type=int, default=256)
    a = p.parse_args()
    R = {}
    for path in a.trunk:
        m, _, meta, _ = S.load(path)
        m.eval()
        res = {"homeo_mean_abs": float(m.homeo.abs().mean())}
        for name, bases in SETS:
            lz = [r for b in bases for r in L.regions_of(m.sim, b)]
            m.lesion(*lz)
            torch.manual_seed(0)
            res[name] = S.summarize(S.evaluate_battery(S.PaddedModel(m), trials=a.battery_trials))["mean_all"]
            m.heal()
            print(path, name, res[name], flush=True)
        R[path] = res
    json.dump(R, open(a.out, "w"), indent=1, default=float)
    print("wrote", a.out)


if __name__ == "__main__":
    main()
