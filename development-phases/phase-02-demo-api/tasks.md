# Phase 02 — Demo API: Tasks

## Overview

One milestone: API works. Three endpoints. One new file.

---

## Tasks

### 1. Add Dependencies
- [ ] Add to `poc/requirements.txt`:
  ```
  fastapi>=0.109.0
  uvicorn>=0.27.0
  python-multipart>=0.0.6
  ```
- [ ] Install: `pip install -r requirements.txt`

### 2. Create api.py
- [ ] Create `poc/api.py` with FastAPI app
- [ ] Implement `GET /health`
- [ ] Implement `POST /extract` (file upload → JSON)
- [ ] Implement `POST /inject` (JSON → filled doc)
- [ ] Add CORS middleware

### 3. Add Helper Functions
- [ ] Add `extract_from_pdf_with_schema(pdf_path, schema_dict, api_key)` to extractor.py
- [ ] Add `inject_values_from_content(template_content, data)` to injector.py
- [ ] These wrap the existing functions but accept inline content instead of paths

### 4. Test Endpoints
- [ ] Start server: `uvicorn poc.api:app --reload`
- [ ] Test health: `curl localhost:8000/health`
- [ ] Test extract with PDF + schema
- [ ] Test inject with data + template

### 5. Document for Frontend Team
- [ ] Verify OpenAPI docs work at `/docs`
- [ ] Share endpoint contract with frontend team

---

## Verification

```bash
# Start
cd poc
uvicorn api:app --reload --port 8000

# Health
curl localhost:8000/health
# → {"status":"ok"}

# Extract (schema is required)
curl -X POST \
  -F "file=@../misuper_docs/LOI LT MASAGUA.pdf" \
  -F "schema=$(cat schemas/minuta_schema.json)" \
  localhost:8000/extract
# → {"extracted_data": {...}, "metrics": {...}}

# Inject (template is required)
curl -X POST -H "Content-Type: application/json" \
  -d '{
    "data": {"fecha_documento": "test", "arrendador_nombre": "Juan"},
    "template": "Document date: {{fecha_documento}}, Name: {{arrendador_nombre}}"
  }' \
  localhost:8000/inject
# → {"filled_document": "Document date: test, Name: Juan", "metrics": {...}}
```

---

## Done When

- [ ] All three endpoints respond correctly
- [ ] Frontend team can hit the API
- [ ] Demo flow works: upload PDF → see JSON → generate document
