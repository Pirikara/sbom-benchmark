# Reference scoring with CycloneDX

The [data contract](data-contract.md) defines the metrics. The
[validation suite](validation.md) checks the inputs and expected answers.
This walkthrough starts with a producer's CycloneDX JSON and applies selected
metrics to one named package population. The [example script](examples/score_cyclonedx.py)
uses Python 3.11 or newer and the standard library.

| Example case | What to inspect in the report |
| --- | --- |
| `npm-readme-baseline-contract` and `npm-readme-noise-contract` | The locked coordinate, the forbidden README coordinate, and package edges. The project is outside the external dependency inventory. |
| `npm-shrinkwrap-contract` and `npm-shrinkwrap-precedence-contract` | The selected version with and without the competing lock. If the producer emits no comparable packages, the precision denominator is zero. |
| `pnpm-bridge-peer-v1-contract` and `pnpm-bridge-peer-v2-contract` | Scoped names, distinct coordinates and directed package edges. The snapshot-level edge is a separate assertion. |
| `npm-empty-lock-contract` | An explicitly empty external inventory. Repository runtime declarations are a separate assertion. |
| `debian-bookworm-arm64` | Coordinate recall in the recorded dpkg population, with the Debian epoch preserved. |

## Run a producer and score its output

Run from a checkout of a pinned corpus commit. Verify the inputs using the
[minimal validation commands](validation.md#minimal-validation). `case.json`
identifies the input directory and its exact files. Pass only the input
directory to the producer. Record the corpus revision, producer version and
command alongside the raw and scored output in your evaluation.

This filesystem example uses Syft 1.58.0. The scored JSON includes the
normalized coordinates and edges, as well as the missing and extra values
for the metrics that compare sets.

```sh
run_dir=$(mktemp -d)
case_id=pnpm-bridge-peer-v1-contract
git rev-parse HEAD > "$run_dir/corpus-commit.txt"
syft version > "$run_dir/producer-version.txt"

if SYFT_CHECK_FOR_APP_UPDATE=false syft scan "dir:cases/$case_id/input" \
    -o "cyclonedx-json=$run_dir/syft.cdx.json"; then
  python3 docs/examples/score_cyclonedx.py "$case_id" "$run_dir/syft.cdx.json" \
    > "$run_dir/syft-score.json"
else
  python3 docs/examples/score_cyclonedx.py "$case_id" --scan-status scan_failed \
    > "$run_dir/syft-score.json"
fi
```

For another producer, repeat the scan against the same directory and feed its
CycloneDX JSON to the same script. With Trivy 0.77.0 the invocation is
`trivy fs --offline-scan --disable-telemetry --format cyclonedx --output "$run_dir/trivy.cdx.json" "cases/$case_id/input"`.
Use its own raw output, version and score files.

For the Debian example, scan the manifest digest and platform recorded in
[`case.json`](../cases/debian-bookworm-arm64/case.json). Use the same
failure handling as for the filesystem example. In this command, `&&` keeps
scoring dependent on a successful scan.

```sh
case_id=debian-bookworm-arm64
image_ref=$(python3 -c 'import json, sys; print(json.load(open(sys.argv[1]))["target"]["reference"])' \
  "cases/$case_id/case.json")
SYFT_CHECK_FOR_APP_UPDATE=false syft scan "registry:$image_ref" --platform linux/arm64 \
  -o "cyclonedx-json=$run_dir/debian.cdx.json" &&
  python3 docs/examples/score_cyclonedx.py "$case_id" "$run_dir/debian.cdx.json" \
    > "$run_dir/debian-score.json"
```

## Read the score

- The script derives coordinates from npm or Debian PURLs in these examples.
  It preserves the npm scope and separates the Debian namespace from the
  package name. The SBOM subject, files, lockfile wrappers, the OS component and
  the npm project root fall outside the selected populations. The project root
  is identified from the submitted manifest or lock metadata. The script joins
  dependencies by `bom-ref` before collapsing distinct coordinate pairs.
- Recall divides matches by expected coordinates. Precision divides matches by
  emitted coordinates inside a closed population. A zero denominator gets a
  null value. The open Debian population has recall only, so additional packages
  never contribute to a false-positive count. Dependency edges and the empty
  inventory use exact set comparisons. Forbidden coordinates are checked by
  looking for any emitted member of the forbidden set.
- The report lists unclassified components and known package types with
  incomplete identities separately. Fractions in an incomplete result describe
  the comparable subset. An unresolved inventory cannot pass the explicit
  empty-inventory check. An absent dependency list leaves edge scoring
  unsupported. Other population metrics and case-level assertions remain
  visible through `unsupported` and `other_case_assertions`, respectively.
- Verify that the producer scans the lockfile format before scoring a negative
  inventory. The npm README baseline provides a positive control for a v3
  `package-lock.json`. A producer that silently skips an input can emit an SBOM
  that is indistinguishable from a successful empty scan.
- Use `--scan-status preparation_failed`, `timeout`, `unsupported_input` or
  `scan_failed` for a known failure before scoring. A missing or unreadable
  output file and malformed output also produce a failure state. Keep the
  producer's exit code and logs in the evaluation so these states can be
  diagnosed independently of inventory differences.

The script exits with `0` when every listed metric in the selected population
passes, `1` when a metric reports a mismatch, and `2` when the run cannot pass
because a metric is undefined, incomplete or unsupported, or no usable output
is available. Check `other_case_assertions` before interpreting a population
pass as a result for the whole case.
