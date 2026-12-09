# NEXUS engineering continuity

Kashif Qamar Sufi (`kashifqamarsufi`) is the founder, project owner and principal maintainer. The owner controls product direction, architecture, implementation scope, stage gates, intellectual property, licensing, disclosure, repository administration, expenditure, releases and production deployment. Engineering tools act under delegated authority. Each stage requires explicit owner authorization. Stage 1 has reached review. Stage 2 requires a separate decision.

## Start each session

Read this file, the current `docs/PROGRESS.md` ledger, the relevant row in `docs/REQUIREMENTS_TRACEABILITY.md`, the private Master Technical Blueprint v2.0 and the applicable gate in `docs/STAGED_IMPLEMENTATION_PLAN.md`. Confirm the authorized stage, branch, latest verified SHA, remote head, dirty paths and environment. Preserve owner changes. Keep both baseline implementations until their replacements pass the same contract fixtures.

## Verify each change

Define measurable acceptance checks and reproduce the defect when applicable. Implement one coherent change, review every affected file and run focused unit, integration, provider, contract, end-to-end and applicable prior-stage regressions. Check mathematical correctness, research methods, dependencies, security and privacy. Compare with the verified baseline, investigate the first divergent result, correct regressions and retest. Preserve failed experiments, seeds, exit statuses and historical evidence. Record decisions, results, limitations and blockers in the ledger. Identify simulated and independently reproduced results. Review the cumulative diff before committing. Stop at each stage gate.

## Commit and publish

Use the owner's confirmed repository-local name and verified GitHub-associated email for authorized maintainer commits. Before every commit inspect effective author and committer identities, identity overrides and signing configuration. Preserve actual contribution provenance. When personal authorship or signing is required, prepare the changes for the owner. Use concise, technically meaningful commit subjects and conventional prefixes where appropriate. Preserve third-party attribution, licensing and research provenance. Keep promotional trailers, prompt transcripts and tool branding out of project materials.

Consult `SECURITY.md` before handling logs or databases. Review staged and untracked paths, the complete outgoing diff and newly reachable history before each public push. Protect private founder materials, designated scoring rules, strategies, telemetry, customer data, credentials, infrastructure settings and unpublished research. Maintain ignore rules and secret scanning. Seek owner approval for sensitive publication and propose private boundaries for sensitive functionality.

Before every push verify the authenticated Git account and the push URL for `https://github.com/kashifqamarsufi/nexus`. Publish only reviewed, authorized changes to `nexus/research-validation`. Verify the exact remote SHA and applicable Actions jobs. Diagnose failures, correct, retest and verify the resulting revision. Preserve main, unrelated branches and historical verification records.

## Reserved decisions

Changes to repository administration, visibility, protections, permissions, licensing, external data sharing, paid infrastructure and production releases require owner approval. Use trusted, reproducible project-level dependencies and least-privilege integrations. Verify local credentials separately from connector identities.

Published history corrections require separate authorization. Inventory and back up the original history, map old and proposed SHAs, compare source trees, update engineering references and run applicable regressions and fresh CI. Obtain explicit approval before replacing published history. Attribute verification to the revision actually tested.
