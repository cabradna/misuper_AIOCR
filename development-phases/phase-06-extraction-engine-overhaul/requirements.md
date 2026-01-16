# Phase 06 — Extraction Engine Overhaul: Requirements

## Metadata

- **Phase ID**: `phase-06-extraction-engine-overhaul`
- **Owner**: Claude (Orchestrator)
- **Services/Areas**: `graph_extraction/`
- **Target**: Fix broken Layer 2, add logging, consolidate code
- **Stakeholders**: R&D (primary user of extraction experiments)

## Objectives

1. **Fix Layer 2 passage extraction** — Currently returns null for all fields
2. **Add logging infrastructure** — Enable debugging and metrics collection
3. **Consolidate duplicate code** — Single schema, single normalization module
4. **Enable experiment repeatability** — Clean runner with consistent output

### Measurable Success Criteria

| Criterion | Metric | Target |
|-----------|--------|--------|
| Layer 2 functionality | Non-null field count | > 0 fields |
| Logging coverage | LLM calls logged | 100% |
| Code consolidation | Normalize implementations | 1 |
| Code consolidation | Schema files | 1 |
| Experiment repeatability | 2.1 re-run success | Pass |

---

## Scope Definition

### In Scope

- Investigate Layer 2 failure with diagnostic logging
- Simplify Layer 2 implementation (remove unnecessary wrappers)
- Add guided_json output enforcement
- Add stdlib logging to `llm_client.py` and all node files
- Consolidate schemas to `graph_extraction/schemas/`
- Consolidate normalization to single module
- YAML-based configuration
- Repeat Experiment 2.1
- Design Experiment 2.1.1 (Layer 2 isolation)

### Out of Scope (Future Phases)

- Modifications to `poc/` directory
- New model evaluation
- VLM experiments (Series 3)
- Production deployment
- API endpoint changes
- Response validation (ISSUE-007 — defer)

---

## User Stories

### US-1: R&D Engineer Running Dual-Layer Experiments

**As an** R&D engineer,
**I want** Layer 2 passage extraction to return actual values,
**So that** I can run dual-layer experiments and compare fusion strategies.

**Acceptance**: Layer 2 returns non-null values for at least some fields when run on LOI document.

### US-2: R&D Engineer Debugging Extraction Failures

**As an** R&D engineer,
**I want** all LLM calls logged with request/response/timing,
**So that** I can debug why specific fields fail to extract.

**Acceptance**: Running any extraction produces logs showing prompt sent, response received, and time taken.

### US-3: Developer Understanding the Codebase

**As a** developer,
**I want** a single source of truth for schemas and normalization,
**So that** I don't have to guess which implementation is correct.

**Acceptance**: Only one `minuta_schema.json` exists. Only one `normalize_value()` function exists.

### US-4: R&D Engineer Iterating on Parameters

**As an** R&D engineer,
**I want** all tunable parameters in a single YAML config file,
**So that** I can quickly adjust settings without code changes.

**Acceptance**: Changing `n_samples`, `temperature`, or thresholds requires only YAML edits.

---

## Acceptance Criteria (EARS Format)

### REQ-01: Layer 2 Returns Values

```
WHEN Layer 2 passage extraction is run
THE SYSTEM SHALL return non-null values for at least some fields
WHERE the implementation is simple and direct (no unnecessary wrappers)
WHERE output schema is enforced via guided_json
```

**Rationale**: ISSUE-003 — Layer 2 returns null for ALL fields. Root cause unknown, requires investigation.

**Verification**:
1. Add diagnostic logging to trace execution
2. Identify root cause from log evidence
3. Simplify implementation (remove mini-schema, add guided_json)
4. Run extraction; verify non-null output for at least some fields

### REQ-02: Logging for LLM Calls

```
WHEN an LLM call is made via call_llm() or call_llm_json()
THE SYSTEM SHALL log the following at DEBUG level:
  - Prompt text (truncated to 500 chars if longer)
  - Model name
  - Temperature
  - Response text (truncated to 500 chars if longer)
  - Time taken in milliseconds
WHERE logs use stdlib logging with logger name "graph_extraction.llm"
```

**Rationale**: ISSUE-001 — No logging infrastructure exists.

**Verification**:
1. Set log level to DEBUG
2. Run extraction
3. Verify log output contains all specified fields

### REQ-03: Logging for Node Execution

```
WHEN a graph node is entered or exited
THE SYSTEM SHALL log at INFO level:
  - Node name
  - Entry/exit status
  - Key state changes (field count, conflict count, etc.)
WHERE logs use stdlib logging with logger name "graph_extraction.nodes"
```

**Rationale**: Need visibility into graph flow for debugging.

**Verification**:
1. Run extraction with INFO logging
2. Verify node entry/exit visible in logs
3. Verify key metrics logged (e.g., "bulk_sample: extracted 31 fields")

### REQ-04: Single Schema Source of Truth

```
WHEN schema loading is required anywhere in graph_extraction
THE SYSTEM SHALL load from graph_extraction/schemas/minuta_schema.json
WHERE this is the ONLY copy of the schema in the module
```

**Rationale**: ISSUE-002 — Duplicate divergent schemas cause confusion.

**Verification**:
1. Search for `minuta_schema.json` in graph_extraction/
2. Only one file exists
3. All code paths reference this single file

### REQ-05: Single Normalization Module

```
WHEN value normalization is needed for comparison or deduplication
THE SYSTEM SHALL use graph_extraction/utils/normalize.py
WHERE normalize_value() is the single implementation
```

**Rationale**: ISSUE-005 — 4 different implementations exist.

**Verification**:
1. Search for `normalize` function definitions in graph_extraction/
2. Only one implementation exists
3. All callers import from utils/normalize.py

### REQ-06: YAML Configuration

```
WHEN graph extraction is initialized
THE SYSTEM SHALL load configuration from a YAML file
WHERE the file contains:
  - LLM settings (model, temperature, max_tokens, base_url)
  - Graph settings (n_samples)
  - Passage retrieval settings (cluster_threshold, passage_window)
```

**Rationale**: D3 decision — YAML for faster iteration and readability.

**Verification**:
1. Config file exists at `graph_extraction/config.yaml`
2. All tunable parameters present
3. Changing YAML values affects extraction behavior

### REQ-07: No Dead Code

```
WHEN a parameter is passed to a function
THE SYSTEM SHALL use that parameter in the function body
WHERE unused parameters are removed or the functionality is implemented
```

**Rationale**: ISSUE-003 — `extraction_config` was passed but never used.

**Verification**:
1. For each function, verify all parameters are used
2. No `extraction_config`-style dead code paths
3. Code review checklist includes "all parameters used"

### REQ-08: Experiment 2.1 Repeatability

```
WHEN Experiment 2.1 (dual-layer with null handling) is re-run
THE SYSTEM SHALL produce results where:
  - Layer 1 returns values (as before)
  - Layer 2 returns non-null values for at least some fields
  - Results are logged with timing and field counts
```

**Rationale**: Validate Layer 2 fix works in context.

**Verification**:
1. Run Experiment 2.1 script
2. Check Layer 2 results are not all null
3. Compare to Phase 05 baseline

---

## Non-Functional Requirements

### NFR-01: Performance

- Logging overhead: < 1% of total extraction time
- Config loading: < 100ms at startup

### NFR-02: Maintainability

- All public functions have docstrings
- Logging format is consistent across modules
- Config file is documented with comments

### NFR-03: Debuggability

- DEBUG level logs show full prompt/response (truncated)
- INFO level logs show graph flow without overwhelming detail
- ERROR level logs show stack traces

---

## Validation and Testing Requirements

### Pre-Implementation Validation

For each milestone, before coding:
- [ ] Codebase search for existing implementations
- [ ] Side-by-side comparison of affected files
- [ ] List all changes required

### Post-Implementation Validation

For each milestone, after coding:
- [ ] All code paths tested (not just written)
- [ ] No dead code added
- [ ] All parameters used
- [ ] Logging verified with sample run
- [ ] Evidence documented (logs, screenshots, test output)

### Experiment Validation

- [ ] Experiment 2.1 re-run produces Layer 2 values
- [ ] Results logged and comparable to baseline
- [ ] Experiment 2.1.1 can be designed

---

## Files Affected

### New Files

| File | Purpose |
|------|---------|
| `graph_extraction/config.yaml` | YAML configuration file |
| `graph_extraction/utils/__init__.py` | Utils package |
| `graph_extraction/utils/normalize.py` | Single normalization module |

### Modified Files

| File | Change |
|------|--------|
| `graph_extraction/llm_client.py` | Add logging, add guided_json support |
| `graph_extraction/config.py` | Load from YAML |
| `graph_extraction/nodes/passage_sampler.py` | Add logging, simplify implementation |
| `graph_extraction/nodes/*.py` | Add logging, use single normalize |

### Deleted/Consolidated

| Action | Files |
|--------|-------|
| Consolidate | Duplicate normalize_value() implementations |
| Keep single | `graph_extraction/schemas/minuta_schema.json` |

---

## Decision Log

| Date | Decision | Rationale |
|------|----------|-----------|
| 2026-01-13 | D1: Schema in graph_extraction/ | Fresh copy, don't touch POC |
| 2026-01-13 | D2: stdlib logging | Lightweight, no dependencies |
| 2026-01-13 | D3: YAML config | Faster iteration, more readable |
| 2026-01-13 | D4: Keep dual-layer | Orthogonal failure modes |
| 2026-01-13 | D5: Keep SAT disambiguation | Already built, just needs L2 to work |
