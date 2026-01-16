# Phase 05 — LangGraph Reasoning Engine: Requirements

## Metadata

- **Phase ID**: `phase-05-langgraph-reasoning-engine`
- **Owner(s)**: Engineering
- **Services/Areas**: `graph_extraction`, `benchmark/`
- **Dependencies**: Phase 4 benchmark results, vLLM infrastructure
- **Stakeholders**: Engineering, Product, Sales (for on-prem viability)

---

## Objectives

1. **Improve SLM extraction accuracy** over Phase 4 baselines via graph-based reasoning
2. **Demonstrate iterative extraction** with self-correction capabilities
3. **Enable parallel field extraction** for improved throughput
4. **Provide benchmarkable alternative** to single-pass extraction
5. **Validate on-premise viability** with quality approaching cloud LLMs

### Success Metrics

| Metric | Baseline (Phase 4) | Measurement |
|--------|-------------------|-------------|
| Extraction accuracy | 66.7% (qwen3-4b, llama32-3b) | Compare Phase 5 vs Phase 4 |
| Failed fields | ~15-20 per doc | Count fields with null or wrong values |
| Processing time | ~10s (single-pass) | Measure end-to-end graph execution |
| Self-correction success rate | N/A | Track validation errors fixed by graph |

**Note**: No target percentages set. Record actual results and compare to baselines.

---

## Scope Definition

### In Scope

| Capability | Description |
|------------|-------------|
| **Multi-sample bulk extraction** | Run bulk extraction N times (N configurable, default 3) |
| **Programmatic conflict detection** | Collapse identical values, identify fields with multiple unique values |
| **SAT-style disambiguation** | Multiple choice question over full document for conflicting fields |
| **LLM-reported confidence** | Model returns confidence score in JSON response |
| **YAML prompt templates** | Use `$placeholder` syntax for prompts |
| **Benchmark integration** | Compare graph vs single-pass extraction |
| **Pre-extracted text input** | Graph accepts markdown/text (e.g., `misuper_docs/LOI_LT_MASAGUA.md`) |

### Out of Scope (Future Phases)

| Capability | Why Deferred |
|------------|--------------|
| **PDF/OCR text extraction** | Deferred to focus on extraction logic; use pre-extracted markdown for now |
| **Fine-tuning SLMs** | Requires training infrastructure; focus on process-level improvements first |
| **Multi-document batching** | Single document is MVP; batch optimization later |
| **Gemini fallback integration** | MVP focuses on pure SLM path |
| **Production API deployment** | POC first; production hardening in Phase 6 |
| **Human-in-the-loop review UI** | Requires frontend work beyond scope |
| **DOCX output** | Deferred to dedicated phase |

---

## Requirements

### User Stories

#### US-01: Multi-Sample Extraction
> As a **developer**, I want the extraction to run **bulk extraction N times**, so that consensus can improve accuracy over single-pass extraction.

#### US-02: Configurable Samples
> As a **developer**, I want **N to be configurable** (default 3), so that I can trade off accuracy vs latency.

#### US-03: Programmatic Conflict Detection
> As a **developer**, I want the system to **programmatically detect conflicts** by collapsing identical values and counting unique values per field.

#### US-04: SAT-Style Disambiguation
> As a **developer**, I want conflicts resolved via **SAT-style multiple choice questions**, so that SLMs can leverage their training on reading comprehension.

#### US-05: LLM-Reported Confidence
> As a **product owner**, I want each field to have a **confidence score reported by the LLM**, so that low-confidence fields can be flagged for human review.

#### US-06: Document-Agnostic Design
> As a **product owner**, I want the system to work with **any document type given a schema**, so that users can define their own extraction schemas.

#### US-07: YAML Prompt Templates
> As a **developer**, I want prompts defined in **YAML files with $placeholder syntax**, so that prompts are maintainable and consistent with POC patterns.

---

### Acceptance Criteria (EARS Format)

#### AC-01: Document Text Input
```
WHEN document text (markdown/plaintext) is provided to the reasoning engine
THE SYSTEM SHALL accept pre-extracted text as input
WHERE PDF/OCR extraction is deferred to future phase
```

#### AC-02: Multi-Sample Bulk Extraction
```
WHEN the graph begins extraction
THE SYSTEM SHALL run bulk extraction N times using the same prompt
WHERE N is configurable with default value of 3
WHERE the prompt reuses POC's build_extraction_prompt() pattern
```

#### AC-03: Sample Accumulation
```
WHEN all N bulk extractions complete
THE SYSTEM SHALL accumulate results per field
WHERE identical values are collapsed (normalized)
WHERE unique values are counted
```

#### AC-04: Unanimous Resolution
```
WHEN a field has only 1 unique value across all N samples
THE SYSTEM SHALL accept that value immediately without disambiguation
WHERE confidence is reported by the LLM in final output
```

#### AC-05: Conflict Detection
```
WHEN a field has multiple unique values across N samples
THE SYSTEM SHALL flag the field for SAT-style disambiguation
WHERE conflict detection is programmatic (no LLM call needed)
```

#### AC-06: SAT-Style Disambiguation
```
WHEN a field has conflicting values
THE SYSTEM SHALL present a multiple choice question to the LLM
WHERE options include each unique extracted value
WHERE options include pairwise combinations ("A y B", "B y C", etc.)
WHERE options include "Todas las anteriores"
WHERE options include "Ninguna de las anteriores"
WHERE the full document text is provided for reference
```

#### AC-07: LLM Response Format
```
WHEN the LLM responds to SAT disambiguation
THE SYSTEM SHALL require JSON response format
WHERE response includes: {"respuesta": "...", "confianza": 0.0-1.0}
WHERE "Ninguna" selection results in null value for the field
```

#### AC-08: YAML Prompt Templates
```
WHEN prompts are needed for extraction or disambiguation
THE SYSTEM SHALL load prompts from YAML files
WHERE placeholders use $variable syntax
WHERE prompts are in Spanish
```

#### AC-09: Audit Trail
```
WHEN extraction completes
THE SYSTEM SHALL provide an audit trail for each field
WHERE the audit trail includes: all samples, final value, confidence, disambiguation (if any)
```

#### AC-10: Document-Agnostic Operation
```
WHEN a schema with field definitions is provided
THE SYSTEM SHALL extract fields without requiring entity definitions or chunking hints
WHERE the schema only needs: field names, types, and descriptions
```

---

### Functional Requirements

#### FR-01: Graph Components

| Component | Required Behavior |
|-----------|-------------------|
| `initialize` | Accept document text + schema, initialize state |
| `bulk_sampler` | Run bulk extraction N times, accumulate results per field |
| `conflict_resolver` | Collapse identical values, identify fields with conflicts, build SAT options |
| `sat_disambiguator` | Present SAT-style multiple choice, get LLM response with confidence |
| `finalizer` | Aggregate results, build audit trail, produce output |

#### FR-02: State Management

| State Key | Type | Purpose |
|-----------|------|---------|
| `document_text` | str | Input document text (markdown/plaintext) |
| `schema` | dict | JSON Schema for extraction |
| `n_samples` | int | Number of bulk extraction samples (default 3) |
| `field_samples` | dict[str, list] | All extracted values per field across N samples |
| `unique_values` | dict[str, list] | Collapsed unique values per field |
| `conflicts` | list[str] | Field names with multiple unique values |
| `disambiguated` | dict[str, dict] | SAT results: {field: {respuesta, confianza}} |
| `extracted_data` | dict | Final aggregated JSON |
| `confidence_scores` | dict[str, float] | Per-field confidence (from LLM) |
| `audit_trail` | list[dict] | Full history for debugging |

#### FR-03: Configuration

| Config | Type | Default | Description |
|--------|------|---------|-------------|
| `llm_model` | str | "Qwen/Qwen3-4B" | Model for extraction (Phase 4 winner) |
| `n_samples` | int | 3 | Number of bulk extraction samples |
| `llm_temperature` | float | 0.1 | Temperature for extraction calls |

#### FR-04: LLM Integration

| Requirement | Specification |
|-------------|---------------|
| **API Compatibility** | OpenAI-compatible (vLLM, Ollama) |
| **Structured Output** | Use `guided_json` for constrained generation |
| **Prompt Language** | Spanish (matching document language) |
| **Temperature** | 0.1 (deterministic extraction) |
| **Prompt Format** | YAML files with `$placeholder` syntax |

---

### Non-Functional Requirements

#### NFR-01: Performance

| Metric | Target |
|--------|--------|
| Total extraction time | <30 seconds for 54 fields |
| Per-field extraction | <500ms average |
| Parallel speedup | 3-5x vs sequential |
| Memory overhead | <500MB for graph orchestration |

#### NFR-02: Reliability

| Requirement | Specification |
|-------------|---------------|
| Error recovery | Resume from checkpoint after failure |
| Retry logic | Exponential backoff with jitter |
| Timeout handling | Per-node timeout with fallback |
| Graceful degradation | Return partial results on timeout |

#### NFR-03: Accuracy

| Metric | Measurement |
|--------|-------------|
| Field extraction accuracy | Compare vs ground truth and Phase 4 baseline |
| Schema compliance | 100% of returned values match schema types |
| Self-correction success | Track % of validation errors fixed by graph |

#### NFR-04: Observability

| Capability | Implementation |
|------------|----------------|
| Structured logging | JSON logs with field-level detail |
| Graph visualization | LangGraph Studio compatible |
| Metrics | Extraction time, attempts, confidence |

---

## Detailed Feature Specification

### Feature A: Multi-Sample Bulk Extraction

**Purpose**: Run the same bulk extraction multiple times to gather consensus data.

**Must Have**:
- Run bulk extraction N times (N configurable, default 3)
- Use same prompt each time (POC's `build_extraction_prompt()`)
- Accumulate all results per field
- Collapse identical values to get unique candidates

**State Tracking**:
```python
# FieldSamples: All extracted values for a field across N samples
@dataclass
class FieldSamples:
    field_name: str
    samples: list[any]  # Raw values from each extraction
    unique_values: list[any]  # Collapsed unique values
    is_unanimous: bool  # True if only 1 unique value
```

---

### Feature B: SAT-Style Disambiguation

**Purpose**: Resolve conflicts via multiple choice reading comprehension questions.

**Must Have**:
- Present full document text as reference
- List unique extracted values as options (A, B, C...)
- Add "Ninguna de las anteriores" as final option
- Question wording emphasizes "más precisa y completa" to prefer complete answers
- LLM returns JSON: `{"respuesta": "A", "confianza": 0.95}`
- If all N samples are null → skip disambiguation (field absent from document)

**SAT Question Format**:
```yaml
# sat_disambiguation.yaml
user: |
  Lee el siguiente documento y responde la pregunta.

  DOCUMENTO:
  $document_text

  PREGUNTA:
  ¿Cuál de las siguientes opciones representa de manera más precisa y completa
  el valor del campo "$field_name"?

  Descripción del campo: $field_description

  OPCIONES:
  $options_formatted

  Responde SOLO en formato JSON:
  {"respuesta": "<letra>", "confianza": <0.0-1.0>}
```

**Options Generation**:
```python
def build_sat_options(unique_values: list[str]) -> list[str]:
    """Build SAT-style options from unique values."""
    options = []
    labels = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"

    # Add each unique value
    for i, val in enumerate(unique_values):
        options.append(f"{labels[i]}) {val}")

    # Add "none of the above"
    options.append(f"{labels[len(unique_values)]}) Ninguna de las anteriores")

    return options
```

**Note**: No combinations or "Todas" option. The wording "más precisa y completa" guides the LLM to prefer the most complete answer naturally.

---

### Feature C: LLM-Reported Confidence

**Purpose**: Let the LLM report confidence rather than calculating from frequency.

**Must Have**:
- LLM returns confidence score (0.0-1.0) in JSON response
- Confidence reflects LLM's assessment of answer correctness
- No programmatic confidence calculation

**Response Format**:
```json
{"respuesta": "C", "confianza": 0.95}
```

**Audit Trail Output**:
```python
{
    "field_name": "arrendador_nombre",
    "samples": ["Juan Perez Zaid", "Juan P. Z.", "Juan Perez Zaid"],
    "unique_values": ["Juan Perez Zaid", "Juan P. Z."],
    "was_unanimous": False,
    "disambiguation": {"respuesta": "A", "confianza": 0.92},
    "final_value": "Juan Perez Zaid",
    "confidence": 0.92
}
```

---

## API Contracts

### Endpoint: POST /extract-graph

**Request**:
```
Content-Type: multipart/form-data

file: <PDF binary>
schema: <JSON string>
config: <optional JSON string>
```

**Response (Success)**:
```json
{
    "extracted_data": {
        "fecha_documento": "15 de enero de 2025",
        "arrendador_nombre": "Juan García López",
        ...
    },
    "confidence_scores": {
        "fecha_documento": 0.92,
        "arrendador_nombre": 0.88,
        ...
    },
    "failed_fields": ["campo_ambiguo"],
    "metrics": {
        "processing_time_ms": 24500,
        "fields_extracted": 53,
        "fields_failed": 1,
        "total_llm_calls": 67,
        "retry_count": 14
    }
}
```

**Response (Error)**:
```json
{
    "error": "ValidationError",
    "message": "Schema is not valid JSON Schema",
    "details": {...}
}
```

---

## Files Affected

### New Files

```
graph_extraction/
├── __init__.py
├── graph.py              # LangGraph StateGraph definition
├── state.py              # State types (ExtractionState, FieldSamples, etc.)
├── config.py             # GraphConfig pydantic settings
├── nodes/
│   ├── __init__.py
│   ├── bulk_sampler.py       # Run bulk extraction N times
│   ├── conflict_resolver.py  # Collapse values, detect conflicts, build SAT options
│   ├── sat_disambiguator.py  # SAT-style multiple choice resolution
│   └── finalizer.py          # Aggregate results, audit trail
└── prompts/
    ├── __init__.py
    ├── bulk_extraction.yaml  # Reused from POC pattern
    └── sat_disambiguation.yaml # SAT-style question template
```

### Modified Files

| File | Changes |
|------|---------|
| `poc/api.py` | Add `/extract-graph` endpoint |
| `poc/requirements.txt` | Add langgraph, langgraph-checkpoint |
| `benchmark/extraction.py` | Add `GraphExtractionBenchmark` class |

### No Changes Needed

- `poc/extractor.py` — Gemini extraction unchanged (baseline for comparison)
- `poc/injector.py` — Injection unchanged
- `poc/schemas/` — Existing schemas work as-is (no entity definitions required)
- `pricing/` — No pricing changes

---

## Validation and Testing Requirements

### Unit Tests

| Test | Coverage |
|------|----------|
| `test_bulk_sampler.py` | N extractions executed, results accumulated per field |
| `test_conflict_resolver.py` | Identical value collapsing, conflict detection, SAT options generation |
| `test_sat_disambiguator.py` | SAT prompt formatting, LLM response parsing, option mapping |
| `test_finalizer.py` | Result aggregation, audit trail construction |
| `test_prompts.py` | YAML loading, placeholder substitution |

### Integration Tests

| Test | Scenario |
|------|----------|
| `test_graph_e2e.py` | Full extraction with `LOI_LT_MASAGUA.md` |
| `test_unanimous_fields.py` | Verify unanimous fields skip disambiguation |
| `test_conflict_disambiguation.py` | Trigger conflict, verify SAT resolution |
| `test_none_selection.py` | Verify "Ninguna" returns null |

### Manual Checklist

- [ ] Extract all 54 fields from `misuper_docs/LOI_LT_MASAGUA.md`
- [ ] Verify Spanish prompts produce coherent extraction
- [ ] Compare accuracy vs Phase 4 single-pass baseline
- [ ] Test with Phase 4 winners: qwen3-4b, llama32-3b, and qwen3-8b-AWQ
- [ ] Verify SAT options are correctly formatted

---

## Performance Considerations

| Optimization | Implementation |
|--------------|----------------|
| **Batch LLM calls** | Group small fields if context fits |
| **Async execution** | Use `agraph.ainvoke()` for non-blocking |
| **Response caching** | Cache PDF text extraction |
| **Lazy loading** | Load model only when needed |
| **Memory management** | Limit parallel extractions to fit VRAM |

---

## Security Considerations

| Concern | Mitigation |
|---------|------------|
| **Prompt injection** | Schema descriptions are trusted; document text is untrusted but bounded |
| **File upload** | Validate PDF format before processing |
| **Resource exhaustion** | Timeout per node; max total processing time |
| **Model output** | Structured output constrains response format |

---

## Migration Strategy

### Rollout

1. **Phase 5.1 (MVP)**: Pass 1-2 extraction without disambiguation
   - Foundation setup, text extraction, bulk + context passes
   - Basic finalization (majority rule only)
   - Test: Measure improvement over single-pass baseline

2. **Phase 5.2 (Full Loop)**: Complete extraction with disambiguation
   - Pass 3+ targeted parallel extraction
   - Conflict detection and fact-checking disambiguation
   - Full confidence scoring

3. **Phase 5.3 (Production)**: API and benchmark integration
   - `/extract-graph` endpoint
   - GraphExtractionBenchmark for comparison
   - Documentation and cleanup

### Backward Compatibility

- Existing `/extract` endpoint unchanged
- New `/extract-graph` endpoint is additive
- Graph extraction is opt-in via configuration

### Rollback

- Graph extraction is isolated module
- Remove from API router to disable
- No database migrations to revert

---

## Open Questions

### Resolved

| Question | Decision |
|----------|----------|
| Field grouping? | One-by-one for Pass 3+; bulk for Pass 1 |
| Chunking strategy? | **Not required** — document-agnostic design |
| Max passes? | Configurable, default 3 |
| Token usage? | **Not a concern** — local inference |
| Context rot? | **Fresh prompt per pass** — no conversation history |
| Disambiguation approach? | **Fact-checking** — yes/no questions, not multi-choice |
| Intermediate results? | **Keep all** — for frequency analysis and confidence |
| Schema complexity? | **Keep simple** — no entity definitions required |

### Remaining

| Question | To Decide During Implementation |
|----------|--------------------------------|
| **Exact prompt wording** | Test variations, measure accuracy |
| **Conflict detection matching** | Start exact match; add fuzzy if needed |
| **Confidence scoring weights** | Tune based on benchmark results |
| **Truncation for fact-checking** | How much document context to include? |
| **Checkpoint storage** | Memory for MVP; SQLite if persistence needed |

---

## Decision Log

| Date | Decision | Rationale |
|------|----------|-----------|
| 2026-01-05 | Use LangGraph (not custom) | Built-in parallelism, checkpointing, visualization |
| 2026-01-05 | Spanish prompts | Match document language for better extraction |
| 2026-01-05 | vLLM structured output | Reduces hallucination via schema constraint |
| 2026-01-05 | Add new endpoint (not replace) | Safe rollout; comparison with baseline |
| 2026-01-06 | **Document-agnostic design** | Users define schemas via UI; no chunking hints required |
| 2026-01-06 | **No chunking required** | Document-agnostic approach; optional future optimization only |
| 2026-01-06 | **Defer PDF/OCR text extraction** | Focus on extraction logic; use pre-extracted markdown (`LOI_LT_MASAGUA.md`) |
| 2026-01-07 | **Reuse POC bulk extraction prompt** | `poc/extractor.py:build_extraction_prompt()` is proven, handles x-extraction config |
| 2026-01-07 | **Multi-sample bulk (NOT 3-pass)** | Run same extraction N times, simpler than bulk→context→targeted |
| 2026-01-07 | **SAT-style disambiguation** | Multiple choice leverages LLM training on reading comprehension; better than yes/no |
| 2026-01-07 | **LLM-reported confidence** | Model returns confidence in JSON, not calculated from frequency |
| 2026-01-07 | **YAML prompts with $placeholder** | Consistent with POC patterns, maintainable |
| 2026-01-07 | **Default N=3 samples** | Balance accuracy vs cost; configurable |
| 2026-01-07 | **Collapse identical values** | Reduces SAT options, avoids combinatorial explosion |
| 2026-01-07 | **SAT wording: "más precisa y completa"** | Encourages LLM to pick most informative answer |
| 2026-01-07 | **No combinations or "Todas" options** | Wording handles partial-answer preference naturally |
| 2026-01-07 | **All-null samples = skip disambiguation** | Field is absent from document, not a conflict |
