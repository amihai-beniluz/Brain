"""
CNS 3-D anatomical atlas builder.

Public API::

    from brain import CnsGraphBuilder

Run the full build+export pipeline with ``python -m brain``.
"""
from .builder import CnsGraphBuilder

__all__ = ["CnsGraphBuilder"]
