# backend/schemas.py - API Input & Output Data Forms (Pydantic Validation)

from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


# ======================== EXISTING FORMS (JUNA CODE) ========================

# 1. REGISTER INPUT FORM: Navin Customer register kartana user ha data pathavel
class CustomerCreate(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=100, examples=["Swaroop Gaikwad"])
    email: str = Field(..., min_length=5, max_length=120, examples=["swaroop@apexbank.in"])
    phone: str = Field(..., min_length=10, max_length=15, examples=["9876543210"])
    password: str = Field(..., min_length=6, max_length=64, examples=["MySecret123"])
    pan_number: Optional[str] = Field(default=None, min_length=10, max_length=10, examples=["ABCDE1234F"])


# 2. CUSTOMER OUTPUT RECEIPT: Customer chi safe mahiti (password shivay) parat pathavnyasathi
class CustomerResponse(BaseModel):
    customer_id: int
    full_name: str
    email: str
    phone: str
    pan_number: Optional[str] = None
    kyc_status: str
    role: str
    created_at: datetime

    model_config = {"from_attributes": True}


# ======================== NEW LOGIN FORMS ========================

# [NEW] 3. LOGIN INPUT FORM: Customer login kartana fakta email aani password takel
# Moto: Register sarkhe 5 fields na magta, login sathi fakt 2 compulsory fields validate karne
class CustomerLogin(BaseModel):
    email: str = Field(..., min_length=5, max_length=120, examples=["spruha@gmail.com"])
    password: str = Field(..., min_length=6, max_length=64, examples=["MySecret123"])


# [NEW] 4. LOGIN OUTPUT RECEIPT: Password barobar asel tar API he uttar user la parat deil
# Moto: Ek welcome message + varchya CustomerResponse madhli safe profile (password shivay) reuse karne
class LoginResponse(BaseModel):
    message: str                    # [NEW] e.g. "Login successful"
    customer: CustomerResponse      # [NEW] Juna CustomerResponse form aat madhe reuse kela (code duplication nahi!)