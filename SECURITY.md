# Security and private reporting

Report suspected exposure privately to the repository owner with affected commit, component and sanitized observations. Keep customer records, credentials, precise telemetry, access notes and the founder documents outside Git. The root has no tracked .gitignore at baseline. Review explicit staged paths and diffs before committing.

The two write surfaces and simulator require isolation on loopback with disposable synthetic records. Stage 1 must enforce authenticated actor, role and object scope at both entry points, validate coordinates, timestamps and state, and use fixed proxy destinations. CORS permits browser origins and supplies no identity. Use minimal response DTOs for phone/address/location, bounded queries and rate limits. Audit actor, reason, request ID and outcome without sensitive payloads. The reviewed ORM paths use structured queries. No dynamic injection, penetration or isolation testing was performed.

Later gates require secret rotation, encrypted transport and storage, operator-scoped keys, explicit retention and deletion including derived datasets, expiring tracking tokens, replay-safe event delivery, tested restore and emergency disablement. Never run startup seeding or migrations against a production connection during baseline verification.
