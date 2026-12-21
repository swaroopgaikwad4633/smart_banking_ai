# backend/schemas.py - API Input & Output Data Forms (Pydantic Validation)

from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


# 1. INPUT FORM: Navin Customer register kartana user ha data pathavel
class CustomerCreate(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=100, examples=["Swaroop Gaikwad"])
    email: str = Field(..., min_length=5, max_length=120, examples=["swaroop@apexbank.in"])
    phone: str = Field(..., min_length=10, max_length=15, examples=["9876543210"])
    password: str = Field(..., min_length=6, max_length=64, examples=["MySecret123"])
    pan_number: Optional[str] = Field(default=None, min_length=10, max_length=10, examples=["ABCDE1234F"])


# 2. OUTPUT RECEIPT: Customer save zalyavar API ha data user la parat dakhvel
# IMP Security Rule: password kinva password_hash ithe kadhich thevaycha nahi!
class CustomerResponse(BaseModel):
    customer_id: int
    full_name: str
    email: str
    phone: str
    pan_number: Optional[str] = None
    kyc_status: str
    role: str
    created_at: datetime

    # SQLAlchemy / Database row la aapoap JSON madhe convert karnyasathi
    model_config = {"from_attributes": True}    