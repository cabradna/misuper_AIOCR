# Phase 07 — Semantic Field Mapping: Context and Rationale

## Purpose

- Explore whether semantic embeddings can improve document extraction accuracy
- Address the entity confusion problem (arrendador vs arrendatario) that caused 45% of errors in Phase 06
- Establish a new `src/` directory structure for cleaner code organization

## Summary of the Problem

### Current State
- **Layer 1 (Bulk Extraction)**: 74.2% accuracy — LLM sees whole document, extracts all fields at once
- **Layer 2 (Single-Field SAT)**: 54.8% accuracy — LLM extracts one field at a time with focused prompts
- **Primary failure mode**: Entity confusion — the LLM extracts data from the wrong party (arrendador vs arrendatario)

### Why Entity Confusion Happens
The LOI document contains two parties with similar attributes:
- **Arrendador** (landlord): Oscar Leonidas Cabrera Escalante, age 47, representing INMOBILIARIA MATER TERRA
- **Arrendatario** (tenant): Another person, different age, representing UNISUPER

Both have: name, age, CUI, profession, domicile, cargo, empresa fields.

The LLM sees both sets of data and often picks the wrong one, especially when:
- The prompt doesn't strongly anchor which entity to extract from
- Similar patterns appear in different parts of the document
- Field descriptions aren't specific enough

### The Proposed Solution
Use semantic embeddings to **narrow the search space** before LLM extraction:
1. Chunk the document into paragraphs
2. Embed each paragraph
3. For each field, find the most semantically similar paragraph(s)
4. Ask the LLM to extract only from the relevant paragraph(s)

**Hypothesis**: Embedding similarity will naturally group entity-related paragraphs, improving extraction focus.

## How We Got Here

### Phase 05: LangGraph Reasoning Engine
- Introduced dual-layer architecture (Layer 1 bulk + Layer 2 passage)
- Layer 2 used keyword-based passage retrieval (failed — 9.7% accuracy)
- SAT disambiguation designed but never triggered (Layer 2 returned all nulls)

### Phase 06: Extraction Engine Overhaul
- Replaced Layer 2 with single-field SAT extraction (54.8% accuracy)
- Identified entity confusion as primary error source (45% of errors)
- Improved field descriptions with entity guidance
- Removed x-extraction metadata (added noise without proven value)

### Phase 07: Semantic Field Mapping (This Phase)
- User proposed semantic embeddings as alternative approach
- Key insight: embeddings may naturally separate entity contexts
- Sequential retrieval (top-1 → top-2 → top-3) handles cases where top-1 is wrong

## Why Now

1. **Clear baseline to beat**: Layer 2 at 54.8% gives us a target
2. **Identified root cause**: Entity confusion is the specific problem to solve
3. **Infrastructure ready**: Jina embeddings model is fast, local, Spanish-capable
4. **Low-risk exploration**: New `src/` directory won't touch existing code

## Current Codebase Context

### Relevant Existing Components

| Component | Location | Status |
|-----------|----------|--------|
| Document text | `misuper_docs/LOI_LT_MASAGUA.md` | Extracted text, ready to chunk |
| Schema | `graph_extraction/schemas/minuta_schema.json` | 43 fields with Spanish descriptions |
| Ground truth | `misuper_docs/LOI_ground_truth.json` | 31 scorable fields |
| LLM client | `graph_extraction/llm_client.py` | Can be reused or adapted |
| Benchmark framework | `benchmark/` | Scoring infrastructure |

### New Components to Create

| Component | Location | Purpose |
|-----------|----------|---------|
| Embedding extraction | `src/embedding_extractor/` | Main module |
| Chunker | `src/embedding_extractor/chunker.py` | Paragraph splitting |
| Embeddings | `src/embedding_extractor/embeddings.py` | Jina model wrapper |
| Retriever | `src/embedding_extractor/retriever.py` | Sequential retrieval |
| Extractor | `src/embedding_extractor/extract.py` | Orchestration |

## Constraints and Risks

### Technical Constraints
- **SLM limitations**: Model can only handle single-step prompts (no multi-turn reasoning)
- **Local inference required**: Must run Jina embeddings locally (no API calls)
- **Spanish language**: All text is Spanish legal language

### Infrastructure Constraints
- **vLLM server**: LLM must be running on localhost:8000
- **GPU memory**: Jina model (200M params) + LLM must fit

### Risks

| Risk | Mitigation |
|------|------------|
| Embedding similarity doesn't correlate with relevance | Validate with recall@k before building full pipeline |
| Paragraph boundaries split important context | Analyze document structure first |
| Sequential retrieval too slow | Model is small; measure actual latency |
| Approach doesn't beat baseline | This is an experiment; failure is acceptable |

## What This Phase Will Change

### New Additions
- `src/` directory structure (new, separate from `graph_extraction/`)
- Embedding-based extraction pipeline
- Paragraph chunking infrastructure
- Recall@k analysis tooling

### No Changes To
- `graph_extraction/` (existing extraction code)
- `poc/` (working proof of concept)
- `benchmark/` (only reuse, no modifications)

## Success Criteria

### Primary
- [ ] Prototype extracts values using embedding-based retrieval
- [ ] Accuracy measured and compared to 54.8% baseline
- [ ] Clear recommendation: adopt, iterate, or abandon

### Secondary
- [ ] Recall@k analysis documents retrieval quality
- [ ] Entity disambiguation specifically tested
- [ ] Latency measured (embedding + retrieval + LLM)

## Open Questions

### Resolved Questions

| Question | Answer | Date |
|----------|--------|------|
| Chunking strategy? | Paragraph splitting on `\n\n` | 2026-01-15 |
| Embedding model? | `jinaai/jina-embeddings-v2-base-es` | 2026-01-15 |
| Retrieval strategy? | Sequential top-1→2→3 with early exit | 2026-01-15 |
| Code location? | New `src/` directory | 2026-01-15 |

### Remaining Questions

| Question | Pending Decision |
|----------|------------------|
| Integration approach if successful? | D4: Replace Layer 2 / Add Layer 3 / Keep standalone |

---

*This document explains why we're building Phase 07 and what constraints apply. See `requirements.md` for what we're building and `design.md` for how.*
