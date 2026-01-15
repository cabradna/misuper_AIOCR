# Phase 05 — Experimental Plan

**Created:** 2026-01-13
**Status:** Planning
**Document Type:** Research Design

---

## Executive Summary

This document defines a systematic experimental approach to improve extraction accuracy from the current 74.2% baseline. We isolate variables, test hypotheses, and document findings to inform architectural decisions.

**Current State:**
- Model: qwen3-1.7b
- Accuracy: 74.2% (23/31 fields)
- Hallucination Rate: 0%
- Temperature: 0.0 (deterministic)
- Multi-sample benefit: None (all samples identical)

**Key Questions:**
1. Can temperature variation unlock the multi-sample mechanism's value?
2. Can passage-based extraction recover the 8 missed fields?
3. Would a VLM fundamentally outperform text-based extraction?

---

## Background

### Problem Statement

Our extraction pipeline achieves 74.2% accuracy with perfect precision (0% hallucinations), but 8 fields consistently return null:

| Field | Expected | Issue Category |
|-------|----------|----------------|
| `propiedad_numero` | 3636 | Structural (registry block) |
| `propiedad_folio` | 35 | Structural (registry block) |
| `propiedad_libro` | 41 | Structural (registry block) |
| `propiedad_municipio` | Escuintla | Structural (registry block) |
| `propiedad_departamento` | Escuintla | Structural (registry block) |
| `local_area_m2` | 1500.0 | Regression (was working) |
| `exclusividad_lista` | long list | Complex enumeration |
| `incremento_indice` | with quotes | Format mismatch |

**Critical Observation:** All information exists in the source markdown. The model unanimously fails to extract these fields across all 3 samples (temperature=0.0 produces identical outputs).

### Current Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│ LangGraph Multi-Sample Extraction                               │
├─────────────────────────────────────────────────────────────────┤
│ initialize → bulk_sample(×3) → resolve_conflicts → finalize     │
│                    ↓                    ↓                       │
│              [temp=0.0]           [0 conflicts]                 │
│            [all identical]      [no resolution]                 │
└─────────────────────────────────────────────────────────────────┘
```

The multi-sample architecture was designed to handle conflicts, but with deterministic sampling, conflicts never occur.

---

## Experiment Series 1: Temperature Variation

### Research Question

**RQ1:** Does increasing temperature introduce beneficial diversity in extraction samples, enabling conflict resolution to improve accuracy?

### Hypothesis

**H1:** At temperature > 0, samples will diverge on uncertain fields. Conflict resolution can then select the correct value when at least one sample finds it.

**H1-null:** Higher temperature increases randomness without improving accuracy, potentially increasing hallucinations.

### Independent Variable

| Variable | Values | Rationale |
|----------|--------|-----------|
| Temperature | 0.0, 0.2, 0.3, 0.5, 0.7 | Range from deterministic to exploratory |

### Dependent Variables

| Variable | Measurement | Expected Direction |
|----------|-------------|-------------------|
| Accuracy | TP / (TP + FN) | Increase (if H1) |
| Hallucination Rate | FP / (TN + FP) | Risk of increase |
| Conflicting Field Count | # fields with >1 unique value | Increase |
| Sample Diversity | std dev of extractions | Increase |

### Controlled Variables

| Variable | Value | Why Controlled |
|----------|-------|----------------|
| Model | qwen3-1.7b | Isolate temperature effect |
| N samples | 3 | Match baseline |
| Schema | 43 fields | Match baseline |
| Document | LOI_LT_MASAGUA.md | Match baseline |
| Prompt | bulk_extraction.yaml | Match baseline |

### Experimental Design

#### Experiment 1.1: Uniform Temperature Sweep

**Objective:** Find optimal uniform temperature.

| Run | Temperature | Expected Outcome |
|-----|-------------|------------------|
| 1.1a | 0.0 | Baseline (reconfirm) |
| 1.1b | 0.2 | Mild diversity |
| 1.1c | 0.3 | Moderate diversity |
| 1.1d | 0.5 | High diversity |
| 1.1e | 0.7 | Very high diversity (risk of hallucination) |

**Protocol:**
```bash
# For each temperature T in [0.0, 0.2, 0.3, 0.5, 0.7]:
1. Set llm_temperature = T in config.py
2. Run: python3 benchmark/extract_v2_graph.py --model qwen3-1.7b --save
3. Rename output: mv benchmark/results-v2/qwen3-1.7b-graph.json \
                     benchmark/results-v2/exp1.1/qwen3-1.7b-temp-{T}.json
4. Record metrics in results table
```

#### Experiment 1.2: Variable Temperature Across Samples

**Objective:** Test if combining deterministic baseline with exploratory samples improves accuracy.

**Configuration:**
```python
sample_temperatures = [0.0, 0.3, 0.6]
# Sample 1: Deterministic baseline (anchor)
# Sample 2: Moderate exploration
# Sample 3: High exploration
```

**Rationale:**
- Sample 1 provides reliable baseline
- Samples 2-3 may "find" values the deterministic run misses
- Conflict resolution picks the best answer

**Implementation Required:**
- Modify `bulk_sampler.py` to accept per-sample temperatures
- Pass temperature to `call_llm_json()`

### Success Criteria

| Criterion | Threshold | Rationale |
|-----------|-----------|-----------|
| Accuracy improvement | > 74.2% | Must beat baseline |
| Hallucination rate | ≤ 5% | Cannot sacrifice precision |
| Conflict count | > 0 | Proves diversity exists |
| Statistical significance | p < 0.05 | Results not due to chance |

### Risk Analysis

| Risk | Probability | Impact | Mitigation |
|------|-------------|--------|------------|
| Increased hallucinations | Medium | High | Monitor FP rate, abort if > 10% |
| No improvement | Medium | Low | Move to Experiment 2 |
| Inconsistent results | Low | Medium | Run each config 3× for stability |

### Results Template

```markdown
## Experiment 1.1 Results

| Temperature | Accuracy | Halluc. Rate | Conflicts | Latency |
|-------------|----------|--------------|-----------|---------|
| 0.0 | 74.2% | 0% | 0 | 21,755ms |
| 0.2 | X.X% | X.X% | X | Xms |
| 0.3 | X.X% | X.X% | X | Xms |
| 0.5 | X.X% | X.X% | X | Xms |
| 0.7 | X.X% | X.X% | X | Xms |

### Analysis

**Best temperature:** X.X
**Accuracy delta:** +X.X%
**Tradeoffs:** [observations]

### Recommendation

[Continue with temp=X.X / Move to Experiment 2 / Combine approaches]
```

---

## Experiment Series 2: Dual-Layer Extraction with Schema-Driven Passage Retrieval

### Research Question

**RQ2:** Does adding a second extraction layer (passage-based) improve accuracy, and can agreement/disagreement between layers provide meaningful signal?

### Hypotheses

**H2a:** Passage-based extraction will recover fields that bulk extraction misses due to attention dilution.

**H2b:** When both layers agree, the result is more likely correct than either layer alone.

**H2c:** Disagreements between layers identify fields that need additional validation.

**H2-null:** The second layer adds latency without improving accuracy or providing useful signal.

### Approach: Dual-Layer Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│ Dual-Layer Extraction Pipeline                                   │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  LAYER 1: Bulk Extraction (existing)                            │
│  ───────────────────────────────────                            │
│  Input: Full document (14K chars)                               │
│  Strength: Broad context, can infer                             │
│  Weakness: Attention dilution                                   │
│                                                                 │
│  LAYER 2: Passage Extraction (new, schema-driven)               │
│  ─────────────────────────────────────────────────              │
│  For ALL fields (not just nulls):                               │
│    1. Extract keywords from field description                   │
│    2. Search document for keyword matches                       │
│    3. Cluster nearby matches → organic passage groups           │
│    4. Extract fields from focused passages (~800 chars)         │
│                                                                 │
│  FUSION: Compare layers                                         │
│  ───────────────────────                                        │
│  Track per-field: AGREEMENT | DISAGREEMENT | ABSENT | ONE_FOUND │
│  (No confidence scores yet — collect data first)                │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

### Key Design Decision: Schema-Driven Retrieval

**Problem with hardcoded patterns:** Not generalizable to new document types.

**Solution:** Field descriptions drive retrieval. No document-specific configuration.

```python
# Field description is the source of search terms
"propiedad_numero": "Número de finca inscrita en el Registro de la Propiedad..."

# Extracted keywords (automatic):
["propiedad", "numero", "Registro", "Propiedad", "finca", "inscrita"]

# Search document, cluster nearby matches, extract passage
```

### Independent Variables

| Variable | Values | Rationale |
|----------|--------|-----------|
| Context window | 600, 800, 1000 chars | Balance focus vs context |
| Cluster threshold | 400, 600, 800 chars | How close = same passage |
| Keyword extraction | Simple split, NLP-enhanced | Complexity vs effectiveness |

### Dependent Variables (Tracking, NOT Scoring)

| Metric | Description |
|--------|-------------|
| **Agreement count** | Fields where Layer 1 == Layer 2 (both non-null, same value) |
| **Disagreement count** | Fields where Layer 1 ≠ Layer 2 (both non-null, different values) |
| **Layer 1 only** | Layer 1 found value, Layer 2 null |
| **Layer 2 only** | Layer 2 found value, Layer 1 null (recovery) |
| **Both absent** | Both layers returned null |
| **Accuracy by outcome** | % correct for each outcome type |

**Important:** We will NOT assign confidence scores until we have empirical data on outcome→accuracy correlation.

### Experimental Design

#### Experiment 2.1: Baseline Dual-Layer

**Objective:** Establish dual-layer performance and collect agreement/disagreement data.

**Protocol:**
```python
# 1. Run Layer 1 (existing bulk extraction)
bulk_results = bulk_sample(document, schema)

# 2. Run Layer 2 (new passage extraction)
passage_results = passage_sample(document, schema)

# 3. Compare and track outcomes
for field in schema.properties:
    v1 = bulk_results.get(field)
    v2 = passage_results.get(field)

    outcome = classify_outcome(v1, v2)  # AGREEMENT, DISAGREEMENT, etc.
    is_correct = check_against_ground_truth(field, v1, v2)

    # Record for analysis
    log_outcome(field, outcome, v1, v2, is_correct)
```

**Output:** CSV with columns: field, outcome_type, bulk_value, passage_value, ground_truth, is_correct

#### Experiment 2.2: Context Window Sweep

**Objective:** Find optimal passage window size.

| Run | Window Size | Cluster Threshold | Expected Trade-off |
|-----|-------------|-------------------|-------------------|
| 2.2a | 600 chars | 400 chars | Tight focus, may miss context |
| 2.2b | 800 chars | 600 chars | Balanced |
| 2.2c | 1000 chars | 800 chars | More context, may dilute |

#### Experiment 2.3: Retrieval Quality Analysis

**Objective:** Understand why Layer 2 misses fields.

**Protocol:**
```python
for field in fields_where_layer2_null:
    # Did retrieval find any matches?
    keywords = extract_keywords(field, description)
    matches = search_document(document, keywords)

    if not matches:
        reason = "NO_KEYWORD_MATCH"
    elif passage_doesnt_contain_value:
        reason = "WRONG_PASSAGE"
    else:
        reason = "LLM_MISSED_IN_PASSAGE"

    log_retrieval_analysis(field, reason, keywords, matches)
```

### Implementation Requirements

1. **New node:** `graph_extraction/nodes/passage_sampler.py`
   - Input: document text, schema
   - Output: passage_extractions dict
   - Components:
     - `extract_search_terms(field_name, description)` → keywords
     - `search_document(doc, keywords)` → match positions
     - `cluster_by_proximity(positions, threshold)` → passage groups
     - `extract_from_passage(passage, mini_schema)` → values

2. **New node:** `graph_extraction/nodes/layer_fusion.py`
   - Input: bulk_extractions, passage_extractions
   - Output: layer_comparison dict with outcome per field

3. **Updated state:** Add to `ExtractionState`:
   ```python
   bulk_extractions: dict[str, Any]      # Layer 1 results
   passage_extractions: dict[str, Any]   # Layer 2 results
   layer_comparison: dict[str, dict]     # {outcome, bulk_value, passage_value}
   ```

### Success Criteria

| Criterion | Threshold | Rationale |
|-----------|-----------|-----------|
| Layer 2 recovers fields | ≥ 4 of 8 missing | Core hypothesis validation |
| Agreement accuracy | > 85% | Agreements should be reliable |
| Overall accuracy | > 80% | Must beat 74.2% baseline |
| No new hallucinations | ≤ 2 | Cannot sacrifice precision significantly |
| Latency overhead | < 2.5× baseline | Practical for production |

### Risk Analysis

| Risk | Probability | Impact | Mitigation |
|------|-------------|--------|------------|
| Keyword extraction misses | Medium | Medium | Improve field descriptions |
| Clustering too aggressive | Low | Medium | Tune threshold parameter |
| Layer 2 adds hallucinations | Low | High | Monitor FP rate closely |
| Disagreements hard to resolve | Medium | Medium | Collect data, develop heuristics |
| Latency unacceptable | Low | Medium | Profile, optimize hot paths |

### Results Template

```markdown
## Experiment 2.1 Results: Dual-Layer Baseline

### Overall Metrics
| Metric | Layer 1 Only | Dual-Layer | Delta |
|--------|--------------|------------|-------|
| Accuracy | 74.2% | X.X% | +X.X% |
| Hallucinations | 0 | X | +X |
| Latency | 21,755ms | Xms | +Xms |

### Outcome Distribution
| Outcome | Count | % Correct | Notes |
|---------|-------|-----------|-------|
| AGREEMENT | X | X% | Both layers agree |
| DISAGREEMENT | X | X% | Different values |
| LAYER1_ONLY | X | X% | Bulk found, passage missed |
| LAYER2_ONLY | X | X% | Passage recovered |
| BOTH_ABSENT | X | N/A | Neither found |

### Per-Field Analysis (8 previously failing)
| Field | Layer 1 | Layer 2 | Outcome | Correct? |
|-------|---------|---------|---------|----------|
| propiedad_numero | null | X | LAYER2_ONLY | Y/N |
| ... | ... | ... | ... | ... |

### Insights
- [Observations about agreement/disagreement patterns]
- [Which outcome types correlate with correctness]
- [Recommendations for confidence scoring]
```

---

## Experiment Series 3: Vision Language Model (VLM)

### Research Question

**RQ3:** Does processing the document as a visual image (VLM) improve extraction accuracy compared to text-only processing (LLM)?

### Hypothesis

**H3:** Visual structure (tables, spatial layout, formatting) provides disambiguation cues that are lost in text extraction. A VLM processing the PDF directly will better extract visually-structured fields.

**H3-null:** The text representation contains sufficient information; VLM provides no benefit while increasing compute cost.

### Theoretical Foundation

#### Information Loss in PDF→Text Conversion

| Information Type | Preserved in Text? | Impact on Extraction |
|------------------|-------------------|---------------------|
| Words/sentences | Yes | Core content available |
| Paragraph order | Yes | Sequence preserved |
| Spatial position | No | "Top-right corner" lost |
| Table structure | Partial | Columns may merge |
| Visual grouping | No | Related items separated |
| Font/formatting | No | Emphasis lost |

#### Why This Matters for Our Failures

The 5 property registration fields are likely in a **visual block** in the PDF:

```
┌────────────────────────────────────────┐
│ Registro de la Propiedad               │
│ ──────────────────────                 │
│ Número: 3,636    Folio: 35             │
│ Libro: 41        De: Escuintla         │
└────────────────────────────────────────┘
```

A VLM **sees** this as a cohesive unit. A text LLM sees:
```
...Registro de la Propiedad Número 3636 Folio 35 Libro 41 De Escuintla...
```

The structural cues are gone.

### Independent Variables

| Variable | Values | Rationale |
|----------|--------|-----------|
| Model type | LLM (text), VLM (image) | Core comparison |
| VLM model | Qwen3-VL-2B, Gemini Vision | Size-matched comparison |
| Image resolution | 1024px, 2048px | Quality vs compute |
| Page handling | Single, Multi-page concat | Document structure |

### Controlled Variables

| Variable | Value | Why Controlled |
|----------|-------|----------------|
| Schema | 43 fields | Match baseline |
| Ground truth | LOI_ground_truth.json | Match baseline |
| Prompt content | Same field descriptions | Isolate modality effect |

### Experimental Design

#### Experiment 3.0: Visual Inspection (Pre-requisite)

**Objective:** Confirm property registration is visually structured in source PDF.

**Protocol:**
1. Open `misuper_docs/LOI LT MASAGUA.pdf`
2. Locate property registration section
3. Document: Is it in a table? Visual block? Inline text?
4. Screenshot the relevant section for reference

**Decision gate:** If property registration is NOT visually distinct, skip VLM experiments.

#### Experiment 3.1: Cloud VLM Validation

**Objective:** Quick validation of VLM hypothesis using cloud API.

**Protocol:**
```bash
# Using Gemini Vision API (already have key)
1. Convert PDF page to image
2. Send to Gemini Vision with extraction prompt
3. Compare accuracy to text-based baseline
```

**Cost estimate:** ~$0.01-0.05 per page

#### Experiment 3.2: Local VLM Benchmark

**Objective:** Full benchmark with local Qwen3-VL-2B.

**Prerequisites:**
- Qwen3-VL-2B model downloaded
- vLLM VLM support configured
- Image preprocessing pipeline

**Protocol:**
```bash
1. Start vLLM with Qwen3-VL-2B
2. Run benchmark with image input
3. Compare metrics to text baseline
```

### Resource Requirements

| Resource | LLM (current) | VLM (proposed) | Delta |
|----------|---------------|----------------|-------|
| VRAM | ~4 GB | ~6-8 GB | +50-100% |
| Inference time | ~7s | ~10-15s (est.) | +50-100% |
| Preprocessing | None | PDF→Image | New step |

### Success Criteria

| Criterion | Threshold | Rationale |
|-----------|-----------|-----------|
| Accuracy improvement | > 80% | Must justify compute cost |
| Property fields recovered | ≥ 4 of 5 | Core hypothesis validation |
| Hallucination rate | ≤ 5% | Cannot sacrifice precision |
| Latency | < 3× baseline | Practical for production |

### Risk Analysis

| Risk | Probability | Impact | Mitigation |
|------|-------------|--------|------------|
| No improvement | Medium | Low | Stay with text LLM |
| Higher hallucinations | Medium | High | Monitor FP rate closely |
| Resource constraints | Medium | Medium | Start with cloud API test |
| Multi-page complexity | High | Medium | Start with single-page test |

---

## Experiment Series 4: Hybrid Approaches

### Research Question

**RQ4:** Can combining multiple approaches (temperature + passage + VLM) achieve better results than any single approach?

### Potential Combinations

| Hybrid | Components | Rationale |
|--------|------------|-----------|
| A | Temp variation + Passage retrieval | Diversity + Focus |
| B | LLM coarse + VLM targeted | Text efficiency + Visual precision |
| C | All three | Maximum coverage |

**Status:** Planned after Series 1-3 results inform optimal combinations.

---

## Execution Plan

### Phase 1: Temperature Experiments (First Priority)

```
Week N:
├── Day 1: Experiment 1.1a-1.1c (temps 0.0, 0.2, 0.3)
├── Day 2: Experiment 1.1d-1.1e (temps 0.5, 0.7)
├── Day 3: Analysis and documentation
├── Day 4: Experiment 1.2 (variable temperatures) if warranted
└── Day 5: Final analysis, decision point
```

**Decision Point:** Based on results, proceed to Series 2, 3, or 4.

### Phase 2: Passage-Based Extraction (If Temp Insufficient)

```
Week N+1:
├── Day 1-2: Implement passage retriever node
├── Day 3: Implement targeted extractor node
├── Day 4: Run Experiment 2.1 (regex retrieval)
├── Day 5: Run Experiment 2.2 (context window)
└── Day 6: Analysis, decision point
```

### Phase 3: VLM Exploration (If Text Approaches Insufficient)

```
Week N+2:
├── Day 1: Experiment 3.0 (visual inspection)
├── Day 2: Experiment 3.1 (cloud VLM validation)
├── Day 3-4: Experiment 3.2 (local VLM benchmark) if validated
└── Day 5: Final analysis, architecture decision
```

---

## Results Repository Structure

```
benchmark/results-v2/
├── exp1.1/                    # Temperature sweep
│   ├── qwen3-1.7b-temp-0.0.json
│   ├── qwen3-1.7b-temp-0.2.json
│   ├── qwen3-1.7b-temp-0.3.json
│   ├── qwen3-1.7b-temp-0.5.json
│   └── qwen3-1.7b-temp-0.7.json
├── exp1.2/                    # Variable temperature
│   └── qwen3-1.7b-temp-varied.json
├── exp2.1/                    # Passage retrieval
│   └── qwen3-1.7b-targeted.json
├── exp2.2/                    # Context window
│   ├── context-200.json
│   ├── context-500.json
│   └── context-1000.json
├── exp3.1/                    # Cloud VLM
│   └── gemini-vision.json
└── exp3.2/                    # Local VLM
    └── qwen3-vl-2b.json
```

---

## Documentation Requirements

### Per-Experiment Documentation

Each experiment MUST produce:

1. **Configuration snapshot** - Exact settings used
2. **Raw results JSON** - Full extraction output
3. **Metrics summary** - Accuracy, hallucination rate, latency
4. **Sample analysis** - Per-field breakdown for changed fields
5. **Observations** - Unexpected behaviors, patterns noticed
6. **Recommendation** - Proceed, iterate, or abandon

### Final Report Structure

```markdown
# Experimental Results Summary

## Executive Summary
[Key findings in 3-5 bullets]

## Best Configuration Found
[Model, temperature, approach, expected accuracy]

## Detailed Results by Series
### Series 1: Temperature
### Series 2: Passage-Based
### Series 3: VLM

## Recommendations
[Architecture decisions based on findings]

## Next Steps
[What to implement in production]
```

---

## Change Log

| Date | Change |
|------|--------|
| 2026-01-13 | Initial experimental plan created |
| 2026-01-13 | Added detailed experimental design for all series |
| 2026-01-13 | Added execution plan and documentation requirements |
| 2026-01-13 | **Series 1 completed**: Temperature variation (0.0-0.7) showed zero conflicts |
| 2026-01-13 | **Exp 1.1 completed**: Improved field descriptions showed 0% accuracy change |
| 2026-01-13 | **Series 2 redesigned**: Dual-layer architecture with schema-driven passage retrieval |
| 2026-01-13 | **Key insight**: Track agreement/disagreement, don't assign confidence scores yet |
