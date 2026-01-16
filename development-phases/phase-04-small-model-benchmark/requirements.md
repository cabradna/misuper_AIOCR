# Phase 04 — Small Model Benchmark: Requirements

## Functional Requirements

### FR-01: Model Loading

**WHEN** a model is selected for benchmarking
**THE SYSTEM SHALL**:
- Start vLLM server with specified model
- Wait for server ready (health check)
- Log actual VRAM usage after loading

### FR-02: Extraction Quality Benchmark

**WHEN** running quality benchmarks
**THE SYSTEM SHALL**:
- Load 5 ground truth LOI documents
- Extract text from PDFs
- Send extraction prompt to vLLM
- Parse JSON response
- Compare extracted fields against ground truth (fuzzy match, 85% threshold)
- Calculate accuracy percentage

### FR-03: Performance Metrics

**WHEN** running benchmarks
**THE SYSTEM SHALL** capture:

| Metric | Unit | Purpose |
|--------|------|---------|
| VRAM (idle) | MB | Hardware recommendations |
| VRAM (peak) | MB | Memory headroom needed |
| Throughput | tokens/sec | Speed comparison |
| Latency | ms | User experience |
| Token count (in/out) | tokens | Cost estimation |

### FR-04: Baseline Comparison

**WHEN** scoring extraction quality
**THE SYSTEM SHALL**:
- Compare against Gemini 3 Pro baseline
- Calculate delta (local model accuracy - Gemini accuracy)
- Flag models below 85% threshold

### FR-05: Results Storage

**WHEN** benchmarks complete
**THE SYSTEM SHALL**:
- Save per-model results as JSON
- Generate summary CSV
- Support incremental runs (skip existing results)

### FR-06: Resumable Execution

**WHEN** running full benchmark suite
**THE SYSTEM SHALL**:
- Support `--skip-existing` flag
- Continue from where it left off if interrupted
- Clear GPU memory between models

---

## Non-Functional Requirements

### NFR-01: Reliability

- Graceful error handling (continue on model failure)
- GPU memory cleanup between tests
- Timeout protection (5 min max per model)

### NFR-02: Observability

- Progress logging: `[1/26] model-name`
- Real-time VRAM reporting
- Summary at completion

### NFR-03: Reproducibility

- Fixed temperature (0) for deterministic output
- Same prompts across all models
- Hardware specs logged with results

### NFR-04: Simplicity

- Single command to run all benchmarks
- Single command to run one model
- Human-readable output formats (JSON, CSV)

---

## Data Requirements

### Ground Truth Documents

| Requirement | Specification |
|-------------|---------------|
| Count | 5 LOI documents |
| Source | `misuper_docs/` |
| Format | JSON with field: expected_value pairs |
| Fields | empresa, representante, fecha, direccion, monto, plazo, objeto |

### Ground Truth Format

```json
{
  "source_file": "LOI_001.pdf",
  "fields": {
    "empresa": "Expected Company Name",
    "fecha": "Expected Date",
    ...
  }
}
```

---

## Quality Thresholds

| Tier | Accuracy vs Gemini | Recommendation |
|------|-------------------|----------------|
| **Recommended** | ≥90% | Production-ready |
| **Acceptable** | 85-89% | Cost-sensitive use |
| **Limited** | 75-84% | With human review |
| **Not Recommended** | <75% | Do not deploy |

---

## Acceptance Criteria

| ID | Requirement | Criteria |
|----|-------------|----------|
| FR-01 | Model loading | vLLM starts, VRAM captured |
| FR-02 | Quality benchmark | Accuracy calculated for all 5 docs |
| FR-03 | Performance metrics | All 5 metrics captured |
| FR-04 | Baseline comparison | Delta vs Gemini shown |
| FR-05 | Results storage | JSON + CSV generated |
| FR-06 | Resumable | `--skip-existing` works |
| NFR-01 | Reliability | Continues after model failure |
| NFR-02 | Observability | Progress visible during run |

---

## Out of Scope

| Feature | Reason |
|---------|--------|
| Stability testing (30 min) | Not relevant to task accuracy |
| Load testing (concurrent) | Low-concurrency use case |
| MGSM/MMLU benchmarks | Academic metrics, not our task |
| Multi-GPU testing | Single GPU target deployment |
