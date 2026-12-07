# High and critical dependency advisory inventory

7 December 2026. Bun returned 115 affected advisory/range entries, including six critical and 60 high. npm returned 19 affected package entries, including one critical and eight high. NuGet reported zero known vulnerable packages against its configured source. The table reconciles both JavaScript scans by GHSA, package and installed version. It contains 59 distinct advisory IDs across 21 package names. Reachability was not exercised.

The scope column uses the installed dependency graph. A runtime-graph dependency can still be build-time-only in actual use. Direct denotes a declared top-level edge. Candidate is the first published stable version above the installed version outside the listed advisory range in npm registry metadata. It is a per-advisory upgrade candidate. Select a release covering all advisories for that package, review peers, engine and native requirements, test, and rescan the resulting lockfile. A major change needs explicit API migration review. A 0.x minor update can also break compatibility.

| Package and installed version | Graph and relationship | Severity and advisory | Affected range | Published candidate |
|---|---|---|---|---|
| brace-expansion 1.1.12 | root transitive development graph | high [GHSA-3jxr-9vmj-r5cp](https://github.com/advisories/GHSA-3jxr-9vmj-r5cp) | <1.1.16 | 1.1.16 |
| brace-expansion 1.1.12 | root transitive development graph | high [GHSA-6j4f-fj2g-mc7p](https://github.com/advisories/GHSA-6j4f-fj2g-mc7p) | <1.1.19 | 1.1.19 |
| brace-expansion 1.1.12 | root transitive development graph | high [GHSA-mh99-v99m-4gvg](https://github.com/advisories/GHSA-mh99-v99m-4gvg) | <1.1.17 | 1.1.17 |
| brace-expansion 1.1.12 | root transitive development graph | high [GHSA-qhr7-859c-m2p7](https://github.com/advisories/GHSA-qhr7-859c-m2p7) | <1.1.20 | 1.1.20 |
| brace-expansion 1.1.12 | root transitive development graph | high [GHSA-rgw5-rvv9-x895](https://github.com/advisories/GHSA-rgw5-rvv9-x895) | <1.1.18 | 1.1.18 |
| brace-expansion 1.1.13 | client transitive development graph | high [GHSA-3jxr-9vmj-r5cp](https://github.com/advisories/GHSA-3jxr-9vmj-r5cp) | <1.1.16 | 1.1.16 |
| brace-expansion 1.1.13 | client transitive development graph | high [GHSA-6j4f-fj2g-mc7p](https://github.com/advisories/GHSA-6j4f-fj2g-mc7p) | <1.1.19 | 1.1.19 |
| brace-expansion 1.1.13 | client transitive development graph | high [GHSA-mh99-v99m-4gvg](https://github.com/advisories/GHSA-mh99-v99m-4gvg) | <1.1.17 | 1.1.17 |
| brace-expansion 1.1.13 | client transitive development graph | high [GHSA-qhr7-859c-m2p7](https://github.com/advisories/GHSA-qhr7-859c-m2p7) | <1.1.20 | 1.1.20 |
| brace-expansion 1.1.13 | client transitive development graph | high [GHSA-rgw5-rvv9-x895](https://github.com/advisories/GHSA-rgw5-rvv9-x895) | <1.1.18 | 1.1.18 |
| brace-expansion 2.0.2 | root transitive development graph | high [GHSA-3jxr-9vmj-r5cp](https://github.com/advisories/GHSA-3jxr-9vmj-r5cp) | >=2.0.0 <2.1.2 | 2.1.2 |
| brace-expansion 2.0.2 | root transitive development graph | high [GHSA-6j4f-fj2g-mc7p](https://github.com/advisories/GHSA-6j4f-fj2g-mc7p) | >=2.0.0 <2.1.5 | 2.1.5 |
| brace-expansion 2.0.2 | root transitive development graph | high [GHSA-mh99-v99m-4gvg](https://github.com/advisories/GHSA-mh99-v99m-4gvg) | >=2.0.0 <2.1.3 | 2.1.3 |
| brace-expansion 2.0.2 | root transitive development graph | high [GHSA-qhr7-859c-m2p7](https://github.com/advisories/GHSA-qhr7-859c-m2p7) | >=2.0.0 <2.1.6 | 2.1.6 |
| brace-expansion 2.0.2 | root transitive development graph | high [GHSA-rgw5-rvv9-x895](https://github.com/advisories/GHSA-rgw5-rvv9-x895) | >=2.0.0 <2.1.4 | 2.1.4 |
| brace-expansion 5.0.5 | client transitive development graph | high [GHSA-3jxr-9vmj-r5cp](https://github.com/advisories/GHSA-3jxr-9vmj-r5cp) | >=3.0.0 <5.0.7 | 5.0.7 |
| brace-expansion 5.0.5 | client transitive development graph | high [GHSA-6j4f-fj2g-mc7p](https://github.com/advisories/GHSA-6j4f-fj2g-mc7p) | >=4.0.0 <5.0.10 | 5.0.10 |
| brace-expansion 5.0.5 | client transitive development graph | high [GHSA-mh99-v99m-4gvg](https://github.com/advisories/GHSA-mh99-v99m-4gvg) | >=4.0.0 <5.0.8 | 5.0.8 |
| brace-expansion 5.0.5 | client transitive development graph | high [GHSA-qhr7-859c-m2p7](https://github.com/advisories/GHSA-qhr7-859c-m2p7) | >=4.0.0 <5.0.11 | 5.0.11 |
| brace-expansion 5.0.5 | client transitive development graph | high [GHSA-rgw5-rvv9-x895](https://github.com/advisories/GHSA-rgw5-rvv9-x895) | >=4.0.0 <5.0.9 | 5.0.9 |
| browserslist 4.28.1 | root transitive development graph | high [GHSA-73wf-gq98-2v4g](https://github.com/advisories/GHSA-73wf-gq98-2v4g) | <=4.28.6 | 4.28.7 |
| browserslist 4.28.1 | root transitive development graph | high [GHSA-c83g-rgw3-j3cx](https://github.com/advisories/GHSA-c83g-rgw3-j3cx) | <=4.28.6 | 4.28.7 |
| browserslist 4.28.2 | client transitive development graph | high [GHSA-73wf-gq98-2v4g](https://github.com/advisories/GHSA-73wf-gq98-2v4g) | <=4.28.6 | 4.28.7 |
| browserslist 4.28.2 | client transitive development graph | high [GHSA-c83g-rgw3-j3cx](https://github.com/advisories/GHSA-c83g-rgw3-j3cx) | <=4.28.6 | 4.28.7 |
| cross-spawn 7.0.6 | client transitive development graph, root transitive development graph | critical [GHSA-ghv9-86vm-4v8m](https://github.com/advisories/GHSA-ghv9-86vm-4v8m) | >=7.0.0 <7.1.0 | 7.1.0 |
| cross-spawn 7.0.6 | client transitive development graph, root transitive development graph | high [GHSA-m6qr-m48x-3xhh](https://github.com/advisories/GHSA-m6qr-m48x-3xhh) | >=7.0.4 <7.1.0 | 7.1.0 |
| cross-spawn 7.0.6 | client transitive development graph, root transitive development graph | high [GHSA-w3gc-668g-rf8f](https://github.com/advisories/GHSA-w3gc-668g-rf8f) | >=7.0.0 <7.1.1 | 7.1.1 |
| deepmerge-ts 7.1.5 | root transitive runtime graph | high [GHSA-ggr8-5vv4-36mx](https://github.com/advisories/GHSA-ggr8-5vv4-36mx) | <8.0.0 | 8.0.0 (major) |
| defu 6.1.4 | root transitive runtime graph | high [GHSA-737v-mqg7-c878](https://github.com/advisories/GHSA-737v-mqg7-c878) | <=6.1.4 | 6.1.5 |
| effect 3.18.4 | root transitive runtime graph | high [GHSA-38f7-945m-qr2g](https://github.com/advisories/GHSA-38f7-945m-qr2g) | <3.20.0 | 3.20.0 |
| effect 3.18.4 | root transitive runtime graph | high [GHSA-7589-6fvf-x4pw](https://github.com/advisories/GHSA-7589-6fvf-x4pw) | <=3.22.0 | 3.22.1 |
| flatted 3.3.3 | root transitive development graph | high [GHSA-25h7-pfq9-p65f](https://github.com/advisories/GHSA-25h7-pfq9-p65f) | <3.4.0 | 3.4.0 |
| flatted 3.3.3 | root transitive development graph | high [GHSA-rf6f-7fwh-wjgh](https://github.com/advisories/GHSA-rf6f-7fwh-wjgh) | <=3.4.1 | 3.4.2 |
| js-cookie 3.0.5 | root transitive runtime graph | high [GHSA-qjx8-664m-686j](https://github.com/advisories/GHSA-qjx8-664m-686j) | <=3.0.5 | 3.0.6 |
| js-yaml 4.1.1 | client transitive development graph, root transitive runtime graph | high [GHSA-2883-xcg3-v3hh](https://github.com/advisories/GHSA-2883-xcg3-v3hh) | >=4.0.0 <4.3.2 | 4.3.2 |
| js-yaml 4.1.1 | client transitive development graph, root transitive runtime graph | high [GHSA-52cp-r559-cp3m](https://github.com/advisories/GHSA-52cp-r559-cp3m) | >=4.0.0 <4.3.0 | 4.3.0 |
| js-yaml 4.1.1 | client transitive development graph, root transitive runtime graph | high [GHSA-5p4m-2wfm-xmqj](https://github.com/advisories/GHSA-5p4m-2wfm-xmqj) | >=4.0.0 <4.3.1 | 4.3.1 |
| lodash 4.17.21 | root transitive runtime graph | high [GHSA-r5fr-rjxr-66jc](https://github.com/advisories/GHSA-r5fr-rjxr-66jc) | >=4.0.0 <=4.17.23 | 4.18.0 |
| lodash-es 4.17.22 | root transitive runtime graph | high [GHSA-r5fr-rjxr-66jc](https://github.com/advisories/GHSA-r5fr-rjxr-66jc) | >=4.0.0 <=4.17.23 | 4.18.0 |
| minimatch 3.1.2 | root transitive development graph | high [GHSA-23c5-xmqv-rm74](https://github.com/advisories/GHSA-23c5-xmqv-rm74) | <3.1.4 | 3.1.4 |
| minimatch 3.1.2 | root transitive development graph | high [GHSA-3ppc-4f35-3m26](https://github.com/advisories/GHSA-3ppc-4f35-3m26) | <3.1.3 | 3.1.3 |
| minimatch 3.1.2 | root transitive development graph | high [GHSA-7r86-cg39-jmmj](https://github.com/advisories/GHSA-7r86-cg39-jmmj) | <3.1.3 | 3.1.3 |
| minimatch 9.0.5 | root transitive development graph | high [GHSA-23c5-xmqv-rm74](https://github.com/advisories/GHSA-23c5-xmqv-rm74) | >=9.0.0 <9.0.7 | 9.0.7 |
| minimatch 9.0.5 | root transitive development graph | high [GHSA-3ppc-4f35-3m26](https://github.com/advisories/GHSA-3ppc-4f35-3m26) | >=9.0.0 <9.0.6 | 9.0.6 |
| minimatch 9.0.5 | root transitive development graph | high [GHSA-7r86-cg39-jmmj](https://github.com/advisories/GHSA-7r86-cg39-jmmj) | >=9.0.0 <9.0.7 | 9.0.7 |
| nanoid 3.3.11 | client transitive development graph, root transitive runtime graph | high [GHSA-28wg-ghj8-5hjv](https://github.com/advisories/GHSA-28wg-ghj8-5hjv) | <3.3.16 | 3.3.16 |
| nanoid 3.3.11 | client transitive development graph, root transitive runtime graph | high [GHSA-2v37-7h3g-55p8](https://github.com/advisories/GHSA-2v37-7h3g-55p8) | <3.3.18 | 3.3.18 |
| nanoid 3.3.11 | client transitive development graph, root transitive runtime graph | high [GHSA-xwg4-73v4-xw9w](https://github.com/advisories/GHSA-xwg4-73v4-xw9w) | <3.3.12 | 3.3.12 |
| next 16.1.3 | root direct runtime graph | critical [GHSA-2464-fhr4-w9xw](https://github.com/advisories/GHSA-2464-fhr4-w9xw) | >=16.0.0 <=16.4.0 | 16.4.1 |
| next 16.1.3 | root direct runtime graph | critical [GHSA-2xp9-vwfh-vxw4](https://github.com/advisories/GHSA-2xp9-vwfh-vxw4) | >=16.0.0 <16.3.3 | 16.3.3 |
| next 16.1.3 | root direct runtime graph | critical [GHSA-673q-mjm6-r5xr](https://github.com/advisories/GHSA-673q-mjm6-r5xr) | >=16.0.0 <=16.4.0 | 16.4.1 |
| next 16.1.3 | root direct runtime graph | critical [GHSA-p293-qw3h-jr36](https://github.com/advisories/GHSA-p293-qw3h-jr36) | >=16.0.0 <16.3.3 | 16.3.3 |
| next 16.1.3 | root direct runtime graph | high [GHSA-267c-6grr-h53f](https://github.com/advisories/GHSA-267c-6grr-h53f) | >=16.0.0 <16.2.5 | 16.2.5 |
| next 16.1.3 | root direct runtime graph | high [GHSA-26hh-7cqf-hhc6](https://github.com/advisories/GHSA-26hh-7cqf-hhc6) | >=16.0.0 <16.2.6 | 16.2.6 |
| next 16.1.3 | root direct runtime graph | high [GHSA-36qx-fr4f-26g5](https://github.com/advisories/GHSA-36qx-fr4f-26g5) | >=16.0.0 <16.2.5 | 16.2.5 |
| next 16.1.3 | root direct runtime graph | high [GHSA-492v-c6pp-mqqv](https://github.com/advisories/GHSA-492v-c6pp-mqqv) | >=16.0.0 <16.2.5 | 16.2.5 |
| next 16.1.3 | root direct runtime graph | high [GHSA-6gpp-xcg3-4w24](https://github.com/advisories/GHSA-6gpp-xcg3-4w24) | >=16.0.0 <16.2.11 | 16.2.11 |
| next 16.1.3 | root direct runtime graph | high [GHSA-89xv-2m56-2m9x](https://github.com/advisories/GHSA-89xv-2m56-2m9x) | >=16.0.0 <16.2.11 | 16.2.11 |
| next 16.1.3 | root direct runtime graph | high [GHSA-8h8q-6873-q5fj](https://github.com/advisories/GHSA-8h8q-6873-q5fj) | >=16.0.0 <16.2.5 | 16.2.5 |
| next 16.1.3 | root direct runtime graph | high [GHSA-c4j6-fc7j-m34r](https://github.com/advisories/GHSA-c4j6-fc7j-m34r) | >=16.0.0 <16.2.5 | 16.2.5 |
| next 16.1.3 | root direct runtime graph | high [GHSA-cjq9-62q9-8jv4](https://github.com/advisories/GHSA-cjq9-62q9-8jv4) | >=16.0.0 <16.3.8 | 16.3.8 |
| next 16.1.3 | root direct runtime graph | high [GHSA-h25m-26qc-wcjf](https://github.com/advisories/GHSA-h25m-26qc-wcjf) | >=16.1.0-canary.0 <16.1.5 | 16.1.5 |
| next 16.1.3 | root direct runtime graph | high [GHSA-m99w-x7hq-7vfj](https://github.com/advisories/GHSA-m99w-x7hq-7vfj) | >=16.0.0 <16.2.11 | 16.2.11 |
| next 16.1.3 | root direct runtime graph | high [GHSA-mg66-mrh9-m8jx](https://github.com/advisories/GHSA-mg66-mrh9-m8jx) | >=16.0.0 <16.2.5 | 16.2.5 |
| next 16.1.3 | root direct runtime graph | high [GHSA-p3m5-59mp-jv5r](https://github.com/advisories/GHSA-p3m5-59mp-jv5r) | >=16.0.0 <=16.4.0 | 16.4.1 |
| next 16.1.3 | root direct runtime graph | high [GHSA-p9j2-gv94-2wf4](https://github.com/advisories/GHSA-p9j2-gv94-2wf4) | >=16.0.0 <16.2.11 | 16.2.11 |
| next 16.1.3 | root direct runtime graph | high [GHSA-q4gf-8mx6-v5v3](https://github.com/advisories/GHSA-q4gf-8mx6-v5v3) | >=16.0.0-beta.0 <16.2.3 | 16.2.3 |
| next-auth 4.24.13 | root direct runtime graph | critical [GHSA-7rqj-j65f-68wh](https://github.com/advisories/GHSA-7rqj-j65f-68wh) | >=4.10.3 <4.24.15 | 4.24.15 |
| next-auth 4.24.13 | root direct runtime graph | high [GHSA-xmf8-cvqr-rfgj](https://github.com/advisories/GHSA-xmf8-cvqr-rfgj) | >=4.0.6 <=4.24.14 | 4.24.15 |
| picomatch 2.3.1 | root transitive development graph | high [GHSA-c2c7-rcm5-vvqj](https://github.com/advisories/GHSA-c2c7-rcm5-vvqj) | <2.3.2 | 2.3.2 |
| picomatch 4.0.3 | root transitive runtime graph | high [GHSA-c2c7-rcm5-vvqj](https://github.com/advisories/GHSA-c2c7-rcm5-vvqj) | >=4.0.0 <4.0.4 | 4.0.4 |
| postcss 8.4.31 | root transitive runtime graph | high [GHSA-6g55-p6wh-862q](https://github.com/advisories/GHSA-6g55-p6wh-862q) | <=8.5.11 | 8.5.12 |
| postcss 8.4.31 | root transitive runtime graph | high [GHSA-r28c-9q8g-f849](https://github.com/advisories/GHSA-r28c-9q8g-f849) | <=8.5.17 | 8.5.18 |
| postcss 8.5.6 | root transitive development graph | high [GHSA-6g55-p6wh-862q](https://github.com/advisories/GHSA-6g55-p6wh-862q) | <=8.5.11 | 8.5.12 |
| postcss 8.5.6 | root transitive development graph | high [GHSA-r28c-9q8g-f849](https://github.com/advisories/GHSA-r28c-9q8g-f849) | <=8.5.17 | 8.5.18 |
| postcss 8.5.8 | client transitive development graph | high [GHSA-6g55-p6wh-862q](https://github.com/advisories/GHSA-6g55-p6wh-862q) | <=8.5.11 | 8.5.12 |
| postcss 8.5.8 | client transitive development graph | high [GHSA-r28c-9q8g-f849](https://github.com/advisories/GHSA-r28c-9q8g-f849) | <=8.5.17 | 8.5.18 |
| sharp 0.34.5 | root direct runtime graph | high [GHSA-f88m-g3jw-g9cj](https://github.com/advisories/GHSA-f88m-g3jw-g9cj) | <0.35.0 | 0.35.0 |
| sharp 0.34.5 | root direct runtime graph | high [GHSA-rgj7-g3m4-5g8c](https://github.com/advisories/GHSA-rgj7-g3m4-5g8c) | <0.35.4 | 0.35.4 |
| sharp 0.34.5 | root direct runtime graph | high [GHSA-wq5f-xc86-pv6w](https://github.com/advisories/GHSA-wq5f-xc86-pv6w) | <0.35.5 | 0.35.5 |
| source-map-js 1.2.1 | client transitive development graph, root transitive runtime graph | high [GHSA-68fv-2mgg-jv7q](https://github.com/advisories/GHSA-68fv-2mgg-jv7q) | >=1.0.0 <1.2.2 | 1.2.2 |
| vite 8.0.3 | client direct development graph | high [GHSA-587h-7wmj-h5pm](https://github.com/advisories/GHSA-587h-7wmj-h5pm) | >=8.0.0 <=8.1.5 | 8.1.6 |
| vite 8.0.3 | client direct development graph | high [GHSA-p9ff-h696-f583](https://github.com/advisories/GHSA-p9ff-h696-f583) | >=8.0.0 <=8.0.4 | 8.0.5 |
| vite 8.0.3 | client direct development graph | high [GHSA-v2wj-q39q-566r](https://github.com/advisories/GHSA-v2wj-q39q-566r) | >=8.0.0 <=8.0.4 | 8.0.5 |
| zod 4.3.5 | root direct runtime graph | high [GHSA-mrhx-c7xc-m3w5](https://github.com/advisories/GHSA-mrhx-c7xc-m3w5) | <4.6.6 | 4.6.6 |
| zod 4.3.6 | client direct runtime graph | high [GHSA-mrhx-c7xc-m3w5](https://github.com/advisories/GHSA-mrhx-c7xc-m3w5) | <4.6.6 | 4.6.6 |

## Remediation and regression scope

Each row above inherits the package-specific exposure and checks below. Apply direct upgrades through the manifest. For transitive copies, first upgrade the owning direct dependency and resolve a fresh lock under review. Check every affected installed copy.

- **next.** Next serves the root dashboard and API on Windows. Upgrade the Next/React peer set and check App Router reads, cache isolation, default and webpack builds, static assets and standalone packaging.
- **sharp.** Native image processing is in the root runtime graph. Confirm Windows binary/Node ABI availability, image metadata and representative raster rendering after upgrading Sharp and the framework together.
- **next-auth, js-cookie.** Installed identity or cookie handling. The baseline has no verified authenticated dispatch workflow. Upgrade through the owning package and test scoped session creation, expiry, sign-out and rejected identity inputs.
- **vite.** The client uses Vite for development and static bundling. Upgrade with matching React plugin and Node engine support. Verify dev proxy routing, asset paths, both production builds and the browser fixtures.
- **brace-expansion, minimatch, picomatch, browserslist, postcss, source-map-js.** Build, lint, browser-target or stylesheet processing. Check package-parent version constraints and whether the bundle uses the affected operation. Verify lint file selection, CSS, maps, artifact hashes and browser rendering.
- **cross-spawn.** Process creation on Windows through package tooling. Upgrade the owning tool and repeat clean installs and build scripts on Windows including paths with spaces.
- **js-yaml, flatted.** Configuration or cache parsing through the dependency graph. Upgrade through the owner and compare parsed configuration, supported fixtures, lint caches and resource limits.
- **deepmerge-ts, defu, lodash, lodash-es, effect.** Transitive configuration, data transformation or context management. Check which parent imports the package, review API/type changes, rebuild and compare config merging, serialization and request isolation.
- **nanoid.** Identifier generation in installed dependencies. Verify parent compatibility, ESM/CommonJS behavior, supported ID lengths and uniqueness constraints.
- **zod.** Schema validation dependency. Verify major-version compatibility, accepted/rejected DTOs, error shapes and validation resource bounds.

Coverage was checked against the union of package, advisory ID and project triples in the fresh raw registry responses. The inventory had zero missing and zero extra triples. No packages were upgraded.

## Stage 1 dependency verification

The first root dependency update left 30 high or critical findings. A fresh resolution reduced that count to five high findings. The candidate lockfile upgrades sharp and pins deepmerge-ts, effect and js-yaml. The high-severity Bun audit exited successfully, Prisma generated a client, and the SQLite fixture and Next production build passed. The Vite client lockfile installed successfully and npm reported zero vulnerabilities. The EF provider fixture upgraded its SQLite bundle to 3.0.5 after NuGet identified GHSA-2m69-gcr7-jv3q. Transitive advisory scans then reported no vulnerable packages for Nexus.Api or Nexus.ProviderChecks.
