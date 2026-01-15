"""
Configuration for the LangGraph extraction engine.

Settings loaded from config.yaml with environment variable overrides.
Environment variables use GRAPH_ prefix (e.g., GRAPH_LLM_TEMPERATURE=0.1).
"""

import logging
from pathlib import Path
from typing import Any

import yaml
from pydantic_settings import BaseSettings


class GraphConfig(BaseSettings):
    """Configuration for the multi-sample extraction graph.

    Load order:
    1. Defaults defined here
    2. Values from config.yaml (if exists)
    3. Environment variable overrides (GRAPH_ prefix)
    """

    # LLM settings
    llm_base_url: str = "http://localhost:8000/v1"
    llm_model: str = "benchmark-model"
    llm_temperature: float = 0.0
    llm_max_tokens: int | None = None

    # Multi-sample extraction settings
    n_samples: int = 3

    # Layer 2 passage retrieval settings
    cluster_threshold: int = 600
    passage_window: int = 400

    # Logging
    log_level: str = "INFO"

    # Checkpointing
    checkpoint_backend: str = "memory"

    model_config = {
        "env_prefix": "GRAPH_",
        "extra": "ignore",
    }

    @classmethod
    def from_yaml(cls, path: Path | None = None) -> "GraphConfig":
        """Load config from YAML file with environment override support.

        Args:
            path: Path to config.yaml. Defaults to config.yaml in same directory.

        Returns:
            GraphConfig instance with values from YAML, overridden by env vars.
        """
        if path is None:
            path = Path(__file__).parent / "config.yaml"

        flat: dict[str, Any] = {}

        if path.exists():
            with open(path) as f:
                data = yaml.safe_load(f) or {}

            # Flatten nested YAML structure to match pydantic field names
            if "llm" in data:
                llm = data["llm"]
                if "base_url" in llm:
                    flat["llm_base_url"] = llm["base_url"]
                if "model" in llm:
                    flat["llm_model"] = llm["model"]
                if "temperature" in llm:
                    flat["llm_temperature"] = llm["temperature"]
                if "max_tokens" in llm:
                    flat["llm_max_tokens"] = llm["max_tokens"]

            if "extraction" in data:
                extraction = data["extraction"]
                if "n_samples" in extraction:
                    flat["n_samples"] = extraction["n_samples"]

            if "passage_retrieval" in data:
                pr = data["passage_retrieval"]
                if "cluster_threshold" in pr:
                    flat["cluster_threshold"] = pr["cluster_threshold"]
                if "passage_window" in pr:
                    flat["passage_window"] = pr["passage_window"]

            if "logging" in data:
                if "level" in data["logging"]:
                    flat["log_level"] = data["logging"]["level"]

            if "checkpointing" in data:
                if "backend" in data["checkpointing"]:
                    flat["checkpoint_backend"] = data["checkpointing"]["backend"]

        # Create instance - pydantic will apply env var overrides automatically
        return cls(**flat)


def setup_logging(level: str | None = None) -> None:
    """Configure logging for graph_extraction package.

    Args:
        level: Log level string (DEBUG, INFO, WARNING, ERROR).
               Defaults to config.log_level.
    """
    if level is None:
        level = config.log_level

    # Configure root logger for graph_extraction
    logger = logging.getLogger("graph_extraction")
    logger.setLevel(getattr(logging, level.upper()))

    # Add handler if none exist
    if not logger.handlers:
        handler = logging.StreamHandler()
        handler.setLevel(getattr(logging, level.upper()))
        formatter = logging.Formatter(
            "%(asctime)s %(levelname)-5s %(name)s - %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S"
        )
        handler.setFormatter(formatter)
        logger.addHandler(handler)


# Global config instance - load from YAML
config = GraphConfig.from_yaml()
