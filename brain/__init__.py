"""
CNS 3-D anatomical atlas builder.

Public API::

    from brain import CnsGraphBuilder

Run the full build+export pipeline with ``python -m brain``.
"""
from .builder import CnsGraphBuilder
from .version import ATLAS_VERSION, FINGERPRINTS

__all__ = ["CnsGraphBuilder", "ATLAS_VERSION", "FINGERPRINTS"]
