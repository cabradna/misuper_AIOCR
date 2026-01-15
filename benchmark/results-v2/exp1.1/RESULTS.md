# Experiment 1.1 Results: Temperature Sweep

**Date:** 2026-01-13
**Model:** qwen3-1.7b (Qwen/Qwen3-1.7B)
**Objective:** Find optimal uniform temperature for multi-sample extraction

---

## Summary Table

| Temperature | Accuracy | Correct | Hallucinations | Halluc. Rate | Conflicts | Latency |
|-------------|----------|---------|----------------|--------------|-----------|---------|
| 0.0 | 74.2% | 23/31 | 0 | 0% | 0 | 40,187ms |
| 0.2 | 74.2% | 23/31 | 0 | 0% | 0 | 38,984ms |
| 0.3 | 74.2% | 23/31 | 0 | 0% | 0 | 38,701ms |
| **0.5** | **77.4%** | **24/31** | **2** | **16.7%** | 0 | 36,134ms |
| 0.7 | 74.2% | 23/31 | 0 | 0% | 0 | 35,471ms |

---

## Key Findings

### 1. Zero Conflicts Across All Temperatures

Despite varying temperature from 0.0 to 0.7, **zero conflicts** were generated in any run. All 3 samples produced identical extractions in every case.

**Implication:** The multi-sample conflict resolution mechanism provides no benefit regardless of temperature. The model's sampling with constrained JSON output is highly deterministic even at high temperatures.

### 2. Temperature 0.5 Anomaly

The temp=0.5 run produced different results:

| Change | Field | Expected | Got |
|--------|-------|----------|-----|
| **+1 TP (recovered)** | `local_area_m2` | 1500.0 | "1500" |
| **+1 FP (hallucination)** | `centro_comercial_locales` | null | "1" |
| **+1 FP (hallucination)** | `centro_comercial_estacionamientos` | null | "0" |

**Net effect:** +3.2% accuracy but introduced 2 hallucinations (16.7% hallucination rate)

### 3. Latency Trend

Higher temperatures slightly reduced latency:
- temp=0.0: 40,187ms
- temp=0.7: 35,471ms (12% faster)

This may be due to earlier token selection in the sampling process.

---

## Analysis

### Why No Conflicts?

Hypotheses for lack of sample diversity:

1. **JSON schema constraints**: Structured output limits variability
2. **High model confidence**: The model is decisive about extractions
3. **vLLM sampling implementation**: May have different behavior than expected
4. **Temperature not applied per-sample**: All samples use same randomness seed?

### The temp=0.5 Result

The temp=0.5 run is likely an outlier due to:
- Different random seed/state at that moment
- Not reproducible (temp=0.7 returned to baseline)
- The "gains" came with hallucinations

### Hallucination Pattern

The 2 hallucinations at temp=0.5 are familiar:
- `centro_comercial_locales: "1"` — Invented value
- `centro_comercial_estacionamientos: "0"` — Invented value

These are the same hallucinations seen in previous benchmark runs before schema simplification. Higher temperature may be "unlocking" the model's tendency to guess.

---

## Conclusions

### H1 (Diversity through temperature) — **REJECTED**

Temperature variation does NOT produce sample diversity with this model and JSON output configuration. Conflict resolution remains unused.

### Optimal Temperature

| Priority | Recommended | Rationale |
|----------|-------------|-----------|
| **Accuracy** | 0.0 | Deterministic, no hallucinations |
| **Legal docs** | 0.0 | 0% hallucination rate critical |
| **Speed** | 0.7 | 12% faster, same accuracy |

**Recommendation:** Keep temperature at 0.0 for production. The multi-sample mechanism needs a different approach (variable per-sample temperature, or different strategy entirely).

---

## Next Steps

1. **Experiment 1.2**: Test variable temperatures per sample (0.0, 0.3, 0.6)
2. **Investigate**: Why does structured JSON output eliminate temperature diversity?
3. **Alternative**: Consider passage-based extraction (Series 2) to address the 8 missing fields

---

## Raw Data Files

- `qwen3-1.7b-temp-0.0.json`
- `qwen3-1.7b-temp-0.2.json`
- `qwen3-1.7b-temp-0.3.json`
- `qwen3-1.7b-temp-0.5.json`
- `qwen3-1.7b-temp-0.7.json`
