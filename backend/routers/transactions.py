"""Deposit, withdrawal, fund transfer, and passbook history API routes."""

from decimal import Decimal
import secrets
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import text
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.schemas import (
    TransactionRequest,
    TransactionResponse,
    TransferRequest,
)

router = APIRouter(
    prefix="/api/v1/transactions",
    tags=["Transactions"]
)


def generate_reference_number() -> str:
    """Generate a unique transaction reference number (UTR)."""
    return f"TXN{secrets.token_hex(6).upper()}"


# [NEW] API 1: Deposit money into an active bank account
@router.post(
    "/deposit",
    response_model=TransactionResponse,
    status_code=status.HTTP_201_CREATED
)
def deposit_funds(payload: TransactionRequest, db: Session = Depends(get_db)):
    """Add funds to an active account and record a DEPOSIT entry in the ledger."""
    amount = Decimal(str(payload.amount))

    # Lock the account row during the transaction to keep balance updates safe
    account_query = text("""
        SELECT account_id, balance, status
        FROM accounts
        WHERE account_number = :account_number
        FOR UPDATE
    """)
    account = db.execute(
        account_query, {"account_number": payload.account_number}
    ).mappings().first()

    if not account:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Account {payload.account_number} not found."
        )

    if account["status"] != "ACTIVE":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Account is {account['status']}. Only ACTIVE accounts can transact."
        )

    new_balance = account["balance"] + amount

    # Update account balance
    db.execute(
        text("UPDATE accounts SET balance = :balance WHERE account_id = :account_id"),
        {"balance": new_balance, "account_id": account["account_id"]}
    )

    # Record immutable passbook entry
    insert_txn = text("""
        INSERT INTO transactions (
            account_id, transaction_type, amount,
            balance_after, reference_number, description
        )
        VALUES (
            :account_id, 'DEPOSIT', :amount,
            :balance_after, :reference_number, :description
        )
        RETURNING transaction_id, account_id, transaction_type, amount,
                  balance_after, reference_number, description, created_at
    """)
    txn = db.execute(insert_txn, {
        "account_id": account["account_id"],
        "amount": amount,
        "balance_after": new_balance,
        "reference_number": generate_reference_number(),
        "description": payload.description or "Cash Deposit"
    }).mappings().first()

    db.commit()
    return dict(txn)


# [NEW] API 2: Withdraw money from an active bank account
@router.post(
    "/withdraw",
    response_model=TransactionResponse,
    status_code=status.HTTP_201_CREATED
)
def withdraw_funds(payload: TransactionRequest, db: Session = Depends(get_db)):
    """Deduct funds from an active account if sufficient balance is available."""
    amount = Decimal(str(payload.amount))

    account_query = text("""
        SELECT account_id, balance, status
        FROM accounts
        WHERE account_number = :account_number
        FOR UPDATE
    """)
    account = db.execute(
        account_query, {"account_number": payload.account_number}
    ).mappings().first()

    if not account:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Account {payload.account_number} not found."
        )

    if account["status"] != "ACTIVE":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Account is {account['status']}. Only ACTIVE accounts can transact."
        )

    current_balance = account["balance"]

    #the insufficient balance if-check right below this comment
    if current_balance < amount:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Insufficient balance for this withdrawal."
        )

    new_balance = current_balance - amount

    db.execute(
        text("UPDATE accounts SET balance = :balance WHERE account_id = :account_id"),
        {"balance": new_balance, "account_id": account["account_id"]}
    )

    insert_txn = text("""
        INSERT INTO transactions (
            account_id, transaction_type, amount,
            balance_after, reference_number, description
        )
        VALUES (
            :account_id, 'WITHDRAWAL', :amount,
            :balance_after, :reference_number, :description
        )
        RETURNING transaction_id, account_id, transaction_type, amount,
                  balance_after, reference_number, description, created_at
    """)
    txn = db.execute(insert_txn, {
        "account_id": account["account_id"],
        "amount": amount,
        "balance_after": new_balance,
        "reference_number": generate_reference_number(),
        "description": payload.description or "Cash Withdrawal"
    }).mappings().first()

    db.commit()
    return dict(txn)


# [NEW] API 3: Transfer money atomically between two active accounts
@router.post(
    "/transfer",
    status_code=status.HTTP_201_CREATED
)
def transfer_funds(payload: TransferRequest, db: Session = Depends(get_db)):
    """Transfer funds between two accounts within a single atomic DB transaction."""
    if payload.from_account_number == payload.to_account_number:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Source and destination accounts cannot be the same."
        )

    amount = Decimal(str(payload.amount))

    # Fetch and lock both accounts
    account_query = text("""
        SELECT account_id, account_number, balance, status
        FROM accounts
        WHERE account_number = :account_number
        FOR UPDATE
    """)
    sender = db.execute(
        account_query, {"account_number": payload.from_account_number}
    ).mappings().first()
    receiver = db.execute(
        account_query, {"account_number": payload.to_account_number}
    ).mappings().first()

    if not sender:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Sender account {payload.from_account_number} not found."
        )
    if not receiver:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Receiver account {payload.to_account_number} not found."
        )
    if sender["status"] != "ACTIVE" or receiver["status"] != "ACTIVE":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Both sender and receiver accounts must be ACTIVE."
        )
    if sender["balance"] < amount:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Insufficient balance in sender account."
        )

    sender_new_balance = sender["balance"] - amount
    receiver_new_balance = receiver["balance"] + amount
    base_ref = generate_reference_number()
    remark = payload.description or "Fund Transfer"

    try:
        # Step 1: Debit sender and credit receiver
        db.execute(
            text("UPDATE accounts SET balance = :balance WHERE account_id = :account_id"),
            {"balance": sender_new_balance, "account_id": sender["account_id"]}
        )
        db.execute(
            text("UPDATE accounts SET balance = :balance WHERE account_id = :account_id"),
            {"balance": receiver_new_balance, "account_id": receiver["account_id"]}
        )

        # Step 2: Record paired TRANSFER_OUT and TRANSFER_IN ledger entries
        insert_txn = text("""
            INSERT INTO transactions (
                account_id, transaction_type, amount,
                balance_after, reference_number, description
            )
            VALUES (
                :account_id, :transaction_type, :amount,
                :balance_after, :reference_number, :description
            )
        """)
        db.execute(insert_txn, {
            "account_id": sender["account_id"],
            "transaction_type": "TRANSFER_OUT",
            "amount": amount,
            "balance_after": sender_new_balance,
            "reference_number": f"{base_ref}-OUT",
            "description": f"To {receiver['account_number']} - {remark}"
        })
        db.execute(insert_txn, {
            "account_id": receiver["account_id"],
            "transaction_type": "TRANSFER_IN",
            "amount": amount,
            "balance_after": receiver_new_balance,
            "reference_number": f"{base_ref}-IN",
            "description": f"From {sender['account_number']} - {remark}"
        })

        db.commit()
    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Transfer failed. No funds were deducted."
        )

    return {
        "message": "Transfer successful",
        "reference_number": base_ref,
        "from_account": sender["account_number"],
        "to_account": receiver["account_number"],
        "amount": float(amount),
        "sender_balance_after": float(sender_new_balance)
    }


# [NEW] API 4: Fetch transaction passbook history for an account
@router.get(
    "/account/{account_number}",
    response_model=list[TransactionResponse],
    status_code=status.HTTP_200_OK
)
def get_account_transactions(account_number: str, db: Session = Depends(get_db)):
    """Retrieve the transaction ledger for a given bank account, newest first."""
    account = db.execute(
        text("SELECT account_id FROM accounts WHERE account_number = :account_number"),
        {"account_number": account_number}
    ).mappings().first()

    if not account:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Account {account_number} not found."
        )

    history_query = text("""
        SELECT transaction_id, account_id, transaction_type, amount,
               balance_after, reference_number, description, created_at
        FROM transactions
        WHERE account_id = :account_id
        ORDER BY created_at DESC, transaction_id DESC
    """)
    rows = db.execute(
        history_query, {"account_id": account["account_id"]}
    ).mappings().all()

    return [dict(row) for row in rows]