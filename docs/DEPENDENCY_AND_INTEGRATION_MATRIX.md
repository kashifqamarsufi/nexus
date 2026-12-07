# Dependency and integration ledger

| Tool / observed version | Acquisition and stage | Verification, resource and exposure |
|---|---|---|
| Git 2.56.1.windows.1 | Existing CLI, all stages | Cloned both heads and inspected history. No hosting changes or fee. |
| Node 24.22.3, npm 11.6.2 | Bundled Node, npm tarball from official registry into temp, Stage 0 | Client lock restore installed 336 packages with scripts disabled. Registry and local disk required. |
| Bun 1.3.4 | Official Windows x64 release archive in temp, Stage 0 | Version and frozen install verified, 823 packages. Lifecycle hooks disabled during restore. |
| Next 16.1.3, Prisma/client 6.19.2, TypeScript 5.9.3, Vite 8.0.3 | Project locks, Stage 0 | See build ledger. Separate root and client locks. No dependency upgrades in source. |
| .NET SDK 8.0.428, EF SQL Server 8.0.11 (declared) | Microsoft dotnet-install with local InstallDir, Stage 0 | SDK version verified. SDK archive about 285 MB compressed. Restore uses NuGet. First CLI invocation reported installing an ASP.NET development certificate. |
| SQL Server LocalDB | Baseline EF startup dependency | No instance verified. Requires Windows installation if unavailable. Use an isolated local catalog for any seeding. |
| Python, Playwright and Edge | Bundled Python/Playwright and installed Edge, Stage 0 | DOCX extraction and offline browser smoke. No cloud account needed. |
| PostgreSQL/PostGIS, Npgsql, Compose | Proposed Stage 2 | Budget disk for database and backups; verify migration and spatial index before cutover. |
| FastAPI, scikit-learn, optional XGBoost/OR-Tools | Proposed Stages 3–7 | Pin after CPU compatibility checks; cap threads/solver time and retain simple baselines. No models installed for this audit. |
| GitHub CLI/MCP, Context7, DevTools, Figma | Optional | Git CLI and browser/official docs cover Stage 0. No new plugin required. Review scopes and external design sharing if later needed. |
| Supabase, Railway, Vercel, Sentry | Optional Stage 11 | Hosting, telemetry and metered services require privacy/cost review and owner approval. No account or service provisioned. |

Installation references: [Bun](https://bun.sh/docs/installation), [Microsoft .NET](https://learn.microsoft.com/en-us/dotnet/core/install/windows), [npm clean install](https://docs.npmjs.com/cli/v11/commands/npm-ci/). Versions above describe this audit. Review compatibility and advisories again before any pilot.

Caddy 2.11.9 was installed as a portable temporary binary from the upstream GitHub release. SHA-256 matched the release asset digest. Offline configuration validation succeeded with redundant forwarded-header warnings. The dynamic upstream remains a design risk.

The fresh lockfile and NuGet checks are in [the dependency advisory inventory](evidence/DEPENDENCY_ADVISORIES.md). Each high or critical GHSA is matched to installed versions, dependency role, published upgrade candidates and targeted regression checks.
