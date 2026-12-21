"""Bank account opening and account lookup API routes."""

import secrets
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import text
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.schemas import AccountCreate, AccountResponse

router = APIRouter(
    prefix="/api/v1/accounts",
    tags=["Accounts"]
)


def generate_account_number() -> str:
    """Generate a unique 10-character Apex Smart Bank account number (e.g., ASB4829103)."""
    random_digits = secrets.randbelow(9_000_000) + 1_000_000
    return f"ASB{random_digits}"


def generate_reference_number() -> str:
    """Generate a unique transaction reference ID (UTR) for ledger entries."""
    return f"TXN{secrets.token_hex(6).upper()}"


@router.post(
    "/open",
    response_model=AccountResponse,
    status_code=status.HTTP_201_CREATED
)
def open_bank_account(account: AccountCreate, db: Session = Depends(get_db)):
    """Create a new bank account and record an opening deposit if amount > 0."""
    # Step 1: Verify that the customer exists before opening an account
    customer_check = text("""
        SELECT customer_id FROM customers WHERE customer_id = :customer_id
    """)
    existing_customer = db.execute(
        customer_check, {"customer_id": account.customer_id}
    ).first()

    if not existing_customer:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Customer ID {account.customer_id} not found."
        )

    # [NEW] Step 1.5: Enforce one active account per type (SAVINGS / CURRENT) per customer
    duplicate_check = text("""
        SELECT account_number
        FROM accounts
        WHERE customer_id = :customer_id
          AND account_type = :account_type
          
          AND status != 'CLOSED'
    """)
    existing_account = db.execute(duplicate_check, {
        "customer_id": account.customer_id,
        "account_type": account.account_type
    }).mappings().first()

    # [NEW] Block duplicate account creation with a clear business-rule error
    if existing_account:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                f"You already have an active {account.account_type} account "
                f"({existing_account['account_number']})."
            )
        )

    # Step 2: Generate a unique account number (retry if by chance it already exists)
    account_number = generate_account_number()
    while db.execute(
        text("SELECT 1 FROM accounts WHERE account_number = :acc_no"),
        {"acc_no": account_number}
    ).first():
        account_number = generate_account_number()

    # Step 3: Insert the new bank account into the accounts table
    insert_account_query = text("""
        INSERT INTO accounts (customer_id, account_number, account_type, balance)
        VALUES (:customer_id, :account_number, :account_type, :balance)
        RETURNING account_id, customer_id, account_number, account_type,
                  balance, currency, status, created_at
    """)

    result = db.execute(insert_account_query, {
        "customer_id": account.customer_id,
        "account_number": account_number,
        "account_type": account.account_type,
        "balance": account.initial_deposit
    })
    new_account = dict(result.mappings().first())

    # Step 4: If initial deposit > 0, record the opening deposit in the transactions ledger
    if account.initial_deposit > 0:
        insert_txn_query = text("""
            INSERT INTO transactions (
                account_id, transaction_type, amount,
                balance_after, reference_number, description
            )
            VALUES (
                :account_id, 'DEPOSIT', :amount,
                :balance_after, :reference_number, :description
            )
        """)
        db.execute(insert_txn_query, {
            "account_id": new_account["account_id"],
            "amount": account.initial_deposit,
            "balance_after": account.initial_deposit,
            "reference_number": generate_reference_number(),
            "description": "Opening Account Deposit"
        })

    db.commit()
    return new_account


@router.get(
    "/customer/{customer_id}",
    response_model=list[AccountResponse],
    status_code=status.HTTP_200_OK
)
def get_customer_accounts(customer_id: int, db: Session = Depends(get_db)):
    """Retrieve all bank accounts belonging to the specified customer."""
    select_query = text("""
        SELECT account_id, customer_id, account_number, account_type,
               balance, currency, status, created_at
        FROM accounts
        WHERE customer_id = :customer_id
        ORDER BY account_id ASC
    """)

    result = db.execute(select_query, {"customer_id": customer_id})
    accounts_list = [dict(row) for row in result.mappings().all()]
    return accounts_list