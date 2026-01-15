"""
Embedding-based document field extraction.

Phase 07 experiment: Use semantic embeddings to retrieve relevant
document chunks before LLM extraction.
"""

from .chunker import split_paragraphs
from .embeddings import EmbeddingModel
from .retriever import ChunkRetriever, RankedChunk
from .extractor import SemanticExtractor

__all__ = [
    "split_paragraphs",
    "EmbeddingModel",
    "ChunkRetriever",
    "RankedChunk",
    "SemanticExtractor",
]
