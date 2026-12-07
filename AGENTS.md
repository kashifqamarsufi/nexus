# NEXUS engineering continuity

Start with docs/PROGRESS.md and the requirement row for the change. The owner authorizes each stage separately. Stage 0 covers inspection, experimental verification and planning. Preserve the two baseline implementations until their replacements pass the same contract fixtures. Keep work local on nexus/research-validation unless the owner authorizes publication.

Record the starting SHA, dirty files, environment and observed failure. Establish a failing regression or a measurable acceptance check. Change one coherent behavior, rerun affected callers, transaction and contract checks, then previous-stage regressions. Investigate failures at the earliest divergent event. Preserve failing inputs, seeds and command status. Do not weaken assertions or rewrite historical evidence. Stage only reviewed paths. Consult SECURITY.md before handling logs or databases. Stop for review at each stage gate.

Stage 1 is authorized. Consult NEXUS_Master_Technical_Blueprint_v2.md in the owner-supplied private materials and docs/STAGED_IMPLEMENTATION_PLAN.md for the acceptance gates. Keep confidential source materials outside Git.
