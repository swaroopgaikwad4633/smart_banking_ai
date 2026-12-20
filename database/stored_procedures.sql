-- database/stored_procedures.sql - Core Banking Stored Procedures (PostgreSQL 18)

-- ============================================================
-- 1. DEPOSIT FUNDS PROCEDURE
-- ============================================================
CREATE OR REPLACE PROCEDURE sp_deposit_funds(
    p_account_id INT,
    p_amount NUMERIC(15, 2),
    p_reference_number VARCHAR(50),
    p_description TEXT DEFAULT 'Cash Deposit'
)
LANGUAGE plpgsql
AS $$
DECLARE
    v_current_balance NUMERIC(15, 2);
    v_account_status VARCHAR(20);
    v_new_balance NUMERIC(15, 2);
BEGIN
    -- Step 1: Validate deposit amount
    IF p_amount <= 0 THEN
        RAISE EXCEPTION 'Deposit amount must be greater than zero.';
    END IF;

    -- Step 2: Lock the target account row to prevent concurrent balance conflicts
    SELECT balance, status
    INTO v_current_balance, v_account_status
    FROM accounts
    WHERE account_id = p_account_id
    FOR UPDATE;

    IF NOT FOUND THEN
        RAISE EXCEPTION 'Account ID % not found.', p_account_id;
    END IF;

    IF v_account_status <> 'ACTIVE' THEN
        RAISE EXCEPTION 'Account ID % is not ACTIVE (current status: %).', p_account_id, v_account_status;
    END IF;

    -- Step 3: Calculate and update new balance
    v_new_balance := v_current_balance + p_amount;

    UPDATE accounts
    SET balance = v_new_balance
    WHERE account_id = p_account_id;

    -- Step 4: Write immutable ledger entry
    INSERT INTO transactions (
        account_id, transaction_type, amount, balance_after, reference_number, description
    ) VALUES (
        p_account_id, 'DEPOSIT', p_amount, v_new_balance, p_reference_number, p_description
    );
END;
$$;


-- ============================================================
-- 2. WITHDRAW FUNDS PROCEDURE
-- ============================================================
CREATE OR REPLACE PROCEDURE sp_withdraw_funds(
    p_account_id INT,
    p_amount NUMERIC(15, 2),
    p_reference_number VARCHAR(50),
    p_description TEXT DEFAULT 'Cash Withdrawal'
)
LANGUAGE plpgsql
AS $$
DECLARE
    v_current_balance NUMERIC(15, 2);
    v_account_status VARCHAR(20);
    v_new_balance NUMERIC(15, 2);
BEGIN
    -- Step 1: Validate withdrawal amount
    IF p_amount <= 0 THEN
        RAISE EXCEPTION 'Withdrawal amount must be greater than zero.';
    END IF;

    -- Step 2: Lock account row before checking available balance
    SELECT balance, status
    INTO v_current_balance, v_account_status
    FROM accounts
    WHERE account_id = p_account_id
    FOR UPDATE;

    IF NOT FOUND THEN
        RAISE EXCEPTION 'Account ID % not found.', p_account_id;
    END IF;

    IF v_account_status <> 'ACTIVE' THEN
        RAISE EXCEPTION 'Account ID % is not ACTIVE (current status: %).', p_account_id, v_account_status;
    END IF;

    -- Step 3: Enforce sufficient funds rule
    IF v_current_balance < p_amount THEN
        RAISE EXCEPTION 'Insufficient balance. Available: INR %, Requested: INR %.', v_current_balance, p_amount;
    END IF;

    -- Step 4: Deduct balance and record transaction
    v_new_balance := v_current_balance - p_amount;

    UPDATE accounts
    SET balance = v_new_balance
    WHERE account_id = p_account_id;

    INSERT INTO transactions (
        account_id, transaction_type, amount, balance_after, reference_number, description
    ) VALUES (
        p_account_id, 'WITHDRAWAL', p_amount, v_new_balance, p_reference_number, p_description
    );
END;
$$;


-- ============================================================
-- 3. ATOMIC FUND TRANSFER PROCEDURE (ACCOUNT A -> ACCOUNT B)
-- ============================================================
CREATE OR REPLACE PROCEDURE sp_transfer_funds(
    p_from_account_id INT,
    p_to_account_id INT,
    p_amount NUMERIC(15, 2),
    p_reference_number VARCHAR(45),
    p_description TEXT DEFAULT 'Fund Transfer'
)
LANGUAGE plpgsql
AS $$
DECLARE
    v_from_balance NUMERIC(15, 2);
    v_from_status VARCHAR(20);
    v_to_balance NUMERIC(15, 2);
    v_to_status VARCHAR(20);
    v_from_new_balance NUMERIC(15, 2);
    v_to_new_balance NUMERIC(15, 2);
BEGIN
    -- Step 1: Basic guardrails
    IF p_from_account_id = p_to_account_id THEN
        RAISE EXCEPTION 'Source and destination accounts cannot be the same.';
    END IF;

    IF p_amount <= 0 THEN
        RAISE EXCEPTION 'Transfer amount must be greater than zero.';
    END IF;

    -- Step 2: Lock BOTH accounts in ascending ID order to prevent deadlocks
    PERFORM 1
    FROM accounts
    WHERE account_id IN (p_from_account_id, p_to_account_id)
    ORDER BY account_id
    FOR UPDATE;

    -- Step 3: Validate sender account
    SELECT balance, status
    INTO v_from_balance, v_from_status
    FROM accounts
    WHERE account_id = p_from_account_id;

    IF NOT FOUND THEN
        RAISE EXCEPTION 'Sender Account ID % not found.', p_from_account_id;
    END IF;

    IF v_from_status <> 'ACTIVE' THEN
        RAISE EXCEPTION 'Sender Account ID % is not ACTIVE.', p_from_account_id;
    END IF;

    IF v_from_balance < p_amount THEN
        RAISE EXCEPTION 'Insufficient balance in sender account. Available: INR %, Requested: INR %.', v_from_balance, p_amount;
    END IF;

    -- Step 4: Validate receiver account
    SELECT balance, status
    INTO v_to_balance, v_to_status
    FROM accounts
    WHERE account_id = p_to_account_id;

    IF NOT FOUND THEN
        RAISE EXCEPTION 'Receiver Account ID % not found.', p_to_account_id;
    END IF;

    IF v_to_status <> 'ACTIVE' THEN
        RAISE EXCEPTION 'Receiver Account ID % is not ACTIVE.', p_to_account_id;
    END IF;

    -- Step 5: Compute new balances
    v_from_new_balance := v_from_balance - p_amount;
    v_to_new_balance := v_to_balance + p_amount;

    -- Step 6: Debit sender and credit receiver
    UPDATE accounts
    SET balance = v_from_new_balance
    WHERE account_id = p_from_account_id;

    UPDATE accounts
    SET balance = v_to_new_balance
    WHERE account_id = p_to_account_id;

    -- Step 7: Write paired ledger entries (-DR for debit, -CR for credit)
    INSERT INTO transactions (
        account_id, transaction_type, amount, balance_after, reference_number, description
    ) VALUES (
        p_from_account_id, 'TRANSFER_OUT', p_amount, v_from_new_balance, p_reference_number || '-DR', p_description
    );

    INSERT INTO transactions (
        account_id, transaction_type, amount, balance_after, reference_number, description
    ) VALUES (
        p_to_account_id, 'TRANSFER_IN', p_amount, v_to_new_balance, p_reference_number || '-CR', p_description
    );
END;
$$;