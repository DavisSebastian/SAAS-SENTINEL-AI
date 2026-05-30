## 1. Project Setup

- [x] 1.1 Create FastAPI project structure (`app/`, `app/models/`, `app/routers/`, `app/services/`, `app/db/`)
- [x] 1.2 Add dependencies to `requirements.txt`: fastapi, uvicorn, sqlalchemy, asyncpg, alembic, pydantic, python-multipart
- [x] 1.3 Configure PostgreSQL connection string via environment variable `DATABASE_URL`
- [x] 1.4 Set up SQLAlchemy async engine and session factory in `app/db/session.py`
- [x] 1.5 Set up Alembic with `alembic init` and configure `env.py` to use async engine

## 2. Database Migrations

- [x] 2.1 Create Alembic migration for `vendors` table (id, name, category, website, status_page_url, created_at, updated_at)
- [x] 2.2 Create Alembic migration for `vendor_criticality` table (id, vendor_id FK, level CHECK, source CHECK, confidence, updated_at, UNIQUE vendor_id)
- [x] 2.3 Create Alembic migration for `vendor_dependencies` table (vendor_id FK, depends_on_id FK, composite PK, self-reference CHECK)
- [x] 2.4 Run migrations against local PostgreSQL and verify schema with `\d` in psql

## 3. SQLAlchemy Models & Pydantic Schemas

- [x] 3.1 Define `Vendor` SQLAlchemy model in `app/models/vendor.py`
- [x] 3.2 Define `VendorCriticality` SQLAlchemy model in `app/models/criticality.py`
- [x] 3.3 Define `VendorDependency` SQLAlchemy model in `app/models/dependency.py`
- [x] 3.4 Define Pydantic request schemas: `VendorCreate`, `VendorUpdate`, `CriticalitySet`
- [x] 3.5 Define Pydantic response schemas: `VendorResponse` (includes nested `CriticalityResponse` with `stale` field), `ImportSummary`

## 4. Heuristic Defaults

- [x] 4.1 Define `CATEGORY_CRITICALITY_DEFAULTS` dict in `app/services/heuristics.py` mapping category → (level, confidence)
- [x] 4.2 Implement `apply_heuristic(vendor)` function that inserts a heuristic criticality record if no higher-priority source exists
- [x] 4.3 Wire `apply_heuristic` to fire after every vendor creation

## 5. Vendor Management API

- [x] 5.1 Implement `POST /vendors` — create vendor, apply heuristic, return 201 with full vendor response
- [x] 5.2 Implement `GET /vendors` — list all vendors with criticality (including computed `stale` flag)
- [x] 5.3 Implement `GET /vendors/{id}` — return single vendor or 404
- [x] 5.4 Implement `PUT /vendors/{id}` — update metadata fields, return updated vendor or 404
- [x] 5.5 Implement `DELETE /vendors/{id}` — hard delete (cascades via FK to criticality + dependencies), return 204 or 404

## 6. CSV Import

- [x] 6.1 Define expected CSV columns: `name` (required), `category`, `website`, `status_page_url`, `criticality` (optional)
- [x] 6.2 Implement name normalization: lowercase + strip whitespace
- [x] 6.3 Implement upsert logic: match by normalized name → update metadata if exists, insert if not
- [x] 6.4 If CSV row has a `criticality` column with a valid level, write it as `manual_override` after upsert
- [x] 6.5 Implement `POST /vendors/import` — accept `multipart/form-data` CSV file, process rows, return `ImportSummary` (created, updated, skipped counts + skipped row details)

## 7. Criticality API

- [x] 7.1 Implement source priority map: `{ heuristic: 1, observed_usage: 2, manual_override: 3 }`
- [x] 7.2 Implement write guard: compare incoming source priority to current; reject (409) if incoming is lower
- [x] 7.3 Implement staleness check: `source == manual_override AND updated_at < now() - 90 days → stale: true`
- [x] 7.4 Implement `PUT /vendors/{id}/criticality` — set manual override (always priority 3, confidence 0.98), return updated criticality
- [x] 7.5 Implement `DELETE /vendors/{id}/criticality` — remove manual override; if no observed_usage record exists, re-apply heuristic; return updated criticality

## 8. Vendor Dependencies API

- [x] 8.1 Implement DFS cycle detection in `app/services/dependency.py`: given a candidate edge (A → B), traverse existing graph from B to check if A is reachable
- [x] 8.2 Implement `POST /vendors/{id}/dependencies` — validate no self-reference (422), run cycle check (422), insert relationship (201) or return 409 on duplicate
- [x] 8.3 Implement `DELETE /vendors/{id}/dependencies/{dep_id}` — remove relationship (204) or return 404
- [x] 8.4 Implement `GET /vendors/{id}/dependencies` — return array of full vendor objects for direct dependencies

## 9. Wire Up & Smoke Test

- [x] 9.1 Register all routers in `app/main.py` with `/vendors` prefix
- [x] 9.2 Add `docker-compose.yml` with `postgres` and `api` services
- [x] 9.3 Smoke test: create 3 vendors via API, verify criticality defaults applied
- [x] 9.4 Smoke test: set manual override on one vendor, verify source=manual_override and hierarchy blocks heuristic re-apply
- [x] 9.5 Smoke test: add A→B and B→C dependencies, verify C→A is rejected as cyclic
- [x] 9.6 Smoke test: import a CSV with 5 vendors including a `criticality` column, verify summary counts and manual overrides applied
