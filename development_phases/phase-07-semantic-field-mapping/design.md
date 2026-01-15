# Phase 07 — Semantic Field Mapping: Design

## Overview

This document defines the technical architecture for the embedding-based extraction prototype. The design follows these principles:

1. **Separation**: New code in `src/`, existing code untouched
2. **Simplicity**: Minimal dependencies, clear module boundaries
3. **Testability**: Each component independently testable
4. **Observability**: Logging for debugging retrieval decisions

---

## Architecture

### Directory Structure

```
src/
├── __init__.py
├── embedding_extractor/
│   ├── __init__.py
│   ├── chunker.py          # Paragraph splitting
│   ├── embeddings.py       # Jina model wrapper
│   ├── retriever.py        # Similarity search
│   ├── extractor.py        # Sequential extraction
│   └── prompts/
│       └── extract_field.yaml  # LLM prompt template
├── config.yaml             # Configuration
└── run_extraction.py       # CLI entry point
```

### Component Diagram

```
┌─────────────────────────────────────────────────────────────────────┐
│                         run_extraction.py                            │
│                         (CLI Entry Point)                            │
└───────────────────────────────┬─────────────────────────────────────┘
                                │
                                ▼
┌─────────────────────────────────────────────────────────────────────┐
│                         extractor.py                                 │
│                    (Orchestration Layer)                             │
│                                                                      │
│   load_document() → chunk() → embed_chunks() → for each field:      │
│       embed_field() → retrieve_top_k() → extract_sequential()       │
└───────────┬───────────────────┬───────────────────┬─────────────────┘
            │                   │                   │
            ▼                   ▼                   ▼
     ┌──────────────┐   ┌──────────────┐   ┌──────────────┐
     │  chunker.py  │   │ embeddings.py│   │ retriever.py │
     │              │   │              │   │              │
     │ split_para() │   │ encode()     │   │ rank_by_sim()│
     └──────────────┘   │ similarity() │   │ get_top_k()  │
                        └──────────────┘   └──────────────┘
```

---

## Component Design

### 1. chunker.py

**Purpose**: Split document into paragraphs

```python
"""Paragraph-based document chunking."""

def split_paragraphs(text: str) -> list[str]:
    """
    Split document text into paragraphs.

    Args:
        text: Full document text

    Returns:
        List of non-empty paragraph strings, stripped of whitespace
    """
    paragraphs = text.split("\n\n")
    return [p.strip() for p in paragraphs if p.strip()]
```

**Interface**:
- Input: `str` (document text)
- Output: `list[str]` (paragraphs)

---

### 2. embeddings.py

**Purpose**: Manage Jina embedding model

```python
"""Jina embeddings wrapper."""
import numpy as np
from sentence_transformers import SentenceTransformer

class EmbeddingModel:
    """Wrapper for Jina Spanish embeddings."""

    MODEL_NAME = "jinaai/jina-embeddings-v2-base-es"

    def __init__(self):
        """Load Jina model."""
        self.model = SentenceTransformer(
            self.MODEL_NAME,
            trust_remote_code=True
        )

    def encode(self, texts: list[str]) -> np.ndarray:
        """
        Encode texts to embeddings.

        Args:
            texts: List of strings to encode

        Returns:
            numpy array of shape (n_texts, embedding_dim)
        """
        return self.model.encode(texts, convert_to_numpy=True)

    def similarity(self, query_vec: np.ndarray, corpus_vecs: np.ndarray) -> np.ndarray:
        """
        Compute cosine similarity between query and corpus.

        Args:
            query_vec: Single query embedding (1, dim)
            corpus_vecs: Corpus embeddings (n, dim)

        Returns:
            Similarity scores array (n,)
        """
        # Normalize for cosine similarity
        query_norm = query_vec / np.linalg.norm(query_vec)
        corpus_norm = corpus_vecs / np.linalg.norm(corpus_vecs, axis=1, keepdims=True)
        return (corpus_norm @ query_norm.T).flatten()
```

**Interface**:
- `encode(texts) -> np.ndarray`
- `similarity(query, corpus) -> np.ndarray`

---

### 3. retriever.py

**Purpose**: Rank chunks by similarity, provide top-k retrieval

```python
"""Similarity-based chunk retrieval."""
import numpy as np
from dataclasses import dataclass

@dataclass
class RankedChunk:
    """A chunk with its similarity score."""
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
            chunk_embeddings: Pre-computed embeddings for chunks
        """
        self.chunks = chunks
        self.embeddings = chunk_embeddings

    def rank_by_similarity(
        self,
        query_embedding: np.ndarray,
        embedding_model: "EmbeddingModel"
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
        indices = np.argsort(scores)[::-1]  # Descending

        return [
            RankedChunk(
                text=self.chunks[i],
                index=i,
                score=scores[i]
            )
            for i in indices
        ]

    def get_top_k(
        self,
        query_embedding: np.ndarray,
        embedding_model: "EmbeddingModel",
        k: int = 3
    ) -> list[RankedChunk]:
        """Get top-k most similar chunks."""
        ranked = self.rank_by_similarity(query_embedding, embedding_model)
        return ranked[:k]
```

**Interface**:
- `rank_by_similarity(query_embedding) -> list[RankedChunk]`
- `get_top_k(query_embedding, k) -> list[RankedChunk]`

---

### 4. extractor.py

**Purpose**: Orchestrate the full extraction pipeline

```python
"""Semantic embedding-based field extraction."""
import json
import logging
from pathlib import Path
from typing import Any

import yaml

from .chunker import split_paragraphs
from .embeddings import EmbeddingModel
from .retriever import ChunkRetriever

logger = logging.getLogger("embedding_extractor")

class SemanticExtractor:
    """Extract fields using semantic embedding retrieval."""

    def __init__(self, config_path: Path | None = None):
        """
        Initialize extractor.

        Args:
            config_path: Path to config.yaml (optional)
        """
        self.config = self._load_config(config_path)
        self.embedding_model = EmbeddingModel()
        self.llm_client = self._init_llm_client()

    def extract(self, document_text: str, schema: dict) -> dict[str, Any]:
        """
        Extract all fields from document.

        Args:
            document_text: Full document text
            schema: JSON schema with field definitions

        Returns:
            Dict mapping field names to extracted values
        """
        # Step 1: Chunk document
        chunks = split_paragraphs(document_text)
        logger.info(f"Split document into {len(chunks)} paragraphs")

        # Step 2: Embed chunks
        chunk_embeddings = self.embedding_model.encode(chunks)
        logger.info(f"Embedded chunks: shape {chunk_embeddings.shape}")

        # Step 3: Create retriever
        retriever = ChunkRetriever(chunks, chunk_embeddings)

        # Step 4: Extract each field
        results = {}
        for field_name, field_def in schema["properties"].items():
            value = self._extract_field(
                field_name,
                field_def,
                retriever
            )
            results[field_name] = value
            logger.info(f"Field {field_name}: {value}")

        return results

    def _extract_field(
        self,
        field_name: str,
        field_def: dict,
        retriever: ChunkRetriever
    ) -> Any:
        """
        Extract a single field using sequential retrieval.

        Try top-1 chunk first, then top-2, then top-3.
        Return null if not found after 3 attempts.
        """
        description = field_def.get("description", field_name)

        # Embed field description
        field_embedding = self.embedding_model.encode([description])

        # Get top-3 chunks
        top_chunks = retriever.get_top_k(
            field_embedding,
            self.embedding_model,
            k=3
        )

        # Sequential extraction with early exit
        for rank, chunk in enumerate(top_chunks):
            logger.debug(
                f"Trying chunk {rank+1}/3 for {field_name} "
                f"(score={chunk.score:.3f})"
            )

            value = self._llm_extract(field_name, description, chunk.text)

            if value is not None:
                logger.debug(f"Found value in chunk {rank+1}")
                return value

        logger.debug(f"Field {field_name} not found after 3 attempts")
        return None

    def _llm_extract(
        self,
        field_name: str,
        description: str,
        chunk_text: str
    ) -> Any:
        """
        Ask LLM to extract field from chunk.

        Returns extracted value or None if not found.
        """
        prompt = self._build_prompt(field_name, description, chunk_text)

        response = self.llm_client.chat.completions.create(
            model=self.config["llm"]["model"],
            messages=[{"role": "user", "content": prompt}],
            temperature=0.0,
            max_tokens=256
        )

        result_text = response.choices[0].message.content.strip()
        return self._parse_result(result_text)

    def _build_prompt(
        self,
        field_name: str,
        description: str,
        chunk_text: str
    ) -> str:
        """Build extraction prompt."""
        return f"""Extrae el valor del campo "{field_name}" del siguiente texto.

Campo: {field_name}
Descripción: {description}

Texto:
{chunk_text}

Si el valor está presente en el texto, responde SOLO con el valor extraído.
Si el valor NO está presente, responde exactamente: null

Respuesta:"""

    def _parse_result(self, result_text: str) -> Any:
        """Parse LLM result, returning None for 'null'."""
        if result_text.lower() in ("null", "none", "no encontrado", ""):
            return None

        # Try to parse as JSON for numbers
        try:
            return json.loads(result_text)
        except json.JSONDecodeError:
            return result_text
```

---

### 5. Prompt Template (extract_field.yaml)

```yaml
# Prompt template for single-field extraction
prompt: |-
  Extrae el valor del campo "$field_name" del siguiente texto.

  Campo: $field_name
  Descripción: $description

  Texto:
  $chunk_text

  Si el valor está presente en el texto, responde SOLO con el valor extraído.
  Si el valor NO está presente, responde exactamente: null

  Respuesta:
```

---

### 6. Configuration (config.yaml)

```yaml
# Embedding extractor configuration

llm:
  base_url: "http://localhost:8000/v1"
  model: "qwen3-1.7b"
  temperature: 0.0
  max_tokens: 256

embedding:
  model: "jinaai/jina-embeddings-v2-base-es"
  # No API key needed - local inference

retrieval:
  max_attempts: 3  # Try top-1, top-2, top-3

logging:
  level: "INFO"  # DEBUG for detailed retrieval logs

paths:
  schema: "../graph_extraction/schemas/minuta_schema.json"
  document: "../misuper_docs/LOI_LT_MASAGUA.md"
  ground_truth: "../misuper_docs/LOI_ground_truth.json"
```

---

## Data Flow

```
┌─────────────────┐
│ Document Text   │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ split_paragraphs│ → [para_1, para_2, ..., para_n]
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ embed (chunks)  │ → chunk_embeddings: (n, 768)
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ ChunkRetriever  │ ← stores chunks + embeddings
└────────┬────────┘
         │
         │   For each field:
         │
         ▼
┌─────────────────┐
│ embed (field)   │ → field_embedding: (1, 768)
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ get_top_k(k=3)  │ → [chunk_7, chunk_3, chunk_12]
└────────┬────────┘
         │
         ▼
┌─────────────────────────────────────────────┐
│ Sequential LLM Extraction                    │
│                                              │
│ try chunk_7:                                 │
│   LLM("Extract arrendador_edad from...")    │
│   → 47  ← value found, RETURN               │
│                                              │
│ (if null, try chunk_3, then chunk_12)       │
└─────────────────────────────────────────────┘
         │
         ▼
┌─────────────────┐
│ {"arrendador_edad": 47, ...}                │
└─────────────────┘
```

---

## Interface Contracts

### Chunker

```python
def split_paragraphs(text: str) -> list[str]:
    """Split on \\n\\n, return non-empty stripped paragraphs."""
```

### EmbeddingModel

```python
class EmbeddingModel:
    def encode(self, texts: list[str]) -> np.ndarray: ...
    def similarity(self, query: np.ndarray, corpus: np.ndarray) -> np.ndarray: ...
```

### ChunkRetriever

```python
class ChunkRetriever:
    def __init__(self, chunks: list[str], embeddings: np.ndarray): ...
    def get_top_k(self, query_emb: np.ndarray, model: EmbeddingModel, k: int) -> list[RankedChunk]: ...
```

### SemanticExtractor

```python
class SemanticExtractor:
    def __init__(self, config_path: Path | None = None): ...
    def extract(self, document_text: str, schema: dict) -> dict[str, Any]: ...
```

---

## Testing Strategy

### Unit Tests

| Component | Test Cases |
|-----------|------------|
| `chunker.py` | Empty input, single paragraph, multiple paragraphs, edge whitespace |
| `retriever.py` | Similarity ranking, top-k selection, empty corpus |

### Integration Tests

| Test | Verification |
|------|--------------|
| Jina model loading | Model loads without error |
| Embedding generation | Output shape is correct |
| Full extraction | Returns dict with expected keys |

### End-to-End Tests

| Test | Success Criteria |
|------|------------------|
| LOI extraction | All 43 fields attempted |
| Ground truth comparison | Accuracy computed correctly |
| Recall@k analysis | Metrics reported for k=1,3,5 |

---

## Observability

### Logging

```python
# In extractor.py
logger.info(f"Split document into {len(chunks)} paragraphs")
logger.info(f"Embedded chunks: shape {chunk_embeddings.shape}")
logger.info(f"Field {field_name}: {value}")
logger.debug(f"Trying chunk {rank+1}/3 for {field_name} (score={chunk.score:.3f})")
```

### Metrics to Track

| Metric | Purpose |
|--------|---------|
| Chunks per document | Validate chunking strategy |
| Embedding latency | Performance baseline |
| Attempts per field | Is top-1 usually enough? |
| Accuracy vs baseline | Primary success metric |
| Recall@k | Retrieval quality |

---

## Decision Log

| Date | Decision | Rationale |
|------|----------|-----------|
| 2026-01-15 | Use numpy for similarity (not sklearn) | Fewer dependencies |
| 2026-01-15 | Single prompt template (not YAML per field) | Simpler, all fields same format |
| 2026-01-15 | Dataclass for RankedChunk | Clear structure for chunk + score |
| 2026-01-15 | Config via YAML file | Consistent with existing patterns |

---

*This document defines how we're building the prototype. See `tasks.md` for implementation steps.*
