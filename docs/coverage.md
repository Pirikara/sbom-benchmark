# Authored contract coverage

These 61 cases are minimized first-party metadata fixtures, not 61 real projects.
The seven observed images remain a separate population. No scanner has been used
to choose these expected answers. Format references and exact assertions are
recorded in each case descriptor and expectations document.

The table describes assertions, not complete support for every feature of a format.
Peer occurrences, marker activation, installation, and archive authenticity are
unscored unless a population explicitly defines them.

This case inventory is not a specification-completeness assessment. Use the
[specification matrix](coverage-matrix.md) and [completion criteria](coverage-policy.md)
to distinguish assertions, applicable gaps, input-specific non-applicability and
unassessed requirements. The current audit does not establish sufficiency.

| Input family | Condition | Asserted metrics | Case |
| --- | --- | --- | --- |
| npm | npm alias lock contract | coordinate_recall, coordinate_precision, dependency_edges, declared_distribution_urls | [npm-alias-lock-contract](../cases/npm-alias-lock-contract/case.json) |
| python | python installed metadata contract | coordinate_recall, coordinate_precision, forbidden_packages | [python-installed-metadata-contract](../cases/python-installed-metadata-contract/case.json) |
| npm | nested copies retain two versions of one dependency | coordinate_recall, coordinate_precision, dependency_edges | [npm-v1-nested-versions-contract](../cases/npm-v1-nested-versions-contract/case.json) |
| npm | locked dev and platform-optional records remain visible | coordinate_recall, coordinate_precision | [npm-dev-optional-records-contract](../cases/npm-dev-optional-records-contract/case.json) |
| npm | shrinkwrap records carry declared distribution URLs | coordinate_recall, coordinate_precision, declared_distribution_urls | [npm-shrinkwrap-contract](../cases/npm-shrinkwrap-contract/case.json) |
| npm | installed scoped metadata is independent of ordinary README text | coordinate_recall, coordinate_precision, forbidden_packages | [npm-installed-scoped-package-contract](../cases/npm-installed-scoped-package-contract/case.json) |
| pnpm | v9 packages and snapshots describe a dependency edge | coordinate_recall, coordinate_precision, dependency_edges | [pnpm-v9-snapshots-contract](../cases/pnpm-v9-snapshots-contract/case.json) |
| pnpm | two peer contexts retain all distinct package coordinates | coordinate_recall, coordinate_precision | [pnpm-peer-contexts-contract](../cases/pnpm-peer-contexts-contract/case.json) |
| pnpm | v6 slash-prefixed scoped package keys | coordinate_recall, coordinate_precision, dependency_edges | [pnpm-v6-scoped-key-contract](../cases/pnpm-v6-scoped-key-contract/case.json) |
| yarn | multiple descriptors name one locked coordinate | coordinate_recall, coordinate_precision, dependency_edges | [yarn-classic-selector-union-contract](../cases/yarn-classic-selector-union-contract/case.json) |
| yarn | Berry npm resolutions retain scoped identities | coordinate_recall, coordinate_precision, dependency_edges | [yarn-berry-npm-contract](../cases/yarn-berry-npm-contract/case.json) |
| yarn | different ranges select different versions | coordinate_recall, coordinate_precision | [yarn-classic-two-versions-contract](../cases/yarn-classic-two-versions-contract/case.json) |
| bun | text lock package arrays and dependency metadata | coordinate_recall, coordinate_precision, dependency_edges | [bun-text-registry-contract](../cases/bun-text-registry-contract/case.json) |
| bun | text lock scoped package names | coordinate_recall, coordinate_precision | [bun-text-scoped-contract](../cases/bun-text-scoped-contract/case.json) |
| deno | Deno v4 npm specifiers and package records | coordinate_recall, coordinate_precision | [deno-v4-npm-contract](../cases/deno-v4-npm-contract/case.json) |
| deno | Deno JSR package identities have their own ecosystem | coordinate_recall, coordinate_precision | [deno-v4-jsr-contract](../cases/deno-v4-jsr-contract/case.json) |
| deno | multiple resolved versions remain distinct | coordinate_recall, coordinate_precision | [deno-v4-two-npm-versions-contract](../cases/deno-v4-two-npm-versions-contract/case.json) |
| uv | registry packages and dependency references | coordinate_recall, coordinate_precision, dependency_edges | [uv-registry-dependency-contract](../cases/uv-registry-dependency-contract/case.json) |
| uv | alternative versions with mutually exclusive Python markers | coordinate_recall, coordinate_precision | [uv-environment-forks-contract](../cases/uv-environment-forks-contract/case.json) |
| poetry | main and dev groups both have concrete locked records | coordinate_recall, coordinate_precision, dependency_edges | [poetry-v2-groups-contract](../cases/poetry-v2-groups-contract/case.json) |
| poetry | multiple versions and their marker declarations | coordinate_recall, coordinate_precision | [poetry-marker-forks-contract](../cases/poetry-marker-forks-contract/case.json) |
| pipenv | default and development lock records | coordinate_recall, coordinate_precision | [pipenv-default-develop-contract](../cases/pipenv-default-develop-contract/case.json) |
| pip | constraints alone do not introduce dependencies | coordinate_recall, coordinate_precision, forbidden_packages | [requirements-includes-constraints-contract](../cases/requirements-includes-constraints-contract/case.json) |
| go | direct and indirect require declarations | coordinate_recall, coordinate_precision | [go-direct-indirect-contract](../cases/go-direct-indirect-contract/case.json) |
| go | pseudo-versions and toolchain directives have different roles | coordinate_recall, coordinate_precision | [go-pseudo-version-contract](../cases/go-pseudo-version-contract/case.json) |
| cargo | registry and Git-sourced package records | coordinate_recall, coordinate_precision, dependency_edges | [cargo-v4-git-contract](../cases/cargo-v4-git-contract/case.json) |
| cargo | dependency disambiguation by package version | coordinate_recall, coordinate_precision, dependency_edges | [cargo-v3-two-versions-contract](../cases/cargo-v3-two-versions-contract/case.json) |
| composer | production and development package arrays | coordinate_recall, coordinate_precision, dependency_edges | [composer-lock-dev-contract](../cases/composer-lock-dev-contract/case.json) |
| composer | Composer v2 installed.json package records | coordinate_recall, coordinate_precision, dependency_edges | [composer-installed-runtime-contract](../cases/composer-installed-runtime-contract/case.json) |
| bundler | locked transitive gem dependency | coordinate_recall, coordinate_precision, dependency_edges | [bundler-registry-contract](../cases/bundler-registry-contract/case.json) |
| bundler | platform-specific variants share one name/version coordinate | coordinate_recall, coordinate_precision | [bundler-platform-variants-contract](../cases/bundler-platform-variants-contract/case.json) |
| nuget | framework-specific selected versions | coordinate_recall, coordinate_precision | [nuget-lock-frameworks-contract](../cases/nuget-lock-frameworks-contract/case.json) |
| nuget | package and project entries in the same assets target | coordinate_recall, coordinate_precision | [nuget-assets-project-boundary-contract](../cases/nuget-assets-project-boundary-contract/case.json) |
| swift | resolved identities and exact tagged versions | coordinate_recall, coordinate_precision | [swift-v3-pins-contract](../cases/swift-v3-pins-contract/case.json) |
| maven | literal version properties in dependency declarations | coordinate_recall, coordinate_precision | [maven-property-version-contract](../cases/maven-property-version-contract/case.json) |
| apk | two installed records and one dependency declaration | coordinate_recall, coordinate_precision, dependency_edges | [apk-v2-installed-records-contract](../cases/apk-v2-installed-records-contract/case.json) |
| dpkg | epoch preservation and configuration-only records | coordinate_recall, coordinate_precision, forbidden_packages | [dpkg-epoch-status-contract](../cases/dpkg-epoch-status-contract/case.json) |
| renv | repository and Git package records | coordinate_recall, coordinate_precision | [renv-source-records-contract](../cases/renv-source-records-contract/case.json) |
| conda | Conda prefix records and build strings | coordinate_recall, coordinate_precision | [conda-installed-prefix-contract](../cases/conda-installed-prefix-contract/case.json) |
| gemspec | a dynamic root version remains unknown | coordinate_recall, coordinate_precision | [gemspec-unknown-root-version-contract](../cases/gemspec-unknown-root-version-contract/case.json) |
| python | single-file egg-info carries installed metadata | coordinate_recall, coordinate_precision | [python-legacy-egg-info-contract](../cases/python-legacy-egg-info-contract/case.json) |
| pyproject | Static PEP 621 dependencies, optional declarations, and unresolved direct sources without a lockfile | coordinate_recall, coordinate_precision, forbidden_packages | [pyproject-static-declarations-contract](../cases/pyproject-static-declarations-contract/case.json) |
| pyproject | PEP 735 groups, normalized include names, and repeated includes | coordinate_recall, coordinate_precision | [pyproject-dependency-groups-contract](../cases/pyproject-dependency-groups-contract/case.json) |
| pip | Conventional development and optional requirements filenames | coordinate_recall, coordinate_precision, forbidden_packages | [requirements-named-entrypoints-contract](../cases/requirements-named-entrypoints-contract/case.json) |
| maven | Version ranges and unresolved properties retain versionless declarations | coordinate_recall, coordinate_precision | [maven-version-requirements-contract](../cases/maven-version-requirements-contract/case.json) |
| pip | Git refs, source subdirectories and URL semicolons | coordinate_recall, coordinate_precision, declared_origins | [requirements-direct-origins-contract](../cases/requirements-direct-origins-contract/case.json) |
| pyproject | Direct sources preserve URI identity and unknown versions | coordinate_recall, coordinate_precision, declared_origins | [pyproject-direct-origins-contract](../cases/pyproject-direct-origins-contract/case.json) |
| pipenv | Explicit mirror, Git revision and archive locators | coordinate_recall, coordinate_precision, declared_origins | [pipenv-declared-origins-contract](../cases/pipenv-declared-origins-contract/case.json) |
| poetry | Resolved Git revision and archive locator | coordinate_recall, coordinate_precision, declared_origins | [poetry-declared-origins-contract](../cases/poetry-declared-origins-contract/case.json) |
| pdm | Direct Git and archive locators | coordinate_recall, coordinate_precision, declared_origins | [pdm-declared-origins-contract](../cases/pdm-declared-origins-contract/case.json) |
| pdm | Locked default/optional/development records and package edges | coordinate_recall, coordinate_precision, dependency_edges | [pdm-locked-groups-contract](../cases/pdm-locked-groups-contract/case.json) |
| npm | tarball and Git locators stay distinct from an unspecified source | coordinate_recall, coordinate_precision, declared_origins, dependency_edges | [npm-v3-declared-origins-contract](../cases/npm-v3-declared-origins-contract/case.json) |
| npm | a Git locator is not a distribution version | coordinate_recall, coordinate_precision, declared_origins, dependency_edges | [npm-v1-git-origins-contract](../cases/npm-v1-git-origins-contract/case.json) |
| cargo | sparse, Git and registry-index declarations retain their sources | coordinate_recall, coordinate_precision, declared_origins, dependency_edges | [cargo-alternate-origins-contract](../cases/cargo-alternate-origins-contract/case.json) |
| cargo | a qualified dependency selects one of two locked versions | coordinate_recall, coordinate_precision, declared_origins, dependency_edges | [cargo-qualified-source-edges-contract](../cases/cargo-qualified-source-edges-contract/case.json) |
| nuget | case-insensitive dependency edges do not attribute configured feeds | coordinate_recall, coordinate_precision, declared_origins, dependency_edges | [nuget-lock-origins-edges-contract](../cases/nuget-lock-origins-edges-contract/case.json) |
| nuget | restored package edges stay separate from feed configuration | coordinate_recall, coordinate_precision, declared_origins, dependency_edges | [nuget-assets-origins-edges-contract](../cases/nuget-assets-origins-edges-contract/case.json) |
| nuget | flat records do not identify feeds or package edges | coordinate_recall, coordinate_precision, declared_origins | [nuget-packages-config-origins-contract](../cases/nuget-packages-config-origins-contract/case.json) |
| swift | release and branch pins preserve separate version and revision | coordinate_recall, coordinate_precision, declared_origins | [swift-v1-declared-origins-contract](../cases/swift-v1-declared-origins-contract/case.json) |
| swift | semantic release and revision-only pins preserve their locators | coordinate_recall, coordinate_precision, declared_origins | [swift-v2-declared-origins-contract](../cases/swift-v2-declared-origins-contract/case.json) |
| swift | registry identity and original SCM do not establish a registry URL | coordinate_recall, coordinate_precision, declared_origins | [swift-v3-registry-origin-boundary-contract](../cases/swift-v3-registry-origin-boundary-contract/case.json) |

## Scored fields by ecosystem

Counts below are separately scoped populations, not independent project samples.
A zero means this field has no assertion in that ecosystem yet. Origin facts
count explicit URL/ref declarations; empty-origin packages check that configuration
or unrelated URLs do not become explicit acquisition claims.

| Ecosystem | Coordinates | Dependency edges | Origins: populations | Explicit origin facts | Empty-origin packages |
| --- | ---: | ---: | ---: | ---: | ---: |
| apk | 4 | 1 | 0 | 0 | 0 |
| cargo | 4 | 4 | 2 | 6 | 0 |
| composer | 3 | 2 | 0 | 0 | 0 |
| conda | 1 | 0 | 0 | 0 | 0 |
| deb | 5 | 0 | 0 | 0 | 0 |
| gem | 4 | 1 | 0 | 0 | 0 |
| golang | 2 | 0 | 0 | 0 | 0 |
| jsr | 1 | 0 | 0 | 0 | 0 |
| maven | 2 | 0 | 0 | 0 | 0 |
| npm | 18 | 9 | 2 | 4 | 1 |
| nuget | 5 | 2 | 3 | 0 | 7 |
| pypi | 20 | 3 | 5 | 12 | 0 |
| r | 2 | 0 | 0 | 0 | 0 |
| swift | 4 | 0 | 3 | 5 | 1 |

NuGet origin assertions currently check absence of unsupported feed attribution.
They do not test positive source attribution from `.nupkg.metadata` or restore logs.
SwiftPM pin assertions cover declared locators and revisions; pin lists do not
establish package dependency edges.

## Deliberate gaps

This corpus does not currently establish complete ecosystem coverage, physical
placement counts, context-preserving peer graphs, evaluated platform markers,
runtime reachability, artifact-content verification, or universal precision.
It contains authored format contracts and recorded installed populations, not
a substitute for independently measured large-scale software-project samples.
