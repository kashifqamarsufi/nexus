# Stage 0 baseline evidence · 7 December 2026

Historical observations recorded in the first audit. Independent reruns are indexed in FINAL_VERIFICATION.md. The initially empty D-drive checkout contained no local work to preserve. An approved clone fetched two remote branches and three commits. Initial git status -sb returned only main...origin/main. No pre-existing audit branch. All execution below used a disposable export of c204f03 unless otherwise stated.

| Item | Immutable identity |
|---|---|
| Initial source | e35efa0a74eb359204b63c422cd1ecce0fcd853c |
| main, origin/main and local audit branch at creation | c204f031087784d9b849412911568b934e58166a |
| origin/portfolio/reproducibility-docs | c453df8ac2c8324ae531b98440caa100210a1876 |
| Original master Markdown Git blob | 1cce5885373dd76946eb65c30767846b29d0f1c7 |

git diff --name-status main origin/portfolio/reproducibility-docs returned only M README.md. All 197 tracked paths are identified by git ls-tree -r c204f03. The Next and Vite code share nine named domain components; three pairs are byte-identical. Source, manifests, seeds, original blueprint and branch README content were inventoried. No tracked test project, app test script, trained model or CI workflow was found. No CI run history or production service was verified.

## Commands and outcomes

Executable names below refer to the portable binaries in LOCAL_ENVIRONMENT and the dependency matrix. The export root is %TEMP%/nexus-stage0-c204f03/source. npm denotes node ../npm/package/bin/npm-cli.js relative to that root, or the same absolute CLI from client. Set DATABASE_URL=file:./stage0-audit.db for Prisma. Run the seed only against a newly created disposable fixture: it deletes existing rows.

| Working directory | Command | Exit | Observation |
|---|---|---:|---|
| Initial workspace | git ls-remote --heads https://github.com/kashifqamarsufi/nexus.git | 1 | Restricted network connection failed. |
| Initial workspace | git clone https://github.com/kashifqamarsufi/nexus.git . | 0 | Approved retrieval succeeded. |
| Checkout | git switch -c nexus/research-validation | 0 | Audit branch created at main. |
| Checkout | git check-ignore -v .env | 1 | Root environment file would not be ignored. |
| Checkout | git archive --format=zip --output=<scratch>/source.zip HEAD | 0 | Expanded archive to scratch/source. |
| client | npm ci --ignore-scripts --no-audit --no-fund | 0 | 336 dependencies installed from lock. Advisory scan not performed by this command. |
| client | npm run build | 0 | tsc -b and Vite bundled 1,713 modules. Repeated build exited 0; SHA-256 matched for all nine output files. |
| client | npm run lint | 1 | Nine errors and one warning. Includes random warehouse load in render, component-export rules, unused type-only value and map hook dependency. |
| root | bun install --frozen-lockfile --ignore-scripts --network-concurrency 8 | 0 | 823 packages installed. |
| root | node node_modules/prisma/build/index.js generate | 0 | Prisma Client 6.19.2 generated. |
| root | node node_modules/prisma/build/index.js db push --skip-generate | 1 | Generic schema engine error when disposable database file was absent. |
| root | python -c "import sqlite3; sqlite3.connect('prisma/stage0-audit.db').close()" then same db push | 0 | Pre-created empty fixture, schema sync succeeded. |
| root | bun prisma/seed.ts | 0 | Four warehouses, eight drivers, four orders, eight heatmap snapshots and settings. All synthetic. |
| root | bun run build | 1 | Default Turbopack failed creating Prisma client junction, Windows error 80 (file exists). |
| root | node node_modules/next/dist/bin/next build --webpack | 0 | Diagnostic build generated 11 pages/routes. Type checks suppressed in next.config.ts. This did not execute the package script's standalone copy steps. |
| root | node node_modules/typescript/bin/tsc --noEmit --incremental false | 2 | Five diagnostics: client form/skeleton React types, missing Socket.IO client/server and simulate route updates inferred as never[]. |
| root | bun run lint | 1 | Two errors and 1,190 warnings after client build; root lint traverses generated client/dist. |
| root | node node_modules/eslint/bin/eslint.js . --ignore-pattern client/dist/ | 0 | One warning in client/postcss.config.mjs. Client-specific lint still fails. |
| root | node node_modules/next/dist/bin/next start -H 127.0.0.1 -p 15483 | smoke command 0 | GET /, /api, /api/drivers, /api/orders, /api/kpis, /api/alerts and /api/warehouses each HTTP 200. Stopped private process after checks. |
| root | node --experimental-strip-types examples/websocket/server.ts | 1 | Cannot resolve socket.io. Neither socket.io nor socket.io-client resolves from root. |
| root | dotnet build server/Nexus.Api/Nexus.Api.csproj --nologo | 0 | Target net8.0, zero warnings and zero errors. |
| server/Nexus.Api | dotnet bin/Debug/net8.0/Nexus.Api.dll --urls http://127.0.0.1:15289 | -532462766 | Separate audit catalog on (localdb)\MSSQLLocalDB. SQL error 52: Local Database Runtime missing. Startup terminated before serving requests. |
| checkout | caddy validate --config D:/NEXUS/Caddyfile --adapter caddyfile | 0 | Configuration valid, redundant forwarded-header warnings. No proxy listener started. |
| client/dist | node D:/NEXUS/docs/evidence/browser-baseline.cjs | 0 | Harness completed six cases. The application failed all three 503 scenarios. See below. |

## Component observations

Direct Bun imports of the original Next GET handlers returned status 200 for KPIs, eight drivers and four orders. A POST to the actual assignment handler using a pending seeded order returned success, assigned state, baseEta 5 and mlEta 8. The query trace showed the separate driver update after the order transaction. This single request supplies no concurrency or predictive accuracy evidence.

Independent arithmetic check: node -e "for(const d of [0,10,20]){const w=.35*Math.max(0,100-5*d);console.log(d,w,Math.round(w/35*5+3))}" exited 0, returning (0,35,8), (10,17.5,6), (20,0,3). This is a formula evaluation.

| Vite fixture | 390 px | 768 px | 1440 px |
|---|---|---|---|
| HTTP 200, empty resource arrays and zero KPI fixture | body 624 characters, scroll width 525 | body 624 characters, scroll width 779 | body 624 characters, scroll width 1440 |
| HTTP 503 JSON on five initial reads | blank, filter error | blank, filter error | blank, filter error |

Offline external network requests were blocked in these browser fixtures. No live driver or customer data. The browser script reports observations; exit zero means execution completed. The blank-body result is a failed degraded-state check. Browser coverage excludes real SQL Server, tile network and real-time dispatch.

App unit/integration/concurrency suites: none found at baseline, zero project tests executed. Live ML accuracy, pilot readiness, load percentiles, hosted services, production data and CI remain unverified.

## Dependency advisories

Root bun audit exited 1, reporting 115 findings (6 critical, 60 high, 43 moderate and 6 low). These are registry matches on the locked dependency graph. The audit did not test reachability or exploitability. The reported Next.js Windows-hosting advisory is especially relevant to this host. Stage 1 should prioritize supported dependency versions, rerun the two lockfile checks independently and compare the same DB, build and browser fixtures before adopting upgrades. No automated fixes were applied.

dotnet list server/Nexus.Api/Nexus.Api.csproj package --vulnerable --include-transitive exited 0 and reported no vulnerable packages against its NuGet source at check time.

Client npm audit --json exited 1, reporting 19 affected packages (1 critical, 8 high, 9 moderate and 1 low). The explicit public-registry repeat returned the same counts and exit 1. npm and Bun group advisories differently, so the two totals should be interpreted separately.
