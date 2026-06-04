-- =============================================================================
-- ERP S/4HANA Cloud Simulator - PostgreSQL init
-- Tables are created automatically by SQLAlchemy on first startup.
-- This file only configures extensions and grants.
-- =============================================================================

CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pg_trgm";

-- Use UTF8 encoding by default
SET client_encoding = 'UTF8';
