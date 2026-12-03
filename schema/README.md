# Schemas

These JSON Schemas use draft 2020-12:

- `catalog.schema.json`: registered case descriptors and their hashes.
- `case.schema.json`: immutable targets, evidence, provenance, and limits.
- `expected.schema.json`: named populations and scoped expected observations.
- `coverage-plan.schema.json`: the open specification audit and expectation links.

Consumers should load schemas from the same pinned corpus commit as their data.
No schema requires a network fetch. Cross-file hashes, exact file inventories,
unique coordinate identities, and non-dangling edge endpoints are also enforced
by `tools/validate.py`, alongside fixture syntax and minimized-input size limits; the JSON Schemas alone cannot establish those conditions.
