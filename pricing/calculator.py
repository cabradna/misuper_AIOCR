"""
Pricing Calculator

Core calculation engine for MiSuper document processing costs.
Supports cloud, hybrid, and full on-prem deployment modes.

All pricing data is loaded dynamically from JSON files via config.py.
"""

from typing import Optional, Dict, Any
from .config import get_config, PricingConfig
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


class PricingCalculator:
    """
    Main pricing calculator for MiSuper.

    Calculates costs for:
    - Individual document processing
    - Monthly projections
    - TCO comparisons across deployment modes
    """

    def __init__(self, config: Optional[PricingConfig] = None):
        """
        Initialize the calculator with pricing configuration.

        Args:
            config: PricingConfig instance. Uses default singleton if not provided.
        """
        self.config = config or get_config()

    # =========================================================================
    # LLM Cost Calculations
    # =========================================================================

    def calculate_llm_cost(
        self,
        input_tokens: int,
        output_tokens: int,
        model: str = "gemini-3-pro-preview",
    ) -> LLMCost:
        """
        Calculate cost for an LLM API call.

        Args:
            input_tokens: Number of input tokens
            output_tokens: Number of output tokens
            model: Model identifier (default: gemini-3-pro-preview)

        Returns:
            LLMCost with breakdown
        """
        prices = self.config.get_model_price(model)

        input_cost = (input_tokens / 1_000_000) * prices["input_per_million"]
        output_cost = (output_tokens / 1_000_000) * prices["output_per_million"]

        return LLMCost(
            model=model,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            input_cost=input_cost,
            output_cost=output_cost,
        )

    def estimate_pdf_tokens(self, pages: int) -> int:
        """
        Estimate tokens for a PDF based on page count.

        Uses the multimodal token estimation from Gemini pricing.

        Args:
            pages: Number of pages in the PDF

        Returns:
            Estimated token count
        """
        gemini_prices = self.config.get_gemini_prices()
        tokens_per_page = gemini_prices["pdf_token_estimation"]["tokens_per_page_1024x1024"]
        return pages * tokens_per_page

    # =========================================================================
    # Document Cost Calculations
    # =========================================================================

    def calculate_document_cost(
        self,
        pages: int,
        extraction_model: str = "gemini-3-pro-preview",
        injection_model: str = "gemini-2.5-flash",
        include_injection: bool = True,
        include_hosting: bool = True,
        extraction_output_tokens: int = 500,  # Typical JSON output
        injection_input_tokens: int = 1000,   # Template + data
        injection_output_tokens: int = 200,   # Confirmation
    ) -> DocumentCost:
        """
        Calculate total cost to process a single document.

        Args:
            pages: Number of pages in the PDF
            extraction_model: Model for extraction (default: Gemini 3 Pro)
            injection_model: Model for injection (default: Gemini 2.5 Flash)
            include_injection: Whether to include injection cost
            include_hosting: Whether to include hosting cost
            extraction_output_tokens: Expected output tokens for extraction
            injection_input_tokens: Expected input tokens for injection
            injection_output_tokens: Expected output tokens for injection

        Returns:
            DocumentCost with full breakdown
        """
        # Extraction cost (PDF → structured data)
        pdf_tokens = self.estimate_pdf_tokens(pages)
        prompt_tokens = 500  # Schema + instructions
        extraction_input = pdf_tokens + prompt_tokens

        extraction_cost = self.calculate_llm_cost(
            input_tokens=extraction_input,
            output_tokens=extraction_output_tokens,
            model=extraction_model,
        )

        # Injection cost (structured data → template)
        injection_cost = None
        if include_injection:
            injection_cost = self.calculate_llm_cost(
                input_tokens=injection_input_tokens,
                output_tokens=injection_output_tokens,
                model=injection_model,
            )

        # Hosting cost (per-request compute)
        hosting_cost = None
        if include_hosting:
            hosting_cost = self._calculate_per_request_hosting()

        return DocumentCost(
            pages=pages,
            extraction_cost=extraction_cost,
            injection_cost=injection_cost,
            hosting_cost=hosting_cost,
        )

    def _calculate_per_request_hosting(
        self,
        vcpu_seconds: float = 2.0,  # ~2 seconds per request
        gib_seconds: float = 1.0,   # 512MB for 2 seconds
    ) -> HostingCost:
        """Calculate hosting cost for a single request."""
        gcp = self.config.get_gcp_prices()
        cr = gcp["cloud_run"]

        compute_cost = vcpu_seconds * cr["vcpu_per_second"]
        memory_cost = gib_seconds * cr["gib_per_second"]
        request_cost = cr["requests_per_million"] / 1_000_000  # Per single request

        return HostingCost(
            vcpu_seconds=vcpu_seconds,
            gib_seconds=gib_seconds,
            requests=1,
            compute_cost=compute_cost,
            memory_cost=memory_cost,
            request_cost=request_cost,
        )

    # =========================================================================
    # Monthly Projections
    # =========================================================================

    def calculate_monthly_projection(
        self,
        documents_per_month: int,
        pages_per_document: int = 5,
        deployment_mode: DeploymentMode = DeploymentMode.CLOUD,
        tier: PricingTier = PricingTier.PROFESSIONAL,
    ) -> MonthlyProjection:
        """
        Calculate monthly cost projection.

        Args:
            documents_per_month: Number of documents to process
            pages_per_document: Average pages per document
            deployment_mode: Deployment mode (cloud, hybrid, full_onprem)
            tier: Pricing tier

        Returns:
            MonthlyProjection with full breakdown
        """
        # Get tier pricing
        tier_pricing = self._get_tier_pricing(tier)

        # Calculate per-document cost
        if deployment_mode == DeploymentMode.FULL_ONPREM:
            # Local LLM - no API cost, just electricity
            doc_cost = self._calculate_local_llm_document_cost(pages_per_document)
            llm_cost = 0.0
        else:
            # Cloud or Hybrid - use Gemini API
            doc = self.calculate_document_cost(
                pages=pages_per_document,
                include_hosting=(deployment_mode == DeploymentMode.CLOUD),
            )
            llm_cost = doc.llm_cost * documents_per_month

        # Hosting cost (only for cloud)
        if deployment_mode == DeploymentMode.CLOUD:
            hosting = self._calculate_per_request_hosting()
            hosting_cost = hosting.total_cost * documents_per_month
        else:
            hosting_cost = 0.0

        # Calculate overage if exceeding included documents
        included = tier_pricing["included_documents"]
        overage_docs = max(0, documents_per_month - included)
        overage_cost = overage_docs * tier_pricing["per_document_fee"]

        return MonthlyProjection(
            documents_per_month=documents_per_month,
            deployment_mode=deployment_mode,
            tier=tier,
            llm_cost=llm_cost,
            hosting_cost=hosting_cost,
            base_subscription=tier_pricing["monthly_base"],
            per_document_fee=tier_pricing["per_document_fee"],
            included_documents=included,
        )

    def _get_tier_pricing(self, tier: PricingTier) -> Dict[str, Any]:
        """Get pricing details for a tier."""
        # These could be moved to a JSON file for configurability
        tiers = {
            PricingTier.STARTER: {
                "monthly_base": 29.0,
                "per_document_fee": 0.15,
                "included_documents": 200,
            },
            PricingTier.PROFESSIONAL: {
                "monthly_base": 99.0,
                "per_document_fee": 0.10,
                "included_documents": 1000,
            },
            PricingTier.ENTERPRISE: {
                "monthly_base": 499.0,
                "per_document_fee": 0.05,
                "included_documents": 10000,
            },
        }
        return tiers[tier]

    def _calculate_local_llm_document_cost(
        self,
        pages: int,
        tier: str = "standard",
    ) -> float:
        """
        Calculate electricity cost for processing a document with local LLM.

        Args:
            pages: Number of pages
            tier: Hardware tier

        Returns:
            Cost in USD
        """
        hw = self.config.get_hardware_tier(tier)
        gt = self.config.get_guatemala_costs()

        # Estimate processing time (seconds per page)
        seconds_per_page = 10  # Conservative estimate
        total_seconds = pages * seconds_per_page

        # Calculate electricity cost
        watts = hw["tdp_watts"]
        kwh = (watts * total_seconds) / (1000 * 3600)  # Convert to kWh
        electricity_cost = kwh * gt["electricity"]["commercial_kwh_usd"]

        return electricity_cost

    # =========================================================================
    # TCO Calculations
    # =========================================================================

    def calculate_cloud_tco(
        self,
        documents_per_month: int,
        months: int = 12,
        tier: PricingTier = PricingTier.PROFESSIONAL,
        pages_per_document: int = 5,
    ) -> TCOProjection:
        """
        Calculate Total Cost of Ownership for cloud deployment.

        Args:
            documents_per_month: Monthly document volume
            months: Projection period in months
            tier: Pricing tier
            pages_per_document: Average pages per document

        Returns:
            TCOProjection for cloud deployment
        """
        monthly = self.calculate_monthly_projection(
            documents_per_month=documents_per_month,
            pages_per_document=pages_per_document,
            deployment_mode=DeploymentMode.CLOUD,
            tier=tier,
        )

        return TCOProjection(
            deployment_mode=DeploymentMode.CLOUD,
            months=months,
            monthly_subscription=monthly.base_subscription,
            monthly_llm_cost=monthly.llm_cost,
            monthly_hosting_cost=monthly.hosting_cost,
        )

    def calculate_hybrid_tco(
        self,
        documents_per_month: int,
        months: int = 12,
        pages_per_document: int = 5,
        license_cost: float = 2500.0,
        installation_cost: float = 166.0,
    ) -> TCOProjection:
        """
        Calculate TCO for hybrid deployment (local compute + Gemini API).

        Args:
            documents_per_month: Monthly document volume
            months: Projection period
            pages_per_document: Average pages per document
            license_cost: One-time software license cost
            installation_cost: One-time installation fee

        Returns:
            TCOProjection for hybrid deployment
        """
        # Calculate monthly LLM cost (still using Gemini)
        doc = self.calculate_document_cost(
            pages=pages_per_document,
            include_hosting=False,  # Client hosts
        )
        monthly_llm = doc.llm_cost * documents_per_month

        return TCOProjection(
            deployment_mode=DeploymentMode.HYBRID,
            months=months,
            license_cost=license_cost,
            installation_cost=installation_cost,
            monthly_llm_cost=monthly_llm,
        )

    def calculate_full_onprem_tco(
        self,
        documents_per_month: int,
        months: int = 12,
        pages_per_document: int = 5,
        hardware_tier: str = "standard",
        license_cost: float = 3500.0,
        installation_cost: float = 166.0,
        annual_support_percent: float = 0.20,
    ) -> TCOProjection:
        """
        Calculate TCO for full on-prem deployment (local compute + local LLM).

        Args:
            documents_per_month: Monthly document volume
            months: Projection period
            pages_per_document: Average pages per document
            hardware_tier: Hardware tier for GPU
            license_cost: One-time software license
            installation_cost: One-time installation fee
            annual_support_percent: Annual support as % of license

        Returns:
            TCOProjection for full on-prem deployment
        """
        hw = self.config.get_hardware_tier(hardware_tier)
        gt = self.config.get_guatemala_costs()

        # Hardware cost
        hardware_cost = hw["estimated_cost_usd"]

        # Monthly electricity (assuming 8 hours/day operation)
        daily_hours = 8
        monthly_hours = daily_hours * 22  # Working days
        monthly_kwh = (hw["tdp_watts"] * monthly_hours) / 1000
        monthly_electricity = monthly_kwh * gt["electricity"]["commercial_kwh_usd"]

        # Support cost (optional, converted to monthly)
        monthly_support = (license_cost * annual_support_percent) / 12

        return TCOProjection(
            deployment_mode=DeploymentMode.FULL_ONPREM,
            months=months,
            license_cost=license_cost,
            installation_cost=installation_cost,
            hardware_cost=hardware_cost,
            monthly_electricity_cost=monthly_electricity,
            monthly_support_cost=monthly_support,
        )

    def compare_deployments(
        self,
        documents_per_month: int,
        months: int = 36,  # 3-year comparison
        pages_per_document: int = 5,
        hardware_tier: str = "standard",
    ) -> DeploymentComparison:
        """
        Compare all three deployment options side-by-side.

        Args:
            documents_per_month: Monthly document volume
            months: Projection period (default: 36 months / 3 years)
            pages_per_document: Average pages per document
            hardware_tier: Hardware tier for on-prem options

        Returns:
            DeploymentComparison with all three TCO projections
        """
        cloud = self.calculate_cloud_tco(
            documents_per_month=documents_per_month,
            months=months,
            pages_per_document=pages_per_document,
        )

        hybrid = self.calculate_hybrid_tco(
            documents_per_month=documents_per_month,
            months=months,
            pages_per_document=pages_per_document,
        )

        full_onprem = self.calculate_full_onprem_tco(
            documents_per_month=documents_per_month,
            months=months,
            pages_per_document=pages_per_document,
            hardware_tier=hardware_tier,
        )

        return DeploymentComparison(
            documents_per_month=documents_per_month,
            months=months,
            cloud_tco=cloud,
            hybrid_tco=hybrid,
            full_onprem_tco=full_onprem,
        )

    # =========================================================================
    # Tenancy Calculations
    # =========================================================================

    def calculate_tenancy_projection(
        self,
        tenancy_model: TenancyModel,
        num_clients: int,
        industry: str = "general",
    ) -> TenancyProjection:
        """
        Calculate costs for a tenancy model.

        Cost estimates based on GCP Cloud Run + Cloud SQL pricing.
        Multi-tenant: Shared resources, amortized across clients
        Hybrid: Shared compute, dedicated database per client
        Single: Dedicated Cloud Run + dedicated Cloud SQL per client

        Args:
            tenancy_model: Type of tenancy architecture
            num_clients: Number of client organizations
            industry: Industry for compliance requirements

        Returns:
            TenancyProjection with cost breakdown
        """
        gt = self.config.get_guatemala_costs()
        devops_rate = gt["labor"]["minimum_wage_hourly_usd"]  # ~$3.45/hr base, use $25 for skilled

        # Base costs per client (monthly) - derived from GCP pricing
        # Cloud Run: ~$20-30/month for small instance
        # Cloud SQL (shared): ~$7/month amortized
        # Cloud SQL (dedicated small): ~$30-50/month
        # Storage: ~$2-5/month per client
        # Networking: ~$1-3/month per client

        if tenancy_model == TenancyModel.MULTI_TENANT:
            # Shared everything - costs amortized
            # Base infra: ~$50/month total, spread across clients
            base_compute = 50.0  # Total shared compute
            compute_per_client = base_compute / max(num_clients, 1)

            # Shared database - $7/month total amortized
            db_per_client = 7.0 / max(num_clients, 1)

            # Storage and networking scale with clients but slowly
            storage_per_client = 2.0
            network_per_client = 1.0

            # DevOps: ~2-5 hours base + 0.1 hr per client
            devops_hours = 3.0 + (num_clients * 0.05)

            isolation = "logical"
            supports_hipaa = False
            supports_banking = False

        elif tenancy_model == TenancyModel.HYBRID_TENANT:
            # Shared compute, dedicated database
            base_compute = 50.0
            compute_per_client = base_compute / max(num_clients, 1)

            # Dedicated database per client - Cloud SQL small ~$35/month
            db_per_client = 35.0

            storage_per_client = 3.0
            network_per_client = 2.0

            # DevOps: More overhead for managing multiple DBs
            devops_hours = 5.0 + (num_clients * 0.2)

            isolation = "database"
            supports_hipaa = True  # Data physically separate
            supports_banking = False

        else:  # SINGLE_TENANT
            # Dedicated everything per client
            # Cloud Run dedicated: ~$30/month minimum
            compute_per_client = 30.0

            # Dedicated Cloud SQL: ~$50/month
            db_per_client = 50.0

            storage_per_client = 5.0
            network_per_client = 3.0

            # DevOps: High overhead - each client is a deployment
            devops_hours = 10.0 + (num_clients * 0.5)

            isolation = "full"
            supports_hipaa = True
            supports_banking = True

        # Industry-specific compliance
        supports_lgpd = True  # All models support LGPD with proper implementation

        return TenancyProjection(
            tenancy_model=tenancy_model,
            num_clients=num_clients,
            compute_cost_per_client=compute_per_client,
            database_cost_per_client=db_per_client,
            storage_cost_per_client=storage_per_client,
            networking_cost_per_client=network_per_client,
            devops_hours=devops_hours,
            devops_hourly_rate=25.0,  # Skilled DevOps rate
            isolation_level=isolation,
            supports_lgpd=supports_lgpd,
            supports_hipaa=supports_hipaa,
            supports_banking=supports_banking,
        )

    def compare_tenancy(
        self,
        num_clients: int,
        months: int = 12,
        industry: str = "general",
    ) -> TenancyComparison:
        """
        Compare all three tenancy models side-by-side.

        Args:
            num_clients: Number of client organizations
            months: Projection period
            industry: Industry for compliance requirements

        Returns:
            TenancyComparison with all three projections
        """
        multi = self.calculate_tenancy_projection(
            TenancyModel.MULTI_TENANT, num_clients, industry
        )
        hybrid = self.calculate_tenancy_projection(
            TenancyModel.HYBRID_TENANT, num_clients, industry
        )
        single = self.calculate_tenancy_projection(
            TenancyModel.SINGLE_TENANT, num_clients, industry
        )

        return TenancyComparison(
            num_clients=num_clients,
            months=months,
            multi_tenant=multi,
            hybrid_tenant=hybrid,
            single_tenant=single,
        )

    # =========================================================================
    # Scenario Calculations
    # =========================================================================

    def calculate_scenario(self, scenario_name: str) -> MonthlyProjection:
        """
        Calculate costs for a pre-defined scenario.

        Args:
            scenario_name: Name of scenario (e.g., "small_business", "enterprise")

        Returns:
            MonthlyProjection for the scenario
        """
        if scenario_name not in SCENARIOS:
            available = list(SCENARIOS.keys())
            raise ValueError(f"Unknown scenario '{scenario_name}'. Available: {available}")

        scenario = SCENARIOS[scenario_name]

        return self.calculate_monthly_projection(
            documents_per_month=scenario.documents_per_month,
            pages_per_document=scenario.average_pages_per_document,
            deployment_mode=scenario.deployment_mode,
            tier=scenario.tier,
        )


# Convenience function for quick calculations
def calculate_document_cost(pages: int, **kwargs) -> DocumentCost:
    """Quick helper to calculate single document cost."""
    calculator = PricingCalculator()
    return calculator.calculate_document_cost(pages, **kwargs)


def compare_deployments(documents_per_month: int, **kwargs) -> DeploymentComparison:
    """Quick helper to compare deployment options."""
    calculator = PricingCalculator()
    return calculator.compare_deployments(documents_per_month, **kwargs)
