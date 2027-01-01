# Maintaining the corpus

## Weekly checks and toolchain updates

Review the weekly **Validate corpus** run and dependency alerts. When a run
fails, record the corpus commit and the tool versions printed in the log.
Check whether the failure came from acquiring a tool dependency, a change in
reader or native tool output, or a disagreement between the input and its
expected records. [Validation workflow](../.github/workflows/validate.yml) ·
[Dependabot alerts](https://github.com/Pirikara/sbom-benchmark/security/dependabot)

Group toolchain changes that share a cause and verify the readers with the
updated tools. Dependabot schedules weekly version updates for Cargo, GitHub
Actions, and pip with a three-day default cooldown. Review the npm reader
lockfiles separately for version updates because the configuration has no npm
entry. [Dependabot configuration](../.github/dependabot.yml) ·
[pnpm reader lockfile](../tools/pnpm-reader/package-lock.json) ·
[Yarn reader lockfile](../tools/yarn-reader/package-lock.json)

## Pull requests and main

PR CI compares the candidate's reader results with a run on the base revision.
The comparison protects previously checked fields for existing authored cases
with the same input target and parsed expectations. For new or changed cases,
review the affected populations and fields in the job summary and reader JSONL,
and check the expectations against their evidence. After merging, confirm the
validation run on `main`, including the independent reader summary.
[Validation commands and reports](validation.md)

Commit `64c2fdb` provides a reproducible reference with all scored package
fields independently checked across 764 eligible authored cases.
[Validation run](https://github.com/Pirikara/sbom-benchmark/actions/runs/53127198971)

## Cases, corrections, and observations

Start with a specific error the existing cases cannot distinguish and the scored
field that would expose it. Add a minimal fixture or pair when the input and
independent evidence establish the expected difference. Use the format
specification, literal input, or output from a pinned native tool as evidence.
Check that the evidence establishes any asserted empty result.
[Contributing](../CONTRIBUTING.md) · [Data contract](data-contract.md)

Use a new ID when the input bytes, test conditions, platform, prepared
environment, or observation time change. For an expectation correction on
unchanged input, explain the evidence and affected fields in the PR. Before
using an observed image, check availability of its pinned platform-specific
OCI manifest digest. Give each new observation a new ID and retain its time,
commands, environment and raw output. Consumer runs should record the corpus
commit and case ID. [Identity and reproducibility](data-contract.md#identity-and-reproducibility)
