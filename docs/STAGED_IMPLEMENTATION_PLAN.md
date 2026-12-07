# Delivery gates

| Phase | Stage | Exit evidence |
|---|---:|---|
| I | 0 Audit | Reconciled specifications, immutable baseline, build ledger, open blockers, owner review. |
| I | 1 Stabilize | Both write surfaces pass regression fixtures for truthful ETA/KPIs, auth, eligibility, retry and atomic reservation. |
| I | 2 Consolidate | Migrated PostGIS snapshot, spatial plan, lifecycle/outbox replay, typed API and dashboard parity. |
| I | 3 Simulation and data | Same seed reproduces event history, distinct holdouts, manifest and adapter replay. |
| II | 4 ETA | Route baseline and residual/memory ablations, cold-start and calibrated uncertainty results. |
| II | 5 Optimization | Feasible assignments, batches, warehouse choice, carbon factors, timeout fallback and cost comparison. |
| II | 6 Demand | Forward validation at three horizons and paired repositioning versus no-move policy. |
| II | 7 Anomalies | Five incident classes and telemetry loss replayed with episode metrics and operator review. |
| II | 8 DispatchIQ | Accessible operator workflows, source labels, event replay/reconnect and map degradation verified. |
| II | 9 Continuous learning | Shadow model comparison, incompatible artifact rejected, known-good rollback rehearsal. |
| III | 10 Clients | Driver offer/expiry, offline resume, scoped customer token and notification retry with test adapters. |
| III | 11 Hardening | CI on exact SHA, restore drill, load/failure evidence, authorized shadow pilot gate. |
| III | 12 Tenants and knowledge | Tenant boundary tests, rights-aware place/entrance relations, measured need for graph store. |
| IV | 13 Commercial | Aggregated Predict API, licensed data, marketplace rights and separately approved financial partners. |
| V | 14 Mixed fleet | Synthetic payload, battery, range, handoff, weather and service constraints. Field use requires partner validation. |

## Stage 1 change sequence for review

1. Pin the baseline evidence and provision ephemeral SQLite and SQL Server fixtures. Capture both response shapes and DB side effects. Preserve heuristic breakdowns in golden fixtures.
2. Reproduce reversed ETA, missing and zero GPS, and cross-language tie rounding. Introduce explicit km, minutes, route source and as-of. Return unavailable where inputs are inadequate. Verify distance monotonicity at fixed speed/conditions.
3. Reproduce terminal-order assignment, stale/ineligible drivers, repeated order requests and one-capacity contention. Define allowed states, actor, idempotency key, payload conflict, transaction and rollback behavior before implementation. Enforce the same invariants for manual and auto assignment. A zero-eligible order remains pending.
4. Define the KPI cohort, operator timezone, currency requirements and unknown states. Remove fabricated success, confidence and revenue at API and UI initial-state boundaries. Isolate simulator controls from operational writes.
5. Restrict proxy routes to named destinations, authenticate/scope mutation and sensitive reads, bound inputs and redact responses. Verify safe configuration and authorized workflows.
6. Rerun both frontend builds, independent type/lint checks, database-backed contract/concurrency cases and browser smoke. Record failures relative to Stage 0. Commit each coherent verified change locally. Owner review precedes Stage 2.

At Stage 1 entry, prioritize the critical lockfile advisories alongside the auth/proxy work. Identify affected direct and transitive packages, update on the development branch, compare build and browser outputs and log remaining advisories. Add the observed 503 blank-screen case and narrow-screen overflow to the regression fixtures.

## Proposed executable Stage 1 gates

These are commands for the test projects and scripts to be created in Stage 1. Each fixture must first demonstrate its baseline failure. Record exact counts, tool versions and logs in CI. Preserve the Stage 0 build and smoke commands.

| Repair | Proposed targeted command | Required outcome |
|---|---|---|
| ETA and coordinate validity | bun run test:dispatch -- eta-coordinates and dotnet test server/Nexus.Api.Tests --filter Category=EtaCoordinates | Both axes accept zero within range; reject nonfinite or out-of-range input. Exclude stale/missing fixes by policy. Under fixed speed and readiness, longer travel cannot shorten ETA. Verify units and midpoint policy. |
| Eligibility, reservations and lifecycle | bun run test:dispatch -- reservation-lifecycle and dotnet test server/Nexus.Api.Tests --filter Category=ReservationLifecycle | Manual and automatic paths enforce pending state, actor, fresh GPS and available capacity. Concurrent independent sessions consume one slot at most. Rollback leaves both records consistent. Replaying the same key yields the original decision. |
| Truthful KPIs and feed | bun run test:contracts -- operational-metrics | Empty denominator yields unavailable. Cover local-day cutoff, open versus terminal cohorts, missing prices and missing model output. Both dashboards show the recorded source and measurement interval. |
| Authorization and fixed proxy | dotnet test server/Nexus.Api.Tests --filter Category=Authorization and bun run test:contracts -- authorization-proxy | Each exposed surface enforces actor and object scope. Proxy upstreams come only from reviewed static configuration. Scoped reads return minimal fields. |
| Lockfile remediation | bun audit and npm audit --prefix client followed by dotnet list server/Nexus.Api/Nexus.Api.csproj package --vulnerable --include-transitive | Document each advisory disposition. Confirm installed versions, review major changes and exercise route rendering, image handling, build tooling, schema validation and DB access as applicable. |
| Dashboard resilience | npm run test:e2e --prefix client -- dashboard-resilience and bun run test:e2e -- dashboard-resilience | At 390, 768 and 1440 pixels, failed resource loads leave a usable, accessible recovery view. Reconnect without duplicates. Page width fits viewport. Include empty, stale and partial-success cases. |
| CI foundation | Run both frozen restores, lint, explicit type checks, builds, provider-backed suites and browser cases in GitHub Actions | Fresh checkout at exact SHA. Publish test and skipped counts plus build statuses. A skipped DB suite cannot satisfy reservation acceptance. Compare against Stage 0 and record remaining defects. |
