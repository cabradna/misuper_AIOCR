# Phase 06 — Extraction Engine Overhaul: Investigation Findings

## Date: 2026-01-13

## Executive Summary

The current extraction engine is a fragmented codebase with multiple overlapping implementations, inconsistent patterns, no logging infrastructure, and dead code paths. A complete overhaul is warranted to create a unified, maintainable system that supports R&D experimentation.

---

## Current Codebase Structure

### Extraction-Related Code Locations

| Location | Purpose | Status |
|----------|---------|--------|
| `poc/extractor.py` | Gemini-based PDF extraction | Legacy, production |
| `poc/api.py` | FastAPI wrapper | **BROKEN** - imports nonexistent module |
| `graph_extraction/` | LangGraph reasoning engine | Phase 5 implementation |
| `benchmark/extraction.py` | Original benchmark extraction | Legacy |
| `benchmark/extract_v2.py` | Minimal single-model testing | Active |
| `benchmark/extract_v2_graph.py` | Graph-based benchmark | Active |
| `benchmark/exp2_1_dual_layer.py` | Dual-layer experiment | Experimental |

**Problem**: 6 different extraction implementations with different patterns, making it difficult to iterate or understand the "correct" approach.

---

## Critical Issues

### ISSUE-001: No Logging Infrastructure

**Severity**: Critical
**Location**: `graph_extraction/llm_client.py`, all node files

**Evidence**:
```python
# llm_client.py - Zero logging
def call_llm(prompt: str, temperature: float | None = None, max_tokens: int | None = None) -> str:
    # ... no logging of request/response/timing
```

```python
# bulk_sampler.py:139 - print() instead of logging
except Exception as e:
    print(f"Warning: Extraction sample {i+1} failed: {e}")
```

**Impact**:
- Cannot debug extraction failures in production
- Cannot collect metrics for R&D experiments
- Cannot trace request flow through pipeline

---

### ISSUE-002: Duplicate Divergent Schemas

**Severity**: High
**Locations**:
- `poc/schemas/minuta_schema.json` (54 fields)
- `graph_extraction/schemas/minuta_schema.json` (43 fields)

**Evidence**:
| Aspect | poc/schemas | graph_extraction/schemas |
|--------|-------------|-------------------------|
| Field count | 54 | 43 |
| Has `_texto` pairs | Yes (11 pairs) | No |
| Field descriptions | Brief | Contains LLM instructions |
| Example | `"description": "Edad del arrendador"` | `"description": "...Buscar cerca de..."` |

**Impact**:
- Confusion about source of truth
- Inconsistent extraction behavior
- Risk of using wrong schema

---

### ISSUE-003: Layer 2 Returns Null for All Fields

**Severity**: Critical
**Location**: `graph_extraction/nodes/passage_sampler.py`, `graph_extraction/prompts/passage_extraction.yaml`

**Symptom**:
Experiment 2.1.1 showed Layer 2 (passage extraction) returning null for ALL fields while Layer 1 (bulk extraction) worked correctly.

**Investigation Completed (2026-01-14)**:

Added diagnostic logging and confirmed:
- ✅ Keywords ARE being extracted from field names (38/43 fields find matches)
- ✅ Passages ARE being retrieved (8 clusters formed)
- ✅ LLM IS being called (8 calls, ~40ms each, successful HTTP 200)
- ✅ Variable substitution in prompt template IS working
- ❌ LLM returns empty `{}` for ALL prompts

**Root Cause**: IDENTIFIED

The Qwen3-1.7B model cannot process the verbose prompt format in `passage_extraction.yaml`.

**Evidence** (curl tests, same passage, same fields):

1. Current verbose prompt → returns `{}`
```
Eres un especialista en extracción de documentos. Tu tarea es extraer valores específicos...
Lee el fragmento cuidadosamente...
Extrae únicamente los valores que coincidan...
Devuelve los valores exactamente como aparecen...
Para campos no encontrados en este fragmento, devuelve null.
No inventes ni inferir valores.

CAMPOS A EXTRAER:
- propiedad_numero (integer): Número de finca...
...

FRAGMENTO DEL DOCUMENTO:
---
inscrito en el Registro General de la Propiedad bajo el número tres mil seiscientos treinta y seis (3636)...
---

Devuelve un objeto JSON válido.
```

2. Simplified prompt → returns correct values `{"propiedad_numero": 3636, "propiedad_folio": 35, "propiedad_libro": 41}`
```
Extract these fields from the text:
- propiedad_numero (integer)
- propiedad_folio (integer)
- propiedad_libro (integer)

Text: inscrito en el Registro General de la Propiedad bajo el número tres mil seiscientos treinta y seis (3636), folio treinta y cinco (35), del libro cuarenta y uno (41) de Escuintla

Return JSON.
```

**Conclusion**: Small models (1.7B params) get overwhelmed by verbose instructions. The extraction capability exists but the prompt format prevents it.

**Impact**:
- Dual-layer architecture is 50% non-functional
- SAT disambiguation never triggers (no Layer 2 values to disagree)

---

### ISSUE-004: Broken API Import

**Severity**: Critical
**Location**: `poc/api.py:24`

**Evidence**:
```python
from reasoning_engine import build_extraction_graph, GraphConfig
```

**No file `reasoning_engine.py` exists** in poc/ or anywhere else. Should be:
```python
from graph_extraction.graph import build_extraction_graph
from graph_extraction.config import GraphConfig
```

**Impact**: API crashes on startup.

---

### ISSUE-005: Inconsistent Value Normalization

**Severity**: Medium
**Locations**: 4 different implementations across codebase

**Evidence**:

1. `graph_extraction/nodes/bulk_sampler.py`:
```python
def normalize_value(value: Any) -> str | None:
    if value is None:
        return None
    if isinstance(value, str):
        stripped = value.strip()
        return stripped if stripped else None
    return str(value)
```

2. `graph_extraction/nodes/layer_fusion.py`:
```python
def normalize_for_comparison(value: Any) -> str | None:
    if isinstance(value, str):
        stripped = value.strip()
        return stripped.lower() if stripped else None  # ADDS .lower()
    return str(value).strip().lower()
```

3. `benchmark/extract_v2.py`:
```python
def normalize_value(value: Any) -> Any:  # Returns Any, not str|None
    if isinstance(value, (int, float)):
        return value  # Numbers NOT converted to string
    return str(value).lower().strip()
```

**Impact**:
- Different comparison behaviors across modules
- Potential false positives/negatives in metrics
- Hard to reason about value matching

---

### ISSUE-006: Field Descriptions Contain LLM Instructions

**Severity**: Medium
**Location**: `graph_extraction/schemas/minuta_schema.json`

**Evidence**:
```json
"propiedad_numero": {
  "type": "integer",
  "description": "Número de finca inscrita en el Registro de la Propiedad. Buscar cerca de 'inscrito/a en el Registro...Propiedad' seguido de 'número' o 'No.'"
}
```

**Problem**: Descriptions mix:
1. What the field IS (documentation)
2. How to FIND it (extraction hints)
3. Instructions to the LLM ("Buscar...")

**Impact**:
- Unclear separation of concerns
- Hard to generate clean field lists
- Confuses schema documentation purpose

---

### ISSUE-007: No Response Validation

**Severity**: Medium
**Location**: `graph_extraction/llm_client.py:73-92`

**Evidence**:
```python
def call_llm_json(prompt: str, temperature: float | None = None) -> dict[str, Any]:
    response_text = call_llm(prompt, temperature)
    return json.loads(response_text)  # No validation!
```

**Impact**:
- If LLM returns valid JSON but wrong structure, code silently proceeds
- No schema validation against expected fields
- Errors surface far from source

---

### ISSUE-008: Hardcoded Configuration Constants

**Severity**: Low
**Location**: `graph_extraction/nodes/passage_sampler.py`

**Evidence**:
```python
CLUSTER_THRESHOLD = 600  # chars
PASSAGE_WINDOW = 400     # chars
```

**Impact**: Cannot tune passage retrieval parameters without code changes.

**Note**: MIN_KEYWORD_LENGTH was removed (2026-01-13) — field names ARE the keywords, no filtering needed.

---

### ISSUE-009: State Object Bloat

**Severity**: Low
**Location**: `graph_extraction/state.py`

**Evidence**: `ExtractionState` TypedDict has 17 optional fields:
- Input: 3 fields
- Sampling: 2 fields
- Conflict resolution: 5 fields
- Disambiguation: 1 field
- Layer 2: 2 fields
- Layer fusion: 2 fields
- Output: 3 fields

**Impact**:
- Hard to understand which fields are used in which mode
- Validation is impossible (total=False)
- Easy to introduce bugs with wrong field names

---

## Pattern Analysis

### What Works (Keep)

1. **YAML prompt templates** (`graph_extraction/prompts/`) - Clean separation of prompts from code
2. **Schema-driven extraction** - Field definitions in JSON Schema drive prompt construction
3. **LangGraph StateGraph** - Solid orchestration framework
4. **Ground truth-based testing** - `LOI_ground_truth.json` enables objective scoring
5. **OpenAI-compatible API** - Works with vLLM, easy to switch backends

### What's Broken (Fix)

1. **No logging** - Add structured logging with request/response tracing
2. **Duplicate schemas** - Single source of truth
3. **Dead code in Layer 2** - Fix passage_extraction.yaml to use full context
4. **Multiple extraction scripts** - Unified extraction runner
5. **Inconsistent normalization** - Single normalize module

### What's Missing (Add)

1. **Structured logging** - Request/response logging with correlation IDs
2. **Configuration management** - All tunable parameters in config
3. **Response validation** - Schema validation of LLM responses
4. **Unified test runner** - Single entry point for all experiments
5. **Metrics collection** - Automatic accuracy/latency/token tracking

---

## Existing Patterns to Follow

### From Phase 4/5 (Proven Working)

1. **Prompt building**: `build_extraction_prompt()` pattern in `bulk_sampler.py` works well
2. **Scoring**: `score_extraction()` pattern in `extract_v2.py` is solid
3. **Graph invocation**: Thread ID pattern for checkpointing

### From Benchmark System

1. **Server management**: `ensure_clean_state()` + port checking
2. **Result persistence**: JSON files per experiment
3. **Progress reporting**: Rich console output

---

## Dependencies Confirmed

### Present
- `langgraph` - Orchestration
- `openai` - LLM client (vLLM/OpenAI compatible)
- `pydantic` / `pydantic-settings` - Config management
- `rapidfuzz` - Fuzzy matching for scoring
- `rich` - Console output
- `yaml` - Prompt templates

### Missing/To Add
- `structlog` or `logging` - Structured logging (standard library available)

---

## Duplication Check

| Functionality | Existing Implementations | Decision |
|--------------|-------------------------|----------|
| LLM calling | 4 (llm_client, extract_v2, extraction, poc/extractor) | Consolidate |
| Value normalization | 4 implementations | Single module |
| Schema loading | 3 implementations | Single loader |
| Result scoring | 3 implementations | Single scorer |
| Prompt building | 3 implementations | Template-based |

---

## Implementation Strategy (Proposed)

### Milestone 1: Foundation
- Unified config management
- Structured logging infrastructure
- Single schema source

### Milestone 2: Core Extraction
- Unified LLM client with logging
- Single extraction pipeline (replaces 6 implementations)
- Response validation

### Milestone 3: Experiment Framework
- Unified experiment runner
- Metrics collection
- Result comparison tools

---

## Decision Points (PENDING)

| ID | Decision | Options | Impact |
|----|----------|---------|--------|
| D1 | Schema location | poc/schemas vs graph_extraction/schemas vs new location | Determines import paths |
| D2 | Logging framework | structlog vs stdlib logging | Affects output format |
| D3 | Config format | .env vs YAML vs both | User experience |
| D4 | Keep dual-layer? | Yes/No/Later | Phase scope |
| D5 | Keep SAT disambiguation? | Yes/No/Later | Phase scope |

---

---

## Experiment 2.1.3 Results: Single-Field SAT Extraction (2026-01-14)

### Summary

| Metric | Exp 2.1.1 | Exp 2.1.2 | **Exp 2.1.3** |
|--------|-----------|-----------|---------------|
| Approach | Cluster-based, verbose prompt | Cluster-based, simple prompt | **Single-field SAT** |
| Accuracy | 0% (0/31) | 9.7% (3/31) | **54.8% (17/31)** |
| Coverage | 0% | 18.6% (8/43) | **83.7% (36/43)** |
| Latency | - | 4,729ms | 10,407ms |
| LLM calls | 8 (clustered) | 8 (clustered) | 43 (one per field) |

**Key insight**: Single-field SAT extraction dramatically outperforms cluster-based approaches.

### Methodology

Experiment 2.1.3 used a new Layer 2 architecture:
- One LLM call per field (no clustering)
- SAT reading comprehension style prompt
- Schema description as the question
- guided_json for output schema enforcement

**Prompt template** (`field_extraction.yaml`):
```yaml
# Comprensión de lectura

Lee el siguiente pasaje y responde la pregunta basándote únicamente en la información del texto.

---

## Pasaje

$document_text

---

## Pregunta

Según el texto, ¿cuál es **$description**?

---

## Formato de respuesta

Responde con JSON usando la clave `$field_name`.
[few-shot examples]

---

## Tu respuesta
```

### Correct Extractions (17 fields)

| Field | Extracted Value |
|-------|----------------|
| fecha_documento | diez de septiembre de dos mil veinticinco |
| notario_nombre | Andrés Melgar Guzmán |
| arrendador_nombre | Oscar Leonidas Cabrera Escalante |
| arrendador_nacionalidad | Guatemalteco |
| propiedad_libro | 41 |
| local_area_m2 | 1500 |
| plazo_adaptacion_meses | 4 |
| plazo_contrato_anos | 30 |
| plazo_forzoso_anos | 5 |
| porcentaje_locales_funcionamiento | 70 |
| renta_ano1_2_por_m2 | 5.0 |
| renta_ano1_2_porcentaje | 2.5 |
| renta_ano3_4_por_m2 | 5.5 |
| renta_ano3_4_porcentaje | 2.5 |
| incremento_inicio_ano | 5 |
| incremento_fin_ano | 15 |
| subarrendamiento_porcentaje | 20 |

---

### ISSUE-010: Entity Confusion in Extraction (NEW)

**Severity**: High
**Location**: Layer 2 extraction, all `arrendador_*` fields
**Date Identified**: 2026-01-14

**Symptom**: Model extracts values from the WRONG party in the contract.

**Evidence** (14 missed fields):

| Field | Extracted | Expected | Analysis |
|-------|-----------|----------|----------|
| arrendador_empresa | **UNISUPER**, SOCIEDAD ANONIMA | **INMOBILIARIA MATER TERRA** | Extracted arrendatario instead of arrendador |
| arrendador_cui | 2191 91271 0101 | 1985 52025 0922 | Wrong party's CUI |
| arrendador_edad | 62 | 47 | Wrong party's age |
| arrendador_domicilio | La ciudad de Guatemala | Municipio de Costa Cuca | Wrong party's address |
| arrendador_profesion | Gerente Administrativo | comerciante | Wrong party's profession |
| arrendador_cargo | Gerente Administrativo y Rep. Legal | ADMINISTRADOR ÚNICO | Wrong party's title |
| propiedad_municipio | Costa Cuca | Escuintla | Confused domicilio with property location |
| propiedad_departamento | Quetzaltenango | Escuintla | Same confusion |
| propiedad_folio | 3636 | 35 | Confused finca number with folio |

**Root Cause**: The document contains TWO parties:
1. **Arrendador** (landlord): INMOBILIARIA MATER TERRA, represented by Oscar Leonidas Cabrera Escalante
2. **Arrendatario** (tenant): UNISUPER, represented by another person

The model cannot distinguish which party's information to extract.

**Impact**:
- 45% of errors (14/31 missed) are entity confusion
- Without fixing this, accuracy ceiling is ~55%
- Critical for legal documents where party identification matters

**Proposed Fix**:
Embed entity context directly in field descriptions (not separate metadata):

```json
{
  "arrendador_edad": {
    "type": "integer",
    "description": "Edad del representante del ARRENDADOR (propietario). NO del arrendatario."
  }
}
```

**Decision (2026-01-14)**: x-extraction metadata was removed as unnecessary noise. Positive, self-contained field descriptions are more effective than separate negative constraints.

---

## Experiment 2.1.5 Results: Improved Field Descriptions (2026-01-14)

### Summary

| Metric | Exp 2.1.3 | Exp 2.1.5 | Delta |
|--------|-----------|-----------|-------|
| Approach | Single-field SAT, original | Single-field SAT, **improved descriptions** |  |
| Accuracy | 54.8% (17/31) | **58.1% (18/31)** | +3.3% |
| Coverage | 83.7% (36/43) | 76.7% (33/43) | -7.0% |
| Latency | 10,407ms | 9,401ms | -1,006ms |

### Field Description Changes Applied

10 fields updated with explicit entity disambiguation:
- UPPERCASE key term ("ARRENDADOR")
- Definition in parentheses ("(dueño del inmueble)")
- Explicit exclusion ("NO del arrendatario")

### Results on Improved Fields

| Field | Before (2.1.3) | After (2.1.5) | Outcome |
|-------|----------------|---------------|---------|
| arrendador_edad | 62 (wrong) | NULL | Abstaining |
| arrendador_estado_civil | NULL | NULL | No change |
| arrendador_profesion | Wrong party | Wrong party | No change |
| arrendador_domicilio | Wrong party | Wrong party | No change |
| arrendador_cui | Wrong CUI | NULL | Abstaining |
| arrendador_cargo | Wrong party | Wrong party | No change |
| arrendador_empresa | UNISUPER (wrong) | NULL | Abstaining |
| propiedad_municipio | Costa Cuca | Costa Cuca | No change |
| propiedad_departamento | Quetzaltenango | Quetzaltenango | No change |
| **propiedad_folio** | 3636 (wrong) | **35 (correct)** | **FIXED** |

**Fixed**: 1/10
**Now abstaining**: 3/10 (model returns null instead of wrong value)
**Still wrong**: 6/10

### ISSUE-011: Field Description Disambiguation Insufficient

**Severity**: High
**Date Identified**: 2026-01-14

**Symptom**: Improved field descriptions with explicit entity disambiguation had minimal effect (only +3.3% accuracy, 1/10 fields fixed).

**Analysis**:
1. The model became MORE cautious (3 fields now return null instead of wrong values)
2. But the model STILL cannot correctly identify the arrendador in the document
3. Description-level hints are being ignored or overwhelmed by document content

**Root Cause Hypothesis**:
The SAT prompt template feeds the FULL document to the model. The model sees:
- Person A (arrendatario's rep): appears first, described in detail
- Person B (arrendador's rep): appears second, similar structure

The field description says "NO del arrendatario" but the model doesn't know which person in the document IS the arrendatario.

**Proposed Fix Options**:
1. **Add entity context to prompt template** — Define who the parties are at the prompt level
2. **Use few-shot examples** — Show correct extraction with party identification
3. **Pre-process document** — Label parties before extraction
4. **Larger model** — Qwen3-1.7B may be too small to follow complex instructions

---

## Notes

- API is currently broken and cannot start
- ~~Experiment 2.1 showed Layer 2 returns null for ALL fields~~ **FIXED**: Single-field SAT achieves 54.8%
- ~~The 8 consistently failing fields may be fixable with better prompting alone~~ **DISPROVED**: Field descriptions alone are insufficient
- Current baseline: 74.2% accuracy with qwen3-1.7b on Layer 1 only
- **Entity confusion persists** despite improved field descriptions (only +3.3% improvement)
- **Bulk extraction non-functional** with Qwen3-1.7B (Exp 2.1.4 finding)

---

## Experiment 2.1.4: Dual-Layer Synergy Test

**Date**: 2026-01-14
**Objective**: Test if Layer 1 (bulk) + Layer 2 (SAT) can catch each other's errors

### Configuration
- Model: Qwen/Qwen3-1.7B
- vLLM: max_model_len=16384, gpu_memory_utilization=0.6
- Prompt tokens: ~5,142 (bulk), ~1-2K (single-field)

### Results

| Layer | Accuracy | Notes |
|-------|----------|-------|
| Layer 1 (bulk) | 0.0% (0/31) | Returns empty `{}` |
| Layer 2 (SAT) | 58.1% (18/31) | Consistent with 2.1.5 |
| Fused | 0.0% (0/31) | No L1 contribution |
| Theoretical max | 58.1% | = L2 alone |

### ISSUE-012: Bulk Extraction Non-Functional with Qwen3-1.7B

**Severity**: Critical
**Date Identified**: 2026-01-14

**Symptom**: Layer 1 bulk extraction returns empty JSON `{}` for ALL samples.

**Evidence**:
```
RAW RESPONSE: '{\n\n\n}'
FINISH REASON: stop
TOKENS: completion_tokens=3, prompt_tokens=5142
```

**Root Cause**: Qwen3-1.7B cannot handle complex multi-field extraction prompts:
1. Prompt contains 43 field descriptions + full document (~5K tokens)
2. Model immediately stops after generating empty JSON (3 tokens)
3. Single-field prompts (~1-2K tokens) work fine at 58.1% accuracy

**Implication**: For small models like Qwen3-1.7B, **Layer 2 (single-field) is the only viable approach**. Bulk extraction requires larger models with better instruction-following.

### Synergy Analysis

| Category | Count | Fields |
|----------|-------|--------|
| Both correct | 0 | - |
| Only L1 correct | 0 | - |
| Only L2 correct | 18 | fecha_documento, notario_nombre, arrendador_nombre, etc. |
| Neither correct | 13 | Entity confusion fields (arrendador_*) |

### Conclusion

**No synergy observed** because:
1. Layer 1 contributes nothing (bulk extraction fails completely)
2. Theoretical ceiling = Layer 2 alone (58.1%)
3. Small models cannot process complex multi-field prompts

**Recommendation**: Focus on improving Layer 2 (single-field SAT) for Qwen3-1.7B. Bulk extraction may require larger models (7B+) or architectural changes (chunked extraction)

---

## ISSUE-013: Phase 4 vs Phase 6 Accuracy Discrepancy (2026-01-15)

### The Contradiction

| Experiment | Setup | Accuracy | Notes |
|------------|-------|----------|-------|
| **Phase 4** (2026-01-06) | `extract_v2.py`, poc schema (54 fields) | **91.7%** (33/36) | Baseline claim |
| **Exp 1.1** (2026-01-13) | `extract_v2_graph.py`, graph schema (43 fields) | **74.2%** (23/31) | Graph approach |
| **Exp 2.1.4** (2026-01-14) | `exp2_1_4_dual_layer_v2.py`, graph schema | **0%** | Bulk returns `{}` |

**Key question**: Why does bulk extraction work in Exp 1.1 (74.2%) but fail completely in Exp 2.1.4 (0%)?

### Root Cause Analysis

#### Factor 1: Schema Difference ("Free Points")

Phase 4 used `poc/schemas/minuta_schema.json` with 54 fields including 11 `_texto` pairs. These are Spanish text versions of numeric values:

| Field | Type | Example Value |
|-------|------|---------------|
| `arrendador_edad` | integer | 47 |
| `arrendador_edad_texto` | string | "cuarenta y siete" |

**Impact**: If the model extracts the number correctly, it likely also gets the text correct = 2 points for same information.

**Calculation**:
- Phase 4: 33/36 = 91.7% (includes ~5 scorable _texto fields)
- Adjusted (remove _texto): ~28/31 = **90.3%**
- Exp 1.1: 23/31 = **74.2%**

This explains ~5 points of the gap. The remaining **~16% gap is unexplained**.

#### Factor 2: Different vLLM Configuration

| Setting | Exp 1.1 (works) | Exp 2.1.4 (fails) |
|---------|-----------------|-------------------|
| `max_model_len` | 8192 | **16384** |
| `gpu_memory_utilization` | 0.7 | **0.6** |

**Hypothesis**: Changing `max_model_len` to 16384 with lower memory utilization may cause issues with KV cache allocation or model behavior.

#### Factor 3: Consistently Missing Fields

Exp 1.1 (74.2%) fails on these 8 fields that Phase 4 (allegedly) extracted:

| Field | Expected | Got in Exp 1.1 |
|-------|----------|----------------|
| propiedad_numero | 3636 | null |
| propiedad_folio | 35 | null |
| propiedad_libro | 41 | null |
| propiedad_municipio | "Escuintla" | null |
| propiedad_departamento | "Escuintla" | null |
| local_area_m2 | 1500.0 | null |
| incremento_indice | "CPI de Guatemala" | partial match |
| exclusividad_lista | (long list) | null |

**Note**: These are NOT entity confusion errors. The arrendador_* fields are ALL correct in Exp 1.1.

### Key Insight: Layer 2 at 58% Is Actually Good

Layer 2 (SAT-style extraction) achieving 58% accuracy on 31 fields is reasonable performance for a 1.7B model:
- This is per-field extraction (43 LLM calls)
- 45% of remaining errors are entity confusion (hard problem)
- Entity confusion requires semantic understanding, not prompt engineering

### Open Questions

1. **Why did Phase 4 bulk extraction return 930 tokens but Exp 2.1.4 returns 3 tokens?**
   - Same model (Qwen3-1.7B), different configs

2. **Did Phase 4 actually extract propiedad_* fields?**
   - No raw JSON output preserved from Phase 4 run
   - Cannot verify actual field-level extraction

3. **Is the vLLM config the culprit for Exp 2.1.4 failure?**
   - Exp 1.1 used default config → works (74.2%)
   - Exp 2.1.4 used custom config → fails (0%)

---

## Layer 1 Isolation Experiments (PLANNED)

### Objective

Determine why Layer 1 bulk extraction sometimes works (Exp 1.1: 74.2%) and sometimes fails (Exp 2.1.4: 0%), and recover Phase 4's 91.7% performance.

### Experiment Plan

#### Exp 3.1: Reproduce Phase 4 Exactly

**Goal**: Verify Phase 4's 91.7% claim by reproducing exact conditions.

**Setup**:
- Script: `benchmark/extract_v2.py` (original Phase 4 script)
- Schema: `poc/schemas/minuta_schema.json` (54 fields)
- Ground truth: Restore original 54-field ground truth (with _texto pairs)
- vLLM config: Same as Phase 4 (max_model_len=8192, gpu_memory_utilization=0.7)
- Model: Qwen/Qwen3-1.7B
- **Critical**: NO max_tokens parameter (per Phase 4 findings)

**Success criteria**: Achieve 91.7% or explain why not.

**Deliverable**: Raw JSON with field-level results to compare.

#### Exp 3.2: vLLM Configuration Sweep

**Goal**: Identify if vLLM config affects bulk extraction.

**Variables**:
| Config | Values |
|--------|--------|
| max_model_len | 8192, 12288, 16384 |
| gpu_memory_utilization | 0.6, 0.7, 0.8 |

**Setup**:
- Script: `benchmark/extract_v2.py`
- Schema: `graph_extraction/schemas/minuta_schema.json` (43 fields)
- 9 runs total (3 × 3 matrix)

**Success criteria**: Identify which config combinations produce non-empty output.

#### Exp 3.3: Schema Impact Test

**Goal**: Determine if 54-field vs 43-field schema affects extraction quality.

**Setup** (run twice):
1. `poc/schemas/minuta_schema.json` (54 fields with _texto pairs)
2. `graph_extraction/schemas/minuta_schema.json` (43 fields)

Same vLLM config for both. Compare:
- Field coverage (how many non-null)
- Accuracy (adjusted for comparable fields)
- Token output count

**Success criteria**: Quantify schema impact.

#### Exp 3.4: Prompt Complexity Analysis

**Goal**: Identify if prompt length/complexity causes model to return empty `{}`.

**Variables**:
| Prompt variant | Description |
|----------------|-------------|
| Full (43 fields) | Current prompt |
| Reduced (20 fields) | Top-half of schema only |
| Reduced (10 fields) | Critical fields only |

**Success criteria**: Find threshold where model stops returning empty output.

### Decision Gates

| After Exp | Decision |
|-----------|----------|
| 3.1 | If 91.7% reproduced → Phase 4 was valid, investigate what broke |
| 3.1 | If <91.7% → Phase 4 claim was inflated by _texto or other factors |
| 3.2 | If config matters → Document optimal vLLM settings |
| 3.3 | If 54-field works better → Consider restoring _texto pairs |
| 3.4 | If prompt length matters → Consider chunked extraction approach |

### Priority

1. **Exp 3.2 first** — fastest to rule out config as root cause
2. **Exp 3.1 second** — verify Phase 4 baseline
3. **Exp 3.3/3.4** — only if 3.1 and 3.2 don't explain the issue
