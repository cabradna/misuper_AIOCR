# Phase 04 — Small Model Benchmark: Context and Rationale

## Purpose

Validate Phase 3 assumptions by benchmarking small LLMs on **actual Spanish document extraction**. This phase answers:

1. **Which models can extract Spanish LOI documents accurately?**
2. **What VRAM do they actually require?**
3. **How fast are they (tokens/sec)?**

## Summary of the Problem

Phase 3 established pricing for on-premise deployment, but:

- **Quality is unknown** — No data on how models perform on Spanish extraction
- **Multilingual performance varies** — Same-size models have vastly different Spanish capabilities
- **VRAM estimates are theoretical** — Based on formulas, not measured

**Risk if unaddressed:** We recommend models that fail on Spanish, or hardware that can't run them.

## How We Got Here

| Phase | Contribution |
|-------|--------------|
| Phase 1 | POC with Gemini — establishes extraction baseline |
| Phase 2 | API wrapper — production-ready endpoint structure |
| Phase 3 | Pricing model — identifies candidate models |
| **Phase 4** | **Benchmark — validates Spanish extraction quality** |

---

## Scope

### In Scope

| Test | Why |
|------|-----|
| **Extraction Quality** | Primary metric — can the model extract Spanish LOI fields accurately? |
| **VRAM Usage** | Hardware recommendations depend on actual memory consumption |
| **Token Throughput** | Affects user experience and processing time |
| **Token Counts** | Cost estimation for on-prem electricity/usage |

### Out of Scope (Deferred)

| Test | Why Deferred |
|------|--------------|
| Stability testing | Not relevant — we're testing task accuracy, not model endurance |
| Load testing | Document processing is low-concurrency; defer until on-prem proves viable |
| MGSM/MMLU benchmarks | Academic metrics don't measure our actual use case |

---

## Models Under Test

**All 26 models under 8GB VRAM** — because multilingual performance varies significantly even within same-size classes. A well-trained 3B model may outperform a poorly-trained 8B on Spanish.

### Priority Models (Likely Top Performers)

| Model | Params | Est. VRAM | Rationale |
|-------|--------|-----------|-----------|
| DeepSeek-R1-0528-Qwen3-8B | 8B | ~5.5 GB | SOTA reasoning, Qwen base (good multilingual) |
| Qwen3-8B | 8B | ~5.2 GB | Best generalist, strong multilingual training |
| Gemma3-4B | 4B | ~2.6 GB | Multimodal, Google's multilingual data |
| Phi4-Mini | 3.8B | ~2.3 GB | Best small reasoning |
| Gemma3n-E2B-IT | 5B (2B active) | ~2.0 GB | Ultra-efficient multimodal |
| SmolLM3-3B | 3B | ~2.0 GB | Best 3B class |

### Full Test Set (26 Models)

| Model | Params | Est. VRAM | Notes |
|-------|--------|-----------|-------|
| DeepSeek-R1-0528-Qwen3-8B | 8B | ~5.5 GB | Priority |
| Qwen3-8B | 8B | ~5.2 GB | Priority |
| Qwen3-7B | 7.6B | ~4.9 GB | |
| Qwen3-4B | 4B | ~2.6 GB | |
| Qwen3-1.7B | 1.7B | ~1.2 GB | |
| Qwen3-0.6B | 0.6B | ~0.5 GB | |
| Gemma3-4B | 4B | ~2.6 GB | Priority, multimodal |
| Gemma3-12B | 12B | ~7.8 GB | |
| Gemma3n-E2B-IT | 5B (2B) | ~2.0 GB | Priority |
| Gemma2-9B | 9.2B | ~5.8 GB | |
| Phi4-Mini | 3.8B | ~2.3 GB | Priority |
| Phi3.5-Mini | 3.8B | ~2.6 GB | |
| SmolLM3-3B | 3B | ~2.0 GB | Priority |
| SmolLM2-1.7B | 1.7B | ~1.2 GB | |
| Llama3.1-8B | 8B | ~5.1 GB | Industry baseline |
| Llama3.2-3B | 3.2B | ~2.0 GB | |
| Llama3.2-1B | 1.2B | ~0.8 GB | |
| Mistral-NeMo | 12.2B | ~7.5 GB | |
| DeepSeek-R1-Distill-Qwen-7B | 7B | ~4.8 GB | |
| DeepSeek-R1-Distill-1.5B | 1.5B | ~1.0 GB | |
| Hermes3-8B | 8B | ~5.1 GB | |
| Granite3.0-3B | 3B | ~1.9 GB | |
| Yi-Coder-9B | 9B | ~5.5 GB | |
| Nemotron-Nano-9B | 9B | ~5.5 GB | |
| Starling-LM-7B | 7B | ~4.9 GB | |
| Solar-10.7B | 10.7B | ~6.5 GB | |

---

## Baseline Comparison

All models compared against **Gemini 3 Pro** extraction:
- Same prompts, same documents
- Field-by-field accuracy scoring
- **Quality threshold: 85%** accuracy vs Gemini to be "Acceptable"

---

## Constraints

| Constraint | Impact |
|------------|--------|
| vLLM requires CUDA | NVIDIA GPU required |
| Single GPU | No multi-GPU scaling tests |
| Limited LOI samples | 5 documents for ground truth |
| Spanish-specific | Results specific to Spanish extraction |

---

## Success Criteria

### MVP (Minimum Viable)

1. All 26 models tested for extraction quality
2. VRAM and throughput measured for each
3. Clear ranking: which models work for Spanish extraction?
4. Recommendation: "Use model X for on-prem"

### Full Completion

1. Results integrated into pricing dashboard
2. Hardware recommendations validated with real VRAM data
3. Documentation for sales team

---

## Artifacts Produced

```
benchmark/
├── __main__.py          # CLI entry
├── runner.py            # Orchestration
├── extraction.py        # vLLM + quality scoring
├── metrics.py           # GPU monitoring
├── config/models.yaml   # Model registry
├── ground_truth/        # 5 annotated LOI docs
└── results/             # Output JSON/CSV
```

Output:
- `results/benchmark_results.json` — Full results
- `results/summary.csv` — Comparison table
- `pricing/data/benchmark_results.json` — Dashboard integration

---

## Dependencies

- **Phase 1-2**: Working extraction pipeline
- **GPU**: CUDA-capable, 8+ GB VRAM
- **vLLM 0.13.0+**: Python 3.10-3.13
- **Storage**: ~50-100GB for model weights
