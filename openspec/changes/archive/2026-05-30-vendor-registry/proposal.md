## Why

Every other Sentinel feature — signal collection, risk scoring, alerting, briefings — depends on knowing which vendors exist and how critical each one is to the business. The vendor registry is the authoritative data store that makes this possible: it holds the vendor list, business criticality classifications, and inter-vendor dependency relationships.

## What Changes

- Introduce vendor onboarding: accept a vendor list via CSV upload or manual entry, storing name, category, website, and status page URL per vendor
- Introduce criticality classification with a three-tier source hierarchy: manual override takes precedence over observed usage inference, which takes precedence over category-based heuristics
- Introduce dependency mapping: allow vendors to declare dependencies on other vendors, enabling cascading risk detection downstream
- Introduce staleness detection: surface a review prompt when heuristic or observed-usage classifications diverge significantly from a manual tag
- Introduce vendor CRUD API: endpoints for creating, reading, updating, and deleting vendor records

## Capabilities

### New Capabilities

- `vendor-management`: Core vendor entity lifecycle — onboarding (CSV or manual), storage, retrieval, update, and deletion of vendor records including name, category, website, and status page URL
- `criticality-classification`: Business impact classification per vendor using a three-source hierarchy (manual override > observed usage > heuristic inference), including default heuristics by category, staleness detection, and the `(level, source, confidence)` data model
- `vendor-dependencies`: Dependency relationship mapping between vendors, enabling the dependency graph used by the risk scoring layer for cascading risk detection

### Modified Capabilities

*(none — greenfield feature)*

## Impact

- **New service**: vendor registry (FastAPI app + PostgreSQL)
- **Database**: `vendors` table, `vendor_dependencies` join table
- **API**: REST endpoints consumed by frontend dashboard and all downstream Sentinel features
- **Downstream dependencies**: signal-extraction, risk-scoring, alert-policy, and vendor-briefing all read vendor and criticality data from this registry
