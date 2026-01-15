"""
Similarity-based chunk retrieval.

Ranks document chunks by semantic similarity to field descriptions
and provides top-k retrieval.
"""

import logging
from dataclasses import dataclass

import numpy as np

from .embeddings import EmbeddingModel

logger = logging.getLogger("embedding_extractor.retriever")


@dataclass
class RankedChunk:
    """A chunk with its similarity score and metadata."""

    text: str
    index: int
    score: float


class ChunkRetriever:
    """Retrieve chunks by semantic similarity."""

    def __init__(self, chunks: list[str], chunk_embeddings: np.ndarray):
        """
        Initialize retriever with pre-embedded chunks.

        Args:
            chunks: List of chunk texts
            chunk_embeddings: Pre-computed embeddings for chunks (n_chunks, dim)
        """
        if len(chunks) != len(chunk_embeddings):
            raise ValueError(
                f"Mismatch: {len(chunks)} chunks but {len(chunk_embeddings)} embeddings"
            )

        self.chunks = chunks
        self.embeddings = chunk_embeddings
        logger.info(f"ChunkRetriever initialized with {len(chunks)} chunks")

    def rank_by_similarity(
        self,
        query_embedding: np.ndarray,
        embedding_model: EmbeddingModel,
    ) -> list[RankedChunk]:
        """
        Rank all chunks by similarity to query.

        Args:
            query_embedding: Embedding of the query (field description)
            embedding_model: Model for computing similarity

        Returns:
            List of RankedChunk, sorted by descending similarity
        """
        scores = embedding_model.similarity(query_embedding, self.embeddings)
        indices = np.argsort(scores)[::-1]  # Descending order

        return [
            RankedChunk(
                text=self.chunks[i],
                index=int(i),
                score=float(scores[i]),
            )
            for i in indices
        ]

    def get_top_k(
        self,
        query_embedding: np.ndarray,
        embedding_model: EmbeddingModel,
        k: int = 3,
    ) -> list[RankedChunk]:
        """
        Get top-k most similar chunks.

        Args:
            query_embedding: Embedding of the query
            embedding_model: Model for computing similarity
            k: Number of chunks to return

        Returns:
            List of top-k RankedChunk, sorted by descending similarity
        """
        ranked = self.rank_by_similarity(query_embedding, embedding_model)
        return ranked[:k]
