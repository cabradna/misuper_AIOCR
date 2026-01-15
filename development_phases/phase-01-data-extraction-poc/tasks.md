# Phase 01 — Data Extraction POC: Tasks

## Metadata
- Phase ID: `phase-01-data-extraction-poc`
- Parent: `design.md`
- Status: Draft
- Last Updated: 2025-12-18

---

## Task Overview

| Category | Task Count | Status |
|----------|------------|--------|
| Setup | 3 | ⬜ |
| YAML Template | 2 | ⬜ |
| JSON Schema | 2 | ⬜ |
| Extractor Module | 4 | ⬜ |
| Injector Module | 3 | ⬜ |
| Main Orchestration | 2 | ⬜ |
| Testing | 3 | ⬜ |
| Evaluation | 3 | ⬜ |
| Report | 1 | ⬜ |
| **Total** | **23** | |

---

## 1. Setup Tasks

### 1.1 Create POC Directory Structure
- [ ] Create `poc/` root directory
- [ ] Create `poc/templates/` subdirectory
- [ ] Create `poc/schemas/` subdirectory
- [ ] Create `poc/output/` subdirectory
- [ ] Create `poc/__init__.py`

**Depends on**: None
**Outputs**: Directory structure ready

### 1.2 Verify Environment Configuration
- [ ] Confirm `.env` file exists with `GEMINI_API_KEY`
- [ ] Test API key validity (simple Gemini ping)

**Depends on**: 1.1
**Outputs**: Verified working API key

### 1.3 Install Dependencies
- [ ] Create `poc/requirements.txt`:
  ```
  google-generativeai>=0.8.0
  python-dotenv>=1.0.0
  pyyaml>=6.0
  ```
- [ ] Install dependencies: `pip install -r poc/requirements.txt`

**Depends on**: 1.1
**Outputs**: Dependencies installed

---

## 2. YAML Template Tasks

### 2.1 Analyze DOCX Ground Truth
- [ ] Read `misuper_docs/Minuta_prueba_IA.md`
- [ ] Identify all blank patterns (`________`, `(_______)`)
- [ ] Map blanks to semantic field names
- [ ] Create placeholder naming convention

**Depends on**: None (can run in parallel with 1.x)
**Outputs**: Field name mapping document

### 2.2 Create YAML Template File
- [ ] Create `poc/templates/minuta_template.yaml`
- [ ] Copy full document text from ground truth
- [ ] Replace all blanks with `{{field_name}}` placeholders
- [ ] Verify YAML syntax is valid
- [ ] Document placeholder inventory in template header

**Depends on**: 2.1
**Outputs**: `poc/templates/minuta_template.yaml`

---

## 3. JSON Schema Tasks

### 3.1 Analyze PDF Ground Truth
- [ ] Read `misuper_docs/LOI_LT_MASAGUA.md`
- [ ] Review entity table with extracted values
- [ ] Map entities to template placeholders
- [ ] Identify field types for each placeholder

**Depends on**: 2.1 (need placeholder names)
**Outputs**: Field-to-type mapping

### 3.2 Create JSON Schema File
- [ ] Create `poc/schemas/minuta_schema.json`
- [ ] Define each field with:
  - `type`: string (all fields for POC)
  - `description`: Spanish semantic hint for extraction
  - `pattern`: regex for CUI, amounts (optional)
- [ ] Add `required` array for critical fields
- [ ] Validate schema syntax

**Depends on**: 3.1
**Outputs**: `poc/schemas/minuta_schema.json`

---

## 4. Extractor Module Tasks

### 4.1 Implement Schema Loading
- [ ] Create `poc/extractor.py`
- [ ] Implement `load_schema(schema_path: Path) -> dict`
- [ ] Add basic validation (file exists, valid JSON)

**Depends on**: 1.3, 3.2
**Outputs**: Working `load_schema()` function

### 4.2 Implement Gemini Client Setup
- [ ] Import `google.generativeai`
- [ ] Load API key from environment
- [ ] Configure model with structured output settings:
  ```python
  generation_config = {
      "response_mime_type": "application/json",
      "response_schema": schema
  }
  ```

**Depends on**: 1.2, 4.1
**Outputs**: Configured Gemini client

### 4.3 Implement Extraction Prompt
- [ ] Create `build_extraction_prompt()` function
- [ ] Write system prompt for document extraction
- [ ] Include field extraction instructions
- [ ] Test prompt clarity

**Depends on**: 3.2
**Outputs**: Working prompt builder

### 4.4 Implement Main Extraction Function
- [ ] Implement `extract_from_pdf(pdf_path, schema_path, api_key) -> ExtractionResult`
- [ ] Load PDF as bytes or upload file
- [ ] Call Gemini with PDF + prompt
- [ ] Parse JSON response
- [ ] Return `ExtractionResult` dataclass

**Depends on**: 4.1, 4.2, 4.3
**Outputs**: Complete `extractor.py`

---

## 5. Injector Module Tasks

### 5.1 Implement Template Loading
- [ ] Create `poc/injector.py`
- [ ] Implement `load_template(template_path: Path) -> str`
- [ ] Parse YAML and extract `content` field
- [ ] Return raw template text

**Depends on**: 1.3, 2.2
**Outputs**: Working `load_template()` function

### 5.2 Implement Placeholder Discovery
- [ ] Implement `find_placeholders(template_text: str) -> List[str]`
- [ ] Use regex: `r'\{\{(\w+)\}\}'`
- [ ] Return unique list of field names

**Depends on**: 5.1
**Outputs**: Working `find_placeholders()` function

### 5.3 Implement Value Injection
- [ ] Implement `inject_values(template_path, extracted_data) -> InjectionResult`
- [ ] Load template
- [ ] Find all placeholders
- [ ] Replace `{{field}}` with corresponding value
- [ ] Track filled vs missing placeholders
- [ ] Return `InjectionResult` dataclass

**Depends on**: 5.1, 5.2
**Outputs**: Complete `injector.py`

---

## 6. Main Orchestration Tasks

### 6.1 Create Main Entry Point
- [ ] Create `poc/main.py`
- [ ] Implement `run_poc()` function
- [ ] Load environment variables
- [ ] Define file paths (PDF, template, schema)
- [ ] Call extractor → save JSON
- [ ] Call injector → save filled text

**Depends on**: 4.4, 5.3
**Outputs**: Working `main.py`

### 6.2 Add CLI Interface
- [ ] Add `if __name__ == "__main__"` block
- [ ] Support command-line arguments (optional):
  - `--pdf`: Source PDF path
  - `--template`: Template path
  - `--schema`: Schema path
  - `--output`: Output directory

**Depends on**: 6.1
**Outputs**: Runnable CLI

---

## 7. Testing Tasks

### 7.1 Run Extraction Test
- [ ] Execute extraction on `misuper_docs/LOI LT MASAGUA.pdf`
- [ ] Verify JSON output is valid
- [ ] Save to `poc/output/extracted_data.json`
- [ ] Log extraction time

**Depends on**: 6.1
**Outputs**: `extracted_data.json`

### 7.2 Run Injection Test
- [ ] Execute injection with extracted data
- [ ] Verify all placeholders addressed
- [ ] Save to `poc/output/filled_document.txt`
- [ ] Log injection statistics

**Depends on**: 7.1
**Outputs**: `filled_document.txt`

### 7.3 Manual Sanity Check
- [ ] Open `filled_document.txt`
- [ ] Verify text structure preserved
- [ ] Spot-check a few injected values

**Depends on**: 7.2
**Outputs**: Sanity check passed

---

## 8. Evaluation Tasks (LLM as Judge)

### 8.1 Prepare Ground Truth Reference
- [ ] Extract entity table from `LOI_LT_MASAGUA.md`
- [ ] Format as comparison checklist
- [ ] Map entity names to schema field names

**Depends on**: 7.1
**Outputs**: Ground truth reference ready

### 8.2 Compare Extraction vs Ground Truth
- [ ] For each field in schema:
  - [ ] Get extracted value from JSON
  - [ ] Get ground truth value from MD
  - [ ] Mark: ✅ correct | ❌ incorrect | ⚠️ partial | ➖ missing
- [ ] Calculate accuracy percentage
- [ ] Identify patterns in failures

**Depends on**: 8.1
**Outputs**: Comparison results

### 8.3 Analyze Improvements
- [ ] Review failed extractions
- [ ] Identify prompt improvements
- [ ] Identify schema refinements
- [ ] Document Gemini limitations observed

**Depends on**: 8.2
**Outputs**: Improvement recommendations

---

## 9. Report Tasks

### 9.1 Write POC Report
- [ ] Create `poc/REPORT.md`
- [ ] Include sections:
  - **Summary**: Overall results
  - **Extraction Results**: Field-by-field accuracy
  - **Injection Results**: Placeholder replacement stats
  - **Issues Found**: Problems encountered
  - **Improvements**: Recommendations
  - **Next Steps**: Phase 02 suggestions

**Depends on**: 8.2, 8.3
**Outputs**: `poc/REPORT.md`

---

## Dependency Graph

```
1.1 (dirs) ─┬─▶ 1.2 (env) ─────────────────────────────────────┐
            │                                                   │
            └─▶ 1.3 (deps) ─┬─▶ 4.1 (schema load) ─────────────┤
                            │                                   │
                            └─▶ 5.1 (template load)             │
                                                                │
2.1 (DOCX analysis) ─▶ 2.2 (YAML template) ─▶ 5.1              │
                  │                                             │
                  └─▶ 3.1 (PDF analysis) ─▶ 3.2 (JSON schema)  │
                                                    │           │
                                                    └─▶ 4.1 ────┤
                                                                │
4.1 ─▶ 4.2 (Gemini client) ─┐                                  │
                             ├─▶ 4.4 (extraction) ─┐            │
4.3 (prompt) ───────────────┘                      │            │
                                                   │            │
5.1 ─▶ 5.2 (placeholders) ─▶ 5.3 (injection) ─────┤            │
                                                   │            │
                                                   └─▶ 6.1 (main)
                                                        │
                                                        ▼
                                                   6.2 (CLI)
                                                        │
                                                        ▼
                                                   7.1 (extract test)
                                                        │
                                                        ▼
                                                   7.2 (inject test)
                                                        │
                                                        ▼
                                                   7.3 (sanity check)
                                                        │
                                                        ▼
                                                   8.1 (ground truth)
                                                        │
                                                        ▼
                                                   8.2 (compare)
                                                        │
                                                        ▼
                                                   8.3 (analyze)
                                                        │
                                                        ▼
                                                   9.1 (report)
```

---

## Critical Path

The minimum path to POC completion:

1. **Setup**: 1.1 → 1.2 → 1.3
2. **Template**: 2.1 → 2.2
3. **Schema**: 3.1 → 3.2
4. **Extractor**: 4.1 → 4.2 → 4.3 → 4.4
5. **Injector**: 5.1 → 5.2 → 5.3
6. **Main**: 6.1
7. **Test**: 7.1 → 7.2
8. **Evaluate**: 8.1 → 8.2 → 8.3
9. **Report**: 9.1

**Parallelization Opportunities**:
- Tasks 2.1 and 1.x can run in parallel
- Tasks 4.3 (prompt) and 4.1/4.2 can run in parallel
- Tasks 5.x and 4.x can run in parallel after 1.3

---

## Definition of Done

A task is complete when:
- [ ] Code compiles/runs without errors
- [ ] Output matches expected format
- [ ] Files are saved to correct locations
- [ ] Task checkbox is marked complete

Phase is complete when:
- [ ] All tasks marked complete
- [ ] `poc/REPORT.md` exists with all sections
- [ ] Human review passed

---

*This task breakdown enables systematic implementation of the POC.*
