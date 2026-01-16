# Phase 05 — LangGraph Reasoning Engine: Tasks

## Overview

Implementation breakdown for the **multi-sample extraction engine with SAT-style voting**. Tasks are organized into milestones with clear dependencies.

**Note**: PDF/OCR text extraction is **out of scope** for this phase. The graph receives pre-extracted document text as input (e.g., `misuper_docs/LOI_LT_MASAGUA.md`).

### Architecture Summary

```
Document Text → Initialize → Bulk Sample (N times) → Conflict Resolver
  (markdown)                        │                        │
                                    │               ┌────────┴────────┐
                                    │               ▼                 ▼
                                    │         Unanimous          Conflicting
                                    │         (accept)           (SAT question)
                                    │               │                 │
                                    │               └────────┬────────┘
                                    │                        ▼
                                    └───────────────► Finalizer → Output
```

---

## Orchestration Strategy

This phase is designed for **orchestrator + subagent execution**. The orchestrator (Claude) manages the overall goal while delegating implementation tasks to subagents.

### Orchestrator Responsibilities

1. **Context Management**: Ensure subagents have necessary context before starting tasks
2. **Goal Tracking**: Monitor progress against acceptance criteria
3. **Quality Gates**: Verify each milestone before proceeding to the next
4. **Research First**: Gather context before implementation tasks
5. **Double-Check**: Review subagent outputs for correctness and consistency

### Execution Pattern

For each milestone, follow this pattern:

```
┌─────────────────────────────────────────────────────────────┐
│                    MILESTONE EXECUTION                       │
├─────────────────────────────────────────────────────────────┤
│                                                              │
│  1. CONTEXT GATHERING (Orchestrator)                        │
│     ├── Read relevant existing code (poc/extractor.py, etc) │
│     ├── Review design.md for specifications                 │
│     └── Identify dependencies and interfaces                │
│                                                              │
│  2. TASK DELEGATION (Subagent)                              │
│     ├── Provide: context, specs, acceptance criteria        │
│     ├── Subagent implements the task                        │
│     └── Subagent returns: code, summary, any issues         │
│                                                              │
│  3. VERIFICATION (Orchestrator)                             │
│     ├── Review output against acceptance criteria           │
│     ├── Run tests if applicable                             │
│     ├── Check for consistency with existing codebase        │
│     └── If issues: iterate with subagent or fix directly    │
│                                                              │
│  4. INTEGRATION (Orchestrator)                              │
│     ├── Ensure new code integrates with existing            │
│     ├── Update any dependent files                          │
│     └── Mark milestone complete                             │
│                                                              │
└─────────────────────────────────────────────────────────────┘
```

### Subagent Task Delegation Format

When delegating to a subagent, provide:

```
TASK: [Clear task description]

CONTEXT FILES TO READ:
- [List of files the subagent should read first]

SPECIFICATIONS:
- [Key requirements from design.md]

ACCEPTANCE CRITERIA:
- [Specific, verifiable criteria]

OUTPUT EXPECTED:
- [What the subagent should return]

CONSTRAINTS:
- [Any limitations or patterns to follow]
```

### Parallelization Opportunities

Some tasks can be delegated in parallel:

| Parallel Group | Tasks |
|----------------|-------|
| **M1 Setup** | T1.1 (structure) ∥ T1.2 (deps) |
| **M1 Types** | T1.3 (state) ∥ T1.4 (config) ∥ T1.5 (loader) |
| **M2 Prompts** | T2.1 (YAML) ∥ T2.2 (LLM client) |
| **M3 Nodes** | T3.1 (resolver) ∥ T3.2 (SAT YAML) |
| **M5-7** | M5 (API) ∥ M6 (Benchmark) ∥ M7 (Docs) |

### Critical Context Files

Before starting any implementation, orchestrator should ensure familiarity with:

| File | Contains |
|------|----------|
| `poc/extractor.py` | Bulk extraction prompt pattern to reuse |
| `poc/api.py` | API patterns, endpoint structure |
| `development_phases/phase-05-*/design.md` | Full technical specifications |
| `development_phases/phase-05-*/requirements.md` | Acceptance criteria |
| `poc/schemas/minuta_schema.json` | Example schema structure |
| `misuper_docs/LOI_LT_MASAGUA.md` | Test document for validation |

### Quality Gates

Before marking a milestone complete, verify:

- [ ] All acceptance criteria met
- [ ] Code follows POC patterns (naming, structure)
- [ ] No hardcoded values that should be configurable
- [ ] Error handling present
- [ ] Type hints included
- [ ] Integration with existing code verified

---

## Milestone 1: Foundation Setup

**Goal**: Establish project structure, dependencies, state types, and YAML prompt loading.

### Orchestrator: Pre-Implementation Context

Before delegating, read and understand:
- [ ] `poc/` directory structure (for naming conventions)
- [ ] `design.md` Section: State Management (for state types)
- [ ] `design.md` Section: Node Implementations (for interfaces)

### Tasks

- [ ] **T1.1** Create directory structure
  ```
  graph_extraction/
  ├── __init__.py
  ├── graph.py           # LangGraph StateGraph definition
  ├── state.py           # State types (ExtractionState, FieldSamples, etc.)
  ├── config.py          # GraphConfig settings
  ├── nodes/
  │   ├── __init__.py
  │   ├── bulk_sampler.py        # Run bulk extraction N times
  │   ├── conflict_resolver.py   # Collapse values, detect conflicts, build SAT options
  │   ├── sat_disambiguator.py   # SAT-style multiple choice resolution
  │   └── finalizer.py           # Aggregate results, audit trail
  └── prompts/
      ├── __init__.py
      ├── loader.py              # YAML prompt loader with $placeholder substitution
      ├── bulk_extraction.yaml   # Reused from POC pattern
      └── sat_disambiguation.yaml # SAT-style question template
  ```
  **Depends on**: None

- [ ] **T1.2** Add dependencies to requirements.txt
  ```
  langgraph>=1.0.5
  langgraph-checkpoint>=3.0.1
  pyyaml>=6.0
  ```
  **Depends on**: None

- [ ] **T1.3** Define state types in `state.py`
  - `FieldSamples`: All samples for a field (samples, unique_values, is_unanimous)
  - `SATResult`: Result from SAT disambiguation (respuesta, confianza)
  - `ExtractionState`: Full graph state
  **Depends on**: T1.1

- [ ] **T1.4** Create configuration in `config.py`
  - `GraphConfig` pydantic settings
  - `n_samples` (default 3)
  - `llm_model`, `llm_temperature`
  **Depends on**: T1.1

- [ ] **T1.5** Implement YAML prompt loader in `prompts/loader.py`
  - Load YAML file
  - Substitute `$placeholder` with values from dict
  - Return formatted prompt string
  **Depends on**: T1.1

- [ ] **T1.6** Create minimal graph skeleton in `graph.py`
  - Empty StateGraph with START → END
  - Compile with MemorySaver checkpointer
  - Basic invoke test
  **Depends on**: T1.3, T1.4

### Acceptance

- [ ] Directory structure exists
- [ ] Dependencies install without error
- [ ] State types defined and importable
- [ ] Config loads from environment
- [ ] YAML loader works with $placeholder substitution
- [ ] Empty graph compiles and invokes

---

## Milestone 2: Bulk Sampling

**Goal**: Run bulk extraction N times and accumulate results per field.

### Orchestrator: Pre-Implementation Context

Before delegating, read and understand:
- [ ] `poc/extractor.py:build_extraction_prompt()` — **CRITICAL**: This is the prompt to reuse
- [ ] `poc/schemas/minuta_schema.json` — Schema structure with x-extraction config
- [ ] `design.md` Section: Node 2: Bulk Sampler

### Orchestrator: Verification Checklist

After subagent completes:
- [ ] YAML prompt matches POC pattern (compare side-by-side)
- [ ] Placeholders correctly substituted
- [ ] N extractions actually run (not just 1)
- [ ] Test with real document produces reasonable output

### Tasks

- [ ] **T2.1** Create bulk extraction YAML prompt
  - `prompts/bulk_extraction.yaml`
  - **Reuse pattern from `poc/extractor.py:build_extraction_prompt()`** (Decision 2026-01-07)
  - Placeholders: `$document_text`, `$fields_text`, `$locale`, `$doc_type`, `$exclude_text`, `$notes_text`
  **Depends on**: T1.5

- [ ] **T2.2** Implement LLM client wrapper
  - OpenAI-compatible client setup
  - vLLM structured output via `guided_json`
  - Configurable model and temperature
  **Depends on**: T1.4

- [ ] **T2.3** Implement `bulk_sampler.py`
  - Run extraction N times (N from config)
  - Accumulate results per field
  - Collapse identical values to get unique_values
  - Mark fields as unanimous or conflicting
  **Depends on**: T2.1, T2.2

- [ ] **T2.4** Add bulk_sample node to graph
  - Wire: START → initialize → bulk_sample
  **Depends on**: T2.3

- [ ] **T2.5** Test bulk sampling
  - Run on `misuper_docs/LOI_LT_MASAGUA.md`
  - Verify N extractions executed
  - Verify per-field accumulation works
  **Depends on**: T2.4

### Acceptance

- [ ] Bulk extraction prompt in YAML with $placeholders
- [ ] N extractions run successfully
- [ ] Field samples accumulated correctly
- [ ] Identical values collapsed

---

## Milestone 3: Conflict Resolution + SAT Disambiguation

**Goal**: Detect conflicts and resolve via SAT-style multiple choice questions.

### Orchestrator: Pre-Implementation Context

Before delegating, read and understand:
- [ ] `design.md` Section: Node 3: Conflict Resolver — option generation logic
- [ ] `design.md` Section: Node 4: SAT Disambiguator — prompt format
- [ ] `requirements.md` Section: Feature B: SAT-Style Disambiguation — the exact wording

### Orchestrator: Verification Checklist

After subagent completes:
- [ ] SAT question uses exact wording: "más precisa y completa"
- [ ] Options include unique values + "Ninguna" only (NO combinations, NO "Todas")
- [ ] All-null fields are skipped correctly
- [ ] JSON response parsing works
- [ ] Test with intentionally conflicting data

### Tasks

- [ ] **T3.1** Implement `conflict_resolver.py`
  - Identify unanimous fields (1 unique value)
  - Identify conflicting fields (>1 unique values)
  - Skip fields where all samples are null (field absent from document)
  - Build SAT options for conflicting fields:
    - Each unique value (A, B, C...)
    - "Ninguna de las anteriores" as final option
    - **No combinations or "Todas"** — wording handles this
  **Depends on**: T2.4

- [ ] **T3.2** Create SAT disambiguation YAML prompt
  - `prompts/sat_disambiguation.yaml`
  - Question: "¿Cuál de las siguientes opciones representa de manera **más precisa y completa**..."
  - Placeholders: `$document_text`, `$field_name`, `$field_description`, `$options_formatted`
  - Response format: `{"respuesta": "<letra>", "confianza": 0.0-1.0}`
  **Depends on**: T1.5

- [ ] **T3.3** Implement `sat_disambiguator.py`
  - For each conflicting field:
    - Load SAT prompt from YAML
    - Call LLM with structured JSON output
    - Parse response (respuesta, confianza)
  **Depends on**: T3.1, T3.2

- [ ] **T3.4** Add conflict_resolver and sat_disambiguator nodes to graph
  - Wire: bulk_sample → resolve_conflicts
  - Conditional: if conflicts → disambiguate_sat → finalize
  - Conditional: if no conflicts → finalize
  **Depends on**: T3.1, T3.3

- [ ] **T3.5** Test SAT disambiguation
  - Create test with intentional conflicts
  - Verify SAT options generated correctly (values + "Ninguna" only)
  - Verify LLM resolves conflicts
  - Verify "Ninguna" returns null
  - Verify all-null fields are skipped
  **Depends on**: T3.4

### Acceptance

- [ ] Conflicts detected correctly
- [ ] All-null fields skipped (field absent)
- [ ] SAT options include unique values + "Ninguna" only
- [ ] LLM returns valid JSON with respuesta and confianza
- [ ] Conflicts resolved to single value

---

## Milestone 4: Finalization + Output

**Goal**: Aggregate results and produce final output with audit trail.

### Orchestrator: Pre-Implementation Context

Before delegating, read and understand:
- [ ] `design.md` Section: Node 5: Finalizer — aggregation logic
- [ ] `design.md` Section: `resolve_sat_answer()` — letter-to-value mapping

### Orchestrator: Verification Checklist

After subagent completes:
- [ ] End-to-end test passes on real document
- [ ] Audit trail contains all expected fields
- [ ] Confidence scores are present for all fields
- [ ] Unanimous fields have confidence = 1.0

### Tasks

- [ ] **T4.1** Implement `finalizer.py`
  - For unanimous fields: use single unique value, confidence = 1.0
  - For disambiguated fields: use SAT result, confidence from LLM
  - For "Ninguna" selections: null value
  - Build audit trail with all samples and disambiguation info
  **Depends on**: T3.4

- [ ] **T4.2** Implement `resolve_sat_answer()` helper
  - Map SAT letter to actual value (A → first unique value, etc.)
  - Handle "Ninguna" → return null
  - **No combinations or "Todas" to handle** (simplified)
  **Depends on**: T4.1

- [ ] **T4.3** Add finalize node to graph
  - Wire: disambiguate_sat → finalize
  - Wire: resolve_conflicts → finalize (when no conflicts)
  - Wire: finalize → END
  **Depends on**: T4.1

- [ ] **T4.4** Test end-to-end extraction
  - Run full graph on `misuper_docs/LOI_LT_MASAGUA.md`
  - Verify extracted_data complete
  - Verify confidence_scores present
  - Verify audit_trail correct
  **Depends on**: T4.3

### Acceptance

- [ ] All fields have final values
- [ ] Confidence scores reflect LLM response
- [ ] Audit trail shows samples and disambiguation

---

## Milestone 5: API Integration

**Goal**: Expose graph extraction via new API endpoint.

### Orchestrator: Pre-Implementation Context

Before delegating, read and understand:
- [ ] `poc/api.py` — Existing endpoint patterns (structure, error handling, response models)
- [ ] `requirements.md` Section: API Contracts

### Orchestrator: Verification Checklist

After subagent completes:
- [ ] Endpoint follows same patterns as existing `/extract` endpoint
- [ ] Response model matches specification
- [ ] Error handling present (timeout, validation)
- [ ] Test via curl works

### Tasks

- [ ] **T5.1** Add `/extract-graph` endpoint to `api.py`
  - Accept document text and schema
  - Call graph.invoke()
  - Return GraphExtractionResponse
  **Depends on**: T4.3

- [ ] **T5.2** Define response models
  - `GraphExtractionResponse`: extracted_data, confidence_scores, conflicts_resolved, metrics, audit_trail
  **Depends on**: T5.1

- [ ] **T5.3** Add error handling
  - Timeout handling
  - Checkpoint recovery
  - User-friendly error messages
  **Depends on**: T5.1

- [ ] **T5.4** Test API endpoint
  - Test via TestClient
  - Test via curl/httpie
  - Verify response format
  **Depends on**: T5.1, T5.2, T5.3

### Acceptance

- [ ] Endpoint accepts document_text + schema
- [ ] Returns structured response with confidence
- [ ] Errors handled gracefully

---

## Milestone 6: Benchmark Integration

**Goal**: Compare graph extraction to single-pass baseline.

### Orchestrator: Pre-Implementation Context

Before delegating, read and understand:
- [ ] `benchmark/` directory if it exists — existing benchmark patterns
- [ ] Ground truth data for `LOI_LT_MASAGUA.md` if available

### Orchestrator: Verification Checklist

After subagent completes:
- [ ] Benchmark runs without error
- [ ] Accuracy metrics are computed correctly
- [ ] Comparison with baseline is meaningful
- [ ] Results documented

### Tasks

- [ ] **T6.1** Create `GraphExtractionBenchmark` class
  - Inherit from ExtractionBenchmark
  - Use graph instead of single-pass
  - Same accuracy scoring
  **Depends on**: T4.3

- [ ] **T6.2** Add graph benchmark to runner
  - Add --use-graph flag
  - Run same test docs
  - Output comparison metrics
  **Depends on**: T6.1

- [ ] **T6.3** Run comparative benchmark
  - Test with Phase 4 winners: qwen3-4b (primary), llama32-3b, qwen3-8b-AWQ
  - Compare accuracy: graph vs single-pass
  - Compare time: graph vs single-pass
  **Depends on**: T6.2

- [ ] **T6.4** Document benchmark results
  - Create results summary
  - Identify improvement areas
  - Recommend next optimizations
  **Depends on**: T6.3

### Acceptance

- [ ] Graph benchmark runs same as single-pass
- [ ] Accuracy comparison shows improvement
- [ ] Results documented

---

## Milestone 7: Documentation and Cleanup

**Goal**: Complete documentation and code quality.

### Orchestrator: Pre-Implementation Context

Before delegating, read and understand:
- [ ] All implemented code in `graph_extraction/`
- [ ] Existing documentation patterns in `poc/`

### Orchestrator: Verification Checklist

After subagent completes:
- [ ] README is clear and accurate
- [ ] All public functions have docstrings
- [ ] Type hints are present
- [ ] No debug/test code left in production files

### Tasks

- [ ] **T7.1** Add docstrings to all modules
  - Module-level docstrings
  - Function docstrings with examples
  **Depends on**: All previous

- [ ] **T7.2** Create usage documentation
  - README for graph_extraction/
  - Configuration guide
  - YAML prompt format guide
  **Depends on**: T7.1

- [ ] **T7.3** Add type hints throughout
  - Full typing for all functions
  - mypy compliance
  **Depends on**: T7.1

- [ ] **T7.4** Final code review
  - Remove debug code
  - Consistent formatting
  - No security issues
  **Depends on**: T7.1, T7.2, T7.3

### Acceptance

- [ ] All code documented
- [ ] Usage guide complete
- [ ] Code passes linting

---

## Task Dependencies Visualization

```
M1 (Foundation) ──▶ M2 (Bulk Sampling)
                          │
                          ▼
                    M3 (Conflict + SAT)
                          │
                          ▼
                    M4 (Finalize)
                          │
       ┌──────────────────┼──────────────────┐
       ▼                  ▼                  ▼
  M5 (API)          M6 (Benchmark)      M7 (Docs)
```

**Note**: Text extraction (PDF/OCR → markdown) is deferred. Graph receives pre-extracted text.

---

## Suggested Implementation Order

### Phase 5.1: MVP (Bulk + SAT)
1. M1: Foundation Setup
2. M2: Bulk Sampling
3. M3: Conflict Resolution + SAT Disambiguation
4. M4: Finalization
5. **Test**: Full extraction on `LOI_LT_MASAGUA.md`

### Phase 5.2: Production Readiness
1. M5: API Integration
2. M6: Benchmark Integration
3. M7: Documentation
4. **Deliver**: Ready for integration

---

## Risk Mitigation Tasks

| Risk | Mitigation Task |
|------|-----------------|
| LangGraph learning curve | T1.6: Start with minimal skeleton |
| SAT options explosion | T3.1: Collapse identical values first |
| SAT answer parsing | T4.2: Explicit resolve_sat_answer() testing |
| Performance regression | T6.3: Comparative benchmark |
| vLLM compatibility | T2.5: Early bulk sampling test |

---

## Open Implementation Questions

| Question | To Decide During Implementation |
|----------|--------------------------------|
| Exact SAT prompt wording | Test variations, measure accuracy |
| How to handle "Todas" selection | Concatenate with separator? |
| What if all samples are null? | Return null with confidence 0? |
| YAML prompt escaping | How to handle special chars in $placeholders? |

---

## Notes

- **Checkpoint**: After each milestone, review progress and adjust
- **Testing**: Write tests alongside implementation, not after
- **Documentation**: Update design.md if architecture changes
- **Performance**: Profile after M4 to identify bottlenecks
