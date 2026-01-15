# Extraction Results: qwen3-1.7b (Simplified Schema)

**Generated:** 2026-01-12 19:04:57
**Model:** qwen3-1.7b (Qwen/Qwen3-1.7B)
**Backend:** LangGraph multi-sample extraction
**N Samples:** 3
**Schema:** 43 fields (simplified - no duplicate text/number pairs)

---

## Summary

| Metric | Value |
|--------|-------|
| **Accuracy** | **74.2%** |
| **Correct (TP)** | 23/31 |
| **Incorrect (FN)** | 8/31 |
| **Hallucinations (FP)** | **0** |
| **True Negatives (TN)** | 12/12 |
| **Hallucination Rate** | **0%** |
| **Latency** | 21,755ms |

---

## Comparison: Before vs After Schema Simplification

| Metric | Before (54 fields) | After (43 fields) | Change |
|--------|-------------------|-------------------|--------|
| **Accuracy** | 76.2% | 74.2% | -2.0% |
| **Hallucinations** | 4 | **0** | **-4** |
| **Hallucination Rate** | 33.3% | **0%** | **-33.3%** |
| **Scorable Fields** | 42 | 31 | -11 |
| **Latency** | 26,157ms | 21,755ms | -4,402ms |

**Key Insight:** Trading 2% accuracy for 0% hallucinations is a good trade for legal document processing.

---

## Confusion Matrix

|  | **Model Returns Value** | **Model Returns Null** |
|--|------------------------|------------------------|
| **Expected Value (31 fields)** | **23 TP** (74.2%) | **8 FN** (25.8%) |
| **Expected Null (12 fields)** | **0 FP** (0%) | **12 TN** (100%) |

### Metrics

| Metric | Formula | Value |
|--------|---------|-------|
| **Accuracy** | TP / (TP + FN) | 23 / 31 = **74.2%** |
| **Precision** | TP / (TP + FP) | 23 / 23 = **100%** |
| **Recall** | TP / (TP + FN) | 23 / 31 = **74.2%** |
| **Specificity** | TN / (TN + FP) | 12 / 12 = **100%** |
| **Hallucination Rate** | FP / (TN + FP) | 0 / 12 = **0%** |

**Perfect precision and specificity** — when the model extracts a value, it's correct. When it should return null, it does.

---

## Full Field Breakdown

| # | Field | Status | Expected | Got |
|---|-------|--------|----------|-----|
| 1 | `fecha_documento` | ✓ TP | `diez de septiembre de dos mil veinticinco` | `diez de septiembre de dos mil veinticinco` |
| 2 | `notario_nombre` | ✓ TP | `Andrés Melgar Guzmán` | `Andrés Melgar Guzmán` |
| 3 | `arrendador_nombre` | ✓ TP | `Oscar Leonidas Cabrera Escalante` | `Oscar Leonidas Cabrera Escalante` |
| 4 | `arrendador_edad` | ✓ TP | `47` | `47` |
| 5 | `arrendador_estado_civil` | ✓ TP | `casado` | `casado` |
| 6 | `arrendador_nacionalidad` | ✓ TP | `guatemalteco` | `guatemalteco` |
| 7 | `arrendador_profesion` | ✓ TP | `comerciante` | `comerciante` |
| 8 | `arrendador_domicilio` | ✓ TP | `Municipio de Costa Cuca, departamento de Quetzaltenango` | `Municipio de Costa Cuca, departamento de Quetzaltenango` |
| 9 | `arrendador_cui` | ✓ TP | `1985 52025 0922` | `1985 52025 0922` |
| 10 | `arrendador_cargo` | ✓ TP | `ADMINISTRADOR ÚNICO Y REPRESENTANTE LEGAL` | `ADMINISTRADOR ÚNICO Y REPRESENTANTE LEGAL` |
| 11 | `arrendador_empresa` | ✓ TP | `INMOBILIARIA MATER TERRA` | `INMOBILIARIA MATER TERRA, SOCIEDAD ANONIMA` |
| 12 | `notario_acta_fecha` | — TN | `null` | `null` |
| 13 | `notario_acta_nombre` | — TN | `null` | `null` |
| 14 | `registro_mercantil_numero` | — TN | `null` | `null` |
| 15 | `registro_mercantil_folio` | — TN | `null` | `null` |
| 16 | `registro_mercantil_libro` | — TN | `null` | `null` |
| 17 | `propiedad_numero` | ✗ FN | `3636` | `null` |
| 18 | `propiedad_folio` | ✗ FN | `35` | `null` |
| 19 | `propiedad_libro` | ✗ FN | `41` | `null` |
| 20 | `propiedad_municipio` | ✗ FN | `Escuintla` | `null` |
| 21 | `propiedad_departamento` | ✗ FN | `Escuintla` | `null` |
| 22 | `propiedad_direccion` | — TN | `null` | `null` |
| 23 | `centro_comercial_nombre` | ✓ TP | `LA TORRE MASAGUA` | `LA TORRE MASAGUA` |
| 24 | `centro_comercial_locales` | — TN | `null` | `null` |
| 25 | `centro_comercial_estacionamientos` | — TN | `null` | `null` |
| 26 | `centro_comercial_area_total` | — TN | `null` | `null` |
| 27 | `local_area_m2` | ✗ FN | `1500.0` | `null` |
| 28 | `fecha_entrega` | — TN | `null` | `null` |
| 29 | `plazo_maximo_entrega_meses` | — TN | `null` | `null` |
| 30 | `plazo_adaptacion_meses` | ✓ TP | `4` | `4` |
| 31 | `plazo_contrato_anos` | ✓ TP | `30` | `30` |
| 32 | `plazo_forzoso_anos` | ✓ TP | `5` | `5` |
| 33 | `porcentaje_locales_funcionamiento` | ✓ TP | `70` | `70` |
| 34 | `renta_ano1_2_por_m2` | ✓ TP | `5.0` | `5.0` |
| 35 | `renta_ano1_2_porcentaje` | ✓ TP | `2.5` | `2.5` |
| 36 | `renta_ano3_4_por_m2` | ✓ TP | `5.5` | `5.5` |
| 37 | `renta_ano3_4_porcentaje` | ✓ TP | `2.5` | `2.5` |
| 38 | `incremento_inicio_ano` | ✓ TP | `5` | `5` |
| 39 | `incremento_indice` | ✗ FN | `"Consumer Price Index" (CPI) de Guatemala` | `Consumer Price Index (CPI) de Guatemala` |
| 40 | `incremento_fin_ano` | ✓ TP | `15` | `15` |
| 41 | `exclusividad_lista` | ✗ FN | `Panaderías, carnicerías, Dely...` | `null` |
| 42 | `subarrendamiento_porcentaje` | ✓ TP | `20` | `20` |
| 43 | `licencia_area_minima` | — TN | `null` | `null` |

---

## Analysis by Category

### ✓ True Positives (23 fields)

All arrendador fields, centro_comercial_nombre, plazo fields, renta fields, incremento_inicio/fin, subarrendamiento_porcentaje.

### ✗ False Negatives (8 fields)

| Field | Expected | Got | Issue |
|-------|----------|-----|-------|
| `propiedad_numero` | `3636` | `null` | Property registration not extracted |
| `propiedad_folio` | `35` | `null` | Property registration not extracted |
| `propiedad_libro` | `41` | `null` | Property registration not extracted |
| `propiedad_municipio` | `Escuintla` | `null` | Property registration not extracted |
| `propiedad_departamento` | `Escuintla` | `null` | Property registration not extracted |
| `local_area_m2` | `1500.0` | `null` | **Regression** - was correct before |
| `incremento_indice` | with quotes | without quotes | Missing quotation marks |
| `exclusividad_lista` | long list | `null` | Complex list not extracted |

### — True Negatives (12 fields)

All 12 null-expected fields correctly returned null. **Zero hallucinations.**

---

## Key Findings

1. **Zero Hallucinations:** The simplified schema eliminated all 4 previous hallucinations:
   - No more `centro_comercial_area_total: 1500` (field confusion)
   - No more `centro_comercial_estacionamientos: 0` (invented)
   - No more `centro_comercial_locales: 1` (invented)
   - No more `licencia_area_minima: 1500` (field confusion)

2. **Property Registration Still Missing (5 FN):** Model still can't find the registry data. Needs prompt improvement.

3. **local_area_m2 Regression:** Previously extracted correctly, now returns null. May need schema description adjustment.

4. **plazo_adaptacion_meses Fixed:** Previously missing, now correctly extracts `4`. Schema simplification helped.

5. **Faster Execution:** 21.7s vs 26.1s (-17% latency) due to fewer fields.

---

## Recommendations

1. **Accept this tradeoff** — 0% hallucination rate is more important for legal docs than 2% accuracy
2. **Fix local_area_m2** — Add explicit extraction hint to schema description
3. **Property registration** — Add field grouping with extraction context in prompt
4. **exclusividad_lista** — May need specialized list extraction logic

---

## Files

- **Ground Truth:** `misuper_docs/LOI_ground_truth.json` (43 fields)
- **Schema:** `graph_extraction/schemas/minuta_schema.json` (43 fields)
- **Document:** `misuper_docs/LOI_LT_MASAGUA.md`
- **Raw Results:** `benchmark/results-v2/qwen3-1.7b-graph.json`
