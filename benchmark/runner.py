"""Benchmark runner - orchestrates model testing."""

import csv
import json
import shutil
import subprocess
import time
from dataclasses import dataclass, asdict
from datetime import datetime
from pathlib import Path
from typing import Optional

import yaml
from rich.console import Console
from rich.table import Table
from rich.progress import Progress, SpinnerColumn, TextColumn

from benchmark.extraction import ExtractionBenchmark
from benchmark.metrics import (
    MetricsCollector,
    ensure_clean_state,
    kill_stale_vllm_processes,
    check_port_available,
    kill_process_on_port
)

console = Console()


@dataclass
class ModelConfig:
    """Configuration for a model to benchmark."""
    name: str
    hf_repo: str
    quantization: Optional[str]  # "awq", "gptq", or None
    vram_estimate_mb: int


@dataclass
class BenchmarkResult:
    """Results from benchmarking a single model."""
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
    errors: list
    timestamp: str
    # Injection metrics
    injection_fill_rate: float = 0.0
    injection_filled: int = 0
    injection_total: int = 0
    recommendation: str = ""       # Tier recommendation


class BenchmarkRunner:
    """Main benchmark orchestration class."""

    VLLM_PORT = 8000
    SERVER_TIMEOUT = 120  # 2 minutes max to start server
    HEALTH_CHECK_INTERVAL = 3  # seconds

    def __init__(
        self,
        config_path: Path = Path("benchmark/config/models.yaml"),
        results_dir: Path = Path("benchmark/results")
    ):
        self.config_path = config_path
        self.results_dir = results_dir
        self.raw_results_dir = results_dir / "raw"
        self.raw_results_dir.mkdir(parents=True, exist_ok=True)
        self.models = self._load_models()
        self.metrics = MetricsCollector()

    def _load_models(self) -> list[ModelConfig]:
        """Load model configurations from YAML."""
        if not self.config_path.exists():
            console.print(f"[red]Config not found: {self.config_path}[/red]")
            return []

        with open(self.config_path) as f:
            data = yaml.safe_load(f)

        return [ModelConfig(**m) for m in data.get("models", [])]

    def list_models(self):
        """Display available models."""
        table = Table(title="Available Models for Benchmark")
        table.add_column("Name", style="cyan")
        table.add_column("HuggingFace Repo", style="green")
        table.add_column("Quantization", style="yellow")
        table.add_column("Est. VRAM (MB)", style="magenta", justify="right")
        table.add_column("Downloaded", style="green", justify="center")

        for model in self.models:
            downloaded = "✓" if self._is_model_downloaded(model) else ""
            table.add_row(
                model.name,
                model.hf_repo,
                model.quantization or "-",
                str(model.vram_estimate_mb),
                downloaded
            )

        console.print(table)
        console.print(f"\nTotal: {len(self.models)} models")

    def _is_model_downloaded(self, model: ModelConfig) -> bool:
        """Check if model weights are already cached."""
        cache_dir = Path.home() / ".cache" / "huggingface" / "hub"
        cache_name = "models--" + model.hf_repo.replace("/", "--")
        model_path = cache_dir / cache_name
        # Check if snapshots exist (indicates complete download)
        snapshots = model_path / "snapshots"
        return snapshots.exists() and any(snapshots.iterdir()) if snapshots.exists() else False

    def download_model(self, model: ModelConfig, timeout: int = 600) -> bool:
        """Download a single model. Returns True if successful."""
        console.print(f"  Downloading {model.hf_repo}...")

        if self._is_model_downloaded(model):
            console.print(f"  [green]Already downloaded[/green]")
            return True

        try:
            import sys
            cmd = [
                sys.executable, "-c",
                f"from huggingface_hub import snapshot_download; "
                f"snapshot_download('{model.hf_repo}')"
            ]
            result = subprocess.run(
                cmd,
                timeout=timeout,
                capture_output=True,
                text=True
            )
            if result.returncode == 0:
                console.print(f"  [green]Download complete[/green]")
                return True
            else:
                console.print(f"  [red]Download failed: {result.stderr[:200]}[/red]")
                return False
        except subprocess.TimeoutExpired:
            console.print(f"  [red]Download timed out after {timeout}s[/red]")
            return False
        except Exception as e:
            console.print(f"  [red]Download error: {e}[/red]")
            return False

    def download_all(self, timeout_per_model: int = 600):
        """Download all models before benchmarking."""
        console.print(f"\n[bold]Downloading {len(self.models)} models[/bold]")
        console.print(f"Timeout per model: {timeout_per_model}s")

        downloaded = 0
        failed = []

        for i, model in enumerate(self.models, 1):
            console.print(f"\n[cyan][{i}/{len(self.models)}] {model.name}[/cyan]")
            if self.download_model(model, timeout_per_model):
                downloaded += 1
            else:
                failed.append(model.name)

        console.print(f"\n[bold]Download Summary:[/bold]")
        console.print(f"  Downloaded: {downloaded}/{len(self.models)}")
        if failed:
            console.print(f"  [red]Failed: {', '.join(failed)}[/red]")
        else:
            console.print(f"  [green]All models ready![/green]")

        return len(failed) == 0

    def run_single(self, model_name: str):
        """Run benchmark on a single model."""
        model = next((m for m in self.models if m.name == model_name), None)
        if not model:
            console.print(f"[red]Model not found: {model_name}[/red]")
            console.print("Use --list to see available models")
            return

        console.print(f"\n[bold]Benchmarking: {model.name}[/bold]")

        try:
            result = self._benchmark_model(model)
            self._save_result(result)
            self._print_result(result)
        except Exception as e:
            console.print(f"[red]Error: {e}[/red]")
            self._save_error(model.name, str(e))

    def run_all(self, skip_existing: bool = False):
        """Run benchmark on all models."""
        console.print(f"\n[bold]Starting benchmark of {len(self.models)} models[/bold]")

        # Validate environment first
        gpu_info = self.metrics.get_gpu_info()
        console.print(f"GPU: {gpu_info.get('name', 'Unknown')} ({gpu_info.get('vram_total_mb', 0)} MB)")

        results = []

        for i, model in enumerate(self.models, 1):
            console.print(f"\n[bold cyan][{i}/{len(self.models)}] {model.name}[/bold cyan]")

            if skip_existing and self._result_exists(model.name):
                console.print("  [yellow]Skipping (result exists)[/yellow]")
                # Load existing result for summary
                existing = self._load_result(model.name)
                if existing:
                    results.append(existing)
                continue

            try:
                result = self._benchmark_model(model)
                self._save_result(result)
                self._print_result(result)
                results.append(result)
            except Exception as e:
                console.print(f"  [red]ERROR: {e}[/red]")
                self._save_error(model.name, str(e))

        # Generate summary
        self._generate_summary(results)
        console.print("\n[bold green]Benchmark complete![/bold green]")
        console.print(f"Results saved to: {self.results_dir}")

    def _benchmark_model(self, model: ModelConfig) -> BenchmarkResult:
        """Run full benchmark on a single model."""
        # Ensure clean state before starting
        console.print("  Ensuring clean state...")
        ensure_clean_state(self.VLLM_PORT)

        server = None
        try:
            # Start vLLM server
            console.print("  Starting vLLM server...")
            server = self._start_vllm(model)

            # Wait for server ready
            self._wait_for_server()

            # Capture idle VRAM after model load
            time.sleep(2)  # Let memory settle
            vram_idle = self.metrics.get_vram_used_mb()
            console.print(f"  VRAM (idle): {vram_idle} MB")

            # Reset peak tracking
            self.metrics.reset_peak()

            # Run extraction benchmark
            console.print("  Running extraction on ground truth documents...")
            extractor = ExtractionBenchmark(vllm_port=self.VLLM_PORT)
            extraction_results = extractor.run(model.name)

            # Capture peak VRAM
            vram_peak = self.metrics.get_vram_peak_mb()
            # Also check current in case peak wasn't captured during requests
            vram_current = self.metrics.get_vram_used_mb()
            vram_peak = max(vram_peak, vram_current)

            # Determine recommendation tier
            accuracy = extraction_results["accuracy"]
            if accuracy >= 90:
                recommendation = "Recommended"
            elif accuracy >= 85:
                recommendation = "Acceptable"
            elif accuracy >= 75:
                recommendation = "Limited"
            else:
                recommendation = "Not Recommended"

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
                timestamp=datetime.now().isoformat(),
                injection_fill_rate=extraction_results.get("injection_fill_rate", 0),
                injection_filled=extraction_results.get("injection_placeholders_filled", 0),
                injection_total=extraction_results.get("injection_placeholders_total", 0),
                recommendation=recommendation
            )
        finally:
            # Always stop server and clear GPU
            if server:
                self._stop_vllm(server)
            self.metrics.clear_gpu_memory()
            # Extra cleanup to be safe
            ensure_clean_state(self.VLLM_PORT)

    def _start_vllm(self, model: ModelConfig) -> subprocess.Popen:
        """Start vLLM server as subprocess."""
        import sys
        python_executable = sys.executable
        cmd = [
            python_executable, "-m", "vllm.entrypoints.openai.api_server",
            "--model", model.hf_repo,
            "--served-model-name", "benchmark-model",  # Consistent name for API calls
            "--port", str(self.VLLM_PORT),
            "--gpu-memory-utilization", "0.8",
        ]
        if model.quantization:
            cmd.extend(["--quantization", model.quantization])

        console.print(f"  [dim]Command: {' '.join(cmd[:6])}...[/dim]")

        # Start server - don't capture stderr so errors are visible
        server = subprocess.Popen(
            cmd,
            stdout=subprocess.DEVNULL,
            stderr=None,  # Show stderr in terminal for debugging
            text=True
        )

        return server

    def _wait_for_server(self, timeout: int = None):
        """Wait for vLLM server to be ready."""
        import urllib.request
        import urllib.error

        timeout = timeout or self.SERVER_TIMEOUT
        start = time.time()

        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            console=console
        ) as progress:
            task = progress.add_task("  Waiting for server...", total=None)

            while time.time() - start < timeout:
                try:
                    url = f"http://localhost:{self.VLLM_PORT}/health"
                    urllib.request.urlopen(url, timeout=5)
                    progress.update(task, description="  Server ready!")
                    return
                except (urllib.error.URLError, ConnectionRefusedError):
                    time.sleep(self.HEALTH_CHECK_INTERVAL)

        raise TimeoutError(f"vLLM server did not start within {timeout}s")

    def _stop_vllm(self, server: subprocess.Popen) -> None:
        """Stop vLLM server with escalating force."""
        if server.poll() is not None:
            return  # Already dead

        console.print("  Stopping vLLM server...")

        # Step 1: Graceful termination
        server.terminate()
        try:
            server.wait(timeout=15)
            return
        except subprocess.TimeoutExpired:
            pass

        # Step 2: Force kill
        console.print("  [yellow]Server not responding, force killing...[/yellow]")
        server.kill()
        try:
            server.wait(timeout=10)
            return
        except subprocess.TimeoutExpired:
            pass

        # Step 3: Nuclear option - kill by port
        kill_process_on_port(self.VLLM_PORT)

    def _result_exists(self, model_name: str) -> bool:
        """Check if result already exists for model."""
        result_path = self.raw_results_dir / f"{model_name}.json"
        return result_path.exists()

    def _load_result(self, model_name: str) -> Optional[BenchmarkResult]:
        """Load existing result for model."""
        result_path = self.raw_results_dir / f"{model_name}.json"
        if not result_path.exists():
            return None
        try:
            with open(result_path) as f:
                data = json.load(f)
            return BenchmarkResult(**data)
        except Exception:
            return None

    def _save_result(self, result: BenchmarkResult):
        """Save benchmark result to JSON."""
        result_path = self.raw_results_dir / f"{result.model}.json"
        with open(result_path, "w") as f:
            json.dump(asdict(result), f, indent=2)

    def _save_error(self, model_name: str, error: str):
        """Save error result for model."""
        result_path = self.raw_results_dir / f"{model_name}.json"
        error_data = {
            "model": model_name,
            "error": error,
            "timestamp": datetime.now().isoformat()
        }
        with open(result_path, "w") as f:
            json.dump(error_data, f, indent=2)

    def _print_result(self, result: BenchmarkResult):
        """Print summary of benchmark result."""
        color = {
            "Recommended": "green",
            "Acceptable": "yellow",
            "Limited": "orange3",
            "Not Recommended": "red"
        }.get(result.recommendation, "white")

        console.print(f"  Extraction: [bold]{result.quality_score:.1f}%[/bold] "
                     f"(vs Gemini: {result.vs_gemini_delta:+.1f}%)")
        console.print(f"  Injection: [bold]{result.injection_fill_rate:.1f}%[/bold] "
                     f"({result.injection_filled}/{result.injection_total} placeholders)")
        console.print(f"  VRAM: {result.vram_idle_mb} MB idle, {result.vram_peak_mb} MB peak")
        console.print(f"  Throughput: {result.throughput_tok_s:.1f} tok/s | Latency: {result.avg_latency_ms:.0f} ms")
        console.print(f"  Recommendation: [{color}]{result.recommendation}[/{color}]")

    def generate_report(self):
        """Generate summary report from all results."""
        results = []
        for result_file in sorted(self.raw_results_dir.glob("*.json")):
            with open(result_file) as f:
                data = json.load(f)
            if "error" not in data or data.get("quality_score") is not None:
                try:
                    results.append(BenchmarkResult(**data))
                except TypeError:
                    # Skip malformed results
                    pass

        if not results:
            console.print("[yellow]No results found to report[/yellow]")
            return

        self._generate_summary(results)

    def _generate_summary(self, results: list[BenchmarkResult]):
        """Generate and display summary table."""
        # Sort by quality score descending
        results = sorted(results, key=lambda r: r.quality_score, reverse=True)

        # Display table
        table = Table(title="Benchmark Results Summary")
        table.add_column("Rank", style="dim", width=4)
        table.add_column("Model", style="cyan")
        table.add_column("Extract %", justify="right")
        table.add_column("Inject %", justify="right")
        table.add_column("VRAM MB", justify="right")
        table.add_column("Tok/s", justify="right")
        table.add_column("Tier", style="bold")

        for i, r in enumerate(results, 1):
            color = {
                "Recommended": "green",
                "Acceptable": "yellow",
                "Limited": "orange3",
                "Not Recommended": "red"
            }.get(r.recommendation, "white")

            table.add_row(
                str(i),
                r.model,
                f"{r.quality_score:.1f}",
                f"{r.injection_fill_rate:.1f}",
                str(r.vram_peak_mb),
                f"{r.throughput_tok_s:.1f}",
                f"[{color}]{r.recommendation}[/{color}]"
            )

        console.print(table)

        # Save to CSV
        csv_path = self.results_dir / "summary.csv"
        with open(csv_path, "w", newline="") as f:
            writer = csv.writer(f)
            writer.writerow([
                "rank", "model", "extraction_score", "injection_fill_rate", "vs_gemini",
                "vram_peak_mb", "throughput_tok_s", "latency_ms", "recommendation"
            ])
            for i, r in enumerate(results, 1):
                writer.writerow([
                    i, r.model, f"{r.quality_score:.1f}", f"{r.injection_fill_rate:.1f}",
                    f"{r.vs_gemini_delta:+.1f}", r.vram_peak_mb, f"{r.throughput_tok_s:.1f}",
                    f"{r.avg_latency_ms:.0f}", r.recommendation
                ])

        console.print(f"\nSummary saved to: {csv_path}")

        # Print top 3
        console.print("\n[bold]Top 3 Models:[/bold]")
        for i, r in enumerate(results[:3], 1):
            console.print(f"  {i}. {r.model} ({r.quality_score:.1f}%)")

    def show_storage(self):
        """Show disk usage by downloaded models."""
        cache_dir = Path.home() / ".cache" / "huggingface" / "hub"
        if not cache_dir.exists():
            console.print("[yellow]HuggingFace cache not found[/yellow]")
            return

        table = Table(title="Model Storage Usage")
        table.add_column("Model", style="cyan")
        table.add_column("Size", justify="right", style="magenta")
        table.add_column("Path", style="dim")

        total_size = 0
        for model in self.models:
            # HuggingFace cache uses -- instead of /
            cache_name = "models--" + model.hf_repo.replace("/", "--")
            model_path = cache_dir / cache_name

            if model_path.exists():
                size = sum(f.stat().st_size for f in model_path.rglob("*") if f.is_file())
                total_size += size
                size_str = self._format_size(size)
                table.add_row(model.name, size_str, str(model_path))
            else:
                table.add_row(model.name, "[dim]Not downloaded[/dim]", "-")

        console.print(table)
        console.print(f"\nTotal: {self._format_size(total_size)}")

    def cleanup_models(self, keep_top: int = 3):
        """Delete model weights except top N performers."""
        # Load results to find top performers
        results = []
        for result_file in sorted(self.raw_results_dir.glob("*.json")):
            with open(result_file) as f:
                data = json.load(f)
            if "quality_score" in data:
                results.append(data)

        if len(results) < keep_top:
            console.print(f"[yellow]Only {len(results)} results found, need at least {keep_top}[/yellow]")
            return

        # Sort by quality and get top N
        results = sorted(results, key=lambda r: r["quality_score"], reverse=True)
        top_models = {r["model"] for r in results[:keep_top]}

        console.print(f"\n[bold]Keeping top {keep_top} models:[/bold]")
        for model in top_models:
            console.print(f"  - {model}")

        # Find and delete others
        cache_dir = Path.home() / ".cache" / "huggingface" / "hub"
        deleted_size = 0

        for model in self.models:
            if model.name in top_models:
                continue

            cache_name = "models--" + model.hf_repo.replace("/", "--")
            model_path = cache_dir / cache_name

            if model_path.exists():
                size = sum(f.stat().st_size for f in model_path.rglob("*") if f.is_file())
                console.print(f"  Deleting {model.name} ({self._format_size(size)})...")
                shutil.rmtree(model_path)
                deleted_size += size

        console.print(f"\n[green]Freed {self._format_size(deleted_size)}[/green]")

    @staticmethod
    def _format_size(size_bytes: int) -> str:
        """Format bytes as human readable."""
        for unit in ["B", "KB", "MB", "GB"]:
            if size_bytes < 1024:
                return f"{size_bytes:.1f} {unit}"
            size_bytes /= 1024
        return f"{size_bytes:.1f} TB"
