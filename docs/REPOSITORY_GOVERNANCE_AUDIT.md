# Repository governance baseline

The audit covers all 12 commits reachable from `32d7592e0bd59c842c0a59441326609de9c566bf` before the governance change. The clean local branch fast-forwarded from Stage 1 revision `2c2269421b0ff86fcdc5412922d58c1726cbc98f` through four owner updates affecting README.md and SECURITY.md.

## Attribution

GitHub identifies kashifqamarsufi (account 138368080) as repository owner. The local Git HTTPS credential and connected GitHub account authenticated as that account. Commit identities describe recorded contributions. Push authorization comes from the authenticated credential.

| Reachable commits, newest first | Recorded author and committer | GitHub verification |
| --- | --- | --- |
| 32d7592e0bd59c842c0a59441326609de9c566bf, 688bf0e1f3c41d677972387c6d9a36b0d1747f59, 659df950d91d23eac55d6da3c4b5411a560d0be3, f256cef79e0d404f266af06ed7f19579a1556b4b, c204f031087784d9b849412911568b934e58166a | Author kashifqamarsufi with the owner-associated numeric no-reply address. Committer GitHub with noreply@github.com. | Verified, valid |
| 2c2269421b0ff86fcdc5412922d58c1726cbc98f, 35c42fde73eb63264224f738b608017f814a5853, 34100ad9e6969f6eff973e2c19f6644604639a7b, 0b72a12d81016018870f2d54419397c6edbe9190, b8d597e5678f0c4e23cbd6197822b3c7122322c4, e00ede3d54c7c4c249105dd1bd9373cfd3a81f12 | Both identities are Codex with codex@localhost.invalid. GitHub returned no linked contributor for either field. | Unsigned |
| e35efa0a74eb359204b63c422cd1ecce0fcd853c | Both identities use the historical alias Buzzzer and the same personal email. GitHub links both to the owner. The original commit preserves the exact address. | Unsigned |

No promotional attribution trailers appeared in the audited messages. Local Git reported signature status N throughout this checkout. The verified results in the table come from GitHub's commit verification endpoint. Retain the original SHAs and their CI evidence. Use the confirmed repository-local identity prospectively.

## Protection review

At inspection the public repository's default branch was nexus/research-validation. Both main and nexus/research-validation reported protected=false, empty effective rules and no classic protection. The repository ruleset query including inherited rules returned zero. The Actions workflow ran checks on the development branch, with no branch rule requiring them for merge. GitHub secret scanning and push protection were enabled. Dependabot security updates were disabled.

For owner consideration, protect both branches against deletion and force pushes. Require passing packaging checks on Ubuntu and Windows, client-browser, ef-provider and next-production on proposed merges. Route material architecture changes through owner review, and reserve deployment and release approval for the owner. Retain secret scanning and push protection. Observe the current workflow triggers when enabling required checks. Administrative changes require explicit approval.
