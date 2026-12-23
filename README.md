# NEXUS

**Autonomous Dispatch & Last-Mile Delivery Intelligence**

A research-driven logistics engineering platform for reliable dispatch decisions, predictive delivery operations and hyperlocal intelligence.

Developed by [Kashif Qamar Sufi](https://github.com/kashifqamarsufi).

> **Development status** — Stage 2 platform validation. DispatchIQ uses the ASP.NET Core operational API and PostgreSQL/PostGIS. Dispatch decisions use a deterministic weighted policy. Field accuracy and production throughput remain unmeasured.

## Overview

Last-mile delivery is a dynamic decision problem. Driver availability, pickup readiness, geographic constraints, demand fluctuations and the final approach to a delivery address all affect whether an order can be fulfilled efficiently and on time.

NEXUS is designed to turn those signals into reliable, auditable dispatch decisions. Its architecture separates operational state and assignment transactions from predictive intelligence, optimization and the operator interface. The immediate objective is a trustworthy dispatch foundation; the longer-term objective is a platform that learns from observed delivery outcomes and coordinates heterogeneous delivery fleets.

## Current implementation

| Component | Engineering scope |
| --- | --- |
| DispatchIQ | Next.js operations interface for orders, drivers, assignment activity, maps, warehouses and operational metrics; a separate Vite client is retained for compatibility testing. |
| Assignment policy | Deterministic weighted scoring using proximity, performance, rating, vehicle type and experience; candidate filtering checks availability, activity and fresh, valid location data. |
| Reservation | Conditional database updates within transactions, pending-state validation, replay handling and rollback on assignment failure. |
| ETA baseline | Straight-line driver-to-pickup and pickup-to-destination travel estimate at an assumed 30 km/h; learned ETA is explicitly unavailable. |
| API access | Operator and reader credentials, write restrictions, and fixed proxy routing for local validation. |
| Operational data | PostgreSQL/PostGIS holds operational records. Prisma/SQLite and SQL Server supply disposable migration and regression fixtures. |
| Simulation and observability | Synthetic delivery workflows, explicit unavailable measurements and dashboard recovery checks. Simulation does not constitute operational training data. |
| Verification | Regression tests, independent database sessions, provider fixtures, production packaging checks, browser fixtures and GitHub Actions. |

## Architecture

### Current engineering foundation

```mermaid
flowchart LR
    UI[DispatchIQ] --> P[Same-origin versioned proxy]
    P --> API[Nexus.Api]
    API --> DB[(PostgreSQL and PostGIS)]
```

The operational transaction commits the reservation, decision, event and idempotency receipt together. Each deployment binds one operator and data class to its database. SQLite and SQL Server fixtures exercise the preserved legacy implementations. See the [platform ownership decision](docs/adr/0001-platform-ownership.md).
### Target intelligence architecture

```mermaid
flowchart LR
    O[Orders and telemetry] --> F[Decision-time features]
    F --> I[Versioned prediction service]
    I --> P[Constraint-aware assignment and routing]
    P --> A[Operational API validates and commits]
    A --> E[Delivery outcome and event history]
    E --> T[Offline training and evaluation]
    T --> G{Promotion gate}
    G -->|Validated candidate| I
    G -->|No improvement or unsafe| K[Retain existing policy]
```

This target architecture is planned. The operational API, not a model, owns final assignment feasibility and state transitions.

## Intelligence roadmap

| Module | Planned approach | Evaluation |
| --- | --- | --- |
| Assignment and fleet optimization | Calibrated completion risk and incremental service cost; constrained matching and pickup-delivery routing with feasible fallbacks. | On-time delivery, unserved orders, distance, latency, workload distribution and constraint violations. |
| Demand forecasting | Zone-level order arrivals at 30-, 60- and 120-minute horizons; seasonal and count-model baselines before learned models. | Rolling-origin MAE, WAPE where defined, interval coverage and repositioning benefit. |
| ETA and hyperlocal memory | Route-time baseline plus learned residuals for parking, walking, access and service delays; cold-start fallback and uncertainty intervals. | MAE, tail errors, calibration, cold-start performance and feature ablations. |
| Anomaly detection | Stalled drivers, impending SLA breaches, wrong-direction movement, pickup delay and clustered failures; rules before learned detectors. | Episode-level precision/recall, detection delay, false alerts and safe operator handling. |
| Continuous improvement | Provenance-aware outcome capture, chronological splits, versioned artifacts, shadow evaluation and gated promotion with rollback. | Reproducible comparisons against known-good baselines and operational safety constraints. |

Model selection is empirical. XGBoost, simpler statistical models and optimization methods are candidates, not assumptions of superiority. Unselected driver outcomes must not be treated as observed labels, and simulated data must remain distinguishable from real operational evidence.

## Engineering validation

The [Stage 2 verification run](https://github.com/kashifqamarsufi/nexus/actions/runs/48581936729) passed all six jobs at `3759dc9`. It exercised both legacy imports, a 12,000-driver spatial query plan, restored backups, transaction failures, request replay, eleven assignment fixtures and the packaged dashboard.

Earlier Stage 1 checkpoints include the following results.

- Seven Node regressions passed at application checkpoint `35c42fd`, covering packaging, proxy, geography and access controls.
- Prisma/SQLite reservation fixtures used independent processes and connections. A single available driver was reserved at most once; repeated assignment, terminal-state rejection and forced-write rollback were exercised.
- EF Core provider fixtures passed locally on SQLite and on hosted Windows with SQL Server LocalDB, including reservation and rollback behavior and completion replay protection.
- Both frontend production builds passed. Six browser fixture cases exercised empty data and unavailable services at 390, 768 and 1440 pixel viewports.
- The packaged Next.js HTTP check exercised the dashboard, authenticated reads, denied writes and unavailable revenue measurements against a disposable database.
- The Stage 1 GitHub Actions run for revision `2c22694` completed successfully.

[Progress and commands](docs/PROGRESS.md) · [Stage 0 baseline](docs/evidence/FINAL_VERIFICATION.md) · [Dependency review](docs/evidence/DEPENDENCY_ADVISORIES.md) · [Stage 1 CI run](https://github.com/kashifqamarsufi/nexus/actions/runs/47899523406)

These are engineering and fixture results, not real fleet throughput, learned-model accuracy or measured commercial savings. A green CI run does not establish production readiness.

## Technology stack

| Layer | Current stack |
| --- | --- |
| Operator interface | Next.js 16, React 19, TypeScript, Tailwind CSS, shadcn/ui, Leaflet, Recharts |
| Compatibility interface | React / Vite |
| Operational services | ASP.NET Core / C# (.NET 8), Next.js same-origin proxy |
| Persistence | EF Core / Npgsql, PostgreSQL / PostGIS |
| Legacy fixtures | Prisma / SQLite and EF Core / SQL Server LocalDB |
| Tooling and infrastructure | Bun, Node.js, Caddy, GitHub Actions |
| Planned intelligence | Python, FastAPI, scikit-learn, XGBoost and constrained optimization |

## Repository layout

```text
src/                         Next.js operator interface and API routes
client/                      Vite compatibility client
server/Nexus.Api/            ASP.NET Core operational API
server/Nexus.ProviderChecks/ Database provider integration fixtures
prisma/                      SQLite schema and synthetic seed data
mini-services/               Reserved service area for future intelligence
examples/websocket/          Experimental WebSocket example, not a production event bus
scripts/                     Portable standalone packaging
tests/                      Regression and packaged HTTP checks
docs/                       Architecture, research plan and engineering evidence
.github/workflows/           Legacy and canonical provider verification
```

## Local development and verification

Use the active validation branch. The original `main` branch is retained as the baseline.

```powershell
git clone --branch nexus/research-validation https://github.com/kashifqamarsufi/nexus.git
cd nexus
bun install --frozen-lockfile --ignore-scripts
$env:DATABASE_URL = 'file:./ci.db'
bun run db:generate
```

Use a **disposable local database**, never an operational database, for fixtures and seed data. For the legacy SQLite fixture, set `NEXUS_LEGACY_FIXTURE=1` and configure distinct private `NEXUS_OPERATOR_PASSWORD` and `NEXUS_READER_PASSWORD` environment variables in the service process. The local role usernames are `operator` and `reader`. Missing credentials disable the corresponding role. Keep services on loopback or behind reviewed HTTPS configuration.

```powershell
node --test tests/packaging.test.mjs tests/proxy.test.mjs tests/geo.test.mjs tests/access.test.mjs
bun tests/sqlite-reservation.ts
dotnet run --project server/Nexus.ProviderChecks
bun run build
node tests/packaged-http.mjs
```

For SQL Server LocalDB verification (Windows, with the required instance available):

```powershell
dotnet run --project server/Nexus.ProviderChecks -- --localdb
```

`server/Nexus.Api` hosts the versioned operational API. Its `Nexus.Operational` library owns PostgreSQL migrations, reservations, telemetry and event persistence. DispatchIQ forwards requests under `/api/v1` to the API on a configured loopback port. The OpenAPI contract is available at `/api/v1/openapi`. The Vite client and both legacy providers remain regression references. See the [environment notes](docs/LOCAL_ENVIRONMENT.md) and [progress ledger](docs/PROGRESS.md).

## Delivery roadmap

| Stage | Objective |
| --- | --- |
| 0 | Baseline audit, requirements and reproducibility ledger |
| 1 | Reliable dispatch, transactional state, truthful metrics, access control and build/browser stabilization |
| 2 — current | Consolidate operational storage, API contracts and dashboard workflows |
| 3 | Deterministic simulation and provenance-aware ingestion |
| 4–7 | Validate ETA, constrained dispatch, demand forecasting and anomaly detection |
| 8–9 | Integrate operational event flows and gated continuous learning |
| 10–11 | Driver/customer workflows, security hardening, load and recovery checks; authorized pilot preparation |
| 12–14 | Tenant isolation, hyperlocal knowledge, commercial data products and mixed-fleet research |

The longer-term platform vision includes hyperlocal delivery memory, aggregated demand intelligence, carrier coordination, privacy-preserving financial partnerships and orchestration across human drivers, robots and drones. These are proposed extensions, subject to data rights, operational validation and applicable safety and regulatory requirements.

## Research and engineering documentation

- [Technical audit](docs/TECHNICAL_AUDIT.md)
- [Requirements traceability](docs/REQUIREMENTS_TRACEABILITY.md)
- [ML architecture](docs/ML_ARCHITECTURE.md)
- [Research methodology](docs/RESEARCH_METHODOLOGY.md)
- [Data ingestion](docs/DATA_INGESTION_SPEC.md)
- [Frontend design](docs/FRONTEND_DESIGN_SPEC.md)
- [Staged implementation plan](docs/STAGED_IMPLEMENTATION_PLAN.md)
- [Test and validation plan](docs/TEST_AND_VALIDATION_PLAN.md)
- [Progress and verification](docs/PROGRESS.md)
- [Security](SECURITY.md)

NEXUS prioritizes verifiable dispatch behavior, reproducible evaluation and safe model adoption over unsupported performance claims. No production deployment, trained-model advantage or commercial outcome is claimed at the current stage.
