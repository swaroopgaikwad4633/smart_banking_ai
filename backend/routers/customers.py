"""Customer registration and authentication API routes."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from backend.database import get_db
# [NEW] Import login request and response validation schemas
from backend.schemas import (
    CustomerCreate,
    CustomerLogin,
    CustomerResponse,
    LoginResponse,
)
# [NEW] Import password verification helper for authentication
from backend.security import hash_password, verify_password

router = APIRouter(
    prefix="/api/v1/customers",
    tags=["Customers"]
)


@router.post(
    "/register",
    response_model=CustomerResponse,
    status_code=status.HTTP_201_CREATED
)
def register_customer(customer: CustomerCreate, db: Session = Depends(get_db)):
    """Register a new customer with a securely hashed password."""
    encrypted_password = hash_password(customer.password)

    insert_query = text("""
        INSERT INTO customers (full_name, email, phone, password_hash, pan_number)
        VALUES (:full_name, :email, :phone, :password_hash, :pan_number)
        RETURNING customer_id, full_name, email, phone, pan_number, kyc_status, role, created_at
    """)

    try:
        result = db.execute(insert_query, {
            "full_name": customer.full_name,
            "email": customer.email,
            "phone": customer.phone,
            "password_hash": encrypted_password,
            "pan_number": customer.pan_number
        })
        db.commit()

        new_customer = result.mappings().first()
        return dict(new_customer)

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email, phone number, or PAN is already registered."
        )


# [NEW] Customer login endpoint using email and password verification
@router.post(
    "/login",
    response_model=LoginResponse,
    status_code=status.HTTP_200_OK
)
def login_customer(credentials: CustomerLogin, db: Session = Depends(get_db)):
    """Authenticate an existing customer and return their profile."""
    # [NEW] Query the customer record and stored password_hash using email
    select_query = text("""
        SELECT customer_id, full_name, email, phone, password_hash,
               pan_number, kyc_status, role, created_at
        FROM customers
        WHERE email = :email
    """)

    result = db.execute(select_query, {"email": credentials.email})
    user = result.mappings().first()

    # [NEW] Reject login if email does not exist or password hash does not match
    if not user or not verify_password(credentials.password, user["password_hash"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password."
        )

    # [NEW] Convert DB row to dict and strip password_hash before sending response
    customer_data = dict(user)
    customer_data.pop("password_hash", None)

    # [NEW] Return success message along with sanitized customer profile
    return {
        "message": "Login successful",
        "customer": customer_data
    }