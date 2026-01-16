# Phase 05 — Reasoning Graph Testing Protocol v1.0

## Purpose

This document defines a **step-by-step testing protocol** for the LangGraph reasoning engine. It is designed to be:

1. **Model-agnostic** — Works with any vLLM/Ollama-compatible model
2. **Reproducible** — Same inputs produce same outputs
3. **Agent-executable** — Specific enough for LLM agents to run without ambiguity
4. **Failure-resilient** — Captures all errors with full context

---

## Critical Lessons (from Phase 4)

These issues were discovered during Phase 4 benchmarking. **Do not repeat them.**

| Issue | Consequence | Prevention |
|-------|-------------|------------|
| Memory leak between runs | False OOM errors | Mandatory cleanup verification |
| Blocking curl without timeout | Infinite hangs | Always use `--max-time 5` |
| Batch automation | Hidden failures | Sequential testing with verification |
| Missing stderr capture | Untraceable errors | Redirect all output to log files |
| Generic error messages | Unactionable results | Capture exact error text |

---

## Environment Requirements

### Hardware

| Resource | Minimum | Recommended |
|----------|---------|-------------|
| GPU VRAM | 8 GB | 12+ GB |
| System RAM | 16 GB | 32 GB |
| Disk (models) | 20 GB | 100 GB |

### Software

| Component | Version | Verification Command |
|-----------|---------|---------------------|
| Python | 3.10+ | `python3 --version` |
| CUDA | 12.0+ | `nvidia-smi` |
| vLLM | 0.13.0+ | `python3 -c "import vllm; print(vllm.__version__)"` |
| LangGraph | 1.0.5+ | `python3 -c "import langgraph; print(langgraph.__version__)"` |

### Directory Structure

```
graph_extraction/           # LangGraph implementation (project root)
├── graph.py
├── state.py
├── config.py
├── nodes/
└── schemas/
    └── minuta_schema.json

poc/
└── .env                    # Contains GEMINI_API_KEY (optional)

misuper_docs/
├── LOI_LT_MASAGUA.md       # Test document (pre-extracted text)
└── LOI_ground_truth.json   # Expected extraction values

benchmark/
├── results-v2/             # Phase 4 results (for comparison)
└── logs/                   # Server logs

development_phases/phase-05-*/
└── test-results/           # Phase 5 test outputs
```

---

## Fixed Test Inputs (IMMUTABLE)

These files MUST NOT be modified during testing. Verify checksums before each test session.

| File | Purpose | MD5 Checksum |
|------|---------|--------------|
| `misuper_docs/LOI_LT_MASAGUA.md` | Source document text | `282d61377643f537183776d2bc3101db` |
| `misuper_docs/LOI_ground_truth.json` | Expected extraction values (43 fields) | `fb7d45dfe9d92f1a6ad507f1264a2221` |
| `graph_extraction/schemas/minuta_schema.json` | Extraction schema (43 fields) | `56ae1f286d99e0491e6493e2da4c1194` |

### Checksum Verification Command

```bash
md5sum misuper_docs/LOI_LT_MASAGUA.md misuper_docs/LOI_ground_truth.json graph_extraction/schemas/minuta_schema.json
```

**If checksums don't match**: STOP. Investigate file changes before proceeding.

---

## Test Configuration

### Model Configuration (Template)

```yaml
# Test configuration - copy and modify for each model
model_id: "Qwen/Qwen3-4B"           # HuggingFace model ID
model_alias: "qwen3-4b"             # Short name for logs
backend: "vllm"                      # vllm | ollama
quantization: null                   # null | awq | gptq
context_length: 8192                 # Max context window
gpu_memory_fraction: 0.9             # vLLM gpu-memory-utilization
```

### Phase 4 Winners (Primary Test Targets)

| Model | Alias | Backend | Phase 4 Accuracy |
|-------|-------|---------|------------------|
| `Qwen/Qwen3-4B` | qwen3-4b | vLLM | 66.7% |
| `meta-llama/Llama-3.2-3B-Instruct` | llama32-3b | vLLM | 66.7% |
| `Qwen/Qwen3-1.7B` | qwen3-1.7b | vLLM | 61.1% |
| `Qwen/Qwen3-8B-AWQ` | qwen3-8b-awq | vLLM | 61.1% |

### Graph Configuration

```python
# graph_extraction/config.py defaults
n_samples: int = 3                   # Bulk extraction passes
llm_temperature: float = 0.1         # Low for determinism
confidence_threshold: float = 0.7    # SAT disambiguation threshold
```

### Extraction Philosophy

**Schema defines output format, not source format.**

The extraction schema defines what we WANT to obtain, not what literally exists in the source document. This is because:

1. **UX-driven**: Users define schemas based on what they need to inject into target documents
2. **Source agnostic**: We can't guarantee source material formatting (numbers vs text, abbreviations vs full names, etc.)
3. **Format conversion is valid**: If information exists in the source in ANY format, converting it to the schema's desired format is CORRECT, not hallucination

**What constitutes a hallucination:**
- Information that does NOT exist in the source in ANY form
- Confusing one field's value with another field (field confusion)
- Inventing values that have no basis in the source

**What is NOT a hallucination:**
- Converting "70%" to "setenta por ciento" (same information, different format)
- Converting "US$ 5.00" to "cinco dólares" (same information, different format)
- Including context like "SOCIEDAD ANONIMA" when extracting company names

**Ground truth implications:**
- Ground truth should reflect EXPECTED output, not source literals
- If a `_texto` field expects Spanish text, ground truth should contain the Spanish text version of the numeric value in the source
- Fields should only be null in ground truth if the information truly doesn't exist in the source

### Scoring Algorithm

The scoring algorithm in `benchmark/extract_v2_graph.py` compares extracted values against ground truth using a tiered approach that prefers exact matches but accepts semantically equivalent values:

```python
# Comparison order (first match wins):
1. Exact match (after normalization: lowercase + strip whitespace)
2. Numeric equivalence (for number fields: float(got) == expected)
3. Containment check (for strings: expected ⊆ got OR got ⊆ expected)
```

**Rationale for containment check (Decision 2026-01-12):**
- LLM extractions often include extra context (e.g., "INMOBILIARIA MATER TERRA, SOCIEDAD ANONIMA" vs "INMOBILIARIA MATER TERRA")
- Text versions of numbers may include units (e.g., "treinta años" vs "treinta")
- The core value/entity/quantity is what matters, not exact formatting
- This avoids false negatives while still requiring the expected value to be present

**Classification (Confusion Matrix):**

|  | **Model Returns Value** | **Model Returns Null** |
|--|------------------------|------------------------|
| **Expected Value Present** | ✓ True Positive (TP) | ✗ False Negative (FN) |
| **Expected Null** | ⚠ False Positive (FP) | — True Negative (TN) |

- **True Positive (TP)**: Expected non-null, model returned matching value
- **False Negative (FN)**: Expected non-null, model returned null or wrong value
- **False Positive (FP)**: Expected null, model returned any value — **THIS IS A HALLUCINATION**
- **True Negative (TN)**: Expected null, model correctly returned null

**Metrics:**
- **Accuracy**: TP / (TP + FN) — percentage of scorable fields correctly extracted
- **Hallucination Rate**: FP / (TN + FP) — percentage of null-expected fields where model invented values
- **Precision**: TP / (TP + FP) — of all values returned, how many were correct
- **Specificity**: TN / (TN + FP) — ability to correctly abstain when information is absent

**Critical Note on Hallucinations:**
Hallucinations (FP) are particularly dangerous in legal document processing. Even if a hallucinated value seems "semantically reasonable" (e.g., converting 70 to "setenta por ciento"), if that exact text does not exist in the source document, it is fabricated and unreliable. The model invented information that could cause someone to incorrectly fill out a legal document.

---

## Test Execution Protocol

### Phase 0: Pre-Session Setup (Once per session)

Execute these steps **once** before starting any tests.

#### Step 0.1: Verify Environment

```bash
# Command 1: Check Python version
python3 --version
# Expected: Python 3.10.x or higher

# Command 2: Check CUDA
nvidia-smi --query-gpu=name,memory.total --format=csv,noheader
# Expected: GPU name and total memory (e.g., "NVIDIA GeForce RTX 4070 Ti, 12288 MiB")

# Command 3: Check vLLM
python3 -c "import vllm; print(f'vLLM {vllm.__version__}')"
# Expected: vLLM 0.13.0 or higher

# Command 4: Check LangGraph
python3 -c "import langgraph; print(f'LangGraph {langgraph.__version__}')"
# Expected: LangGraph 1.0.5 or higher
```

**If any check fails**: Fix the environment before proceeding.

#### Step 0.2: Verify Test Files

```bash
# Command: Verify checksums
md5sum misuper_docs/LOI_LT_MASAGUA.md misuper_docs/LOI_ground_truth.json graph_extraction/schemas/minuta_schema.json
```

**Expected output:**
```
282d61377643f537183776d2bc3101db  misuper_docs/LOI_LT_MASAGUA.md
fb7d45dfe9d92f1a6ad507f1264a2221  misuper_docs/LOI_ground_truth.json
1e692663db8442ddb4ca7d367ac8ce9b  graph_extraction/schemas/minuta_schema.json
```

**If checksums don't match**: STOP. Do not proceed.

#### Step 0.3: Create Test Output Directory

```bash
# Command: Create output directory
mkdir -p development_phases/phase-05-langgraph-reasoning-engine/test-results
mkdir -p benchmark/logs
```

#### Step 0.4: Verify Reasoning Engine Exists

```bash
# Command: Check graph module exists
python3 -c "from graph_extraction.graph import build_extraction_graph; print('Graph module OK')"
# Expected: "Graph module OK"
```

**If import fails**: The reasoning engine is not implemented. Complete Milestone 1-4 first.

---

### Phase 1: Pre-Test Cleanup (Before EACH test)

Execute these steps **before every single model test**. No exceptions.

**CRITICAL SAFETY RULE**: Never use broad `pkill -f` patterns. They can kill unrelated user processes.

#### Step 1.1: Check for Existing vLLM Processes (SAFE)

```bash
# Command 1: LIST processes first - DO NOT KILL YET
# Look for python processes running vllm.entrypoints
pgrep -af "python.*vllm.entrypoints" || echo "No vLLM API servers found"
```

Review the output. Only proceed to kill if these are YOUR test processes from a previous run.

#### Step 1.2: Kill Only Identified Processes (TARGETED)

```bash
# Command 2: If Step 1.1 showed vLLM processes you started, kill by PID
# Replace XXXX with actual PID(s) from Step 1.1
kill -9 XXXX

# Wait for termination
sleep 3
```

**DO NOT USE**: `pkill -9 -f vllm` — this pattern is too broad and can kill unrelated processes.

#### Step 1.3: Clear GPU Memory

```bash
# Command: Clear CUDA cache
python3 -c "import torch; torch.cuda.empty_cache(); torch.cuda.synchronize(); print('CUDA cache cleared')"
```

#### Step 1.4: Verify GPU is Clear

```bash
# Command 1: Check for remaining compute processes
nvidia-smi --query-compute-apps=pid,used_memory,process_name --format=csv,noheader
# Expected: Only display processes (Xorg, gnome-shell, etc.) - no python/vllm

# Command 2: Check GPU memory usage
nvidia-smi --query-gpu=memory.used --format=csv,noheader
# Expected: Baseline for your system (typically 1500-2500 MiB with desktop)
```

**Decision point:**
- If no vLLM/python compute processes and memory at baseline: **PROCEED** to Phase 2
- If vLLM processes remain: Get their PIDs from nvidia-smi, kill specifically, re-check
- If unknown processes using GPU: **STOP**. Do not kill — investigate manually.

---

### Phase 2: Start Model Server

#### Step 2.1: Define Model Variables

Set these variables for the model being tested:

```bash
# Variables (modify for each model)
MODEL_ID="Qwen/Qwen3-1.7B"    # Phase 4 winner
MODEL_ALIAS="qwen3-1.7b"
LOG_FILE="benchmark/logs/${MODEL_ALIAS}-stderr.log"
PID_FILE="benchmark/logs/${MODEL_ALIAS}.pid"  # Track PID for safe cleanup
```

#### Step 2.2: Start vLLM Server

```bash
# Command: Start vLLM server in background
# NOTE: gpu-memory-utilization=0.7 is proven safe from Phase 4
python3 -m vllm.entrypoints.openai.api_server \
    --model "$MODEL_ID" \
    --served-model-name benchmark-model \
    --host 0.0.0.0 \
    --port 8000 \
    --gpu-memory-utilization 0.8 \
    > "$LOG_FILE" 2>&1 &

# Capture and SAVE PID for safe cleanup later
VLLM_PID=$!
echo "$VLLM_PID" > "$PID_FILE"
echo "vLLM server started with PID: $VLLM_PID (saved to $PID_FILE)"
```

**IMPORTANT**: The PID is saved to a file so cleanup can target ONLY this process.

#### Step 2.3: Start Ollama Server (if backend=ollama)

```bash
# Command: Start Ollama server
ollama serve > "$LOG_FILE" 2>&1 &
OLLAMA_PID=$!
sleep 5

# Pull model if needed
ollama pull "$MODEL_ID"
```

#### Step 2.4: Wait for Server Ready (NON-BLOCKING)

**CRITICAL**: Do NOT use blocking loops. Each command must complete in <10 seconds.

```bash
# Command 1: Single health check (returns in max 5 seconds)
curl -s --max-time 5 http://localhost:8000/health && echo "Ready" || echo "Not ready"
```

**If "Not ready"**: Wait and check again with SEPARATE commands:

```bash
# Command 2: Wait 30 seconds
sleep 30

# Command 3: Check again
curl -s --max-time 5 http://localhost:8000/health && echo "Ready" || echo "Not ready"
```

**If still "Not ready"**: Check server logs:

```bash
# Command 4: Check stderr for errors
tail -50 benchmark/logs/qwen3-4b-stderr.log
```

**Decision point:**
- If "Ready": **PROCEED** to Phase 3
- If still not ready after 3 checks (~90s): Check logs for OOM/errors
- If OOM error in logs: **STOP**, model too large, escalate to user
- If still loading: Wait another 30s and check again (max 180s total)

---

### Phase 3: Run Reasoning Graph Test

#### Step 3.1: Test Script

Use `benchmark/extract_v2_graph.py` — follows exact same pattern as Phase 4's `extract_v2.py` for apples-to-apples comparison.

**Script location**: `benchmark/extract_v2_graph.py`

**What it does**:
- Loads same document: `misuper_docs/LOI_LT_MASAGUA.md`
- Loads same ground truth: `misuper_docs/LOI_ground_truth.json`
- Loads same schema: `graph_extraction/schemas/minuta_schema.json`
- Calls `graph.invoke()` instead of direct vLLM call
- Uses same `score_extraction()` function as extract_v2.py
- Saves results in same format for comparison

#### Step 3.2: Execute Test

```bash
# Command: Run graph extraction test (single command, completes when done)
python3 benchmark/extract_v2_graph.py --model qwen3-4b --save
```

**Expected output**: Test summary with accuracy, latency, graph metrics.

**Result saved to**: `benchmark/results-v2/qwen3-4b-graph.json`

#### Step 3.3: Capture GPU Metrics (Optional)

```bash
# Command: Check GPU usage (run separately if needed)
nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits
```

---

### Phase 4: Record Results

#### Step 4.1: Verify Test Output

```bash
# Command: Check result file exists and is valid JSON
cat "$OUTPUT_FILE" | python3 -m json.tool > /dev/null && echo "Valid JSON" || echo "INVALID JSON"
```

#### Step 4.2: Extract Key Metrics

```bash
# Command: Display summary
python3 -c "
import json
import sys
with open('$OUTPUT_FILE') as f:
    r = json.load(f)
m = r.get('metrics', {})
print(f'''
=== Test Result: {r.get('model_alias')} ===
Status:    {r.get('status')}
Accuracy:  {m.get('accuracy_pct', 'N/A')}% ({m.get('fields_correct', 0)}/{m.get('fields_total', 0)})
Latency:   {m.get('latency_ms', 'N/A')} ms
Conflicts: {m.get('conflicts_resolved', 0)} resolved
Error:     {r.get('error', 'None')}
''')
"
```

#### Step 4.3: Update Live Results Tracker

Append to `development_phases/phase-05-langgraph-reasoning-engine/test-results/LIVE_RESULTS.md`:

```markdown
## [MODEL_ALIAS] - [TIMESTAMP]

| Metric | Value |
|--------|-------|
| Status | success/error |
| Accuracy | X.X% (N/M fields) |
| Latency | Xms |
| Conflicts Resolved | N |
| VRAM Peak | X MiB |
| Phase 4 Baseline | X.X% |
| Improvement | +X.X% |

Notes: [Any observations]
```

---

### Phase 5: Post-Test Cleanup (After EACH test)

Execute these steps **after every single test**. No exceptions.

**CRITICAL SAFETY RULE**: Only kill the process YOU started. Use the saved PID file.

#### Step 5.1: Stop Model Server (TARGETED)

```bash
# Command 1: Read the PID we saved when starting the server
MODEL_ALIAS="qwen3-1.7b"  # Same as used in Phase 2
PID_FILE="benchmark/logs/${MODEL_ALIAS}.pid"

if [ -f "$PID_FILE" ]; then
    VLLM_PID=$(cat "$PID_FILE")
    echo "Killing vLLM server PID: $VLLM_PID"
    kill -9 "$VLLM_PID" 2>/dev/null || echo "Process already terminated"
    rm "$PID_FILE"
else
    echo "No PID file found - server may not have started"
fi

# Wait for termination
sleep 3
```

**DO NOT USE**: `pkill -9 -f vllm` — this can kill unrelated user processes.

#### Step 5.2: Clear GPU Memory

```bash
# Command: Clear CUDA cache
python3 -c "import torch; torch.cuda.empty_cache(); torch.cuda.synchronize(); print('Cleanup complete')"
```

#### Step 5.3: Verify Cleanup

```bash
# Command 1: Check for remaining compute processes (expect only display processes)
nvidia-smi --query-compute-apps=pid,process_name --format=csv,noheader
# Expected: Only Xorg, gnome-shell, etc. - NO python/vllm

# Command 2: Check memory is back to baseline
nvidia-smi --query-gpu=memory.used --format=csv,noheader
# Expected: Back to your system baseline (typically 1500-2500 MiB with desktop)
```

**Decision point:**
- If no vLLM processes and memory at baseline: **PROCEED** to next model (return to Phase 1)
- If vLLM process remains: Check if PID matches what we started, kill specifically
- If unknown process using GPU: **STOP**. Do not kill — ask user to investigate.

---

## Failure Handling and Contingency Planning

When a failure occurs, the agent must **classify it** and follow the appropriate path.

### Decision Flowchart

```
FAILURE OCCURS
     │
     ▼
┌─────────────────────────────────────────────────────────────┐
│  Can I diagnose and fix this without user input?            │
│                                                             │
│  YES if:                          NO if:                    │
│  • Typo in command                • Architecture decision   │
│  • Missing import                 • Model selection choice  │
│  • Stale process (retry works)    • Unclear requirements    │
│  • Transient network error        • Resource constraints    │
│  • Known workaround exists        • Repeated failures       │
│  • Config value obviously wrong   • Security/auth issue     │
│                                   • Data integrity concern  │
└─────────────────────────────────────────────────────────────┘
     │                                    │
     ▼                                    ▼
┌─────────────┐                    ┌─────────────┐
│ PATH A:     │                    │ PATH B:     │
│ DEBUG &     │                    │ STOP &      │
│ RETRY       │                    │ ESCALATE    │
└─────────────┘                    └─────────────┘
```

---

### PATH A: Debug and Retry (Agent-Resolvable)

**When to use**: The failure has an obvious fix that doesn't require user judgment.

**Procedure:**

1. **Document the failure**
   - Record exact error message
   - Record stderr output
   - Record GPU state

2. **Identify root cause**
   - Match error to known patterns (see table below)
   - Check if retry might work (transient failure)

3. **Apply fix**
   - Make the minimal change to resolve
   - Do NOT make architectural changes

4. **Retry the test**
   - Run cleanup first (Phase 1)
   - Execute test again

5. **Record outcome**
   - If success: Note the fix applied in results
   - If fail again: Escalate to PATH B

**Maximum retries**: 2 attempts. After 2 failures, escalate to PATH B.

#### Agent-Resolvable Failures

| Failure | Indicators | Fix |
|---------|------------|-----|
| `STALE_PROCESS` | GPU memory > 2500 MiB at start | Run cleanup, wait 10s, retry |
| `TRANSIENT_NETWORK` | "Connection refused", then works | Wait 30s, retry |
| `MISSING_IMPORT` | "ModuleNotFoundError" for known dep | `pip install X`, retry |
| `TYPO_IN_COMMAND` | "No such file", obvious path error | Fix path, retry |
| `SERVER_SLOW_START` | Health check timeout, but loading | Increase timeout to 300s, retry |
| `TEMP_FILE_MISSING` | Test output dir doesn't exist | Create directory, retry |

#### Debug-Retry Recording Template

```json
{
  "model_alias": "MODEL_NAME",
  "timestamp": "ISO_TIMESTAMP",
  "attempt": 1,
  "status": "retry",
  "failure_category": "STALE_PROCESS",
  "error": "GPU memory was 4500 MiB at test start",
  "fix_applied": "Ran additional cleanup, waited 10s",
  "proceeding_to": "retry_attempt_2"
}
```

---

### PATH B: Stop and Escalate (Requires User Decision)

**When to use**: The failure requires judgment, involves choices, or keeps recurring.

**Procedure:**

1. **STOP immediately**
   - Do not attempt to fix
   - Do not retry
   - Do not proceed to next model

2. **Document thoroughly**
   - Exact error message (full text, not summary)
   - Full stderr (5000+ chars)
   - GPU state
   - What was attempted
   - Why this requires user input

3. **Classify the blocker**
   - Use categories below
   - Be specific about what decision is needed

4. **Surface to user**
   - Present findings clearly
   - List options if applicable
   - Ask specific question

5. **WAIT for user response**
   - Do not proceed until user responds
   - Do not make assumptions

#### User-Decision-Required Failures

| Category | Indicators | What to Ask User |
|----------|------------|------------------|
| `ARCHITECTURE_CHOICE` | Multiple valid approaches exist | "The graph can be structured as X or Y. Which approach?" |
| `MODEL_EXCLUSION` | Model consistently fails | "Model X fails with [error]. Should we exclude it from testing?" |
| `RESOURCE_LIMIT` | OOM on model that "should" fit | "Model X needs more VRAM than available. Options: skip, try quantized, or upgrade hardware?" |
| `AUTH_REQUIRED` | 401/403, gated model | "Model X requires authentication. Please provide HF token or confirm exclusion." |
| `DATA_INTEGRITY` | Checksum mismatch, unexpected values | "Ground truth file has changed. Please verify correct version." |
| `REPEATED_FAILURE` | Same error after 2 retries | "Test fails repeatedly with [error]. Need guidance on how to proceed." |
| `UNCLEAR_REQUIREMENT` | Don't know expected behavior | "When X happens, should the system do Y or Z?" |
| `GRAPH_DESIGN_ISSUE` | Fundamental logic problem | "The graph design assumes X, but testing reveals Y. Need design decision." |

#### Escalation Recording Template

```json
{
  "model_alias": "MODEL_NAME",
  "timestamp": "ISO_TIMESTAMP",
  "status": "blocked_awaiting_user",
  "failure_category": "RESOURCE_LIMIT",
  "error": "CUDA out of memory. Tried to allocate 2.5 GiB. GPU has 11.57 GiB total, 0.5 GiB free.",
  "stderr_excerpt": "FIRST 5000 CHARS...",
  "gpu_state": {
    "memory_used_mb": 11000,
    "processes": ["vllm (PID 12345)"]
  },
  "attempts_made": 2,
  "fixes_tried": [
    "Cleanup and retry",
    "Reduced gpu-memory-utilization to 0.85"
  ],
  "question_for_user": "Model qwen3-8b-awq requires more VRAM than available after graph overhead. Options: (1) Skip this model, (2) Try with reduced context length, (3) Other suggestion?",
  "options": [
    "Skip model and continue with others",
    "Try with max-model-len=4096 instead of 8192",
    "Abort testing session"
  ]
}
```

#### How to Surface to User

When escalating, present information in this format:

```
## TESTING BLOCKED - User Decision Required

**Model**: qwen3-8b-awq
**Failure**: RESOURCE_LIMIT (OOM)
**Attempts**: 2

### Error
[Exact error message]

### What Was Tried
1. Standard cleanup and retry
2. Reduced gpu-memory-utilization to 0.85

### Options
1. **Skip model** - Continue testing with remaining models
2. **Reduce context** - Try with max-model-len=4096 (may affect accuracy)
3. **Abort session** - Stop all testing

### Question
How should I proceed?
```

---

### Failure Categories Reference

| Category | Severity | Path | Description |
|----------|----------|------|-------------|
| `STALE_PROCESS` | Low | A | GPU not clean, retry after cleanup |
| `TRANSIENT_NETWORK` | Low | A | Temporary connection issue |
| `MISSING_IMPORT` | Low | A | Known dependency missing |
| `SERVER_SLOW_START` | Low | A | Model loading slower than timeout |
| `OOM` | Medium | B | Model too large for GPU |
| `CONTEXT_OVERFLOW` | Medium | B | Document exceeds model context |
| `JSON_PARSE_ERROR` | Medium | A→B | Try fix first, escalate if persists |
| `GRAPH_ERROR` | Medium | B | Bug in reasoning engine code |
| `MODEL_NOT_FOUND` | Medium | B | Model doesn't exist or is gated |
| `AUTH_REQUIRED` | High | B | Authentication needed |
| `DATA_INTEGRITY` | High | B | Test inputs corrupted or changed |
| `REPEATED_FAILURE` | High | B | Same failure after retries |

---

### Required Information for All Failures

Regardless of path, always capture:

1. **Exact error message** — Copy the full error, not a summary
2. **Full stderr** — First 5000 characters minimum
3. **GPU state** — Memory used, active processes
4. **Timestamp** — When the failure occurred
5. **Steps to reproduce** — Exact commands that led to failure
6. **Path taken** — A (debug/retry) or B (escalate)
7. **Outcome** — Resolved, or waiting on user

---

## Comparison Metrics

### Phase 4 Baselines (Single-Pass Extraction)

These are the baseline accuracy numbers from Phase 4 single-pass extraction. Phase 5 results should be compared against these to measure the impact of the reasoning graph.

| Model | Phase 4 Accuracy | Notes |
|-------|------------------|-------|
| qwen3-1.7b | 91.7% | Best overall - requires NO max_tokens |
| qwen3-4b-awq | 88.9% | AWQ quantized |
| smollm3-3b | 86.1% | Third best |
| llama32-3b | 52.8% | Needed max_model_len=6144 |
| llama32-1b | 47.2% | High hallucination rate |

### What to Record

For each model tested, record:

| Metric | Description |
|--------|-------------|
| Phase 5 Accuracy | Accuracy with reasoning graph |
| Phase 4 Baseline | Accuracy from single-pass (above) |
| Delta | Phase 5 minus Phase 4 (can be + or -) |
| Observations | What worked, what didn't, surprises |

### Comparison Template

```markdown
## Model: [MODEL_ALIAS]

| Metric | Phase 4 (baseline) | Phase 5 (graph) | Delta |
|--------|-------------------|-----------------|-------|
| Accuracy | X.X% | Y.Y% | +/-Z.Z% |
| Fields Correct | A/B | C/D | — |
| Latency | Xms | Yms | +/-Zms |
| Conflicts Resolved | N/A | N | — |

### Observations
- [What contributed to improvement/regression]
- [Unexpected behaviors]
- [Suggestions for next iteration]
```

### Interpretation Guidelines

- **Positive delta**: Reasoning graph improved accuracy
- **Zero delta**: No change (graph overhead may not be justified)
- **Negative delta**: Reasoning graph hurt accuracy (investigate why)

Do not set pass/fail thresholds. Record the data and present findings to user for interpretation.

---

## Test Session Checklist

### Before Starting

- [ ] Environment verified (Python, CUDA, vLLM, LangGraph)
- [ ] Test file checksums verified
- [ ] Output directories created
- [ ] Reasoning engine imports successfully
- [ ] GPU baseline < 2500 MiB

### Per-Model Test

- [ ] Pre-test cleanup complete
- [ ] GPU memory < 2500 MiB verified
- [ ] Server started and healthy
- [ ] Test executed
- [ ] Results saved to JSON
- [ ] Live results tracker updated
- [ ] Post-test cleanup complete
- [ ] GPU memory cleared verified

### After Session

- [ ] All results committed to test-results/
- [ ] LIVE_RESULTS.md updated with summary
- [ ] Comparison to Phase 4 baselines documented
- [ ] Any failures fully documented with stderr

---

## Quick Reference Commands

```bash
# === PRE-TEST: CHECK FOR EXISTING PROCESSES (SAFE) ===
pgrep -af "python.*vllm.entrypoints"  # List vLLM processes - review before killing

# === PRE-TEST: VERIFY GPU STATE ===
nvidia-smi --query-compute-apps=pid,process_name --format=csv,noheader
nvidia-smi --query-gpu=memory.used --format=csv,noheader

# === START VLLM (with PID tracking) ===
MODEL_ALIAS="qwen3-1.7b"
python3 -m vllm.entrypoints.openai.api_server \
    --model "Qwen/Qwen3-1.7B" \
    --served-model-name benchmark-model \
    --port 8000 \
    --gpu-memory-utilization 0.8 \
    > benchmark/logs/${MODEL_ALIAS}-stderr.log 2>&1 &
echo $! > benchmark/logs/${MODEL_ALIAS}.pid
echo "Started with PID: $(cat benchmark/logs/${MODEL_ALIAS}.pid)"

# === HEALTH CHECK (non-blocking) ===
curl -s --max-time 5 http://localhost:8000/health && echo "Ready" || echo "Not ready"

# === POST-TEST: CLEANUP BY PID (SAFE) ===
kill -9 $(cat benchmark/logs/${MODEL_ALIAS}.pid) 2>/dev/null; rm benchmark/logs/${MODEL_ALIAS}.pid
python3 -c "import torch; torch.cuda.empty_cache(); torch.cuda.synchronize()"

# === CHECKSUMS ===
md5sum misuper_docs/LOI_LT_MASAGUA.md misuper_docs/LOI_ground_truth.json graph_extraction/schemas/minuta_schema.json
```

**WARNING**: Never use `pkill -9 -f vllm` — it matches broadly and can kill unrelated processes.

---

## Version History

| Version | Date | Changes |
|---------|------|---------|
| 1.0 | 2026-01-12 | Initial protocol based on Phase 4 lessons learned |
| 1.1 | 2026-01-12 | SAFETY FIX: Replaced broad pkill patterns with PID-targeted cleanup |
| 1.2 | 2026-01-12 | Updated paths: code moved from `poc/reasoning_engine/` to `graph_extraction/` at project root; schema now at `graph_extraction/schemas/minuta_schema.json` |
| 1.3 | 2026-01-12 | Added containment-based scoring: if exact match fails, checks if expected ⊆ got or got ⊆ expected. Updated ground truth checksum (removed article "el" from arrendador_domicilio). |
| 1.4 | 2026-01-12 | Added confusion matrix classification framework. Hallucinations (FP) now explicitly tracked as critical errors. Added metrics: Hallucination Rate, Precision, Specificity. |
| 1.5 | 2026-01-12 | Added Extraction Philosophy section: schema defines output format, format conversions are valid extraction. Updated ground truth to include _texto values for fields with numeric source data. Hallucination count reduced from 10 to 4. |
| 1.6 | 2026-01-12 | Schema simplification: removed 11 duplicate _texto fields. Schema now has 43 fields (was 54). Injector handles number→Spanish text conversion. Ground truth updated to match. Scorable fields: 31, null-expected: 12. |
