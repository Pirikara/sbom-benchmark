# Authored contract coverage

These 127 cases are minimized first-party metadata fixtures, not real projects.
The seven observed images remain a separate population. No scanner has been used
to choose these expected answers. Format references and exact assertions are
recorded in each case descriptor and expectations document.

The table describes assertions, not complete support for every feature of a format.
Peer occurrences, marker activation, installation, and archive authenticity are
unscored unless a population explicitly defines them.

| Input family | Condition | Asserted metrics | Case |
| --- | --- | --- | --- |
| npm | npm alias lock contract | coordinate_recall, coordinate_precision, dependency_edges, declared_distribution_urls | [npm-alias-lock-contract](../cases/npm-alias-lock-contract/case.json) |
| python | python installed metadata contract | coordinate_recall, coordinate_precision, forbidden_packages, dependency_edges | [python-installed-metadata-contract](../cases/python-installed-metadata-contract/case.json) |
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
| deno | Deno v4 npm specifiers and package records | coordinate_recall, coordinate_precision, dependency_edges | [deno-v4-npm-contract](../cases/deno-v4-npm-contract/case.json) |
| deno | Deno JSR package identities have their own ecosystem | coordinate_recall, coordinate_precision | [deno-v4-jsr-contract](../cases/deno-v4-jsr-contract/case.json) |
| deno | multiple resolved versions remain distinct | coordinate_recall, coordinate_precision | [deno-v4-two-npm-versions-contract](../cases/deno-v4-two-npm-versions-contract/case.json) |
| uv | registry packages and dependency references | coordinate_recall, coordinate_precision, dependency_edges, declared_origins | [uv-registry-dependency-contract](../cases/uv-registry-dependency-contract/case.json) |
| uv | alternative versions with mutually exclusive Python markers | coordinate_recall, coordinate_precision, declared_origins | [uv-environment-forks-contract](../cases/uv-environment-forks-contract/case.json) |
| poetry | main and dev groups both have concrete locked records | coordinate_recall, coordinate_precision, dependency_edges | [poetry-v2-groups-contract](../cases/poetry-v2-groups-contract/case.json) |
| poetry | multiple versions and their marker declarations | coordinate_recall, coordinate_precision | [poetry-marker-forks-contract](../cases/poetry-marker-forks-contract/case.json) |
| pipenv | default and development lock records | coordinate_recall, coordinate_precision | [pipenv-default-develop-contract](../cases/pipenv-default-develop-contract/case.json) |
| pip | constraints alone do not introduce dependencies | coordinate_recall, coordinate_precision, forbidden_packages | [requirements-includes-constraints-contract](../cases/requirements-includes-constraints-contract/case.json) |
| go | direct and indirect require declarations | coordinate_recall, coordinate_precision | [go-direct-indirect-contract](../cases/go-direct-indirect-contract/case.json) |
| go | pseudo-versions and toolchain directives have different roles | coordinate_recall, coordinate_precision | [go-pseudo-version-contract](../cases/go-pseudo-version-contract/case.json) |
| cargo | registry and Git-sourced package records | coordinate_recall, coordinate_precision, dependency_edges | [cargo-v4-git-contract](../cases/cargo-v4-git-contract/case.json) |
| cargo | dependency disambiguation by package version | coordinate_recall, coordinate_precision, dependency_edges | [cargo-v3-two-versions-contract](../cases/cargo-v3-two-versions-contract/case.json) |
| composer | production and development package arrays | coordinate_recall, coordinate_precision, dependency_edges, declared_origins | [composer-lock-dev-contract](../cases/composer-lock-dev-contract/case.json) |
| composer | Composer v2 installed.json package records | coordinate_recall, coordinate_precision, dependency_edges, recorded_origins | [composer-installed-runtime-contract](../cases/composer-installed-runtime-contract/case.json) |
| bundler | locked transitive gem dependency | coordinate_recall, coordinate_precision, dependency_edges, declared_origins | [bundler-registry-contract](../cases/bundler-registry-contract/case.json) |
| bundler | platform-specific variants share one name/version coordinate | coordinate_recall, coordinate_precision | [bundler-platform-variants-contract](../cases/bundler-platform-variants-contract/case.json) |
| nuget | framework-specific selected versions | coordinate_recall, coordinate_precision | [nuget-lock-frameworks-contract](../cases/nuget-lock-frameworks-contract/case.json) |
| nuget | package and project entries in the same assets target | coordinate_recall, coordinate_precision | [nuget-assets-project-boundary-contract](../cases/nuget-assets-project-boundary-contract/case.json) |
| swift | resolved identities and exact tagged versions | coordinate_recall, coordinate_precision | [swift-v3-pins-contract](../cases/swift-v3-pins-contract/case.json) |
| maven | literal version properties in dependency declarations | coordinate_recall, coordinate_precision | [maven-property-version-contract](../cases/maven-property-version-contract/case.json) |
| apk | two installed records and one dependency declaration | coordinate_recall, coordinate_precision, dependency_edges | [apk-v2-installed-records-contract](../cases/apk-v2-installed-records-contract/case.json) |
| dpkg | epoch preservation and configuration-only records | coordinate_recall, coordinate_precision, forbidden_packages, dependency_edges | [dpkg-epoch-status-contract](../cases/dpkg-epoch-status-contract/case.json) |
| renv | repository and Git package records | coordinate_recall, coordinate_precision, declared_origins | [renv-source-records-contract](../cases/renv-source-records-contract/case.json) |
| conda | Conda prefix records and build strings | coordinate_recall, coordinate_precision, recorded_origins, dependency_edges | [conda-installed-prefix-contract](../cases/conda-installed-prefix-contract/case.json) |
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
| conan | explicit graph nodes and host/build contexts | coordinate_recall, coordinate_precision, dependency_edges, declared_origins | [conan-v1-host-build-contract](../cases/conan-v1-host-build-contract/case.json) |
| conan | retained candidates do not establish a selected graph | coordinate_recall, coordinate_precision, dependency_edges, declared_origins | [conan-v2-candidate-set-contract](../cases/conan-v2-candidate-set-contract/case.json) |
| gradle | configuration-specific module versions and empty configurations | coordinate_recall, coordinate_precision, dependency_edges, declared_origins | [gradle-configurations-contract](../cases/gradle-configurations-contract/case.json) |
| pub | hosted, Git subdirectory and local locked records | coordinate_recall, coordinate_precision, dependency_edges, declared_origins | [pub-hosted-git-path-contract](../cases/pub-hosted-git-path-contract/case.json) |
| pub | a legacy scalar hosted description has no explicit locator | coordinate_recall, coordinate_precision, dependency_edges, declared_origins | [pub-legacy-hosted-contract](../cases/pub-legacy-hosted-contract/case.json) |
| julia | registry, Git and local records | coordinate_recall, coordinate_precision, dependency_edges, declared_origins | [julia-v1-sources-contract](../cases/julia-v1-sources-contract/case.json) |
| julia | UUID-selected duplicate names and a versionless module | coordinate_recall, coordinate_precision, dependency_edges, declared_origins | [julia-v2-uuid-dependencies-contract](../cases/julia-v2-uuid-dependencies-contract/case.json) |
| mix | Hex package aliases, Git revisions and absent optional entries | coordinate_recall, coordinate_precision, dependency_edges, declared_origins | [mix-hex-git-contract](../cases/mix-hex-git-contract/case.json) |
| cocoapods | subspecs, declared spec repository and Git checkout | coordinate_recall, coordinate_precision, declared_origins, dependency_edges | [cocoapods-subspec-sources-contract](../cases/cocoapods-subspec-sources-contract/case.json) |
| rebar | package alias and immutable Git source without a release version | coordinate_recall, coordinate_precision, declared_origins, dependency_edges | [rebar-v1.1-git-contract](../cases/rebar-v1.1-git-contract/case.json) |
| rebar | Git subdirectory and lock depth without inferred edges | coordinate_recall, coordinate_precision, declared_origins, dependency_edges | [rebar-v1.2-git-subdir-contract](../cases/rebar-v1.2-git-subdir-contract/case.json) |
| cabal | exact version pins and non-version constraints | coordinate_recall, coordinate_precision, declared_origins, dependency_edges | [cabal-freeze-constraints-contract](../cases/cabal-freeze-constraints-contract/case.json) |
| stack | completed Hackage pins remain distinct from snapshot locations | coordinate_recall, coordinate_precision, declared_origins, dependency_edges | [stack-completed-hackage-contract](../cases/stack-completed-hackage-contract/case.json) |
| jar | physically bundled metadata inventory | coordinate_recall, coordinate_precision, declared_origins, forbidden_packages | [jar-bundled-inventory-contract](../cases/jar-bundled-inventory-contract/case.json) |
| war | physically bundled metadata inventory | coordinate_recall, coordinate_precision, declared_origins, forbidden_packages | [war-provided-inventory-contract](../cases/war-provided-inventory-contract/case.json) |
| wheel | artifact identity without an installed dependency population | coordinate_recall, coordinate_precision, declared_origins, dependency_edges, forbidden_packages | [wheel-artifact-identity-contract](../cases/wheel-artifact-identity-contract/case.json) |
| nuget-archive | nuspec identity and external requirements | coordinate_recall, coordinate_precision, declared_origins, dependency_edges, forbidden_packages | [nuget-artifact-identity-contract](../cases/nuget-artifact-identity-contract/case.json) |
| deb-archive | epoch and control identity override the filename | coordinate_recall, coordinate_precision, declared_origins, dependency_edges, forbidden_packages | [deb-artifact-epoch-contract](../cases/deb-artifact-epoch-contract/case.json) |
| rpm-archive | header epoch and identity override the filename | coordinate_recall, coordinate_precision, declared_origins, dependency_edges, forbidden_packages | [rpm-artifact-epoch-contract](../cases/rpm-artifact-epoch-contract/case.json) |
| rpmdb | capability-selected dependency and epoch | coordinate_recall, coordinate_precision, declared_origins, dependency_edges | [rpm-sqlite-capability-contract](../cases/rpm-sqlite-capability-contract/case.json) |

| cargo | Cargo source-qualified equal-version records preserve occurrence-specific registry and Git origins | coordinate_precision, coordinate_recall, declared_origins, dependency_edges, source_records | [cargo-equal-version-source-records-contract](../cases/cargo-equal-version-source-records-contract/case.json) |
| npm, pypi | Equal names and versions in npm and Python retain separate ecosystem and source identities | coordinate_precision, coordinate_recall, declared_origins | [mixed-same-name-origins-contract](../cases/mixed-same-name-origins-contract/case.json) |
| npm | A valid dependency-free npm lock contains no external package records | empty_inventory | [npm-empty-lock-contract](../cases/npm-empty-lock-contract/case.json) |
| npm | npm interaction row 1: diamond, shared, single, same, fresh | coordinate_precision, coordinate_recall, declared_origins, dependency_edges, source_records | [npm-interactions-01-contract](../cases/npm-interactions-01-contract/case.json) |
| npm | npm interaction row 2: diamond, split, nested, two, stale | coordinate_precision, coordinate_recall, declared_origins, dependency_edges, source_records | [npm-interactions-02-contract](../cases/npm-interactions-02-contract/case.json) |
| npm | npm interaction row 3: cycle, shared, single, two, stale | coordinate_precision, coordinate_recall, declared_origins, dependency_edges, source_records | [npm-interactions-03-contract](../cases/npm-interactions-03-contract/case.json) |
| npm | npm interaction row 4: cycle, split, nested, same, fresh | coordinate_precision, coordinate_recall, declared_origins, dependency_edges, source_records | [npm-interactions-04-contract](../cases/npm-interactions-04-contract/case.json) |
| npm | npm interaction row 5: missing, shared, nested, same, stale | coordinate_precision, coordinate_recall, declared_origins, dependency_edges, forbidden_packages, source_records | [npm-interactions-05-contract](../cases/npm-interactions-05-contract/case.json) |
| npm | npm interaction row 6: missing, split, single, two, fresh | coordinate_precision, coordinate_recall, declared_origins, dependency_edges, forbidden_packages, source_records | [npm-interactions-06-contract](../cases/npm-interactions-06-contract/case.json) |
| npm | Workspace links retain equal-version package records with different explicit archive sources | coordinate_precision, coordinate_recall, declared_origins, source_records | [npm-workspace-split-sources-contract](../cases/npm-workspace-split-sources-contract/case.json) |
| pypi | Declared registry and installation-recorded archive remain distinct for the same Python coordinate | coordinate_precision, coordinate_recall, declared_origins, recorded_origins | [python-declared-installed-origin-boundary-contract](../cases/python-declared-installed-origin-boundary-contract/case.json) |
| pypi | Installed Python cycle keeps both directed edges without inventing an absent distribution | coordinate_precision, coordinate_recall, dependency_edges, forbidden_packages | [python-installed-cycle-missing-contract](../cases/python-installed-cycle-missing-contract/case.json) |
| npm, pypi | Package-like prose next to dependency-free metadata does not create npm or Python package records | empty_inventory | [readme-package-noise-contract](../cases/readme-package-noise-contract/case.json) |

| python | poetry pinned base forks | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, source_records, root_dependencies | [poetry-pinned-base-forks-contract](../cases/poetry-pinned-base-forks-contract/case.json) |
| python | poetry pinned extra forks | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, source_records, root_dependencies | [poetry-pinned-extra-forks-contract](../cases/poetry-pinned-extra-forks-contract/case.json) |
| python | poetry pinned group forks | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, source_records, root_dependencies | [poetry-pinned-group-forks-contract](../cases/poetry-pinned-group-forks-contract/case.json) |
| python | uv interactions 01 | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, source_records, root_dependencies | [uv-interactions-01-contract](../cases/uv-interactions-01-contract/case.json) |
| python | uv interactions 02 | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, source_records, root_dependencies | [uv-interactions-02-contract](../cases/uv-interactions-02-contract/case.json) |
| python | uv interactions 03 | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, source_records, root_dependencies | [uv-interactions-03-contract](../cases/uv-interactions-03-contract/case.json) |
| python | uv interactions 04 | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, source_records, root_dependencies | [uv-interactions-04-contract](../cases/uv-interactions-04-contract/case.json) |
| python | uv interactions 05 | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, source_records, root_dependencies | [uv-interactions-05-contract](../cases/uv-interactions-05-contract/case.json) |
| python | uv interactions 06 | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, source_records, root_dependencies | [uv-interactions-06-contract](../cases/uv-interactions-06-contract/case.json) |
| python | uv interactions 07 | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, source_records, root_dependencies | [uv-interactions-07-contract](../cases/uv-interactions-07-contract/case.json) |
| python | uv interactions 08 | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, source_records, root_dependencies | [uv-interactions-08-contract](../cases/uv-interactions-08-contract/case.json) |
| python | uv interactions 09 | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, source_records, root_dependencies | [uv-interactions-09-contract](../cases/uv-interactions-09-contract/case.json) |

| maven | maven interactions 01 | coordinate_recall, coordinate_precision, declared_origins, dependency_edges, root_dependencies | [maven-interactions-01-contract](../cases/maven-interactions-01-contract/case.json) |
| maven | maven interactions 02 | coordinate_recall, coordinate_precision, declared_origins, dependency_edges, root_dependencies | [maven-interactions-02-contract](../cases/maven-interactions-02-contract/case.json) |
| maven | maven interactions 03 | coordinate_recall, coordinate_precision, declared_origins, dependency_edges, root_dependencies | [maven-interactions-03-contract](../cases/maven-interactions-03-contract/case.json) |
| maven | maven interactions 04 | coordinate_recall, coordinate_precision, declared_origins, dependency_edges, root_dependencies | [maven-interactions-04-contract](../cases/maven-interactions-04-contract/case.json) |
| maven | maven interactions 05 | coordinate_recall, coordinate_precision, declared_origins, dependency_edges, root_dependencies | [maven-interactions-05-contract](../cases/maven-interactions-05-contract/case.json) |
| maven | maven interactions 06 | coordinate_recall, coordinate_precision, declared_origins, dependency_edges, root_dependencies | [maven-interactions-06-contract](../cases/maven-interactions-06-contract/case.json) |
| maven | maven interactions 07 | coordinate_recall, coordinate_precision, declared_origins, dependency_edges, root_dependencies | [maven-interactions-07-contract](../cases/maven-interactions-07-contract/case.json) |
| maven | maven interactions 08 | coordinate_recall, coordinate_precision, declared_origins, dependency_edges, root_dependencies | [maven-interactions-08-contract](../cases/maven-interactions-08-contract/case.json) |
| maven | maven interactions 09 | coordinate_recall, coordinate_precision, declared_origins, dependency_edges, root_dependencies | [maven-interactions-09-contract](../cases/maven-interactions-09-contract/case.json) |
| maven | maven managed precedence | coordinate_recall, coordinate_precision, declared_origins, dependency_edges, root_dependencies | [maven-managed-precedence-contract](../cases/maven-managed-precedence-contract/case.json) |
| maven | maven managed reordered | coordinate_recall, coordinate_precision, declared_origins, dependency_edges, root_dependencies | [maven-managed-reordered-contract](../cases/maven-managed-reordered-contract/case.json) |

| nuget | nuget assets reordered | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies | [nuget-assets-reordered-contract](../cases/nuget-assets-reordered-contract/case.json) |
| nuget | nuget assets rid project | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies | [nuget-assets-rid-project-contract](../cases/nuget-assets-rid-project-contract/case.json) |
| nuget | nuget interactions 01 | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies | [nuget-interactions-01-contract](../cases/nuget-interactions-01-contract/case.json) |
| nuget | nuget interactions 02 | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies | [nuget-interactions-02-contract](../cases/nuget-interactions-02-contract/case.json) |
| nuget | nuget interactions 03 | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies | [nuget-interactions-03-contract](../cases/nuget-interactions-03-contract/case.json) |
| nuget | nuget interactions 04 | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies | [nuget-interactions-04-contract](../cases/nuget-interactions-04-contract/case.json) |
| nuget | nuget interactions 05 | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies | [nuget-interactions-05-contract](../cases/nuget-interactions-05-contract/case.json) |
| nuget | nuget interactions 06 | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies | [nuget-interactions-06-contract](../cases/nuget-interactions-06-contract/case.json) |
| nuget | nuget interactions 07 | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies | [nuget-interactions-07-contract](../cases/nuget-interactions-07-contract/case.json) |
| nuget | nuget interactions 08 | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies | [nuget-interactions-08-contract](../cases/nuget-interactions-08-contract/case.json) |

## Scored fields by ecosystem

Counts are scoped populations, not independent project samples or accuracy
scores. Declared and installation-recorded source assertions are kept separate.

| Ecosystem | Coordinates | Package edges | Root declarations | Declared origins | Recorded origins | Source records | Empty inventories |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| apk | 4 | 1 | 0 | 0 | 0 | 0 | 0 |
| cargo | 5 | 5 | 0 | 3 | 0 | 1 | 0 |
| cocoapods | 1 | 1 | 0 | 1 | 0 | 0 | 0 |
| composer | 3 | 2 | 0 | 1 | 1 | 0 | 0 |
| conan | 2 | 2 | 0 | 2 | 0 | 0 | 0 |
| conda | 1 | 1 | 0 | 0 | 1 | 0 | 0 |
| deb | 6 | 2 | 0 | 1 | 0 | 0 | 0 |
| gem | 4 | 1 | 0 | 1 | 0 | 0 | 0 |
| golang | 2 | 0 | 0 | 0 | 0 | 0 | 0 |
| hackage | 2 | 2 | 0 | 2 | 0 | 0 | 0 |
| hex | 3 | 3 | 0 | 3 | 0 | 0 | 0 |
| jsr | 1 | 0 | 0 | 0 | 0 | 0 | 0 |
| julia | 2 | 2 | 0 | 2 | 0 | 0 | 0 |
| maven | 16 | 12 | 11 | 14 | 0 | 0 | 0 |
| npm | 26 | 16 | 0 | 10 | 0 | 7 | 2 |
| nuget | 16 | 13 | 10 | 14 | 0 | 0 | 0 |
| pub | 2 | 2 | 0 | 2 | 0 | 0 | 0 |
| pypi | 37 | 18 | 12 | 22 | 1 | 12 | 1 |
| r | 2 | 0 | 0 | 1 | 0 | 0 | 0 |
| rpm | 2 | 2 | 0 | 2 | 0 | 0 | 0 |
| swift | 4 | 0 | 0 | 3 | 0 | 0 | 0 |

NuGet origin assertions currently reject unsupported feed attribution; they do
not test positive installation provenance. SwiftPM pins do not establish
package dependency edges. A zero means no assertion for that field, rather than
a producer failure. Counts include explicit empty edge/origin sets: for example,
Gradle and Conan 2 check that an inventory is not turned into a package graph.
Mix Git revisions are compared as source refs, not distribution versions.
Conan 2 populations inventory locked candidates, not selected installations.

## Deliberate gaps

This corpus does not currently establish complete ecosystem coverage, physical
placement counts, context-preserving peer graphs, evaluated platform markers,
runtime reachability, artifact-content verification, or universal precision.
It contains authored format contracts and recorded installed populations, not
a substitute for independently measured large-scale software-project samples.

## Input families not yet represented

The current basic contracts do not cover the following input families. This is
an outstanding work list, not an assertion that a producer lacks support. Add a
case link here when a listed family gains an executable contract; passing the
current cases does not close these gaps.

| Area | Missing shared contracts |
| --- | --- |
| Crystal | Shards lockfiles |
| Java / Scala | sbt locks |
| Go | Vendoring and compiled build metadata |
| CI dependencies | GitHub Actions workflows |
| Conda projects | conda-lock and Pixi locks |
| OS database variants | RPM Berkeley DB and NDB |
| Application metadata | WordPress plugin headers |

Within the newly represented families, Mix path dependencies need manifest/source
analysis because upstream Path SCM does not lock them. Gradle legacy locks,
Julia weak dependencies / manifest 2.1 registry records, and Pub SDK records
also remain outside these basic contracts. Coordinate identity in schema v1
cannot distinguish equal name/version pairs that differ only in Julia UUID or
Conan context; this limitation is not claimed as covered by adding cases.


The artifact populations cover names/versions of submitted JAR/WAR, Wheel,
NuGet, Debian and RPM files, not installation or runtime reachability. JAR/WAR
contracts include enclosing archives and physically nested libraries; dependency
and containment edges are not yet scored there. Source-only requirements inside
POM, METADATA, nuspec and control files are not additional bundled artifacts.
The RPM SQLite contract is an isolated two-package database built from first-party
empty-payload specs and queried independently with RPM. It is not an OS snapshot.
Archive variants, executable contents, signature verification, package hash metrics,
rich RPM requirements and file ownership links remain unscored.


## Interaction design: bounded pair coverage

The six `npm-interactions-*` contracts cover every two-factor value pair in
these five axes (48 pairs, drawn from 48 possible complete assignments):

| Axis | Values |
| --- | --- |
| Topology | Coordinate-level shared leaf (diamond), explicit cycle, missing target |
| Source | Shared archive host, occurrence-specific archive hosts |
| Layout | One project, two independent nested projects |
| Versions | Equal versions, two versions of the shared dependency |
| Manifest | Matches the recorded lock, deliberately stale declaration |

Each case includes `evidence/conditions.json`; data validation checks all 48
pairs remain represented. Validity is scoped to metadata inventory: stale or
missing-target locks are not asserted to be installable. A stale manifest does
not authorize silently replacing literal locked versions with declared ranges.
Workspace links have a separate contract and are not conflated with nested
independent projects. The `source_records` assertions check each record's input
file, decoded record pointer, coordinate and own declared sources. They do not
collapse equal-coordinate source facts into a single undifferentiated URL union.

This is complete pair coverage only for these explicitly selected npm factors,
not complete format coverage or statistical accuracy. It does not cover all
three-way interactions, cross-platform activation, malformed/unsupported input
outcomes, arbitrary file-order permutations, occurrence-level graphs, package
hashes or license normalization. Empty-inventory cases test dependency-free
metadata and metadata-looking prose alongside a recognized empty project;
README-only rejection is not reinterpreted as a successful empty scan.


## Python interaction design

Nine `uv-interactions-*` contracts cover all 37 two-factor value pairs among
36 possible complete assignments of these four factors:

| Axis | Values |
| --- | --- |
| Root scope | Base dependencies, optional extra `feature`, dependency group `dev` |
| Marker | Python-version boundary, Windows/non-Windows platform boundary |
| Primary source | Explicit registry, immutable Git ref, direct wheel URL |
| Locked forks | One recorded version, two versions in disjoint marker forks |

Data tests verify each factor against decoded `uv.lock` and `pyproject.toml`,
including scope tables, marker clauses, candidate versions, source declarations
and expected root targets. They also check existing npm factor labels against
actual locks/manifests; the npm source axis compares hosts, not URL equality.
Source-record selectors must reference their actual decoded package identities.

Three Poetry contracts independently check base/extra/group root declarations
and version-pinned package dependencies across two locked versions. The corpus
requires all recorded forks and locators, without selecting a host environment.
`root_dependencies` scores potential target/scope pairs; marker activation and
Boolean equivalence remain unscored. This is neither full Python format coverage
nor complete three-factor coverage, and the input checks are maintainer-authored,
not independent third-party review.


## Maven declaration interactions

Nine `maven-interactions-*` rows cover all 57 two-factor value pairs among
72 assignments of these five factors:

| Axis | Values |
| --- | --- |
| Version authority | Explicit direct version, same-POM management default, unavailable imported BOM |
| Properties | Literal versions, chained local properties |
| Scope | Default compile, explicit runtime, explicit test |
| Layout | Single POM, two independent nested projects |
| Parent descriptor | No parent, external parent coordinates with an empty relativePath |

Data tests compare factor claims with actual XML and expected target/scope sets.
The parent factor asserts only group/version from the literal parent descriptor.
It does not claim parent model inheritance. An absent external BOM leaves the
direct dependency version unknown; neither the BOM nor unused management
entries are package inventory. No package source can be proven by these POMs.

Two focused contracts cover explicit values overriding local management,
managed scope defaults, default jar/type/classifier matching and unused entries.
The second reverses dependency, management and property order without changing
semantics or expected coordinates/roots, providing one bounded metamorphic pair.
These are static declarations, not proof of a buildable or resolved project.
Local-parent inheritance, local BOM imports, profiles, actual reactor modules,
transitive mediation, repository selection and three-factor coverage remain gaps.


## NuGet restore-graph interactions

Eight `nuget-interactions-*` contracts cover all 48 two-factor value pairs across
48 assignments of these five factors. Target/version multiplicity is one factor
so the model never places two selected versions of an ID within the same TFM.

| Axis | Values |
| --- | --- |
| Format | packages.lock.json v2, project.assets.json v3 |
| Targets | Single TFM, two TFMs with equal versions, two TFMs with different versions |
| Project entry | Absent, present with an outgoing package dependency |
| Package graph | Chain, diamond |
| Feed configuration | One feed, two feeds with package-source mapping |

Data tests check factors, graph edges, project entries, target-scoped roots and
configuration against literal JSON/XML. Two focused cases add an assets object
order-invariance pair and a portable/RID target with framework-group fallback.
All target records remain inventory; the current host does not select a TFM/RID.

Project nodes are outside the NuGet distribution population. Potential project
targets include their recorded outgoing package links, without inventing which
projects the outer root references when lock metadata does not say. Input-record
project identities and physical graph placement are not asserted. Feed mappings
only restrict eligible endpoints: no per-package acquisition records are supplied.
Therefore the origin assertions are negative, not positive feed provenance.
MSBuild evaluation, restore execution, central package management, private-assets
flow, framework activation and installed package-cache sources remain gaps.
