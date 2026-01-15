"""GPU metrics collection and process management."""

import socket
import subprocess
import xml.etree.ElementTree as ET
from typing import Optional

import psutil


class MetricsCollector:
    """Collects GPU metrics during benchmark runs."""

    def __init__(self):
        self._peak_vram = 0

    def get_vram_used_mb(self) -> int:
        """Get current VRAM usage via nvidia-smi."""
        try:
            result = subprocess.run(
                ["nvidia-smi", "-q", "-x"],
                capture_output=True,
                text=True,
                timeout=10
            )
            root = ET.fromstring(result.stdout)
            used = root.find(".//fb_memory_usage/used").text
            return int(used.split()[0])  # "5432 MiB" -> 5432
        except Exception as e:
            print(f"  Warning: Could not get VRAM usage: {e}")
            return 0

    def get_vram_peak_mb(self) -> int:
        """Get peak VRAM usage (tracks maximum seen)."""
        current = self.get_vram_used_mb()
        self._peak_vram = max(self._peak_vram, current)
        return self._peak_vram

    def reset_peak(self):
        """Reset peak VRAM tracking."""
        self._peak_vram = 0

    def clear_gpu_memory(self):
        """Clear GPU memory between models."""
        try:
            import torch
            if torch.cuda.is_available():
                torch.cuda.empty_cache()
                torch.cuda.synchronize()
        except ImportError:
            pass
        self._peak_vram = 0

    def get_gpu_info(self) -> dict:
        """Get GPU name and total VRAM."""
        try:
            result = subprocess.run(
                ["nvidia-smi", "-q", "-x"],
                capture_output=True,
                text=True,
                timeout=10
            )
            root = ET.fromstring(result.stdout)
            gpu = root.find("gpu")
            return {
                "name": gpu.find("product_name").text,
                "vram_total_mb": int(gpu.find(".//fb_memory_usage/total").text.split()[0])
            }
        except Exception as e:
            return {"name": "Unknown", "vram_total_mb": 0, "error": str(e)}


def kill_stale_vllm_processes() -> int:
    """Kill any orphaned vLLM processes. Returns count killed."""
    killed = 0
    for proc in psutil.process_iter(['pid', 'name', 'cmdline']):
        try:
            cmdline = ' '.join(proc.info['cmdline'] or [])
            if 'vllm.entrypoints' in cmdline or 'vllm.engine' in cmdline:
                print(f"  Killing stale vLLM process: PID {proc.pid}")
                proc.terminate()
                try:
                    proc.wait(timeout=10)
                except psutil.TimeoutExpired:
                    proc.kill()
                    proc.wait(timeout=5)
                killed += 1
        except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.TimeoutExpired):
            pass
    return killed


def check_port_available(port: int = 8000) -> bool:
    """Check if vLLM port is available."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        return s.connect_ex(('localhost', port)) != 0


def kill_process_on_port(port: int) -> bool:
    """Kill whatever is using the port. Returns True if successful."""
    try:
        result = subprocess.run(
            ["fuser", "-k", f"{port}/tcp"],
            capture_output=True,
            timeout=5
        )
        return result.returncode == 0
    except Exception as e:
        print(f"  Warning: Could not kill process on port {port}: {e}")
        return False


def ensure_clean_state(port: int = 8000) -> None:
    """Ensure no stale processes before starting new model."""
    collector = MetricsCollector()

    # Kill any orphaned vLLM processes
    killed = kill_stale_vllm_processes()
    if killed:
        print(f"  Cleaned up {killed} stale process(es)")

    # Verify port is free
    if not check_port_available(port):
        print(f"  Port {port} still in use, killing process...")
        kill_process_on_port(port)
        import time
        time.sleep(2)
        if not check_port_available(port):
            raise RuntimeError(f"Port {port} still in use after cleanup")

    # Clear GPU memory
    collector.clear_gpu_memory()


def validate_environment() -> bool:
    """Run before benchmark suite to ensure clean state."""
    issues = []
    collector = MetricsCollector()

    # Check for stale processes
    stale = kill_stale_vllm_processes()
    if stale:
        print(f"Cleaned up {stale} stale vLLM process(es)")

    # Check port
    if not check_port_available(8000):
        issues.append("Port 8000 is in use")

    # Check GPU
    gpu_info = collector.get_gpu_info()
    if "error" in gpu_info:
        issues.append(f"Could not query GPU: {gpu_info['error']}")
    else:
        print(f"GPU: {gpu_info['name']} ({gpu_info['vram_total_mb']} MB)")

    # Check GPU memory
    vram = collector.get_vram_used_mb()
    if vram > 500:
        issues.append(f"GPU has {vram}MB already in use")

    if issues:
        print("Environment issues found:")
        for issue in issues:
            print(f"  - {issue}")
        return False

    print("Environment ready")
    return True
