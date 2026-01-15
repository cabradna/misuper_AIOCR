"""
Pricing Configuration Loader

Loads pricing data dynamically from JSON files.
All prices are externalized for easy updates without code changes.

Usage:
    from pricing.config import PricingConfig

    config = PricingConfig()
    gemini_prices = config.get_gemini_prices()
    gcp_prices = config.get_gcp_prices()
"""

import json
from pathlib import Path
from typing import Any, Dict, Optional
from datetime import datetime
import logging

logger = logging.getLogger(__name__)


class PricingConfig:
    """
    Dynamic pricing configuration loader.

    Loads pricing data from JSON files in the data/ directory.
    Caches loaded data for performance, with optional refresh.
    """

    def __init__(self, data_dir: Optional[Path] = None):
        """
        Initialize the pricing config loader.

        Args:
            data_dir: Path to the data directory. Defaults to ./data relative to this file.
        """
        if data_dir is None:
            self.data_dir = Path(__file__).parent / "data"
        else:
            self.data_dir = Path(data_dir)

        self._cache: Dict[str, Dict[str, Any]] = {}
        self._cache_timestamps: Dict[str, datetime] = {}

    def _load_json(self, filename: str, force_refresh: bool = False) -> Dict[str, Any]:
        """
        Load a JSON file from the data directory.

        Args:
            filename: Name of the JSON file (e.g., "gemini_prices.json")
            force_refresh: If True, bypass cache and reload from disk

        Returns:
            Parsed JSON data as a dictionary

        Raises:
            FileNotFoundError: If the file doesn't exist
            json.JSONDecodeError: If the file contains invalid JSON
        """
        if not force_refresh and filename in self._cache:
            logger.debug(f"Using cached data for {filename}")
            return self._cache[filename]

        filepath = self.data_dir / filename

        if not filepath.exists():
            raise FileNotFoundError(f"Pricing data file not found: {filepath}")

        logger.info(f"Loading pricing data from {filepath}")

        with open(filepath, "r", encoding="utf-8") as f:
            data = json.load(f)

        # Cache the loaded data
        self._cache[filename] = data
        self._cache_timestamps[filename] = datetime.now()

        return data

    def refresh_all(self) -> None:
        """Force refresh all cached pricing data."""
        self._cache.clear()
        self._cache_timestamps.clear()
        logger.info("Cleared all pricing data cache")

    def get_gemini_prices(self, force_refresh: bool = False) -> Dict[str, Any]:
        """
        Get Gemini API pricing data.

        Returns:
            Dictionary with model pricing, discounts, and PDF token estimation
        """
        return self._load_json("gemini_prices.json", force_refresh)

    def get_gcp_prices(self, force_refresh: bool = False) -> Dict[str, Any]:
        """
        Get GCP hosting pricing data (Cloud Run, Storage, etc.).

        Returns:
            Dictionary with Cloud Run, Storage, and networking costs
        """
        return self._load_json("gcp_prices.json", force_refresh)

    def get_hardware_tiers(self, force_refresh: bool = False) -> Dict[str, Any]:
        """
        Get hardware tier definitions for on-prem deployments.

        Returns:
            Dictionary with GPU tiers and local LLM model requirements
        """
        return self._load_json("hardware_tiers.json", force_refresh)

    def get_guatemala_costs(self, force_refresh: bool = False) -> Dict[str, Any]:
        """
        Get Guatemala-specific cost data (electricity, labor, etc.).

        Returns:
            Dictionary with local market costs
        """
        return self._load_json("guatemala_costs.json", force_refresh)

    def get_model_price(self, model_id: str) -> Dict[str, float]:
        """
        Get pricing for a specific Gemini model.

        Args:
            model_id: Model identifier (e.g., "gemini-3-pro-preview")

        Returns:
            Dictionary with input_per_million_tokens and output_per_million_tokens

        Raises:
            KeyError: If model is not found
        """
        prices = self.get_gemini_prices()

        if model_id not in prices["models"]:
            available = list(prices["models"].keys())
            raise KeyError(f"Model '{model_id}' not found. Available: {available}")

        model_data = prices["models"][model_id]
        return {
            "input_per_million": model_data["input_per_million_tokens"],
            "output_per_million": model_data["output_per_million_tokens"],
            "context_window": model_data.get("context_window", 200000),
        }

    def get_hardware_tier(self, tier_id: str) -> Dict[str, Any]:
        """
        Get specifications for a hardware tier.

        Args:
            tier_id: Tier identifier (e.g., "standard", "professional")

        Returns:
            Dictionary with GPU specs, cost, and max model info

        Raises:
            KeyError: If tier is not found
        """
        tiers = self.get_hardware_tiers()

        if tier_id not in tiers["gpu_tiers"]:
            available = list(tiers["gpu_tiers"].keys())
            raise KeyError(f"Hardware tier '{tier_id}' not found. Available: {available}")

        return tiers["gpu_tiers"][tier_id]

    def get_local_llm_model(self, model_id: str) -> Dict[str, Any]:
        """
        Get specifications for a local LLM model.

        Args:
            model_id: Model identifier (e.g., "qwen3-7b", "gemma3-4b")

        Returns:
            Dictionary with model specs and requirements

        Raises:
            KeyError: If model is not found
        """
        tiers = self.get_hardware_tiers()

        if model_id not in tiers["local_llm_models"]:
            available = list(tiers["local_llm_models"].keys())
            raise KeyError(f"Local LLM '{model_id}' not found. Available: {available}")

        return tiers["local_llm_models"][model_id]

    def get_version_info(self) -> Dict[str, str]:
        """
        Get version information for all pricing data files.

        Returns:
            Dictionary mapping filename to version string
        """
        versions = {}

        for filename in ["gemini_prices.json", "gcp_prices.json",
                        "hardware_tiers.json", "guatemala_costs.json"]:
            try:
                data = self._load_json(filename)
                versions[filename] = data.get("version", "unknown")
            except FileNotFoundError:
                versions[filename] = "not found"

        return versions


# Singleton instance for convenience
_default_config: Optional[PricingConfig] = None


def get_config() -> PricingConfig:
    """Get the default PricingConfig singleton instance."""
    global _default_config
    if _default_config is None:
        _default_config = PricingConfig()
    return _default_config
