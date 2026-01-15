"""
Jina embeddings wrapper.

Provides embedding generation and similarity computation using
the jinaai/jina-embeddings-v2-base-es model.
"""

import logging
import numpy as np
from sentence_transformers import SentenceTransformer

logger = logging.getLogger("embedding_extractor.embeddings")


class EmbeddingModel:
    """Wrapper for Jina Spanish embeddings."""

    MODEL_NAME = "jinaai/jina-embeddings-v2-base-es"

    def __init__(self, model_name: str | None = None):
        """
        Load Jina embedding model.

        Args:
            model_name: Override default model name (for testing)
        """
        name = model_name or self.MODEL_NAME
        logger.info(f"Loading embedding model: {name}")
        self.model = SentenceTransformer(name, trust_remote_code=True)
        logger.info(f"Model loaded. Embedding dimension: {self.model.get_sentence_embedding_dimension()}")

    def encode(self, texts: list[str]) -> np.ndarray:
        """
        Encode texts to embeddings.

        Args:
            texts: List of strings to encode

        Returns:
            numpy array of shape (n_texts, embedding_dim)
        """
        if not texts:
            return np.array([])

        embeddings = self.model.encode(texts, convert_to_numpy=True)
        return embeddings

    def similarity(self, query_vec: np.ndarray, corpus_vecs: np.ndarray) -> np.ndarray:
        """
        Compute cosine similarity between query and corpus.

        Args:
            query_vec: Single query embedding (1, dim) or (dim,)
            corpus_vecs: Corpus embeddings (n, dim)

        Returns:
            Similarity scores array (n,)
        """
        if corpus_vecs.size == 0:
            return np.array([])

        # Ensure query is 1D
        query = query_vec.flatten()

        # Normalize for cosine similarity
        query_norm = query / np.linalg.norm(query)
        corpus_norm = corpus_vecs / np.linalg.norm(corpus_vecs, axis=1, keepdims=True)

        return (corpus_norm @ query_norm).flatten()
