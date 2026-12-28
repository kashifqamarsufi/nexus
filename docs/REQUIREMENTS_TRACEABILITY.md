# Blueprint v2 requirements at c204f03

Status describes the requirement as a whole. Source paths name the existing evidence or closest related component. Acceptance is prospective. Build and browser results are in evidence/BASELINE.md.

| ID | Status and source | Deficiency, dependency and work | Stage and acceptance |
|---|---|---|---|
| R01 ingestion | Partial · src/app/api/orders/route.ts, OrdersController.cs | Order creation and listing lack vendor identity and replay contract. Requires actor and vendor key. | 1–2 · same replay yields one order, changed payload conflicts. |
| R02 assignment | Defective · assign/route.ts, AssignmentScoring.cs, AssignController.cs | Two writers, stale GPS and no reservation. Need transaction and capacity ledger. | 1,5 · one capacity unit committed once under contention; compare feasible policies. |
| R03 ETA | Defective · assign/route.ts, AssignController.cs | Minutes decrease as pickup distance rises; no destination time or trained residual. | 1,4 · monotonic baseline and time-held-out error/coverage by cohort. |
| R04 memory | Missing · RouteSegment is the closest historical travel-time record in prisma/schema.prisma | Need as-of location observations, authorization and shrinkage. | 2,4 · exclude future and current outcomes; evaluate unseen locations. |
| R05 demand | M2 synthetic research · `mini-services/ml-engine/demand_experiment.py` | Versioned arrivals, rolling forecasts and paired fleet simulation. No operational feed or live heatmap. | 6 · `test_demand.py`, three horizons, seasonal comparator and constrained moves. See `PROGRESS.md`. |
| R06 anomalies | M4 research · `mini-services/ml-engine/anomaly.py`, `simulation/anomaly_scenarios.py` | Five rules, telemetry quality, scoped episode review and recommendations. No live intervention. | 7 · `test_anomaly.py`, `test_anomaly_api.py` and labelled replay in `PROGRESS.md`. |
| R07 routes/warehouses | Partial · Warehouse.cs, Order.cs, assignment response | No verified constrained route or inventory eligibility. Need route time, stops, capacity and stock. | 5 · feasible precedence, time windows, timeout and no infeasible warehouse choices. |
| R08 DispatchIQ | Partial · src/app/page.tsx, client/src/App.tsx | Two UIs, placeholder metrics and failed-API rendering. Need validated DTOs and event stream. | 1,8 · preserve operator queue on dependency loss; replay and accessible map/list. |
| R09 telemetry/events | Simulated · simulate/route.ts, examples/websocket/server.ts | Random position changes; chat has no authenticated delivery subscriptions. | 2,8 · device identity, freshness, outbox and cursor replay with dedup. |
| R10 outcomes | Partial · SimulateController.cs, prisma/schema.prisma | Completion timestamp lacks durable candidate context, policy and verified labels. | 2,3,9 · reproduce as-of features, reject inferior candidate and rehearse rollback. |
| R11 clients | Missing · operator shells are closest surfaces | Need offer service, scoped customer tokens and notification adapter. | 10 · offline accept/reject, expiry and retry with synthetic recipient. |
| R12 carbon/performance | Simulated · simulate/route.ts, Driver.cs | Random carbon and uncalibrated performance. Need distance, mode, factor provenance and cohorts. | 5,10 · verify units, uncertainty and minimum sample support. |
| R13 infrastructure | Defective · prisma/schema.prisma, Program.cs, Caddyfile | Incompatible stores, dynamic proxy target and no canonical spatial migration. | 1–2 · allowlisted routes, fresh/upgrade migration, indexed radius query. |
| R14 reliability | Partial · package manifests, Nexus.Api.csproj | Build scripts exist; no tracked test project, app suite or CI workflow. | 0–11 · reproducible builds, independent type checks, CI, restore and load evidence. |
| R15 tenants/knowledge | Missing · existing models lack operator scope | Need isolation, rights-scoped place relationships and scoped event streams. | 12 · cross-tenant denial and provenance for each aggregate. |
| R16 Predict/marketplace/finance | Missing · product blueprint only | Depends on authorized aggregated data and approved partners. | 13 · product contracts, privacy thresholds, rights and partner approval. |
| R17 mixed fleet | Missing · Driver.VehicleType is a precursor | Need battery, payload, range, handoff, weather and safety envelopes. | 14 · simulated feasibility and independent field approval before deployment. |

### Stage 1 verification update

| Requirement | Implementation and verification |
| --- | --- |
| R02 assignment | Both APIs reserve an eligible driver and transition a pending order in one transaction. Provider fixtures cover contention, replay, terminal orders and injected write failures. |
| R03 ETA | The fallback uses both straight-line legs and 30 km/h, rounds up to whole minutes and rejects invalid points. The assignment API returns an unavailable learned ETA. |
| Operational metrics | Warehouse queue depth counts pending orders. Dispatch events come from successful assignments during the session. Missed revenue is unavailable and the heatmap is identified as simulated. |
| R13 access | The two-role deployment model scopes access to one operator database per service. The loopback proxy has a fixed upstream. Shared-database tenant isolation belongs to the later tenancy design. |
| R14 verification | The Stage 1 workflow defines independent packaging, browser, provider and production jobs. See PROGRESS.md for local commands. Each workflow run applies only to its recorded commit. |

### Stage 2 provider contracts

| Requirement | Executable evidence |
| --- | --- |
| R02 assignment and R03 ETA | `tests/assignment-parity.json` exercises legacy TypeScript, legacy ASP.NET and canonical PostgreSQL decisions. The canonical and ASP.NET paths share the weighted formula, two-decimal midpoint-to-even ranking and ordinal identifier ordering. The two-leg ETA uses the original spherical distance calculation. |
| Geographic storage and migration | `tests/postgis-platform.py` verifies SRID 4326 geography, metre boundaries, GiST execution, both legacy imports, restored table contents and rollback refusal after writes. |
| Operational state and events | The same suite verifies exclusive offers, manual eligibility, expiry, rejection, terminal outcomes, transactional rollback, authenticated telemetry, actor-scoped replay and conflicting payloads. |
| R13 access and R14 verification | Packaged Edge tests exercise the versioned proxy, OpenAPI discovery, legacy writer isolation, order creation and recovery from a failed dashboard request at three viewport widths. |

### Stage 3 simulation and data

| Requirement | Executable evidence |
| --- | --- |
| Pending integrity | `tests/postgis-platform.py` reconstructs the prior schema, migrates stale pending assignments and compares archived source data for both imports. |
| Seeded scenarios and data contracts | `simulation/test_scenarios.py` checks seed sensitivity, manifest replay, routing fallback, observation provenance, chronological boundaries and selected-only labels. |
| Operational baseline | `simulation/test_api.py` compares paired runs on independent databases, replays the event stream, reconciles outcomes, checks clock conflicts and excludes the sealed test partition. |

### Stage 4 — M3

| Requirement | Evidence under `mini-services/ml-engine` |
| --- | --- |
| R03 residual ETA | `research.py` generates timestamped traces. `test_replay.py` reconciles selected traces with the canonical event stream. `experiment.py` separates selection and test evaluation and reports interval coverage and condition slices. |
| R04 location memory | `test_eta.py` checks time ordering, tenant isolation, current-delivery exclusion, shrinkage, missing labels, cold starts and stale observations. `test_inference.py` verifies holdout safeguards, HTTP validation and route fallback. |

### Stage 5 — M1

| Requirement | Evidence |
| --- | --- |
| R02 assignment | `fleet_models.py` fits selected-attempt risk and incremental cost. `fleet_experiment.py` freezes validation choices and records paired traces. |
| R07 routing and inventory | `test_fleet.py` checks matching, pooled routing, time windows, priority, commitments and timeout. `test_reserve.py` exercises the synthetic API, stock, conflict replay, rejection, rollback and ordered completion on PostgreSQL. |
| R12 emissions estimate | `fleet.py` applies mode-specific scenario factors to traveled distance. See the Stage 5 ledger for scope and sensitivity. |
