## Purpose

Defines CRUD operations and bulk import for vendor records. Vendors are the core entity of the platform, representing third-party SaaS tools used by the organization. Each vendor carries metadata (name, category, website, status page) and is automatically assigned a criticality classification on creation.

## Requirements

### Requirement: Create vendor
The system SHALL allow creating a vendor record with a name, category, website URL, and status page URL. Name is required; all other fields are optional.

#### Scenario: Successful vendor creation
- **WHEN** a valid POST /vendors request is submitted with a name
- **THEN** the system creates the vendor, assigns a UUID, applies heuristic criticality based on category, and returns the created vendor with HTTP 201

#### Scenario: Missing required name
- **WHEN** a POST /vendors request is submitted without a name
- **THEN** the system returns HTTP 422 with a validation error identifying the missing field

---

### Requirement: List vendors
The system SHALL return all vendor records, each including their current criticality classification and staleness flag.

#### Scenario: List with existing vendors
- **WHEN** GET /vendors is called
- **THEN** the system returns an array of vendor objects, each including id, name, category, website, status_page_url, criticality (level, source, confidence, stale), and created_at

#### Scenario: List with no vendors
- **WHEN** GET /vendors is called and no vendors exist
- **THEN** the system returns an empty array with HTTP 200

---

### Requirement: Retrieve vendor by ID
The system SHALL return a single vendor record by its UUID.

#### Scenario: Vendor exists
- **WHEN** GET /vendors/{id} is called with a valid UUID that exists
- **THEN** the system returns the full vendor object with HTTP 200

#### Scenario: Vendor not found
- **WHEN** GET /vendors/{id} is called with a UUID that does not exist
- **THEN** the system returns HTTP 404

---

### Requirement: Update vendor metadata
The system SHALL allow updating name, category, website, and status_page_url on an existing vendor.

#### Scenario: Successful update
- **WHEN** a valid PUT /vendors/{id} request is submitted
- **THEN** the system updates only the provided fields, sets updated_at to now(), and returns the updated vendor with HTTP 200

#### Scenario: Update vendor that does not exist
- **WHEN** PUT /vendors/{id} is called with a non-existent ID
- **THEN** the system returns HTTP 404

---

### Requirement: Delete vendor
The system SHALL allow deleting a vendor. Deletion MUST cascade to the vendor's criticality record and all dependency relationships (as depender or dependee).

#### Scenario: Successful deletion
- **WHEN** DELETE /vendors/{id} is called for an existing vendor
- **THEN** the system deletes the vendor and all associated criticality and dependency records, returns HTTP 204

#### Scenario: Delete vendor that does not exist
- **WHEN** DELETE /vendors/{id} is called with a non-existent ID
- **THEN** the system returns HTTP 404

---

### Requirement: Bulk CSV import
The system SHALL accept a CSV file upload and upsert vendors by normalized name (lowercase, trimmed). Rows with valid names are processed; rows with missing names are skipped and reported.

#### Scenario: Valid CSV with new vendors
- **WHEN** POST /vendors/import is called with a CSV containing valid rows
- **THEN** the system creates a vendor for each row not matching an existing name, applies heuristic criticality, and returns a summary with created count and any skipped rows

#### Scenario: CSV with duplicate names matching existing vendors
- **WHEN** POST /vendors/import is called with rows whose normalized names match existing vendors
- **THEN** the system updates the metadata of matching vendors without changing their criticality source or level

#### Scenario: CSV with optional criticality column
- **WHEN** POST /vendors/import is called with a CSV that includes a criticality column
- **THEN** the system sets the level as a manual_override for each row that has a valid criticality value

#### Scenario: CSV with missing name rows
- **WHEN** POST /vendors/import is called with one or more rows missing the name field
- **THEN** the system processes valid rows, skips invalid rows, and returns the count of created, updated, and skipped records
