"""
Working-memory task battery.

Eight items. Vision carries the item identity, hearing carries the task cue and
the "go" signal. The network must stay silent until "go" and then report its
answer.

Three tasks share one timeline, so the network cannot read the task off the
trial structure — only off the auditory cue:

    | item (6) | delay (4-30) | probe (6) | response (14, first 7 unscored) |

``now``     the item stays visible for the whole trial, answer = its identity.
            No memory needed; this is the control condition.
``recall``  the item is shown during the item phase only, then disappears.
            After the delay the network must still report its identity.
``match``   a first item is shown, then after the delay a second one appears in
            the probe window; the answer is same / different.

**Catch trials** (15 % of every batch) run the same timeline but the "go" never
arrives, and the correct behaviour is to stay silent for the whole trial. They
are what forces the network to actually *wait for the cue*: with a fixed delay
range and a guaranteed "go", timing the delay is a perfectly good strategy, and
the network learns it — it then starts answering early as soon as the delay runs
past anything it saw in training. A trial that never pays off makes that
strategy expensive.

Answer encoding (a single 9-way head):

    classes 0-7  item identity           (``now`` / ``recall``)
    classes 0-1  different / same        (``match``)
    class  8     SILENT — the required output before "go", and for the whole of
                 a catch trial

Sharing classes 0-1 between ``match`` and item identity keeps one head and one
chance level (1/8 = 12.5 % over the eight answer classes); the auditory cue is
what tells the network which meaning applies.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional, Sequence

import torch

N_ITEMS = 8
N_VISUAL = N_ITEMS                 # one-hot item identity
N_AUDITORY = 4                     # cue_now, cue_recall, cue_match, go
N_CLASSES = N_ITEMS + 1            # 8 answers + SILENT
SILENT = N_ITEMS                   # class id of "say nothing"

TASKS: Sequence[str] = ("now", "recall", "match")
TASK_ID: Dict[str, int] = {t: i for i, t in enumerate(TASKS)}

CUE_CHANNEL: Dict[str, int] = {"now": 0, "recall": 1, "match": 2}
GO_CHANNEL = 3

MATCH_DIFFERENT = 0
MATCH_SAME = 1

CATCH_FRACTION = 0.15


@dataclass(frozen=True)
class TaskTiming:
    """Phase durations in simulation steps."""
    item: int = 6
    delay_min: int = 4
    delay_max: int = 30
    probe: int = 6
    response: int = 14
    response_unscored: int = 7

    @property
    def max_steps(self) -> int:
        return self.item + self.delay_max + self.probe + self.response

    def with_delay(self, lo: int, hi: int) -> "TaskTiming":
        """A copy with a different delay range (used for the long-delay eval)."""
        return TaskTiming(
            item=self.item, delay_min=lo, delay_max=hi, probe=self.probe,
            response=self.response, response_unscored=self.response_unscored,
        )


@dataclass
class TrialBatch:
    """
    A padded batch of trials.

    All tensors are ``(batch, steps, ...)``; trials with a short delay are
    zero-padded at the end and masked out of both loss terms.
    """
    visual: torch.Tensor        # (B, T, N_VISUAL)   float
    auditory: torch.Tensor      # (B, T, N_AUDITORY) float
    target: torch.Tensor        # (B, T)             long  (SILENT before "go")
    pre_mask: torch.Tensor      # (B, T)             bool  — scored before "go"
    post_mask: torch.Tensor     # (B, T)             bool  — scored after "go"
    task: torch.Tensor          # (B,)               long  — index into TASKS
    answer: torch.Tensor        # (B,)               long  — 0..7, SILENT on catch
    item: torch.Tensor          # (B,)               long  — first item shown
    probe_item: torch.Tensor    # (B,)               long  — -1 when unused
    delay: torch.Tensor         # (B,)               long
    is_catch: torch.Tensor      # (B,)               bool  — no "go" ever arrives
    events: List[Dict[str, int]]  # per-trial phase boundaries

    @property
    def batch_size(self) -> int:
        return self.visual.shape[0]

    @property
    def steps(self) -> int:
        return self.visual.shape[1]

    def to(self, device) -> "TrialBatch":
        move = lambda t: t.to(device)  # noqa: E731
        return TrialBatch(
            visual=move(self.visual), auditory=move(self.auditory),
            target=move(self.target), pre_mask=move(self.pre_mask),
            post_mask=move(self.post_mask), task=move(self.task),
            answer=move(self.answer), item=move(self.item),
            probe_item=move(self.probe_item), delay=move(self.delay),
            is_catch=move(self.is_catch), events=self.events,
        )


class TaskBattery:
    """Samples trials for one or more of the three tasks."""

    def __init__(self, timing: Optional[TaskTiming] = None,
                 n_items: int = N_ITEMS,
                 catch_fraction: float = CATCH_FRACTION):
        self.timing = timing or TaskTiming()
        self.n_items = n_items
        self.catch_fraction = catch_fraction

    # ── trial construction ───────────────────────────────────────────────────
    def sample(self, batch_size: int, tasks: Optional[Sequence[str]] = None,
               generator: Optional[torch.Generator] = None,
               catch_fraction: Optional[float] = None) -> TrialBatch:
        """
        Draw ``batch_size`` trials, cycling through ``tasks`` so each batch is
        balanced (a random draw would leave a 64-trial batch lopsided). Catch
        trials are spread deterministically across the batch for the same
        reason, and are orthogonal to the task: any task can be a catch trial.
        """
        tasks = list(tasks) if tasks else list(TASKS)
        catch_fraction = (self.catch_fraction if catch_fraction is None
                          else catch_fraction)
        t_max = self.timing.max_steps
        B = batch_size

        visual = torch.zeros(B, t_max, N_VISUAL)
        auditory = torch.zeros(B, t_max, N_AUDITORY)
        target = torch.full((B, t_max), SILENT, dtype=torch.long)
        pre_mask = torch.zeros(B, t_max, dtype=torch.bool)
        post_mask = torch.zeros(B, t_max, dtype=torch.bool)
        task_ids = torch.zeros(B, dtype=torch.long)
        answers = torch.full((B,), SILENT, dtype=torch.long)
        items = torch.zeros(B, dtype=torch.long)
        probe_items = torch.full((B,), -1, dtype=torch.long)
        delays = torch.zeros(B, dtype=torch.long)
        catches = torch.zeros(B, dtype=torch.bool)
        events: List[Dict[str, int]] = []

        def randint(hi: int) -> int:
            return int(torch.randint(hi, (1,), generator=generator).item())

        # Evenly spaced catch positions, so a batch of 64 at 15 % gets exactly 9.
        n_catch = int(round(B * catch_fraction))
        catch_at = set()
        if n_catch > 0:
            stride = B / n_catch
            # Offset by half a stride so that trial 0 is not always a catch
            # trial — anything that reads events[0] would otherwise see only
            # catch trials.
            catch_at = {min(B - 1, int((i + 0.5) * stride)) for i in range(n_catch)}

        T = self.timing
        for b in range(B):
            task = tasks[b % len(tasks)]
            is_catch = b in catch_at
            delay = T.delay_min + randint(T.delay_max - T.delay_min + 1)
            item = randint(self.n_items)

            item_on, item_off = 0, T.item
            delay_on, delay_off = item_off, item_off + delay
            probe_on, probe_off = delay_off, delay_off + T.probe
            go_on = probe_off
            go_off = go_on + T.response
            scored_on = go_on + T.response_unscored

            # ── vision ───────────────────────────────────────────────────────
            if task == "now":
                # item stays on screen while the network answers
                visual[b, item_on:go_off, item] = 1.0
                probe_item = item
                answer = item
            elif task == "recall":
                visual[b, item_on:item_off, item] = 1.0
                probe_item = -1
                answer = item
            else:  # match
                same = randint(2) == 1
                if same:
                    probe_item = item
                else:
                    probe_item = (item + 1 + randint(self.n_items - 1)) % self.n_items
                visual[b, item_on:item_off, item] = 1.0
                visual[b, probe_on:probe_off, probe_item] = 1.0
                answer = MATCH_SAME if same else MATCH_DIFFERENT

            # ── hearing: cue for the whole trial, "go" during the response ───
            auditory[b, item_on:go_off, CUE_CHANNEL[task]] = 1.0
            if not is_catch:
                auditory[b, go_on:go_off, GO_CHANNEL] = 1.0

            # ── targets and scoring windows ──────────────────────────────────
            if is_catch:
                # No "go", no answer: SILENT is correct for the whole trial, and
                # every step of it is scored by the pre-"go" term.
                target[b, :go_off] = SILENT
                pre_mask[b, :go_off] = True
                answer = SILENT
            else:
                target[b, :go_on] = SILENT
                target[b, go_on:go_off] = answer
                pre_mask[b, :go_on] = True             # everything before "go"
                post_mask[b, scored_on:go_off] = True  # last 7 response steps

            task_ids[b] = TASK_ID[task]
            answers[b] = answer
            items[b] = item
            probe_items[b] = probe_item
            delays[b] = delay
            catches[b] = is_catch
            events.append({
                "item_on": item_on, "item_off": item_off,
                "delay_on": delay_on, "delay_off": delay_off,
                "probe_on": probe_on, "probe_off": probe_off,
                "go_on": -1 if is_catch else go_on, "go_off": go_off,
                "scored_on": -1 if is_catch else scored_on, "n_steps": go_off,
                "is_catch": int(is_catch),
            })

        return TrialBatch(
            visual=visual, auditory=auditory, target=target,
            pre_mask=pre_mask, post_mask=post_mask, task=task_ids,
            answer=answers, item=items, probe_item=probe_items,
            delay=delays, is_catch=catches, events=events,
        )


def accuracy(logits: torch.Tensor, batch: TrialBatch) -> torch.Tensor:
    """
    Per-trial correctness from the scored response window.

    The argmax runs over the eight answer classes only; SILENT is excluded so
    that chance is exactly 1/8 = 12.5 %. Logits are averaged over the scored
    steps before the argmax, which is the decision the loss is shaping.

    Catch trials have no scored window and no answer, so they come back as 0 —
    score them with :func:`catch_success` instead, and mask them out with
    ``~batch.is_catch`` when averaging.
    """
    mask = batch.post_mask.unsqueeze(-1).float()            # (B, T, 1)
    mean_logits = (logits * mask).sum(1) / mask.sum(1).clamp(min=1.0)
    pred = mean_logits[:, :N_ITEMS].argmax(dim=-1)
    return ((pred == batch.answer) & ~batch.is_catch).float()


def silence_rate(logits: torch.Tensor, batch: TrialBatch) -> torch.Tensor:
    """Fraction of scored pre-"go" steps where SILENT is the winning class."""
    pred = logits.argmax(dim=-1)
    correct = (pred == SILENT) & batch.pre_mask
    return correct.sum().float() / batch.pre_mask.sum().clamp(min=1)


def catch_success(logits: torch.Tensor, batch: TrialBatch) -> torch.Tensor:
    """
    Per-catch-trial success: SILENT must win at *every* step of the trial.
    Returns one value per catch trial (an empty tensor if the batch has none).
    """
    pred = logits.argmax(dim=-1)
    spoke = ((pred != SILENT) & batch.pre_mask).any(dim=1)
    return (~spoke[batch.is_catch]).float()
