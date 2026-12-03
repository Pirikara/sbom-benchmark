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
   Authored inputs are limited to 16 files, 8 KiB per file and 32 KiB per case.
   A larger regression must be reduced before submission.
6. Register all files and hashes, and add the descriptor to the catalog. Assign
   the authored case to a family in `coverage-plan.json`. Credit only actual
   expectations, with separate positive, negative and interaction assertions.
   Regenerate the matrix with `python3 tools/render_coverage.py`.
7. Install the pinned data-validation dependencies, then run the offline validator and tests. Review the case against its cited input
   specification or raw evidence before submission.

Do not submit private repositories, host paths, credentials, proprietary archives,
scanner outputs used as truth, or unattributed third-party source trees. Reference
upstream artifacts with provenance instead of copying large project/image contents.
Maintainers can perform one-time observation work outside this repository; recorded
oracle commands are provenance data, not executable benchmark runner scripts.

## Changes and review

A new version, platform, prepared environment, or updated upstream input is a new
case. Do not refresh a mutable tag in place. Correct an expectation only with
specific evidence, explain the correction, and retain it in Git history.

A disagreement with a scanner is an investigation lead. The scanner, its test
fixtures, and agreement between multiple tools do not determine the expected answer.
Contributions affecting disputed identities or boundaries should include a second
human review where available; self-review must disclose the evidence used.

## Repository boundary

Repository CI validates the corpus and hashes. Keep scanner invocation, adapters,
metric implementation, dependency installation for targets, generated SBOMs,
performance measurements, and scoreboards in consumer repositories. Consumers
can link their reproducible evaluations in an issue without making those results
part of the expectations.
