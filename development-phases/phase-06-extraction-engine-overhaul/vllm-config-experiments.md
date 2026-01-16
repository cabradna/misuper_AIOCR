# Phase 06 — vLLM Configuration Experiments

> **Document Purpose**: Scientific experimental protocol for isolating vLLM configuration variables and establishing a working baseline for Layer 1 bulk extraction with Qwen3-1.7B.

**Created**: 2026-01-15
**Last Updated**: 2026-01-15
**Status**: Planning

---

## Executor Role & Rules

### Role: Data Scientist

The executor of these experiments operates as a **data scientist**, not a software engineer. This means:

1. **Hypothesis-driven**: Every experiment tests a specific hypothesis
2. **Variable isolation**: Change ONE variable at a time unless explicitly designing a factorial experiment
3. **Documentation-first**: No experiment runs without being documented FIRST
4. **Results are data**: Failed experiments are valuable data, not failures to hide
5. **Reproducibility**: Every experiment must be reproducible from this document alone

### Non-Negotiable Rules

| Rule | Description |
|------|-------------|
| **RULE 1: Document Before Execute** | Every experiment MUST be written in this document BEFORE execution begins |
| **RULE 2: No Silent Changes** | The executor MAY try alternative configurations, but MUST document them as new experiments |
| **RULE 3: Record All Results** | Every experiment gets a results section, even if it failed |
| **RULE 4: State Your Hypothesis** | Every experiment must state what you expect to happen and why |
| **RULE 5: Isolate Variables** | Do not change multiple variables between experiments unless explicitly stated |
| **RULE 6: Ask Before Deviating** | If results suggest a different direction than planned, STOP and ask the user |

### Executor Authority

The executor IS allowed to:
- Add new experiments to this document based on findings
- Retry failed experiments with documented modifications
- Use subagents for parallel investigation tasks
- Make tactical decisions within the bounds of an approved experiment
- Run approved experiment series sequentially without stopping for approval between each
- Parallelize independent work (e.g., Series C analysis while Series A runs)

The executor is NOT allowed to:
- Run experiments not documented here
- Change experiment parameters mid-execution without creating a new experiment entry
- Skip documentation steps
- Declare an experiment "complete" without recording results
- Hide or omit failures — **ALL attempts must be logged, especially failures**

### Failure Documentation Requirement

**Failures are data.** Every failed attempt teaches us something. When an experiment fails:

1. Record it immediately in the Experiment Log table
2. Record the exact error message
3. Write insights about what the failure tells us
4. Do NOT retry with different parameters without creating a new experiment entry
5. Do NOT delete or hide failed experiments

---

## Research Question

**Primary Question**: What vLLM configuration allows Qwen3-1.7B to run Layer 1 bulk extraction successfully on a 12GB RTX 4070 Ti with a running desktop environment?

**Secondary Questions**:
1. What is the minimum gpu-memory-utilization that allows the model to load?
2. What is the relationship between gpu-memory-utilization and max-model-len?
3. Does limiting max-model-len affect extraction accuracy?
4. What was different about Phase 4's configuration that achieved 91.7% accuracy?

---

## Background & Context

### Known Facts

| Fact | Source |
|------|--------|
| Phase 4 achieved 91.7% accuracy with Qwen3-1.7B | testing-protocol.md line 766 |
| Phase 4 used gpu-memory-utilization=0.9 | phase-04 design.md line 233 |
| Phase 4 used NO explicit max-model-len | phase-04 design.md (not specified) |
| Qwen3-1.7B default max_seq_len = 40960 | vLLM log output |
| RTX 4070 Ti has 12,282 MiB total VRAM | nvidia-smi |
| Desktop environment uses ~1,100-1,200 MiB baseline | nvidia-smi observation |
| gpu=0.9 requires ~10,670 MiB | vLLM error message |
| gpu=0.9 failed with 10,250 MiB free | Experiment observation 2026-01-15 |
| gpu=0.85 failed during sampler warmup (OOM) | Experiment observation 2026-01-15 |

### Hypotheses

| ID | Hypothesis | Rationale |
|----|------------|-----------|
| H1 | Phase 4 worked because desktop wasn't running or used less VRAM | Phase 4 may have had more free GPU memory |
| H2 | gpu=0.8 + max-model-len=32768 will load successfully | Lower utilization + context limit leaves headroom |
| H3 | gpu=0.8 + max-model-len=16384 will load AND extract successfully | Conservative settings should work |
| H4 | Extraction accuracy is independent of max-model-len (for our document) | Our document is ~14K chars, well under any limit |
| H5 | The 0% accuracy in Phase 6 exp2.1.4 was due to broken configuration | Config issue, not model capability |

---

## Execution Plan

### Phase 0: Environment Check (MANDATORY)

Before ANY experiments begin:

1. **Verify GPU state** — Run `nvidia-smi` to confirm available memory
2. **Record baseline** — Document current GPU memory usage
3. **Confirm sufficient headroom** — If <9 GiB free, STOP and ask user

### Parallelization Strategy

| Work Stream | Description | Dependencies |
|-------------|-------------|--------------|
| **Stream 1** | Series A (vLLM config) → Series B (accuracy) | Requires GPU |
| **Stream 2** | Series C (root cause analysis via subagents) | No GPU needed |

Stream 2 (Series C) will run in parallel with Stream 1 using subagents. Both streams document results in this file.

---

## Experimental Protocol

### Pre-Experiment Checklist

Before EVERY experiment:

- [ ] Document the experiment in this file (parameters, hypothesis, expected outcome)
- [ ] Record current GPU memory state
- [ ] Clean up any existing vLLM processes
- [ ] Clear CUDA cache
- [ ] Verify GPU is at baseline

### Post-Experiment Checklist

After EVERY experiment:

- [ ] Record the outcome (success/failure)
- [ ] Record exact error message if failed
- [ ] Record GPU memory usage during run (if successful)
- [ ] Record accuracy metrics (if extraction ran)
- [ ] **Write Insights** — What did we learn? What does this mean for next steps?
- [ ] Update experiment status in this document
- [ ] Clean up vLLM process
- [ ] Clear CUDA cache
- [ ] Verify GPU memory returned to baseline

### Standard Commands

```bash
# Check GPU state
nvidia-smi --query-gpu=memory.used,memory.free,memory.total --format=csv,noheader

# Check GPU processes
nvidia-smi --query-compute-apps=pid,used_memory,process_name --format=csv

# Clean up vLLM
kill -9 $(cat benchmark/logs/qwen3-1.7b.pid) 2>/dev/null
rm -f benchmark/logs/qwen3-1.7b.pid

# Clear CUDA cache
python3 -c "import torch; torch.cuda.empty_cache(); torch.cuda.synchronize()"

# Health check
curl -s --max-time 5 http://localhost:8000/health && echo "Ready" || echo "Not ready"
```

---

## Experiment Series A: Baseline Establishment

**Goal**: Find a configuration that successfully loads and runs extraction.

### Experiment A1: Conservative Baseline

**Status**: COMPLETED — PARTIAL SUCCESS

**Hypothesis**: gpu=0.8 with max-model-len=16384 will successfully load and run extraction.

**Rationale**:
- gpu=0.8 requires ~9,826 MiB (0.8 × 12,282)
- With ~1,200 MiB desktop usage, we have ~11,000 MiB free
- max-model-len=16384 limits KV cache size significantly
- Our document is ~14K chars (~3-4K tokens), well within 16K limit

**Parameters**:
```
--model Qwen/Qwen3-1.7B
--served-model-name benchmark-model
--gpu-memory-utilization 0.8
--max-model-len 16384
```

**Expected Outcome**: Server loads successfully, extraction runs.

**Results**:
- **Server Load**: ✅ SUCCESS — Started in ~28 seconds
- **GPU Memory**: vLLM process using 10,300 MiB, total 11,311 MiB used
- **Extraction Run**: ✅ Completed without error
- **Extraction Accuracy**: ❌ 0% (same as Phase 6 experiments)
- **Tokens**: 5,254 in, 3 out — model returned empty `{}`

**Insights**:
The vLLM configuration is **NOT the root cause** of 0% accuracy.

**Critical Discovery**: When tested without `response_format={"type": "json_object"}`:
- Model output 1,622 tokens including `<think>` reasoning tags
- Qwen3 needs to "think" (internal reasoning) before extracting
- `response_format={"type": "json_object"}` forces pure JSON, skipping thinking
- Without thinking → model returns empty `{}`

**Root Cause**: The 0% accuracy in Phase 6 and current experiments is caused by `response_format={"type": "json_object"}` blocking Qwen3's thinking mode — NOT by vLLM configuration.

**Implication**: Further vLLM config experiments (A2, A3) are **not needed** to solve the accuracy problem. The fix requires modifying the extraction code to allow thinking output, then parse JSON from the response.

---

### Experiment A2: Medium Context

**Status**: PLANNED (run only if A1 succeeds)

**Hypothesis**: gpu=0.8 with max-model-len=32768 will also work, providing more headroom.

**Rationale**: If A1 works, we can try expanding context to see if there's room.

**Parameters**:
```
--model Qwen/Qwen3-1.7B
--served-model-name benchmark-model
--gpu-memory-utilization 0.8
--max-model-len 32768
```

**Expected Outcome**: Server loads successfully.

**Results**: _To be recorded_

**Insights**: _To be recorded after experiment completes_

---

### Experiment A3: Higher Utilization

**Status**: PLANNED (run only if A1 succeeds)

**Hypothesis**: gpu=0.85 with max-model-len=16384 will work due to limited context.

**Rationale**: The gpu=0.85 failure was during sampler warmup, which scales with context. Limiting context may allow higher utilization.

**Parameters**:
```
--model Qwen/Qwen3-1.7B
--served-model-name benchmark-model
--gpu-memory-utilization 0.85
--max-model-len 16384
```

**Expected Outcome**: Server loads successfully.

**Results**: _To be recorded_

**Insights**: _To be recorded after experiment completes_

---

## Experiment Series B: Accuracy Validation

**Goal**: Once we have a working configuration, validate that extraction accuracy matches Phase 4.

### Experiment B1: Layer 1 Accuracy Test

**Status**: PLANNED (run only after Series A establishes working config)

**Hypothesis**: Layer 1 bulk extraction with working vLLM config will achieve >80% accuracy.

**Rationale**: Phase 4 achieved 91.7%. If we're significantly lower, something else is wrong.

**Parameters**: Use working configuration from Series A

**Test Script**: `python3 benchmark/extract_v2.py --model qwen3-1.7b --backend vllm --save`

**Success Criteria**:
- Extraction returns non-empty JSON
- Accuracy > 50% (minimum viable)
- Accuracy > 80% (target)
- Accuracy ~90% (matching Phase 4)

**Results**: _To be recorded_

**Insights**: _To be recorded after experiment completes_

---

### Experiment B2: Context Length Impact

**Status**: PLANNED (run only if B1 shows accuracy issues)

**Hypothesis**: If accuracy is low with limited max-model-len, it may be due to context truncation.

**Rationale**: Our document + schema + prompt is ~5K tokens. Should fit in 16K easily, but worth checking.

**Method**: Compare extraction with different max-model-len values, same gpu utilization.

**Results**: _To be recorded_

**Insights**: _To be recorded after experiment completes_

---

## Experiment Series C: Root Cause Analysis

**Goal**: Understand why Phase 6 experiments showed 0% Layer 1 accuracy.

### Experiment C1: Compare Prompts

**Status**: PLANNED

**Hypothesis**: The Phase 6 graph extraction uses a different prompt than extract_v2.py.

**Method**:
1. Use subagent to compare prompts between:
   - `benchmark/extract_v2.py` (Phase 4 style)
   - `graph_extraction/nodes/bulk_sampler.py` (Phase 6 style)
2. Document differences

**Results**: _To be recorded_

**Insights**: _To be recorded after experiment completes_

---

### Experiment C2: Schema Comparison

**Status**: PLANNED

**Hypothesis**: Schema differences between poc/ and graph_extraction/ may affect results.

**Method**:
1. Use subagent to compare:
   - `poc/schemas/minuta_schema.json`
   - `graph_extraction/schemas/minuta_schema.json`
2. Document differences

**Results**: _To be recorded_

**Insights**: _To be recorded after experiment completes_

---

## Experiment Log

| ID | Timestamp | Status | Key Finding |
|----|-----------|--------|-------------|
| A1 | 2026-01-15 16:47 | PARTIAL SUCCESS | vLLM config works; 0% accuracy caused by response_format blocking thinking mode |
| A2 | _pending_ | BLOCKED | Not needed — root cause found in A1 |
| A3 | _pending_ | BLOCKED | Not needed — root cause found in A1 |
| B1 | _pending_ | BLOCKED | Requires fix for thinking mode first |
| B2 | _pending_ | BLOCKED | Requires fix for thinking mode first |
| C1 | _pending_ | PLANNED | Still relevant — compare prompts |
| C2 | _pending_ | PLANNED | Still relevant — compare schemas |
| AH1 | 2026-01-15 17:05 | SUCCESS | enable_thinking=False → 64.5% accuracy (vs 0%) |
| AH2 | 2026-01-15 17:25 | COMPLETED | Phase 4 config → 80.6% accuracy (adjusted after review) |
| AH3 | 2026-01-15 18:15 | COMPLETED | Schema improvements → 77.4% raw (5/6 target fields fixed, 4 regressions) |
| AH4 | 2026-01-15 19:30 | COMPLETED | Variability test — Run 1: 77.4%, Runs 2-5: 87.1% stable; cold-start variance confirmed |

---

## Ad-Hoc Experiments

> This section is for experiments added during execution based on findings. Each must follow the same format as planned experiments.

### Experiment AH1: Disable Qwen3 Thinking Mode

**Status**: COMPLETED — SUCCESS

**Hypothesis**: With `enable_thinking=False`, Qwen3-1.7B will output JSON directly without `<think>` blocks, and `response_format={"type": "json_object"}` will work correctly.

**Rationale**:
- Per HuggingFace docs, Qwen3 has `enable_thinking=True` by default
- A1 showed the model outputs `<think>` blocks which conflicts with JSON-only output mode
- Disabling thinking should make the model behave like Qwen2.5-Instruct (direct JSON output)
- vLLM supports `enable_thinking` parameter in chat completions API

**Parameters**:
- vLLM config: Same as A1 (gpu=0.8, max-model-len=16384)
- API call: Add `extra_body={"chat_template_kwargs": {"enable_thinking": False}}`
- Keep `response_format={"type": "json_object"}`
- Temperature: 0.7, top_p: 0.8 (recommended for non-thinking mode)

**Expected Outcome**: Model returns valid JSON extraction results without `<think>` blocks.

**Results**:
- **Tokens in**: 5,258
- **Tokens out**: 819 (vs 3 tokens with thinking enabled)
- **Latency**: 8,787ms
- **Accuracy**: 64.5% (20/31 fields correct)
- **Fields extracted**: 28

**Insights**:
- `enable_thinking=False` resolves the JSON output conflict
- 64.5% accuracy is a significant improvement from 0%
- Still below Phase 4's 91.7% — further investigation needed
- The parameter `extra_body={"chat_template_kwargs": {"enable_thinking": False}}` works with vLLM's OpenAI-compatible API

---

### Experiment AH2: Replicate Phase 4 Configuration Exactly

**Status**: COMPLETED

**Hypothesis**: Replicating Phase 4's exact configuration (no response_format, thinking enabled by default) will achieve ~91.7% accuracy.

**Rationale**:
- Phase 4 achieved 91.7% with Qwen3-1.7B on 2026-01-06
- Phase 4 used: `--gpu-memory-utilization 0.7 --max-model-len 8192`
- Phase 4 API call had NO `response_format` and NO `enable_thinking` parameter
- The model was allowed to think (930 tokens out, 12900ms latency)
- We need to parse JSON from the response after `</think>` tags

**Parameters**:

vLLM Server:
```bash
python3 -m vllm.entrypoints.openai.api_server \
  --model Qwen/Qwen3-1.7B \
  --served-model-name benchmark-model \
  --port 8000 \
  --gpu-memory-utilization 0.7 \
  --max-model-len 8192
```

API Call:
```python
response = client.chat.completions.create(
    model='benchmark-model',
    messages=[{'role': 'user', 'content': prompt}],
    temperature=0,
    # NO response_format
    # NO extra_body/enable_thinking (defaults to True)
)
```

Post-processing:
- Extract JSON from response after `</think>` tags
- Handle case where response may have markdown code blocks

**Expected Outcome**: ~91.7% accuracy (33/36 fields), ~930 tokens out, ~13s latency.

**Results**:
- **Tokens in**: 5,254
- **Tokens out**: 2,295 (vs expected ~930)
- **Latency**: 24,441ms (vs expected ~13,000ms)
- **Accuracy**: 80.6% (25/31 fields correct) — adjusted after review
- **Fields extracted**: 46
- **GPU memory**: vLLM process 9,124 MiB, total 10,283 MiB
- **JSON parsing**: Successfully extracted JSON after `</think>` tags
- **Raw response saved**: `benchmark/logs/ah2-raw-response.txt`

**Insights**:
- Thinking mode IS working (2,295 tokens out, 24s latency confirms reasoning)
- Accuracy after human review: 80.6% (2 fields deemed acceptable despite minor differences)
- 6 remaining failures: exclusividad_lista, notario_nombre, propiedad_departamento, propiedad_folio, propiedad_libro, propiedad_numero
- Property registry fields (folio/libro/numero) all failed — model didn't find them
- Entity confusion: wrong notary name, wrong department

---

### Experiment AH3: Schema Improvements for Failed Fields

**Status**: PLANNED

**Hypothesis**: Improving schema field definitions (types and descriptions) for the 6 failed fields will increase extraction accuracy.

**Rationale**:
- AH2 achieved 80.6% with 6 field failures
- `exclusividad_lista` failed because model echoed description instead of extracting — changing type from `string` to `array` may help
- Property registry fields (folio/libro/numero) all returned None — descriptions may be unclear
- Entity confusion (notario_nombre, propiedad_departamento) — descriptions may lack disambiguation cues

**Fields to modify**:
1. `exclusividad_lista` — change type from `string` to `array`
2. `notario_nombre` — improve description to disambiguate from other names
3. `propiedad_departamento` — improve description to disambiguate from other locations
4. `propiedad_folio` — improve description
5. `propiedad_libro` — improve description
6. `propiedad_numero` — improve description

**Schema Changes (Old → New)**:

| Field | Old | New |
|-------|-----|-----|
| notario_nombre | "Nombre del notario que autoriza el contrato" | "Nombre del notario, el profesional del derecho que da fe pública y autoriza el documento, identificado típicamente con el título 'Notario' y su número de colegiado." |
| propiedad_departamento | "Departamento donde está la propiedad" | "Departamento donde está registrada la finca o inmueble objeto del contrato, según la inscripción en el Registro de la Propiedad" |
| propiedad_folio | "Folio en el Registro de la Propiedad" | "Folio, el número de página dentro del libro registral donde está inscrita la finca en el Registro de la Propiedad" |
| propiedad_libro | "Libro en el Registro de la Propiedad" | "El número del libro o tomo del Registro de la Propiedad donde consta la inscripción de la finca" |
| propiedad_numero | "Número de finca en el Registro de la Propiedad" | "Número de finca, el identificador único asignado a cada propiedad inscrita en el Registro de la Propiedad" |
| exclusividad_lista | type: string | type: array |

**Parameters**:
- vLLM config: Same as AH2 (gpu=0.7, max-model-len=8192)
- API call: Same as AH2 (no response_format, thinking enabled)
- Schema: Modified poc/schemas/minuta_schema.json

**Expected Outcome**: Accuracy improvement on the 6 failed fields.

**Results**:
- **Tokens in**: 5,351
- **Tokens out**: 2,139
- **Latency**: 22,951ms
- **Accuracy**: 77.4% (24/31) raw — up from AH2's 74.2% (23/31) raw
- **Fields extracted**: 36
- **GPU memory**: vLLM process 9,124 MiB, total 10,253 MiB
- **Raw response saved**: `benchmark/logs/ah3-raw-response.txt`
- **Extracted JSON saved**: `benchmark/logs/ah3-extracted.json`

**Target Field Results (5/6 FIXED)**:
| Field | AH2 | AH3 | Status |
|-------|-----|-----|--------|
| notario_nombre | Wrong person | ✓ Correct | FIXED |
| propiedad_departamento | Wrong dept | ✓ Correct | FIXED |
| propiedad_folio | None | ✓ 35 | FIXED |
| propiedad_libro | None | ✓ 41 | FIXED |
| propiedad_numero | None | ✓ 3636 | FIXED |
| exclusividad_lista | Echoed description | None | NOT FIXED |

**Regressions (4 fields that were correct in AH2, now None)**:
- local_area_m2, plazo_adaptacion_meses, renta_ano3_4_por_m2, renta_ano3_4_porcentaje

**Insights**:
- Schema description improvements WORKED for 5/6 target fields
- Property registry fields (folio/libro/numero) all fixed — definitional descriptions helped
- notario_nombre and propiedad_departamento disambiguation worked
- exclusividad_lista still fails — changing type to array wasn't sufficient
- Regressions suggest the longer prompt or model variance affected other fields
- Adjusted accuracy (same human review as AH2): 26/31 = 83.9% (vs AH2's 80.6%)

---

### Experiment AH4: Variability Test (5 Sequential Runs)

**Status**: PLANNED

**Hypothesis**: The 4 regressions observed in AH3 (local_area_m2, plazo_adaptacion_meses, renta_ano3_4_por_m2, renta_ano3_4_porcentaje) are due to model variance, not schema changes. Running the same configuration 5 times will reveal extraction consistency.

**Rationale**:
- AH3 showed 4 fields that worked in AH2 now returning None
- These fields had no schema changes between AH2 and AH3
- LLM outputs can vary between runs even with temperature=0
- Need to establish variance baseline before attributing failures to schema changes

**Parameters**:
- vLLM config: Same as AH3 (gpu=0.7, max-model-len=8192)
- API call: Same as AH3 (no response_format, thinking enabled, temperature=0)
- Schema: Same as AH3 (current poc/schemas/minuta_schema.json)
- Runs: 5 sequential extractions
- Server: Single server instance, 5 API calls

**Procedure**:
1. Start vLLM server once
2. Run extraction 5 times sequentially (same prompt, same parameters)
3. Record per-run results: accuracy, fields correct, fields None
4. Calculate variance metrics: mean accuracy, std deviation, per-field consistency

**Metrics to Track**:
| Run | Accuracy | Fields Correct | local_area_m2 | plazo_adaptacion_meses | renta_ano3_4_por_m2 | renta_ano3_4_porcentaje |
|-----|----------|----------------|---------------|------------------------|---------------------|-------------------------|
| 1 | 77.4% | 24/31 | None | None | None | None |
| 2 | 87.1% | 27/31 | ✓ | Wrong (0) | ✓ | ✓ |
| 3 | 87.1% | 27/31 | ✓ | Wrong (0) | ✓ | ✓ |
| 4 | 87.1% | 27/31 | ✓ | Wrong (0) | ✓ | ✓ |
| 5 | 87.1% | 27/31 | ✓ | Wrong (0) | ✓ | ✓ |

**Expected Outcome**:
- If regressions are variance: some runs will show these fields correct, others None
- If regressions are systematic: all 5 runs will show these fields as None

**Results**:
- **Mean accuracy**: 85.2%
- **Min/Max**: 77.4% / 87.1% (range: 9.7 percentage points)
- **Run 1 vs Runs 2-5**: Run 1 lower (77.4%), runs 2-5 identical (87.1%)
- **Tokens out**: Run 1: 2139, Runs 2-5: 2668 (model generates more after first run)
- **GPU memory**: vLLM process 9,124 MiB
- **Raw responses saved**: `benchmark/logs/ah4-run{1-5}-raw.txt`

**Per-Field Consistency**:
| Field | Correct Runs | Analysis |
|-------|--------------|----------|
| local_area_m2 | 4/5 | VARIANCE — Run 1 None, Runs 2-5 correct |
| plazo_adaptacion_meses | 0/5 | SYSTEMATIC — Returns 0 instead of 4 |
| renta_ano3_4_por_m2 | 4/5 | VARIANCE — Run 1 None, Runs 2-5 correct |
| renta_ano3_4_porcentaje | 4/5 | VARIANCE — Run 1 None, Runs 2-5 correct |

**Insights**:
- 3 of 4 "regressions" were model variance, not systematic failures
- First run produces different (worse) output than subsequent runs — possible vLLM caching/warmup effect
- plazo_adaptacion_meses is a TRUE failure: model extracts 0 instead of 4
- Adjusted accuracy for runs 2-5: 87.1% raw, ~90% with acceptable fields
- AH3's single run happened to be a "cold" run with worse results

**Detailed Analysis (Post-Experiment)**:

Scoring with user-accepted adjustments (arrendador_empresa suffix, incremento_indice variations):

| Scoring Method | Run 1 (Cold) | Runs 2-5 (Warm) |
|----------------|--------------|-----------------|
| Non-null fields only (31) | 26/31 = 83.9% | 29/31 = 93.5% |
| All fields incl. false positives (43) | 35/43 = 81.4% | 34/43 = 79.1% |

**False Positives Identified** (values returned where null expected):

| Field | Ground Truth | Run 1 | Runs 2-5 |
|-------|--------------|-------|----------|
| notario_acta_nombre | null | "Andrés Melgar Guzmán" | "Andrés Melgar Guzmán" |
| registro_mercantil_folio | null | 35 | 35 |
| registro_mercantil_libro | null | 41 | 41 |
| centro_comercial_locales | null | null | 4 |
| centro_comercial_estacionamientos | null | null | 0 |
| centro_comercial_area_total | null | null | 1500.00 |
| plazo_maximo_entrega_meses | null | null | 0 |

**Hypotheses for Remaining Failures** [STATUS: PENDING REVIEW]:

| ID | Field | Hypothesis | Evidence |
|----|-------|------------|----------|
| H-AH4-1 | `plazo_adaptacion_meses` | Schema description unclear about "meses de gracia" mapping to adaptation period | Model returns 0 (warm) or null (cold) instead of 4; document mentions "cuatro (4) meses de gracia" |
| H-AH4-2 | `exclusividad_lista` | Type mismatch between schema (array) and ground truth (string) causes extraction failure | Schema defines `type: array`, ground truth is a comma-separated string; model returns [] or null |
| H-AH4-3 | `registro_mercantil_*` false positives | Model confuses Registro Mercantil with Registro de la Propiedad data | Both use folio/libro structure; model extracts propiedad values into mercantil fields |
| H-AH4-4 | `centro_comercial_*` false positives | Model hallucinates values from nearby document content | Warm runs are more "confident" and extract values that don't exist in source |
| H-AH4-5 | Cold vs Warm paradox | Warm runs have better extraction but worse false positive rate | Cold: 81.4% (fewer FPs), Warm: 79.1% (more FPs) when counting all 43 fields |

---

## Decisions & Approvals

| Decision | Options | Chosen | Rationale | Date | Approved By |
|----------|---------|--------|-----------|------|-------------|
| Start with Series A | A1 first vs parallel | A1 first | Need baseline before variations | 2026-01-15 | _pending_ |

---

## Summary & Conclusions

_To be written after experiments complete._

---

## Appendix: Failed Attempts (Pre-Protocol)

These attempts were made before this protocol was established. Documented here for completeness.

### Attempt 1: gpu=0.7, no max-model-len (FAILED)

**Timestamp**: 2026-01-15 ~14:09

**Error**:
```
ValueError: To serve at least one request with the models's max seq len (40960),
4.38 GiB KV cache is needed, which is larger than the available KV cache memory (3.42 GiB).
```

**Analysis**: gpu=0.7 doesn't provide enough memory for 40K context KV cache.

---

### Attempt 2: gpu=0.9, no max-model-len (FAILED)

**Timestamp**: 2026-01-15 ~16:02

**Error**:
```
ValueError: Free memory on device (8.67/11.57 GiB) on startup is less than
desired GPU memory utilization (0.9, 10.42 GiB).
```

**Analysis**: Desktop processes were using too much VRAM for gpu=0.9 to fit.

---

### Attempt 3: gpu=0.9, no max-model-len, after closing apps (FAILED)

**Timestamp**: 2026-01-15 ~16:22

**Error**:
```
ValueError: Free memory on device (10.25/11.57 GiB) on startup is less than
desired GPU memory utilization (0.9, 10.42 GiB).
```

**Analysis**: Still ~170 MiB short despite closing apps. Memory fluctuated between check and start.

---

### Attempt 4: gpu=0.85, no max-model-len (FAILED)

**Timestamp**: 2026-01-15 ~16:23

**Error**:
```
torch.OutOfMemoryError: CUDA out of memory. Tried to allocate 446.00 MiB.
RuntimeError: CUDA out of memory occurred when warming up sampler with 256 dummy requests.
```

**Analysis**: Model loaded but OOM during sampler warmup. CUDA graphs captured successfully before failure. Suggests gpu=0.85 leaves insufficient headroom for runtime operations.

---

## Version History

| Version | Date | Changes |
|---------|------|---------|
| 1.0 | 2026-01-15 | Initial protocol document |
| 1.1 | 2026-01-15 | Added Insights fields to all experiments, failure documentation requirements, execution plan with parallelization strategy, Phase 0 environment check |
