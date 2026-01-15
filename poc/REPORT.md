# Fase 01 — POC de Extracción de Datos

**Autor**: Christian A. Bradna
**Fecha**: 2025-12-19
**Modelo**: Gemini 3 Pro Preview

---

## Métricas Clave

| Métrica | Resultado |
|---------|-----------|
| **Extracción (campos en LOI)** | **36/36 (100%)** |
| **Null correctos (campos ausentes)** | 9/18 (50%) |
| **Alucinaciones** | 9 campos |
| **Total correcto** | **45/54 (83%)** |

---

## Resumen Ejecutivo

El sistema extrae datos de PDFs y los inyecta en templates de contratos. Un esquema JSON define qué extraer, Gemini lee el PDF y devuelve datos estructurados, y un inyector llena el template.

**La extracción es perfecta.** Para los 36 campos presentes en la LOI, Gemini extrajo el 100% correctamente.

**El problema es la alucinación.** Para los 18 campos ausentes, Gemini debería devolver null. En cambio, inventó valores plausibles para 9 de ellos.

---

## Arquitectura

Tres componentes: **esquema**, **extractor**, e **inyector**.

El esquema define los campos a extraer con tipos y descripciones. El extractor envía el PDF a Gemini y solicita JSON estructurado. El inyector reemplaza placeholders en el template con los valores extraídos.

El template nunca se envía a Gemini — el modelo solo ve el PDF y el esquema. Esto evita confusión. El extractor no tiene lógica de dominio hardcodeada; se reutiliza para cualquier documento cambiando solo el esquema.

---

## Análisis de Resultados

### Campos Presentes (36/36)

Gemini extrajo correctamente: fecha del documento, datos del notario, información del arrendador (nombre, edad, estado civil, nacionalidad, profesión, domicilio, CUI, cargo, empresa), datos del Registro de la Propiedad, nombre del centro comercial, área del local, plazos del contrato, condiciones de renta, términos de incremento, lista de exclusividad, y porcentaje de subarrendamiento.

### Campos Ausentes (18 total)

De los 18 campos ausentes en la LOI:
- **9 correctos**: Gemini devolvió null apropiadamente
- **9 alucinaciones**: Gemini inventó valores

### Patrón de Alucinaciones

Las alucinaciones siguen patrones identificables:

**Confusión de registros**: Los campos del Registro Mercantil recibieron valores del Registro de la Propiedad (3636, 35, 41). Son registros legalmente distintos — uno para inmuebles, otro para sociedades.

**Confusión de contexto**: El número de locales (70) vino de "70% de los locales" — un porcentaje interpretado como cantidad. El plazo de entrega (3 meses) vino de la cláusula de compraventa del terreno.

**Confusión parte/todo**: El área total del centro comercial recibió 1500m², que es el área del local individual.

**Invención pura**: Estacionamientos (150) y área mínima de licencia (25.0) no aparecen en ninguna parte del documento.

---

## Próximas Consideraciones

**Detección de alucinaciones**: Validación post-extracción para identificar valores sospechosos — campos de registros distintos con valores idénticos, o campos con valor cuando relacionados son null.

**Conversión numérica**: Usar `num2words` para generar formas escritas de números en español, en lugar de depender de Gemini.

**Extracción multi-paso**: Múltiples pasadas sobre el documento. Consistencia entre pasadas indica confianza; divergencia indica incertidumbre.

**Cuantificación de certeza**: Score de confianza por campo basado en: aparición textual en documento, consistencia entre pasadas, y coherencia con campos relacionados.

**Documentos adicionales**: Para los 18 campos ausentes, procesar el acta de nombramiento, certificación del Registro Mercantil, y especificaciones técnicas.

---

## Conclusión

El POC valida la arquitectura. Gemini extrae con 100% de precisión datos presentes en el documento. El problema es la alucinación para campos ausentes — manejable con validación post-extracción. El siguiente paso es Fase 02: generar el documento final en DOCX.
