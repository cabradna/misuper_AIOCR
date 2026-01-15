# Schema Description Improvement Results

**Date:** 2026-01-13
**Experiment:** Improved field descriptions for 8 failing fields

---

## Hypothesis

Adding semantic anchors and contextual hints to field descriptions will help the model locate and extract the 8 consistently failing fields.

## Changes Made

| Field | Before | After |
|-------|--------|-------|
| `propiedad_numero` | "Número de finca en el Registro de la Propiedad" | "Número de finca inscrita en el Registro de la Propiedad. Buscar cerca de 'inscrito/a en el Registro...Propiedad' seguido de 'número' o 'No.'" |
| `propiedad_folio` | "Folio en el Registro de la Propiedad" | "Folio de la inscripción en el Registro de la Propiedad. Aparece junto al número de finca y libro." |
| `propiedad_libro` | "Libro en el Registro de la Propiedad" | "Libro del Registro de la Propiedad donde está inscrita la finca. Aparece después de 'folio' y antes del municipio." |
| `propiedad_municipio` | "Municipio donde está la propiedad" | "Municipio del Registro de la Propiedad. Buscar después de 'del libro X de [Municipio]' en la inscripción registral." |
| `propiedad_departamento` | "Departamento donde está la propiedad" | "Departamento donde está ubicada la propiedad. Puede aparecer como 'ubicado en [Depto]' o ser igual al municipio." |
| `local_area_m2` | "Área del LOCAL ARRENDADO en metros cuadrados..." | "Área del local a arrendar en metros cuadrados. Buscar 'área de X metros cuadrados' o 'X m²/mt2'..." |
| `exclusividad_lista` | "Lista de negocios prohibidos..." | "Lista de negocios que no pueden operar... Buscar después de 'exclusividad', 'no podrán', o 'entiéndase por esto:'" |
| `incremento_indice` | "Índice usado para calcular incremento..." | "Nombre del índice para calcular incrementos de renta. Buscar después de 'basado en'... Extraer exactamente como aparece incluyendo comillas" |

## Results

| Metric | Baseline | With Improved Descriptions | Delta |
|--------|----------|---------------------------|-------|
| Accuracy | 74.2% | 74.2% | **0%** |
| Correct | 23/31 | 23/31 | 0 |
| Hallucinations | 0 | 0 | 0 |
| Latency | 21,755ms | 31,822ms | +10,067ms |

### Still Failing Fields (unchanged)

| Field | Expected | Got |
|-------|----------|-----|
| `propiedad_numero` | 3636 | null |
| `propiedad_folio` | 35 | null |
| `propiedad_libro` | 41 | null |
| `propiedad_municipio` | Escuintla | null |
| `propiedad_departamento` | Escuintla | null |
| `local_area_m2` | 1500.0 | null |
| `exclusividad_lista` | long list | null |
| `incremento_indice` | with quotes | without quotes |

## Conclusion

**Hypothesis REJECTED** - Improved field descriptions had **zero impact** on extraction accuracy.

### Implications

1. **The problem is not description quality** - The model isn't failing because it doesn't understand what to look for
2. **The problem is document processing** - The model fundamentally cannot locate these values in the full document context
3. **Possible causes:**
   - Needle-in-haystack: 14K chars is too much context for a 1.7B model
   - Attention limitations: Model's attention doesn't reach the property registration sentence
   - Structured output constraints: JSON schema enforcement may limit model exploration

### Recommended Next Steps

1. **Passage-based extraction (Series 2)** - Reduce context size by extracting relevant passages first
2. **VLM approach (Series 3)** - Visual processing may help locate structured data
3. **Larger model** - Try qwen3-4b or 8b to see if more capacity helps

---

## Raw Data

- Baseline: `qwen3-1.7b-temp-0.0.json`
- This experiment: `qwen3-1.7b-improved-descriptions.json`
