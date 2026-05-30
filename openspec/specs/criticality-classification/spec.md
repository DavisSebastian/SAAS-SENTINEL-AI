## Purpose

Defines how each vendor's criticality level is assigned, maintained, and evaluated. Criticality drives risk prioritization across the platform and is computed from a hierarchy of sources: manual overrides take precedence over observed usage signals, which in turn take precedence over category-based heuristics.

## Requirements

### Requirement: Criticality data model
Each vendor SHALL have exactly one criticality record containing a level (critical | high | medium | low), a source (manual_override | observed_usage | heuristic), and a confidence value between 0.0 and 1.0.

#### Scenario: Vendor created with known category
- **WHEN** a vendor is created with category "authentication"
- **THEN** the system assigns criticality level "critical", source "heuristic", confidence 0.70

#### Scenario: Vendor created with unknown category
- **WHEN** a vendor is created with a category not in the heuristic table, or with no category
- **THEN** the system assigns criticality level "medium", source "heuristic", confidence 0.50

---

### Requirement: Source hierarchy enforcement
The system SHALL enforce a write-priority order: manual_override > observed_usage > heuristic. A criticality record SHALL NOT be overwritten by a lower-priority source.

#### Scenario: Heuristic cannot overwrite manual override
- **WHEN** a vendor has source "manual_override" and the heuristic initializer runs
- **THEN** the system leaves the criticality record unchanged

#### Scenario: Observed usage cannot overwrite manual override
- **WHEN** a vendor has source "manual_override" and an observed_usage update is submitted
- **THEN** the system rejects the update and returns HTTP 409 with a message indicating manual override is in effect

#### Scenario: Observed usage can overwrite heuristic
- **WHEN** a vendor has source "heuristic" and an observed_usage classification is submitted
- **THEN** the system overwrites the criticality record with the new source and level

---

### Requirement: Category-based heuristic defaults
The system SHALL initialize criticality from a fixed heuristic table when a vendor is first created. Heuristics are applied only if no higher-priority source exists.

#### Scenario: Authentication vendor default
- **WHEN** a vendor with category "authentication" is created
- **THEN** criticality level is "critical", source is "heuristic"

#### Scenario: Payments vendor default
- **WHEN** a vendor with category "payments" is created
- **THEN** criticality level is "critical", source is "heuristic"

#### Scenario: Monitoring vendor default
- **WHEN** a vendor with category "monitoring" is created
- **THEN** criticality level is "high", source is "heuristic"

#### Scenario: Design tools vendor default
- **WHEN** a vendor with category "design" is created
- **THEN** criticality level is "low", source is "heuristic"

---

### Requirement: Manual criticality override
The system SHALL allow a user to set the criticality level for any vendor at any time. A manual override SHALL always succeed regardless of current source.

#### Scenario: Set manual override on heuristic vendor
- **WHEN** PUT /vendors/{id}/criticality is called with a valid level
- **THEN** the system sets level to the provided value, source to "manual_override", confidence to 0.98, and updated_at to now()

#### Scenario: Update existing manual override
- **WHEN** PUT /vendors/{id}/criticality is called on a vendor already having manual_override
- **THEN** the system overwrites with the new level and refreshes updated_at

#### Scenario: Invalid level value
- **WHEN** PUT /vendors/{id}/criticality is called with a level not in (critical, high, medium, low)
- **THEN** the system returns HTTP 422

---

### Requirement: Manual override removal
The system SHALL allow removing a manual override, causing the system to fall back to the next available source (observed_usage if present, otherwise heuristic).

#### Scenario: Remove manual override with no observed usage
- **WHEN** DELETE /vendors/{id}/criticality is called and no observed_usage record exists
- **THEN** the system re-applies the heuristic for the vendor's category and sets source to "heuristic"

#### Scenario: Remove manual override when observed usage exists
- **WHEN** DELETE /vendors/{id}/criticality is called and an observed_usage record exists
- **THEN** the system promotes the observed_usage classification as the effective record

---

### Requirement: Staleness detection
The system SHALL flag a criticality record as stale when source is "manual_override" and updated_at is older than 90 days. The stale flag is computed at read time and returned on the criticality object.

#### Scenario: Fresh manual override
- **WHEN** a vendor with source "manual_override" updated within 90 days is fetched
- **THEN** the criticality object includes stale: false

#### Scenario: Stale manual override
- **WHEN** a vendor with source "manual_override" last updated more than 90 days ago is fetched
- **THEN** the criticality object includes stale: true

#### Scenario: Heuristic is never stale
- **WHEN** a vendor with source "heuristic" is fetched regardless of updated_at
- **THEN** the criticality object includes stale: false
