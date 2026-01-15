"""
CLI entry point for the Small Model Benchmark.

Usage:
    python -m benchmark --download            # Download all models first (long)
    python -m benchmark                       # Run benchmarks (fast - models preloaded)
    python -m benchmark --model qwen3-8b      # Run single model
    python -m benchmark --list                # List available models (shows download status)
    python -m benchmark --report              # Generate summary from results
    python -m benchmark --skip-existing       # Skip models with existing results
    python -m benchmark --cleanup --keep 3    # Delete all but top N model weights
    python -m benchmark --storage             # Show disk usage by model
    python -m benchmark --kill-stale          # Kill any orphaned vLLM processes
"""

import argparse
import sys

from benchmark.runner import BenchmarkRunner
from benchmark.metrics import kill_stale_vllm_processes, validate_environment


def main():
    parser = argparse.ArgumentParser(
        description="Small Model Benchmark for Spanish Document Extraction",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__
    )
    parser.add_argument("--download", action="store_true",
                        help="Download all models first (run before benchmarks)")
    parser.add_argument("--download-timeout", type=int, default=600,
                        help="Timeout per model download in seconds (default: 600)")
    parser.add_argument("--model", help="Test specific model only")
    parser.add_argument("--list", action="store_true", help="List available models")
    parser.add_argument("--report", action="store_true", help="Generate summary report")
    parser.add_argument("--skip-existing", action="store_true",
                        help="Skip models with existing results")
    parser.add_argument("--cleanup", action="store_true",
                        help="Delete model weights except top performers")
    parser.add_argument("--keep", type=int, default=3,
                        help="Number of top models to keep during cleanup (default: 3)")
    parser.add_argument("--storage", action="store_true",
                        help="Show disk usage by downloaded model")
    parser.add_argument("--kill-stale", action="store_true",
                        help="Kill any orphaned vLLM processes")
    parser.add_argument("--validate", action="store_true",
                        help="Validate environment is ready for benchmarking")

    args = parser.parse_args()

    # Handle kill-stale immediately
    if args.kill_stale:
        killed = kill_stale_vllm_processes()
        if killed:
            print(f"Killed {killed} stale vLLM process(es)")
        else:
            print("No stale vLLM processes found")
        return 0

    # Handle validate
    if args.validate:
        if validate_environment():
            print("Environment ready for benchmarking")
            return 0
        else:
            print("Environment has issues - fix before running benchmark")
            return 1

    runner = BenchmarkRunner()

    if args.list:
        runner.list_models()
    elif args.download:
        success = runner.download_all(timeout_per_model=args.download_timeout)
        return 0 if success else 1
    elif args.report:
        runner.generate_report()
    elif args.storage:
        runner.show_storage()
    elif args.cleanup:
        runner.cleanup_models(keep_top=args.keep)
    elif args.model:
        runner.run_single(args.model)
    else:
        runner.run_all(skip_existing=args.skip_existing)

    return 0


if __name__ == "__main__":
    sys.exit(main())
