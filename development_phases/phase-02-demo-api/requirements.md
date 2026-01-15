# Phase 02 — Demo API: Requirements

## Metadata
- Phase ID: `phase-02-demo-api`
- Scope: Wrap existing POC in minimal FastAPI

---

## Objective

Expose the working extraction pipeline as HTTP endpoints so the frontend team can build a demo UI.

---

## Scope

### In Scope
- FastAPI wrapper around existing code
- PDF upload → JSON extraction
- JSON → filled document injection
- Schema and template passed explicitly in every request (no defaults)

### Out of Scope
- Schema management (future separate service)
- Authentication
- Async/streaming (sync is fine for demo)
- Database

---

## API Contract

### POST /extract

Upload PDF, get extracted JSON.

**Request:**
- Content-Type: `multipart/form-data`
- `file`: PDF file (required)
- `schema`: JSON string (required) — the extraction schema

**Response 200:**
```json
{
  "extracted_data": {
    "fecha_documento": "diez de septiembre...",
    "arrendador_nombre": "Juan Pérez"
  },
  "metrics": {
    "fields_in_schema": 54,
    "fields_extracted": 48,
    "fields_null": 6,
    "processing_time_ms": 15234
  }
}
```

**Response 400:** Invalid file or schema
**Response 500:** Extraction failed

---

### POST /inject

Send extracted data, get filled document.

**Request:**
```json
{
  "data": {
    "fecha_documento": "diez de septiembre...",
    "arrendador_nombre": "Juan Pérez"
  },
  "template": "template content with {{placeholders}}"
}
```

**Response 200:**
```json
{
  "filled_document": "CONTRATO DE ARRENDAMIENTO\n\nEn la ciudad...",
  "metrics": {
    "placeholders_found": 54,
    "placeholders_filled": 48,
    "placeholders_missing": ["field1", "field2"]
  }
}
```

---

### GET /health

**Response 200:**
```json
{
  "status": "ok"
}
```

---

## Frontend Flow

1. Frontend loads schema and template (from files or future schema service)
2. User uploads PDF
3. Frontend calls `POST /extract` with PDF + schema
4. Frontend displays extracted JSON + metrics
5. User clicks "Generate Document"
6. Frontend calls `POST /inject` with extracted data + template
7. Frontend displays filled document + metrics (and/or download)

**Note:** Frontend is responsible for providing schema/template. API has no defaults.

---

## Files Changed

### New
- `poc/api.py` — FastAPI app (~100 lines)

### Unchanged
- `poc/extractor.py`
- `poc/injector.py`
- `poc/schemas/minuta_schema.json`
- `poc/templates/minuta_template.yaml`
