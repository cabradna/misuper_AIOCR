# Phase 04 Benchmark Protocol v2.0

## CRITICAL: Lessons from v1.0 Failures

The previous benchmark run had fundamental flaws:
1. **Text source inconsistency**: Switched between pdfplumber, pymupdf4llm, and raw PDF
2. **No stderr capture**: OOM errors were seen but never persisted
3. **Batch automation**: Hid failures, memory leaks between runs
4. **Ground truth confusion**: Used incomplete/different ground truth files

This protocol eliminates ALL of these issues.

---

## CRITICAL: Non-Blocking Server Startup (v2.1 Discovery)

**Problem discovered 2026-01-06:**
When starting vLLM servers, combining "start server + wait for health" in a single blocking command caused infinite hangs.

**Root cause:**
```bash
# THIS HANGS FOREVER:
curl -s http://localhost:8000/health   # No timeout!
```

If the server accepts a TCP connection but never responds (stuck loading, partial OOM, etc.), `curl` without a timeout waits **indefinitely**. A health-check loop using this pattern will hang forever on the first curl call.

**Solution: Non-blocking substeps with timeouts**

Each step MUST be a separate, short command. NEVER combine into one blocking command.

```bash
# Step 1: Start server (returns immediately)
python3 -m vllm.entrypoints.openai.api_server ... > log 2>&1 &
echo "PID: $!"

# Step 2: Check health WITH TIMEOUT (separate command, retry manually if needed)
curl -s --max-time 5 http://localhost:8000/health && echo "Ready" || echo "Not ready"

# Step 3: Run extraction (only after confirmed ready)
python3 benchmark/extract_v2.py --model X --backend vllm --save

# Step 4: Cleanup
pkill -9 -f vllm; sleep 2; nvidia-smi --query-gpu=memory.used --format=csv,noheader
```

**Key rules:**
1. **ALWAYS use `--max-time` with curl** (5 seconds is sufficient)
2. **NEVER use blocking loops** that wait for server startup
3. **Start server in background** with `&`, return immediately
4. **Check health separately** - if not ready, wait and retry as separate commands
5. **Each bash command should complete in <10 seconds** under normal operation

---

## API Call Configuration

### JSON Output Enforcement (MANDATORY)

All LLM API calls MUST use `response_format={"type": "json_object"}` to:
1. Prevent prose/explanations in output (reduces tokens)
2. Ensure clean JSON parsing
3. Match how Gemini is called in poc/ (`response_mime_type="application/json"`)

This is set in `extract_v2.py` for both vLLM and Ollama backends.

### Max Tokens Configuration

`max_tokens` is **NOT SET** (removed)

**Critical Discovery (2026-01-06):**
Some models (notably Qwen3) use internal "thinking" tokens that count against `max_tokens`.
With `max_tokens=2000`, qwen3-1.7b returned empty `{}` (0% accuracy).
Without `max_tokens`, the same model achieved **91.7% accuracy**.

**Rationale for removal:**
- Thinking models need token headroom for internal reasoning
- vLLM/model will naturally stop at context limit or EOS token
- Better to let model complete than artificially truncate

**Change log:**
- 2026-01-06: Added `response_format={"type": "json_object"}` after discovering output token bloat
- 2026-01-06: Reduced `max_tokens` from 4096 to 2000 to fit 8K context window
- 2026-01-06: **REMOVED `max_tokens`** after discovering it killed Qwen3 thinking process (0% → 91.7%)

---

## Fixed Test Inputs

### Source Document (IMMUTABLE)
```
misuper_docs/LOI_LT_MASAGUA.md
```
This is the **ONLY** text input for all models. No PDF extraction. No switching sources.

### Ground Truth (IMMUTABLE)
```
misuper_docs/LOI_ground_truth.json
```
54 fields. Manually verified against LOI_LT_MASAGUA.md. Some fields are `null` (not present in document).

### Schema (IMMUTABLE)
```
poc/schemas/minuta_schema.json
```
Defines field names, types, and descriptions for extraction prompt.

---

## Test Execution Protocol

### MANDATORY: Sequential Single-Model Testing

**NO BATCH AUTOMATION.** Each model is tested individually with explicit human verification between runs.

### Per-Model Test Sequence

```
0. PRE-TEST CLEANUP (MANDATORY)
   - Kill all vLLM/Ollama processes (use BOTH methods for reliability):
     pkill -9 -f vllm; pkill -9 -f ollama; pkill -9 -f EngineCore
     # Also kill by process name pattern (catches VLLM::EngineCore):
     pgrep -f "VLLM" | xargs -r kill -9
     pgrep -f "vllm" | xargs -r kill -9
   - Clear CUDA cache:
     python3 -c "import torch; torch.cuda.empty_cache(); torch.cuda.synchronize()"
   - Wait 3 seconds for GPU to release memory
   - Run: nvidia-smi --query-compute-apps=pid --format=csv,noheader
     (MUST be empty - no compute processes)
   - Verify cleanup succeeded before proceeding

1. PRE-TEST VERIFICATION
   - Run: nvidia-smi --query-gpu=memory.used --format=csv,noheader
   - MUST be < 2500 MiB before proceeding
   - If higher: investigate what's using memory, do NOT proceed

2. START MODEL SERVER
   - vLLM: python -m vllm.entrypoints.openai.api_server ...
   - Ollama: ollama run <model>
   - CAPTURE STDERR to file: 2>&1 | tee logs/<model>-stderr.log

3. WAIT FOR READY
   - Health check endpoint (vLLM: /health, Ollama: /api/tags)
   - Timeout: 180 seconds
   - If timeout: RECORD FULL STDERR to results

4. RUN EXTRACTION
   - POST to OpenAI-compatible endpoint
   - Single document: LOI_LT_MASAGUA.md
   - Capture: response JSON, latency, tokens

5. SCORE RESULT
   - Compare to ground_truth.json
   - Normalized matching (lowercase, strip whitespace)
   - Record: fields_correct, fields_total, accuracy%

6. RECORD RESULT IMMEDIATELY
   - Write to: benchmark/results-v2/<model>.json
   - Include: all metrics, stderr excerpt, GPU memory, timestamp

7. STOP SERVER & CLEANUP (MANDATORY)
   - Kill server process explicitly
   - Run: pkill -9 -f vllm; pkill -9 -f ollama; pkill -9 -f EngineCore
   - Run: python3 -c "import torch; torch.cuda.empty_cache(); torch.cuda.synchronize()"
   - Wait 5 seconds for GPU to fully release memory

8. POST-TEST VERIFICATION
   - Run: nvidia-smi (full output to see all processes)
   - MUST be < 2500 MiB before next model
   - If higher: investigate what process is holding memory, do NOT proceed
   - Confirm NO vllm/EngineCore processes remain
```

---

## Scoring Methodology

### Normalized Match Algorithm

```python
def normalize(value):
    if value is None:
        return None
    if isinstance(value, (int, float)):
        return value
    return str(value).lower().strip()

def score_field(extracted, expected):
    e = normalize(extracted)
    g = normalize(expected)

    if g is None:
        # Field not in ground truth - skip scoring
        return None
    if e is None:
        # Model returned null for non-null field
        return 0
    if e == g:
        return 1
    # Numeric comparison for int/float
    if isinstance(g, (int, float)):
        try:
            return 1 if float(e) == g else 0
        except:
            return 0
    return 0

accuracy = sum(scores) / len([s for s in scores if s is not None])
```

### Metrics Captured Per Model

| Metric | Description |
|--------|-------------|
| `fields_correct` | Count of fields matching ground truth |
| `fields_total` | Count of scorable fields (non-null in ground truth) |
| `accuracy_pct` | `fields_correct / fields_total * 100` |
| `fields_extracted` | Count of non-null fields returned by model |
| `hallucinations` | Count of fields where model returned value but ground truth is null |
| `vram_before_mb` | GPU memory before test |
| `vram_peak_mb` | Peak GPU memory during test |
| `vram_after_mb` | GPU memory after cleanup |
| `latency_ms` | Total extraction time |
| `tokens_in` | Input tokens (approximate) |
| `tokens_out` | Output tokens (approximate) |
| `server_start_time_s` | Time to server ready |
| `error` | Error message if failed, null if success |
| `stderr_excerpt` | First 2000 chars of stderr (for debugging) |

---

## Model List (28 Models)

### Tier 1: Expected to Work (<=4B params)
| Model | HF Repo | Backend | Params |
|-------|---------|---------|--------|
| qwen3-0.6b | Qwen/Qwen3-0.6B | vLLM/Ollama | 0.6B |
| qwen3-1.7b | Qwen/Qwen3-1.7B | vLLM/Ollama | 1.7B |
| qwen3-4b | Qwen/Qwen3-4B | vLLM/Ollama | 4B |
| llama32-1b | meta-llama/Llama-3.2-1B-Instruct | vLLM | 1B |
| llama32-3b | meta-llama/Llama-3.2-3B-Instruct | vLLM | 3B |
| smollm2-1.7b | HuggingFaceTB/SmolLM2-1.7B-Instruct | vLLM | 1.7B |
| deepseek-r1-distill-1.5b | deepseek-ai/DeepSeek-R1-Distill-Qwen-1.5B | vLLM | 1.5B |
| granite3-3b | ibm-granite/granite-3.0-3b-a800m-instruct | vLLM | 3B |

### Tier 2: Quantized (may fit)
| Model | HF Repo | Backend | Params |
|-------|---------|---------|--------|
| qwen3-8b-awq | Qwen/Qwen3-8B-AWQ | vLLM | 8B (4-bit) |
| qwen25-14b-awq | Qwen/Qwen2.5-14B-Instruct-AWQ | vLLM | 14B (4-bit) |
| qwen3-14b-awq | Qwen/Qwen3-14B-AWQ | vLLM | 14B (4-bit) |

### Tier 3: Expected OOM (7B+ fp16)
| Model | HF Repo | Backend | Params |
|-------|---------|---------|--------|
| qwen3-7b | Qwen/Qwen3-7B | vLLM | 7B |
| llama31-8b | meta-llama/Llama-3.1-8B-Instruct | vLLM | 8B |
| gemma3-4b | google/gemma-3-4b-it | vLLM | 4B (multimodal) |
| gemma3n-e2b | google/gemma-3n-e2b-it | vLLM | 2B (multimodal) |
| phi4-mini | microsoft/phi-4-mini-instruct | vLLM | 3.8B |
| phi35-mini | microsoft/Phi-3.5-mini-instruct | vLLM | 3.8B |
| gemma2-9b | google/gemma-2-9b-it | vLLM | 9B |
| gemma3-12b | google/gemma-3-12b-it | vLLM | 12B |
| mistral-nemo | mistralai/Mistral-Nemo-Instruct-2407 | vLLM | 12B |
| hermes3-8b | NousResearch/Hermes-3-Llama-3.1-8B | vLLM | 8B |
| starling-7b | Nexusflow/Starling-LM-7B-beta | vLLM | 7B |
| solar-10.7b | upstage/SOLAR-10.7B-Instruct-v1.0 | vLLM | 10.7B |
| yi-coder-9b | 01-ai/Yi-Coder-9B-Chat | vLLM | 9B |
| nemotron-nano-9b | nvidia/Nemotron-4-340B-Instruct | vLLM | 9B |
| deepseek-r1-distill-7b | deepseek-ai/DeepSeek-R1-Distill-Qwen-7B | vLLM | 7B |
| deepseek-r1-0528-qwen3-8b | deepseek-ai/DeepSeek-R1-0528-Qwen3-8B | vLLM | 8B |
| smollm3-3b | HuggingFaceTB/SmolLM3-3B | vLLM | 3B |

---

## Result File Format

Each model test produces: `benchmark/results-v2/<model>.json`

```json
{
  "model": "qwen3-4b",
  "backend": "vllm",
  "timestamp": "2026-01-06T15:30:00.000000",
  "status": "success|failed|timeout|oom",

  "metrics": {
    "fields_correct": 35,
    "fields_total": 42,
    "accuracy_pct": 83.3,
    "fields_extracted": 40,
    "hallucinations": 3,
    "latency_ms": 5234,
    "tokens_in": 4800,
    "tokens_out": 512,
    "server_start_time_s": 45
  },

  "gpu": {
    "vram_before_mb": 1872,
    "vram_peak_mb": 10500,
    "vram_after_mb": 1900
  },

  "error": null,
  "stderr_excerpt": null,

  "extraction_result": {
    "fecha_documento": "diez de septiembre de dos mil veinticinco",
    ...
  }
}
```

---

## Live Results Tracking

Results are recorded in: `benchmark/results-v2/LIVE_RESULTS.md`

Updated **immediately after each test**, not in batches.

Format:
```markdown
# Benchmark v2.0 Live Results

Last updated: 2026-01-06 15:30 UTC

## Summary
| Model | Status | Accuracy | Correct/Total | Latency | VRAM Peak |
|-------|--------|----------|---------------|---------|-----------|
| qwen3-4b | SUCCESS | 83.3% | 35/42 | 5234ms | 10500MB |
| qwen3-7b | OOM | - | - | - | - |
...

## Detailed Logs
### qwen3-4b (2026-01-06 15:30)
- Status: SUCCESS
- Accuracy: 83.3% (35/42 fields)
- Errors: None
- stderr: (none)
```

---

## Failure Documentation Requirements

When a model fails, we MUST capture:

1. **Full stderr output** (first 5000 chars minimum)
2. **Exact error message** from vLLM/Ollama
3. **GPU state** at time of failure
4. **Timestamp** of failure
5. **Failure category**: OOM | Timeout | Model Not Found | Context Too Short | Other

**DO NOT** write generic errors like "server did not start". Copy the actual error.

---

## Checksum Verification

Before testing, verify inputs haven't changed:

```bash
md5sum misuper_docs/LOI_LT_MASAGUA.md
# Expected: 282d61377643f537183776d2bc3101db

md5sum misuper_docs/LOI_ground_truth.json
# Expected: 0534edbbaf0ad2919511b55b3dd11f61

md5sum poc/schemas/minuta_schema.json
# Expected: 94a7819b913966fee0048805787d6849
```

---

## Sign-off

- [ ] Protocol reviewed and understood
- [ ] Ground truth verified against source document
- [ ] GPU baseline confirmed (<2500 MiB)
- [ ] Test infrastructure ready
- [ ] Live results document created
