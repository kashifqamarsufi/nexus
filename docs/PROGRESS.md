# Engineering progress

## Stage 0 baseline

The client build reproduced byte-for-byte, the .NET project compiled, and the alternative Next build served synthetic reads. LocalDB was unavailable on the audit machine. The default Next build, root type check, Vite lint and dashboard failure handling required follow-up. The audit produced no measured production or ML outcomes.

See [baseline evidence](evidence/BASELINE.md), [final verification](evidence/FINAL_VERIFICATION.md), [dependency advisories](evidence/DEPENDENCY_ADVISORIES.md) and [known issues](KNOWN_ISSUES.md) for the original commands, failures and limitations.

## Stage 1 packaging checkpoint

On nexus/research-validation, the Stage 0 Windows Bun copy failure was addressed by invoking Node filesystem copy from the build script. The new packaging regression initially failed (one test, missing packaging helper) and passed after the repair (one test, zero skipped). Command: node --test tests/packaging.test.mjs. Running the helper against the retained real Next standalone output also produced matching hashes for the static and public assets. Root ignore checks covered .env and prisma/test.db. A fresh full Stage 1 build, other stabilization work and CI are pending.

Fresh full build checkpoint: the original Turbopack command again failed with Windows junction error 80. The production command now invokes webpack and runs Next TypeScript validation, then the portable packaging helper. A fresh locked restore, Prisma generate and bun run build completed successfully (exit 0). The root TypeScript project now targets the root application, configs and seed; the Vite project retains its independent tsc -b build. Example dependency verification remains separate.

Five Node assertions/tests passed across packaging, proxy configuration and geographic policy. Caddy validated the fixed loopback destination. The SQLite integration harness used independent Bun processes and Prisma connections: one of two orders reserved the only driver, a repeat returned replayed success, terminal assignment was rejected and a forced order-update failure rolled back the driver reservation. Command: bun tests/sqlite-reservation.ts. This checkpoint applies to the Next API; .NET parity is pending.

## Stage 1 dispatch and dashboard verification

Checkpoint `0b72a12d81016018870f2d54419397c6edbe9190` adds the EF reservation transaction, completion replay protection and API access checks. Its original two packaging and proxy CI jobs passed. Local provider verification uses separate EF contexts and a fresh SQLite file. The fixture also verifies that a pending order cannot complete and that completing the assigned order twice releases its driver and increments each counter once. The Prisma fixture additionally injects an order-update failure and checks that the driver reservation rolls back.

Both API services use an operator-specific database. Configure distinct `NEXUS_OPERATOR_PASSWORD` and `NEXUS_READER_PASSWORD` secrets in the service environment. Basic authentication usernames are `operator` and `reader`. Serve through loopback for local use or HTTPS for remote access. Write requests require the operator credential. Missing secrets disable the corresponding role.

Local verification commands from the repository root:

```text
node --test tests/packaging.test.mjs tests/proxy.test.mjs tests/geo.test.mjs tests/access.test.mjs
dotnet run --project server/Nexus.ProviderChecks
dotnet run --project server/Nexus.ProviderChecks -- --localdb
bun install --frozen-lockfile --ignore-scripts
bun run db:generate
bun tests/sqlite-reservation.ts
bun run build
```

Set `DATABASE_URL` to a disposable SQLite URL such as `file:./ci.db` for Prisma generation and the production build. The provider tests allocate their own database. The LocalDB command requires SQL Server LocalDB with a running MSSQLLocalDB instance. Run the client checks from `client` with `npm ci`, `npm audit --audit-level=high`, `npm run lint -- --max-warnings 0` and `npm run build`. From `client/dist`, run `node ../../docs/evidence/browser-baseline.cjs` with Edge installed and Playwright 1.62.1 on NODE_PATH. Browser fixtures exercise successful empty datasets and HTTP 503 responses at 390, 768 and 1440 pixels.

At application checkpoint `35c42fde73eb63264224f738b608017f814a5853`, seven Node regressions passed locally, both SQLite harnesses passed, the two frontend builds passed and the six Edge fixture cases passed. Hosted Windows also passed both EF runs, including the SQL Server LocalDB transaction and rollback fixture. The built standalone Next server passed an additional local HTTP check against a disposable database. After a production build run `node tests/packaged-http.mjs` to exercise the packaged dashboard, authenticated database read, denied write and unavailable revenue measurement.

## Stage 1 review gate

All five CI jobs passed on `2c2269421b0ff86fcdc5412922d58c1726cbc98f`, including Windows SQL Server LocalDB, the packaged-server HTTP checks and browser recovery after simulated API outages. The ETA uses both straight-line legs at an assumed 30 km/h. Field accuracy remains unmeasured. Access control assumes one operator database per deployment. [Stage 1 verification run](https://github.com/kashifqamarsufi/nexus/actions/runs/47899523406)

Stage 1 follow-up reproduced a module lookup failure from a checkout path containing spaces and Ω, and a 401 response to valid mixed-case Basic credentials. The packaging regression now runs the helper from that path using Node file URL conversion. Both APIs accept case-insensitive Basic scheme names. Seven local regression tests passed after correction. The traceability table now identifies assignment as R02 and ETA as R03.

## Stage 2 platform verification

The working tree based on `5d01a3f798111fbfe139bce7f89485e73f192b25` exercised disposable SQLite and SQL Server LocalDB exports against PostgreSQL 17.12 and PostGIS 3.7.0. The EF fixture passed on both legacy providers. The PostgreSQL harness exercised an empty migration, repeated migration, snapshot import, restore into a separate database, rollback fencing after writes and an indexed radius query on 12,000 synthetic drivers. Two orders competing for one driver produced one committed offer and one pending order. Injecting an event-write failure rolled back the assignment.

An HTTP regression reproduced a missing telemetry latitude being accepted as zero. Required payload fields now distinguish omitted coordinates from valid zero coordinates. The SQL Server snapshot passed the canonical API suite, including source-row reconciliation. An earlier migration timed out under concurrent build load. Sequential reruns passed. The packaged dashboard subsequently passed provider-backed reads, order creation and outage recovery at widths of 390, 768 and 1440 pixels. A same-origin request initially returned HTTP 403 on the standalone host. Comparing the browser origin against the original Host authority corrected it.

The recovered distance-only dispatcher selected the closer driver on a fixture where both legacy implementations selected the higher-scoring driver. The canonical API now uses the ASP.NET weighted formula and considers every eligible driver. Eleven fixtures verify eligibility, manual selection, a driver beyond 50 km, tie-breaking, midpoint rounding, near-equal scores, two-leg ETA and safe pending orders. The ASP.NET identifier and rounding rules govern the two cases where JavaScript differs. Radius filters remain available for map queries.

A replay after fresh telemetry initially turned a rejected dispatch into an offer. Durable conflict receipts now preserve the original HTTP status and body. A new request key permits reconsideration. Injected infrastructure failures roll back and can be retried with the original key. A second rollback defect allowed direct database changes to escape detection. Provider triggers now record writes after import and refuse writes after a successful fence.

Local verification used real SQLite, SQL Server LocalDB and PostgreSQL connections. Both source snapshots retained a completed order, linked driver, asymmetric coordinates and UTC delivery timestamp. The canonical suite exercised create, offer, accept, reject, expire, pickup, complete, fail and cancel, plus actor-scoped duplicates, event replay and isolated synthetic import. Edge exercised the standalone package at 390, 768 and 1440 pixels. The outage case deliberately interrupts a dashboard request. Assignment quality on operational deliveries and production throughput remain unmeasured.

On checkpoint `2ff8814`, four hosted checks passed. The Windows EF build selected SDK 11.0.100 and failed while matching static web asset endpoints. The PostgreSQL job was skipped. The repository now selects the verified .NET 8 SDK feature band before building.

[Run 48581936729](https://github.com/kashifqamarsufi/nexus/actions/runs/48581936729) passed all six jobs at `3759dc9`, including PostgreSQL/PostGIS. The subsequent hygiene commit left application sources unchanged.

Additional PostgreSQL checks reproduced stale assignment times and ETAs on rejection and expiry, missing pending-order alerts, mutable outcomes and the absence of an automatic dispatch pause. The API now clears the active assignment on return to pending and records blocked dispatch and alert resolution in the transactional event stream. Migration `202612230001_DispatchSafeguards` protects outcomes and allows automatic offers to pause while eligible manual assignment remains available. The LocalDB import rerun passed these checks and all eleven assignment cases.

## Stage 3 — deterministic simulation

Both snapshot sources reproduced stale pending assignments on import and upgrade. The pending integrity migration archives the previous driver, ETA and assignment timestamp, clears only pending assignments and adds a constraint. Imports retain their original source rows.

Build with `dotnet build server/Nexus.Api`. Configure the same disposable PostgreSQL/PostGIS cluster as the provider suite, with PGHOST set to 127.0.0.1. Run `python -B simulation/test_scenarios.py` and `python -B simulation/test_api.py`. To export a new private manifest, run `python -B simulation/runner.py OUTPUT --seed 17 --split train` with an unused path outside Git. Use Python 3.11 for the reference run. Each evaluation creates and drops a separate synthetic database.

The v1 generator fixes eight one-driver scenarios before dispatch. UTC seconds and queue insertion sequence order events. GPS starts with staffed shifts and stops at shift end. Availability follows the API's five-minute freshness rule. A stray opening ping in the original shortage fixture permitted one extra assignment. The corrected zero-length shift emits no ping. Unserved orders remain pending unless a recovery event schedules a retry. Route durations use a degraded 30 km/h spherical estimate. This fixture measures lifecycle behavior, not road network accuracy or fleet capacity.

Reports replace generated order IDs with scenario codes and use scheduled times in place of server response and storage timestamps. The synthetic clock governs GPS freshness, offer deadlines and event occurrence. SHA-256 covers sorted compact JSON. Inputs and reports have separate digests. Training and validation start 30 days apart with eight-day observation windows. The runner refuses the test split. Only the selected driver's terminal result is labeled.

Seed 17 reproduced the training report on independent databases. Both training and validation had 10 delivered, 1 failed and 9 pending out of 20 arrivals. Mean arrival-to-completion time over delivered orders was 244.0 and 259.2 seconds respectively. These are synthetic baseline results.
