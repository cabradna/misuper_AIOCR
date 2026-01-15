"""
LangGraph Reasoning Engine for Multi-Sample Extraction with SAT-Style Voting.

This module provides a LangGraph-based extraction workflow that improves SLM accuracy
through multi-sample consensus and SAT-style disambiguation.
"""

from .graph import build_extraction_graph
from .state import ExtractionState, FieldSamples, SATResult
from .config import GraphConfig

__all__ = [
    "build_extraction_graph",
    "ExtractionState",
    "FieldSamples",
    "SATResult",
    "GraphConfig",
]
