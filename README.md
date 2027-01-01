# SBOM Benchmark Corpus

A versioned test corpus for SBOM producers. Each case pairs a fixed input with
scoped expected results and the evidence that supports them.

[Case catalog](catalog.json) · [Coverage](docs/coverage.md) · [Data contract](docs/data-contract.md)

## Coverage and scoring

There are **799 cases in total** across 783 authored fixtures and 16 observed OCI
images. Package inventories cover 61 input families.

| Input | What you can evaluate |
| --- | --- |
| [Authored fixtures](docs/coverage.md) | Package identities, dependency edges, roots, origins, and exclusions where the case defines them. Closed populations support coordinate precision. Some fixtures cover [runtime declarations](docs/coverage.md#repository-runtime-declarations) or [deployment relationships](docs/coverage.md#deployment-and-image-installation-coverage). |
| [Observed OCI images](docs/coverage.md#observed-container-images) | Coordinate recall within the recorded installed populations, plus executable versions and tool inventories where observed. |

The authored fixtures isolate specific regression conditions. Two Go MVS
cases keep the selected package versions fixed and change which parent
requires the selected core version.
[Left-parent case](cases/go-mvs-left-higher-contract/case.json) ·
[Right-parent case](cases/go-mvs-right-higher-contract/case.json)

## Use the corpus

1. Pin a corpus commit and select cases from the [catalog](catalog.json). Each
   `case.json` identifies the input, `expected.json`, and the supporting evidence.
2. Verify the hashes and prepare the exact input. For OCI images, use the
   case's manifest digest and platform.
3. Run your producer and compare its output using the populations and metrics
   listed in the case. Distinguish preparation failures, unsupported capabilities,
   missing output, incomplete identities, and mismatches.
4. Record the corpus commit, case ID, producer version and configuration, and
   results in the producer repository.

Follow the [reference scoring walkthrough](docs/reference-scoring.md) to run a
producer and compare its CycloneDX output on selected cases. The
[data contract](docs/data-contract.md) and [schemas](schema/) define the input
and expected result formats. Keep full evaluations in the producer repository.

## Contribute and maintain

- [Contributing](CONTRIBUTING.md) covers minimal fixtures, case IDs, and evidence.
- [Validation](docs/validation.md) covers local checks, independent readers, and
  CI output.
- [Maintenance](docs/maintenance.md) covers routine checks, dependency updates,
  and when to revise or add a case.

### Independent reader coverage

[Validate corpus](https://github.com/Pirikara/sbom-benchmark/actions/workflows/validate.yml)
publishes the package assertions cross-checked by CI. The
[coverage guide](docs/validation.md#independent-reader-coverage) explains the
counts and the PR check for lost fields.

Pirikara maintains the corpus and also develops Ravel. All producers use the
same published expectations, grounded in source metadata, specifications, or
independent observations.

## License

Repository-authored material is available under [MIT](LICENSE).
Referenced images and software retain their upstream licenses.
