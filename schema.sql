-- =============================================================
-- Multi-Tenant User Directory
-- PostgreSQL Schema
-- =============================================================

-- Enable UUID generation
CREATE EXTENSION IF NOT EXISTS "pgcrypto";


-- =============================================================
-- ENUM TYPES
-- =============================================================

CREATE TYPE corp_plan_enum AS ENUM (
    'free',
    'pro',
    'enterprise'
);

CREATE TYPE tenant_status_enum AS ENUM (
    'active',
    'suspended',
    'cancelled'
);

CREATE TYPE account_status_enum AS ENUM (
    'active',
    'overdue',
    'frozen'
);

CREATE TYPE currency_enum AS ENUM (
    'USD',
    'EUR',
    'GBP'
);

CREATE TYPE user_status_enum AS ENUM (
    'active',
    'invited',
    'deactivated'
);

CREATE TYPE transaction_type_enum AS ENUM (
    'charge',
    'refund',
    'credit',
    'adjustment'
);

CREATE TYPE transaction_status_enum AS ENUM (
    'pending',
    'completed',
    'failed'
);


-- =============================================================
-- TABLE 1: tenants
-- Top of the hierarchy. Every enterprise client is one row.
-- All other tables trace back to this via tenant_id.
-- =============================================================

CREATE TABLE tenants (
    tenant_id       UUID            PRIMARY KEY DEFAULT gen_random_uuid(),
    name            VARCHAR(255)    NOT NULL,
    slug            VARCHAR(100)    NOT NULL UNIQUE,
    corp_plan       corp_plan_enum  NOT NULL DEFAULT 'free',
    status          tenant_status_enum NOT NULL DEFAULT 'active',
    created_at      TIMESTAMP       NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMP       NOT NULL DEFAULT NOW()
);


-- =============================================================
-- TABLE 2: billing_accounts
-- One per tenant (one-to-one).
-- Holds the current financial state of the tenant.
-- balance must always equal the sum of billing_transactions.
-- =============================================================

CREATE TABLE billing_accounts (
    account_id      UUID                PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id       UUID                NOT NULL UNIQUE,  -- UNIQUE enforces one-to-one
    balance         NUMERIC(12, 2)      NOT NULL DEFAULT 0.00,
    currency        currency_enum       NOT NULL DEFAULT 'USD',
    status          account_status_enum NOT NULL DEFAULT 'active',
    billing_email   VARCHAR(255)        NOT NULL,
    created_at      TIMESTAMP           NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMP           NOT NULL DEFAULT NOW(),

    CONSTRAINT fk_billing_accounts_tenant
        FOREIGN KEY (tenant_id)
        REFERENCES tenants (tenant_id)
        ON DELETE RESTRICT  -- prevent deleting a tenant with a billing account
);


-- =============================================================
-- TABLE 3: users
-- Individual people belonging to a tenant.
-- email is unique per tenant, not globally.
-- =============================================================

CREATE TABLE users (
    user_id         UUID                PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id       UUID                NOT NULL,
    email           VARCHAR(255)        NOT NULL,
    password_hash   VARCHAR(255)        NOT NULL,
    name            VARCHAR(255)        NOT NULL,
    role            VARCHAR(50)         NOT NULL DEFAULT 'member',
    status          user_status_enum    NOT NULL DEFAULT 'invited',
    timezone        VARCHAR(100)        NOT NULL DEFAULT 'UTC',
    created_at      TIMESTAMP           NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMP           NOT NULL DEFAULT NOW(),

    -- email unique within a tenant, not globally
    CONSTRAINT uq_users_tenant_email
        UNIQUE (tenant_id, email),

    CONSTRAINT fk_users_tenant
        FOREIGN KEY (tenant_id)
        REFERENCES tenants (tenant_id)
        ON DELETE RESTRICT
);


-- =============================================================
-- TABLE 4: billing_transactions
-- Append-only ledger. Rows are NEVER updated or deleted.
-- Every financial event is one new row.
-- Three FK relationships:
--   tenant_id       → tenants          (shard routing + isolation)
--   billing_account_id → billing_accounts  (financial relationship)
--   initiated_by    → users            (audit trail)
-- =============================================================

CREATE TABLE billing_transactions (
    transaction_id      UUID                    PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id           UUID                    NOT NULL,
    billing_account_id  UUID                    NOT NULL,
    initiated_by        UUID                    NOT NULL,
    type                transaction_type_enum   NOT NULL,
    amount              NUMERIC(12, 2)          NOT NULL,
    balance_after       NUMERIC(12, 2)          NOT NULL,
    description         VARCHAR(500)            NOT NULL,
    status              transaction_status_enum NOT NULL DEFAULT 'pending',
    created_at          TIMESTAMP               NOT NULL DEFAULT NOW(),
    -- NO updated_at — rows are immutable once written

    CONSTRAINT fk_transactions_tenant
        FOREIGN KEY (tenant_id)
        REFERENCES tenants (tenant_id)
        ON DELETE RESTRICT,

    CONSTRAINT fk_transactions_billing_account
        FOREIGN KEY (billing_account_id)
        REFERENCES billing_accounts (account_id)
        ON DELETE RESTRICT,

    CONSTRAINT fk_transactions_user
        FOREIGN KEY (initiated_by)
        REFERENCES users (user_id)
        ON DELETE RESTRICT
);


-- =============================================================
-- INDEXES
-- Optimize the most frequent query patterns
-- =============================================================

-- tenants: slug lookup (used in URL routing)
CREATE INDEX idx_tenants_slug
    ON tenants (slug);

-- billing_accounts: tenant lookup
CREATE INDEX idx_billing_accounts_tenant_id
    ON billing_accounts (tenant_id);

-- users: tenant lookup (fetch all users for a tenant)
CREATE INDEX idx_users_tenant_id
    ON users (tenant_id);

-- billing_transactions: tenant lookup (shard routing)
CREATE INDEX idx_billing_transactions_tenant_id
    ON billing_transactions (tenant_id);

-- billing_transactions: account lookup (fetch all transactions for an account)
CREATE INDEX idx_billing_transactions_account_id
    ON billing_transactions (billing_account_id);

-- billing_transactions: user lookup (audit trail)
CREATE INDEX idx_billing_transactions_initiated_by
    ON billing_transactions (initiated_by);


-- =============================================================
-- REDIS KEY PATTERNS (documented here for reference)
-- These are not SQL — they are managed by application code.
-- =============================================================

-- session:{token}
--   TYPE:    Hash
--   TTL:     86400 seconds (24 hours)
--   FIELDS:
--     user_id      → references users.user_id
--     tenant_id    → references tenants.tenant_id
--     role         → mirrors users.role
--     ip_address   → request metadata
--
-- profile:{user_id}
--   TYPE:    Hash
--   TTL:     300 seconds (5 minutes)
--   FIELDS:
--     user_id      → users.user_id
--     tenant_id    → users.tenant_id
--     email        → users.email
--     name         → users.name
--     role         → users.role
--     status       → users.status
--     timezone     → users.timezone
--     corp_plan    → tenants.corp_plan (denormalized)
