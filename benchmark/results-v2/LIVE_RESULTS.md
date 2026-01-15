# Benchmark v2.0 Live Results

**Started**: 2026-01-06
**Protocol**: development_phases/phase-04-small-model-benchmark/benchmark-protocol.md

## Input File Checksums (Immutable)
```
282d61377643f537183776d2bc3101db  misuper_docs/LOI_LT_MASAGUA.md
0534edbbaf0ad2919511b55b3dd11f61  misuper_docs/LOI_ground_truth.json
94a7819b913966fee0048805787d6849  poc/schemas/minuta_schema.json
```

## Ground Truth Stats
- Total fields in schema: 54
- Fields with values (scorable): 42
- Fields that are null (not in document): 12

---

## Summary Table

| # | Model | Status | Accuracy | Correct/Total | Latency | VRAM Peak | Backend | Timestamp |
|---|-------|--------|----------|---------------|---------|-----------|---------|-----------|
| 1 | qwen3-0.6b | SUCCESS | 36.1% | 13/36 | 6274ms | 11257 MiB | vLLM | 2026-01-06 16:23 |
| 2 | qwen3-1.7b | SUCCESS | **91.7%** | 33/36 | 12900ms | 11181 MiB | vLLM | 2026-01-06 16:35 |
| 3 | qwen3-4b | **OOM** | - | - | - | >12 GiB | vLLM | 2026-01-06 16:44 |
| 4 | llama32-1b | SUCCESS | 47.2% | 17/36 | 9813ms | 10709 MiB | vLLM | 2026-01-06 17:07 |
| 5 | llama32-3b | SUCCESS | 52.8% | 19/36 | 18172ms | 11262 MiB | vLLM | 2026-01-06 18:28 |
| 6 | smollm2-1.7b | PARSE_ERROR | 0% | 0/36 | 13799ms | 10903 MiB | vLLM | 2026-01-06 19:45 |
| 7 | deepseek-r1-distill-1.5b | PARSE_ERROR | 0% | 0/36 | 29265ms | 11163 MiB | vLLM | 2026-01-06 19:50 |
| 8 | granite3-3b | **CTX_SHORT** | - | - | - | - | vLLM | 2026-01-06 19:52 |
| 9 | smollm3-3b | SUCCESS | **86.1%** | 31/36 | 16347ms | 11238 MiB | vLLM | 2026-01-06 19:55 |
| 10 | qwen3-4b-awq | SUCCESS | **88.9%** | 32/36 | 10864ms | 11327 MiB | vLLM | 2026-01-06 20:00 |
| 11 | qwen3-8b-awq | PARSE_ERROR | 0% | 0/36 | 15561ms | 11126 MiB | vLLM | 2026-01-06 20:03 |
| 12 | qwen25-14b-awq | **OOM** | - | - | - | >12 GiB | vLLM | 2026-01-06 20:06 |
| 13 | qwen3-14b-awq | **OOM** | - | - | - | >12 GiB | vLLM | 2026-01-06 20:08 |

**Notes:**
- qwen3-1.7b initially showed 0% with `max_tokens=2000`. Removing max_tokens revealed 91.7% accuracy.
- qwen3-4b genuine OOM: model weights (7.55 GiB) + torch.compile overhead left -0.94 GiB for KV cache. Will retry with AWQ variant.
- llama32-3b required `max_model_len=6144` (down from 8192) due to near-OOM (0.86 GiB available vs 0.88 GiB needed).
- granite3-3b has max_position_embeddings=4096, but our prompt is ~5310 tokens. Context too short.
- qwen3-4b-awq: AWQ quantization allowed qwen3-4b to fit! 88.9% accuracy (2nd best), faster than smollm3-3b.
- qwen3-8b-awq: Near-OOM required max_model_len=6144; output truncated, resulting in incomplete JSON.
- qwen25-14b-awq: OOM during weight loading (9.4 GiB loaded, 98 MiB free, failed to allocate 34 MiB).
- qwen3-14b-awq: OOM during weight loading (7.94 GiB loaded, 1.5 GiB free, failed to allocate 1.45 GiB).

---

## Detailed Test Logs

### Test Template
```
### Model: <model_name>
**Timestamp**: YYYY-MM-DD HH:MM UTC
**Backend**: vLLM / Ollama
**Status**: SUCCESS / FAILED / OOM / TIMEOUT

#### Pre-Test GPU State
- Memory used: XXXX MiB

#### Server Startup
- Command: <full command>
- Start time: XX seconds
- Health check: PASS/FAIL

#### Extraction Result
- Fields extracted: XX
- Fields correct: XX / YY
- Accuracy: XX.X%
- Hallucinations: X
- Latency: XXXX ms

#### Post-Test GPU State
- Memory used: XXXX MiB
- Cleanup verified: YES/NO

#### Errors / Notes
<any errors, stderr excerpts, or observations>

---
```

## Tests Completed

### 1. qwen3-0.6b
**Timestamp**: 2026-01-06 16:23 UTC
**Backend**: vLLM
**Status**: SUCCESS

#### Pre-Test GPU State
- Memory used: 2153 MiB (clean baseline)

#### Server Startup
- Command: `python3 -m vllm.entrypoints.openai.api_server --model Qwen/Qwen3-0.6B --served-model-name benchmark-model --port 8000 --gpu-memory-utilization 0.7 --max-model-len 8192`
- Start time: ~38 seconds
- Health check: PASS

#### Extraction Result
- Fields extracted: 54
- Fields correct: 13 / 36
- Accuracy: 36.1%
- Hallucinations: 18
- Latency: 6274ms
- Tokens in: 5310
- Tokens out: 853

#### Post-Test GPU State
- Memory used: 11257 MiB (model loaded)
- After cleanup: 1991 MiB
- Cleanup verified: YES

#### Observations
- Model struggles with numeric extraction (CUI, monetary values)
- High hallucination rate (18) - model invents values for null fields
- Partial matches lost (e.g., "LA TORRE" vs "LA TORRE MASAGUA")
- Confused property numbers with unrelated document numbers

---

### 2. qwen3-1.7b
**Timestamp**: 2026-01-06 16:27 UTC
**Backend**: vLLM
**Status**: SUCCESS (but 0% accuracy)

#### Pre-Test GPU State
- Memory used: 2153 MiB (clean baseline)

#### Server Startup
- Command: `python3 -m vllm.entrypoints.openai.api_server --model Qwen/Qwen3-1.7B --served-model-name benchmark-model --port 8000 --gpu-memory-utilization 0.7 --max-model-len 8192`
- Start time: ~80 seconds (incl. download)
- Health check: PASS

#### Extraction Result
- Fields extracted: 0
- Fields correct: 0 / 36
- Accuracy: 0.0%
- Hallucinations: 0
- Latency: 2070ms
- Tokens in: 5310
- Tokens out: 3 (!)

#### Post-Test GPU State
- Memory used: 11235 MiB (model loaded)
- After cleanup: 2191 MiB
- Cleanup verified: YES

#### Observations
- Model returned empty JSON object `{}`
- Only 3 tokens generated despite 2000 max_tokens allowed
- With response_format=json_object, model chose to return minimal valid JSON
- This may indicate the model doesn't understand the extraction task
- STARK CONTRAST to qwen3-0.6b which returned all 54 fields

#### Additional Trials (user requested)
| Trial | Accuracy | Tokens Out | Latency | Config |
|-------|----------|------------|---------|--------|
| 1 | 0.0% | 3 | 2070ms | max_tokens=2000 |
| 2 | 0.0% | 3 | 1962ms | max_tokens=2000 |
| 3 | 0.0% | 3 | 206ms | max_tokens=2000 |
| 4 | **91.7%** | 930 | 12900ms | **NO max_tokens** |

**CRITICAL FINDING:** Removing `max_tokens` changed accuracy from 0% to 91.7%!
Qwen3 models use internal "thinking" tokens that count against max_tokens limit.
The model was hitting the limit during thinking and outputting empty JSON.

---

### 3. qwen3-4b
**Timestamp**: 2026-01-06 16:44 UTC
**Backend**: vLLM
**Status**: OOM (Out of Memory)

#### Pre-Test GPU State
- Memory used: 2093 MiB (clean baseline)
- GPU Total: 12282 MiB

#### Server Startup
- Command: `python3 -m vllm.entrypoints.openai.api_server --model Qwen/Qwen3-4B --served-model-name benchmark-model --port 8000 --gpu-memory-utilization 0.7 --max-model-len 8192`
- Model download: 61.3 seconds
- Model loading: 74.6 seconds (7.5552 GiB)
- torch.compile: 21.1 seconds
- Health check: **FAILED** (server never started)

#### Error Details
```
INFO: Model loading took 7.5552 GiB memory and 74.584556 seconds
INFO: Available KV cache memory: -0.94 GiB   ← NEGATIVE!
ERROR: ValueError: No available memory for the cache blocks.
```

#### Root Cause Analysis
- Model weights: 7.55 GiB
- torch.compile overhead: ~1+ GiB additional
- With 70% GPU utilization (8.6 GiB available), no room for KV cache
- KV cache requirement went NEGATIVE (-0.94 GiB)

#### Post-Test GPU State
- Memory used: 1953 MiB (cleanup automatic on crash)
- Cleanup verified: YES

#### Options Considered
1. Increase `gpu_memory_utilization` to 0.9 (risky)
2. Reduce `max_model_len` to 4096 (but our prompt is 5310 tokens)
3. Try Ollama backend (different memory management)
4. Skip and mark as legitimate OOM

**This is a TRUE OOM failure** - unlike v1.0's fabricated errors, this has full stderr captured.

---

### 4. llama32-1b
**Timestamp**: 2026-01-06 17:07 UTC
**Backend**: vLLM
**Status**: SUCCESS

#### Pre-Test GPU State
- Memory used: 1747 MiB (clean baseline)

#### Server Startup
- Command: `python3 -m vllm.entrypoints.openai.api_server --model meta-llama/Llama-3.2-1B-Instruct --served-model-name benchmark-model --port 8000 --gpu-memory-utilization 0.7 --max-model-len 8192`
- Model loading: 3.7 seconds (2.42 GiB)
- torch.compile: 8.1 seconds
- Health check: PASS

#### Extraction Result
- Fields extracted: 52
- Fields correct: 17 / 36
- Accuracy: 47.2%
- Hallucinations: 16
- Latency: 9813ms
- Tokens in: 5290
- Tokens out: 829

#### Post-Test GPU State
- Memory used: 10709 MiB (model loaded)
- After cleanup: 1776 MiB
- Cleanup verified: YES

#### Observations
- High hallucination rate (16) - model invents many fields not in schema
- Masked CUI numbers with "XXXX" instead of extracting actual values
- Confused notary name (got "Alejandro Arriola Taracena" instead of "Andrés Melgar Guzmán")
- Off by 10x-1000x on numeric values (e.g., 5.0 → 5000, 1500 → 15000)
- Partial matches lost (e.g., added "SOCIEDAD ANÓNIMA" to company name)

---

### 10. qwen3-4b-awq
**Timestamp**: 2026-01-06 20:00 UTC
**Backend**: vLLM
**Status**: SUCCESS

#### Pre-Test GPU State
- Memory used: 2027 MiB (clean baseline)

#### Server Startup
- Command: `python3 -m vllm.entrypoints.openai.api_server --model Qwen/Qwen3-4B-AWQ --served-model-name benchmark-model --port 8000 --gpu-memory-utilization 0.7 --max-model-len 8192`
- Quantization: awq_marlin kernel
- Attention: FLASH_ATTN backend
- Health check: PASS

#### Extraction Result
- Fields extracted: 53
- Fields correct: 32 / 36
- Accuracy: 88.9%
- Hallucinations: 18
- Latency: 10864ms

#### Post-Test GPU State
- Memory used: 11327 MiB (model loaded)
- After cleanup: 2027 MiB
- Cleanup verified: YES

#### Observations
- AWQ quantization successfully resolved the OOM issue from qwen3-4b (FP16)
- 88.9% accuracy makes it 2nd best overall, behind only qwen3-1.7b (91.7%)
- Faster than smollm3-3b (10864ms vs 16347ms) with higher accuracy (88.9% vs 86.1%)
- High hallucination rate (18) - same pattern as other Qwen models

---

## Tests Pending

### Completed
1. ~~qwen3-0.6b~~ SUCCESS (36.1%)
2. ~~qwen3-1.7b~~ SUCCESS (91.7% after removing max_tokens)
3. ~~qwen3-4b~~ **OOM** (genuine - model 7.55 GiB + compile overhead exceeded 70% util)
4. ~~llama32-1b~~ SUCCESS (47.2%)
5. ~~llama32-3b~~ SUCCESS (52.8%, needed max_model_len=6144)
6. ~~smollm2-1.7b~~ PARSE_ERROR (invalid JSON output)
7. ~~deepseek-r1-distill-1.5b~~ PARSE_ERROR (reasoning model, thinking tokens in output)
8. ~~granite3-3b~~ CTX_SHORT (max 4096 tokens, prompt is 5310)
9. ~~smollm3-3b~~ SUCCESS (**86.1%** - third best)

### Tier 2: AWQ Quantized (4-bit, should fit)
10. ~~qwen3-4b-awq~~ SUCCESS (**88.9%** - 2nd best! AWQ quantization solved OOM)
11. ~~qwen3-8b-awq~~ PARSE_ERROR (near-OOM, output truncated)
12. ~~qwen25-14b-awq~~ **OOM** (too large for 12GB even with AWQ)
13. ~~qwen3-14b-awq~~ **OOM** (too large for 12GB even with AWQ)

### Tier 3: Medium Models (7B+ FP16, likely OOM)
14. qwen3-7b
15. llama31-8b
16. gemma3-4b
17. gemma3n-e2b
18. phi4-mini
19. phi35-mini
20. gemma2-9b
21. gemma3-12b
22. mistral-nemo
23. hermes3-8b
24. starling-7b
25. solar-10.7b
26. yi-coder-9b
27. nemotron-nano-9b
28. deepseek-r1-distill-7b
29. deepseek-r1-0528-qwen3-8b
