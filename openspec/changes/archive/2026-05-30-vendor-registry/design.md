## Context

The vendor registry is the first feature built and the foundation every downstream Sentinel feature depends on. Signal extraction needs to know which vendors to monitor. Risk scoring needs criticality to determine alert levels. Briefings need vendor metadata for context. This design must be simple, correct, and easy to extend.

No existing codebase. Greenfield FastAPI + PostgreSQL service.

## Goals / Non-Goals

**Goals:**
- Store and serve the authoritative vendor list for an organization
- Enforce the criticality source hierarchy: manual override wins over observed usage, which wins over heuristic
- Allow vendors to declare dependencies on other vendors (for cascading risk)
- Surface staleness warnings when a manual tag appears out of sync with inferred signals
- Support bulk CSV import for initial onboarding

**Non-Goals:**
- Multi-tenant / org isolation (single org, hackathon scope)
- Observed usage inference from SSO/OAuth integrations (declared by user only for now)
- Automated dependency detection (user declares dependencies manually)
- Soft delete or audit log

## Decisions

### 1. Single effective criticality record per vendor (not multi-source table)

**Decision:** Store one criticality row per vendor with `(level, source, confidence)`. The source field records where it came from.

**Why:** The hierarchy is a write-time rule, not a read-time join. When writing criticality, the service checks whether the incoming source outranks the current source. If yes, it overwrites. If no, it rejects. This keeps reads simple — one record, no joins, no resolution logic at query time.

**Alternatives considered:** Store all three sources in separate rows and resolve at read time. Rejected because it adds complexity at every read and creates ambiguity if sources diverge.

**Source priority (write guard):**
```
manual_override  (priority 3 — always wins)
observed_usage   (priority 2 — wins over heuristic)
heuristic        (priority 1 — only writes if no higher source exists)
```

### 2. PostgreSQL over SQLite

**Decision:** PostgreSQL for the primary data store.

**Why:** The rest of the Sentinel stack (signal store, risk scores) will use PostgreSQL for time-series workloads. A single consistent database engine simplifies deployment and removes an impedance mismatch when features join across tables later.

### 3. Staleness detection at read time, not stored

**Decision:** Compute staleness warnings dynamically when a vendor is fetched. Do not store a `is_stale` boolean.

**Why:** Staleness depends on context that changes — heuristics may be updated, time passes. Computing it at read time means it's always current without a background job. The rule is: if `source == manual_override` and `updated_at < now() - 90 days`, return `stale: true` on the criticality object.

### 4. Circular dependency prevention at write time

**Decision:** Reject dependency writes that would create a cycle. Use a depth-first traversal of the existing dependency graph before inserting.

**Why:** Circular dependencies would cause infinite loops in the cascading risk computation downstream. Prevent at the source.

### 5. CSV import is upsert-by-name

**Decision:** During CSV import, match vendors by normalized name (lowercase, trimmed). If a vendor with that name already exists, update its metadata. If not, insert.

**Why:** Re-importing a vendor list is common (teams update their spreadsheets). Upsert prevents duplicate rows while picking up metadata changes.

---

## Data Model

```sql
CREATE TABLE vendors (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name            VARCHAR(255) NOT NULL,
    category        VARCHAR(100),
    website         VARCHAR(500),
    status_page_url VARCHAR(500),
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE vendor_criticality (
    id         UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    vendor_id  UUID NOT NULL REFERENCES vendors(id) ON DELETE CASCADE,
    level      VARCHAR(20)  NOT NULL CHECK (level IN ('critical', 'high', 'medium', 'low')),
    source     VARCHAR(30)  NOT NULL CHECK (source IN ('manual_override', 'observed_usage', 'heuristic')),
    confidence FLOAT        NOT NULL CHECK (confidence BETWEEN 0 AND 1),
    updated_at TIMESTAMPTZ  NOT NULL DEFAULT now(),
    UNIQUE (vendor_id)
);

CREATE TABLE vendor_dependencies (
    vendor_id        UUID NOT NULL REFERENCES vendors(id) ON DELETE CASCADE,
    depends_on_id    UUID NOT NULL REFERENCES vendors(id) ON DELETE CASCADE,
    PRIMARY KEY (vendor_id, depends_on_id),
    CHECK (vendor_id != depends_on_id)
);
```

---

## API Surface

```
Vendors
  POST   /vendors                   create one vendor
  GET    /vendors                   list all vendors (with criticality + staleness)
  GET    /vendors/{id}              get single vendor
  PUT    /vendors/{id}              update vendor metadata
  DELETE /vendors/{id}              delete vendor
  POST   /vendors/import            bulk CSV import (upsert by name)

Criticality
  PUT    /vendors/{id}/criticality  set criticality (enforces source hierarchy)
  DELETE /vendors/{id}/criticality  remove manual override (falls back to heuristic)

Dependencies
  POST   /vendors/{id}/dependencies           add dependency (cycle check on write)
  DELETE /vendors/{id}/dependencies/{dep_id}  remove dependency
  GET    /vendors/{id}/dependencies           list direct dependencies
```

---

## Risks / Trade-offs

- **Vendor name collisions** → Users entering "Datadog" vs "DataDog Inc." creates duplicates. Mitigation: normalize names on import (lowercase + trim) and surface a warning when an import name is a close fuzzy match to an existing vendor.

- **Stale 90-day rule is arbitrary** → Some vendors change critically fast; others are stable for years. Mitigation: make the threshold configurable per category (auth vendors: 30 days; design tools: 180 days). Implement as a constant for MVP, config later.

- **No observed_usage source for MVP** → The criticality hierarchy includes `observed_usage` but the integration pipeline to infer it doesn't exist yet. Mitigation: the data model and write-guard already accommodate it. When observed_usage inference is built, it slots in without schema changes.

## Migration Plan

1. Run PostgreSQL migration (create tables)
2. Deploy FastAPI service
3. Seed default heuristics as application constants (not DB rows)
4. Onboard initial vendor list via CSV import endpoint

No existing data to migrate. Rollback: drop tables, remove service.

## Open Questions

- Should the CSV format support a `criticality` column to allow bulk manual tagging on import? (Likely yes — simplifies initial onboarding.)
- What is the expected p99 vendor list size? (Estimate: 20–200 vendors per org for MVP.)
