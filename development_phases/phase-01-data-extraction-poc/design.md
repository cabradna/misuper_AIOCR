# Phase 01 — Data Extraction POC: Technical Design

## Metadata
- Phase ID: `phase-01-data-extraction-poc`
- Parent: `requirements.md`
- Status: Draft
- Last Updated: 2025-12-18

---

## 1. System Architecture

### 1.1 High-Level Architecture

```
┌─────────────────────────────────────────────────────────────────────────┐
│                           POC System                                     │
├─────────────────────────────────────────────────────────────────────────┤
│                                                                          │
│  ┌──────────┐    ┌─────────────┐    ┌─────────────┐    ┌─────────────┐  │
│  │  Source  │───▶│  Extractor  │───▶│  Extracted  │───▶│  Injector   │  │
│  │   PDF    │    │   Module    │    │    JSON     │    │   Module    │  │
│  └──────────┘    └──────┬──────┘    └─────────────┘    └──────┬──────┘  │
│                         │                                      │         │
│                         │                                      │         │
│                         ▼                                      ▼         │
│                  ┌─────────────┐                        ┌─────────────┐  │
│                  │   Google    │                        │    YAML     │  │
│                  │   Gemini    │                        │  Template   │  │
│                  │    API      │                        │   (local)   │  │
│                  └─────────────┘                        └─────────────┘  │
│                         ▲                                      │         │
│                         │                                      ▼         │
│                  ┌─────────────┐                        ┌─────────────┐  │
│                  │    JSON     │                        │   Filled    │  │
│                  │   Schema    │                        │  Document   │  │
│                  └─────────────┘                        └─────────────┘  │
│                                                                          │
└─────────────────────────────────────────────────────────────────────────┘
```

### 1.2 Component Overview

| Component | Responsibility | Location |
|-----------|---------------|----------|
| **Extractor** | OCR + Gemini API call → JSON | `poc/extractor.py` |
| **Injector** | Template loading + placeholder replacement | `poc/injector.py` |
| **Main** | Orchestrates extraction → injection flow | `poc/main.py` |
| **YAML Template** | Full document text with `{{placeholders}}` | `poc/templates/` |
| **JSON Schema** | Field definitions for Gemini structured output | `poc/schemas/` |

---

## 2. Data Flow

### 2.1 Extraction Flow (Mining)

```
PDF File
    │
    ▼
┌───────────────────────────────────────┐
│ 1. Load PDF                           │
│    - Read binary content              │
│    - Prepare for Gemini multimodal    │
└───────────────────────────────────────┘
    │
    ▼
┌───────────────────────────────────────┐
│ 2. Load JSON Schema                   │
│    - Parse schema file                │
│    - Validate schema structure        │
└───────────────────────────────────────┘
    │
    ▼
┌───────────────────────────────────────┐
│ 3. Build Gemini Request               │
│    - Attach PDF as inline data        │
│    - Set responseSchema parameter     │
│    - Set responseMimeType: json       │
│    - Include extraction prompt        │
└───────────────────────────────────────┘
    │
    ▼
┌───────────────────────────────────────┐
│ 4. Call Gemini API                    │
│    - Model: gemini-1.5-flash or pro   │
│    - Structured output mode           │
└───────────────────────────────────────┘
    │
    ▼
┌───────────────────────────────────────┐
│ 5. Parse Response                     │
│    - Extract JSON from response       │
│    - Validate against schema          │
└───────────────────────────────────────┘
    │
    ▼
Extracted JSON Data
```

### 2.2 Injection Flow (Replacement)

```
YAML Template + Extracted JSON
    │
    ▼
┌───────────────────────────────────────┐
│ 1. Load YAML Template                 │
│    - Read template file               │
│    - Get raw text content             │
└───────────────────────────────────────┘
    │
    ▼
┌───────────────────────────────────────┐
│ 2. Load Extracted JSON                │
│    - Read JSON file or dict           │
│    - Validate field presence          │
└───────────────────────────────────────┘
    │
    ▼
┌───────────────────────────────────────┐
│ 3. Find Placeholders                  │
│    - Regex: \{\{(\w+)\}\}             │
│    - Build list of field names        │
└───────────────────────────────────────┘
    │
    ▼
┌───────────────────────────────────────┐
│ 4. Replace Placeholders               │
│    - For each {{field}}: substitute   │
│    - Track missing/unfilled fields    │
└───────────────────────────────────────┘
    │
    ▼
Filled Document Text
```

---

## 3. Interface Definitions

### 3.1 Core Types

```python
from typing import Dict, Any, Optional, List
from dataclasses import dataclass
from pathlib import Path

# Type aliases
FieldName = str
FieldValue = str
SchemaDict = Dict[str, Any]
ExtractedData = Dict[FieldName, Optional[FieldValue]]

@dataclass
class ExtractionResult:
    """Result of PDF extraction."""
    data: ExtractedData
    raw_response: str
    model_used: str

@dataclass
class InjectionResult:
    """Result of template injection."""
    filled_text: str
    placeholders_found: List[FieldName]
    placeholders_filled: List[FieldName]
    placeholders_missing: List[FieldName]
```

### 3.2 Module Interfaces

#### Extractor Module (`poc/extractor.py`)

```python
def extract_from_pdf(
    pdf_path: Path,
    schema_path: Path,
    api_key: str,
    model: str = "gemini-1.5-flash"
) -> ExtractionResult:
    """
    Extract field values from PDF using Gemini.

    Args:
        pdf_path: Path to source PDF file
        schema_path: Path to JSON Schema file
        api_key: Gemini API key
        model: Gemini model name

    Returns:
        ExtractionResult with extracted data

    Raises:
        FileNotFoundError: If PDF or schema not found
        ValueError: If schema is invalid
        RuntimeError: If Gemini API call fails
    """
    ...

def load_schema(schema_path: Path) -> SchemaDict:
    """Load and validate JSON Schema from file."""
    ...

def build_extraction_prompt(schema: SchemaDict) -> str:
    """Build prompt instructing Gemini to extract fields."""
    ...
```

#### Injector Module (`poc/injector.py`)

```python
def inject_values(
    template_path: Path,
    extracted_data: ExtractedData
) -> InjectionResult:
    """
    Replace placeholders in template with extracted values.

    Args:
        template_path: Path to YAML template file
        extracted_data: Dictionary of field names to values

    Returns:
        InjectionResult with filled text and statistics
    """
    ...

def load_template(template_path: Path) -> str:
    """Load YAML template and return raw text content."""
    ...

def find_placeholders(template_text: str) -> List[FieldName]:
    """Extract all {{field_name}} placeholders from template."""
    ...

def replace_placeholders(
    template_text: str,
    values: ExtractedData
) -> tuple[str, List[FieldName], List[FieldName]]:
    """
    Replace placeholders with values.

    Returns:
        Tuple of (filled_text, filled_fields, missing_fields)
    """
    ...
```

#### Main Module (`poc/main.py`)

```python
def run_poc(
    pdf_path: Path,
    template_path: Path,
    schema_path: Path,
    output_dir: Path
) -> None:
    """
    Run complete POC: extraction → injection.

    Saves:
        - extracted_data.json: Raw extraction output
        - filled_document.txt: Injected template
    """
    ...
```

---

## 4. External Dependencies

### 4.1 Google Gemini API

**SDK**: `google-generativeai`

**Configuration**:
```python
import google.generativeai as genai

genai.configure(api_key=os.environ["GEMINI_API_KEY"])

model = genai.GenerativeModel(
    model_name="gemini-1.5-flash",
    generation_config={
        "response_mime_type": "application/json",
        "response_schema": schema_dict
    }
)
```

**Structured Output**:
- Pass JSON Schema via `response_schema` parameter
- Set `response_mime_type` to `application/json`
- Gemini returns JSON conforming to schema

**Multimodal Input**:
```python
# Upload PDF for processing
pdf_file = genai.upload_file(pdf_path, mime_type="application/pdf")

# Or inline as bytes
with open(pdf_path, "rb") as f:
    pdf_data = f.read()

response = model.generate_content([
    {"mime_type": "application/pdf", "data": pdf_data},
    extraction_prompt
])
```

### 4.2 Python Dependencies

```
google-generativeai>=0.8.0
python-dotenv>=1.0.0
pyyaml>=6.0
```

---

## 5. File Specifications

### 5.1 YAML Template Format

**File**: `poc/templates/minuta_template.yaml`

**Structure**:
```yaml
# Full document text with {{placeholders}} for blanks
content: |
  NÚMERO _____. En la ciudad de Guatemala, el día {{fecha_documento}}
  comparecen: por una parte {{arrendador_nombre}}, de {{arrendador_edad}},
  {{arrendador_estado_civil}}, {{arrendador_nacionalidad}},
  {{arrendador_profesion}}, con domicilio en {{arrendador_domicilio}},
  quien se identifica con el Documento Personal de Identificación con
  Código Único de Identificación {{arrendador_cui}}...

  [Full document text continues with all {{placeholders}}]
```

**Key Points**:
- YAML file with `content` key containing full text
- Placeholders use `{{field_name}}` syntax
- Preserves exact document structure and formatting
- All static text from DOCX preserved verbatim

### 5.2 JSON Schema Format

**File**: `poc/schemas/minuta_schema.json`

**Structure**:
```json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "type": "object",
  "properties": {
    "arrendador_nombre": {
      "type": "string",
      "description": "Nombre legal completo del arrendador (propietario)"
    },
    "arrendador_cui": {
      "type": "string",
      "description": "Código Único de Identificación del arrendador",
      "pattern": "^\\d{4} \\d{5} \\d{4}$"
    },
    "arrendador_edad": {
      "type": "string",
      "description": "Edad del arrendador en español (ej: cuarenta y siete años)"
    },
    "monto_renta_mensual": {
      "type": "string",
      "description": "Monto de renta mensual en USD (ej: US$ 5.00)"
    }
  },
  "required": ["arrendador_nombre", "arrendador_cui"]
}
```

**Field Categories** (from requirements FR-3):
- Identity: `proper_name`, `cui_guatemala`
- Personal: `age_spanish`, `marital_status`, `nationality`, `occupation`
- Location: `address`
- Temporal: `date_spanish`, `duration_years`, `duration_months`
- Financial: `currency_usd`, `percentage`
- Property: `area_m2`, `registry_number`
- Legal: `company_name`

### 5.3 Output Files

**Extracted Data**: `poc/output/extracted_data.json`
```json
{
  "arrendador_nombre": "Oscar Leonidas Cabrera Escalante",
  "arrendador_cui": "1985 52025 0922",
  "arrendador_edad": "cuarenta y siete años",
  "monto_renta_mensual": "US$ 5.00"
}
```

**Filled Document**: `poc/output/filled_document.txt`
- Full document text with placeholders replaced

---

## 6. Extraction Prompt Design

### 6.1 System Prompt

```
You are a document extraction specialist. Your task is to extract specific
field values from a Spanish-language legal document (PDF).

Instructions:
1. Read the entire document carefully
2. Extract ONLY the values that match the requested fields
3. Return values exactly as they appear in the document
4. For fields not found, return null
5. Do not infer or fabricate values - only extract what exists

The document is a commercial lease Letter of Intent (Carta de Intención)
from Guatemala.
```

### 6.2 Extraction Prompt Template

```
Extract the following fields from the attached PDF document.
Return a JSON object with the field values.

Field definitions are provided in the schema. Extract values exactly as
they appear in the document. If a field is not found, set its value to null.

Important:
- Names should be complete (first, middle, last names)
- CUI numbers should include spaces (format: XXXX XXXXX XXXX)
- Amounts should include currency symbol (US$)
- Dates should be in Spanish as written
- Ages should be in Spanish as written
```

---

## 7. Error Handling Strategy

### 7.1 POC-Level Error Handling

For the POC, minimal error handling focused on:

| Error Type | Handling |
|------------|----------|
| File not found | Raise with clear message |
| Invalid JSON Schema | Raise with validation error |
| Gemini API failure | Raise with API error details |
| Empty extraction | Return empty dict, log warning |
| Missing placeholder value | Use empty string, track in result |

### 7.2 Future Considerations (Out of Scope)

- Retry logic with exponential backoff
- Fallback to alternative models
- Partial extraction recovery
- Structured logging

---

## 8. Directory Structure

```
poc/
├── __init__.py
├── main.py              # Entry point, orchestration
├── extractor.py         # PDF → JSON extraction
├── injector.py          # Template → filled document
├── templates/
│   └── minuta_template.yaml
├── schemas/
│   └── minuta_schema.json
├── output/              # Generated outputs
│   ├── extracted_data.json
│   └── filled_document.txt
└── REPORT.md            # Evaluation report
```

---

## 9. Design Decisions

| Decision | Rationale | Alternatives Considered |
|----------|-----------|------------------------|
| Gemini 1.5 Flash | Fast, cost-effective for POC | Pro (slower, more expensive) |
| PDF as inline data | Simpler than file upload API | `genai.upload_file()` |
| YAML for template | Human-readable, preserves formatting | JSON, plain text |
| JSON Schema for fields | Native Gemini support | Pydantic, custom format |
| Simple string replacement | Adequate for POC | Jinja2 engine (overkill) |
| Flat field structure | Matches document structure | Nested objects |

---

## 10. Traceability Matrix

| Requirement | Design Component | Implementation |
|-------------|-----------------|----------------|
| FR-1 (Template Format) | Section 5.1 | `injector.load_template()` |
| FR-2 (Schema Format) | Section 5.2 | `extractor.load_schema()` |
| FR-3 (Field Types) | Section 5.2 Field Categories | Schema properties |
| FR-4 (Extraction Flow) | Section 2.1 | `extractor.extract_from_pdf()` |
| FR-5 (Injection Flow) | Section 2.2 | `injector.inject_values()` |
| FR-6 (Ground Truth) | Section 5.3 | Manual comparison |
| AC-1 (Template Loading) | Section 3.2 | `load_template()` |
| AC-2 (Schema Loading) | Section 3.2 | `load_schema()` |
| AC-3 (PDF Extraction) | Section 4.1 | Gemini API call |
| AC-4 (Output Structure) | Section 3.1 | `ExtractionResult` |
| AC-5 (Task-Agnostic) | Section 5.1, 5.2 | Config-driven design |

---

*This design document translates requirements into implementable architecture for the POC.*
