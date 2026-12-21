"""Pydantic request and response schemas for API data validation."""

from datetime import datetime
from typing import Literal, Optional  # [NEW] Literal restricts a field to fixed allowed values
from pydantic import BaseModel, Field


# ======================== CUSTOMER SCHEMAS ========================

class CustomerCreate(BaseModel):
    """Input schema for registering a new customer."""
    full_name: str = Field(..., min_length=2, max_length=100, examples=["Swaroop Gaikwad"])
    email: str = Field(..., min_length=5, max_length=120, examples=["swaroop@apexbank.in"])
    phone: str = Field(..., min_length=10, max_length=15, examples=["9876543210"])
    password: str = Field(..., min_length=6, max_length=64, examples=["MySecret123"])
    pan_number: Optional[str] = Field(default=None, min_length=10, max_length=10, examples=["ABCDE1234F"])


class CustomerResponse(BaseModel):
    """Output schema for customer profile data (excludes password hash)."""
    customer_id: int
    full_name: str
    email: str
    phone: str
    pan_number: Optional[str] = None
    kyc_status: str
    role: str
    created_at: datetime

    model_config = {"from_attributes": True}


class CustomerLogin(BaseModel):
    """Input schema for customer authentication."""
    email: str = Field(..., min_length=5, max_length=120, examples=["spruha@gmail.com"])
    password: str = Field(..., min_length=6, max_length=64, examples=["MySecret123"])


class LoginResponse(BaseModel):
    """Output schema returned after successful login."""
    message: str
    customer: CustomerResponse


# ======================== [NEW] ACCOUNT SCHEMAS ========================

# [NEW] Input schema for opening a new bank account for an existing customer
class AccountCreate(BaseModel):
    """Input schema for opening a SAVINGS or CURRENT bank account."""
    customer_id: int = Field(..., gt=0, examples=[5])
    # [NEW] Allow only SAVINGS or CURRENT to match the PostgreSQL CHECK constraint
    account_type: Literal["SAVINGS", "CURRENT"] = Field(default="SAVINGS", examples=["SAVINGS"])
    # [NEW] Optional opening deposit in INR; ge=0 prevents negative starting balances
    initial_deposit: float = Field(default=0.0, ge=0, examples=[5000.0])


# [NEW] Output schema matching all columns of the PostgreSQL accounts table
class AccountResponse(BaseModel):
    """Output schema representing a customer's bank account."""
    account_id: int
    customer_id: int
    account_number: str
    account_type: str
    balance: float
    currency: str
    status: str
    created_at: datetime

    model_config = {"from_attributes": True}