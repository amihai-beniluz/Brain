# brain_sim — functional simulation layer (stage 1)

A rate RNN whose wiring *is* the CNS atlas built by `brain/`. Additive only:
this package reads the connectome and never modifies it, and never regenerates
`cns_complete_atlas.html`.

## Install

```bash
pip install -r requirements-sim.txt
```

## The sub-network (`core.py`)

The full atlas (271 regions / 521 edges) is built in memory with the exact
pipeline order of `brain/__main__.py`, then reduced twice:

1. drop muscles, organs, ventricles, spinal cord, the olfactory system and
   `Thal_VPM`/`Thal_VPL`, keeping cortex, thalamus, basal ganglia, limbic,
   cerebellum and the neuromodulatory nuclei → 174 regions / 338 edges;
2. keep only regions on a directed path from a sensory relay (`LGB`/`MGB`) to
   `M1` → **92 regions / 225 edges** (153 excitatory, 38 inhibitory,
   34 modulatory).

Atlas node ids are preserved verbatim, so a recording drops straight onto the
3-D atlas. Twelve `sign=0` glutamatergic tracts are treated as `+1` **in the
simulation only** — glutamate is excitatory, and leaving them as gain terms
deletes real drive.

## The network (`model.py`)

32 units per region, `alpha=0.3`, noise `0.05`. One 32×32 block per tract,
applied with a single batched `bmm` and scattered with `index_add_` — the dense
2944×2944 matrix is never built.

* `+1`/`-1` tracts: the atlas fixes the sign, training only sets the magnitude.
* `sign=0` tracts: multiplicative gain `1 + tanh(.)` on the target region.
* **Feed-forward inhibition** — each excitatory tract has its mean input across
  the target region's units subtracted.
* **Divisive normalisation** — `q = relu(x)`, `rate = q / (0.5 + mean(q))` over
  the region's own units.

Both normalisers are required, not decorative: without them this connectome's
positive feedback saturates every unit within a few steps and the stimulus is
gone. Vision enters only at `LGB`, hearing only at `MGB`, the readout comes only
from `M1`. `model.lesion("PFC_L", ...)` silences regions.

## The tasks (`tasks.py`)

Eight items, one timeline: `item (6) | delay (6–16) | probe (6) | response (14,
first 7 unscored)`. Hearing carries the task cue and the "go"; the network must
output `SILENT` until "go".

| task | stimulus | answer |
|---|---|---|
| `now` | item visible for the whole trial | its identity (8-way) |
| `recall` | item shown, then removed | its identity after the delay (8-way) |
| `match` | second item in the probe window | same / different |

## Commands (`run.py`)

```bash
python -m brain_sim.run train  --seed 0            # Adam 3e-3, OneCycleLR, 1000 steps
python -m brain_sim.run eval   --ckpt brain_sim/_runs/seed0.pt
python -m brain_sim.run lesion --ckpt brain_sim/_runs/seed0.pt
python -m brain_sim.run record --ckpt brain_sim/_runs/seed0.pt --task recall
```

`record` writes one trial as JSON — region ids, mean rate per region per step,
signed flow per edge per step, and the phase boundaries. No viewer yet.

## Tests

```bash
python -m pytest tests brain_sim/tests -q
```
