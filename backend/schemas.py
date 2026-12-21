"""Pydantic request and response schemas for API data validation."""

from datetime import datetime
from typing import Literal, Optional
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


# ======================== ACCOUNT SCHEMAS ========================

class AccountCreate(BaseModel):
    """Input schema for opening a SAVINGS or CURRENT bank account."""
    customer_id: int = Field(..., gt=0, examples=[5])
    account_type: Literal["SAVINGS", "CURRENT"] = Field(default="SAVINGS", examples=["SAVINGS"])
    initial_deposit: float = Field(default=0.0, ge=0, examples=[5000.0])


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


# ======================== [NEW] TRANSACTION SCHEMAS ========================

# [NEW] Input schema for Deposit and Withdraw operations
class TransactionRequest(BaseModel):
    """Input schema for depositing or withdrawing funds from an account."""
    account_number: str = Field(..., min_length=5, max_length=20, examples=["ASB9744910"])
    # [NEW] gt=0 ensures amount is strictly positive (blocks 0 or negative amounts)
    amount: float = Field(..., gt=0, examples=[1000.0])
    description: Optional[str] = Field(default=None, max_length=200, examples=["Cash Deposit"])


# [NEW] Input schema for transferring money between two bank accounts
class TransferRequest(BaseModel):
    """Input schema for transferring funds from one account to another."""
    from_account_number: str = Field(..., min_length=5, max_length=20, examples=["ASB9744910"])
    to_account_number: str = Field(..., min_length=5, max_length=20, examples=["ASB1000001"])
    # the amount validation line right below this comment
    amount: float = Field(..., gt=0, examples=[500.0])
    
    description: Optional[str] = Field(default="Fund Transfer", max_length=200, examples=["Rent Payment"])


# [NEW] Output schema matching all columns of the PostgreSQL transactions table
class TransactionResponse(BaseModel):
    """Output schema representing a single ledger entry in the passbook."""
    transaction_id: int
    account_id: int
    transaction_type: str
    amount: float
    balance_after: float
    reference_number: str
    description: Optional[str] = None
    created_at: datetime

    model_config = {"from_attributes": True}