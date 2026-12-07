# Final Stage 0 verification

## Scope and chain of evidence

The application revision is c204f031087784d9b849412911568b934e58166a. The local and GitHub main and portfolio heads both matched their original hashes at the pre-publication check. The initially clean local audit checkpoint added exactly 17 files, all documentation except one browser observation script. The review compared its parent, complete path list and contents, the 197-file baseline tree, the original repository blueprint and both branch READMEs. The privately supplied specifications and execution directive matched the original audit fingerprints. Their detailed reconciliation remains local.

The publication history starts at the already-hosted application baseline. A separate local branch preserves the first audit checkpoint. The public branch contains no founder-document attachment, private section comparison, raw execution logs, database, generated dependency tree, browser image or build output. Refer to BASELINE.md for first-run outcomes and the independent ledger below for the final run.

## Review and corrections

| Reviewed file or group | Prior result or issue | Correction and acceptance check |
|---|---|---|
| AGENTS.md, SECURITY.md | Stage authorization and privacy rules existed. | Reviewed against the owner gate and both API surfaces. Publication uses a single explicit ref and a sanitized descendant of the hosted baseline. |
| TECHNICAL_AUDIT.md | Earlier text combined repository evidence with confidential design review. The simulator toggle was documented but a separate feed fabricated events while marked live. | Kept the private reconciliation local. Re-read both feed effects, default state and timers, KPI trends, heatmap mapping, load formula and data stores. Added the independent feed finding. |
| REQUIREMENTS_TRACEABILITY.md | R01 used the broader term CRUD. R04 could imply the schema contained only one model. | Checked both order handlers and Prisma model declarations. Narrowed to order creation/listing and the closest related historical record. Matched the unique R01–R17 IDs with the authorized specification. |
| RESEARCH_METHODOLOGY.md, ML_ARCHITECTURE.md | Proposed models and evaluation criteria. | Reconciled all four targets, scoring versus decision policy, temporal holdouts, uncertainty, selection bias and rollback. No model performance verified. |
| DATA_INGESTION_SPEC.md, FRONTEND_DESIGN_SPEC.md | Future adapter and UI designs. | Checked observation provenance, missingness, replay, operator/driver/customer workflows and labels against schemas and both frontend trees. Browser data below are fixture results. |
| adr/0001-platform-ownership.md | Proposed consolidation after parity. | Rechecked Vite proxy, root handlers, SQL providers and startup behavior. Cutover remains prospective. |
| STAGED_IMPLEMENTATION_PLAN.md, TEST_AND_VALIDATION_PLAN.md | Stages were present, but several Stage 1 gates lacked a concrete command. | Added proposed targeted commands, outcomes for each repair and CI expectations. Verified stage IDs 0–14 and distinguished future test scripts from commands present today. |
| LOCAL_ENVIRONMENT.md, DEPENDENCY_AND_INTEGRATION_MATRIX.md | Original machine/tool inventory. | Retained dated first-run values. Fresh restore, process results, advisory comparison and sampled resource ranges belong to this run. |
| KNOWN_ISSUES.md, PROGRESS.md | Initially relative to the first observation. | Distinguish compile, type check, post-build packaging, startup and observed dependency limits. Preserve later-stage ownership. |
| evidence/BASELINE.md, evidence/browser-baseline.cjs | First report and browser fixture. | Historical commands are preserved, private fingerprints omitted from publication. Reran the same browser harness at three widths. Exit zero describes the observer, including when the application crashes. |

## Additional checks and limitations

The pure TypeScript scorer and its returned ETA expression were evaluated from the actual baseline source. A valid colocated nonzero point yielded 8 minutes. A point more than 20 km away yielded 3. Two colocated cases with exactly zero latitude or longitude also yielded 3, the same as missing latitude. The zero-coordinate defect loses the proximity contribution; the driver remains in the candidate pool. Static C# inspection found nullable coordinate checks rather than the TypeScript truthiness check.

Assignment consistency was assessed from both read/write paths and an independent one-slot scheduling model. Across six possible two-consumer read/commit schedules, four overconsumed capacity when decisions used the earlier read. Checking capacity at commit time eliminated violations in that model. These are simulated schedules, not measured incident frequency or a database contention test. The baseline includes no cross-provider reservation regression. SQL Server execution remains dependent on LocalDB.

The static metrics review confirmed identical fallback success rates in the two KPI APIs. Both use created-today cohorts for completions and all-time pending counts for the percentage labeled missed revenue. The UI starts with placeholder metrics, reports constant comparison deltas, computes random warehouse load, and displays fixed district forecasts, confidence and derived trends. Simulated distance and carbon values have no route or emissions-factor provenance. The separately timed live feed can synthesize assignments and ETAs independently of the server simulation toggle.

Historical operations such as the first clone, SDK installation and branch creation describe one-time events. Their command results remain historical. The independent run uses the same installed tool versions with fresh frozen dependency installs. No Stage 1 application changes, operational data, production tests or learned-model benchmarks enter this comparison.

## Independent command ledger

Tool basenames below resolve to the versions in LOCAL_ENVIRONMENT.md and DEPENDENCY_AND_INTEGRATION_MATRIX.md. Source and client working directories are in a fresh Git archive. The database URL pointed only to file:./final.db. Paths to user profiles, local catalogs and temporary directories are omitted from public evidence. The initial restore used disabled lifecycle scripts, followed by explicit Prisma generation.

| Step | Command | Exit | Observed outcome |
|---|---|---:|---|
| archive | `git archive --format=zip --output=<scratch>/source.zip c204f031087784d9b849412911568b934e58166a` | 0 | Exported the full immutable Git revision. |
| extract | `tar -xf <scratch>/source.zip -C <scratch>/source` | 0 | 197 tracked files. |
| npm-ci | `npm ci --ignore-scripts --no-audit --no-fund` | 0 | 336 packages restored. |
| vite1 | `npm run build` | 0 | Production bundle generated. |
| vite2 | `npm run build` | 0 | All nine files matched build 1 and retained first-audit files by SHA-256. |
| client-lint | `npm run lint` | 1 | 9 errors, 1 warning. Two purity errors, six component-export errors, one unused type-only value, one map effect dependency warning. |
| browser | `node <checkout>/docs/evidence/browser-baseline.cjs` | 0 | Six observations. All three unavailable fixtures produced an empty body and filter error. Empty-success widths were 525, 779 and 1440 at viewports 390, 768 and 1440. |
| bun-install | `bun install --frozen-lockfile --ignore-scripts --network-concurrency 4` | 0 | 823 packages restored from root lock. |
| generate | `node node_modules/prisma/build/index.js generate` | 0 | Prisma Client generated. |
| tsc | `node node_modules/typescript/bin/tsc --noEmit --incremental false` | 2 | Five diagnostics in form.tsx, skeleton.tsx, Socket.IO example frontend and server, and simulate/route.ts. |
| root-lint | `bun run lint` | 1 | Two errors and 1190 warnings after client/dist was generated. |
| source-lint | `node node_modules/eslint/bin/eslint.js . --ignore-pattern client/dist/` | 0 | One warning excluding client/dist. |
| db-create | `node node_modules/prisma/build/index.js db push --skip-generate` | 1 | Schema engine error when fixture file was absent. |
| db-sync | `node node_modules/prisma/build/index.js db push --skip-generate` | 0 | Created an empty scratch SQLite file, then synced successfully. |
| seed | `bun prisma/seed.ts` | 0 | Seeded synthetic warehouse, driver, order and heatmap data. |
| assignment | `bun -e <call orders GET; select pending fixture; call assignment POST; assert success>` | 0 | Original handler returned HTTP 200, assigned state and ETA 8. |
| turbo | `bun run build` | 1 | Next compiled and generated pages. Bun rejected the post-build cp -r option. |
| webpack | `node node_modules/next/dist/bin/next build --webpack` | 0 | Bundle succeeded. Build log explicitly skipped validation of types. |
| dotnet-build | `dotnet build server/Nexus.Api/Nexus.Api.csproj --nologo` | 0 | Zero warnings and zero errors. |
| api-start | `dotnet bin/Debug/net8.0/Nexus.Api.dll --urls http://127.0.0.1:15289` | 3762504530 | LocalDB runtime missing, SQL provider error 52. Signed Windows process status -532462766. |
| socket | `node --experimental-strip-types examples/websocket/server.ts` | 1 | Missing socket.io package. |
| caddy | `caddy validate --config Caddyfile --adapter caddyfile` | 0 | Configuration validated with redundant-header warnings. |
| bun-audit | `bun audit --json` | 1 | 6 critical, 60 high, 43 moderate, 6 low entries. |
| npm-audit | `npm audit --json --registry=https://registry.npmjs.org --fetch-retries=0` | 1 | 1 critical, 8 high, 9 moderate, 1 low affected packages. |
| nuget | `dotnet list server/Nexus.Api/Nexus.Api.csproj package --vulnerable --include-transitive` | 0 | No known vulnerable packages reported, including transitives. |

The webpack server then returned HTTP 200 on /, /api, /api/drivers, /api/orders, /api/kpis, /api/alerts and /api/warehouses over loopback. The smoke-check command exited 0; only the audit server was stopped.

The historical panic log records an existing-file collision creating the Prisma junction. In two additional independent compiler invocations with clean .next output, the default compiler reached page generation. Both full package commands exited 1 at the same Bun cp -r packaging command. The second run retained the first output outside the source tree. This establishes a repeatable packaging failure in this toolchain. The original collision trigger remains undetermined. Neither compiler validated types because next.config.ts explicitly suppresses the check. The separate TypeScript process still exited 2.

The sequential verification runner sampled host-wide CPU, free RAM and both volumes at nominal five-second intervals (93 observations). Peak sampled CPU was 100.0%, minimum available RAM 3.55 GiB, minimum free scratch volume 17.14 GiB and repository volume 77.83 GiB. The second clean Next build had 5 additional resource samples. These are host observations, not application benchmarks. Each command recorded a separate log and exit-code checkpoint before advancing.

Vite path/hash manifest digest (SHA-256 over the ordered JSON map of relative Windows paths to file hashes) was 081bc0db69f4256ab075bcbf4189c306b86a53a4d0d201f439956e7a4d57ca99. The two independent manifests matched.

## Review gate

All 17 original deliverables were reviewed, R01–R17 and stages 0–14 were reconciled, and each observed defect has a stabilization or later implementation gate. The evidence supports a Stage 0 audit handoff. SQL Server runtime, real concurrent database reservations, hosted CI, real operational outcomes and model performance remain unverified. Stage 1 remains subject to separate owner authorization. The dependency advisory inventory records package-specific exposure, version candidates and regression checks.

## Cumulative publication manifest

- `AGENTS.md`
- `SECURITY.md`
- `docs/DATA_INGESTION_SPEC.md`
- `docs/DEPENDENCY_AND_INTEGRATION_MATRIX.md`
- `docs/FRONTEND_DESIGN_SPEC.md`
- `docs/KNOWN_ISSUES.md`
- `docs/LOCAL_ENVIRONMENT.md`
- `docs/ML_ARCHITECTURE.md`
- `docs/PROGRESS.md`
- `docs/REQUIREMENTS_TRACEABILITY.md`
- `docs/RESEARCH_METHODOLOGY.md`
- `docs/STAGED_IMPLEMENTATION_PLAN.md`
- `docs/TECHNICAL_AUDIT.md`
- `docs/TEST_AND_VALIDATION_PLAN.md`
- `docs/adr/0001-platform-ownership.md`
- `docs/evidence/BASELINE.md`
- `docs/evidence/DEPENDENCY_ADVISORIES.md`
- `docs/evidence/FINAL_VERIFICATION.md`
- `docs/evidence/browser-baseline.cjs`
