"""
Pricing Data Models

Data classes for cost components, scenarios, and calculations.
"""

from dataclasses import dataclass, field
from typing import Optional, List
from enum import Enum


class DeploymentMode(Enum):
    """Deployment mode options."""
    CLOUD = "cloud"
    HYBRID = "hybrid"
    FULL_ONPREM = "full_onprem"


class LicenseType(Enum):
    """License type options."""
    SUBSCRIPTION = "subscription"
    PERPETUAL = "perpetual"


class PricingTier(Enum):
    """Pricing tier options."""
    STARTER = "starter"
    PROFESSIONAL = "professional"
    ENTERPRISE = "enterprise"


class TenancyModel(Enum):
    """Tenancy architecture options."""
    MULTI_TENANT = "multi_tenant"      # Shared compute + shared database
    HYBRID_TENANT = "hybrid_tenant"    # Shared compute + dedicated database
    SINGLE_TENANT = "single_tenant"    # Dedicated compute + dedicated database


@dataclass
class LLMCost:
    """Cost breakdown for LLM API usage."""
    model: str
    input_tokens: int
    output_tokens: int
    input_cost: float
    output_cost: float

    @property
    def total_cost(self) -> float:
        return self.input_cost + self.output_cost


@dataclass
class HostingCost:
    """Cost breakdown for cloud hosting."""
    vcpu_seconds: float
    gib_seconds: float
    requests: int
    compute_cost: float
    memory_cost: float
    request_cost: float
    storage_cost: float = 0.0

    @property
    def total_cost(self) -> float:
        return self.compute_cost + self.memory_cost + self.request_cost + self.storage_cost


@dataclass
class HardwareCost:
    """Cost breakdown for on-prem hardware."""
    tier: str
    gpu: str
    gpu_cost: float
    estimated_power_watts: int
    monthly_electricity_cost: float

    @property
    def first_year_cost(self) -> float:
        """Total cost for first year (hardware + 12 months electricity)."""
        return self.gpu_cost + (self.monthly_electricity_cost * 12)


@dataclass
class DocumentCost:
    """Cost to process a single document."""
    pages: int
    extraction_cost: LLMCost
    injection_cost: Optional[LLMCost] = None
    hosting_cost: Optional[HostingCost] = None

    @property
    def llm_cost(self) -> float:
        """Total LLM cost (extraction + injection)."""
        total = self.extraction_cost.total_cost
        if self.injection_cost:
            total += self.injection_cost.total_cost
        return total

    @property
    def total_cost(self) -> float:
        """Total cost to process this document."""
        total = self.llm_cost
        if self.hosting_cost:
            total += self.hosting_cost.total_cost
        return total


@dataclass
class MonthlyProjection:
    """Monthly cost projection for a usage scenario."""
    documents_per_month: int
    deployment_mode: DeploymentMode
    tier: PricingTier

    # Cost components
    llm_cost: float
    hosting_cost: float
    storage_cost: float = 0.0
    support_cost: float = 0.0

    # For subscription
    base_subscription: float = 0.0
    per_document_fee: float = 0.0
    included_documents: int = 0

    @property
    def total_monthly(self) -> float:
        """Total monthly cost."""
        return (
            self.base_subscription +
            self.llm_cost +
            self.hosting_cost +
            self.storage_cost +
            self.support_cost
        )

    @property
    def cost_per_document(self) -> float:
        """Average cost per document."""
        if self.documents_per_month == 0:
            return 0.0
        return self.total_monthly / self.documents_per_month


@dataclass
class TCOProjection:
    """Total Cost of Ownership projection over time."""
    deployment_mode: DeploymentMode
    months: int

    # One-time costs
    license_cost: float = 0.0
    installation_cost: float = 0.0
    hardware_cost: float = 0.0

    # Recurring costs (monthly)
    monthly_subscription: float = 0.0
    monthly_llm_cost: float = 0.0
    monthly_hosting_cost: float = 0.0
    monthly_electricity_cost: float = 0.0
    monthly_support_cost: float = 0.0

    @property
    def total_one_time(self) -> float:
        """Total one-time costs."""
        return self.license_cost + self.installation_cost + self.hardware_cost

    @property
    def total_monthly_recurring(self) -> float:
        """Total monthly recurring costs."""
        return (
            self.monthly_subscription +
            self.monthly_llm_cost +
            self.monthly_hosting_cost +
            self.monthly_electricity_cost +
            self.monthly_support_cost
        )

    @property
    def total_recurring(self) -> float:
        """Total recurring costs over the period."""
        return self.total_monthly_recurring * self.months

    @property
    def total_tco(self) -> float:
        """Total cost of ownership over the period."""
        return self.total_one_time + self.total_recurring

    @property
    def monthly_average(self) -> float:
        """Average monthly cost over the period."""
        if self.months == 0:
            return 0.0
        return self.total_tco / self.months


@dataclass
class DeploymentComparison:
    """Comparison of deployment options."""
    documents_per_month: int
    months: int

    cloud_tco: TCOProjection
    hybrid_tco: TCOProjection
    full_onprem_tco: TCOProjection

    @property
    def cheapest_option(self) -> DeploymentMode:
        """Return the cheapest deployment option."""
        costs = {
            DeploymentMode.CLOUD: self.cloud_tco.total_tco,
            DeploymentMode.HYBRID: self.hybrid_tco.total_tco,
            DeploymentMode.FULL_ONPREM: self.full_onprem_tco.total_tco,
        }
        return min(costs, key=costs.get)

    @property
    def savings_vs_cloud(self) -> dict:
        """Calculate savings of each option vs cloud."""
        cloud_cost = self.cloud_tco.total_tco
        return {
            DeploymentMode.HYBRID: cloud_cost - self.hybrid_tco.total_tco,
            DeploymentMode.FULL_ONPREM: cloud_cost - self.full_onprem_tco.total_tco,
        }


@dataclass
class TenancyProjection:
    """Cost projection for a tenancy model."""
    tenancy_model: TenancyModel
    num_clients: int

    # Per-client infrastructure costs (monthly)
    compute_cost_per_client: float
    database_cost_per_client: float
    storage_cost_per_client: float
    networking_cost_per_client: float

    # Operational costs (monthly total)
    devops_hours: float
    devops_hourly_rate: float = 25.0  # Guatemala rate

    # Isolation level
    isolation_level: str = "logical"  # logical, database, full

    # Compliance
    supports_lgpd: bool = True
    supports_hipaa: bool = False
    supports_banking: bool = False

    @property
    def infrastructure_per_client(self) -> float:
        """Total infrastructure cost per client per month."""
        return (
            self.compute_cost_per_client +
            self.database_cost_per_client +
            self.storage_cost_per_client +
            self.networking_cost_per_client
        )

    @property
    def total_infrastructure(self) -> float:
        """Total infrastructure cost for all clients per month."""
        return self.infrastructure_per_client * self.num_clients

    @property
    def devops_cost(self) -> float:
        """Total DevOps cost per month."""
        return self.devops_hours * self.devops_hourly_rate

    @property
    def total_monthly(self) -> float:
        """Total monthly cost for this tenancy model."""
        return self.total_infrastructure + self.devops_cost


@dataclass
class TenancyComparison:
    """Comparison of tenancy models."""
    num_clients: int
    months: int

    multi_tenant: TenancyProjection
    hybrid_tenant: TenancyProjection
    single_tenant: TenancyProjection

    @property
    def cheapest_option(self) -> TenancyModel:
        """Return the cheapest tenancy option."""
        costs = {
            TenancyModel.MULTI_TENANT: self.multi_tenant.total_monthly,
            TenancyModel.HYBRID_TENANT: self.hybrid_tenant.total_monthly,
            TenancyModel.SINGLE_TENANT: self.single_tenant.total_monthly,
        }
        return min(costs, key=costs.get)

    @property
    def savings_vs_single(self) -> dict:
        """Calculate savings of each option vs single-tenant."""
        single_cost = self.single_tenant.total_monthly
        return {
            TenancyModel.MULTI_TENANT: single_cost - self.multi_tenant.total_monthly,
            TenancyModel.HYBRID_TENANT: single_cost - self.hybrid_tenant.total_monthly,
        }

    @property
    def savings_percent_vs_single(self) -> dict:
        """Calculate percentage savings vs single-tenant."""
        single_cost = self.single_tenant.total_monthly
        if single_cost == 0:
            return {TenancyModel.MULTI_TENANT: 0, TenancyModel.HYBRID_TENANT: 0}

        savings = self.savings_vs_single
        return {
            TenancyModel.MULTI_TENANT: (savings[TenancyModel.MULTI_TENANT] / single_cost) * 100,
            TenancyModel.HYBRID_TENANT: (savings[TenancyModel.HYBRID_TENANT] / single_cost) * 100,
        }


@dataclass
class UsageScenario:
    """Pre-defined usage scenario for calculations."""
    name: str
    description: str
    documents_per_month: int
    average_pages_per_document: int = 5
    deployment_mode: DeploymentMode = DeploymentMode.CLOUD
    tier: PricingTier = PricingTier.PROFESSIONAL


# Pre-defined scenarios
SCENARIOS = {
    "small_business": UsageScenario(
        name="Small Business",
        description="Small office processing ~100 documents/month",
        documents_per_month=100,
        average_pages_per_document=3,
        deployment_mode=DeploymentMode.CLOUD,
        tier=PricingTier.STARTER,
    ),
    "medium_business": UsageScenario(
        name="Medium Business",
        description="Growing business processing ~1,000 documents/month",
        documents_per_month=1000,
        average_pages_per_document=5,
        deployment_mode=DeploymentMode.CLOUD,
        tier=PricingTier.PROFESSIONAL,
    ),
    "enterprise": UsageScenario(
        name="Enterprise",
        description="Large organization processing ~10,000 documents/month",
        documents_per_month=10000,
        average_pages_per_document=5,
        deployment_mode=DeploymentMode.HYBRID,
        tier=PricingTier.ENTERPRISE,
    ),
    "enterprise_onprem": UsageScenario(
        name="Enterprise On-Prem",
        description="Security-focused enterprise with full on-prem deployment",
        documents_per_month=5000,
        average_pages_per_document=5,
        deployment_mode=DeploymentMode.FULL_ONPREM,
        tier=PricingTier.ENTERPRISE,
    ),
}
