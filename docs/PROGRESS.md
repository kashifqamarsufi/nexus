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

## Stage 4 — synthetic ETA and location memory

A driver remained eligible at shift end while the last GPS fix was fresh. The synthetic host now records shift changes, invalidates old pings and preserves in-flight reservations. The original seed-17 report remained unchanged. A separate ETA fixture replayed 24 selected training traces through the canonical API using four driver accounts and checked acceptance-to-completion times against the outbox.

`eta-grid-1` estimates seconds from offer acceptance through handoff. A 150 m orthogonal synthetic street grid supplies both legs. Router loss uses an explicitly degraded spherical estimate. Readiness can overlap inbound travel. Parking, walking, access and handoff follow arrival at the curb. A missing parking boundary leaves both adjoining component labels unknown.

Seed 4711 generates 384 fitting, 96 interval calibration, 128 validation and 160 test rows in separate ten-day windows spaced twelve days apart. Each later window reserves distinct new sites alongside recurring ones. Only fitting observations available before prediction contribute to location memory. The 60-day history uses 30-day half-life weights, context and confidence records, clipped durations and shrinkage from site to zone to global median. Location identifiers are synthetic. No live location history is accepted.

From `mini-services/ml-engine`, use Python 3.11 in an isolated environment and install `requirements.txt`. Set OPENBLAS_NUM_THREADS and OMP_NUM_THREADS to 1. Use fresh private paths for both output files.

```sh
python -B test_eta.py
python -B test_inference.py
python -B test_replay.py
python -B experiment.py SELECTION.json
python -B experiment.py SELECTION.json --evaluate RESULTS.json
python -m uvicorn service:app --host 127.0.0.1
```

The replay test needs the built API and disposable loopback cluster. The read-only research endpoint `POST /v1/eta` accepts synthetic snapshots after validation. It returns seconds, a split-conformal 90% interval, model provenance, routing source and memory support. The canonical dispatcher retains its deterministic ETA and write authority.

Validation MAE selected linear residual regression with memory (123.31 s) ahead of the depth-three XGBoost memory candidate (125.89 s). The frozen test comparison used predicted minus actual for bias. All errors below are seconds.

| Model | MAE | RMSE | Median absolute | p90 absolute | Bias | Coverage |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Route only | 477.32 | 518.71 | 443.5 | 786.2 | -477.32 | 91.88% |
| Historical median | 170.12 | 226.93 | 133.0 | 387.4 | -66.32 | 91.88% |
| Linear | 142.71 | 179.25 | 114.5 | 289.9 | -9.91 | 90.63% |
| Linear with memory | 141.19 | 182.55 | 107.0 | 316.3 | -29.68 | 90.00% |
| XGBoost | 148.70 | 190.97 | 122.5 | 331.1 | -15.35 | 88.13% |
| XGBoost with memory | 147.59 | 188.22 | 121.5 | 316.6 | -19.98 | 88.13% |

Memory reduced linear MAE on 102 deliveries to previously seen sites from 144.62 to 131.57 s and increased it on 36 deliveries to unseen sites from 163.39 to 190.56 s. The other 22 lacked site information. Aggregate coverage masks 42.31% coverage on outliers. No real-world accuracy or deployment conclusion follows. Future model changes require fresh holdouts.

## Stage 5 — paired synthetic fleet trials

Use the Stage 4 Python environment, disposable loopback test cluster and built API. PostgreSQL now requires the bundled `btree_gist` extension for mutually exclusive driver trips. Only the simulation host exposes `POST /v1/simulation/fleet`. The API checks current state, timing, inventory, operator overrides and the pause control. A single transaction commits all stops, decisions, events and the request receipt. No optimizer writes to the operational database.

Run the following from `mini-services/ml-engine` with OMP_NUM_THREADS and OPENBLAS_NUM_THREADS set to 1. Use new private output paths outside Git.

```sh
python -B test_fleet.py
python -B test_reserve.py
python -B fleet_experiment.py SELECTION.json
python -B fleet_experiment.py SELECTION.json --evaluate REPORT_DIRECTORY
```

Fleet v1 uses a synthetic corridor of 100 m street segments, three heterogeneous drivers, two active stock pools and five simultaneous orders. Each seed denotes a successive independent shift scenario. Training, calibration, validation and test use 160, 64, 64 and 80 disjoint seeds beginning at 10000, 20000, 30000 and 40000. All policies see the same inputs and keyed disturbances. Planning repeats at 0, 300 and 600 seconds, with refreshed GPS assumed for reachable drivers. Picked-up trips remain locked. Each batch has one common pickup and up to four ordered drops.

The cost in equivalent seconds sums predicted travel, readiness wait and service, twice soft lateness, 1200 times failure probability, 300 for changing drivers and 45 per prior workload unit per order. Leaving an order pending costs 2400 or 7200 for priority. Replanning retains feasible proposals within 120 seconds of the new cost. Strict deadlines and shifts use 12 seconds per segment plus the generator's maximum service of 120 seconds per stop. Cold or unavailable estimates use this service bound and a scenario risk assumption of 0.25. Stage 4 ETA predictions are excluded from feasibility decisions.

Minimum-cost matching with unserved columns seeds a bounded search over feasible trip permutations and nonoverlapping route sets. Shared inventory is rechecked after matching. Pooling must beat the combined separate-trip costs. The online search checks a 250 ms deadline and falls back to feasible greedy assignment. This is not a total response-time guarantee. Wall timing initially changed the training sample from 615 to 620 attempts. Offline comparisons now use a fixed 30000-node budget with the same fallback. Two local executions reproduced all four policy traces byte for byte.

Only selected attempts receive labels. The synthetic collection policy alternates weighted and joint dispatch. Rejections count toward failure risk and have no travel label. Of 620 attempts, 118 were rejected or failed. Calibration fits a sigmoid per candidate. Selection minimizes validation Brier score among candidates with ten-bin calibration error at most 0.08, and validation MAE for incremental cost. Calibrated logistic regression and depth-two XGBoost cost regression won. Test Brier was 0.1824 with calibration error 0.0763. Test cost MAE was 7.89 s versus 7.72 s for linear regression. Selection was unchanged.

| Policy | On time | Completed | Failed | Unserved | km | Estimated kg CO2e | Completed per scheduled driver-hour | Driver loads |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| Nearest | 57.00% | 59.75% | 44 | 117 | 317.0 | 40.72 | 2.08 | 100 / 95 / 88 |
| Weighted | 57.00% | 60.25% | 43 | 116 | 337.1 | 43.18 | 2.09 | 100 / 101 / 83 |
| Greedy cost | 58.50% | 61.50% | 41 | 113 | 311.2 | 41.90 | 2.14 | 101 / 103 / 83 |
| Joint | 65.25% | 66.00% | 40 | 96 | 245.2 | 35.38 | 2.29 | 65 / 103 / 136 |

Both rates use all 400 arrivals. Loads count accepted stops including failures. Joint dispatch used 84 pooled trips and concentrated work on the larger van. No hard violations were recorded. The weighted comparator applies the legacy scoring terms to eligible corridor distances. Offline outcomes come from the synthetic simulator. Separate PostgreSQL tests validate the API boundary. These observations cannot establish causal or field benefits.

Carbon uses simulated vehicle-km once per trip, including pickup approach. Fleet v1 assumes hypothetical direct-use factors of zero for a pedal bicycle and 200 g CO2e/km for a van, with a ±30% van sensitivity range. These are illustrative scenario parameters, not measured emissions or official accounting factors. Manufacturing, depot returns and upstream energy are excluded.

## Stage 6 · M2 / R05 synthetic demand and repositioning

Run in `mini-services/ml-engine` with the pinned Stage 4 environment and one OpenMP and OpenBLAS thread. Use fresh output paths.

```sh
python -B test_demand.py
python -B demand_experiment.py selection.json
python -B demand_experiment.py selection.json --evaluate evaluation.json
```

Corridor v1 uses four pickup zones centred at street nodes 0, 8, 16 and 24 (100 m each). Nearest centre wins with ties west. Seed 6107 generates half-hour UTC arrivals from Monday 6 January 2025. Lunch and evening peaks change location after day 30. Weekends, an overnight trough, a sparse fourth zone, outages and delayed completeness vary by bucket. Each unique arrival counts once regardless of subsequent rejection, cancellation or fulfilment. Missing targets are excluded with counts, never filled as zero. The simulator retains underlying arrivals during outages.

Forecasts use only completed buckets available at the origin. Features cover prior counts, six-slot means, day history, adjacent zones, calendar position and prior-day slots. No external feeds. Fit direct counts for the next 1, 2 and 4 slots. Last and rolling rates scale by horizon. Seasonal sums the corresponding previous-day slots with rolling fallback. Poisson uses training-only scaling and L2 regularization. XGBoost uses Poisson loss, depth 3 and 50 rounds. An all-zero training history skips learned fits.

Days 0–20, 21–27, 28–34 and 35–41 define training, calibration, validation and final replay. Day 0 supplies history. Exclude the last six origins of each period for four-slot outcomes and two-slot reporting delay. Fixed models advance every half hour with newly available history. Freeze by validation MAE, then deviance and name. Verify source, dependency, data and selection fingerprints before generating test events. Intervals use the finite-sample 90% absolute calibration residual quantile with a zero lower bound. Coverage is empirical under temporal dependence. WAPE is undefined at zero total demand. Deviance floors the log denominator at 1e-9. Reports retain zone, day and peak slices.

Final synthetic MAE in arrivals per zone. XGBoost won validation at each horizon. Missing labels excluded from 1,320 zone origins per horizon numbered 26, 51 and 99 respectively.

| Minutes | Last | Seasonal | Rolling | Poisson | XGBoost | Selected WAPE | Deviance | Coverage | Peak coverage |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 30 | 0.8292 | 0.6864 | 0.9689 | 0.7460 | 0.6788 | 75.59% | 0.991 | 89.88% | 67.69% |
| 60 | 1.6612 | 1.0837 | 1.8171 | 1.2254 | 1.0826 | 60.57% | 1.268 | 89.60% | 69.21% |
| 120 | 3.4848 | 1.5932 | 3.5603 | 2.0699 | 1.6740 | 47.06% | 1.494 | 91.40% | 77.23% |

Seasonal won 120-minute test MAE. Exploratory paired day bootstrap intervals for XGBoost minus seasonal MAE include zero at every horizon (4,000 resamples of seven days with seed 6107). Peak coverage falls short and sparse-zone 30-minute WAPE reached 220%. No model promotion.

Each policy sees the same 1,198 arrivals including 52 cancellations. Four unit-capacity driver profiles reset each eight-hour shift. Stage 5 fixed-work dispatch checks one arrival at a time with a 15-minute deadline and deterministic service bound. Rejections and exogenous unserved marks remove service opportunities. There is no retry queue. Moves require fresh positions, consent, available shift time and a one-window cooldown. The constrained policy uses the 30-minute lower interval bound, local free supply and travel in five-minute units. It protects source supply. Busy drivers stay committed.

| Policy | Served | Unserved | Pickup wait (s) | Empty km | Service utilization | Moves | Loads |
| --- | --- | --- | --- | --- | --- | --- | --- |
| None | 1033 | 113 | 54.51 | 469.2 | 9.15% | 0 | 265/265/253/250 |
| Demand only | 1032 | 114 | 55.02 | 821.1 | 9.17% | 330 | 261/259/258/254 |
| Constrained | 1032 | 114 | 52.72 | 497.3 | 9.07% | 47 | 263/266/250/253 |

Wait averages served approaches. Empty travel includes approach and relocation. Utilization includes service trips over scheduled time. All safety checks passed. Constrained moves increased empty distance and served one fewer order than staying put. The synthetic result gives no basis for operational activation. No production data, writes or UI changes.

Two local reports matched byte for byte. Dataset SHA-256 `77a13ff7e1edd7fcb4f5d03e9330eec3f3a7e248ed224a4b45cdcd3a0aa48b3b`. The source and selection fingerprints are in the generated manifest.

### Historical refits for M2 / R05

Run `python -B demand_validation.py selection.json history.json` after freezing selection. The original run advanced features with a single training cutoff. This diagnostic refits each horizon at day 7, 14 and 21 using expanding history from day 1, recalibrates on the next week and validates from day 14, 21 and 28 respectively. Each phase omits six trailing half-hour origins and checks label availability. The last fold must reproduce the original validation scores. These folds reuse development history and provide no new independent test period.

| Minutes | Pooled XGBoost MAE | Seasonal MAE | Overall coverage | Peak coverage | Off-peak coverage | Sparse zone WAPE |
| --- | --- | --- | --- | --- | --- | --- |
| 30 | 0.6652 | 0.7477 | 90.21% | 71.90% | 96.57% | 291.04% |
| 60 | 1.0878 | 1.1903 | 89.18% | 71.88% | 95.28% | 269.19% |
| 120 | 1.7909 | 1.9092 | 89.09% | 74.69% | 94.28% | 229.61% |

Pooled results weight observed origins equally. In all nine fits the peak calibration error's 90th percentile exceeded the global interval radius. At 30 minutes, 204 peak counts exceeded the upper limit and 77 fell below the lower limit. In zone 3, 914 of 965 observed windows were empty. Predictions on those windows contributed 104.1 of 148.4 absolute count errors against only 51 arrivals. This explains the high WAPE despite low MAE. The frozen future report reproduced byte for byte, including the seasonal advantage at 120 minutes and the lack of a completion gain from repositioning. No thresholds or policies changed.

## Stage 7 · M4 / R06 incident replay

Run from `mini-services/ml-engine` in the pinned research environment. The provider check requires the disposable loopback PostgreSQL fixture and compiled canonical API used by `test_reserve.py`.

```sh
python -B test_anomaly.py
python -B test_anomaly_api.py
python -B anomaly_experiment.py incident-selection.json
python -B anomaly_experiment.py incident-selection.json --evaluate incident-report.json
```

`POST /v1/anomaly/evaluate` evaluates only supplied synthetic objects in an isolated replay. Events identify order, driver, zone, source, UTC occurrence and receipt seconds. The caller supplies route revision and map-matched progress in metres. The service reads no stored objects and cannot mutate operational state. A disposable provider test replays seven authenticated outbox observations using the captured request clock and explicit fixture accuracy. Real GPS accuracy and route projections require independent sources.

Rules v1 uses configurable simulation assumptions. Three missed 30-second pings allow 90 seconds of freshness. Missing, offline, inaccurate (>20 m), stale or implausible (>55 m/s plus position error) observations break movement continuity. A five-minute stop within 25 m exceeds the nominal noise radius. Exclude pauses, pickup waits and detours. Direction requires four decreasing observations on one route revision, at least 120 m reverse progress and 60 m displacement. These distances exceed nominal jitter.

SLA warnings compare ETA plus margin to remaining time. Use the supplied deterministic bound if either input is missing, otherwise abstain until expiry. Vendor waiting requires observed arrival and confirmed unreadiness for 600 seconds or longer if the historical p90 is higher. Require at least 30 prior samples and a snapshot within 30 days before arrival. Failure clusters require three distinct failures, ten or more completed or failed deliveries and a 30% failure share in 30 minutes. This floor excludes isolated low-volume failures. Rate recovery uses 75% of the trigger.

Episodes correlate by category and order or zone. Two clear observations normally resolve an episode. Terminal state or expiry of all failures closes it immediately. A 120-second cooldown limits repeated openings. Replay-local acknowledgement and transitions retain actor, time and evidence. Recommendations are advisory only.

Seed 7109 gives 12 repetitions of 15 isolated scenarios per chronological simulation partition. Freeze rules, code and development and validation results before opening the future split. Match the first alert of the same category and object during each labelled interval. Extra openings count as false alerts. Recovery means a matched episode closed from the labelled end through 180 seconds later. Severity compares the highest observed level with injected severity. Labels describe scripted disruptions, not verified real-world harm.

| Category | Labels | Alerts | False | Missed | Precision | Recall | F1 | Mean delay (s) | Severity agreement |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Stall | 24 | 31 | 7 | 0 | .774 | 1 | .873 | 272.8 | 100% |
| SLA risk | 24 | 27 | 9 | 6 | .667 | .750 | .706 | 2.2 | 100% |
| Direction | 12 | 9 | 0 | 3 | 1 | .750 | .857 | 62.4 | 100% |
| Vendor | 12 | 7 | 0 | 5 | 1 | .583 | .737 | 602.9 | 100% |
| Cluster | 12 | 12 | 2 | 2 | .833 | .833 | .833 | 39.5 | 50% |
| Telemetry quality | 12 | 12 | 0 | 0 | 1 | 1 | 1 | 33.2 | 100% |

Across 1,256 synthetic delivery objects, 98 alerts included 18 false and zero duplicate alerts. All 80 matches resolved within the recovery criterion. Delay starts at injection, which can follow the last movement observation by one sampling interval. Unmarked traffic, conservative ETA bounds and coincidental failures produced false positives. Short or unobserved vendor waits, slow reverse movement, absent ETA inputs and subthreshold outbreaks caused misses. Cluster severity labels reflect affected counts while rules use the failure fraction. The small synthetic sample cannot establish operational calibration or justify learned incident classification.
