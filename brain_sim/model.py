"""
Rate RNN over the atlas connectome.

Each atlas region is a population of ``units`` rate neurons; each atlas tract is
one ``units x units`` weight block. The dense ``N*units x N*units`` matrix is
never materialised — all tracts are applied in a single batched ``bmm`` and
scattered onto their targets with ``index_add_``, so the cost tracks the number
of edges (225) rather than the number of region pairs (92**2).

Two mechanisms are load-bearing rather than cosmetic. Without them the positive
feedback in a connectome this recurrent drives every unit to the same large
value within a handful of steps and the stimulus is gone:

* **feed-forward inhibition** — every excitatory tract has its mean input across
  the target region's units subtracted, so a tract transmits its *pattern* and
  not its overall magnitude.
* **divisive normalisation** — a region's output is scaled down by its own mean
  activity, which caps total drive while preserving relative differences.

Sign semantics follow the atlas: ``+1`` tracts can only excite and ``-1`` tracts
can only inhibit (the learnable parameter supplies a magnitude, the atlas
supplies the sign), while ``sign == 0`` tracts are neuromodulatory and act as a
multiplicative gain ``1 + tanh(.)`` on the target region rather than as drive.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Sequence

import torch
import torch.nn as nn

from .core import (AUDITORY_INPUT_REGIONS, READOUT_REGIONS,
                   VISUAL_INPUT_REGIONS, SimGraph)
from .tasks import N_AUDITORY, N_CLASSES, N_VISUAL


@dataclass
class Recording:
    """Per-step traces of one trial, in atlas coordinates."""
    regions: List[str]
    edges: List[str]
    rates: List[List[float]] = field(default_factory=list)   # [step][region]
    flows: List[List[float]] = field(default_factory=list)   # [step][edge]

    def append(self, rate_row: torch.Tensor, flow_row: torch.Tensor) -> None:
        self.rates.append([round(v, 6) for v in rate_row.tolist()])
        self.flows.append([round(v, 6) for v in flow_row.tolist()])


# Duration of one model step, in ms (Stage 2, user decision 2026-12-21).
# Biological convention: the unit time constant is read as tau = 100 ms, the
# slow synaptic (NMDA) time constant (Wang 2002, Neuron 36:955; Yang et al.
# 2019, Nat. Neurosci. 22:297), so dt = alpha * tau = 0.3 * 100 = 30 ms.
# Metadata only: it does not enter the dynamics.
DT_MS = 30.0


class BrainRNN(nn.Module):
    """A connectome-constrained rate network."""

    def __init__(
        self,
        sim: SimGraph,
        units: int = 32,
        alpha: float = 0.3,
        noise: float = 0.05,
        n_classes: int = N_CLASSES,
        seed: Optional[int] = None,
        adaptation: bool = False,
        adapt_beta: float = 0.1,
        n_visual: int = N_VISUAL,
        n_auditory: int = N_AUDITORY,
        tonic: Optional[Dict[str, float]] = None,
    ):
        super().__init__()
        self.sim = sim
        self.units = units
        self.alpha = alpha
        self.noise = noise
        self.adaptation = bool(adaptation)
        self.adapt_beta = adapt_beta
        self.n_regions = sim.n_regions
        self.n_edges = sim.n_edges
        self.n_visual = n_visual
        self.n_auditory = n_auditory

        gen = None
        if seed is not None:
            gen = torch.Generator().manual_seed(seed)

        def randn(*shape: int) -> torch.Tensor:
            return torch.randn(*shape, generator=gen)

        # ── edge topology (buffers: structure, never learned) ────────────────
        src = torch.tensor([sim.idx(e.src) for e in sim.edges], dtype=torch.long)
        dst = torch.tensor([sim.idx(e.dst) for e in sim.edges], dtype=torch.long)
        sign = torch.tensor([float(e.sign) for e in sim.edges])
        self.register_buffer("edge_src", src)
        self.register_buffer("edge_dst", dst)
        self.register_buffer("edge_sign", sign)
        # (E, 1, 1) views so the masks broadcast over a (E, B, U) drive tensor.
        self.register_buffer("is_excitatory", (sign > 0).view(-1, 1, 1))
        self.register_buffer("is_modulatory", (sign == 0).view(-1, 1, 1))
        self.register_buffer("is_drive", (sign != 0).view(-1, 1, 1))
        self.register_buffer("signed_sign", sign.view(-1, 1, 1))

        # ── within-region recurrence: 0.8*I + 0.3*randn/sqrt(units) ──────────
        eye = torch.eye(units).expand(self.n_regions, units, units)
        self.W_rec = nn.Parameter(
            0.8 * eye.clone() + 0.3 * randn(self.n_regions, units, units) / units ** 0.5
        )

        # ── tracts: |randn| / sqrt(units * (in_degree + 1)) ──────────────────
        in_deg = torch.tensor([float(sim.in_degree(e.dst)) for e in sim.edges])
        scale = (units * (in_deg + 1.0)).sqrt().view(-1, 1, 1)
        self.W_tract = nn.Parameter(randn(self.n_edges, units, units).abs() / scale)

        self.bias = nn.Parameter(torch.zeros(self.n_regions, units))

        # Fixed tonic drive (Stage 4, user decision 2026-12-22): a constant input
        # current to named regions, never learned. Type 1: dopamine neurons fire
        # tonically and pause on reward omission (Schultz 1997, Science 275:1593),
        # so a reward error can move their rate both ways. Not persistent in the
        # state dict, so older checkpoints load unchanged; save_checkpoint stores
        # the levels under "tonic" and load_checkpoint restores them.
        self.tonic_levels = dict(tonic or {})
        t = torch.zeros(self.n_regions, units)
        for r, level in self.tonic_levels.items():
            t[sim.idx(r)] = float(level)
        self.register_buffer("tonic", t, persistent=False)
        # Per-step extra input current (B, N, U) or None; used to deliver the
        # reward error to VTA/SNc. Set by the caller, cleared after use.
        self.step_input: Optional[torch.Tensor] = None
        # Slow homeostatic excitability offset per unit (Stage 4, user decision
        # 2026-12-23; exploratory). A fixed buffer during each forward pass, never
        # differentiated; updated between optimizer steps by ``homeostasis_update``.
        # Zero = off (identical to the model without it). Not persistent in the
        # state dict, so older checkpoints load unchanged; stage4 saves it.
        self.register_buffer("homeo", torch.zeros(self.n_regions, units), persistent=False)
        # When not None, a [sum (N, U), count] accumulator of detached rates.
        self.rate_track: Optional[list] = None
        # Per-session plastic weight change on selected tracts (Stage 4 rule):
        # ``plastic_edges`` (K,) edge indices and ``plastic_dW`` (B, K, U, U),
        # added to those tracts' effective weights. None = off. Set by the caller;
        # treated as a constant (never differentiated).
        self.plastic_edges: Optional[torch.Tensor] = None
        self.plastic_dW: Optional[torch.Tensor] = None

        # Activity-dependent adaptation: a slow trace of each unit's own recent
        # output is subtracted from its drive, so a unit that has been firing
        # hard responds less to the same input. One learnable gain per region
        # (stored as a raw value and passed through softplus, so the feedback
        # can only ever be negative — adaptation, never runaway excitation).
        self.adapt_gain_raw = nn.Parameter(torch.full((self.n_regions, 1), -1.0))

        # ── sensory inputs: vision only to LGB, hearing only to MGB ──────────
        self.visual_regions = [r for r in VISUAL_INPUT_REGIONS if r in sim.index]
        self.auditory_regions = [r for r in AUDITORY_INPUT_REGIONS if r in sim.index]
        self.readout_regions = [r for r in READOUT_REGIONS if r in sim.index]
        self.register_buffer("visual_idx", torch.tensor(
            sim.indices(self.visual_regions), dtype=torch.long))
        self.register_buffer("auditory_idx", torch.tensor(
            sim.indices(self.auditory_regions), dtype=torch.long))
        self.register_buffer("readout_idx", torch.tensor(
            sim.indices(self.readout_regions), dtype=torch.long))
        self.W_visual = nn.Parameter(randn(len(self.visual_regions), n_visual, units))
        self.W_auditory = nn.Parameter(
            randn(len(self.auditory_regions), n_auditory, units))

        # ── readout: only from M1 ────────────────────────────────────────────
        self.readout = nn.Linear(len(self.readout_regions) * units, n_classes)

        # ── lesions: 1 = intact, 0 = silenced ────────────────────────────────
        self.register_buffer("lesion_mask", torch.ones(self.n_regions, 1))
        self._lesioned: List[str] = []

    # ── lesions ──────────────────────────────────────────────────────────────
    def lesion(self, *regions: str) -> List[str]:
        """
        Silence the named regions: their output rate is forced to zero, so they
        neither drive nor modulate anything downstream. Replaces any previous
        lesion; call with no arguments to restore the network.
        """
        flat: List[str] = []
        for r in regions:
            flat.extend([r] if isinstance(r, str) else list(r))
        unknown = [r for r in flat if r not in self.sim.index]
        if unknown:
            raise KeyError(f"not atlas regions: {unknown}")
        mask = torch.ones(self.n_regions, 1, device=self.lesion_mask.device)
        for r in flat:
            mask[self.sim.idx(r)] = 0.0
        self.lesion_mask.copy_(mask)
        self._lesioned = list(flat)
        return self._lesioned

    def heal(self) -> None:
        self.lesion()

    @property
    def lesioned(self) -> List[str]:
        return list(self._lesioned)

    # ── dynamics ─────────────────────────────────────────────────────────────
    def rate(self, x: torch.Tensor) -> torch.Tensor:
        """
        Divisive normalisation: ``q = relu(x)``, then each region's output is
        divided by ``0.5 + mean(q)`` taken over that region's own units.
        """
        q = torch.relu(x)
        r = q / (0.5 + q.mean(dim=-1, keepdim=True))
        return r * self.lesion_mask

    def effective_tract_weights(self) -> torch.Tensor:
        """
        ``(E, units, units)``. Excitatory and inhibitory tracts get the atlas
        sign times the learned magnitude, so training can change *how strongly*
        a tract acts but never *which way*. Modulatory tracts are free-signed:
        a neuromodulator may suppress as well as facilitate its target, and the
        ``1 + tanh(.)`` gain spans both.
        """
        magnitude = self.W_tract.abs()
        return torch.where(self.is_modulatory, self.W_tract,
                           self.signed_sign * magnitude)

    def adapt_gain(self) -> torch.Tensor:
        """Per-region adaptation strength, constrained to be non-negative."""
        return torch.nn.functional.softplus(self.adapt_gain_raw)

    def step(self, x: torch.Tensor, visual_t: torch.Tensor,
             auditory_t: torch.Tensor, record: Optional[Recording] = None,
             a: Optional[torch.Tensor] = None):
        """
        Advance the state one step. ``x`` is ``(B, N, units)``.

        Returns ``x_next`` when adaptation is off, and ``(x_next, a_next)`` when
        it is on, where ``a`` is the slow trace of recent activity.
        """
        B = x.shape[0]
        r = self.rate(x)

        # ── within-region recurrence: (N, B, U) @ (N, U, U)^T ────────────────
        rec = torch.bmm(r.transpose(0, 1), self.W_rec.transpose(1, 2)).transpose(0, 1)

        # ── all tracts in one batched matmul ─────────────────────────────────
        # src_r is (E, B, U): the source region's rate, gathered per edge.
        src_r = r.transpose(0, 1).index_select(0, self.edge_src)
        W = self.effective_tract_weights()
        raw_in = torch.bmm(src_r, W.transpose(1, 2))          # (E, B, U)
        if self.plastic_dW is not None:
            k = self.plastic_edges
            extra = torch.einsum("kbj,bkij->kbi", src_r.index_select(0, k), self.plastic_dW)
            raw_in = raw_in.index_add(0, k, extra)

        # ── feed-forward inhibition on excitatory tracts only ────────────────
        # Inhibitory tracts already carry a negative sign in W; modulatory ones
        # are handled as a gain below, so neither is centred.
        centred = raw_in - raw_in.mean(dim=-1, keepdim=True)
        drive = torch.where(self.is_excitatory, centred, raw_in)

        # ── scatter onto targets: additive drive vs. multiplicative gain ─────
        tract_in = x.new_zeros(B, self.n_regions, self.units)
        tract_in.index_add_(1, self.edge_dst,
                            (drive * self.is_drive).transpose(0, 1))
        mod_pre = x.new_zeros(B, self.n_regions, self.units)
        mod_pre.index_add_(1, self.edge_dst,
                           (raw_in * self.is_modulatory).transpose(0, 1))
        gain = 1.0 + torch.tanh(mod_pre)

        # ── sensory drive ────────────────────────────────────────────────────
        ext = x.new_zeros(B, self.n_regions, self.units)
        if self.visual_idx.numel():
            ext.index_add_(1, self.visual_idx,
                           torch.einsum("bc,icu->biu", visual_t, self.W_visual))
        if self.auditory_idx.numel():
            ext.index_add_(1, self.auditory_idx,
                           torch.einsum("bc,icu->biu", auditory_t, self.W_auditory))

        total = gain * (rec + tract_in + ext) + self.bias + self.tonic + self.homeo
        if self.step_input is not None:
            total = total + self.step_input
        if self.adaptation:
            if a is None:
                a = torch.zeros_like(x)
            total = total - self.adapt_gain() * a
        x_next = (1.0 - self.alpha) * x + self.alpha * total
        if self.noise:
            x_next = x_next + self.noise * torch.randn_like(x_next)
        if self.rate_track is not None:
            self.rate_track[0] += self.rate(x_next).detach().mean(0)
            self.rate_track[1] += 1

        if record is not None:
            # Signed flow is measured *before* feed-forward inhibition: FFI
            # forces the post-centring mean of every excitatory tract to zero,
            # which would make every recorded excitatory flow read as 0.0.
            record.append(self.rate(x_next)[0].mean(dim=-1).detach(),
                          raw_in[:, 0, :].mean(dim=-1).detach())
        if self.adaptation:
            a_next = (1.0 - self.adapt_beta) * a + self.adapt_beta * self.rate(x_next)
            return x_next, a_next
        return x_next

    # ── full trial ───────────────────────────────────────────────────────────
    def forward(self, visual: torch.Tensor, auditory: torch.Tensor,
                record: bool = False):
        """
        Run a padded batch of trials.

        ``visual``/``auditory`` are ``(B, T, channels)``. Returns ``(B, T, C)``
        logits, or ``(logits, Recording)`` when ``record`` is set (the recording
        follows batch element 0).
        """
        B, T, _ = visual.shape
        x = visual.new_zeros(B, self.n_regions, self.units)
        a = torch.zeros_like(x) if self.adaptation else None
        rec = Recording(regions=list(self.sim.regions),
                        edges=[e.key for e in self.sim.edges]) if record else None

        logits = []
        for t in range(T):
            out_t = self.step(x, visual[:, t], auditory[:, t], record=rec, a=a)
            x, a = out_t if self.adaptation else (out_t, None)
            r = self.rate(x)
            m1 = r.index_select(1, self.readout_idx).reshape(B, -1)
            logits.append(self.readout(m1))
        out = torch.stack(logits, dim=1)
        return (out, rec) if record else out

    # ── analysis helper ──────────────────────────────────────────────────────
    @torch.no_grad()
    def region_rates(self, visual: torch.Tensor, auditory: torch.Tensor,
                     regions: Sequence[str]) -> Dict[str, torch.Tensor]:
        """
        Per-step unit rates for the named regions: ``{region: (B, T, units)}``.
        Used by the decoding test; keeps every unit rather than the mean, since
        item identity lives in the pattern across units, not in the average.
        """
        idx = torch.tensor(self.sim.indices(list(regions)), dtype=torch.long)
        B, T, _ = visual.shape
        x = visual.new_zeros(B, self.n_regions, self.units)
        a = torch.zeros_like(x) if self.adaptation else None
        traces = []
        for t in range(T):
            out_t = self.step(x, visual[:, t], auditory[:, t], a=a)
            x, a = out_t if self.adaptation else (out_t, None)
            traces.append(self.rate(x).index_select(1, idx))
        stacked = torch.stack(traces, dim=1)                 # (B, T, len(idx), U)
        return {r: stacked[:, :, i, :] for i, r in enumerate(regions)}
