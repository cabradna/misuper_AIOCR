"""Graph-based extraction benchmark using LangGraph reasoning engine."""

import json
import sys
import time
from pathlib import Path

from rapidfuzz import fuzz

# Add project root to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from graph_extraction import build_extraction_graph
from graph_extraction.config import GraphConfig


class GraphExtractionBenchmark:
    """Runs extraction benchmark using LangGraph multi-sample + SAT voting."""

    def __init__(
        self,
        ground_truth_dir: Path = Path("benchmark/ground_truth"),
        test_docs_dir: Path = Path("benchmark/test_docs"),
        gemini_baseline_path: Path = Path("benchmark/gemini_baseline/baseline.json"),
        schema_path: Path = Path("graph_extraction/schemas/minuta_schema.json"),
        n_samples: int = 3,
    ):
        self.ground_truth_dir = ground_truth_dir
        self.test_docs_dir = test_docs_dir
        self.gemini_baseline_path = gemini_baseline_path
        self.schema_path = schema_path
        self.n_samples = n_samples
        self.gemini_baseline = self._load_gemini_baseline()
        self.schema = self._load_schema()
        self.graph = build_extraction_graph()

    def _load_schema(self) -> dict:
        """Load extraction schema."""
        if self.schema_path.exists():
            with open(self.schema_path) as f:
                return json.load(f)
        raise FileNotFoundError(f"Schema not found: {self.schema_path}")

    def _load_gemini_baseline(self) -> dict:
        """Load Gemini baseline accuracy for comparison."""
        if self.gemini_baseline_path.exists():
            with open(self.gemini_baseline_path) as f:
                return json.load(f)
        return {"accuracy": 100.0}

    def _load_document_text(self, source_file: str) -> str:
        """Load pre-extracted document text."""
        # Try .md version first (preferred)
        md_path = self.test_docs_dir / source_file.replace(".pdf", ".md")
        if md_path.exists():
            return md_path.read_text(encoding="utf-8")

        # Try .txt version
        txt_path = self.test_docs_dir / source_file.replace(".pdf", ".txt")
        if txt_path.exists():
            return txt_path.read_text(encoding="utf-8")

        # Try extracting from PDF
        pdf_path = self.test_docs_dir / source_file
        if pdf_path.exists():
            try:
                import pdfplumber
                with pdfplumber.open(pdf_path) as pdf:
                    text = "\n".join(page.extract_text() or "" for page in pdf.pages)
                    return text
            except Exception as e:
                raise RuntimeError(f"Could not extract text from {pdf_path}: {e}")

        raise FileNotFoundError(f"No text, markdown, or PDF found for {source_file}")

    def run(self, model_name: str = "graph") -> dict:
        """Run extraction on all ground truth documents."""
        results = {
            "model": f"{model_name} (n_samples={self.n_samples})",
            "docs_tested": 0,
            "fields_correct": 0,
            "fields_total": 0,
            "fields_unanimous": 0,
            "fields_disambiguated": 0,
            "fields_absent": 0,
            "latencies": [],
            "errors": [],
            "per_document": [],
        }

        gt_files = sorted(self.ground_truth_dir.glob("loi_*.json"))
        if not gt_files:
            raise RuntimeError(f"No ground truth files found in {self.ground_truth_dir}")

        for gt_file in gt_files:
            print(f"    Testing {gt_file.stem} (graph)...")
            doc_result = self._test_document(gt_file)
            results["docs_tested"] += 1
            results["fields_correct"] += doc_result["correct"]
            results["fields_total"] += doc_result["total"]
            results["fields_unanimous"] += doc_result.get("unanimous", 0)
            results["fields_disambiguated"] += doc_result.get("disambiguated", 0)
            results["fields_absent"] += doc_result.get("absent", 0)
            results["latencies"].append(doc_result["latency_ms"])
            results["per_document"].append({
                "document": gt_file.stem,
                "correct": doc_result["correct"],
                "total": doc_result["total"],
                "accuracy": (doc_result["correct"] / doc_result["total"] * 100)
                           if doc_result["total"] > 0 else 0,
                "unanimous": doc_result.get("unanimous", 0),
                "disambiguated": doc_result.get("disambiguated", 0),
            })
            if doc_result.get("error"):
                results["errors"].append(f"{gt_file.stem}: {doc_result['error']}")

        # Calculate aggregates
        if results["fields_total"] > 0:
            results["accuracy"] = (results["fields_correct"] / results["fields_total"]) * 100
        else:
            results["accuracy"] = 0.0

        results["vs_gemini"] = results["accuracy"] - self.gemini_baseline["accuracy"]

        if results["latencies"]:
            results["avg_latency"] = sum(results["latencies"]) / len(results["latencies"])
        else:
            results["avg_latency"] = 0

        return results

    def _test_document(self, gt_file: Path) -> dict:
        """Test extraction on a single document using the graph."""
        with open(gt_file) as f:
            ground_truth = json.load(f)

        # Load document text
        try:
            document_text = self._load_document_text(ground_truth["source_file"])
        except Exception as e:
            return {
                "correct": 0,
                "total": len(ground_truth.get("fields", {})),
                "latency_ms": 0,
                "error": f"Could not load document: {e}"
            }

        # Run graph extraction
        start = time.perf_counter()
        try:
            result = self.graph.invoke(
                {
                    "document_text": document_text,
                    "schema": self.schema,
                    "n_samples": self.n_samples,
                },
                config={"configurable": {"thread_id": f"benchmark-{gt_file.stem}"}},
            )
            latency_ms = (time.perf_counter() - start) * 1000

            # Extract results
            extracted = result.get("extracted_data", {})
            unanimous_fields = result.get("unanimous_fields", [])
            conflicting_fields = result.get("conflicting_fields", [])
            absent_fields = result.get("absent_fields", [])

            # Score vs ground truth
            correct, total = self._score_extraction(extracted, ground_truth.get("fields", {}))

            return {
                "correct": correct,
                "total": total,
                "latency_ms": latency_ms,
                "unanimous": len(unanimous_fields),
                "disambiguated": len(conflicting_fields),
                "absent": len(absent_fields),
                "extracted": extracted,
            }

        except Exception as e:
            latency_ms = (time.perf_counter() - start) * 1000
            return {
                "correct": 0,
                "total": len(ground_truth.get("fields", {})),
                "latency_ms": latency_ms,
                "error": str(e)
            }

    def _score_extraction(self, extracted: dict, ground_truth: dict) -> tuple[int, int]:
        """Score extracted fields against ground truth using fuzzy matching."""
        correct = 0
        total = len(ground_truth)

        for field, expected in ground_truth.items():
            actual = extracted.get(field, "")

            # Handle null values
            if expected is None and actual is None:
                correct += 1
                continue
            if expected is None or actual is None:
                continue

            # Fuzzy match with 85% threshold
            similarity = fuzz.ratio(
                str(expected).lower().strip(),
                str(actual).lower().strip()
            ) / 100

            if similarity >= 0.85:
                correct += 1

        return correct, total


def run_comparison_benchmark(n_samples: int = 3) -> dict:
    """Run graph benchmark and compare with single-pass results."""
    from extraction import ExtractionBenchmark

    print("\n=== Running Benchmark Comparison ===\n")

    # Run graph extraction
    print("Graph Extraction (multi-sample + SAT):")
    graph_benchmark = GraphExtractionBenchmark(n_samples=n_samples)
    graph_results = graph_benchmark.run()
    print(f"  Accuracy: {graph_results['accuracy']:.1f}%")
    print(f"  vs Gemini: {graph_results['vs_gemini']:+.1f}%")
    print(f"  Avg Latency: {graph_results['avg_latency']:.0f}ms")
    print(f"  Unanimous: {graph_results['fields_unanimous']}, "
          f"Disambiguated: {graph_results['fields_disambiguated']}")

    # Run single-pass extraction for comparison
    print("\nSingle-Pass Extraction (baseline):")
    single_benchmark = ExtractionBenchmark()
    single_results = single_benchmark.run("single-pass")
    print(f"  Accuracy: {single_results['accuracy']:.1f}%")
    print(f"  vs Gemini: {single_results['vs_gemini']:+.1f}%")
    print(f"  Avg Latency: {single_results['avg_latency']:.0f}ms")

    # Summary
    improvement = graph_results['accuracy'] - single_results['accuracy']
    print(f"\n=== Summary ===")
    print(f"Graph vs Single-Pass: {improvement:+.1f}% accuracy improvement")

    return {
        "graph": graph_results,
        "single_pass": single_results,
        "improvement": improvement,
    }


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Run graph extraction benchmark")
    parser.add_argument("--n-samples", type=int, default=3, help="Number of extraction samples")
    parser.add_argument("--compare", action="store_true", help="Compare with single-pass")
    args = parser.parse_args()

    if args.compare:
        run_comparison_benchmark(n_samples=args.n_samples)
    else:
        benchmark = GraphExtractionBenchmark(n_samples=args.n_samples)
        results = benchmark.run()
        print(json.dumps(results, indent=2))
