# Database init scripts

PostgreSQL initialization scripts executed on first container start.
Mounted at `/docker-entrypoint-initdb.d/` in the postgres container.

- `01-extensions.sql` - enables uuid-ossp and pg_trgm
- The ERP schema is created automatically by SQLAlchemy (Base.metadata.create_all)

For production, replace with proper Alembic migrations (see `backend/alembic/`).
