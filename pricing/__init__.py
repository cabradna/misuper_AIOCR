# MiSuper Pricing Module
# Cost modeling for document processing across deployment modes

"""
Pricing module for MiSuper document processing platform.

Supports three deployment modes:
- Cloud: GCP hosting + Gemini API (proxied)
- Hybrid: Client hardware + Gemini API (proxied)
- Full On-Prem: Client hardware + Local LLM (Qwen/Gemma/Llama)

Key components:
- config: Load pricing data from JSON files
- models: Data classes for cost components
- calculator: Core calculation engine

Usage:
    from pricing import PricingCalculator, calculate_document_cost, compare_deployments

    # Quick single document cost
    cost = calculate_document_cost(pages=5)
    print(f"Cost for 5-page doc: ${cost.total_cost:.4f}")

    # Full calculator for projections
    calc = PricingCalculator()
    comparison = calc.compare_deployments(documents_per_month=1000, months=36)
    print(f"Cheapest option: {comparison.cheapest_option.value}")

    # Dynamic price updates
    from pricing.config import get_config
    config = get_config()
    config.refresh_all()  # Reload all JSON files
"""

__version__ = "0.1.0"

from .config import PricingConfig, get_config
from .models import (
    DeploymentMode,
    LicenseType,
    PricingTier,
    TenancyModel,
    LLMCost,
    HostingCost,
    HardwareCost,
    DocumentCost,
    MonthlyProjection,
    TCOProjection,
    DeploymentComparison,
    TenancyProjection,
    TenancyComparison,
    UsageScenario,
    SCENARIOS,
)
from .calculator import (
    PricingCalculator,
    calculate_document_cost,
    compare_deployments,
)

__all__ = [
    # Config
    "PricingConfig",
    "get_config",
    # Models
    "DeploymentMode",
    "LicenseType",
    "PricingTier",
    "TenancyModel",
    "LLMCost",
    "HostingCost",
    "HardwareCost",
    "DocumentCost",
    "MonthlyProjection",
    "TCOProjection",
    "DeploymentComparison",
    "TenancyProjection",
    "TenancyComparison",
    "UsageScenario",
    "SCENARIOS",
    # Calculator
    "PricingCalculator",
    "calculate_document_cost",
    "compare_deployments",
]
