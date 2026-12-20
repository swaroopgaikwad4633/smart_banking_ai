-- database/schema.sql - Core Banking Database Schema (PostgreSQL 18)

-- ============================================================
-- 1. CUSTOMERS TABLE: Stores login credentials, KYC, and role
-- ============================================================
CREATE TABLE IF NOT EXISTS customers (
    customer_id SERIAL PRIMARY KEY,                 -- Auto-increment unique customer ID
    full_name VARCHAR(100) NOT NULL,                -- Customer legal full name
    email VARCHAR(120) UNIQUE NOT NULL,             -- Used as login username (no duplicates)
    phone VARCHAR(15) UNIQUE NOT NULL,              -- Unique mobile number
    password_hash TEXT NOT NULL,                    -- Encrypted password hash (never plain text)
    pan_number VARCHAR(10) UNIQUE,                  -- Indian PAN format (10 characters, optional until KYC)
    kyc_status VARCHAR(20) NOT NULL DEFAULT 'PENDING'
        CHECK (kyc_status IN ('PENDING', 'VERIFIED', 'REJECTED')),
    role VARCHAR(20) NOT NULL DEFAULT 'CUSTOMER'
        CHECK (role IN ('CUSTOMER', 'ADMIN')),      -- Controls Customer vs Bank Admin permissions
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- ============================================================
-- 2. ACCOUNTS TABLE: Stores bank accounts linked to customers
-- ============================================================
CREATE TABLE IF NOT EXISTS accounts (
    account_id SERIAL PRIMARY KEY,                  -- Auto-increment unique account ID
    customer_id INT NOT NULL                        -- Foreign Key pointing to customers table
        REFERENCES customers(customer_id) ON DELETE CASCADE,
    account_number VARCHAR(20) UNIQUE NOT NULL,     -- Public bank account number (e.g., ASB1000001)
    account_type VARCHAR(20) NOT NULL DEFAULT 'SAVINGS'
        CHECK (account_type IN ('SAVINGS', 'CURRENT')),
    balance NUMERIC(15, 2) NOT NULL DEFAULT 0.00    -- Exact INR amount, cannot drop below 0
        CHECK (balance >= 0),
    currency VARCHAR(3) NOT NULL DEFAULT 'INR',     -- ISO currency code
    status VARCHAR(20) NOT NULL DEFAULT 'ACTIVE'
        CHECK (status IN ('ACTIVE', 'FROZEN', 'CLOSED')),
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- ============================================================
-- 3. TRANSACTIONS TABLE: Immutable ledger of every rupee moved
-- ============================================================
CREATE TABLE IF NOT EXISTS transactions (
    transaction_id SERIAL PRIMARY KEY,              -- Auto-increment unique transaction ID
    account_id INT NOT NULL                         -- Foreign Key pointing to accounts table
        REFERENCES accounts(account_id) ON DELETE CASCADE,
    transaction_type VARCHAR(20) NOT NULL
        CHECK (transaction_type IN ('DEPOSIT', 'WITHDRAWAL', 'TRANSFER_IN', 'TRANSFER_OUT')),
    amount NUMERIC(15, 2) NOT NULL                  -- Must always be strictly positive
        CHECK (amount > 0),
    balance_after NUMERIC(15, 2) NOT NULL,          -- Running balance snapshot after this transaction
    reference_number VARCHAR(50) UNIQUE NOT NULL,   -- Unique UTR / transaction receipt ID
    description TEXT,                               -- Optional remark (e.g., "Rent Transfer")
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- ============================================================
-- 4. INDEXES: Speed up API queries on foreign keys
-- ============================================================
CREATE INDEX IF NOT EXISTS idx_accounts_customer_id ON accounts(customer_id);
CREATE INDEX IF NOT EXISTS idx_transactions_account_id ON transactions(account_id);