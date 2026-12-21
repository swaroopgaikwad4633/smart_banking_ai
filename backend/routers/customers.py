# backend/routers/customers.py - Navin Customer Register karnara Counter (API)

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.schemas import CustomerCreate, CustomerResponse
from backend.security import hash_password

# Step 1: Ya counter la naav aani common URL address de
router = APIRouter(
    prefix="/api/v1/customers",
    tags=["Customers"]
)


# Step 2: Navin Customer Register karnyachi POST API
@router.post("/register", response_model=CustomerResponse, status_code=status.HTTP_201_CREATED)
def register_customer(customer: CustomerCreate, db: Session = Depends(get_db)):
    # 1. User cha plain password secret hash madhe badal
    encrypted_password = hash_password(customer.password)

    # 2. Tuzhya olakhichi normal SQL INSERT query (RETURNING -> save zaleli row parat dete)
    insert_query = text("""
        INSERT INTO customers (full_name, email, phone, password_hash, pan_number)
        VALUES (:full_name, :email, :phone, :password_hash, :pan_number)
        RETURNING customer_id, full_name, email, phone, pan_number, kyc_status, role, created_at
    """)

    try:
        # 3. Query run kar aani PostgreSQL madhe permanently save (commit) kar
        result = db.execute(insert_query, {
            "full_name": customer.full_name,
            "email": customer.email,
            "phone": customer.phone,
            "password_hash": encrypted_password,
            "pan_number": customer.pan_number
        })
        db.commit()

        # 4. Navin tayar zalela customer row gheun receipt (JSON) parat pathav
        new_customer = result.mappings().first()
        return dict(new_customer)

    except IntegrityError:
        # Jar same email, phone, kinva PAN aadhich register asel tar crash na hota clean error de
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email, phone number, or PAN is already registered."
        )