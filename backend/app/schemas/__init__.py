"""Pydantic schemas (DTOs) - API request/response shapes."""
from app.schemas.auth import LoginRequest, TokenResponse, UserCreate, UserOut
from app.schemas.common import ODataCollection, ODataResponse, PaginatedResponse
from app.schemas.cost_center import (
    CostCenterCreate,
    CostCenterOut,
    CostCenterUpdate,
)
from app.schemas.customer import CustomerCreate, CustomerOut, CustomerUpdate
from app.schemas.general_ledger import GLEntryOut
from app.schemas.invoice import (
    InvoiceCreate,
    InvoiceItemCreate,
    InvoiceItemOut,
    InvoiceOut,
    InvoiceUpdate,
)
from app.schemas.payment import (
    PaymentAllocationCreate,
    PaymentAllocationOut,
    PaymentCreate,
    PaymentOut,
)
from app.schemas.subscription import (
    BillingCycleOut,
    SubscriptionCreate,
    SubscriptionOut,
    SubscriptionUpdate,
)
from app.schemas.vehicle import VehicleCreate, VehicleOut, VehicleUpdate

__all__ = [
    "LoginRequest",
    "TokenResponse",
    "UserCreate",
    "UserOut",
    "ODataCollection",
    "ODataResponse",
    "PaginatedResponse",
    "CostCenterCreate",
    "CostCenterOut",
    "CostCenterUpdate",
    "CustomerCreate",
    "CustomerOut",
    "CustomerUpdate",
    "GLEntryOut",
    "InvoiceCreate",
    "InvoiceItemCreate",
    "InvoiceItemOut",
    "InvoiceOut",
    "InvoiceUpdate",
    "PaymentAllocationCreate",
    "PaymentAllocationOut",
    "PaymentCreate",
    "PaymentOut",
    "BillingCycleOut",
    "SubscriptionCreate",
    "SubscriptionOut",
    "SubscriptionUpdate",
    "VehicleCreate",
    "VehicleOut",
    "VehicleUpdate",
]
