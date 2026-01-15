# Phase 07 — Semantic Field Mapping: Orchestrator Agent Plan

> **Purpose**: Prototype semantic embedding-based field mapping as an alternative extraction approach, using paragraph chunking, Jina AI Spanish embeddings, and sequential retrieval with early exit.

Reference: `development-phases/spec-driven-methodology.md` — Phase 0: Orchestration Planning

---

## Core Principle: Do Not Guess. Investigate.

This phase is **experimental and exploratory**. The goal is to validate whether semantic embeddings can improve field mapping accuracy compared to the current schema-driven approach.

**Key hypothesis to test**: Top-1 similarity won't always be correct. The embedding search is a retrieval step (narrow the search space), and the LLM is the selection/extraction step (apply reasoning to disambiguate).

---

## Core Development Values

| Value | Definition | Pre-Implementation Check | Post-Implementation Check |
|-------|------------|-------------------------|--------------------------|
| **Reliability** | Code works correctly, handles edge cases | N/A | Tests pass, error handling present |
| **Synergy** | Builds on what exists; uses established patterns | "What can we reuse from prior phases?" | Leverages existing utilities/patterns |
| **Precision** | Does exactly what's needed — no more, no less | Scope matches design spec exactly | No scope creep observed |
| **Accuracy** | Implements the design correctly | N/A | Behavior matches requirements |
| **No Duplication** | Never build what already exists | Codebase search completed | No redundant implementations |
| **No Overengineering** | Simplest solution that satisfies requirements | Plan is minimal viable approach | No unnecessary abstraction |
| **No Bloat** | Every line serves a purpose | N/A | No dead code, no "just in case" code |

---

## Phase Identity

**Phase Number**: 07
**Phase Name**: Semantic Field Mapping
**Created**: 2026-01-15
**Last Updated**: 2026-01-15
**Status**: [x] Planning | [ ] In Progress | [ ] Review | [ ] Complete

### Relationship to Other Phases

| Relationship | Phase | What It Delivered / Depends On |
|--------------|-------|-------------------------------|
| **Preceding** | Phase 06 — Extraction Engine Overhaul | Single-field SAT extraction (54.8% accuracy), improved schema descriptions, entity confusion analysis (45% of errors) |
| **Preceding** | Phase 05 — LangGraph Reasoning Engine | Dual-layer architecture, Layer 1 bulk extraction (74.2%), SAT disambiguation |
| **What We Keep** | From Prior Phases | JSON schema structure, ground truth testing (`LOI_ground_truth.json`), benchmark framework |
| **What We Explore** | In Phase 07 | Semantic embedding approach as alternative to schema-driven extraction |

---

## 1. Phase Objectives

### Primary Objective
Prototype and evaluate a semantic embedding-based extraction pipeline that uses paragraph chunking, Jina AI embeddings, and sequential retrieval to extract field values from documents.

### Secondary Objectives
1. Validate the hypothesis that embedding similarity + LLM selection beats pure LLM extraction
2. Measure accuracy improvement over current Layer 2 (54.8% baseline)
3. Evaluate whether this approach helps with entity disambiguation (arrendador vs arrendatario)
4. Establish reusable embedding infrastructure for future phases

### Business Value
If semantic embeddings improve extraction accuracy:
- Reduced per-document error rates
- Better entity disambiguation without complex prompt engineering
- Foundation for cross-schema or customer-defined field mapping

---

## 2. Success Criteria

### Functional Success Criteria
- [ ] Working prototype with paragraph chunking + Jina embeddings + sequential retrieval
- [ ] Quantitative accuracy comparison against current Layer 2 (54.8% baseline)
- [ ] Documented recall@k analysis (is top-1 sufficient, or do we need top-3?)
- [ ] Clear recommendation: adopt, iterate, or abandon

### Quality Success Criteria
- [ ] All code in new `src/` directory (separated from `graph_extraction/`)
- [ ] Reproducible experiments with documented parameters
- [ ] Logging for debugging (embeddings, similarity scores, LLM responses)

### Deliverable Success Criteria
- [ ] `INVESTIGATION-FINDINGS.md` — Embedding model validation, chunking analysis
- [ ] `phase-context.md` — Why this approach, constraints
- [ ] `requirements.md` — EARS-formatted acceptance criteria
- [ ] `design.md` — Architecture, interfaces, data flow
- [ ] `tasks.md` — Milestones with pre/post gates

---

## 3. Scope Boundaries

### In Scope
- New `src/` directory for embedding extraction code
- Paragraph-based document chunking
- Jina AI `jina-embeddings-v2-base-es` integration
- Sequential retrieval (try top-1, then top-2, then top-3)
- Single-step LLM extraction prompts
- Accuracy benchmarking against ground truth
- Comparison against current Layer 2 approach

### Out of Scope — DO NOT TOUCH
- `graph_extraction/` directory — existing code stays untouched
- `poc/` directory — working POC stays untouched
- Production deployment
- New document types beyond LOI
- Customer-facing APIs
- Integration with existing LangGraph pipeline (future phase if successful)

### Assumptions to Validate

| Assumption | Status | Evidence |
|------------|--------|----------|
| `jina-embeddings-v2-base-es` works well for Spanish legal text | UNKNOWN | Requires testing |
| Paragraph splitting produces coherent chunks | UNKNOWN | Requires analysis of LOI document structure |
| Field descriptions are semantically similar to relevant paragraphs | UNKNOWN | Requires embedding similarity testing |
| Sequential retrieval (top-1 → top-2 → top-3) finds values within 3 attempts | UNKNOWN | Requires recall@k analysis |
| SLM can handle single-step extraction from a paragraph | VALIDATED | Phase 06 proved single-field extraction works |

---

## 4. Decision Points (Requires Human Input)

| ID | Decision | Options | Status | Human Choice | Rationale |
|----|----------|---------|--------|--------------|-----------|
| D1 | Chunking strategy | Fixed-size / Paragraph / Semantic | `DECIDED` | **Paragraph** | Natural document structure, user preference |
| D2 | Embedding model | Multilingual v3 / Spanish v2-base-es / API | `DECIDED` | **jina-embeddings-v2-base-es** | Local, fast, Spanish-optimized, user has experience |
| D3 | Retrieval strategy | Top-1 only / Top-k parallel / Sequential with early exit | `DECIDED` | **Sequential (top-1→2→3) with early exit** | SLM-friendly single steps, graceful fallback |
| D4 | Integration approach | Replace Layer 2 / Add Layer 3 / Standalone experiment | `PENDING` | | Need user input |
| D5 | Source code location | `graph_extraction/` / New `src/` / New `embedding_extraction/` | `DECIDED` | **New `src/` folder** | User requested separation |

---

## 5. Technical Decisions (Locked In)

### 5.1 Embedding Model: `jinaai/jina-embeddings-v2-base-es`

| Specification | Value |
|---------------|-------|
| **Parameters** | 0.2B (200M) |
| **Max Sequence Length** | 8,192 tokens |
| **Languages** | Spanish + English (bilingual) |
| **Architecture** | JinaBERT with ALiBi |
| **Pooling** | Mean pooling required |
| **Inference** | Local via `sentence-transformers` |

**Usage**:
```python
from sentence_transformers import SentenceTransformer

model = SentenceTransformer("jinaai/jina-embeddings-v2-base-es", trust_remote_code=True)
embeddings = model.encode(["Edad del arrendador", "cuarenta y siete años de edad"])
```

### 5.2 Chunking Strategy: Paragraph Splitting

- Split document on `\n\n` (double newline)
- Preserve paragraph boundaries (don't split mid-sentence)
- Each paragraph becomes one chunk with its own embedding

### 5.3 Retrieval Strategy: Sequential with Early Exit

```python
def extract_field(field_name, field_description, ranked_chunks):
    """
    Try top-1 chunk first. If not found, try top-2, then top-3.
    Return null after 3 failed attempts.
    """
    for rank in range(3):  # Try top 3 chunks
        chunk = ranked_chunks[rank]
        result = llm_extract(
            prompt=f"Extract {field_name} from this text IF present. "
                   f"Return null if not found.\n\nText: {chunk}"
        )
        if result is not None:
            return result  # Early exit on success

    return None  # Not found after 3 attempts
```

**Rationale**:
- SLM can only handle single steps (user confirmed)
- Documents are never too long (user confirmed)
- Max 3 LLM calls per field, usually 1 if embeddings are good
- Graceful degradation if top-1 fails

---

## 6. Architecture Overview

```
┌─────────────────────────────────────────────────────────────────┐
│                     INGESTION PHASE                              │
├─────────────────────────────────────────────────────────────────┤
│                                                                  │
│  Document Text                                                   │
│       │                                                          │
│       ▼                                                          │
│  ┌─────────────────────────┐                                     │
│  │ Paragraph Splitter      │  split on \n\n                      │
│  └─────────────────────────┘                                     │
│       │                                                          │
│       ▼                                                          │
│  [para_1, para_2, ..., para_n]                                  │
│       │                                                          │
│       ▼                                                          │
│  ┌─────────────────────────┐                                     │
│  │ jina-embeddings-v2-     │  local inference                    │
│  │ base-es                 │  mean pooling                       │
│  └─────────────────────────┘                                     │
│       │                                                          │
│       ▼                                                          │
│  [vec_1, vec_2, ..., vec_n]  → numpy array (in-memory)          │
│                                                                  │
└─────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────┐
│                    EXTRACTION PHASE                              │
├─────────────────────────────────────────────────────────────────┤
│                                                                  │
│  For each field in schema:                                       │
│       │                                                          │
│       ▼                                                          │
│  field_description → embed → cosine_similarity → ranked_chunks   │
│       │                                                          │
│       ▼                                                          │
│  ┌─────────────────────────────────────────────────────────────┐ │
│  │  SEQUENTIAL RETRIEVAL WITH EARLY EXIT                       │ │
│  │                                                              │ │
│  │  for rank in [0, 1, 2]:  # top-1, top-2, top-3              │ │
│  │      chunk = ranked_chunks[rank]                             │ │
│  │      result = LLM("Extract {field} IF present, else null")  │ │
│  │      if result is not null:                                  │ │
│  │          return result                                       │ │
│  │  return null  # Not found                                    │ │
│  └─────────────────────────────────────────────────────────────┘ │
│       │                                                          │
│       ▼                                                          │
│  {field_name: extracted_value}                                   │
│                                                                  │
└─────────────────────────────────────────────────────────────────┘
```

---

## 7. Delegation Plan

### 7.0 INVESTIGATION-FINDINGS.md

**Lead Agent**: Explorer/Code Analysis Agent
**Status**: [ ] Not Started | [ ] In Progress | [ ] Draft Complete | [ ] Reviewed | [ ] Approved
**Purpose**: Validate assumptions about embeddings, chunking, and document structure

#### Investigation Tasks

| Task | Agent Type | Status | Notes |
|------|------------|--------|-------|
| Analyze LOI document paragraph structure | Code Analysis | [ ] | How many paragraphs? Avg length? |
| Test jina-embeddings-v2-base-es locally | Code Analysis | [ ] | Does it load? Inference speed? |
| Compute similarity between field descriptions and LOI paragraphs | Code Analysis | [ ] | Do relevant paragraphs score highest? |
| Measure recall@k for k=1,3,5 | Code Analysis | [ ] | Validate hypothesis about top-1 insufficiency |
| Review existing `graph_extraction/` for reuse | Code Analysis | [ ] | Schema loading, LLM client, scoring |

### 7.1-7.4 Standard Documents

Follow methodology sequence:
1. `phase-context.md` — Why embedding approach, constraints
2. `requirements.md` — EARS criteria for prototype
3. `design.md` — Code structure, interfaces
4. `tasks.md` — Milestones with gates

---

## 8. Quality Gates

### Gate 0: Investigation Complete
- [x] LOI document paragraph analysis complete
- [x] Jina embeddings tested locally
- [x] Initial similarity scores computed
- [x] INVESTIGATION-FINDINGS.md drafted
- **Approver**: Human
- **Date Passed**: 2026-01-15
- **Decision**: Proceed anyway (Option D) — build prototype knowing entity fields will fail, measure partial improvement

### Gate 1: Context Approved
- [ ] phase-context.md drafted and reviewed
- **Approver**: Human
- **Date Passed**: ___________

### Gate 2: Requirements Approved
- [ ] requirements.md with EARS criteria
- **Approver**: Human
- **Date Passed**: ___________

### Gate 3: Design Approved
- [ ] design.md with architecture and interfaces
- **Approver**: Human
- **Date Passed**: ___________

### Gate 4: Tasks Approved
- [ ] tasks.md with milestones and gates
- **Approver**: Human
- **Date Passed**: ___________

---

## 9. Progress Checkpoints

| Checkpoint | Status | Date | Notes |
|------------|--------|------|-------|
| Phase plan created | ✅ | 2026-01-15 | This document |
| Decisions D1-D3, D5 locked | ✅ | 2026-01-15 | User input received |
| D4 (integration approach) decided | ⬜ | | Awaiting user input |
| INVESTIGATION-FINDINGS.md drafted | ✅ | 2026-01-15 | All 5 tasks complete, critical findings documented |
| Gate 0 passed | ✅ | 2026-01-15 | Human decided: Proceed anyway (Option D) |
| phase-context.md drafted | ✅ | 2026-01-15 | Context and rationale documented |
| Gate 1 passed | ⬜ | | Awaiting user approval |
| requirements.md drafted | ✅ | 2026-01-15 | EARS criteria defined |
| Gate 2 passed | ⬜ | | Awaiting user approval |
| design.md drafted | ✅ | 2026-01-15 | Architecture and interfaces defined |
| Gate 3 passed | ⬜ | | Awaiting user approval |
| tasks.md drafted | ✅ | 2026-01-15 | 4 milestones with gates |
| Gate 4 passed | ⬜ | | Awaiting user approval |
| Prototype implemented | ⬜ | | |
| Experiment run | ⬜ | | |
| Results documented | ⬜ | | |
| Recommendation made | ⬜ | | |
| **Phase Complete** | ⬜ | | |

---

## 10. Decision Log

| Decision | Rationale | Date | Made By |
|----------|-----------|------|---------|
| Created Phase 07 for semantic embedding exploration | User proposed embedding-based field mapping | 2026-01-15 | Human |
| D1: Paragraph chunking | Natural document structure, user preference | 2026-01-15 | Human |
| D2: jina-embeddings-v2-base-es | Local, fast, Spanish-optimized, user has prior experience | 2026-01-15 | Human |
| D3: Sequential retrieval with early exit (top-1→2→3) | SLM-friendly single steps, graceful fallback | 2026-01-15 | Human |
| D5: New `src/` folder | User requested source code separation | 2026-01-15 | Human |
| **CRITICAL FINDING**: Pure paragraph chunking fails for entity fields | Investigation showed 0% recall for arrendador_* fields; all rank 9-12, not in top-5 | 2026-01-15 | Investigation |
| Gate 0 Decision: Proceed anyway (Option D) | Build prototype, measure partial improvement, learn from results | 2026-01-15 | Human |

---

## 11. Risk Mitigation

| Risk | Likelihood | Impact | Mitigation |
|------|------------|--------|------------|
| Embedding similarity doesn't correlate with relevance | Medium | High | Validate with recall@k analysis before building prototype |
| Paragraph splitting produces too many/few chunks | Low | Medium | Analyze LOI structure first |
| Jina model too slow for interactive use | Low | Low | Model is small (200M params), local inference |
| SLM fails to extract from correct chunk | Medium | Medium | This is current baseline problem; embedding narrows search space |

---

## 12. Appendix

### Ground Truth Documents
- `misuper_docs/LOI_ground_truth.json` — 31 scorable fields with expected values
- `misuper_docs/LOI_LT_MASAGUA.md` — Source document (extracted text)

### Existing Codebase Entry Points
| Component | Path | Reuse Potential |
|-----------|------|-----------------|
| Schema | `graph_extraction/schemas/minuta_schema.json` | Field names and descriptions |
| LLM Client | `graph_extraction/llm_client.py` | LLM call infrastructure |
| Scoring | `benchmark/score_experiment.py` | Ground truth comparison |
| Config | `graph_extraction/config.py` | YAML config pattern |

### Glossary
| Term | Definition |
|------|------------|
| Chunk | A paragraph from the document, stored with its embedding |
| Field embedding | Vector representation of a schema field's description |
| Recall@k | Percentage of fields where the correct chunk is in the top-k results |
| Sequential retrieval | Try chunks in order of similarity until value is found |
| Early exit | Stop trying more chunks once a value is extracted |

---

*This document is the single source of truth for Phase 07. All work starts here. When context is lost, start here.*
