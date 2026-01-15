# Phase 02 — Demo API: Design

## Approach

Add ONE file (`api.py`) that wraps the existing extraction and injection code. No restructuring.

---

## Architecture

```
┌─────────────────┐
│    Frontend     │
│   (separate)    │
└────────┬────────┘
         │ HTTP
         ▼
┌─────────────────┐
│   api.py        │  ← NEW: FastAPI wrapper
│   (FastAPI)     │
└────────┬────────┘
         │ imports
         ▼
┌─────────────────┐
│ extractor.py    │  ← EXISTING: unchanged
│ injector.py     │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  Gemini API     │
└─────────────────┘
```

---

## File Structure (After)

```
poc/
├── api.py                # NEW (~100 lines)
├── extractor.py          # existing, unchanged
├── injector.py           # existing, unchanged
├── main.py               # existing CLI, unchanged
├── schemas/
│   └── minuta_schema.json
├── templates/
│   └── minuta_template.yaml
└── output/
```

---

## api.py Design

```python
"""
FastAPI wrapper for extraction pipeline.
Run: uvicorn poc.api:app --reload
"""

from fastapi import FastAPI, UploadFile, Form, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from pathlib import Path
import json
import time
import tempfile
import os

from extractor import extract_from_pdf_with_schema
from injector import inject_values_from_content

app = FastAPI(title="MiSuper Extraction API", version="0.2.0")

# CORS for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- Models ---

class InjectionRequest(BaseModel):
    data: dict
    template: str  # template content with {{placeholders}} - REQUIRED

class ExtractionResponse(BaseModel):
    extracted_data: dict
    metrics: dict

class InjectionResponse(BaseModel):
    filled_document: str
    metrics: dict

# --- Endpoints ---

@app.get("/health")
def health():
    return {"status": "ok"}

@app.post("/extract", response_model=ExtractionResponse)
async def extract(file: UploadFile, schema: str = Form(...)):
    """
    Extract data from PDF using provided schema.

    - file: PDF file
    - schema: JSON schema string (required)
    """
    # Validate PDF
    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(400, "File must be a PDF")

    # Parse schema
    try:
        schema_dict = json.loads(schema)
    except json.JSONDecodeError:
        raise HTTPException(400, "Invalid JSON schema")

    # Save uploaded file temporarily
    with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as tmp:
        content = await file.read()
        tmp.write(content)
        tmp_path = Path(tmp.name)

    try:
        start = time.time()
        result = extract_from_pdf_with_schema(
            pdf_path=tmp_path,
            schema=schema_dict,
            api_key=os.getenv("GEMINI_API_KEY")
        )
        duration_ms = int((time.time() - start) * 1000)

        # Calculate metrics
        fields_in_schema = len(schema_dict.get("properties", {}))
        fields_extracted = sum(1 for v in result.data.values() if v is not None)

        return ExtractionResponse(
            extracted_data=result.data,
            metrics={
                "fields_in_schema": fields_in_schema,
                "fields_extracted": fields_extracted,
                "fields_null": fields_in_schema - fields_extracted,
                "processing_time_ms": duration_ms
            }
        )
    finally:
        tmp_path.unlink()  # cleanup

@app.post("/inject", response_model=InjectionResponse)
def inject(request: InjectionRequest):
    """
    Inject data into template.

    - data: extracted field values
    - template: template content with {{placeholders}} (required)
    """
    result = inject_values_from_content(
        template_content=request.template,
        extracted_data=request.data
    )

    return InjectionResponse(
        filled_document=result.filled_text,
        metrics={
            "placeholders_found": len(result.placeholders_found),
            "placeholders_filled": len(result.placeholders_filled),
            "placeholders_missing": result.placeholders_missing
        }
    )
```

---

## Key Decisions

| Decision | Rationale |
|----------|-----------|
| Add one file, don't restructure | POC code works, minimal change = minimal risk |
| No defaults - schema/template required | Defaults linger and cause issues at scale. Explicit from day one. |
| Sync requests only | Async adds complexity, 15-30s wait is fine for demo |
| No schema management endpoints | That's a future separate service |
| CORS allow all | Demo only, tighten for production |

---

## Dependencies to Add

```
# Add to poc/requirements.txt
fastapi>=0.109.0
uvicorn>=0.27.0
python-multipart>=0.0.6
```

---

## Running

```bash
cd poc
pip install fastapi uvicorn python-multipart
uvicorn api:app --reload --port 8000
```

Then:
- Docs: http://localhost:8000/docs
- Health: http://localhost:8000/health
