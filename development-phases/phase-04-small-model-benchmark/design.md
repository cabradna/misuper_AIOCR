# Phase 04 — Small Model Benchmark: Technical Design

## Architecture Overview

Minimal, focused architecture for extraction quality benchmarking.

```
┌─────────────────────────────────────────────────────────────────┐
│                         CLI (__main__.py)                        │
│                    python -m benchmark [args]                    │
└─────────────────────────────────────────────────────────────────┘
                                │
                                ▼
┌─────────────────────────────────────────────────────────────────┐
│                       RUNNER (runner.py)                         │
│              Orchestrates model loading and testing              │
├─────────────────────────────────────────────────────────────────┤
│  For each model:                                                 │
│  1. Start vLLM server                                           │
│  2. Run extraction on 5 LOI documents                           │
│  3. Capture metrics (VRAM, throughput)                          │
│  4. Score quality vs ground truth                               │
│  5. Save results                                                │
│  6. Stop server, clear GPU                                      │
└─────────────────────────────────────────────────────────────────┘
                                │
                ┌───────────────┼───────────────┐
                ▼               ▼               ▼
┌───────────────────┐ ┌─────────────────┐ ┌─────────────────┐
│  extraction.py    │ │   metrics.py    │ │  config/        │
│  - vLLM client    │ │  - nvidia-smi   │ │  - models.yaml  │
│  - Quality scorer │ │  - Token timing │ │                 │
└───────────────────┘ └─────────────────┘ └─────────────────┘
```

---

## File Structure

```
benchmark/
├── __main__.py              # CLI entry point
├── runner.py                # Main orchestration loop
├── extraction.py            # vLLM calls + quality scoring
├── metrics.py               # GPU metrics + timing
├── config/
│   └── models.yaml          # Model registry (26 models)
├── ground_truth/
│   ├── loi_001.json         # Annotated document
│   ├── loi_002.json
│   ├── loi_003.json
│   ├── loi_004.json
│   └── loi_005.json
└── results/
    ├── raw/                 # Per-model JSON results
    └── summary.csv          # Comparison table
```

**Total: 6 Python files** (including __main__.py)

---

## Component Details

### 1. CLI Entry (`__main__.py`)

```python
"""
Usage:
    python -m benchmark                       # Run all 26 models
    python -m benchmark --model qwen3-8b      # Run single model
    python -m benchmark --list                # List available models
    python -m benchmark --report              # Generate summary from results
    python -m benchmark --cleanup --keep 3    # Delete all but top N model weights
    python -m benchmark --storage             # Show disk usage by model
    python -m benchmark --kill-stale          # Kill any orphaned vLLM processes
"""

import argparse
from benchmark.runner import BenchmarkRunner

def main():
    parser = argparse.ArgumentParser(description="Small Model Benchmark")
    parser.add_argument("--model", help="Test specific model only")
    parser.add_argument("--list", action="store_true", help="List models")
    parser.add_argument("--report", action="store_true", help="Generate report")
    parser.add_argument("--skip-existing", action="store_true",
                        help="Skip models with existing results")
    args = parser.parse_args()

    runner = BenchmarkRunner()

    if args.list:
        runner.list_models()
    elif args.report:
        runner.generate_report()
    elif args.model:
        runner.run_single(args.model)
    else:
        runner.run_all(skip_existing=args.skip_existing)

if __name__ == "__main__":
    main()
```

---

### 2. Runner (`runner.py`)

Main orchestration loop.

```python
import subprocess
import time
from pathlib import Path
from dataclasses import dataclass
from typing import Optional
import yaml
import json

from benchmark.extraction import ExtractionBenchmark
from benchmark.metrics import MetricsCollector

@dataclass
class ModelConfig:
    name: str
    hf_repo: str
    quantization: Optional[str]  # "awq", "gptq", or None
    vram_estimate_mb: int

@dataclass
class BenchmarkResult:
    model: str
    quality_score: float           # % accuracy vs ground truth
    vs_gemini_delta: float         # Difference from Gemini baseline
    vram_idle_mb: int
    vram_peak_mb: int
    throughput_tok_s: float
    avg_latency_ms: float
    tokens_in: int
    tokens_out: int
    documents_tested: int
    fields_correct: int
    fields_total: int
    errors: list[str]
    timestamp: str

class BenchmarkRunner:
    def __init__(self, config_path: Path = Path("benchmark/config/models.yaml")):
        self.config_path = config_path
        self.models = self._load_models()
        self.results_dir = Path("benchmark/results")
        self.results_dir.mkdir(parents=True, exist_ok=True)

    def _load_models(self) -> list[ModelConfig]:
        with open(self.config_path) as f:
            data = yaml.safe_load(f)
        return [ModelConfig(**m) for m in data["models"]]

    def run_all(self, skip_existing: bool = False):
        """Run benchmark on all models."""
        print(f"Starting benchmark of {len(self.models)} models")

        for i, model in enumerate(self.models, 1):
            print(f"\n[{i}/{len(self.models)}] {model.name}")

            if skip_existing and self._result_exists(model.name):
                print(f"  Skipping (result exists)")
                continue

            try:
                result = self._benchmark_model(model)
                self._save_result(result)
                self._print_summary(result)
            except Exception as e:
                print(f"  ERROR: {e}")
                self._save_error(model.name, str(e))

        self.generate_report()

    def _benchmark_model(self, model: ModelConfig) -> BenchmarkResult:
        """Run full benchmark on a single model."""
        metrics = MetricsCollector()
        extractor = ExtractionBenchmark()

        # Start vLLM server
        print(f"  Starting vLLM server...")
        server = self._start_vllm(model)

        try:
            # Wait for server ready
            self._wait_for_server()

            # Capture idle VRAM
            vram_idle = metrics.get_vram_used_mb()
            print(f"  VRAM (idle): {vram_idle} MB")

            # Run extraction benchmark
            print(f"  Running extraction on 5 documents...")
            extraction_results = extractor.run(model.name)

            # Capture peak VRAM during generation
            vram_peak = metrics.get_vram_peak_mb()

            return BenchmarkResult(
                model=model.name,
                quality_score=extraction_results["accuracy"],
                vs_gemini_delta=extraction_results["vs_gemini"],
                vram_idle_mb=vram_idle,
                vram_peak_mb=vram_peak,
                throughput_tok_s=extraction_results["throughput"],
                avg_latency_ms=extraction_results["avg_latency"],
                tokens_in=extraction_results["tokens_in"],
                tokens_out=extraction_results["tokens_out"],
                documents_tested=extraction_results["docs_tested"],
                fields_correct=extraction_results["fields_correct"],
                fields_total=extraction_results["fields_total"],
                errors=extraction_results.get("errors", []),
                timestamp=time.strftime("%Y-%m-%dT%H:%M:%S")
            )
        finally:
            # Always stop server and clear GPU
            self._stop_vllm(server)
            metrics.clear_gpu_memory()

    def _start_vllm(self, model: ModelConfig) -> subprocess.Popen:
        """Start vLLM server as subprocess."""
        cmd = [
            "python", "-m", "vllm.entrypoints.openai.api_server",
            "--model", model.hf_repo,
            "--port", "8000",
            "--gpu-memory-utilization", "0.9",
        ]
        if model.quantization:
            cmd.extend(["--quantization", model.quantization])

        return subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)

    def _stop_vllm(self, server: subprocess.Popen):
        """Stop vLLM server."""
        server.terminate()
        server.wait(timeout=30)
```

---

### 3. Extraction (`extraction.py`)

vLLM calls and quality scoring.

```python
import json
import time
from pathlib import Path
from openai import OpenAI
from rapidfuzz import fuzz

class ExtractionBenchmark:
    def __init__(self):
        self.client = OpenAI(base_url="http://localhost:8000/v1", api_key="dummy")
        self.ground_truth_dir = Path("benchmark/ground_truth")
        self.gemini_baseline = self._load_gemini_baseline()
        self.prompt_template = self._load_prompt()

    def run(self, model_name: str) -> dict:
        """Run extraction on all ground truth documents."""
        results = {
            "docs_tested": 0,
            "fields_correct": 0,
            "fields_total": 0,
            "tokens_in": 0,
            "tokens_out": 0,
            "latencies": [],
            "errors": []
        }

        for gt_file in sorted(self.ground_truth_dir.glob("loi_*.json")):
            doc_result = self._test_document(gt_file)
            results["docs_tested"] += 1
            results["fields_correct"] += doc_result["correct"]
            results["fields_total"] += doc_result["total"]
            results["tokens_in"] += doc_result["tokens_in"]
            results["tokens_out"] += doc_result["tokens_out"]
            results["latencies"].append(doc_result["latency_ms"])
            if doc_result.get("error"):
                results["errors"].append(doc_result["error"])

        # Calculate aggregates
        results["accuracy"] = (results["fields_correct"] / results["fields_total"]) * 100
        results["vs_gemini"] = results["accuracy"] - self.gemini_baseline["accuracy"]
        results["avg_latency"] = sum(results["latencies"]) / len(results["latencies"])
        total_time = sum(results["latencies"]) / 1000  # Convert to seconds
        results["throughput"] = results["tokens_out"] / total_time if total_time > 0 else 0

        return results

    def _test_document(self, gt_file: Path) -> dict:
        """Test extraction on a single document."""
        with open(gt_file) as f:
            ground_truth = json.load(f)

        # Load PDF text (pre-extracted)
        pdf_text = self._load_pdf_text(ground_truth["source_file"])

        # Build prompt
        prompt = self.prompt_template.format(document_text=pdf_text)

        # Call model
        start = time.perf_counter()
        try:
            response = self.client.chat.completions.create(
                model="benchmark-model",
                messages=[{"role": "user", "content": prompt}],
                temperature=0,
                max_tokens=2000
            )
            latency_ms = (time.perf_counter() - start) * 1000

            # Parse response
            extracted = self._parse_json_response(response.choices[0].message.content)

            # Score vs ground truth
            correct, total = self._score_extraction(extracted, ground_truth["fields"])

            return {
                "correct": correct,
                "total": total,
                "tokens_in": response.usage.prompt_tokens,
                "tokens_out": response.usage.completion_tokens,
                "latency_ms": latency_ms
            }
        except Exception as e:
            return {
                "correct": 0,
                "total": len(ground_truth["fields"]),
                "tokens_in": 0,
                "tokens_out": 0,
                "latency_ms": 0,
                "error": str(e)
            }

    def _score_extraction(self, extracted: dict, ground_truth: dict) -> tuple[int, int]:
        """Score extracted fields against ground truth."""
        correct = 0
        total = len(ground_truth)

        for field, expected in ground_truth.items():
            actual = extracted.get(field, "")
            # Fuzzy match with 85% threshold
            similarity = fuzz.ratio(str(expected).lower(), str(actual).lower()) / 100
            if similarity >= 0.85:
                correct += 1

        return correct, total

    def _parse_json_response(self, text: str) -> dict:
        """Extract JSON from model response."""
        # Try to find JSON in response
        try:
            # Look for JSON block
            if "```json" in text:
                start = text.find("```json") + 7
                end = text.find("```", start)
                text = text[start:end]
            return json.loads(text)
        except:
            return {}
```

---

### 4. Metrics (`metrics.py`)

GPU monitoring and timing.

```python
import subprocess
import xml.etree.ElementTree as ET
import torch

class MetricsCollector:
    def __init__(self):
        self._peak_vram = 0

    def get_vram_used_mb(self) -> int:
        """Get current VRAM usage via nvidia-smi."""
        result = subprocess.run(
            ["nvidia-smi", "-q", "-x"],
            capture_output=True,
            text=True
        )
        root = ET.fromstring(result.stdout)
        used = root.find(".//fb_memory_usage/used").text
        return int(used.split()[0])  # "5432 MiB" -> 5432

    def get_vram_peak_mb(self) -> int:
        """Get peak VRAM usage (tracks maximum seen)."""
        current = self.get_vram_used_mb()
        self._peak_vram = max(self._peak_vram, current)
        return self._peak_vram

    def clear_gpu_memory(self):
        """Clear GPU memory between models."""
        torch.cuda.empty_cache()
        torch.cuda.synchronize()
        self._peak_vram = 0

    def get_gpu_info(self) -> dict:
        """Get GPU name and total VRAM."""
        result = subprocess.run(
            ["nvidia-smi", "-q", "-x"],
            capture_output=True,
            text=True
        )
        root = ET.fromstring(result.stdout)
        gpu = root.find("gpu")
        return {
            "name": gpu.find("product_name").text,
            "vram_total_mb": int(gpu.find(".//fb_memory_usage/total").text.split()[0])
        }
```

---

### 5. Model Registry (`config/models.yaml`)

```yaml
# Model registry for benchmark
# All models under 8GB VRAM (Q4 quantization)

models:
  # Priority models (likely top performers for Spanish)
  - name: deepseek-r1-0528-qwen3-8b
    hf_repo: deepseek-ai/DeepSeek-R1-0528-Qwen3-8B
    quantization: null
    vram_estimate_mb: 5500

  - name: qwen3-8b
    hf_repo: Qwen/Qwen2.5-7B-Instruct-AWQ
    quantization: awq
    vram_estimate_mb: 5200

  - name: gemma3-4b
    hf_repo: google/gemma-3-4b-it
    quantization: null
    vram_estimate_mb: 2600

  - name: phi4-mini
    hf_repo: microsoft/Phi-4-mini-instruct
    quantization: null
    vram_estimate_mb: 2300

  - name: gemma3n-e2b
    hf_repo: google/gemma-3n-E2B-it
    quantization: null
    vram_estimate_mb: 2000

  - name: smollm3-3b
    hf_repo: HuggingFaceTB/SmolLM3-3B-Instruct
    quantization: null
    vram_estimate_mb: 2000

  # Extended models
  - name: qwen3-7b
    hf_repo: Qwen/Qwen2.5-7B-Instruct-AWQ
    quantization: awq
    vram_estimate_mb: 4900

  - name: qwen3-4b
    hf_repo: Qwen/Qwen2.5-3B-Instruct
    quantization: null
    vram_estimate_mb: 2600

  - name: qwen3-1.7b
    hf_repo: Qwen/Qwen2.5-1.5B-Instruct
    quantization: null
    vram_estimate_mb: 1200

  - name: qwen3-0.6b
    hf_repo: Qwen/Qwen2.5-0.5B-Instruct
    quantization: null
    vram_estimate_mb: 500

  - name: llama31-8b
    hf_repo: meta-llama/Llama-3.1-8B-Instruct
    quantization: null
    vram_estimate_mb: 5100

  - name: llama32-3b
    hf_repo: meta-llama/Llama-3.2-3B-Instruct
    quantization: null
    vram_estimate_mb: 2000

  - name: llama32-1b
    hf_repo: meta-llama/Llama-3.2-1B-Instruct
    quantization: null
    vram_estimate_mb: 800

  - name: gemma3-12b
    hf_repo: google/gemma-3-12b-it
    quantization: null
    vram_estimate_mb: 7800

  - name: gemma2-9b
    hf_repo: google/gemma-2-9b-it
    quantization: null
    vram_estimate_mb: 5800

  - name: phi35-mini
    hf_repo: microsoft/Phi-3.5-mini-instruct
    quantization: null
    vram_estimate_mb: 2600

  - name: mistral-nemo
    hf_repo: mistralai/Mistral-Nemo-Instruct-2407
    quantization: null
    vram_estimate_mb: 7500

  - name: deepseek-r1-distill-7b
    hf_repo: deepseek-ai/DeepSeek-R1-Distill-Qwen-7B
    quantization: null
    vram_estimate_mb: 4800

  - name: deepseek-r1-distill-1.5b
    hf_repo: deepseek-ai/DeepSeek-R1-Distill-Qwen-1.5B
    quantization: null
    vram_estimate_mb: 1000

  - name: hermes3-8b
    hf_repo: NousResearch/Hermes-3-Llama-3.1-8B
    quantization: null
    vram_estimate_mb: 5100

  - name: smollm2-1.7b
    hf_repo: HuggingFaceTB/SmolLM2-1.7B-Instruct
    quantization: null
    vram_estimate_mb: 1200

  - name: granite3-3b
    hf_repo: ibm-granite/granite-3.0-3b-a800m-instruct
    quantization: null
    vram_estimate_mb: 1900

  - name: yi-coder-9b
    hf_repo: 01-ai/Yi-Coder-9B-Chat
    quantization: null
    vram_estimate_mb: 5500

  - name: nemotron-nano-9b
    hf_repo: nvidia/Llama-3.1-Nemotron-Nano-8B-v1
    quantization: null
    vram_estimate_mb: 5500

  - name: starling-7b
    hf_repo: Nexusflow/Starling-LM-7B-beta
    quantization: null
    vram_estimate_mb: 4900

  - name: solar-10.7b
    hf_repo: upstage/SOLAR-10.7B-Instruct-v1.0
    quantization: null
    vram_estimate_mb: 6500
```

---

### 6. Ground Truth Format

Simple JSON per document:

```json
{
  "source_file": "LOI LT MASAGUA.pdf",
  "fields": {
    "empresa": "Distribuidora ABC S.A.",
    "representante": "Juan Carlos López",
    "fecha": "15 de enero de 2025",
    "direccion": "4a Avenida 12-34, Zona 10, Guatemala",
    "monto": "$50,000.00",
    "plazo": "90 días",
    "objeto": "Suministro de productos alimenticios"
  }
}
```

---

## Output Format

### Per-Model Result (`results/raw/{model}.json`)

```json
{
  "model": "qwen3-8b",
  "quality_score": 87.5,
  "vs_gemini_delta": -5.2,
  "vram_idle_mb": 5100,
  "vram_peak_mb": 5400,
  "throughput_tok_s": 45.2,
  "avg_latency_ms": 2340,
  "tokens_in": 12500,
  "tokens_out": 3200,
  "documents_tested": 5,
  "fields_correct": 28,
  "fields_total": 32,
  "errors": [],
  "timestamp": "2026-01-05T14:30:00"
}
```

### Summary CSV (`results/summary.csv`)

```csv
model,quality_score,vs_gemini,vram_mb,throughput,latency_ms,recommendation
deepseek-r1-0528-qwen3-8b,92.3,-0.5,5500,52.1,1890,Recommended
qwen3-8b,87.5,-5.2,5100,45.2,2340,Acceptable
phi4-mini,78.1,-14.7,2300,68.4,1560,Limited
...
```

---

## Dependencies

```toml
[project.optional-dependencies]
benchmark = [
    "vllm>=0.13.0",
    "openai>=1.0.0",
    "pdfplumber>=0.10.0",
    "rapidfuzz>=3.0.0",
    "pyyaml>=6.0",
    "rich>=13.0.0",
    "psutil>=5.9.0",       # Process management
]
```

**Python**: 3.10 - 3.13

---

## Process Management

Critical: vLLM servers must be properly cleaned up to prevent GPU memory leaks and port conflicts.

### Process Cleanup (`metrics.py`)

```python
import subprocess
import signal
import psutil

def kill_stale_vllm_processes() -> int:
    """Kill any orphaned vLLM processes. Returns count killed."""
    killed = 0
    for proc in psutil.process_iter(['pid', 'name', 'cmdline']):
        try:
            cmdline = ' '.join(proc.info['cmdline'] or [])
            if 'vllm.entrypoints' in cmdline or 'vllm.engine' in cmdline:
                print(f"  Killing stale vLLM process: PID {proc.pid}")
                proc.terminate()
                proc.wait(timeout=10)
                killed += 1
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            pass
    return killed

def check_port_available(port: int = 8000) -> bool:
    """Check if vLLM port is available."""
    import socket
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        return s.connect_ex(('localhost', port)) != 0

def ensure_clean_state() -> None:
    """Ensure no stale processes before starting new model."""
    # Kill any orphaned vLLM processes
    killed = kill_stale_vllm_processes()
    if killed:
        print(f"  Cleaned up {killed} stale process(es)")

    # Verify port is free
    if not check_port_available(8000):
        raise RuntimeError("Port 8000 still in use after cleanup")

    # Clear GPU memory
    clear_gpu_memory()

    # Verify GPU memory is actually free
    vram_used = get_vram_used_mb()
    if vram_used > 500:  # More than 500MB still used
        print(f"  Warning: {vram_used}MB VRAM still in use")
```

### Safe Server Lifecycle (`runner.py`)

```python
def _stop_vllm(self, server: subprocess.Popen) -> None:
    """Stop vLLM server with escalating force."""
    if server.poll() is not None:
        return  # Already dead

    # Step 1: Graceful termination
    server.terminate()
    try:
        server.wait(timeout=15)
        return
    except subprocess.TimeoutExpired:
        pass

    # Step 2: Force kill
    print("  Server not responding, force killing...")
    server.kill()
    try:
        server.wait(timeout=10)
    except subprocess.TimeoutExpired:
        # Step 3: Nuclear option - kill by port
        self._kill_process_on_port(8000)

def _kill_process_on_port(self, port: int) -> None:
    """Kill whatever is using the port."""
    try:
        result = subprocess.run(
            ["fuser", "-k", f"{port}/tcp"],
            capture_output=True,
            timeout=5
        )
    except Exception as e:
        print(f"  Warning: Could not kill process on port {port}: {e}")

def _benchmark_model(self, model: ModelConfig) -> BenchmarkResult:
    """Run benchmark with guaranteed cleanup."""
    metrics = MetricsCollector()

    # ALWAYS start with clean state
    metrics.ensure_clean_state()

    server = None
    try:
        server = self._start_vllm(model)
        # ... benchmark logic ...
    finally:
        # ALWAYS cleanup, even on exception
        if server:
            self._stop_vllm(server)
        metrics.ensure_clean_state()  # Double-check cleanup
```

### Pre-Run Validation

```python
def validate_environment() -> bool:
    """Run before benchmark suite to ensure clean state."""
    issues = []

    # Check for stale processes
    stale = kill_stale_vllm_processes()
    if stale:
        print(f"Cleaned up {stale} stale vLLM process(es)")

    # Check port
    if not check_port_available(8000):
        issues.append("Port 8000 is in use")

    # Check GPU memory
    vram = get_vram_used_mb()
    if vram > 500:
        issues.append(f"GPU has {vram}MB already in use")

    if issues:
        print("Environment issues found:")
        for issue in issues:
            print(f"  - {issue}")
        return False

    print("Environment ready")
    return True
```

---

## Error Handling

| Error | Detection | Recovery |
|-------|-----------|----------|
| OOM during load | CUDA OOM exception | Kill server, clear GPU, skip model |
| vLLM crash | Server health check fails | Force kill, retry once |
| Port conflict | Socket check fails | Kill process on port, retry |
| Stale process | Pre-run validation | Kill all vLLM processes |
| Invalid JSON response | JSON parse fails | Score as 0% for that document |
| Model not on HuggingFace | 404 error | Log error, skip model |
| Timeout (>5 min) | Request timeout | Kill server, continue |

```python
# Graceful degradation pattern
def benchmark_model_safe(model: ModelConfig) -> Optional[BenchmarkResult]:
    try:
        return benchmark_model(model)
    except torch.cuda.OutOfMemoryError:
        logger.error(f"{model.name}: OOM - insufficient VRAM")
        kill_stale_vllm_processes()
        clear_gpu_memory()
        return None
    except Exception as e:
        logger.error(f"{model.name}: {e}")
        kill_stale_vllm_processes()
        clear_gpu_memory()
        return None
```
