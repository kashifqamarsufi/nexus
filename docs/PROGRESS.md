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
