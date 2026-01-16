# Phase 06 — Extraction Engine Overhaul: Context and Rationale

## Purpose

- **Primary**: Rebuild the extraction engine to fix broken Layer 2 passage extraction and establish clean, maintainable code for R&D iteration
- **Secondary**: Introduce logging infrastructure, consolidate duplicate code, and enable repeatable experiments
- **Broader roadmap**: This phase cleans up the technical debt from Phase 05 so that future experiments (VLM, hybrid approaches) can be conducted on a solid foundation

## Summary of the Problem

### What's Broken

| Problem | Impact |
|---------|--------|
| Layer 2 returns null for ALL fields | Dual-layer architecture is 50% non-functional |
| No logging infrastructure | Cannot debug extraction failures or collect metrics |
| Duplicate schemas (poc/ vs graph_extraction/) | Confusion about source of truth, divergent field counts |
| 4 different normalize_value() implementations | Inconsistent comparison behavior across modules |
| Dead code paths | `extraction_config` passed but never used in passage extraction |

### Root Cause

The Phase 05 implementation was lazy:
1. `passage_extraction.yaml` was created without all the placeholders that `bulk_extraction.yaml` has
2. The code passed `extraction_config` to `build_passage_prompt()` but the prompt template never used it
3. No tests were run to verify Layer 2 actually worked
4. No logging meant failures were invisible

### User Pain Points

- Cannot run dual-layer experiments because Layer 2 is broken
- Cannot debug why extractions fail (no logs)
- Cannot trust which schema is correct
- Code is messy and hard to iterate on

## How We Got Here

### Phase 05: LangGraph Reasoning Engine

**Goal**: Build a multi-sample extraction engine with SAT-style disambiguation for conflicts.

**What was delivered**:
- LangGraph StateGraph architecture (working)
- YAML prompt template system (working)
- Layer 1 bulk extraction at 74.2% accuracy (working)
- Layer 2 passage extraction (BROKEN — returns null for all fields)
- SAT disambiguation node (built but never triggered because no conflicts)

**What went wrong**:
- Methodology gates were skipped
- No pre-implementation research before each milestone
- No testing to verify components worked
- Dead code was written and never caught

### Experiment 2.1 Findings

The dual-layer experiment was designed to test Layer 1 + Layer 2 fusion. Results:
- Layer 1: Returned values (working)
- Layer 2: Returned null for ALL fields (broken)
- Root cause: `passage_extraction.yaml` missing critical placeholders (`$locale`, `$doc_context`, `$exclude_text`, `$notes_text`)

## Why Now

1. **Cannot proceed with experiments**: Series 2 (dual-layer) is blocked by broken Layer 2
2. **Technical debt compounding**: The longer we wait, the more code gets written on a broken foundation
3. **R&D velocity**: Need clean, debuggable code to iterate quickly on extraction strategies
4. **Methodology enforcement**: Phase 05 failures demonstrate the cost of skipping gates — this phase establishes the pattern for future work

## Current Codebase Context

### Extraction Engine Structure

```
graph_extraction/
├── __init__.py
├── config.py              # GraphConfig pydantic settings
├── state.py               # ExtractionState TypedDict (17 optional fields)
├── llm_client.py          # LLM wrapper (no logging)
├── graph.py               # LangGraph StateGraph definition
├── nodes/
│   ├── __init__.py
│   ├── bulk_sampler.py    # Layer 1 - WORKS
│   ├── passage_sampler.py # Layer 2 - BROKEN (missing placeholders)
│   ├── layer_fusion.py    # Combines L1+L2 (untested because L2 broken)
│   ├── conflict_resolver.py
│   ├── sat_disambiguator.py # SAT node (never triggered)
│   └── finalizer.py
├── prompts/
│   ├── __init__.py
│   ├── loader.py          # YAML prompt loader with $placeholder
│   ├── bulk_extraction.yaml    # 5 placeholders - WORKS
│   ├── passage_extraction.yaml # 2 placeholders - BROKEN
│   └── sat_disambiguation.yaml
├── schemas/
│   └── minuta_schema.json # 43 fields (diverged from poc/ version)
└── templates/
    └── minuta_template.yaml
```

### Related Locations

| Location | Purpose | Status |
|----------|---------|--------|
| `poc/extractor.py` | Original Gemini extraction | Working, DO NOT TOUCH |
| `poc/schemas/minuta_schema.json` | 54 fields with `_texto` pairs | Working |
| `benchmark/` | Experiment runners | Partially working |
| `misuper_docs/LOI_ground_truth.json` | Ground truth for scoring | Available |

### Key File Comparisons

**bulk_extraction.yaml placeholders** (working):
```yaml
$fields_text
$document_text
$locale
$exclude_text
$notes_text
```

**passage_extraction.yaml placeholders** (broken):
```yaml
$fields_text
$passage_text
# MISSING: $locale, $doc_context, $exclude_text, $notes_text
```

## Constraints and Risks

### Technical Constraints

| Constraint | Implication |
|------------|-------------|
| Must not touch `poc/` | Production extraction depends on it |
| vLLM server compatibility | Must use OpenAI-compatible API |
| qwen3-1.7b as baseline model | Experiments use this; don't change mid-phase |
| YAML config format (D3 decision) | All tunable parameters go in YAML |

### R&D Constraints

| Constraint | Implication |
|------------|-------------|
| Experiments must be repeatable | Need clean runner with consistent logging |
| Results must be comparable | Same ground truth, same scoring |
| Must support A/B testing | Layer 1 only vs Layer 1+2 vs variations |

### Risks

| Risk | Likelihood | Impact | Mitigation |
|------|------------|--------|------------|
| Break Layer 1 while fixing Layer 2 | Medium | High | Baseline test before changes, regression test after |
| Layer 2 still broken after fix | Medium | High | Test with single field first; add debug logging |
| Repeat Phase 05 mistakes | High if gates skipped | High | MANDATORY pre/post implementation gates |
| Over-engineer the fix | Medium | Medium | Minimal changes; fix only what's broken |

## What This Phase Will Change

### Code Changes

| Area | Change |
|------|--------|
| `passage_extraction.yaml` | Add missing placeholders to match bulk_extraction.yaml |
| `llm_client.py` | Add stdlib logging for all LLM calls |
| All node files | Add logging for node entry/exit and key operations |
| `config.py` | Switch to YAML-based config |
| Schema consolidation | Single source of truth in `graph_extraction/schemas/` |
| Value normalization | Single module in `graph_extraction/utils/normalize.py` |

### What We're NOT Changing

- `poc/` directory (working production code)
- Model selection (keep qwen3-1.7b for now)
- LangGraph architecture (it's solid)
- SAT disambiguation approach (it's designed correctly, just never triggered)

## Success Criteria

### Functional

- [ ] Layer 2 returns non-null values for at least some fields
- [ ] Experiment 2.1 re-run shows both layers producing values
- [ ] All LLM calls logged with request/response/timing
- [ ] Single schema source of truth
- [ ] Single value normalization module

### Quality

- [ ] All code paths tested before milestone completion
- [ ] No dead code (every parameter used)
- [ ] Pre/post implementation gates passed for each milestone
- [ ] Evidence of testing documented (not just "code written")

### Experimental

- [ ] Experiment 2.1 can be re-run successfully
- [ ] Experiment 2.1.1 (Layer 2 isolation) can be designed and run
- [ ] Results are logged and comparable to Phase 05 baseline

## Infrastructure Implications

- No infrastructure changes required
- No new dependencies (stdlib logging only)
- No deployment changes
- Config moves from scattered constants to single YAML file

## Open Questions

### Resolved Questions

| Question | Answer | Date |
|----------|--------|------|
| D1: Where to put schemas? | `graph_extraction/schemas/` (fresh copy) | 2026-01-13 |
| D2: Which logging framework? | stdlib logging (lightweight, no deps) | 2026-01-13 |
| D3: Config format? | YAML (faster iteration, more readable) | 2026-01-13 |
| D4: Keep dual-layer? | Yes (orthogonal failure modes) | 2026-01-13 |
| D5: Keep SAT disambiguation? | Yes (already built, just needs Layer 2 to work) | 2026-01-13 |

### Remaining Questions

| Question | Status | Notes |
|----------|--------|-------|
| Which 8 failing fields to focus on? | Known from Phase 05 | propiedad_*, local_area_m2, exclusividad_lista, incremento_indice |
| Is passage retrieval also broken? | TO INVESTIGATE | Layer 2 may fail at retrieval, not just extraction |
| Should we add response validation? | DEFER | ISSUE-007 is medium severity, fix in later milestone if time |
