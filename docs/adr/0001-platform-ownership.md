# Operational platform ownership

Stage 2 keeps the executable in `Nexus.Api`. Its `Nexus.Operational` library implements the PostgreSQL transactions, migrations and HTTP contracts. The dashboard uses a fixed loopback upstream. The legacy SQLite writer requires explicit fixture mode. The legacy .NET host also requires a development environment and a named disposable LocalDB database.

Canonical dispatch ranks all eligible drivers using the verified ASP.NET weighted score. It compares the score rounded to two decimal places using midpoint-to-even rounding, then compares identifiers with `StringComparer.Ordinal`. This preserves the legacy ranking of near-equal raw scores. Geographic radius filters apply only to explicit map searches. Nearest-driver matching remains a Stage 5 experimental comparison. An open offer reserves the driver. Acceptance retains the reservation, and rejection or expiry releases it. An authorized operator can request a specific eligible driver.

Next.js serves DispatchIQ. ASP.NET Core is the sole operational writer. The SQLite and SQL Server paths supply isolated reference fixtures for eligibility, scoring, ETA, lifecycle and migration comparisons.

EF Core and Npgsql own PostgreSQL/PostGIS migrations. The import suite checks row identities, timestamps, relationships, coordinates and restoration in an independent database. Driver radius searches use GiST and metre-based `ST_DWithin`. A transaction commits the reservation, decision, versioned event and request receipt together. The event table serves as the outbox. Consumers resume from a cursor and deduplicate by event ID. A failed write leaves the order pending.

An administrator can pause automatic offers by setting `ops.deployment.automatic_dispatch` to false. Existing offers keep their lifecycle and operators can still select an eligible driver. A paused automatic request or unsuccessful eligibility check leaves the order pending with one open dispatch alert. Assignment or cancellation resolves it. Retry with a new request identifier after conditions change. Replaying the old identifier returns the original conflict.

Future inference and optimization services may propose assignments. The operational API retains feasibility checks and commit authority. Hosting provider choice remains open.
