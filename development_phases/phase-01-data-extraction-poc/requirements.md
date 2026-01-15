# Phase 01 — Data Extraction POC: Requirements

## Metadata
- Phase ID: `phase-01-data-extraction-poc`
- Owner(s): Human stakeholder + Claude
- Services/Areas: `poc/` (new module)
- Target Dates: 2025-12-18 → TBD
- Stakeholders: Human (product owner, approver)

## Objectives
- Build a task-agnostic document extraction module
- Accept YAML template + schema reference as input configuration
- Extract field values from source PDF using LLM/NLP
- Output populated data object matching the schema structure
- Validate output against ground truth markdown transcriptions

## Scope Definition

### In Scope
- YAML template: the **full document text** (converted from DOCX) with `{{placeholders}}` where blanks are
- Schema reference: defines the type and constraints for each placeholder field
- Python module that loads template + schema and extracts values from PDF to fill placeholders
- Single PDF → data object workflow
- Ground truth validation using existing markdown transcriptions

### Out of Scope (Future Phases)
- DOCX output generation (populating the actual Word document)
- Web interface or API
- Batch processing of multiple documents
- Database storage
- Production hardening (error handling, logging, retries)

## Requirements

### User Stories

1. **As a** document processor, **I want to** convert a DOCX template into a YAML template containing the full document text with `{{placeholders}}` where blanks are, **so that** I have a machine-readable representation of the document to be filled.

2. **As a** document processor, **I want to** define a schema reference that specifies the type and constraints for each field (e.g., proper name, CUI number, currency amount), **so that** the extraction module knows what kind of data to look for.

3. **As a** document processor, **I want to** pass a source PDF along with a YAML template and schema reference to the extraction module, **so that** it automatically extracts the required field values.

4. **As a** document processor, **I want to** receive a structured data object (dict/JSON) containing the extracted values keyed by field name, **so that** I can use this data for downstream processing.

5. **As a** developer, **I want** the module to be task-agnostic (not hardcoded to lease contracts), **so that** I can reuse it for any document type by providing different YAML + schema pairs.

### Acceptance Criteria (EARS)

**AC-1: YAML Template Loading**
```
WHEN a YAML template file path is provided
THE SYSTEM SHALL parse the full document text and identify all {{placeholder}} fields
WHERE the template contains the complete document text with {{field_name}} syntax for blanks
```

**AC-2: Schema Reference Loading**
```
WHEN a schema reference file path is provided
THE SYSTEM SHALL parse the schema and build a mapping of field names to their type definitions
WHERE each field has at minimum: type, description
```

**AC-3: PDF Extraction**
```
WHEN a source PDF file path is provided along with loaded template and schema
THE SYSTEM SHALL use LLM to extract values for each field defined in the template
WHERE extraction is guided by the field type constraints in the schema
```

**AC-4: Output Structure**
```
WHEN extraction is complete
THE SYSTEM SHALL return a dictionary/JSON object with field names as keys and extracted values as values
WHERE the structure mirrors the template hierarchy
```

**AC-5: Task-Agnostic Design**
```
WHEN a different YAML template + schema pair is provided
THE SYSTEM SHALL extract values according to the new configuration
WHERE no code changes are required to support new document types
```

### Functional Requirements

**FR-1: Template Format**
- Template must be valid YAML
- Template contains the **full document text** converted from DOCX
- Blanks in the original DOCX are replaced with `{{field_name}}` placeholders
- Supports nested structure (sections, clauses, subclauses) mirroring DOCX organization
- Static text (non-blank portions) preserved exactly as in original DOCX

**FR-2: Schema Format**
- Schema is a **JSON Schema** file (native Gemini structured output support)
- Passed directly to Gemini via `responseSchema` or `responseJsonSchema` parameter
- Each field definition includes:
  - `type`: JSON type (string, number, etc.)
  - `description`: semantic hint for extraction (e.g., "Full legal name of the landlord")
  - `pattern` (optional): regex for validation (e.g., `"^\\d{4} \\d{5} \\d{4}$"` for CUI)
- Set `responseMimeType: application/json` to enforce structured output
- Gemini returns JSON conforming exactly to the schema

**FR-3: Supported Field Types**
Based on analysis of ground truth documents, the following field types are required:

| Type | Description | Example |
|------|-------------|---------|
| `proper_name` | Full name of a person | Oscar Leonidas Cabrera Escalante |
| `company_name` | Legal entity name | INMOBILIARIA MATER TERRA, SOCIEDAD ANÓNIMA |
| `cui_guatemala` | Guatemalan CUI number | 1985 52025 0922 |
| `age_spanish` | Age in Spanish | cuarenta y siete años |
| `marital_status` | Marital status | casado, soltero |
| `nationality` | Nationality | guatemalteco |
| `occupation` | Job/profession | comerciante, Ingeniero Industrial |
| `address` | Physical address | Municipio de Costa Cuca, departamento de Quetzaltenango |
| `date_spanish` | Date in Spanish | diez de septiembre de dos mil veinticinco |
| `currency_usd` | USD amount | US$ 5.00, US$ 5.50 |
| `percentage` | Percentage value | 2.50%, 70% |
| `area_m2` | Area in square meters | 1,500.00 m² |
| `duration_years` | Duration in years | treinta (30) años |
| `duration_months` | Duration in months | cuatro (4) meses |
| `registry_number` | Property/mercantile registry | 3636, 366931 |

**FR-4: Extraction Flow**
- **Input**: PDF file + JSON Schema
- **Process**:
  1. Google OCR extracts text from PDF
  2. Schema is passed to Gemini via `responseSchema` parameter
  3. Gemini extracts field values and returns JSON conforming to schema
- **Output**: JSON object with field names as keys and extracted values as values
- **Important**: YAML template is NOT sent to Gemini (minimizes variability)
- Fields not found in PDF should have `null` value in response

**FR-5: Injection Flow**
- **Input**: YAML template + extracted JSON values
- **Process**: Code performs string replacement of `{{placeholders}}` with values
- **Output**: Filled document text
- **Important**: Gemini never sees or modifies template text (legal document precision)

**FR-6: Ground Truth Validation**
- Module should support comparison of output against ground truth
- Ground truth source: `misuper_docs/LOI_LT_MASAGUA.md` entity table

### Non-functional Requirements

**NFR-1: Performance**
- Extraction should complete within reasonable time (< 60 seconds for sample PDF)
- No specific latency requirements for POC

**NFR-2: Reliability**
- POC does not require robust error handling
- Basic validation that files exist and are readable

**NFR-3: Maintainability**
- Code should be readable and documented
- Clear separation between template loading, schema loading, and extraction logic

**NFR-4: Extensibility**
- Adding new field types should require only schema changes, not code changes
- Adding new document types should require only new YAML + schema files

### Business Rules

**BR-1: Field Type Inference**
- The schema type guides extraction, not strict validation
- LLM should use type as semantic hint (e.g., "look for a person's full name")

**BR-2: Language**
- All source documents are in Spanish
- Field values may be in Spanish (dates, numbers written out)

**BR-3: Partial Extraction**
- If a field cannot be found, return null/empty rather than failing
- Partial results are acceptable for POC

## Detailed Feature Specification

### Feature A: YAML Template System

**Purpose**: Represent the full document text in YAML format with `{{placeholders}}` for blanks.

**Must Have**:
- Convert DOCX template text to YAML structure
- Replace blank fields (`________`) with named `{{placeholders}}`
- Preserve document hierarchy (sections, clauses)
- Parse template and extract list of all placeholder field names

**Nice to Have**:
- Template validation (check all placeholders have schema entries)
- Automated DOCX-to-YAML conversion tool

---

### Feature B: Schema Reference System

**Purpose**: Define extraction fields as JSON Schema for Gemini structured output.

**Must Have**:
- JSON Schema file with field definitions
- Each field has: type, description, optional pattern
- Compatible with Gemini `responseSchema` parameter

**Example**:
```json
{
  "type": "object",
  "properties": {
    "landlord_name": {
      "type": "string",
      "description": "Full legal name of the landlord"
    },
    "landlord_cui": {
      "type": "string",
      "pattern": "^\\d{4} \\d{5} \\d{4}$",
      "description": "Guatemalan CUI number"
    }
  },
  "required": ["landlord_name", "landlord_cui"]
}
```

**Nice to Have**:
- Pydantic model generation from schema
- Schema validation tooling

---

### Feature C: Extraction (Mining)

**Purpose**: Extract field values from PDF using Google OCR + Gemini.

**Must Have**:
- Google OCR to extract text from PDF
- Pass JSON Schema to Gemini as `responseSchema`
- Set `responseMimeType: application/json`
- Gemini returns JSON conforming to schema
- YAML template is NOT sent to Gemini

**Nice to Have**:
- Confidence scores per field
- Fallback strategies if extraction fails

---

### Feature D: Injection (Replacement)

**Purpose**: Fill template placeholders with extracted values.

**Must Have**:
- Load YAML template with `{{placeholders}}`
- Load extracted JSON values
- String replacement: `{{field_name}}` → value
- Output filled document text

**Nice to Have**:
- Validation that all placeholders have values
- Report of missing/unfilled fields

## Data and Types

### Core Types (Python)

```python
# Conceptual - to be refined in design.md

# YAML Template: Full document text with {{placeholders}}
Template = str  # Raw text content with {{field_name}} placeholders

# JSON Schema: Passed to Gemini for structured output
Schema = Dict[str, Any]  # JSON Schema object

# Extracted Data: JSON response from Gemini
ExtractedData = Dict[str, str]  # field_name -> extracted value

# Filled Document: Result of injection
FilledDocument = str  # Template with placeholders replaced
```

## Files Affected

### New Files
- `poc/` — POC module root
- `poc/templates/minuta_template.yaml` — YAML template (full document text with placeholders)
- `poc/schemas/minuta_schema.json` — JSON Schema (for Gemini structured output)
- `poc/extractor.py` — Extraction module (OCR + Gemini)
- `poc/injector.py` — Injection module (string replacement)

### Reference Files (Read-Only)
- `misuper_docs/LOI_LT_MASAGUA.md` — Ground truth for extraction validation
- `misuper_docs/Minuta_prueba_IA.md` — Ground truth for template structure
- `misuper_docs/LOI LT MASAGUA.pdf` — Source PDF for extraction

## Validation and Testing Requirements

### Manual Validation
- Run extraction on `LOI LT MASAGUA.pdf`
- Run injection on YAML template
- Compare extracted values against ground truth (`LOI_LT_MASAGUA.md` entity table)

### Success Metrics
- Extraction: Majority of fields match ground truth values
- Injection: All `{{placeholders}}` replaced with extracted values
- No code changes required to support different document types

---

## Evaluation Requirements (LLM as Judge)

### FR-7: Evaluation Process
- Compare extracted JSON values against ground truth markdown
- For each field: mark as correct, incorrect, or missing
- Calculate accuracy percentage
- Identify patterns in failures (field types that fail more often)

### FR-8: Improvement Identification
- Analyze extraction failures
- Suggest prompt improvements
- Suggest schema refinements
- Document any Gemini limitations encountered

### FR-9: Report Generation
- Create `poc/REPORT.md` with:
  - Summary of results
  - Extraction accuracy by field
  - Injection results
  - Issues found
  - Recommended improvements
  - Next steps

## Open Questions

1. ~~**Placeholder syntax**~~ — RESOLVED: `{{field_name}}`
2. ~~**LLM choice**~~ — RESOLVED: Google Gemini
3. ~~**Template content**~~ — RESOLVED: Full document text with `{{placeholders}}` for blanks

## Decision Log

| Date | Decision | Rationale |
|------|----------|-----------|
| 2025-12-18 | YAML + schema architecture | Task-agnostic, declarative approach |
| 2025-12-18 | Ground truth validation approach | Use existing markdown transcriptions as reference |
| 2025-12-18 | Placeholder syntax: `{{field_name}}` | Jinja2/Mustache standard; widely recognized in YAML templating |
| 2025-12-18 | LLM: Google Gemini | Per human direction |
| 2025-12-18 | Template contains full document text | YAML template is the complete DOCX text with {{placeholders}} for blanks |
| 2025-12-18 | Schema ref is JSON Schema | Native Gemini structured output support via responseSchema parameter |
| 2025-12-18 | Template NOT sent to Gemini | Minimizes variability; Gemini only extracts, code injects |
| 2025-12-18 | Google OCR + Gemini for extraction | OCR extracts text, Gemini returns structured JSON |
