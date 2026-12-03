# Specification coverage matrix

Generated from [coverage-plan.json](../coverage-plan.json). Update that data and run
`python3 tools/render_coverage.py`; CI rejects stale documentation.

**Completion is not established.** Review the open requirements and inventory status below.
Requirement counts are audit items, not
independent samples, bugs, required new fixtures, or a statistical coverage percentage.

States: **asserted** = an existing expectation checks the named claim; **gap** =
applicable but a case, assertion, metric or consumer check is missing;
**not_applicable** = unavailable from the named input, with a stated reason;
**unassessed** = applicability or the revision envelope still needs review.
Asserted never means that a producer passed or that all features of a format are covered.

| State | Requirements |
| --- | ---: |
| asserted | 65 |
| gap | 102 |
| not_applicable | 6 |
| unassessed | 7 |

Inventory review: **pending**.

## Input families

These are families, not a count of fully covered versions, protocols or layouts.
The seven observed-image inventories are outside this authored-pattern matrix.

| Family | Basic | Variants | Negative | Edges | Positive origins | Semantics | Interaction |
| --- | --- | --- | --- | --- | --- | --- | --- |
| [npm](#npm) | asserted | gap | asserted | asserted | asserted | gap | asserted |
| [python](#python) | asserted | gap | asserted | gap | gap | gap | gap |
| [pnpm](#pnpm) | asserted | asserted | gap | asserted | gap | gap | gap |
| [yarn](#yarn) | asserted | asserted | gap | asserted | gap | gap | gap |
| [bun](#bun) | asserted | gap | gap | asserted | gap | gap | gap |
| [deno](#deno) | asserted | gap | gap | gap | gap | gap | gap |
| [uv](#uv) | asserted | asserted | gap | asserted | gap | gap | gap |
| [poetry](#poetry) | asserted | unassessed | gap | asserted | asserted | gap | gap |
| [pipenv](#pipenv) | asserted | unassessed | asserted | not_applicable | asserted | gap | gap |
| [pip](#pip) | asserted | asserted | asserted | not_applicable | asserted | gap | asserted |
| [go](#go) | asserted | gap | gap | gap | gap | gap | gap |
| [cargo](#cargo) | asserted | asserted | gap | asserted | asserted | gap | asserted |
| [composer](#composer) | asserted | gap | gap | asserted | gap | gap | gap |
| [bundler](#bundler) | asserted | gap | gap | asserted | gap | gap | gap |
| [nuget](#nuget) | asserted | unassessed | asserted | asserted | gap | gap | gap |
| [swift](#swift) | asserted | asserted | asserted | not_applicable | asserted | gap | asserted |
| [maven](#maven) | asserted | gap | gap | gap | gap | gap | gap |
| [apk](#apk) | asserted | gap | gap | asserted | unassessed | gap | gap |
| [dpkg](#dpkg) | asserted | gap | asserted | gap | unassessed | gap | gap |
| [renv](#renv) | asserted | unassessed | gap | gap | gap | gap | gap |
| [conda](#conda) | asserted | gap | gap | gap | gap | gap | gap |
| [gemspec](#gemspec) | asserted | gap | asserted | not_applicable | not_applicable | gap | gap |
| [pyproject](#pyproject) | asserted | asserted | asserted | not_applicable | asserted | gap | asserted |
| [pdm](#pdm) | asserted | unassessed | gap | asserted | asserted | gap | gap |

## npm

Specification references: [reference 1](https://docs.npmjs.com/cli/v11/configuring-npm/package-lock-json/).

- **npm.baseline — asserted**: One scoped name/version baseline for this input family. This asserts one representation only; accepted variants and semantics are separate requirements.
  - [npm-alias-lock-contract](../cases/npm-alias-lock-contract/expected.json), population `resolved-declarations`, check `coordinates`.
- **npm.variants — gap**: npm lock v1-v4 and installed metadata. v1/v3 and one installed layout are asserted; v2/v4 and workspace/link layouts have no corresponding basic contract.
  - Missing capability: `missing_case`.
- **npm.dependency — asserted**: A non-empty package-to-package adjacency contract. Only listed directed pairs in this population are asserted; root/direct/conditional semantics are separate.
  - [npm-alias-lock-contract](../cases/npm-alias-lock-contract/expected.json), population `resolved-declarations`, check `edges`.
- **npm.origin — asserted**: Positive explicit source URL/ref equality. Positive origins are asserted, not just an empty array or an inferred default.
  - [npm-v3-declared-origins-contract](../cases/npm-v3-declared-origins-contract/expected.json), population `fixture-records`, check `origins`.
- **npm.negative — asserted**: A contextual false-positive exclusion contract. This tests a named confounder; coordinate_precision alone is not credited as broad negative-pattern coverage.
  - [npm-installed-scoped-package-contract](../cases/npm-installed-scoped-package-contract/expected.json), population `fixture-records`, check `exclusions`.
- **npm.semantics — gap**: Root/direct, dev/optional and peer conditions; physical occurrence identities. Fields may be present in input/output, but current metrics do not assert these annotations or context associations.
  - Missing capability: `missing_metric`.
- **npm.interaction — asserted**: Alias coordinate + transitive edge + declared distribution URL. The same population asserts alias-normalized coordinates and their edge; its distribution URL metric is also present. Workspace/peer interactions remain a separate gap.
  - [npm-alias-lock-contract](../cases/npm-alias-lock-contract/expected.json), population `resolved-declarations`, check `coordinates`.
  - [npm-alias-lock-contract](../cases/npm-alias-lock-contract/expected.json), population `resolved-declarations`, check `edges`.
  - [npm-alias-lock-contract](../cases/npm-alias-lock-contract/expected.json), population `resolved-declarations`, check `distribution-urls`.

## python

Specification references: [reference 1](https://packaging.python.org/en/latest/specifications/name-normalization/), [reference 2](https://packaging.python.org/en/latest/specifications/recording-installed-packages/), [reference 3](https://setuptools.pypa.io/en/latest/deprecated/python_eggs.html).

- **python.baseline — asserted**: One scoped name/version baseline for this input family. This asserts one representation only; accepted variants and semantics are separate requirements.
  - [python-installed-metadata-contract](../cases/python-installed-metadata-contract/expected.json), population `installed-metadata-records`, check `coordinates`.
- **python.variants — gap**: dist-info and legacy egg-info representations. dist-info METADATA and a single-file egg-info are present; directory egg-info/PKG-INFO and requires.txt are absent.
  - Missing capability: `missing_case`.
- **python.dependency — gap**: Requires-Dist / requires.txt links within one installed environment. The installed inputs currently assert coordinates only; dependency declarations and ambiguity need graph oracles.
  - Missing capability: `missing_assertion`.
- **python.origin — gap**: Installed direct_url.json provenance. No installed source sidecar is represented; declared project URLs are not acquisition sources.
  - Missing capability: `missing_case`.
- **python.negative — asserted**: A contextual false-positive exclusion contract. This tests a named confounder; coordinate_precision alone is not credited as broad negative-pattern coverage.
  - [python-installed-metadata-contract](../cases/python-installed-metadata-contract/expected.json), population `installed-metadata-records`, check `exclusions`.
- **python.semantics — gap**: Marker/extras conditions and same-environment version selection. Fields may be present in input/output, but current metrics do not assert these annotations or context associations.
  - Missing capability: `missing_metric`.
- **python.interaction — gap**: A reviewed interaction of identity, selection, source or placement conditions. Single-axis coordinate sets do not establish correct context/source/edge association when conditions interact. Define the pair and an oracle before adding a fixture.
  - Missing capability: `missing_case`.

## pnpm

Specification references: [reference 1](https://github.com/pnpm/pnpm/blob/main/pnpm/docs/lockfile.md), [reference 2](https://github.com/pnpm/spec/blob/master/lockfile/9.0.md).

- **pnpm.baseline — asserted**: One scoped name/version baseline for this input family. This asserts one representation only; accepted variants and semantics are separate requirements.
  - [pnpm-v9-snapshots-contract](../cases/pnpm-v9-snapshots-contract/expected.json), population `fixture-records`, check `coordinates`.
- **pnpm.variants — asserted**: pnpm v6 and v9 coordinate baselines. Both declared major lock layouts have scoped coordinate expectations.
  - [pnpm-v9-snapshots-contract](../cases/pnpm-v9-snapshots-contract/expected.json), population `fixture-records`, check `coordinates`.
  - [pnpm-peer-contexts-contract](../cases/pnpm-peer-contexts-contract/expected.json), population `fixture-records`, check `coordinates`.
  - [pnpm-v6-scoped-key-contract](../cases/pnpm-v6-scoped-key-contract/expected.json), population `fixture-records`, check `coordinates`.
- **pnpm.dependency — asserted**: A non-empty package-to-package adjacency contract. Only listed directed pairs in this population are asserted; root/direct/conditional semantics are separate.
  - [pnpm-v9-snapshots-contract](../cases/pnpm-v9-snapshots-contract/expected.json), population `fixture-records`, check `edges`.
- **pnpm.origin — gap**: Explicit registry/archive/Git locators. Current resolution declarations are not checked by origin metrics.
  - Missing capability: `missing_assertion`.
- **pnpm.negative — gap**: Local/workspace/configuration records must not become registry packages. Closed coordinate precision checks extras within its population, but no oracle asserts this contextual boundary.
  - Missing capability: `missing_assertion`.
- **pnpm.semantics — gap**: Peer-context occurrence identities, alias targets and selected platform conditions. Fields may be present in input/output, but current metrics do not assert these annotations or context associations.
  - Missing capability: `missing_metric`.
- **pnpm.interaction — gap**: A reviewed interaction of identity, selection, source or placement conditions. Single-axis coordinate sets do not establish correct context/source/edge association when conditions interact. Define the pair and an oracle before adding a fixture.
  - Missing capability: `missing_case`.

## yarn

Specification references: [reference 1](https://classic.yarnpkg.com/lang/en/docs/yarn-lock/), [reference 2](https://yarnpkg.com/advanced/lexicon).

- **yarn.baseline — asserted**: One scoped name/version baseline for this input family. This asserts one representation only; accepted variants and semantics are separate requirements.
  - [yarn-classic-selector-union-contract](../cases/yarn-classic-selector-union-contract/expected.json), population `fixture-records`, check `coordinates`.
- **yarn.variants — asserted**: Classic and Berry coordinate baselines. Both lock representations have scoped coordinate expectations; this does not cover all locator protocols.
  - [yarn-classic-selector-union-contract](../cases/yarn-classic-selector-union-contract/expected.json), population `fixture-records`, check `coordinates`.
  - [yarn-berry-npm-contract](../cases/yarn-berry-npm-contract/expected.json), population `fixture-records`, check `coordinates`.
  - [yarn-classic-two-versions-contract](../cases/yarn-classic-two-versions-contract/expected.json), population `fixture-records`, check `coordinates`.
- **yarn.dependency — asserted**: A non-empty package-to-package adjacency contract. Only listed directed pairs in this population are asserted; root/direct/conditional semantics are separate.
  - [yarn-berry-npm-contract](../cases/yarn-berry-npm-contract/expected.json), population `fixture-records`, check `edges`.
- **yarn.origin — gap**: Explicit archive/Git/local locators. Existing Classic/Berry cases assert coordinates/edges only.
  - Missing capability: `missing_assertion`.
- **yarn.negative — gap**: Workspace membership and unrelated lock records must not invent runtime dependencies. Closed coordinate precision checks extras within its population, but no oracle asserts this contextual boundary.
  - Missing capability: `missing_assertion`.
- **yarn.semantics — gap**: Workspace membership, locator protocols and compatible version selection. Fields may be present in input/output, but current metrics do not assert these annotations or context associations.
  - Missing capability: `missing_metric`.
- **yarn.interaction — gap**: A reviewed interaction of identity, selection, source or placement conditions. Single-axis coordinate sets do not establish correct context/source/edge association when conditions interact. Define the pair and an oracle before adding a fixture.
  - Missing capability: `missing_case`.

## bun

Specification references: [reference 1](https://bun.com/docs/pm/lockfile), [reference 2](https://bun.com/reference/globals/bun/BunLockFile).

- **bun.baseline — asserted**: One scoped name/version baseline for this input family. This asserts one representation only; accepted variants and semantics are separate requirements.
  - [bun-text-registry-contract](../cases/bun-text-registry-contract/expected.json), population `fixture-records`, check `coordinates`.
- **bun.variants — gap**: Bun text lock schema revisions. Both existing cases declare lockfileVersion 1; revisions 0/2 and local/workspace representations are unasserted.
  - Missing capability: `missing_case`.
- **bun.dependency — asserted**: A non-empty package-to-package adjacency contract. Only listed directed pairs in this population are asserted; root/direct/conditional semantics are separate.
  - [bun-text-registry-contract](../cases/bun-text-registry-contract/expected.json), population `fixture-records`, check `edges`.
- **bun.origin — gap**: Explicit text-lock source locators. Current registry tuple fields are not asserted as origins.
  - Missing capability: `missing_assertion`.
- **bun.negative — gap**: Local/workspace records must not acquire invented registry identity. Closed coordinate precision checks extras within its population, but no oracle asserts this contextual boundary.
  - Missing capability: `missing_assertion`.
- **bun.semantics — gap**: Workspace/local identity and dev/optional activation. Fields may be present in input/output, but current metrics do not assert these annotations or context associations.
  - Missing capability: `missing_metric`.
- **bun.interaction — gap**: A reviewed interaction of identity, selection, source or placement conditions. Single-axis coordinate sets do not establish correct context/source/edge association when conditions interact. Define the pair and an oracle before adding a fixture.
  - Missing capability: `missing_case`.

## deno

Specification references: [reference 1](https://docs.deno.com/examples/dependency_lockfile_tutorial/).

- **deno.baseline — asserted**: One scoped name/version baseline for this input family. This asserts one representation only; accepted variants and semantics are separate requirements.
  - [deno-v4-npm-contract](../cases/deno-v4-npm-contract/expected.json), population `fixture-records`, check `coordinates`.
- **deno.variants — gap**: Deno lock revisions and entrypoint representations. Only standalone v4 npm/JSR locks are represented; v2/v3/v5, configuration, import maps and source entrypoints lack contracts.
  - Missing capability: `missing_case`.
- **deno.dependency — gap**: Package-to-package edges in standalone lock records. The current v4 inputs assert coordinate sets only, although lock formats can carry package dependency links.
  - Missing capability: `missing_assertion`.
- **deno.origin — gap**: Locked remote URLs and npm/JSR source attribution. No scoped source or content-hash oracle is defined; inferred defaults must stay distinct.
  - Missing capability: `missing_assertion`.
- **deno.negative — gap**: Type-only imports, unreachable records and dynamic imports require distinct scopes. Closed coordinate precision checks extras within its population, but no oracle asserts this contextual boundary.
  - Missing capability: `missing_assertion`.
- **deno.semantics — gap**: Reachability, type-only roles, remote-module hash verification and entrypoint selection. Fields may be present in input/output, but current metrics do not assert these annotations or context associations.
  - Missing capability: `missing_metric`.
- **deno.interaction — gap**: A reviewed interaction of identity, selection, source or placement conditions. Single-axis coordinate sets do not establish correct context/source/edge association when conditions interact. Define the pair and an oracle before adding a fixture.
  - Missing capability: `missing_case`.

## uv

Specification references: [reference 1](https://docs.astral.sh/uv/concepts/projects/layout/).

- **uv.baseline — asserted**: One scoped name/version baseline for this input family. This asserts one representation only; accepted variants and semantics are separate requirements.
  - [uv-registry-dependency-contract](../cases/uv-registry-dependency-contract/expected.json), population `fixture-records`, check `coordinates`.
- **uv.variants — asserted**: uv lock version 1 coordinate baseline. The baseline and fork contracts both identify version 1; feature combinations remain separate requirements.
  - [uv-registry-dependency-contract](../cases/uv-registry-dependency-contract/expected.json), population `fixture-records`, check `coordinates`.
  - [uv-environment-forks-contract](../cases/uv-environment-forks-contract/expected.json), population `fixture-records`, check `coordinates`.
- **uv.dependency — asserted**: A non-empty package-to-package adjacency contract. Only listed directed pairs in this population are asserted; root/direct/conditional semantics are separate.
  - [uv-registry-dependency-contract](../cases/uv-registry-dependency-contract/expected.json), population `fixture-records`, check `edges`.
- **uv.origin — gap**: Explicit source.registry declarations. Current inputs contain registry URLs but no declared_origins assertion.
  - Missing capability: `missing_assertion`.
- **uv.negative — gap**: Virtual/editable roots must not become external installed distributions. Closed coordinate precision checks extras within its population, but no oracle asserts this contextual boundary.
  - Missing capability: `missing_assertion`.
- **uv.semantics — gap**: Marker/extras/group conditions and fork-to-environment association. Fields may be present in input/output, but current metrics do not assert these annotations or context associations.
  - Missing capability: `missing_metric`.
- **uv.interaction — gap**: A reviewed interaction of identity, selection, source or placement conditions. Single-axis coordinate sets do not establish correct context/source/edge association when conditions interact. Define the pair and an oracle before adding a fixture.
  - Missing capability: `missing_case`.

## poetry

Specification references: [reference 1](https://github.com/serenacofano/SBOM-python-ecosystem/tree/e2070973821f188cd64c5b17a24b06872f2cdc3a/projects), [reference 2](https://python-poetry.org/docs/basic-usage/#installing-dependencies), [reference 3](https://python-poetry.org/docs/dependency-specification/).

- **poetry.baseline — asserted**: One scoped name/version baseline for this input family. This asserts one representation only; accepted variants and semantics are separate requirements.
  - [poetry-v2-groups-contract](../cases/poetry-v2-groups-contract/expected.json), population `fixture-records`, check `coordinates`.
- **poetry.variants — unassessed**: Poetry lock revision compatibility. The existing contracts have explicit metadata revisions; the supported revision envelope has not been independently enumerated.
- **poetry.dependency — asserted**: A non-empty package-to-package adjacency contract. Only listed directed pairs in this population are asserted; root/direct/conditional semantics are separate.
  - [poetry-v2-groups-contract](../cases/poetry-v2-groups-contract/expected.json), population `fixture-records`, check `edges`.
- **poetry.origin — asserted**: Positive explicit source URL/ref equality. Positive origins are asserted, not just an empty array or an inferred default.
  - [poetry-declared-origins-contract](../cases/poetry-declared-origins-contract/expected.json), population `fixture-records`, check `origins`.
- **poetry.negative — gap**: Root/development/optional records must not imply unconditional installation. Closed coordinate precision checks extras within its population, but no oracle asserts this contextual boundary.
  - Missing capability: `missing_assertion`.
- **poetry.semantics — gap**: Marker/group conditions and environment-to-version association. Fields may be present in input/output, but current metrics do not assert these annotations or context associations.
  - Missing capability: `missing_metric`.
- **poetry.interaction — gap**: A reviewed interaction of identity, selection, source or placement conditions. Single-axis coordinate sets do not establish correct context/source/edge association when conditions interact. Define the pair and an oracle before adding a fixture.
  - Missing capability: `missing_case`.

## pipenv

Specification references: [reference 1](https://github.com/serenacofano/SBOM-python-ecosystem/tree/e2070973821f188cd64c5b17a24b06872f2cdc3a/projects), [reference 2](https://pipenv.pypa.io/en/latest/pipfile.html).

- **pipenv.baseline — asserted**: One scoped name/version baseline for this input family. This asserts one representation only; accepted variants and semantics are separate requirements.
  - [pipenv-default-develop-contract](../cases/pipenv-default-develop-contract/expected.json), population `fixture-records`, check `coordinates`.
- **pipenv.variants — unassessed**: Pipfile.lock schema compatibility. Current records use pipfile-spec 6; an independently reviewed revision envelope is not yet recorded.
- **pipenv.dependency — not_applicable**: Selected package dependency edges. Pipfile.lock records do not generally encode package-to-package dependencies; obtaining a selected graph requires additional input.
- **pipenv.origin — asserted**: Positive explicit source URL/ref equality. Positive origins are asserted, not just an empty array or an inferred default.
  - [pipenv-declared-origins-contract](../cases/pipenv-declared-origins-contract/expected.json), population `fixture-records`, check `origins`.
- **pipenv.negative — asserted**: Git/archive requirements must not acquire guessed versions or explicit registry origins. Explicit null-version expectations reject guessed exact releases. For Pipenv, source equality additionally rejects unsupported explicit registry attribution.
  - [pipenv-declared-origins-contract](../cases/pipenv-declared-origins-contract/expected.json), population `fixture-records`, check `unknown-version`.
  - [pipenv-declared-origins-contract](../cases/pipenv-declared-origins-contract/expected.json), population `fixture-records`, check `origins`.
- **pipenv.semantics — gap**: Default/develop grouping and direct-source version uncertainty. Fields may be present in input/output, but current metrics do not assert these annotations or context associations.
  - Missing capability: `missing_metric`.
- **pipenv.interaction — gap**: A reviewed interaction of identity, selection, source or placement conditions. Single-axis coordinate sets do not establish correct context/source/edge association when conditions interact. Define the pair and an oracle before adding a fixture.
  - Missing capability: `missing_case`.

## pip

Specification references: [reference 1](https://github.com/serenacofano/SBOM-python-ecosystem/tree/e2070973821f188cd64c5b17a24b06872f2cdc3a/projects), [reference 2](https://packaging.python.org/en/latest/specifications/dependency-specifiers/), [reference 3](https://pip.pypa.io/en/stable/reference/requirements-file-format/), [reference 4](https://pip.pypa.io/en/stable/topics/vcs-support/).

- **pip.baseline — asserted**: One scoped name/version baseline for this input family. This asserts one representation only; accepted variants and semantics are separate requirements.
  - [requirements-includes-constraints-contract](../cases/requirements-includes-constraints-contract/expected.json), population `fixture-records`, check `coordinates`.
- **pip.variants — asserted**: Requirements entrypoints, includes and constraints. Named entrypoints and include/constraint input roles have explicit coordinate and exclusion expectations.
  - [requirements-includes-constraints-contract](../cases/requirements-includes-constraints-contract/expected.json), population `fixture-records`, check `coordinates`.
  - [requirements-named-entrypoints-contract](../cases/requirements-named-entrypoints-contract/expected.json), population `fixture-records`, check `coordinates`.
  - [requirements-direct-origins-contract](../cases/requirements-direct-origins-contract/expected.json), population `fixture-records`, check `coordinates`.
- **pip.dependency — not_applicable**: Selected transitive package edges. Requirements and constraints alone do not supply a resolved transitive dependency graph.
- **pip.origin — asserted**: Positive explicit source URL/ref equality. Positive origins are asserted, not just an empty array or an inferred default.
  - [requirements-direct-origins-contract](../cases/requirements-direct-origins-contract/expected.json), population `fixture-records`, check `origins`.
- **pip.negative — asserted**: A contextual false-positive exclusion contract. This tests a named confounder; coordinate_precision alone is not credited as broad negative-pattern coverage.
  - [requirements-includes-constraints-contract](../cases/requirements-includes-constraints-contract/expected.json), population `fixture-records`, check `exclusions`.
- **pip.semantics — gap**: Constraint satisfaction and environment-marker conditions beyond coordinate retention. Fields may be present in input/output, but current metrics do not assert these annotations or context associations.
  - Missing capability: `missing_metric`.
- **pip.interaction — asserted**: Nested includes + constraints that must not introduce packages. The same population checks included coordinates and a constraint-only forbidden coordinate.
  - [requirements-includes-constraints-contract](../cases/requirements-includes-constraints-contract/expected.json), population `fixture-records`, check `coordinates`.
  - [requirements-includes-constraints-contract](../cases/requirements-includes-constraints-contract/expected.json), population `fixture-records`, check `exclusions`.

## go

Specification references: [reference 1](https://go.dev/ref/mod).

- **go.baseline — asserted**: One scoped name/version baseline for this input family. This asserts one representation only; accepted variants and semantics are separate requirements.
  - [go-direct-indirect-contract](../cases/go-direct-indirect-contract/expected.json), population `fixture-records`, check `coordinates`.
- **go.variants — gap**: go.mod and vendor module records. Only go.mod declarations are represented; vendor/modules.txt and resolved module inputs are absent.
  - Missing capability: `missing_case`.
- **go.dependency — gap**: Resolved module graph and root direct/indirect requirements. The go.mod fixtures do not supply other modules' requirements. Root/direct annotations are present but no metric checks them; a resolved graph is a separate input.
  - Missing capability: `missing_metric`.
- **go.origin — gap**: Declared replacements versus inferred proxy/VCS sources. A module path alone does not establish the actual proxy or VCS checkout. Explicit replace records and resolved/cache source evidence need separate contracts.
  - Missing capability: `missing_case`.
- **go.negative — gap**: Runtime/toolchain, local replacements and root modules must retain distinct roles. Closed coordinate precision checks extras within its population, but no oracle asserts this contextual boundary.
  - Missing capability: `missing_assertion`.
- **go.semantics — gap**: Root direct/indirect annotations, replace semantics and selection confidence. Fields may be present in input/output, but current metrics do not assert these annotations or context associations.
  - Missing capability: `missing_metric`.
- **go.interaction — gap**: A reviewed interaction of identity, selection, source or placement conditions. Single-axis coordinate sets do not establish correct context/source/edge association when conditions interact. Define the pair and an oracle before adding a fixture.
  - Missing capability: `missing_case`.

## cargo

Specification references: [reference 1](https://doc.rust-lang.org/cargo/guide/cargo-toml-vs-cargo-lock.html), [reference 2](https://doc.rust-lang.org/cargo/reference/registry-index.html), [reference 3](https://doc.rust-lang.org/cargo/reference/specifying-dependencies.html).

- **cargo.baseline — asserted**: One scoped name/version baseline for this input family. This asserts one representation only; accepted variants and semantics are separate requirements.
  - [cargo-v4-git-contract](../cases/cargo-v4-git-contract/expected.json), population `fixture-records`, check `coordinates`.
- **cargo.variants — asserted**: Cargo.lock v3 and v4 coordinate baselines. Both lock revisions have coordinate/edge expectations; selected target/feature resolution is separate.
  - [cargo-v4-git-contract](../cases/cargo-v4-git-contract/expected.json), population `fixture-records`, check `coordinates`.
  - [cargo-v3-two-versions-contract](../cases/cargo-v3-two-versions-contract/expected.json), population `fixture-records`, check `coordinates`.
  - [cargo-alternate-origins-contract](../cases/cargo-alternate-origins-contract/expected.json), population `fixture-records`, check `coordinates`.
  - [cargo-qualified-source-edges-contract](../cases/cargo-qualified-source-edges-contract/expected.json), population `fixture-records`, check `coordinates`.
- **cargo.dependency — asserted**: A non-empty package-to-package adjacency contract. Only listed directed pairs in this population are asserted; root/direct/conditional semantics are separate.
  - [cargo-qualified-source-edges-contract](../cases/cargo-qualified-source-edges-contract/expected.json), population `fixture-records`, check `edges`.
- **cargo.origin — asserted**: Positive explicit source URL/ref equality. Positive origins are asserted, not just an empty array or an inferred default.
  - [cargo-alternate-origins-contract](../cases/cargo-alternate-origins-contract/expected.json), population `fixture-records`, check `origins`.
- **cargo.negative — gap**: Local/root crates and target/build-only selections need explicit exclusion scopes. Closed coordinate precision checks extras within its population, but no oracle asserts this contextual boundary.
  - Missing capability: `missing_assertion`.
- **cargo.semantics — gap**: Feature/target/build selection and condition-preserving graph semantics. Fields may be present in input/output, but current metrics do not assert these annotations or context associations.
  - Missing capability: `missing_metric`.
- **cargo.interaction — asserted**: Duplicate package versions + different sources + qualified dependency edge. All three assertions reference the same population and select the Git-backed version.
  - [cargo-qualified-source-edges-contract](../cases/cargo-qualified-source-edges-contract/expected.json), population `fixture-records`, check `coordinates`.
  - [cargo-qualified-source-edges-contract](../cases/cargo-qualified-source-edges-contract/expected.json), population `fixture-records`, check `origins`.
  - [cargo-qualified-source-edges-contract](../cases/cargo-qualified-source-edges-contract/expected.json), population `fixture-records`, check `edges`.

## composer

Specification references: [reference 1](https://getcomposer.org/doc/01-basic-usage.md#installing-with-composer-lock).

- **composer.baseline — asserted**: One scoped name/version baseline for this input family. This asserts one representation only; accepted variants and semantics are separate requirements.
  - [composer-lock-dev-contract](../cases/composer-lock-dev-contract/expected.json), population `fixture-records`, check `coordinates`.
- **composer.variants — gap**: Composer lock and installed metadata representations. composer.lock and v2 object-style installed.json are represented; v1 installed arrays are not.
  - Missing capability: `missing_case`.
- **composer.dependency — asserted**: A non-empty package-to-package adjacency contract. Only listed directed pairs in this population are asserted; root/direct/conditional semantics are separate.
  - [composer-lock-dev-contract](../cases/composer-lock-dev-contract/expected.json), population `fixture-records`, check `edges`.
- **composer.origin — gap**: Separate source and dist declarations. Existing installed/lock inputs carry source or dist information without origin assertions.
  - Missing capability: `missing_assertion`.
- **composer.negative — gap**: Platform requirements and root/installed records must remain separate. Closed coordinate precision checks extras within its population, but no oracle asserts this contextual boundary.
  - Missing capability: `missing_assertion`.
- **composer.semantics — gap**: Production/development distinction, platform requirements and installed-state scope. Fields may be present in input/output, but current metrics do not assert these annotations or context associations.
  - Missing capability: `missing_metric`.
- **composer.interaction — gap**: A reviewed interaction of identity, selection, source or placement conditions. Single-axis coordinate sets do not establish correct context/source/edge association when conditions interact. Define the pair and an oracle before adding a fixture.
  - Missing capability: `missing_case`.

## bundler

Specification references: [reference 1](https://bundler.io/man/gemfile.5.html).

- **bundler.baseline — asserted**: One scoped name/version baseline for this input family. This asserts one representation only; accepted variants and semantics are separate requirements.
  - [bundler-registry-contract](../cases/bundler-registry-contract/expected.json), population `fixture-records`, check `coordinates`.
- **bundler.variants — gap**: Bundler GEM, GIT, PATH and variant lock inputs. Only GEM registry records are represented; GIT/PATH and variant filename discovery lack contracts.
  - Missing capability: `missing_case`.
- **bundler.dependency — asserted**: A non-empty package-to-package adjacency contract. Only listed directed pairs in this population are asserted; root/direct/conditional semantics are separate.
  - [bundler-registry-contract](../cases/bundler-registry-contract/expected.json), population `fixture-records`, check `edges`.
- **bundler.origin — gap**: GEM registry and Git/path source declarations. The remote registry appears in the input but origin equality is not evaluated.
  - Missing capability: `missing_assertion`.
- **bundler.negative — gap**: PATH gems and platform variants must not imply registry installation. Closed coordinate precision checks extras within its population, but no oracle asserts this contextual boundary.
  - Missing capability: `missing_assertion`.
- **bundler.semantics — gap**: Platform-to-artifact association and selected gem activation. Fields may be present in input/output, but current metrics do not assert these annotations or context associations.
  - Missing capability: `missing_metric`.
- **bundler.interaction — gap**: A reviewed interaction of identity, selection, source or placement conditions. Single-axis coordinate sets do not establish correct context/source/edge association when conditions interact. Define the pair and an oracle before adding a fixture.
  - Missing capability: `missing_case`.

## nuget

Specification references: [reference 1](https://learn.microsoft.com/en-us/nuget/concepts/dependency-resolution), [reference 2](https://learn.microsoft.com/en-us/nuget/concepts/troubleshooting-installed-packages), [reference 3](https://learn.microsoft.com/en-us/nuget/consume-packages/package-references-in-project-files), [reference 4](https://learn.microsoft.com/en-us/nuget/reference/nuget-config-file), [reference 5](https://learn.microsoft.com/en-us/nuget/reference/packages-config).

- **nuget.baseline — asserted**: One scoped name/version baseline for this input family. This asserts one representation only; accepted variants and semantics are separate requirements.
  - [nuget-lock-frameworks-contract](../cases/nuget-lock-frameworks-contract/expected.json), population `fixture-records`, check `coordinates`.
- **nuget.variants — unassessed**: NuGet lock/assets schema revision envelope. Lock version 1, assets version 3 and packages.config are represented. Other supported revisions need a separately reviewed inventory.
- **nuget.dependency — asserted**: A non-empty package-to-package adjacency contract. Only listed directed pairs in this population are asserted; root/direct/conditional semantics are separate.
  - [nuget-assets-origins-edges-contract](../cases/nuget-assets-origins-edges-contract/expected.json), population `fixture-records`, check `edges`.
- **nuget.origin — gap**: Positive per-package feed provenance. Current contracts only reject unsupported feed attribution. .nupkg.metadata v2 or restore evidence is a different input, currently absent.
  - Missing capability: `missing_case`.
- **nuget.negative — asserted**: Project entries and configured feeds must not become NuGet distribution origins. A scoped empty-origin assertion rejects explicit acquisition-source attribution.
  - [nuget-assets-origins-edges-contract](../cases/nuget-assets-origins-edges-contract/expected.json), population `fixture-records`, check `no-origin`.
- **nuget.semantics — gap**: Framework-to-version/edge association, distinct from an all-framework coordinate union. Fields may be present in input/output, but current metrics do not assert these annotations or context associations.
  - Missing capability: `missing_metric`.
- **nuget.interaction — gap**: A reviewed interaction of identity, selection, source or placement conditions. Single-axis coordinate sets do not establish correct context/source/edge association when conditions interact. Define the pair and an oracle before adding a fixture.
  - Missing capability: `missing_case`.

## swift

Specification references: [reference 1](https://docs.swift.org/package-manager/PackageDescription/PackageDescription.html), [reference 2](https://github.com/swiftlang/swift-package-manager/blob/237cd2fe1946eb6c38391a0974144bd320d668d6/Sources/PackageGraph/ResolvedPackagesStore.swift).

- **swift.baseline — asserted**: One scoped name/version baseline for this input family. This asserts one representation only; accepted variants and semantics are separate requirements.
  - [swift-v3-pins-contract](../cases/swift-v3-pins-contract/expected.json), population `fixture-records`, check `coordinates`.
- **swift.variants — asserted**: SwiftPM Package.resolved v1-v3 coordinate baselines. Every declared pin revision is represented, including unknown versions; this does not establish dependency edges.
  - [swift-v3-pins-contract](../cases/swift-v3-pins-contract/expected.json), population `fixture-records`, check `coordinates`.
  - [swift-v1-declared-origins-contract](../cases/swift-v1-declared-origins-contract/expected.json), population `fixture-records`, check `coordinates`.
  - [swift-v2-declared-origins-contract](../cases/swift-v2-declared-origins-contract/expected.json), population `fixture-records`, check `coordinates`.
  - [swift-v3-registry-origin-boundary-contract](../cases/swift-v3-registry-origin-boundary-contract/expected.json), population `fixture-records`, check `coordinates`.
- **swift.dependency — not_applicable**: Package-to-package edges from Package.resolved. The pin list contains resolution state and source locators, not package dependency adjacency.
- **swift.origin — asserted**: Positive explicit source URL/ref equality. Positive origins are asserted, not just an empty array or an inferred default.
  - [swift-v2-declared-origins-contract](../cases/swift-v2-declared-origins-contract/expected.json), population `fixture-records`, check `origins`.
- **swift.negative — asserted**: Registry original SCM must not become an acquisition source. A scoped empty-origin assertion rejects explicit acquisition-source attribution.
  - [swift-v3-registry-origin-boundary-contract](../cases/swift-v3-registry-origin-boundary-contract/expected.json), population `fixture-records`, check `no-origin`.
- **swift.semantics — gap**: Pin kind and registry identity without an acquisition URL; graph-unavailable coverage. Fields may be present in input/output, but current metrics do not assert these annotations or context associations.
  - Missing capability: `missing_metric`.
- **swift.interaction — asserted**: Unknown release version + resolved Git revision. Revision-only and released pins are distinguished by coordinate and source expectations in the same population.
  - [swift-v2-declared-origins-contract](../cases/swift-v2-declared-origins-contract/expected.json), population `fixture-records`, check `coordinates`.
  - [swift-v2-declared-origins-contract](../cases/swift-v2-declared-origins-contract/expected.json), population `fixture-records`, check `origins`.

## maven

Specification references: [reference 1](https://github.com/mrniko/netty-socketio/blob/c4ca71e0c91483f8832a58e97f3a25f00f8b97a5/pom.xml), [reference 2](https://maven.apache.org/pom.html), [reference 3](https://maven.apache.org/pom.html#Dependency_Version_Requirement_Specification), [reference 4](https://zenodo.org/records/14808410).

- **maven.baseline — asserted**: One scoped name/version baseline for this input family. This asserts one representation only; accepted variants and semantics are separate requirements.
  - [maven-property-version-contract](../cases/maven-property-version-contract/expected.json), population `fixture-records`, check `coordinates`.
- **maven.variants — gap**: POM declarations and resolved dependency-tree JSON. Only POM declarations are represented; Maven dependency-tree JSON has no corpus input.
  - Missing capability: `missing_case`.
- **maven.dependency — gap**: Resolved Maven tree and POM root dependency annotations. Static POM declarations do not establish the selected transitive tree. Resolved dependency-tree JSON can carry adjacency, but no case covers it.
  - Missing capability: `missing_assertion`.
- **maven.origin — gap**: Repository candidates versus per-artifact provenance. POM repository configuration does not establish the origin of each dependency. No positive artifact/cache provenance contract exists.
  - Missing capability: `missing_case`.
- **maven.negative — gap**: Parents, plugins, dependencyManagement and modules must not become selected dependencies. Closed coordinate precision checks extras within its population, but no oracle asserts this contextual boundary.
  - Missing capability: `missing_assertion`.
- **maven.semantics — gap**: Scope/optional/profile/property/inheritance semantics and unresolved requirements. Fields may be present in input/output, but current metrics do not assert these annotations or context associations.
  - Missing capability: `missing_metric`.
- **maven.interaction — gap**: A reviewed interaction of identity, selection, source or placement conditions. Single-axis coordinate sets do not establish correct context/source/edge association when conditions interact. Define the pair and an oracle before adding a fixture.
  - Missing capability: `missing_case`.

## apk

Specification references: [reference 1](https://wiki.alpinelinux.org/wiki/Alpine_Package_Keeper).

- **apk.baseline — asserted**: One scoped name/version baseline for this input family. This asserts one representation only; accepted variants and semantics are separate requirements.
  - [apk-v2-installed-records-contract](../cases/apk-v2-installed-records-contract/expected.json), population `fixture-records`, check `coordinates`.
- **apk.variants — gap**: APK installed text v2 and binary v3 databases. Text installed records are represented; installed.adb and its supported compression variants are absent.
  - Missing capability: `missing_case`.
- **apk.dependency — asserted**: A non-empty package-to-package adjacency contract. Only listed directed pairs in this population are asserted; root/direct/conditional semantics are separate.
  - [apk-v2-installed-records-contract](../cases/apk-v2-installed-records-contract/expected.json), population `fixture-records`, check `edges`.
- **apk.origin — unassessed**: Recorded repository provenance when available. The installed database contract does not carry a selected download repository. Applicability requires review of additional evidence; an inferred distribution is insufficient.
- **apk.negative — gap**: Unavailable providers and invalid/non-installed records require scoped exclusion oracles. Closed coordinate precision checks extras within its population, but no oracle asserts this contextual boundary.
  - Missing capability: `missing_assertion`.
- **apk.semantics — gap**: Virtual providers, version constraints and alternatives. Fields may be present in input/output, but current metrics do not assert these annotations or context associations.
  - Missing capability: `missing_metric`.
- **apk.interaction — gap**: A reviewed interaction of identity, selection, source or placement conditions. Single-axis coordinate sets do not establish correct context/source/edge association when conditions interact. Define the pair and an oracle before adding a fixture.
  - Missing capability: `missing_case`.

## dpkg

Specification references: [reference 1](https://www.debian.org/doc/debian-policy/ap-pkg-controlfiles.html).

- **dpkg.baseline — asserted**: One scoped name/version baseline for this input family. This asserts one representation only; accepted variants and semantics are separate requirements.
  - [dpkg-epoch-status-contract](../cases/dpkg-epoch-status-contract/expected.json), population `fixture-records`, check `coordinates`.
- **dpkg.variants — gap**: dpkg status and stripped-image control fragments. An active status database is represented; status.d fragments and precedence with a full status file are not.
  - Missing capability: `missing_case`.
- **dpkg.dependency — gap**: Installed Depends / Pre-Depends graph. The existing epoch/status contract has no graph expectations; alternatives, providers and unavailable candidates also need scoped assertions.
  - Missing capability: `missing_assertion`.
- **dpkg.origin — unassessed**: Recorded distribution acquisition source. Installed status records alone do not establish the selected repository. Additional cache or acquisition evidence needs scope review.
- **dpkg.negative — asserted**: A contextual false-positive exclusion contract. This tests a named confounder; coordinate_precision alone is not credited as broad negative-pattern coverage.
  - [dpkg-epoch-status-contract](../cases/dpkg-epoch-status-contract/expected.json), population `fixture-records`, check `exclusions`.
- **dpkg.semantics — gap**: Pre-Depends, alternatives/providers and version-constraint selection. Fields may be present in input/output, but current metrics do not assert these annotations or context associations.
  - Missing capability: `missing_metric`.
- **dpkg.interaction — gap**: A reviewed interaction of identity, selection, source or placement conditions. Single-axis coordinate sets do not establish correct context/source/edge association when conditions interact. Define the pair and an oracle before adding a fixture.
  - Missing capability: `missing_case`.

## renv

Specification references: [reference 1](https://rstudio.github.io/renv/articles/lockfile.html).

- **renv.baseline — asserted**: One scoped name/version baseline for this input family. This asserts one representation only; accepted variants and semantics are separate requirements.
  - [renv-source-records-contract](../cases/renv-source-records-contract/expected.json), population `fixture-records`, check `coordinates`.
- **renv.variants — unassessed**: renv lock revision and source envelope. One repository/Git snapshot is represented; accepted lock/source variations need a reviewed inventory.
- **renv.dependency — gap**: Declared Depends / Imports / LinkingTo links. The source-record fixture has no dependency fields or edge expectations.
  - Missing capability: `missing_assertion`.
- **renv.origin — gap**: Explicit repository URL / Git revision. The input contains repository and Git metadata but expected.json checks only names and versions.
  - Missing capability: `missing_assertion`.
- **renv.negative — gap**: R runtime/base packages and unsupported source labels must not invent distribution origins. Closed coordinate precision checks extras within its population, but no oracle asserts this contextual boundary.
  - Missing capability: `missing_assertion`.
- **renv.semantics — gap**: Depends/Imports/LinkingTo categories and unverified version constraints. Fields may be present in input/output, but current metrics do not assert these annotations or context associations.
  - Missing capability: `missing_metric`.
- **renv.interaction — gap**: A reviewed interaction of identity, selection, source or placement conditions. Single-axis coordinate sets do not establish correct context/source/edge association when conditions interact. Define the pair and an oracle before adding a fixture.
  - Missing capability: `missing_case`.

## conda

Specification references: [reference 1](https://docs.conda.io/projects/conda/en/stable/user-guide/tasks/manage-environments.html).

- **conda.baseline — asserted**: One scoped name/version baseline for this input family. This asserts one representation only; accepted variants and semantics are separate requirements.
  - [conda-installed-prefix-contract](../cases/conda-installed-prefix-contract/expected.json), population `fixture-records`, check `coordinates`.
- **conda.variants — gap**: Conda installed prefix metadata layouts. One prefix/build layout is represented; multiple prefixes, platform/build variants and filename-record disagreement are not.
  - Missing capability: `missing_case`.
- **conda.dependency — gap**: Installed-record dependency links. The fixture contains depends, but expected.json does not assert any dependency_edges.
  - Missing capability: `missing_assertion`.
- **conda.origin — gap**: Recorded archive URL in installed prefix metadata. Both url fields are present, but there is no declared origin or installed-source assertion. Recorded installation metadata needs an appropriate status-aware oracle.
  - Missing capability: `missing_metric`.
- **conda.negative — gap**: Filename/record disagreement and multiple prefixes must not create false installed identities. Closed coordinate precision checks extras within its population, but no oracle asserts this contextual boundary.
  - Missing capability: `missing_assertion`.
- **conda.semantics — gap**: Build/platform qualifiers, environment boundaries and version constraints. Fields may be present in input/output, but current metrics do not assert these annotations or context associations.
  - Missing capability: `missing_metric`.
- **conda.interaction — gap**: A reviewed interaction of identity, selection, source or placement conditions. Single-axis coordinate sets do not establish correct context/source/edge association when conditions interact. Define the pair and an oracle before adding a fixture.
  - Missing capability: `missing_case`.

## gemspec

Specification references: [reference 1](https://guides.rubygems.org/specification-reference/).

- **gemspec.baseline — asserted**: One scoped name/version baseline for this input family. This asserts one representation only; accepted variants and semantics are separate requirements.
  - [gemspec-unknown-root-version-contract](../cases/gemspec-unknown-root-version-contract/expected.json), population `fixture-records`, check `coordinates`.
- **gemspec.variants — gap**: Static gemspec root version forms. Only an unknown dynamic root version is asserted; literal versions and required version-file forms are absent.
  - Missing capability: `missing_case`.
- **gemspec.dependency — not_applicable**: Selected graph from a standalone source gemspec. A standalone source declaration does not identify a selected dependency set or installed versions.
- **gemspec.origin — not_applicable**: Distribution acquisition source from source gemspec. A source gemspec is not a record of the distribution acquisition origin; its development repository is a different field.
- **gemspec.negative — asserted**: Dynamic root metadata must retain an unknown version. Explicit null-version expectations reject guessed exact releases. For Pipenv, source equality additionally rejects unsupported explicit registry attribution.
  - [gemspec-unknown-root-version-contract](../cases/gemspec-unknown-root-version-contract/expected.json), population `fixture-records`, check `unknown-version`.
- **gemspec.semantics — gap**: Literal versus unresolved metadata and declaration conditions. Fields may be present in input/output, but current metrics do not assert these annotations or context associations.
  - Missing capability: `missing_metric`.
- **gemspec.interaction — gap**: A reviewed interaction of identity, selection, source or placement conditions. Single-axis coordinate sets do not establish correct context/source/edge association when conditions interact. Define the pair and an oracle before adding a fixture.
  - Missing capability: `missing_case`.

## pyproject

Specification references: [reference 1](https://github.com/serenacofano/SBOM-python-ecosystem/tree/e2070973821f188cd64c5b17a24b06872f2cdc3a/projects), [reference 2](https://packaging.python.org/en/latest/specifications/dependency-groups/), [reference 3](https://packaging.python.org/en/latest/specifications/dependency-specifiers/), [reference 4](https://packaging.python.org/en/latest/specifications/pyproject-toml/), [reference 5](https://pip.pypa.io/en/stable/topics/vcs-support/).

- **pyproject.baseline — asserted**: One scoped name/version baseline for this input family. This asserts one representation only; accepted variants and semantics are separate requirements.
  - [pyproject-static-declarations-contract](../cases/pyproject-static-declarations-contract/expected.json), population `fixture-records`, check `coordinates`.
- **pyproject.variants — asserted**: PEP 621 dependencies and PEP 735 include groups. Both specification families have coordinate contracts; evaluated groups and conditions remain unscored.
  - [pyproject-static-declarations-contract](../cases/pyproject-static-declarations-contract/expected.json), population `fixture-records`, check `coordinates`.
  - [pyproject-dependency-groups-contract](../cases/pyproject-dependency-groups-contract/expected.json), population `fixture-records`, check `coordinates`.
  - [pyproject-direct-origins-contract](../cases/pyproject-direct-origins-contract/expected.json), population `fixture-records`, check `coordinates`.
- **pyproject.dependency — not_applicable**: Selected transitive graph from static project declarations. PEP 621/735 declarations identify requirements/groups, not a selected transitive package graph.
- **pyproject.origin — asserted**: Positive explicit source URL/ref equality. Positive origins are asserted, not just an empty array or an inferred default.
  - [pyproject-direct-origins-contract](../cases/pyproject-direct-origins-contract/expected.json), population `fixture-records`, check `origins`.
- **pyproject.negative — asserted**: A contextual false-positive exclusion contract. This tests a named confounder; coordinate_precision alone is not credited as broad negative-pattern coverage.
  - [pyproject-static-declarations-contract](../cases/pyproject-static-declarations-contract/expected.json), population `fixture-records`, check `exclusions`.
- **pyproject.semantics — gap**: Group inclusion, markers/extras and unresolved/dynamic declarations. Fields may be present in input/output, but current metrics do not assert these annotations or context associations.
  - Missing capability: `missing_metric`.
- **pyproject.interaction — asserted**: Static dependencies + build-only declarations excluded from application population. The population checks dependency coordinates and forbidden build-only coordinates; marker activation remains unscored.
  - [pyproject-static-declarations-contract](../cases/pyproject-static-declarations-contract/expected.json), population `fixture-records`, check `coordinates`.
  - [pyproject-static-declarations-contract](../cases/pyproject-static-declarations-contract/expected.json), population `fixture-records`, check `exclusions`.

## pdm

Specification references: [reference 1](https://github.com/serenacofano/SBOM-python-ecosystem/tree/e2070973821f188cd64c5b17a24b06872f2cdc3a/projects), [reference 2](https://pdm-project.org/en/latest/usage/lockfile/).

- **pdm.baseline — asserted**: One scoped name/version baseline for this input family. This asserts one representation only; accepted variants and semantics are separate requirements.
  - [pdm-declared-origins-contract](../cases/pdm-declared-origins-contract/expected.json), population `fixture-records`, check `coordinates`.
- **pdm.variants — unassessed**: PDM lock revision compatibility. Current inputs declare lock_version 4.5.0; the complete accepted revision envelope is not yet reviewed.
- **pdm.dependency — asserted**: A non-empty package-to-package adjacency contract. Only listed directed pairs in this population are asserted; root/direct/conditional semantics are separate.
  - [pdm-locked-groups-contract](../cases/pdm-locked-groups-contract/expected.json), population `fixture-records`, check `edges`.
- **pdm.origin — asserted**: Positive explicit source URL/ref equality. Positive origins are asserted, not just an empty array or an inferred default.
  - [pdm-declared-origins-contract](../cases/pdm-declared-origins-contract/expected.json), population `fixture-records`, check `origins`.
- **pdm.negative — gap**: Unselected groups and editable/local roots must not imply unconditional installation. Closed coordinate precision checks extras within its population, but no oracle asserts this contextual boundary.
  - Missing capability: `missing_assertion`.
- **pdm.semantics — gap**: Default/optional/development group membership and marker conditions. Fields may be present in input/output, but current metrics do not assert these annotations or context associations.
  - Missing capability: `missing_metric`.
- **pdm.interaction — gap**: A reviewed interaction of identity, selection, source or placement conditions. Single-axis coordinate sets do not establish correct context/source/edge association when conditions interact. Define the pair and an oracle before adding a fixture.
  - Missing capability: `missing_case`.

## Cross-cutting requirements

- **cross-cutting.purl — gap**: Complete PURL identity and source qualifier assertions. Name/version normalization cannot establish complete PURL equality. Missing capability: `missing_metric`.
- **cross-cutting.standard-exports — gap**: Equivalent identity, sources and graph semantics in native/CycloneDX/SPDX output. Producer serialization tests are separate; corpus contracts currently score native fields through a consumer adapter. Missing capability: `missing_metric`.
- **cross-cutting.hashes-licenses — gap**: Declared checksums and license metadata with correct evidence basis. Input checksums only protect fixtures; they do not assert checksums/licenses emitted for components. Missing capability: `missing_metric`.
- **cross-cutting.directness — gap**: Root/direct/indirect roles and dependency categories. dependency_edges excludes root edges and other kinds. A successful coordinate set cannot check directness. Missing capability: `missing_metric`.
- **cross-cutting.conditional-occurrences — gap**: Context-preserving occurrence graphs and condition annotations. Distinct coordinates and their edge union cannot establish peer/platform/marker associations. Missing capability: `missing_metric`.
- **cross-cutting.partial-status — gap**: Invalid, unsupported or incomplete input produces an appropriate partial/failure signal. Recorded scan errors do not constitute oracle assertions about per-input completeness signals. Missing capability: `missing_metric`.
- **cross-cutting.installed-vs-declared — gap**: Same coordinates in installed and declared populations with conflicting source evidence. No shared contract explicitly checks correlation boundaries, uncertainty and conflicting origin evidence. Missing capability: `missing_case`.
- **cross-cutting.workspace-peer-source — gap**: Workspace/alias identity combined with peer context and a non-default source. Existing isolated assertions do not define the required occurrence/source relationships for this combination. Missing capability: `missing_case`.
- **cross-cutting.framework-graph — gap**: Multiple target frameworks combined with repeated package identities and different dependency edges. Framework coordinate union and single-framework edge cases do not prove the association. Missing capability: `missing_case`.
- **cross-cutting.image-layers — gap**: Controlled whiteout/opaque-layer changes to installed metadata and source sidecars. Observed final inventories do not provide a dedicated oracle for these layer transitions. Missing capability: `missing_case`.
- **cross-cutting.fixture-independence — gap**: Review input-format validity and expected interpretation independently of all producers. The data validator checks syntax and references, not the completeness of specification analysis or semantic validity of every minimized format. Missing capability: `missing_review`.
- **cross-cutting.consumer-adapters — gap**: Per-producer support and adapter normalization are independently tested and reported. Corpus requirements do not assert that every consumer evaluates them correctly. A pass must remain scoped to supported metrics and successful materialization. Missing capability: `consumer_side`.

See [completion criteria](coverage-policy.md) for purpose-specific gates and
the distinction between absent evidence, absent metrics and producer support.
