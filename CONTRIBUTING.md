# Contributing

A useful case makes a claim that another implementation can review independently.
Keep claims narrow enough that the input and evidence actually establish them.

## Add a case

1. Choose a stable ID. Fix the source commit or OCI manifest digest and platform.
2. Include a hashed input file inventory, or identify the external immutable input.
3. Record independent evidence and its origin. For installed populations retain
   package-manager/runtime stdout, exact command arguments, observation time,
   environment boundary, and applicable package-manager version or image identity.
4. Define expected records and the exact population, identity normalization,
   lifecycle, exclusions, supported metrics, and limitations.
5. Label manually authored contracts separately from real-world observations.
   Reduce regression conditions to first-party fixtures with fictional names; do
   not import a real project or its large lockfiles just to increase the count.
   Authored inputs are limited to 16 files, 8 KiB per text file and 32 KiB per
   text-only case. See the [binary limits](docs/data-contract.md#identity-and-reproducibility).
   A larger regression must be reduced before submission.
6. Register all files and hashes, and add the descriptor to the catalog.
7. Run the [local validation checks](docs/validation.md#minimal-validation).
   Review the case against its cited input specification or raw evidence
   before submission.

Do not submit private repositories, host paths, credentials, proprietary archives,
scanner outputs used as truth, or unattributed third-party source trees. Reference
upstream artifacts with provenance instead of copying large project/image contents.
Maintainers can perform one-time observation work outside this repository; recorded
oracle commands are provenance data, not executable benchmark runner scripts.

## Changes and review

Use a new ID for changed input bytes (including syntax repairs), new test
conditions, platforms, prepared environments or observation times. Never refresh
a mutable tag in place. For a correction to an expectation on unchanged input,
explain the evidence, affected fields and review in the PR. Keep the old
revision in Git. Record both commit and ID when comparing results.

PR validation reports changes to existing IDs separately from additions.
Run `python3 tools/case_changes.py BASE HEAD` to compare two commits locally.
The report flags differences for review and does not decide whether an
expectation correction is justified.

When using a generator, record its version, invocation and minimization steps,
then cross-check the final bytes. For hand-written inputs, document the basis
for the expected interpretation, including any intentional inconsistencies.

A disagreement with a scanner is an investigation lead. The scanner, its test
fixtures, and agreement between multiple tools do not determine the expected answer.
Contributions affecting disputed identities or boundaries should include a second
human review where available; self-review must disclose the evidence used.

See the [maintenance guide](docs/maintenance.md) for CI and dependency updates.

## Repository boundary

Repository CI validates the corpus and hashes. Keep scanner invocation, adapters,
metric implementation, dependency installation for targets, generated SBOMs,
performance measurements, and scoreboards for full evaluations in consumer
repositories. The [reference scoring walkthrough](docs/reference-scoring.md)
illustrates the contract on selected cases. Consumers can link their reproducible
evaluations in an issue without making those results part of the expectations.
