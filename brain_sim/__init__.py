"""
Functional simulation layer for the CNS atlas.

This package is additive: it *reads* the connectome built by :mod:`brain` and
turns it into a trainable rate network. Nothing in ``brain/`` is imported for
writing, mutated, or re-exported — in particular the HTML atlas is never
regenerated from here.

Public API::

    from brain_sim import build_sim_graph, BrainRNN, TaskBattery
"""
from .core import SimGraph, build_sim_graph
from .model import BrainRNN
from .tasks import TaskBattery, TaskTiming

__all__ = [
    "SimGraph",
    "build_sim_graph",
    "BrainRNN",
    "TaskBattery",
    "TaskTiming",
]
