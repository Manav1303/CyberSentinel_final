# Phase 2 — Target, Inventory & Authorization Management

**Objective:** establish safe target records and an enforceable permission boundary.

Tasks:
1. Target CRUD and canonical URL/domain validation.
2. Owner/organization metadata and Lab/Authorized mode.
3. Authorization record, evidence reference, verifier and expiry.
4. Scope rules: hosts, paths, test types, exclusions, limits and expiry.
5. Server-side authorization decision service with deny-by-default policy.
6. DNS/redirect validation and prohibited destination controls.
7. Audit logging for target, scope and authorization events.
8. Target states: passive-only, pending, authorized, expired, revoked.
9. Unit and integration tests for negative authorization cases.

Initial API candidates:
- `POST /api/v1/targets`
- `GET /api/v1/targets`
- `GET /api/v1/targets/{id}`
- `POST /api/v1/authorizations`
- `GET /api/v1/authorizations/{id}`

Deliverable: inventory and tested authorization gateway.

Exit: no active assessment request can bypass the gateway.
