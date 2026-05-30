## Purpose

Defines how directional dependency relationships between vendors are declared, validated, and managed. A dependency from vendor A to vendor B signals that a problem with B may affect A. The system enforces graph integrity by preventing self-dependencies and cycles.

## Requirements

### Requirement: Add vendor dependency
The system SHALL allow declaring that one vendor depends on another. The relationship is directional: vendor A depends on vendor B means a problem with B may affect A.

#### Scenario: Successful dependency creation
- **WHEN** POST /vendors/{id}/dependencies is called with a valid depends_on_id
- **THEN** the system creates the dependency relationship and returns HTTP 201

#### Scenario: Dependency target does not exist
- **WHEN** POST /vendors/{id}/dependencies is called with a depends_on_id that does not match any vendor
- **THEN** the system returns HTTP 404

#### Scenario: Duplicate dependency
- **WHEN** POST /vendors/{id}/dependencies is called for a relationship that already exists
- **THEN** the system returns HTTP 409

---

### Requirement: Self-dependency prevention
The system SHALL reject any attempt to declare a vendor as dependent on itself.

#### Scenario: Self-dependency rejected
- **WHEN** POST /vendors/{id}/dependencies is called with depends_on_id equal to id
- **THEN** the system returns HTTP 422 with a message indicating self-dependency is not allowed

---

### Requirement: Circular dependency prevention
The system SHALL reject any dependency addition that would create a cycle in the dependency graph.

#### Scenario: Direct cycle rejected
- **WHEN** vendor A already depends on vendor B, and POST /vendors/B/dependencies is called with depends_on_id A
- **THEN** the system returns HTTP 422 with a message indicating the addition would create a cycle

#### Scenario: Transitive cycle rejected
- **WHEN** A depends on B, B depends on C, and POST /vendors/C/dependencies is called with depends_on_id A
- **THEN** the system returns HTTP 422 with a message indicating the addition would create a cycle

#### Scenario: Valid non-cyclic dependency accepted
- **WHEN** adding a dependency does not create any cycle
- **THEN** the system creates the relationship and returns HTTP 201

---

### Requirement: Remove vendor dependency
The system SHALL allow removing a declared dependency between two vendors.

#### Scenario: Successful removal
- **WHEN** DELETE /vendors/{id}/dependencies/{dep_id} is called for an existing relationship
- **THEN** the system removes the relationship and returns HTTP 204

#### Scenario: Dependency not found
- **WHEN** DELETE /vendors/{id}/dependencies/{dep_id} is called for a relationship that does not exist
- **THEN** the system returns HTTP 404

---

### Requirement: List vendor dependencies
The system SHALL return the direct dependencies of a vendor (vendors that this vendor depends on).

#### Scenario: Vendor with dependencies
- **WHEN** GET /vendors/{id}/dependencies is called for a vendor with declared dependencies
- **THEN** the system returns an array of vendor objects representing direct dependencies

#### Scenario: Vendor with no dependencies
- **WHEN** GET /vendors/{id}/dependencies is called for a vendor with no dependencies
- **THEN** the system returns an empty array with HTTP 200
