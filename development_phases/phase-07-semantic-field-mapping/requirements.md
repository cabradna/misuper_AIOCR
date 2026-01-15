# Phase 07 — Semantic Field Mapping: Requirements

## Metadata
- **Phase ID**: `phase-07-semantic-field-mapping`
- **Owner**: Human (research direction) + Claude (implementation)
- **Services/Areas**: New `src/` directory, embedding extraction
- **Stakeholders**: Product (accuracy improvement), Engineering (maintainability)

## Objectives

1. Build a working prototype of embedding-based extraction
2. Measure accuracy improvement over 54.8% baseline (Layer 2)
3. Validate or invalidate the semantic embedding hypothesis
4. Produce clear recommendation for next steps

## Scope Definition

### In Scope
- Paragraph chunking of LOI document
- Jina embedding generation for chunks and field descriptions
- Cosine similarity search for retrieval
- Sequential retrieval with early exit (top-1 → top-2 → top-3)
- Single-step LLM extraction from retrieved chunks
- Accuracy measurement against ground truth
- Recall@k analysis

### Out of Scope (Future Phases)
- Integration with existing LangGraph pipeline
- Production deployment
- Multi-document support
- Customer-facing APIs
- Alternative chunking strategies

---

## Requirements

### User Stories

**US-01**: As a **developer**, I want to **chunk a document into paragraphs**, so that I can **embed each paragraph independently**.

**US-02**: As a **developer**, I want to **embed text using Jina model locally**, so that I can **compute semantic similarity without API calls**.

**US-03**: As a **developer**, I want to **retrieve top-k chunks by similarity to a field description**, so that I can **narrow the search space for extraction**.

**US-04**: As a **developer**, I want to **try chunks sequentially until a value is found**, so that I can **handle cases where top-1 isn't correct**.

**US-05**: As a **researcher**, I want to **measure recall@k for k=1,3,5**, so that I can **validate the hypothesis about top-1 insufficiency**.

**US-06**: As a **researcher**, I want to **compare embedding-based accuracy to Layer 2 baseline**, so that I can **decide whether to adopt this approach**.

---

### Acceptance Criteria (EARS Format)

#### REQ-01: Paragraph Chunking

```
WHEN a document text is provided
THE SYSTEM SHALL split the text on double newlines (\n\n)
WHERE each resulting chunk is stripped of leading/trailing whitespace
AND empty chunks are excluded from the result
```

**Verification**: Unit test with sample document

---

#### REQ-02: Embedding Generation

```
WHEN a list of text strings is provided
THE SYSTEM SHALL encode them using jinaai/jina-embeddings-v2-base-es
WHERE the model is loaded locally with trust_remote_code=True
AND the output is a numpy array of shape (n_texts, embedding_dim)
```

**Verification**: Integration test with Jina model

---

#### REQ-03: Similarity Search

```
WHEN a field embedding and chunk embeddings are provided
THE SYSTEM SHALL compute cosine similarity between the field and all chunks
AND return chunk indices sorted by descending similarity
```

**Verification**: Unit test with mock embeddings

---

#### REQ-04: Sequential Retrieval with Early Exit

```
WHEN extracting a field value
THE SYSTEM SHALL try the top-1 most similar chunk first
IF the LLM returns null (not found)
THE SYSTEM SHALL try the top-2 chunk
IF the LLM returns null again
THE SYSTEM SHALL try the top-3 chunk
IF the LLM returns null after 3 attempts
THE SYSTEM SHALL return null for that field
```

**Verification**: Integration test with controlled chunks

---

#### REQ-05: LLM Extraction Prompt

```
WHEN asking the LLM to extract a field from a chunk
THE SYSTEM SHALL use a single-step prompt containing:
  - The field name and description
  - The chunk text
  - Instruction to return the value IF present, else null
WHERE the prompt is in Spanish to match document language
```

**Verification**: Review prompt template

---

#### REQ-06: Accuracy Measurement

```
WHEN extraction is complete for all fields
THE SYSTEM SHALL compare extracted values to ground truth
AND compute accuracy as (correct extractions / scorable fields)
WHERE comparison uses the same scoring logic as benchmark/score_experiment.py
```

**Verification**: End-to-end test against ground truth

---

#### REQ-07: Recall@k Analysis

```
WHEN analyzing retrieval quality
THE SYSTEM SHALL compute recall@k for k=1,3,5
WHERE recall@k = (fields where correct chunk is in top-k) / total_fields
AND "correct chunk" is determined by manual annotation or value presence
```

**Verification**: Analysis report with metrics

---

### Functional Requirements

#### FR-01: Chunker Module
- Input: Document text (string)
- Output: List of paragraph strings
- Behavior: Split on `\n\n`, strip whitespace, exclude empty

#### FR-02: Embeddings Module
- Load Jina model once at initialization
- Provide `encode(texts: list[str]) -> np.ndarray` method
- Handle batching for efficiency

#### FR-03: Retriever Module
- Input: Field description, chunk embeddings, chunks
- Output: Chunks sorted by similarity (descending)
- Provide `get_top_k(k: int) -> list[str]` method

#### FR-04: Extractor Module
- Input: Document text, schema
- Output: Extracted values dict
- Orchestrate: chunk → embed → retrieve → extract → collect

---

### Non-functional Requirements

#### NFR-01: Performance
- Embedding generation: < 5 seconds for typical document
- Per-field extraction: < 3 LLM calls (usually 1)
- Total extraction: < 5 minutes for 43 fields

#### NFR-02: Reliability
- Handle missing fields gracefully (return null)
- Log all retrieval decisions for debugging
- Handle LLM errors with retry

#### NFR-03: Maintainability
- Code in separate `src/` directory
- Clear module boundaries (chunker, embeddings, retriever, extractor)
- Type hints for all public functions

---

## Validation and Testing Requirements

### Unit Tests
- [ ] `chunker.py`: Paragraph splitting
- [ ] `retriever.py`: Similarity computation and ranking

### Integration Tests
- [ ] `embeddings.py`: Jina model loading and encoding
- [ ] `extract.py`: Full pipeline with mock LLM

### End-to-End Tests
- [ ] Extract from LOI document
- [ ] Compare to ground truth
- [ ] Report accuracy vs baseline

### Manual Checklist
- [ ] Recall@k analysis complete
- [ ] Entity confusion cases specifically tested
- [ ] Latency acceptable

---

## Decision Log

| Date | Decision | Rationale |
|------|----------|-----------|
| 2026-01-15 | Paragraph chunking on `\n\n` | Natural document structure, user preference |
| 2026-01-15 | Jina v2-base-es model | Local, Spanish-optimized, user experience |
| 2026-01-15 | Sequential retrieval (top-1→2→3) | SLM-friendly, graceful fallback |
| 2026-01-15 | New `src/` directory | Code separation from existing `graph_extraction/` |

---

*This document defines what we're building. See `design.md` for how and `tasks.md` for implementation steps.*
