"""
MiSuper Extraction API

FastAPI wrapper for the extraction pipeline.
Run: uvicorn api:app --reload --port 8000
Docs: http://localhost:8000/docs
"""

from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from pathlib import Path
from typing import Any
import json
import time
import tempfile
import os

from dotenv import load_dotenv

from extractor import extract_from_pdf_with_schema
from injector import inject_values_from_content
from reasoning_engine import build_extraction_graph, GraphConfig

# Load environment variables
load_dotenv()

app = FastAPI(
    title="MiSuper Extraction API",
    version="0.3.0",
    description="PDF extraction, template injection, and LangGraph reasoning engine"
)

# CORS for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


# --- Request/Response Models ---

class InjectionRequest(BaseModel):
    data: dict[str, Any]
    template: str  # template content with {{placeholders}} - REQUIRED


class ExtractionMetrics(BaseModel):
    fields_in_schema: int
    fields_extracted: int
    fields_null: int
    processing_time_ms: int


class ExtractionResponse(BaseModel):
    extracted_data: dict[str, Any]
    metrics: ExtractionMetrics


class InjectionMetrics(BaseModel):
    placeholders_found: int
    placeholders_filled: int
    placeholders_missing: list[str]


class InjectionResponse(BaseModel):
    filled_document: str
    metrics: InjectionMetrics


class GraphExtractionMetrics(BaseModel):
    fields_in_schema: int
    fields_extracted: int
    fields_unanimous: int
    fields_disambiguated: int
    fields_absent: int
    processing_time_ms: int


class GraphExtractionResponse(BaseModel):
    extracted_data: dict[str, Any]
    confidence_scores: dict[str, float]
    metrics: GraphExtractionMetrics
    audit_trail: list[dict] | None = None


# --- Endpoints ---

@app.get("/health")
def health():
    """Health check endpoint."""
    return {"status": "ok"}


@app.post("/extract", response_model=ExtractionResponse)
async def extract(
    file: UploadFile = File(..., description="PDF file to extract from"),
    extraction_schema: str = Form(..., description="JSON schema defining fields to extract", alias="schema")
):
    """
    Extract data from a PDF using the provided schema.

    - **file**: PDF file (required)
    - **schema**: JSON schema string (required)
    """
    # Validate PDF
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="File must be a PDF")

    # Parse schema
    try:
        schema_dict = json.loads(extraction_schema)
    except json.JSONDecodeError as e:
        raise HTTPException(status_code=400, detail=f"Invalid JSON schema: {e}")

    # Validate schema has properties
    if "properties" not in schema_dict:
        raise HTTPException(status_code=400, detail="Schema must have 'properties' field")

    # Get API key
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise HTTPException(status_code=500, detail="GEMINI_API_KEY not configured")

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
            api_key=api_key
        )
        duration_ms = int((time.time() - start) * 1000)

        # Calculate metrics
        fields_in_schema = len(schema_dict.get("properties", {}))
        fields_extracted = sum(1 for v in result.data.values() if v is not None)

        return ExtractionResponse(
            extracted_data=result.data,
            metrics=ExtractionMetrics(
                fields_in_schema=fields_in_schema,
                fields_extracted=fields_extracted,
                fields_null=fields_in_schema - fields_extracted,
                processing_time_ms=duration_ms
            )
        )
    except FileNotFoundError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except RuntimeError as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        # Cleanup temp file
        if tmp_path.exists():
            tmp_path.unlink()


@app.post("/inject", response_model=InjectionResponse)
def inject(request: InjectionRequest):
    """
    Inject extracted data into a template.

    - **data**: Dictionary of field values (required)
    - **template**: Template content with {{placeholders}} (required)
    """
    if not request.template.strip():
        raise HTTPException(status_code=400, detail="Template cannot be empty")

    result = inject_values_from_content(
        template_content=request.template,
        extracted_data=request.data
    )

    return InjectionResponse(
        filled_document=result.filled_text,
        metrics=InjectionMetrics(
            placeholders_found=len(result.placeholders_found),
            placeholders_filled=len(result.placeholders_filled),
            placeholders_missing=result.placeholders_missing
        )
    )


@app.post("/extract-graph", response_model=GraphExtractionResponse)
async def extract_with_graph(
    document_text: str = Form(..., description="Pre-extracted document text (markdown/plaintext)"),
    extraction_schema: str = Form(..., description="JSON schema defining fields to extract", alias="schema"),
    n_samples: int = Form(3, description="Number of extraction samples (default: 3)"),
    include_audit_trail: bool = Form(False, description="Include detailed audit trail in response"),
):
    """
    Extract data using the LangGraph multi-sample reasoning engine.

    This endpoint uses a multi-sample extraction approach with SAT-style
    disambiguation for improved accuracy on small language models.

    - **document_text**: Pre-extracted document text (required)
    - **schema**: JSON schema string defining fields to extract (required)
    - **n_samples**: Number of extraction samples to run (default: 3)
    - **include_audit_trail**: Whether to include detailed audit trail (default: false)

    Note: This endpoint expects pre-extracted text, not PDF. Use /extract for PDF input.
    """
    # Parse schema
    try:
        schema_dict = json.loads(extraction_schema)
    except json.JSONDecodeError as e:
        raise HTTPException(status_code=400, detail=f"Invalid JSON schema: {e}")

    # Validate schema has properties
    if "properties" not in schema_dict:
        raise HTTPException(status_code=400, detail="Schema must have 'properties' field")

    # Validate document text
    if not document_text.strip():
        raise HTTPException(status_code=400, detail="Document text cannot be empty")

    try:
        # Build and run graph
        graph = build_extraction_graph()

        start = time.time()
        result = graph.invoke(
            {
                "document_text": document_text,
                "schema": schema_dict,
                "n_samples": n_samples,
            },
            config={"configurable": {"thread_id": "api-request"}},
        )
        duration_ms = int((time.time() - start) * 1000)

        # Extract results
        extracted_data = result.get("extracted_data", {})
        confidence_scores = result.get("confidence_scores", {})
        unanimous_fields = result.get("unanimous_fields", [])
        conflicting_fields = result.get("conflicting_fields", [])
        absent_fields = result.get("absent_fields", [])
        audit_trail = result.get("audit_trail", [])

        # Calculate metrics
        fields_in_schema = len(schema_dict.get("properties", {}))
        fields_extracted = sum(1 for v in extracted_data.values() if v is not None)

        return GraphExtractionResponse(
            extracted_data=extracted_data,
            confidence_scores=confidence_scores,
            metrics=GraphExtractionMetrics(
                fields_in_schema=fields_in_schema,
                fields_extracted=fields_extracted,
                fields_unanimous=len(unanimous_fields),
                fields_disambiguated=len(conflicting_fields),
                fields_absent=len(absent_fields),
                processing_time_ms=duration_ms,
            ),
            audit_trail=audit_trail if include_audit_trail else None,
        )

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Graph extraction failed: {e}")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
