# Phase 07 — Semantic Field Mapping: Milestone-Driven Tasks

Reference: `development-phases/spec-driven-methodology.md`

## Owner and Scope
- **Owner**: Human (research direction) + Claude (implementation)
- **Areas**: New `src/` directory
- **Scope**: Prototype only — no production deployment

## Implementation Approach

**Milestones**:
1. **M1: Infrastructure** — Directory setup, dependencies, basic chunking
2. **M2: Embeddings** — Jina model integration, similarity search
3. **M3: Extraction Pipeline** — Sequential retrieval + LLM extraction
4. **M4: Evaluation** — Accuracy measurement, recall@k analysis, recommendation

---

## Core Development Values

| Value | Enforcement Point |
|-------|------------------|
| **Synergy** | Pre-Implementation Gate — What can we reuse? |
| **No Duplication** | Pre-Implementation Gate — Codebase search required |
| **Precision** | Pre-Implementation Gate — Scope matches design exactly |
| **No Overengineering** | Pre-Implementation Gate — Minimal viable approach |
| **Reliability** | Post-Implementation Gate — Tests pass, errors handled |
| **Accuracy** | Post-Implementation Gate — Matches requirements |
| **No Bloat** | Post-Implementation Gate — No dead/speculative code |

---

## PHASE 0: Foundation

### 0.1 Create Directory Structure
- [ ] Create `src/` directory at project root
- [ ] Create `src/embedding_extractor/` package
- [ ] Create `src/embedding_extractor/__init__.py`
- [ ] Create `src/embedding_extractor/prompts/` directory

**Success Criteria**: Directories exist, Python package importable

---

### 0.2 Install Dependencies
- [ ] Add `sentence-transformers` to project dependencies
- [ ] Verify Jina model can be downloaded
- [ ] Document any additional dependencies needed

**Success Criteria**: `from sentence_transformers import SentenceTransformer` works

---

## MILESTONE 1: Infrastructure

### 🔬 Pre-Implementation Research

**Purpose**: Validate assumptions before building

#### Research Questions
1. **Current State**: What exists in codebase for reuse?
   - Schema loading: `graph_extraction/schemas/minuta_schema.json`
   - LLM client pattern: `graph_extraction/llm_client.py`
   - Config pattern: `graph_extraction/config.py`
2. **Reuse Opportunities**:
   - Can copy config.py pattern
   - Can reference schema directly (don't duplicate)
3. **Duplication Check**:
   - Searched for: `split.*paragraph`, `chunk.*document`
   - Found: None in existing codebase
   - Decision: Build new
4. **Assumption Drift**: None yet (first milestone)

---

### ✅ Pre-Implementation Gate

- [ ] **Synergy**: Identified reuse from existing config/schema patterns
- [ ] **No Duplication**: Codebase search completed
- [ ] **Precision**: Scope is chunker + config only
- [ ] **No Overengineering**: Simple paragraph split on `\n\n`

**Gate Passed**: [ ] Yes — Date: __________ | Approved by: __________

---

### 1.1 Implement Chunker
- [ ] Create `src/embedding_extractor/chunker.py`
- [ ] Implement `split_paragraphs(text: str) -> list[str]`
- [ ] Handle edge cases: empty input, single paragraph, excess whitespace

**Success Criteria**: Unit tests pass for chunker

---

### 1.2 Create Configuration
- [ ] Create `src/config.yaml`
- [ ] Define LLM settings (base_url, model, temperature)
- [ ] Define paths (schema, document, ground_truth)
- [ ] Define retrieval settings (max_attempts: 3)

**Success Criteria**: Config file loads without error

---

### 1.3 Analyze LOI Document Structure
- [ ] Load `misuper_docs/LOI_LT_MASAGUA.md`
- [ ] Split into paragraphs
- [ ] Document: paragraph count, avg length, structure observations
- [ ] Update INVESTIGATION-FINDINGS.md with results

**Success Criteria**: Document structure understood and documented

---

### ✅ Post-Implementation Gate

- [ ] **Reliability**: Chunker handles all edge cases
- [ ] **Accuracy**: Paragraphs match document structure
- [ ] **No Bloat**: Only chunker and config, nothing extra

**Gate Passed**: [ ] Yes — Date: __________ | Verified by: __________

---

## MILESTONE 2: Embeddings

### 🔬 Pre-Implementation Research

#### Research Questions
1. **Current State**: M1 complete, chunker working
2. **Reuse Opportunities**: Chunker from M1
3. **Pattern Compliance**: Follow config.yaml pattern from M1
4. **Duplication Check**:
   - Searched for: `sentence_transformer`, `jina`, `embedding`
   - Found: None in existing codebase
   - Decision: Build new
5. **Assumption Drift**: Validate Jina model works

---

### ✅ Pre-Implementation Gate

- [ ] **Synergy**: Using config pattern from M1
- [ ] **No Duplication**: No existing embedding code
- [ ] **Precision**: Scope is embedding model wrapper only
- [ ] **No Overengineering**: Thin wrapper around SentenceTransformer

**Gate Passed**: [ ] Yes — Date: __________ | Approved by: __________

---

### 2.1 Implement EmbeddingModel Class
- [ ] Create `src/embedding_extractor/embeddings.py`
- [ ] Implement model loading with `trust_remote_code=True`
- [ ] Implement `encode(texts) -> np.ndarray`
- [ ] Implement `similarity(query, corpus) -> np.ndarray`

**Success Criteria**: Can encode text and compute similarity

---

### 2.2 Test Jina Model
- [ ] Verify model loads successfully
- [ ] Measure embedding dimension
- [ ] Measure encoding latency
- [ ] Test with Spanish legal text samples
- [ ] Update INVESTIGATION-FINDINGS.md

**Success Criteria**: Model works for Spanish text, latency acceptable

---

### 2.3 Implement ChunkRetriever
- [ ] Create `src/embedding_extractor/retriever.py`
- [ ] Implement `RankedChunk` dataclass
- [ ] Implement `rank_by_similarity()`
- [ ] Implement `get_top_k(k)`

**Success Criteria**: Can retrieve top-k chunks by similarity

---

### 2.4 Compute Initial Similarity Scores
- [ ] Embed all LOI paragraphs
- [ ] Embed all field descriptions from schema
- [ ] Compute similarity matrix
- [ ] Identify: do relevant paragraphs score highest?
- [ ] Update INVESTIGATION-FINDINGS.md

**Success Criteria**: Similarity correlates with relevance (visual inspection)

---

### ✅ Post-Implementation Gate

- [ ] **Reliability**: Embedding model loads, encodes, computes similarity
- [ ] **Accuracy**: Similarity scores look reasonable
- [ ] **No Bloat**: Only EmbeddingModel and ChunkRetriever

**Gate Passed**: [ ] Yes — Date: __________ | Verified by: __________

---

## MILESTONE 3: Extraction Pipeline

### 🔬 Pre-Implementation Research

#### Research Questions
1. **Current State**: Chunker + Embeddings + Retriever working
2. **Reuse Opportunities**: All M1/M2 components
3. **Pattern Compliance**: Follow existing LLM prompt patterns
4. **Duplication Check**:
   - Searched for: `extract.*field`, `llm.*call`
   - Found: `graph_extraction/llm_client.py` — can adapt pattern
   - Decision: Adapt LLM client pattern, don't import directly
5. **Assumption Drift**: None

---

### ✅ Pre-Implementation Gate

- [ ] **Synergy**: Reusing all M1/M2 components
- [ ] **No Duplication**: Adapting LLM pattern (not duplicating)
- [ ] **Precision**: Scope is extraction orchestration only
- [ ] **No Overengineering**: Simple sequential loop

**Gate Passed**: [ ] Yes — Date: __________ | Approved by: __________

---

### 3.1 Create Prompt Template
- [ ] Create `src/embedding_extractor/prompts/extract_field.yaml`
- [ ] Spanish prompt with field, description, chunk placeholders
- [ ] Instruction to return value or "null"

**Success Criteria**: Prompt template loads and substitutes correctly

---

### 3.2 Implement LLM Integration
- [ ] Add LLM client initialization to extractor
- [ ] Implement `_llm_extract(field_name, description, chunk_text)`
- [ ] Implement `_parse_result()` for null handling
- [ ] Add logging for LLM calls

**Success Criteria**: Can call LLM and parse results

---

### 3.3 Implement SemanticExtractor Class
- [ ] Create `src/embedding_extractor/extractor.py`
- [ ] Implement `extract(document_text, schema)` main method
- [ ] Implement `_extract_field()` with sequential retrieval
- [ ] Add logging throughout pipeline

**Success Criteria**: Full extraction returns dict of values

---

### 3.4 Create CLI Entry Point
- [ ] Create `src/run_extraction.py`
- [ ] Load document, schema, config
- [ ] Run extraction
- [ ] Output results as JSON

**Success Criteria**: `python src/run_extraction.py` produces output

---

### ✅ Post-Implementation Gate

- [ ] **Reliability**: Pipeline runs end-to-end without errors
- [ ] **Accuracy**: Returns values for some fields
- [ ] **No Bloat**: Only necessary orchestration code

**Gate Passed**: [ ] Yes — Date: __________ | Verified by: __________

---

## MILESTONE 4: Evaluation

### 🔬 Pre-Implementation Research

#### Research Questions
1. **Current State**: Full pipeline working
2. **Reuse Opportunities**:
   - Scoring logic from `benchmark/score_experiment.py`
   - Ground truth from `misuper_docs/LOI_ground_truth.json`
3. **Pattern Compliance**: Match existing benchmark output format
4. **Duplication Check**:
   - Searched for: `score.*accuracy`, `recall`
   - Found: `benchmark/score_experiment.py` — can reuse scoring logic
   - Decision: Import and reuse scoring
5. **Assumption Drift**: None

---

### ✅ Pre-Implementation Gate

- [ ] **Synergy**: Reusing existing scoring infrastructure
- [ ] **No Duplication**: Importing scorer, not rewriting
- [ ] **Precision**: Scope is evaluation metrics only
- [ ] **No Overengineering**: Standard accuracy + recall metrics

**Gate Passed**: [ ] Yes — Date: __________ | Approved by: __________

---

### 4.1 Run Full Extraction
- [ ] Extract all 43 fields from LOI document
- [ ] Save results to JSON file
- [ ] Log extraction statistics (time, attempts per field)

**Success Criteria**: Complete extraction results saved

---

### 4.2 Compute Accuracy vs Baseline
- [ ] Load ground truth
- [ ] Compare extracted values to expected
- [ ] Compute accuracy (correct / scorable)
- [ ] Compare to 54.8% Layer 2 baseline
- [ ] Document results

**Success Criteria**: Accuracy number computed and compared

---

### 4.3 Compute Recall@k
- [ ] For each field, track which rank (1, 2, 3) found the value
- [ ] Compute recall@1, recall@3, recall@5
- [ ] Validate/invalidate hypothesis about top-1 insufficiency
- [ ] Document recall metrics

**Success Criteria**: Recall@k metrics computed

---

### 4.4 Analyze Entity Disambiguation
- [ ] Specifically check arrendador vs arrendatario fields
- [ ] Did embedding approach reduce entity confusion?
- [ ] Document findings

**Success Criteria**: Entity confusion analysis complete

---

### 4.5 Write Recommendation
- [ ] Summarize accuracy results
- [ ] Summarize recall analysis
- [ ] Summarize entity disambiguation findings
- [ ] Recommend: adopt / iterate / abandon
- [ ] Update phase_plan.md with recommendation

**Success Criteria**: Clear recommendation documented

---

### ✅ Post-Implementation Gate

- [ ] **Reliability**: All metrics computed correctly
- [ ] **Accuracy**: Results reproducible
- [ ] **No Bloat**: Only evaluation code needed

**Gate Passed**: [ ] Yes — Date: __________ | Verified by: __________

---

## Phase Completion

- [ ] All milestone Post-Implementation Gates passed
- [ ] Accuracy comparison documented
- [ ] Recall@k analysis documented
- [ ] Recommendation written
- [ ] Update `phases-status.md` — change status to `done`
- [ ] Write final Handoff Summary in `phase_plan.md`

**Phase Complete**: [ ] Yes — Date: __________ | Approved by: __________

---

## Task Dependencies Summary

### Critical Path
```
M1 (Infrastructure) → M2 (Embeddings) → M3 (Extraction) → M4 (Evaluation)
```

### Parallel Opportunities
- 1.1 (Chunker) and 1.2 (Config) can be parallel
- 2.1 (EmbeddingModel) and 2.3 (Retriever) can be parallel after model test

---

## Notes

- This is an experimental prototype — failure is acceptable
- Primary goal is learning: does embedding approach work?
- Keep code simple and well-logged for analysis
- Don't optimize prematurely — get it working first

---

*This document defines implementation steps. Follow pre/post gates for each milestone.*
