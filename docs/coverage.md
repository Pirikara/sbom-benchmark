# Corpus coverage

These 786 cases are minimized first-party metadata fixtures, not real projects.
See [observed container images](#observed-container-images) for image inputs. No scanner has been used
to choose these expected answers. Format references and exact assertions are
recorded in each case descriptor and expectations document.
The [independent reader summary](validation.md#independent-reader-coverage)
reports which package assertions the validation job cross-checks.

Two more archive populations check six embedded JAR occurrences by owner, path, digest and identity.

Ten artifact populations check physical containment and archive references separately. The WAR includes both a provided library and a launcher JAR outside the library directories. The package edge column counts dependency assertions only.

The two RubyGems containment cases have identical outer gem metadata and
external dependency declarations. Removing the nested gem removes one
coordinate and its containment edge. RubyGems reads the package metadata and
the compressed payload, including embedded JARs where scored.

A second RubyGems pair keeps an exact runtime declaration and the original
notice file. The first payload lacks the declared coordinate. The second
carries the matching nested gem and scores its physical containment.

The installed gemspec pair keeps the three packages, version constraints and
legacy fallback declarations. Changing the typed dependency method from
runtime to development removes the sole runtime edge. The Ruby reader parses
these declarations with Ripper and keeps dynamic versions unknown.

The table describes assertions, not complete support for every feature of a format.
Peer occurrences, marker activation, installation, and archive authenticity are
unscored unless a population explicitly defines them.

| Input family | Condition | Asserted metrics | Case |
| --- | --- | --- | --- |
| cargo | Left selects the registry and right selects Git for the same name and version. | coordinate_recall, coordinate_precision, declared_origins, dependency_edges, source_records, record_dependencies | [cargo-record-left-registry-contract](../cases/cargo-record-left-registry-contract/case.json) |
| cargo | Left selects Git and right selects the registry for the same name and version. | coordinate_recall, coordinate_precision, declared_origins, dependency_edges, source_records, record_dependencies | [cargo-record-left-git-contract](../cases/cargo-record-left-git-contract/case.json) |
| npm | The shared package declares an archive at the top level, Git under left and no source under right. | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, source_records | [npm-record-git-left-contract](../cases/npm-record-git-left-contract/case.json) |
| npm | The shared package declares an archive at the top level, Git under right and no source under left. | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, source_records | [npm-record-git-right-contract](../cases/npm-record-git-right-contract/case.json) |
| npm | One locked dependency with no accompanying prose. | coordinate_recall, coordinate_precision, dependency_edges, root_dependencies, forbidden_packages | [npm-readme-baseline-contract](../cases/npm-readme-baseline-contract/case.json) |
| npm | A README example leaves the single locked dependency unchanged. | coordinate_recall, coordinate_precision, dependency_edges, root_dependencies, forbidden_packages | [npm-readme-noise-contract](../cases/npm-readme-noise-contract/case.json) |
| maven | The child inherits a version from the local parent. | coordinate_recall, coordinate_precision, dependency_edges, root_dependencies, declared_origins, forbidden_packages | [maven-local-parent-default-contract](../cases/maven-local-parent-default-contract/case.json) |
| maven | The child overrides a locally managed version. | coordinate_recall, coordinate_precision, dependency_edges, root_dependencies, declared_origins, forbidden_packages | [maven-local-parent-override-contract](../cases/maven-local-parent-override-contract/case.json) |
| maven | An imported local BOM supplies the direct version. | coordinate_recall, coordinate_precision, dependency_edges, root_dependencies, declared_origins, forbidden_packages | [maven-local-bom-default-contract](../cases/maven-local-bom-default-contract/case.json) |
| maven | Project management overrides the imported local BOM. | coordinate_recall, coordinate_precision, dependency_edges, root_dependencies, declared_origins, forbidden_packages | [maven-local-bom-override-contract](../cases/maven-local-bom-override-contract/case.json) |
| maven | Importing alpha-bom first selects core 1.2.3. | coordinate_recall, coordinate_precision, dependency_edges, root_dependencies, declared_origins, forbidden_packages | [maven-bom-alpha-first-contract](../cases/maven-bom-alpha-first-contract/case.json) |
| maven | Importing beta-bom first selects core 2.0.0. | coordinate_recall, coordinate_precision, dependency_edges, root_dependencies, declared_origins, forbidden_packages | [maven-bom-beta-first-contract](../cases/maven-bom-beta-first-contract/case.json) |
| pnpm | A legacy importer locks a registry package named node alongside runtime declarations. | coordinate_recall, coordinate_precision | [runtime-pnpm-runtime-protocol-contract](../cases/runtime-pnpm-runtime-protocol-contract/case.json) |
| bun | A deliberately stale lock retains an isolated record without a root or package reference. | coordinate_precision, coordinate_recall, declared_origins, dependency_edges, root_dependencies | [bun-disconnected-record-contract](../cases/bun-disconnected-record-contract/case.json) |
| bun | An optional target with OS and CPU lists and a libc constraint stays in the lock graph regardless of host. | coordinate_precision, coordinate_recall, declared_origins, dependency_edges, root_dependencies | [bun-platform-lists-contract](../cases/bun-platform-lists-contract/case.json) |
| npm | A matching optional declaration takes precedence over the same ordinary requirement. | coordinate_precision, coordinate_recall, declared_origins, dependency_edges, root_dependencies | [npm-optional-precedence-contract](../cases/npm-optional-precedence-contract/case.json) |
| npm | A plugin depends on the host that the root also declares. | coordinate_recall, coordinate_precision, dependency_edges, root_dependencies | [npm-host-regular-contract](../cases/npm-host-regular-contract/case.json) |
| npm | A plugin declares only peer compatibility with the host that the root also declares. | coordinate_recall, coordinate_precision, dependency_edges, root_dependencies | [npm-host-peer-contract](../cases/npm-host-peer-contract/case.json) |
| pnpm | Default and named catalog specifiers retain the locked versions and distinct root scopes. | coordinate_precision, coordinate_recall, declared_origins, dependency_edges, root_dependencies | [pnpm-named-catalog-contract](../cases/pnpm-named-catalog-contract/case.json) |
| pnpm | The default catalog selects core 1.0.0 for production. | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies | [pnpm-catalog-prod-v1-contract](../cases/pnpm-catalog-prod-v1-contract/case.json) |
| pnpm | The default catalog selects core 2.0.0 for production. | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies | [pnpm-catalog-prod-v2-contract](../cases/pnpm-catalog-prod-v2-contract/case.json) |
| pnpm | An unchanged override becomes a locked package when the importer adds a direct requirement. | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, source_records, record_dependencies | [pnpm-override-used-directly-contract](../cases/pnpm-override-used-directly-contract/case.json) |
| go | The version-specific replacement wins over a wildcard for the same required module. | coordinate_precision, coordinate_recall, declared_origins, dependency_edges, go_replacements, root_dependencies | [go-exact-over-fallback-contract](../cases/go-exact-over-fallback-contract/case.json) |
| go | The wildcard replacement applies when the version-specific rule names a different release. | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, go_replacements | [go-exact-miss-fallback-contract](../cases/go-exact-miss-fallback-contract/case.json) |
| bun | A referenced workspace uses its nested package while the root uses the hoisted version. | coordinate_precision, coordinate_recall, declared_origins, dependency_edges, root_dependencies | [bun-workspace-nested-contract](../cases/bun-workspace-nested-contract/case.json) |
| cargo | An unused patch candidate does not replace the locked registry dependency. | coordinate_precision, coordinate_recall, declared_origins, dependency_edges, root_dependencies | [cargo-unused-patch-contract](../cases/cargo-unused-patch-contract/case.json) |
| cargo | The lock selects the Git patch matching the exact requirement. | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies | [cargo-selected-patch-contract](../cases/cargo-selected-patch-contract/case.json) |
| cargo | A workspace member pins core directly and leaves the other workspace dependency unused. | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, forbidden_packages | [cargo-workspace-direct-contract](../cases/cargo-workspace-direct-contract/case.json) |
| cargo | Only core 1.2.3 is optional across two aliases of the same crate. | coordinate_recall, coordinate_precision, root_dependencies | [cargo-alias-lower-optional-contract](../cases/cargo-alias-lower-optional-contract/case.json) |
| cargo | Only core 2.4.0 is optional across two aliases of the same crate. | coordinate_recall, coordinate_precision, root_dependencies | [cargo-alias-higher-optional-contract](../cases/cargo-alias-higher-optional-contract/case.json) |
| cargo | A workspace member inherits core and leaves the other workspace dependency unused. | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, forbidden_packages | [cargo-workspace-inherited-contract](../cases/cargo-workspace-inherited-contract/case.json) |
| cargo | A workspace member inherits the other pin and leaves core unused. | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, forbidden_packages | [cargo-workspace-unused-inherited-contract](../cases/cargo-workspace-unused-inherited-contract/case.json) |
| npm | npm alias lock contract | coordinate_recall, coordinate_precision, dependency_edges, declared_distribution_urls | [npm-alias-lock-contract](../cases/npm-alias-lock-contract/case.json) |
| python | python installed metadata contract | coordinate_recall, coordinate_precision, forbidden_packages, dependency_edges | [python-installed-metadata-contract](../cases/python-installed-metadata-contract/case.json) |
| npm | nested copies retain two versions of one dependency | coordinate_recall, coordinate_precision, dependency_edges | [npm-v1-nested-versions-contract](../cases/npm-v1-nested-versions-contract/case.json) |
| npm | locked dev and platform-optional records remain visible | coordinate_recall, coordinate_precision | [npm-dev-optional-records-contract](../cases/npm-dev-optional-records-contract/case.json) |
| npm | shrinkwrap records carry declared distribution URLs | coordinate_recall, coordinate_precision, declared_distribution_urls | [npm-shrinkwrap-contract](../cases/npm-shrinkwrap-contract/case.json) |
| npm | The shrinkwrap takes precedence over a conflicting sibling package lock. | coordinate_recall, coordinate_precision, declared_distribution_urls | [npm-shrinkwrap-precedence-contract](../cases/npm-shrinkwrap-precedence-contract/case.json) |
| npm | The conflicting package lock remains usable on its own. | coordinate_recall, coordinate_precision, declared_distribution_urls | [npm-package-lock-only-precedence-control-contract](../cases/npm-package-lock-only-precedence-control-contract/case.json) |
| npm | Equal sibling locks preserve the selected coordinates and origin. | coordinate_recall, coordinate_precision, declared_distribution_urls | [npm-shrinkwrap-agreeing-lock-contract](../cases/npm-shrinkwrap-agreeing-lock-contract/case.json) |
| npm | A project manifest agrees with both candidate releases and shrinkwrap selects the first. | coordinate_recall, coordinate_precision, declared_distribution_urls, root_dependencies | [npm-shrinkwrap-manifest-precedence-contract](../cases/npm-shrinkwrap-manifest-precedence-contract/case.json) |
| npm | installed scoped metadata is independent of ordinary README text | coordinate_recall, coordinate_precision, forbidden_packages | [npm-installed-scoped-package-contract](../cases/npm-installed-scoped-package-contract/case.json) |
| pnpm | linked importer aliases and unused membership | coordinate_recall, coordinate_precision, declared_origins, dependency_edges, root_dependencies | [pnpm-linked-members-contract](../cases/pnpm-linked-members-contract/case.json) |
| yarn | A prerelease on a different version tuple cannot displace the matching external pin. | coordinate_precision, coordinate_recall, declared_origins, dependency_edges, root_dependencies | [yarn-classic-prerelease-workspace-contract](../cases/yarn-classic-prerelease-workspace-contract/case.json) |
| yarn | Berry root resolution redirects a transitive request | coordinate_recall, coordinate_precision, dependency_edges | [yarn-berry-root-override-contract](../cases/yarn-berry-root-override-contract/case.json) |
| poetry | Legacy lock 1.0 with a shared file table | coordinate_recall, coordinate_precision, dependency_edges, declared_origins | [poetry-v1-metadata-contract](../cases/poetry-v1-metadata-contract/case.json) |
| gem-installed | RubyGems runtime and development declarations with legacy fallbacks | coordinate_recall, coordinate_precision, dependency_edges | [gem-installed-compatibility-contract](../cases/gem-installed-compatibility-contract/case.json) |
| gem-installed | Changing the typed codec declaration to development removes the runtime edge. | coordinate_recall, coordinate_precision, dependency_edges | [gem-installed-development-only-contract](../cases/gem-installed-development-only-contract/case.json) |
| gem-archive | JRuby declarations with matching payloads and conflicting inner metadata | coordinate_recall, coordinate_precision, archive_references, embedded_jars | [gem-archive-embedded-jars-contract](../cases/gem-archive-embedded-jars-contract/case.json) |
| nuget-archive | NuGet archives with repeated Java payloads and an unnamed library | coordinate_recall, coordinate_precision, archive_references, embedded_jars | [nuget-archive-embedded-jars-contract](../cases/nuget-archive-embedded-jars-contract/case.json) |
| nuget-archive | NuGet archive retains one shared JAR and the opaque JAR | coordinate_recall, coordinate_precision, archive_references, embedded_jars | [nuget-archive-single-shared-jar-contract](../cases/nuget-archive-single-shared-jar-contract/case.json) |
| sdist | sdist physical payload and separate dependency records | coordinate_recall, coordinate_precision, dependency_edges, containment_edges, archive_references | [sdist-physical-containment-contract](../cases/sdist-physical-containment-contract/case.json) |
| wheel | wheel physical payload and separate dependency records | coordinate_recall, coordinate_precision, dependency_edges, containment_edges, archive_references | [wheel-physical-containment-contract](../cases/wheel-physical-containment-contract/case.json) |
| egg | egg physical payload and separate dependency records | coordinate_recall, coordinate_precision, dependency_edges, containment_edges, archive_references | [egg-physical-containment-contract](../cases/egg-physical-containment-contract/case.json) |
| egg | Egg archive includes the payload named in the vendored RECORD | coordinate_recall, coordinate_precision, dependency_edges, containment_edges, archive_references | [egg-vendored-payload-present-contract](../cases/egg-vendored-payload-present-contract/case.json) |
| npm-archive | npm-archive physical payload and separate dependency records | coordinate_recall, coordinate_precision, containment_edges, archive_references | [npm-archive-physical-containment-contract](../cases/npm-archive-physical-containment-contract/case.json) |
| npm-archive | npm archive adds the locked outside package to its payload | coordinate_recall, coordinate_precision, containment_edges, archive_references | [npm-archive-outside-bundled-contract](../cases/npm-archive-outside-bundled-contract/case.json) |
| gem-archive | gem-archive physical payload and separate dependency records | coordinate_recall, coordinate_precision, dependency_edges, containment_edges, archive_references | [gem-archive-physical-containment-contract](../cases/gem-archive-physical-containment-contract/case.json) |
| gem-archive | The same outer gem declares an external dependency and carries no nested gem. | coordinate_recall, coordinate_precision, dependency_edges, containment_edges, archive_references | [gem-archive-without-nested-gem-contract](../cases/gem-archive-without-nested-gem-contract/case.json) |
| nuget-archive | nuget-archive physical payload and separate dependency records | coordinate_recall, coordinate_precision, dependency_edges, containment_edges, archive_references | [nuget-archive-physical-containment-contract](../cases/nuget-archive-physical-containment-contract/case.json) |
| jar | jar physical payload and separate dependency records | coordinate_recall, coordinate_precision, containment_edges, archive_references | [jar-physical-containment-contract](../cases/jar-physical-containment-contract/case.json) |
| war | war physical payload and separate dependency records | coordinate_recall, coordinate_precision, containment_edges, archive_references | [war-physical-containment-contract](../cases/war-physical-containment-contract/case.json) |
| war | WAR without its auxiliary launcher retains its declared dependency | coordinate_recall, coordinate_precision, containment_edges, archive_references | [war-without-launcher-containment-contract](../cases/war-without-launcher-containment-contract/case.json) |
| sdist | Modern Python sdist with nested metadata | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, artifact_sha256 | [python-sdist-metadata-contract](../cases/python-sdist-metadata-contract/case.json) |
| sdist | Legacy bzip2 Python sdist | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, artifact_sha256 | [python-sdist-legacy-contract](../cases/python-sdist-legacy-contract/case.json) |
| sdist | Gzip Python sdist with legacy bzip2 suffix | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, artifact_sha256 | [python-sdist-compression-contract](../cases/python-sdist-compression-contract/case.json) |
| egg | Zipped Python egg with external dependency | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, artifact_sha256 | [python-egg-metadata-contract](../cases/python-egg-metadata-contract/case.json) |
| pnpm | v9 packages and snapshots describe a dependency edge | coordinate_recall, coordinate_precision, dependency_edges | [pnpm-v9-snapshots-contract](../cases/pnpm-v9-snapshots-contract/case.json) |
| pnpm | two peer contexts retain all distinct package coordinates | coordinate_recall, coordinate_precision | [pnpm-peer-contexts-contract](../cases/pnpm-peer-contexts-contract/case.json) |
| pnpm | The bridge alias selects the core snapshot with peer 1.0.0. | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, source_records, record_dependencies | [pnpm-bridge-peer-v1-contract](../cases/pnpm-bridge-peer-v1-contract/case.json) |
| pnpm | The bridge alias selects the core snapshot with peer 2.0.0. | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, source_records, record_dependencies | [pnpm-bridge-peer-v2-contract](../cases/pnpm-bridge-peer-v2-contract/case.json) |
| pnpm | v6 slash-prefixed scoped package keys | coordinate_recall, coordinate_precision, dependency_edges | [pnpm-v6-scoped-key-contract](../cases/pnpm-v6-scoped-key-contract/case.json) |
| yarn | multiple descriptors name one locked coordinate | coordinate_recall, coordinate_precision, dependency_edges | [yarn-classic-selector-union-contract](../cases/yarn-classic-selector-union-contract/case.json) |
| yarn | Berry npm resolutions retain scoped identities | coordinate_recall, coordinate_precision, dependency_edges | [yarn-berry-npm-contract](../cases/yarn-berry-npm-contract/case.json) |
| yarn | Berry links the left parent to the grouped npm record of the same core release. | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, source_records, record_dependencies | [yarn-berry-left-grouped-contract](../cases/yarn-berry-left-grouped-contract/case.json) |
| yarn | Berry links the left parent to the tarball record of the same core release. | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, source_records, record_dependencies | [yarn-berry-left-tarball-contract](../cases/yarn-berry-left-tarball-contract/case.json) |
| yarn | different ranges select different versions | coordinate_recall, coordinate_precision | [yarn-classic-two-versions-contract](../cases/yarn-classic-two-versions-contract/case.json) |
| bun | text lock package arrays and dependency metadata | coordinate_recall, coordinate_precision, dependency_edges | [bun-text-registry-contract](../cases/bun-text-registry-contract/case.json) |
| bun | text lock scoped package names | coordinate_recall, coordinate_precision | [bun-text-scoped-contract](../cases/bun-text-scoped-contract/case.json) |
| deno | Deno v4 npm specifiers and package records | coordinate_recall, coordinate_precision, dependency_edges | [deno-v4-npm-contract](../cases/deno-v4-npm-contract/case.json) |
| deno | Deno JSR package identities have their own ecosystem | coordinate_recall, coordinate_precision | [deno-v4-jsr-contract](../cases/deno-v4-jsr-contract/case.json) |
| deno | multiple resolved versions remain distinct | coordinate_recall, coordinate_precision | [deno-v4-two-npm-versions-contract](../cases/deno-v4-two-npm-versions-contract/case.json) |
| uv | Script lock with conditional direct requirements and a transitive package, without a project root | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, source_records, root_dependencies | [uv-script-manifest-contract](../cases/uv-script-manifest-contract/case.json) |
| uv | The tools extra declares the locked core package. | coordinate_recall, coordinate_precision, root_dependencies | [uv-tools-extra-contract](../cases/uv-tools-extra-contract/case.json) |
| uv | The tools group declares the locked core package. | coordinate_recall, coordinate_precision, root_dependencies | [uv-tools-group-contract](../cases/uv-tools-group-contract/case.json) |
| uv | The Windows record uses alpha and the other record uses beta for the same release. | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, source_records, root_dependencies | [uv-windows-index-alpha-contract](../cases/uv-windows-index-alpha-contract/case.json) |
| uv | The Windows record uses beta and the other record uses alpha for the same release. | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, source_records, root_dependencies | [uv-windows-index-beta-contract](../cases/uv-windows-index-beta-contract/case.json) |
| uv | registry packages and dependency references | coordinate_recall, coordinate_precision, dependency_edges, declared_origins | [uv-registry-dependency-contract](../cases/uv-registry-dependency-contract/case.json) |
| uv | alternative versions with mutually exclusive Python markers | coordinate_recall, coordinate_precision, declared_origins | [uv-environment-forks-contract](../cases/uv-environment-forks-contract/case.json) |
| poetry | main and dev groups both have concrete locked records | coordinate_recall, coordinate_precision, dependency_edges | [poetry-v2-groups-contract](../cases/poetry-v2-groups-contract/case.json) |
| poetry | The check group has a transitive leaf dependency through included groups. | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies | [poetry-include-transitive-contract](../cases/poetry-include-transitive-contract/case.json) |
| poetry | The check group has a direct leaf dependency through included groups. | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies | [poetry-include-direct-contract](../cases/poetry-include-direct-contract/case.json) |
| poetry | The stable branch locks revision A and the next branch locks revision B for the same release. | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, source_records, root_dependencies | [poetry-stable-revision-a-contract](../cases/poetry-stable-revision-a-contract/case.json) |
| poetry | The stable branch locks revision B and the next branch locks revision A for the same release. | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, source_records, root_dependencies | [poetry-stable-revision-b-contract](../cases/poetry-stable-revision-b-contract/case.json) |
| poetry | Both groups lock leaf but only lint requires it directly. | coordinate_recall, coordinate_precision, dependency_edges, root_dependencies | [poetry-lint-direct-leaf-contract](../cases/poetry-lint-direct-leaf-contract/case.json) |
| poetry | Both groups lock leaf but only test requires it directly. | coordinate_recall, coordinate_precision, dependency_edges, root_dependencies | [poetry-test-direct-leaf-contract](../cases/poetry-test-direct-leaf-contract/case.json) |
| poetry | multiple versions and their marker declarations | coordinate_recall, coordinate_precision | [poetry-marker-forks-contract](../cases/poetry-marker-forks-contract/case.json) |
| pipenv | default and development lock records | coordinate_recall, coordinate_precision | [pipenv-default-develop-contract](../cases/pipenv-default-develop-contract/case.json) |
| pip | constraints alone do not introduce dependencies | coordinate_recall, coordinate_precision, forbidden_packages | [requirements-includes-constraints-contract](../cases/requirements-includes-constraints-contract/case.json) |
| go | direct and indirect require declarations | coordinate_recall, coordinate_precision | [go-direct-indirect-contract](../cases/go-direct-indirect-contract/case.json) |
| go | Only the lower core version is required directly across the workspace. | coordinate_recall, coordinate_precision, root_dependencies | [go-workspace-lower-direct-contract](../cases/go-workspace-lower-direct-contract/case.json) |
| go | Only the higher core version is required directly across the workspace. | coordinate_recall, coordinate_precision, root_dependencies | [go-workspace-higher-direct-contract](../cases/go-workspace-higher-direct-contract/case.json) |
| go | pseudo-versions and toolchain directives have different roles | coordinate_recall, coordinate_precision | [go-pseudo-version-contract](../cases/go-pseudo-version-contract/case.json) |
| cargo | registry and Git-sourced package records | coordinate_recall, coordinate_precision, dependency_edges | [cargo-v4-git-contract](../cases/cargo-v4-git-contract/case.json) |
| cargo | dependency disambiguation by package version | coordinate_recall, coordinate_precision, dependency_edges | [cargo-v3-two-versions-contract](../cases/cargo-v3-two-versions-contract/case.json) |
| composer | production and development package arrays | coordinate_recall, coordinate_precision, dependency_edges, declared_origins | [composer-lock-dev-contract](../cases/composer-lock-dev-contract/case.json) |
| composer | Composer v2 installed.json package records | coordinate_recall, coordinate_precision, dependency_edges, recorded_origins | [composer-installed-runtime-contract](../cases/composer-installed-runtime-contract/case.json) |
| bundler | Native dependencies within each locked platform | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, source_records, record_dependencies | [bundler-paired-platforms-contract](../cases/bundler-paired-platforms-contract/case.json) |
| bundler | Generic Ruby fallback and an exact native match | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, source_records, record_dependencies | [bundler-ruby-fallback-contract](../cases/bundler-ruby-fallback-contract/case.json) |
| bundler | The exact root requirement matches only core 1.2.3. | coordinate_recall, coordinate_precision, declared_origins, dependency_edges, root_dependencies | [bundler-direct-core-v1-contract](../cases/bundler-direct-core-v1-contract/case.json) |
| bundler | The exact root requirement matches only core 2.0.0. | coordinate_recall, coordinate_precision, declared_origins, dependency_edges, root_dependencies | [bundler-direct-core-v2-contract](../cases/bundler-direct-core-v2-contract/case.json) |
| bundler | locked transitive gem dependency | coordinate_recall, coordinate_precision, dependency_edges, declared_origins | [bundler-registry-contract](../cases/bundler-registry-contract/case.json) |
| bundler | Core is locked to the east registry and leaf to the west registry. | coordinate_recall, coordinate_precision, dependency_edges, declared_origins | [bundler-core-east-contract](../cases/bundler-core-east-contract/case.json) |
| bundler | Core is locked to the west registry and leaf to the east registry. | coordinate_recall, coordinate_precision, dependency_edges, declared_origins | [bundler-core-west-contract](../cases/bundler-core-west-contract/case.json) |
| bundler | platform-specific variants share one name/version coordinate | coordinate_recall, coordinate_precision | [bundler-platform-variants-contract](../cases/bundler-platform-variants-contract/case.json) |
| nuget | central used only | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies | [nuget-central-used-only-contract](../cases/nuget-central-used-only-contract/case.json) |
| nuget | central nearest override | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies | [nuget-central-nearest-override-contract](../cases/nuget-central-nearest-override-contract/case.json) |
| nuget | central build properties | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies | [nuget-central-build-properties-contract](../cases/nuget-central-build-properties-contract/case.json) |
| nuget | central opt out | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies | [nuget-central-opt-out-contract](../cases/nuget-central-opt-out-contract/case.json) |
| nuget | Central package versions assign Benchmark.Core 1.0.0 to net8.0 and 2.0.0 to net9.0. | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies | [nuget-conditional-net8-v1-contract](../cases/nuget-conditional-net8-v1-contract/case.json) |
| nuget | Central package versions assign Benchmark.Core 2.0.0 to net8.0 and 1.0.0 to net9.0. | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies | [nuget-conditional-net8-v2-contract](../cases/nuget-conditional-net8-v2-contract/case.json) |
| nuget | Compound conditions select core v1 for net9.0. | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies | [nuget-compound-net9-v1-contract](../cases/nuget-compound-net9-v1-contract/case.json) |
| nuget | Compound conditions select core v2 for net9.0. | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies | [nuget-compound-net9-v2-contract](../cases/nuget-compound-net9-v2-contract/case.json) |
| nuget | framework-specific selected versions | coordinate_recall, coordinate_precision | [nuget-lock-frameworks-contract](../cases/nuget-lock-frameworks-contract/case.json) |
| nuget | package and project entries in the same assets target | coordinate_recall, coordinate_precision | [nuget-assets-project-boundary-contract](../cases/nuget-assets-project-boundary-contract/case.json) |
| swift | resolved identities and exact tagged versions | coordinate_recall, coordinate_precision | [swift-v3-pins-contract](../cases/swift-v3-pins-contract/case.json) |
| maven | literal version properties in dependency declarations | coordinate_recall, coordinate_precision | [maven-property-version-contract](../cases/maven-property-version-contract/case.json) |
| apk | two installed records and one dependency declaration | coordinate_recall, coordinate_precision, dependency_edges | [apk-v2-installed-records-contract](../cases/apk-v2-installed-records-contract/case.json) |
| apk | An exact direct dependency targets the installed leaf. | coordinate_recall, coordinate_precision, dependency_edges, forbidden_packages | [apk-direct-dependency-contract](../cases/apk-direct-dependency-contract/case.json) |
| apk | An exact virtual dependency targets the installed leaf. | coordinate_recall, coordinate_precision, dependency_edges, forbidden_packages | [apk-virtual-dependency-contract](../cases/apk-virtual-dependency-contract/case.json) |
| dpkg | epoch preservation and configuration-only records | coordinate_recall, coordinate_precision, forbidden_packages, dependency_edges | [dpkg-epoch-status-contract](../cases/dpkg-epoch-status-contract/case.json) |
| dpkg | A versioned Provides entry leaves the installed package inventory unchanged. | coordinate_recall, coordinate_precision, forbidden_packages, dependency_edges | [dpkg-versioned-provides-contract](../cases/dpkg-versioned-provides-contract/case.json) |
| dpkg | An exact virtual dependency points to its installed provider. | coordinate_recall, coordinate_precision, forbidden_packages, dependency_edges | [dpkg-virtual-dependency-contract](../cases/dpkg-virtual-dependency-contract/case.json) |
| renv | repository and Git package records | coordinate_recall, coordinate_precision, declared_origins | [renv-source-records-contract](../cases/renv-source-records-contract/case.json) |
| conda | Conda prefix records and build strings | coordinate_recall, coordinate_precision, recorded_origins, dependency_edges | [conda-installed-prefix-contract](../cases/conda-installed-prefix-contract/case.json) |
| gemspec | a dynamic root version remains unknown | coordinate_recall, coordinate_precision | [gemspec-unknown-root-version-contract](../cases/gemspec-unknown-root-version-contract/case.json) |
| python | single-file egg-info carries installed metadata | coordinate_recall, coordinate_precision | [python-legacy-egg-info-contract](../cases/python-legacy-egg-info-contract/case.json) |
| pyproject | Static PEP 621 dependencies, optional declarations, and unresolved direct sources without a lockfile | coordinate_recall, coordinate_precision, forbidden_packages | [pyproject-static-declarations-contract](../cases/pyproject-static-declarations-contract/case.json) |
| pyproject | PEP 735 groups, normalized include names, and repeated includes | coordinate_recall, coordinate_precision | [pyproject-dependency-groups-contract](../cases/pyproject-dependency-groups-contract/case.json) |
| pyproject | The check group includes base while both original groups keep their own requirements. | coordinate_recall, coordinate_precision, root_dependencies | [pyproject-include-base-contract](../cases/pyproject-include-base-contract/case.json) |
| pyproject | The check group includes qa while both original groups keep their own requirements. | coordinate_recall, coordinate_precision, root_dependencies | [pyproject-include-qa-contract](../cases/pyproject-include-qa-contract/case.json) |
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
| nuget | Core depends on a transitive leaf package. | coordinate_recall, coordinate_precision, dependency_edges, root_dependencies | [nuget-leaf-transitive-contract](../cases/nuget-leaf-transitive-contract/case.json) |
| nuget | Core depends on a direct leaf package. | coordinate_recall, coordinate_precision, dependency_edges, root_dependencies | [nuget-leaf-direct-contract](../cases/nuget-leaf-direct-contract/case.json) |
| nuget | restored package edges stay separate from feed configuration | coordinate_recall, coordinate_precision, declared_origins, dependency_edges | [nuget-assets-origins-edges-contract](../cases/nuget-assets-origins-edges-contract/case.json) |
| nuget | flat records do not identify feeds or package edges | coordinate_recall, coordinate_precision, declared_origins | [nuget-packages-config-origins-contract](../cases/nuget-packages-config-origins-contract/case.json) |
| nuget-cache | Each cache entry records the feed used to populate that package and version. | coordinate_recall, coordinate_precision, recorded_origins | [nuget-cache-recorded-origins-contract](../cases/nuget-cache-recorded-origins-contract/case.json) |
| swift | release and branch pins preserve separate version and revision | coordinate_recall, coordinate_precision, declared_origins | [swift-v1-declared-origins-contract](../cases/swift-v1-declared-origins-contract/case.json) |
| swift | semantic release and revision-only pins preserve their locators | coordinate_recall, coordinate_precision, declared_origins | [swift-v2-declared-origins-contract](../cases/swift-v2-declared-origins-contract/case.json) |
| swift | mixed-case repository names and trailing slashes on Git locations | coordinate_recall, coordinate_precision, declared_origins | [swift-v2-git-trailing-slash-contract](../cases/swift-v2-git-trailing-slash-contract/case.json) |
| swift | registry identity and original SCM do not establish a registry URL | coordinate_recall, coordinate_precision, declared_origins | [swift-v3-registry-origin-boundary-contract](../cases/swift-v3-registry-origin-boundary-contract/case.json) |
| conan | explicit graph nodes and host/build contexts | coordinate_recall, coordinate_precision, dependency_edges, declared_origins | [conan-v1-host-build-contract](../cases/conan-v1-host-build-contract/case.json) |
| conan | retained candidates do not establish a selected graph | coordinate_recall, coordinate_precision, dependency_edges, declared_origins | [conan-v2-candidate-set-contract](../cases/conan-v2-candidate-set-contract/case.json) |
| gradle | per-configuration project and buildscript locks | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, configuration_memberships | [gradle-legacy-configurations-contract](../cases/gradle-legacy-configurations-contract/case.json) |
| gradle | per-configuration fallback during migration | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, configuration_memberships | [gradle-partial-migration-contract](../cases/gradle-partial-migration-contract/case.json) |
| gradle | legacy annotation processor fallback after removing a unified empty record | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, configuration_memberships | [gradle-annotation-processor-legacy-contract](../cases/gradle-annotation-processor-legacy-contract/case.json) |
| gradle | explicit empty lock state overrides stale records | empty_inventory | [gradle-migrated-empty-contract](../cases/gradle-migrated-empty-contract/case.json) |
| gradle | configuration-specific module versions and empty configurations | coordinate_recall, coordinate_precision, dependency_edges, declared_origins | [gradle-configurations-contract](../cases/gradle-configurations-contract/case.json) |
| gradle-module | A published library has distinct API and runtime declarations and a constraint-only coordinate. | coordinate_recall, coordinate_precision, dependency_edges, forbidden_packages | [gradle-module-metadata-contract](../cases/gradle-module-metadata-contract/case.json) |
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
| npm | An exact target record completes a previously missing ordinary dependency. | coordinate_precision, coordinate_recall, declared_origins, dependency_edges, source_records | [npm-missing-exact-target-locked-contract](../cases/npm-missing-exact-target-locked-contract/case.json) |
| npm | Workspace links retain equal-version package records with different explicit archive sources | coordinate_precision, coordinate_recall, declared_origins, source_records | [npm-workspace-split-sources-contract](../cases/npm-workspace-split-sources-contract/case.json) |
| pypi | Declared registry and installation-recorded archive remain distinct for the same Python coordinate | coordinate_precision, coordinate_recall, declared_origins, recorded_origins | [python-declared-installed-origin-boundary-contract](../cases/python-declared-installed-origin-boundary-contract/case.json) |
| pypi | Installed Python cycle keeps both directed edges without inventing an absent distribution | coordinate_precision, coordinate_recall, dependency_edges, forbidden_packages | [python-installed-cycle-missing-contract](../cases/python-installed-cycle-missing-contract/case.json) |
| npm, pypi | Package-like prose next to dependency-free metadata does not create npm or Python package records | empty_inventory | [readme-package-noise-contract](../cases/readme-package-noise-contract/case.json) |

| python | poetry pinned base forks | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, source_records, root_dependencies | [poetry-pinned-base-forks-contract](../cases/poetry-pinned-base-forks-contract/case.json) |
| python | poetry pinned extra forks | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, source_records, root_dependencies | [poetry-pinned-extra-forks-contract](../cases/poetry-pinned-extra-forks-contract/case.json) |
| python | poetry pinned group forks | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, source_records, root_dependencies | [poetry-pinned-group-forks-contract](../cases/poetry-pinned-group-forks-contract/case.json) |
| python | uv interactions 01 | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, source_records, root_dependencies | [uv-interactions-01-contract](../cases/uv-interactions-01-contract/case.json) |
| python | uv interactions 02 | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, source_records, root_dependencies | [uv-interactions-02-qualified-contract](../cases/uv-interactions-02-qualified-contract/case.json) |
| python | uv interactions 03 | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, source_records, root_dependencies | [uv-interactions-03-qualified-contract](../cases/uv-interactions-03-qualified-contract/case.json) |
| python | uv interactions 04 | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, source_records, root_dependencies | [uv-interactions-04-contract](../cases/uv-interactions-04-contract/case.json) |
| python | uv interactions 05 | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, source_records, root_dependencies | [uv-interactions-05-contract](../cases/uv-interactions-05-contract/case.json) |
| python | uv interactions 06 | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, source_records, root_dependencies | [uv-interactions-06-qualified-contract](../cases/uv-interactions-06-qualified-contract/case.json) |
| python | uv interactions 07 | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, source_records, root_dependencies | [uv-interactions-07-qualified-contract](../cases/uv-interactions-07-qualified-contract/case.json) |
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
| npm | npm finite-model assignment 7: diamond, shared, single, same, stale | coordinate_recall, coordinate_precision, declared_origins, dependency_edges, source_records | [npm-interactions-07-contract](../cases/npm-interactions-07-contract/case.json) |
| npm | npm finite-model assignment 8: diamond, shared, single, two, fresh | coordinate_recall, coordinate_precision, declared_origins, dependency_edges, source_records | [npm-interactions-08-contract](../cases/npm-interactions-08-contract/case.json) |
| npm | npm finite-model assignment 9: diamond, shared, single, two, stale | coordinate_recall, coordinate_precision, declared_origins, dependency_edges, source_records | [npm-interactions-09-contract](../cases/npm-interactions-09-contract/case.json) |
| npm | npm finite-model assignment 10: diamond, shared, nested, same, fresh | coordinate_recall, coordinate_precision, declared_origins, dependency_edges, source_records | [npm-interactions-10-contract](../cases/npm-interactions-10-contract/case.json) |
| npm | npm finite-model assignment 11: diamond, shared, nested, same, stale | coordinate_recall, coordinate_precision, declared_origins, dependency_edges, source_records | [npm-interactions-11-contract](../cases/npm-interactions-11-contract/case.json) |
| npm | npm finite-model assignment 12: diamond, shared, nested, two, fresh | coordinate_recall, coordinate_precision, declared_origins, dependency_edges, source_records | [npm-interactions-12-contract](../cases/npm-interactions-12-contract/case.json) |
| npm | npm finite-model assignment 13: diamond, shared, nested, two, stale | coordinate_recall, coordinate_precision, declared_origins, dependency_edges, source_records | [npm-interactions-13-contract](../cases/npm-interactions-13-contract/case.json) |
| npm | npm finite-model assignment 14: diamond, split, single, same, fresh | coordinate_recall, coordinate_precision, declared_origins, dependency_edges, source_records | [npm-interactions-14-contract](../cases/npm-interactions-14-contract/case.json) |
| npm | npm finite-model assignment 15: diamond, split, single, same, stale | coordinate_recall, coordinate_precision, declared_origins, dependency_edges, source_records | [npm-interactions-15-contract](../cases/npm-interactions-15-contract/case.json) |
| npm | npm finite-model assignment 16: diamond, split, single, two, fresh | coordinate_recall, coordinate_precision, declared_origins, dependency_edges, source_records | [npm-interactions-16-contract](../cases/npm-interactions-16-contract/case.json) |
| npm | npm finite-model assignment 17: diamond, split, single, two, stale | coordinate_recall, coordinate_precision, declared_origins, dependency_edges, source_records | [npm-interactions-17-contract](../cases/npm-interactions-17-contract/case.json) |
| npm | npm finite-model assignment 18: diamond, split, nested, same, fresh | coordinate_recall, coordinate_precision, declared_origins, dependency_edges, source_records | [npm-interactions-18-contract](../cases/npm-interactions-18-contract/case.json) |
| npm | npm finite-model assignment 19: diamond, split, nested, same, stale | coordinate_recall, coordinate_precision, declared_origins, dependency_edges, source_records | [npm-interactions-19-contract](../cases/npm-interactions-19-contract/case.json) |
| npm | npm finite-model assignment 20: diamond, split, nested, two, fresh | coordinate_recall, coordinate_precision, declared_origins, dependency_edges, source_records | [npm-interactions-20-contract](../cases/npm-interactions-20-contract/case.json) |
| npm | npm finite-model assignment 21: cycle, shared, single, same, fresh | coordinate_recall, coordinate_precision, declared_origins, dependency_edges, source_records | [npm-interactions-21-contract](../cases/npm-interactions-21-contract/case.json) |
| npm | npm finite-model assignment 22: cycle, shared, single, same, stale | coordinate_recall, coordinate_precision, declared_origins, dependency_edges, source_records | [npm-interactions-22-contract](../cases/npm-interactions-22-contract/case.json) |
| npm | npm finite-model assignment 23: cycle, shared, single, two, fresh | coordinate_recall, coordinate_precision, declared_origins, dependency_edges, source_records | [npm-interactions-23-contract](../cases/npm-interactions-23-contract/case.json) |
| npm | npm finite-model assignment 24: cycle, shared, nested, same, fresh | coordinate_recall, coordinate_precision, declared_origins, dependency_edges, source_records | [npm-interactions-24-contract](../cases/npm-interactions-24-contract/case.json) |
| npm | npm finite-model assignment 25: cycle, shared, nested, same, stale | coordinate_recall, coordinate_precision, declared_origins, dependency_edges, source_records | [npm-interactions-25-contract](../cases/npm-interactions-25-contract/case.json) |
| npm | npm finite-model assignment 26: cycle, shared, nested, two, fresh | coordinate_recall, coordinate_precision, declared_origins, dependency_edges, source_records | [npm-interactions-26-contract](../cases/npm-interactions-26-contract/case.json) |
| npm | npm finite-model assignment 27: cycle, shared, nested, two, stale | coordinate_recall, coordinate_precision, declared_origins, dependency_edges, source_records | [npm-interactions-27-contract](../cases/npm-interactions-27-contract/case.json) |
| npm | npm finite-model assignment 28: cycle, split, single, same, fresh | coordinate_recall, coordinate_precision, declared_origins, dependency_edges, source_records | [npm-interactions-28-contract](../cases/npm-interactions-28-contract/case.json) |
| npm | npm finite-model assignment 29: cycle, split, single, same, stale | coordinate_recall, coordinate_precision, declared_origins, dependency_edges, source_records | [npm-interactions-29-contract](../cases/npm-interactions-29-contract/case.json) |
| npm | npm finite-model assignment 30: cycle, split, single, two, fresh | coordinate_recall, coordinate_precision, declared_origins, dependency_edges, source_records | [npm-interactions-30-contract](../cases/npm-interactions-30-contract/case.json) |
| npm | npm finite-model assignment 31: cycle, split, single, two, stale | coordinate_recall, coordinate_precision, declared_origins, dependency_edges, source_records | [npm-interactions-31-contract](../cases/npm-interactions-31-contract/case.json) |
| npm | npm finite-model assignment 32: cycle, split, nested, same, stale | coordinate_recall, coordinate_precision, declared_origins, dependency_edges, source_records | [npm-interactions-32-contract](../cases/npm-interactions-32-contract/case.json) |
| npm | npm finite-model assignment 33: cycle, split, nested, two, fresh | coordinate_recall, coordinate_precision, declared_origins, dependency_edges, source_records | [npm-interactions-33-contract](../cases/npm-interactions-33-contract/case.json) |
| npm | npm finite-model assignment 34: cycle, split, nested, two, stale | coordinate_recall, coordinate_precision, declared_origins, dependency_edges, source_records | [npm-interactions-34-contract](../cases/npm-interactions-34-contract/case.json) |
| npm | npm finite-model assignment 35: missing, shared, single, same, fresh | coordinate_recall, coordinate_precision, declared_origins, dependency_edges, source_records | [npm-interactions-35-contract](../cases/npm-interactions-35-contract/case.json) |
| npm | npm finite-model assignment 36: missing, shared, single, same, stale | coordinate_recall, coordinate_precision, declared_origins, dependency_edges, source_records | [npm-interactions-36-contract](../cases/npm-interactions-36-contract/case.json) |
| npm | npm finite-model assignment 37: missing, shared, single, two, fresh | coordinate_recall, coordinate_precision, declared_origins, dependency_edges, source_records | [npm-interactions-37-contract](../cases/npm-interactions-37-contract/case.json) |
| npm | npm finite-model assignment 38: missing, shared, single, two, stale | coordinate_recall, coordinate_precision, declared_origins, dependency_edges, source_records | [npm-interactions-38-contract](../cases/npm-interactions-38-contract/case.json) |
| npm | npm finite-model assignment 39: missing, shared, nested, same, fresh | coordinate_recall, coordinate_precision, declared_origins, dependency_edges, source_records | [npm-interactions-39-contract](../cases/npm-interactions-39-contract/case.json) |
| npm | npm finite-model assignment 40: missing, shared, nested, two, fresh | coordinate_recall, coordinate_precision, declared_origins, dependency_edges, source_records | [npm-interactions-40-contract](../cases/npm-interactions-40-contract/case.json) |
| npm | npm finite-model assignment 41: missing, shared, nested, two, stale | coordinate_recall, coordinate_precision, declared_origins, dependency_edges, source_records | [npm-interactions-41-contract](../cases/npm-interactions-41-contract/case.json) |
| npm | npm finite-model assignment 42: missing, split, single, same, fresh | coordinate_recall, coordinate_precision, declared_origins, dependency_edges, source_records | [npm-interactions-42-contract](../cases/npm-interactions-42-contract/case.json) |
| npm | npm finite-model assignment 43: missing, split, single, same, stale | coordinate_recall, coordinate_precision, declared_origins, dependency_edges, source_records | [npm-interactions-43-contract](../cases/npm-interactions-43-contract/case.json) |
| npm | npm finite-model assignment 44: missing, split, single, two, stale | coordinate_recall, coordinate_precision, declared_origins, dependency_edges, source_records | [npm-interactions-44-contract](../cases/npm-interactions-44-contract/case.json) |
| npm | npm finite-model assignment 45: missing, split, nested, same, fresh | coordinate_recall, coordinate_precision, declared_origins, dependency_edges, source_records | [npm-interactions-45-contract](../cases/npm-interactions-45-contract/case.json) |
| npm | npm finite-model assignment 46: missing, split, nested, same, stale | coordinate_recall, coordinate_precision, declared_origins, dependency_edges, source_records | [npm-interactions-46-contract](../cases/npm-interactions-46-contract/case.json) |
| npm | npm finite-model assignment 47: missing, split, nested, two, fresh | coordinate_recall, coordinate_precision, declared_origins, dependency_edges, source_records | [npm-interactions-47-contract](../cases/npm-interactions-47-contract/case.json) |
| npm | npm finite-model assignment 48: missing, split, nested, two, stale | coordinate_recall, coordinate_precision, declared_origins, dependency_edges, source_records | [npm-interactions-48-contract](../cases/npm-interactions-48-contract/case.json) |
| python | uv finite-model assignment 10: base, python, registry, split | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, source_records, root_dependencies | [uv-interactions-10-qualified-contract](../cases/uv-interactions-10-qualified-contract/case.json) |
| python | uv finite-model assignment 11: base, python, git, single | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, source_records, root_dependencies | [uv-interactions-11-contract](../cases/uv-interactions-11-contract/case.json) |
| python | uv finite-model assignment 12: base, python, git, split | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, source_records, root_dependencies | [uv-interactions-12-qualified-contract](../cases/uv-interactions-12-qualified-contract/case.json) |
| python | uv finite-model assignment 13: base, python, url, split | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, source_records, root_dependencies | [uv-interactions-13-qualified-contract](../cases/uv-interactions-13-qualified-contract/case.json) |
| python | uv finite-model assignment 14: base, platform, registry, single | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, source_records, root_dependencies | [uv-interactions-14-contract](../cases/uv-interactions-14-contract/case.json) |
| python | uv finite-model assignment 15: base, platform, registry, split | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, source_records, root_dependencies | [uv-interactions-15-qualified-contract](../cases/uv-interactions-15-qualified-contract/case.json) |
| python | uv finite-model assignment 16: base, platform, git, single | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, source_records, root_dependencies | [uv-interactions-16-contract](../cases/uv-interactions-16-contract/case.json) |
| python | uv finite-model assignment 17: base, platform, url, single | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, source_records, root_dependencies | [uv-interactions-17-contract](../cases/uv-interactions-17-contract/case.json) |
| python | uv finite-model assignment 18: base, platform, url, split | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, source_records, root_dependencies | [uv-interactions-18-qualified-contract](../cases/uv-interactions-18-qualified-contract/case.json) |
| python | uv finite-model assignment 19: extra, python, registry, single | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, source_records, root_dependencies | [uv-interactions-19-contract](../cases/uv-interactions-19-contract/case.json) |
| python | uv finite-model assignment 20: extra, python, registry, split | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, source_records, root_dependencies | [uv-interactions-20-qualified-contract](../cases/uv-interactions-20-qualified-contract/case.json) |
| python | uv finite-model assignment 21: extra, python, git, split | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, source_records, root_dependencies | [uv-interactions-21-qualified-contract](../cases/uv-interactions-21-qualified-contract/case.json) |
| python | uv finite-model assignment 22: extra, python, url, single | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, source_records, root_dependencies | [uv-interactions-22-contract](../cases/uv-interactions-22-contract/case.json) |
| python | uv finite-model assignment 23: extra, platform, registry, single | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, source_records, root_dependencies | [uv-interactions-23-contract](../cases/uv-interactions-23-contract/case.json) |
| python | uv finite-model assignment 24: extra, platform, git, single | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, source_records, root_dependencies | [uv-interactions-24-contract](../cases/uv-interactions-24-contract/case.json) |
| python | uv finite-model assignment 25: extra, platform, git, split | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, source_records, root_dependencies | [uv-interactions-25-qualified-contract](../cases/uv-interactions-25-qualified-contract/case.json) |
| python | uv finite-model assignment 26: extra, platform, url, single | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, source_records, root_dependencies | [uv-interactions-26-contract](../cases/uv-interactions-26-contract/case.json) |
| python | uv finite-model assignment 27: extra, platform, url, split | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, source_records, root_dependencies | [uv-interactions-27-qualified-contract](../cases/uv-interactions-27-qualified-contract/case.json) |
| python | uv finite-model assignment 28: group, python, registry, single | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, source_records, root_dependencies | [uv-interactions-28-contract](../cases/uv-interactions-28-contract/case.json) |
| python | uv finite-model assignment 29: group, python, git, split | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, source_records, root_dependencies | [uv-interactions-29-qualified-contract](../cases/uv-interactions-29-qualified-contract/case.json) |
| python | uv finite-model assignment 30: group, python, url, single | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, source_records, root_dependencies | [uv-interactions-30-contract](../cases/uv-interactions-30-contract/case.json) |
| python | uv finite-model assignment 31: group, python, url, split | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, source_records, root_dependencies | [uv-interactions-31-qualified-contract](../cases/uv-interactions-31-qualified-contract/case.json) |
| python | uv finite-model assignment 32: group, platform, registry, single | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, source_records, root_dependencies | [uv-interactions-32-contract](../cases/uv-interactions-32-contract/case.json) |
| python | uv finite-model assignment 33: group, platform, registry, split | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, source_records, root_dependencies | [uv-interactions-33-qualified-contract](../cases/uv-interactions-33-qualified-contract/case.json) |
| python | uv finite-model assignment 34: group, platform, git, single | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, source_records, root_dependencies | [uv-interactions-34-contract](../cases/uv-interactions-34-contract/case.json) |
| python | uv finite-model assignment 35: group, platform, git, split | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, source_records, root_dependencies | [uv-interactions-35-qualified-contract](../cases/uv-interactions-35-qualified-contract/case.json) |
| python | uv finite-model assignment 36: group, platform, url, split | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, source_records, root_dependencies | [uv-interactions-36-qualified-contract](../cases/uv-interactions-36-qualified-contract/case.json) |
| maven | maven finite-model assignment 10: explicit, literal, compile, single, external | coordinate_recall, coordinate_precision, declared_origins, dependency_edges, root_dependencies | [maven-interactions-10-contract](../cases/maven-interactions-10-contract/case.json) |
| maven | maven finite-model assignment 11: explicit, literal, compile, nested, none | coordinate_recall, coordinate_precision, declared_origins, dependency_edges, root_dependencies | [maven-interactions-11-contract](../cases/maven-interactions-11-contract/case.json) |
| maven | maven finite-model assignment 12: explicit, literal, compile, nested, external | coordinate_recall, coordinate_precision, declared_origins, dependency_edges, root_dependencies | [maven-interactions-12-contract](../cases/maven-interactions-12-contract/case.json) |
| maven | maven finite-model assignment 13: explicit, literal, runtime, single, none | coordinate_recall, coordinate_precision, declared_origins, dependency_edges, root_dependencies | [maven-interactions-13-contract](../cases/maven-interactions-13-contract/case.json) |
| maven | maven finite-model assignment 14: explicit, literal, runtime, single, external | coordinate_recall, coordinate_precision, declared_origins, dependency_edges, root_dependencies | [maven-interactions-14-contract](../cases/maven-interactions-14-contract/case.json) |
| maven | maven finite-model assignment 15: explicit, literal, runtime, nested, none | coordinate_recall, coordinate_precision, declared_origins, dependency_edges, root_dependencies | [maven-interactions-15-contract](../cases/maven-interactions-15-contract/case.json) |
| maven | maven finite-model assignment 16: explicit, literal, runtime, nested, external | coordinate_recall, coordinate_precision, declared_origins, dependency_edges, root_dependencies | [maven-interactions-16-contract](../cases/maven-interactions-16-contract/case.json) |
| maven | maven finite-model assignment 17: explicit, literal, test, single, external | coordinate_recall, coordinate_precision, declared_origins, dependency_edges, root_dependencies | [maven-interactions-17-contract](../cases/maven-interactions-17-contract/case.json) |
| maven | maven finite-model assignment 18: explicit, literal, test, nested, none | coordinate_recall, coordinate_precision, declared_origins, dependency_edges, root_dependencies | [maven-interactions-18-contract](../cases/maven-interactions-18-contract/case.json) |
| maven | maven finite-model assignment 19: explicit, literal, test, nested, external | coordinate_recall, coordinate_precision, declared_origins, dependency_edges, root_dependencies | [maven-interactions-19-contract](../cases/maven-interactions-19-contract/case.json) |
| maven | maven finite-model assignment 20: explicit, chained, compile, single, none | coordinate_recall, coordinate_precision, declared_origins, dependency_edges, root_dependencies | [maven-interactions-20-contract](../cases/maven-interactions-20-contract/case.json) |
| maven | maven finite-model assignment 21: explicit, chained, compile, single, external | coordinate_recall, coordinate_precision, declared_origins, dependency_edges, root_dependencies | [maven-interactions-21-contract](../cases/maven-interactions-21-contract/case.json) |
| maven | maven finite-model assignment 22: explicit, chained, compile, nested, none | coordinate_recall, coordinate_precision, declared_origins, dependency_edges, root_dependencies | [maven-interactions-22-contract](../cases/maven-interactions-22-contract/case.json) |
| maven | maven finite-model assignment 23: explicit, chained, compile, nested, external | coordinate_recall, coordinate_precision, declared_origins, dependency_edges, root_dependencies | [maven-interactions-23-contract](../cases/maven-interactions-23-contract/case.json) |
| maven | maven finite-model assignment 24: explicit, chained, runtime, single, none | coordinate_recall, coordinate_precision, declared_origins, dependency_edges, root_dependencies | [maven-interactions-24-contract](../cases/maven-interactions-24-contract/case.json) |
| maven | maven finite-model assignment 25: explicit, chained, runtime, single, external | coordinate_recall, coordinate_precision, declared_origins, dependency_edges, root_dependencies | [maven-interactions-25-contract](../cases/maven-interactions-25-contract/case.json) |
| maven | maven finite-model assignment 26: explicit, chained, runtime, nested, none | coordinate_recall, coordinate_precision, declared_origins, dependency_edges, root_dependencies | [maven-interactions-26-contract](../cases/maven-interactions-26-contract/case.json) |
| maven | maven finite-model assignment 27: explicit, chained, test, single, none | coordinate_recall, coordinate_precision, declared_origins, dependency_edges, root_dependencies | [maven-interactions-27-contract](../cases/maven-interactions-27-contract/case.json) |
| maven | maven finite-model assignment 28: explicit, chained, test, single, external | coordinate_recall, coordinate_precision, declared_origins, dependency_edges, root_dependencies | [maven-interactions-28-contract](../cases/maven-interactions-28-contract/case.json) |
| maven | maven finite-model assignment 29: explicit, chained, test, nested, none | coordinate_recall, coordinate_precision, declared_origins, dependency_edges, root_dependencies | [maven-interactions-29-contract](../cases/maven-interactions-29-contract/case.json) |
| maven | maven finite-model assignment 30: explicit, chained, test, nested, external | coordinate_recall, coordinate_precision, declared_origins, dependency_edges, root_dependencies | [maven-interactions-30-contract](../cases/maven-interactions-30-contract/case.json) |
| maven | maven finite-model assignment 31: managed, literal, compile, single, none | coordinate_recall, coordinate_precision, declared_origins, dependency_edges, root_dependencies | [maven-interactions-31-contract](../cases/maven-interactions-31-contract/case.json) |
| maven | maven finite-model assignment 32: managed, literal, compile, single, external | coordinate_recall, coordinate_precision, declared_origins, dependency_edges, root_dependencies | [maven-interactions-32-contract](../cases/maven-interactions-32-contract/case.json) |
| maven | maven finite-model assignment 33: managed, literal, compile, nested, none | coordinate_recall, coordinate_precision, declared_origins, dependency_edges, root_dependencies | [maven-interactions-33-contract](../cases/maven-interactions-33-contract/case.json) |
| maven | maven finite-model assignment 34: managed, literal, compile, nested, external | coordinate_recall, coordinate_precision, declared_origins, dependency_edges, root_dependencies | [maven-interactions-34-contract](../cases/maven-interactions-34-contract/case.json) |
| maven | maven finite-model assignment 35: managed, literal, runtime, single, none | coordinate_recall, coordinate_precision, declared_origins, dependency_edges, root_dependencies | [maven-interactions-35-contract](../cases/maven-interactions-35-contract/case.json) |
| maven | maven finite-model assignment 36: managed, literal, runtime, single, external | coordinate_recall, coordinate_precision, declared_origins, dependency_edges, root_dependencies | [maven-interactions-36-contract](../cases/maven-interactions-36-contract/case.json) |
| maven | maven finite-model assignment 37: managed, literal, runtime, nested, external | coordinate_recall, coordinate_precision, declared_origins, dependency_edges, root_dependencies | [maven-interactions-37-contract](../cases/maven-interactions-37-contract/case.json) |
| maven | maven finite-model assignment 38: managed, literal, test, single, none | coordinate_recall, coordinate_precision, declared_origins, dependency_edges, root_dependencies | [maven-interactions-38-contract](../cases/maven-interactions-38-contract/case.json) |
| maven | maven finite-model assignment 39: managed, literal, test, nested, none | coordinate_recall, coordinate_precision, declared_origins, dependency_edges, root_dependencies | [maven-interactions-39-contract](../cases/maven-interactions-39-contract/case.json) |
| maven | maven finite-model assignment 40: managed, literal, test, nested, external | coordinate_recall, coordinate_precision, declared_origins, dependency_edges, root_dependencies | [maven-interactions-40-contract](../cases/maven-interactions-40-contract/case.json) |
| maven | maven finite-model assignment 41: managed, chained, compile, single, none | coordinate_recall, coordinate_precision, declared_origins, dependency_edges, root_dependencies | [maven-interactions-41-contract](../cases/maven-interactions-41-contract/case.json) |
| maven | maven finite-model assignment 42: managed, chained, compile, single, external | coordinate_recall, coordinate_precision, declared_origins, dependency_edges, root_dependencies | [maven-interactions-42-contract](../cases/maven-interactions-42-contract/case.json) |
| maven | maven finite-model assignment 43: managed, chained, compile, nested, external | coordinate_recall, coordinate_precision, declared_origins, dependency_edges, root_dependencies | [maven-interactions-43-contract](../cases/maven-interactions-43-contract/case.json) |
| maven | maven finite-model assignment 44: managed, chained, runtime, single, none | coordinate_recall, coordinate_precision, declared_origins, dependency_edges, root_dependencies | [maven-interactions-44-contract](../cases/maven-interactions-44-contract/case.json) |
| maven | maven finite-model assignment 45: managed, chained, runtime, single, external | coordinate_recall, coordinate_precision, declared_origins, dependency_edges, root_dependencies | [maven-interactions-45-contract](../cases/maven-interactions-45-contract/case.json) |
| maven | maven finite-model assignment 46: managed, chained, runtime, nested, none | coordinate_recall, coordinate_precision, declared_origins, dependency_edges, root_dependencies | [maven-interactions-46-contract](../cases/maven-interactions-46-contract/case.json) |
| maven | maven finite-model assignment 47: managed, chained, runtime, nested, external | coordinate_recall, coordinate_precision, declared_origins, dependency_edges, root_dependencies | [maven-interactions-47-contract](../cases/maven-interactions-47-contract/case.json) |
| maven | maven finite-model assignment 48: managed, chained, test, single, none | coordinate_recall, coordinate_precision, declared_origins, dependency_edges, root_dependencies | [maven-interactions-48-contract](../cases/maven-interactions-48-contract/case.json) |
| maven | maven finite-model assignment 49: managed, chained, test, single, external | coordinate_recall, coordinate_precision, declared_origins, dependency_edges, root_dependencies | [maven-interactions-49-contract](../cases/maven-interactions-49-contract/case.json) |
| maven | maven finite-model assignment 50: managed, chained, test, nested, none | coordinate_recall, coordinate_precision, declared_origins, dependency_edges, root_dependencies | [maven-interactions-50-contract](../cases/maven-interactions-50-contract/case.json) |
| maven | maven finite-model assignment 51: managed, chained, test, nested, external | coordinate_recall, coordinate_precision, declared_origins, dependency_edges, root_dependencies | [maven-interactions-51-contract](../cases/maven-interactions-51-contract/case.json) |
| maven | maven finite-model assignment 52: imported, literal, compile, single, none | coordinate_recall, coordinate_precision, declared_origins, dependency_edges, root_dependencies | [maven-interactions-52-contract](../cases/maven-interactions-52-contract/case.json) |
| maven | maven finite-model assignment 53: imported, literal, compile, single, external | coordinate_recall, coordinate_precision, declared_origins, dependency_edges, root_dependencies | [maven-interactions-53-contract](../cases/maven-interactions-53-contract/case.json) |
| maven | maven finite-model assignment 54: imported, literal, compile, nested, none | coordinate_recall, coordinate_precision, declared_origins, dependency_edges, root_dependencies | [maven-interactions-54-contract](../cases/maven-interactions-54-contract/case.json) |
| maven | maven finite-model assignment 55: imported, literal, compile, nested, external | coordinate_recall, coordinate_precision, declared_origins, dependency_edges, root_dependencies | [maven-interactions-55-contract](../cases/maven-interactions-55-contract/case.json) |
| maven | maven finite-model assignment 56: imported, literal, runtime, single, external | coordinate_recall, coordinate_precision, declared_origins, dependency_edges, root_dependencies | [maven-interactions-56-contract](../cases/maven-interactions-56-contract/case.json) |
| maven | maven finite-model assignment 57: imported, literal, runtime, nested, none | coordinate_recall, coordinate_precision, declared_origins, dependency_edges, root_dependencies | [maven-interactions-57-contract](../cases/maven-interactions-57-contract/case.json) |
| maven | maven finite-model assignment 58: imported, literal, runtime, nested, external | coordinate_recall, coordinate_precision, declared_origins, dependency_edges, root_dependencies | [maven-interactions-58-contract](../cases/maven-interactions-58-contract/case.json) |
| maven | maven finite-model assignment 59: imported, literal, test, single, none | coordinate_recall, coordinate_precision, declared_origins, dependency_edges, root_dependencies | [maven-interactions-59-contract](../cases/maven-interactions-59-contract/case.json) |
| maven | maven finite-model assignment 60: imported, literal, test, single, external | coordinate_recall, coordinate_precision, declared_origins, dependency_edges, root_dependencies | [maven-interactions-60-contract](../cases/maven-interactions-60-contract/case.json) |
| maven | maven finite-model assignment 61: imported, literal, test, nested, none | coordinate_recall, coordinate_precision, declared_origins, dependency_edges, root_dependencies | [maven-interactions-61-contract](../cases/maven-interactions-61-contract/case.json) |
| maven | maven finite-model assignment 62: imported, literal, test, nested, external | coordinate_recall, coordinate_precision, declared_origins, dependency_edges, root_dependencies | [maven-interactions-62-contract](../cases/maven-interactions-62-contract/case.json) |
| maven | maven finite-model assignment 63: imported, chained, compile, single, none | coordinate_recall, coordinate_precision, declared_origins, dependency_edges, root_dependencies | [maven-interactions-63-contract](../cases/maven-interactions-63-contract/case.json) |
| maven | maven finite-model assignment 64: imported, chained, compile, nested, none | coordinate_recall, coordinate_precision, declared_origins, dependency_edges, root_dependencies | [maven-interactions-64-contract](../cases/maven-interactions-64-contract/case.json) |
| maven | maven finite-model assignment 65: imported, chained, compile, nested, external | coordinate_recall, coordinate_precision, declared_origins, dependency_edges, root_dependencies | [maven-interactions-65-contract](../cases/maven-interactions-65-contract/case.json) |
| maven | maven finite-model assignment 66: imported, chained, runtime, single, none | coordinate_recall, coordinate_precision, declared_origins, dependency_edges, root_dependencies | [maven-interactions-66-contract](../cases/maven-interactions-66-contract/case.json) |
| maven | maven finite-model assignment 67: imported, chained, runtime, single, external | coordinate_recall, coordinate_precision, declared_origins, dependency_edges, root_dependencies | [maven-interactions-67-contract](../cases/maven-interactions-67-contract/case.json) |
| maven | maven finite-model assignment 68: imported, chained, runtime, nested, none | coordinate_recall, coordinate_precision, declared_origins, dependency_edges, root_dependencies | [maven-interactions-68-contract](../cases/maven-interactions-68-contract/case.json) |
| maven | maven finite-model assignment 69: imported, chained, runtime, nested, external | coordinate_recall, coordinate_precision, declared_origins, dependency_edges, root_dependencies | [maven-interactions-69-contract](../cases/maven-interactions-69-contract/case.json) |
| maven | maven finite-model assignment 70: imported, chained, test, single, none | coordinate_recall, coordinate_precision, declared_origins, dependency_edges, root_dependencies | [maven-interactions-70-contract](../cases/maven-interactions-70-contract/case.json) |
| maven | maven finite-model assignment 71: imported, chained, test, single, external | coordinate_recall, coordinate_precision, declared_origins, dependency_edges, root_dependencies | [maven-interactions-71-contract](../cases/maven-interactions-71-contract/case.json) |
| maven | maven finite-model assignment 72: imported, chained, test, nested, external | coordinate_recall, coordinate_precision, declared_origins, dependency_edges, root_dependencies | [maven-interactions-72-contract](../cases/maven-interactions-72-contract/case.json) |
| nuget | nuget finite-model assignment 9: lock, single, absent, chain, mapped | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies | [nuget-interactions-09-contract](../cases/nuget-interactions-09-contract/case.json) |
| nuget | nuget finite-model assignment 10: lock, single, absent, diamond, single | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies | [nuget-interactions-10-contract](../cases/nuget-interactions-10-contract/case.json) |
| nuget | nuget finite-model assignment 11: lock, single, absent, diamond, mapped | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies | [nuget-interactions-11-contract](../cases/nuget-interactions-11-contract/case.json) |
| nuget | nuget finite-model assignment 12: lock, single, present, chain, single | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies | [nuget-interactions-12-contract](../cases/nuget-interactions-12-contract/case.json) |
| nuget | nuget finite-model assignment 13: lock, single, present, diamond, single | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies | [nuget-interactions-13-contract](../cases/nuget-interactions-13-contract/case.json) |
| nuget | nuget finite-model assignment 14: lock, single, present, diamond, mapped | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies | [nuget-interactions-14-contract](../cases/nuget-interactions-14-contract/case.json) |
| nuget | nuget finite-model assignment 15: lock, dual-shared, absent, chain, single | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies | [nuget-interactions-15-contract](../cases/nuget-interactions-15-contract/case.json) |
| nuget | nuget finite-model assignment 16: lock, dual-shared, absent, chain, mapped | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies | [nuget-interactions-16-contract](../cases/nuget-interactions-16-contract/case.json) |
| nuget | nuget finite-model assignment 17: lock, dual-shared, absent, diamond, single | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies | [nuget-interactions-17-contract](../cases/nuget-interactions-17-contract/case.json) |
| nuget | nuget finite-model assignment 18: lock, dual-shared, absent, diamond, mapped | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies | [nuget-interactions-18-contract](../cases/nuget-interactions-18-contract/case.json) |
| nuget | nuget finite-model assignment 19: lock, dual-shared, present, chain, single | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies | [nuget-interactions-19-contract](../cases/nuget-interactions-19-contract/case.json) |
| nuget | nuget finite-model assignment 20: lock, dual-shared, present, chain, mapped | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies | [nuget-interactions-20-contract](../cases/nuget-interactions-20-contract/case.json) |
| nuget | nuget finite-model assignment 21: lock, dual-shared, present, diamond, single | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies | [nuget-interactions-21-contract](../cases/nuget-interactions-21-contract/case.json) |
| nuget | nuget finite-model assignment 22: lock, dual-split, absent, chain, single | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies | [nuget-interactions-22-contract](../cases/nuget-interactions-22-contract/case.json) |
| nuget | nuget finite-model assignment 23: lock, dual-split, absent, chain, mapped | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies | [nuget-interactions-23-contract](../cases/nuget-interactions-23-contract/case.json) |
| nuget | nuget finite-model assignment 24: lock, dual-split, absent, diamond, mapped | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies | [nuget-interactions-24-contract](../cases/nuget-interactions-24-contract/case.json) |
| nuget | nuget finite-model assignment 25: lock, dual-split, present, chain, mapped | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies | [nuget-interactions-25-contract](../cases/nuget-interactions-25-contract/case.json) |
| nuget | nuget finite-model assignment 26: lock, dual-split, present, diamond, single | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies | [nuget-interactions-26-contract](../cases/nuget-interactions-26-contract/case.json) |
| nuget | nuget finite-model assignment 27: lock, dual-split, present, diamond, mapped | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies | [nuget-interactions-27-contract](../cases/nuget-interactions-27-contract/case.json) |
| nuget | nuget finite-model assignment 28: assets, single, absent, chain, single | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies | [nuget-interactions-28-contract](../cases/nuget-interactions-28-contract/case.json) |
| nuget | nuget finite-model assignment 29: assets, single, absent, chain, mapped | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies | [nuget-interactions-29-contract](../cases/nuget-interactions-29-contract/case.json) |
| nuget | nuget finite-model assignment 30: assets, single, absent, diamond, single | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies | [nuget-interactions-30-contract](../cases/nuget-interactions-30-contract/case.json) |
| nuget | nuget finite-model assignment 31: assets, single, absent, diamond, mapped | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies | [nuget-interactions-31-contract](../cases/nuget-interactions-31-contract/case.json) |
| nuget | nuget finite-model assignment 32: assets, single, present, chain, single | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies | [nuget-interactions-32-contract](../cases/nuget-interactions-32-contract/case.json) |
| nuget | nuget finite-model assignment 33: assets, single, present, chain, mapped | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies | [nuget-interactions-33-contract](../cases/nuget-interactions-33-contract/case.json) |
| nuget | nuget finite-model assignment 34: assets, single, present, diamond, mapped | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies | [nuget-interactions-34-contract](../cases/nuget-interactions-34-contract/case.json) |
| nuget | nuget finite-model assignment 35: assets, dual-shared, absent, chain, mapped | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies | [nuget-interactions-35-contract](../cases/nuget-interactions-35-contract/case.json) |
| nuget | nuget finite-model assignment 36: assets, dual-shared, absent, diamond, single | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies | [nuget-interactions-36-contract](../cases/nuget-interactions-36-contract/case.json) |
| nuget | nuget finite-model assignment 37: assets, dual-shared, absent, diamond, mapped | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies | [nuget-interactions-37-contract](../cases/nuget-interactions-37-contract/case.json) |
| nuget | nuget finite-model assignment 38: assets, dual-shared, present, chain, single | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies | [nuget-interactions-38-contract](../cases/nuget-interactions-38-contract/case.json) |
| nuget | nuget finite-model assignment 39: assets, dual-shared, present, chain, mapped | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies | [nuget-interactions-39-contract](../cases/nuget-interactions-39-contract/case.json) |
| nuget | nuget finite-model assignment 40: assets, dual-shared, present, diamond, single | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies | [nuget-interactions-40-contract](../cases/nuget-interactions-40-contract/case.json) |
| nuget | nuget finite-model assignment 41: assets, dual-shared, present, diamond, mapped | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies | [nuget-interactions-41-contract](../cases/nuget-interactions-41-contract/case.json) |
| nuget | nuget finite-model assignment 42: assets, dual-split, absent, chain, single | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies | [nuget-interactions-42-contract](../cases/nuget-interactions-42-contract/case.json) |
| nuget | nuget finite-model assignment 43: assets, dual-split, absent, diamond, single | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies | [nuget-interactions-43-contract](../cases/nuget-interactions-43-contract/case.json) |
| nuget | nuget finite-model assignment 44: assets, dual-split, absent, diamond, mapped | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies | [nuget-interactions-44-contract](../cases/nuget-interactions-44-contract/case.json) |
| nuget | nuget finite-model assignment 45: assets, dual-split, present, chain, single | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies | [nuget-interactions-45-contract](../cases/nuget-interactions-45-contract/case.json) |
| nuget | nuget finite-model assignment 46: assets, dual-split, present, chain, mapped | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies | [nuget-interactions-46-contract](../cases/nuget-interactions-46-contract/case.json) |
| nuget | nuget finite-model assignment 47: assets, dual-split, present, diamond, single | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies | [nuget-interactions-47-contract](../cases/nuget-interactions-47-contract/case.json) |
| nuget | nuget finite-model assignment 48: assets, dual-split, present, diamond, mapped | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies | [nuget-interactions-48-contract](../cases/nuget-interactions-48-contract/case.json) |
| go | go interaction: none, single, direct, absent, absent | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, go_replacements, forbidden_packages | [go-interactions-01-contract](../cases/go-interactions-01-contract/case.json) |
| go | go interaction: none, single, direct, absent, unused | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, go_replacements, forbidden_packages | [go-interactions-02-contract](../cases/go-interactions-02-contract/case.json) |
| go | go interaction: none, single, direct, extra, absent | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, go_replacements, forbidden_packages | [go-interactions-03-contract](../cases/go-interactions-03-contract/case.json) |
| go | go interaction: none, single, direct, extra, unused | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, go_replacements, forbidden_packages | [go-interactions-04-contract](../cases/go-interactions-04-contract/case.json) |
| go | Go checksum history with a direct requirement | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, go_replacements, forbidden_packages | [go-sum-required-module-contract](../cases/go-sum-required-module-contract/case.json) |
| go | go interaction: none, single, indirect, absent, absent | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, go_replacements, forbidden_packages | [go-interactions-05-contract](../cases/go-interactions-05-contract/case.json) |
| go | go interaction: none, single, indirect, absent, unused | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, go_replacements, forbidden_packages | [go-interactions-06-contract](../cases/go-interactions-06-contract/case.json) |
| go | go interaction: none, single, indirect, extra, absent | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, go_replacements, forbidden_packages | [go-interactions-07-contract](../cases/go-interactions-07-contract/case.json) |
| go | go interaction: none, single, indirect, extra, unused | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, go_replacements, forbidden_packages | [go-interactions-08-contract](../cases/go-interactions-08-contract/case.json) |
| go | go interaction: none, nested, direct, absent, absent | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, go_replacements, forbidden_packages | [go-interactions-09-contract](../cases/go-interactions-09-contract/case.json) |
| go | go interaction: none, nested, direct, absent, unused | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, go_replacements, forbidden_packages | [go-interactions-10-contract](../cases/go-interactions-10-contract/case.json) |
| go | go interaction: none, nested, direct, extra, absent | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, go_replacements, forbidden_packages | [go-interactions-11-contract](../cases/go-interactions-11-contract/case.json) |
| go | go interaction: none, nested, direct, extra, unused | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, go_replacements, forbidden_packages | [go-interactions-12-contract](../cases/go-interactions-12-contract/case.json) |
| go | go interaction: none, nested, indirect, absent, absent | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, go_replacements, forbidden_packages | [go-interactions-13-contract](../cases/go-interactions-13-contract/case.json) |
| go | go interaction: none, nested, indirect, absent, unused | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, go_replacements, forbidden_packages | [go-interactions-14-contract](../cases/go-interactions-14-contract/case.json) |
| go | go interaction: none, nested, indirect, extra, absent | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, go_replacements, forbidden_packages | [go-interactions-15-contract](../cases/go-interactions-15-contract/case.json) |
| go | go interaction: none, nested, indirect, extra, unused | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, go_replacements, forbidden_packages | [go-interactions-16-contract](../cases/go-interactions-16-contract/case.json) |
| go | go interaction: none, workspace, direct, absent, absent | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, go_replacements, forbidden_packages | [go-interactions-17-contract](../cases/go-interactions-17-contract/case.json) |
| go | go interaction: none, workspace, direct, absent, unused | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, go_replacements, forbidden_packages | [go-interactions-18-contract](../cases/go-interactions-18-contract/case.json) |
| go | go interaction: none, workspace, direct, extra, absent | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, go_replacements, forbidden_packages | [go-interactions-19-contract](../cases/go-interactions-19-contract/case.json) |
| go | go interaction: none, workspace, direct, extra, unused | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, go_replacements, forbidden_packages | [go-interactions-20-contract](../cases/go-interactions-20-contract/case.json) |
| go | go interaction: none, workspace, indirect, absent, absent | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, go_replacements, forbidden_packages | [go-interactions-21-contract](../cases/go-interactions-21-contract/case.json) |
| go | go interaction: none, workspace, indirect, absent, unused | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, go_replacements, forbidden_packages | [go-interactions-22-contract](../cases/go-interactions-22-contract/case.json) |
| go | go interaction: none, workspace, indirect, extra, absent | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, go_replacements, forbidden_packages | [go-interactions-23-contract](../cases/go-interactions-23-contract/case.json) |
| go | go interaction: none, workspace, indirect, extra, unused | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, go_replacements, forbidden_packages | [go-interactions-24-contract](../cases/go-interactions-24-contract/case.json) |
| go | go interaction: module, single, direct, absent, absent | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, go_replacements, forbidden_packages | [go-interactions-25-contract](../cases/go-interactions-25-contract/case.json) |
| go | go interaction: module, single, direct, absent, unused | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, go_replacements, forbidden_packages | [go-interactions-26-contract](../cases/go-interactions-26-contract/case.json) |
| go | go interaction: module, single, direct, extra, absent | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, go_replacements, forbidden_packages | [go-interactions-27-contract](../cases/go-interactions-27-contract/case.json) |
| go | go interaction: module, single, direct, extra, unused | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, go_replacements, forbidden_packages | [go-interactions-28-contract](../cases/go-interactions-28-contract/case.json) |
| go | go interaction: module, single, indirect, absent, absent | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, go_replacements, forbidden_packages | [go-interactions-29-contract](../cases/go-interactions-29-contract/case.json) |
| go | go interaction: module, single, indirect, absent, unused | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, go_replacements, forbidden_packages | [go-interactions-30-contract](../cases/go-interactions-30-contract/case.json) |
| go | go interaction: module, single, indirect, extra, absent | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, go_replacements, forbidden_packages | [go-interactions-31-contract](../cases/go-interactions-31-contract/case.json) |
| go | go interaction: module, single, indirect, extra, unused | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, go_replacements, forbidden_packages | [go-interactions-32-contract](../cases/go-interactions-32-contract/case.json) |
| go | go interaction: module, nested, direct, absent, absent | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, go_replacements, forbidden_packages | [go-interactions-33-contract](../cases/go-interactions-33-contract/case.json) |
| go | go interaction: module, nested, direct, absent, unused | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, go_replacements, forbidden_packages | [go-interactions-34-contract](../cases/go-interactions-34-contract/case.json) |
| go | go interaction: module, nested, direct, extra, absent | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, go_replacements, forbidden_packages | [go-interactions-35-contract](../cases/go-interactions-35-contract/case.json) |
| go | go interaction: module, nested, direct, extra, unused | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, go_replacements, forbidden_packages | [go-interactions-36-contract](../cases/go-interactions-36-contract/case.json) |
| go | go interaction: module, nested, indirect, absent, absent | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, go_replacements, forbidden_packages | [go-interactions-37-contract](../cases/go-interactions-37-contract/case.json) |
| go | go interaction: module, nested, indirect, absent, unused | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, go_replacements, forbidden_packages | [go-interactions-38-contract](../cases/go-interactions-38-contract/case.json) |
| go | go interaction: module, nested, indirect, extra, absent | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, go_replacements, forbidden_packages | [go-interactions-39-contract](../cases/go-interactions-39-contract/case.json) |
| go | go interaction: module, nested, indirect, extra, unused | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, go_replacements, forbidden_packages | [go-interactions-40-contract](../cases/go-interactions-40-contract/case.json) |
| go | go interaction: module, workspace, direct, absent, absent | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, go_replacements, forbidden_packages | [go-interactions-41-contract](../cases/go-interactions-41-contract/case.json) |
| go | go interaction: module, workspace, direct, absent, unused | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, go_replacements, forbidden_packages | [go-interactions-42-contract](../cases/go-interactions-42-contract/case.json) |
| go | go interaction: module, workspace, direct, extra, absent | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, go_replacements, forbidden_packages | [go-interactions-43-contract](../cases/go-interactions-43-contract/case.json) |
| go | go interaction: module, workspace, direct, extra, unused | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, go_replacements, forbidden_packages | [go-interactions-44-contract](../cases/go-interactions-44-contract/case.json) |
| go | go interaction: module, workspace, indirect, absent, absent | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, go_replacements, forbidden_packages | [go-interactions-45-contract](../cases/go-interactions-45-contract/case.json) |
| go | go interaction: module, workspace, indirect, absent, unused | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, go_replacements, forbidden_packages | [go-interactions-46-contract](../cases/go-interactions-46-contract/case.json) |
| go | go interaction: module, workspace, indirect, extra, absent | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, go_replacements, forbidden_packages | [go-interactions-47-contract](../cases/go-interactions-47-contract/case.json) |
| go | go interaction: module, workspace, indirect, extra, unused | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, go_replacements, forbidden_packages | [go-interactions-48-contract](../cases/go-interactions-48-contract/case.json) |
| go | go interaction: local, single, direct, absent, absent | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, go_replacements, forbidden_packages | [go-interactions-49-contract](../cases/go-interactions-49-contract/case.json) |
| go | go interaction: local, single, direct, absent, unused | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, go_replacements, forbidden_packages | [go-interactions-50-contract](../cases/go-interactions-50-contract/case.json) |
| go | go interaction: local, single, direct, extra, absent | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, go_replacements, forbidden_packages | [go-interactions-51-contract](../cases/go-interactions-51-contract/case.json) |
| go | go interaction: local, single, direct, extra, unused | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, go_replacements, forbidden_packages | [go-interactions-52-contract](../cases/go-interactions-52-contract/case.json) |
| go | go interaction: local, single, indirect, absent, absent | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, go_replacements, forbidden_packages | [go-interactions-53-contract](../cases/go-interactions-53-contract/case.json) |
| go | go interaction: local, single, indirect, absent, unused | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, go_replacements, forbidden_packages | [go-interactions-54-contract](../cases/go-interactions-54-contract/case.json) |
| go | go interaction: local, single, indirect, extra, absent | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, go_replacements, forbidden_packages | [go-interactions-55-contract](../cases/go-interactions-55-contract/case.json) |
| go | go interaction: local, single, indirect, extra, unused | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, go_replacements, forbidden_packages | [go-interactions-56-contract](../cases/go-interactions-56-contract/case.json) |
| go | go interaction: local, nested, direct, absent, absent | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, go_replacements, forbidden_packages | [go-interactions-57-contract](../cases/go-interactions-57-contract/case.json) |
| go | go interaction: local, nested, direct, absent, unused | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, go_replacements, forbidden_packages | [go-interactions-58-contract](../cases/go-interactions-58-contract/case.json) |
| go | go interaction: local, nested, direct, extra, absent | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, go_replacements, forbidden_packages | [go-interactions-59-contract](../cases/go-interactions-59-contract/case.json) |
| go | go interaction: local, nested, direct, extra, unused | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, go_replacements, forbidden_packages | [go-interactions-60-contract](../cases/go-interactions-60-contract/case.json) |
| go | go interaction: local, nested, indirect, absent, absent | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, go_replacements, forbidden_packages | [go-interactions-61-contract](../cases/go-interactions-61-contract/case.json) |
| go | go interaction: local, nested, indirect, absent, unused | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, go_replacements, forbidden_packages | [go-interactions-62-contract](../cases/go-interactions-62-contract/case.json) |
| go | go interaction: local, nested, indirect, extra, absent | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, go_replacements, forbidden_packages | [go-interactions-63-contract](../cases/go-interactions-63-contract/case.json) |
| go | go interaction: local, nested, indirect, extra, unused | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, go_replacements, forbidden_packages | [go-interactions-64-contract](../cases/go-interactions-64-contract/case.json) |
| go | go interaction: local, workspace, direct, absent, absent | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, go_replacements, forbidden_packages | [go-interactions-65-contract](../cases/go-interactions-65-contract/case.json) |
| go | go interaction: local, workspace, direct, absent, unused | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, go_replacements, forbidden_packages | [go-interactions-66-contract](../cases/go-interactions-66-contract/case.json) |
| go | go interaction: local, workspace, direct, extra, absent | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, go_replacements, forbidden_packages | [go-interactions-67-contract](../cases/go-interactions-67-contract/case.json) |
| go | go interaction: local, workspace, direct, extra, unused | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, go_replacements, forbidden_packages | [go-interactions-68-contract](../cases/go-interactions-68-contract/case.json) |
| go | go interaction: local, workspace, indirect, absent, absent | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, go_replacements, forbidden_packages | [go-interactions-69-contract](../cases/go-interactions-69-contract/case.json) |
| go | go interaction: local, workspace, indirect, absent, unused | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, go_replacements, forbidden_packages | [go-interactions-70-contract](../cases/go-interactions-70-contract/case.json) |
| go | go interaction: local, workspace, indirect, extra, absent | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, go_replacements, forbidden_packages | [go-interactions-71-contract](../cases/go-interactions-71-contract/case.json) |
| go | go interaction: local, workspace, indirect, extra, unused | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, go_replacements, forbidden_packages | [go-interactions-72-contract](../cases/go-interactions-72-contract/case.json) |
| cargo | cargo interaction: registry, single, single, canonical, normal | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, source_records | [cargo-interactions-01-contract](../cases/cargo-interactions-01-contract/case.json) |
| cargo | cargo interaction: registry, single, single, canonical, optional | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, source_records | [cargo-interactions-02-contract](../cases/cargo-interactions-02-contract/case.json) |
| cargo | cargo interaction: registry, single, single, canonical, target | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, source_records | [cargo-interactions-03-contract](../cases/cargo-interactions-03-contract/case.json) |
| cargo | cargo interaction: registry, single, single, renamed, normal | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, source_records | [cargo-interactions-04-contract](../cases/cargo-interactions-04-contract/case.json) |
| cargo | cargo interaction: registry, single, single, renamed, optional | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, source_records | [cargo-interactions-05-contract](../cases/cargo-interactions-05-contract/case.json) |
| cargo | cargo interaction: registry, single, single, renamed, target | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, source_records | [cargo-interactions-06-contract](../cases/cargo-interactions-06-contract/case.json) |
| cargo | cargo interaction: registry, single, workspace, canonical, normal | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, source_records | [cargo-interactions-07-contract](../cases/cargo-interactions-07-contract/case.json) |
| cargo | cargo interaction: registry, single, workspace, canonical, optional | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, source_records | [cargo-interactions-08-contract](../cases/cargo-interactions-08-contract/case.json) |
| cargo | cargo interaction: registry, single, workspace, canonical, target | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, source_records | [cargo-interactions-09-contract](../cases/cargo-interactions-09-contract/case.json) |
| cargo | cargo interaction: registry, single, workspace, renamed, normal | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, source_records | [cargo-interactions-10-contract](../cases/cargo-interactions-10-contract/case.json) |
| cargo | cargo interaction: registry, single, workspace, renamed, optional | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, source_records | [cargo-interactions-11-contract](../cases/cargo-interactions-11-contract/case.json) |
| cargo | cargo interaction: registry, single, workspace, renamed, target | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, source_records | [cargo-interactions-12-contract](../cases/cargo-interactions-12-contract/case.json) |
| cargo | cargo interaction: registry, split, single, canonical, normal | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, source_records | [cargo-interactions-13-contract](../cases/cargo-interactions-13-contract/case.json) |
| cargo | cargo interaction: registry, split, single, canonical, optional | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, source_records | [cargo-interactions-14-contract](../cases/cargo-interactions-14-contract/case.json) |
| cargo | cargo interaction: registry, split, single, canonical, target | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, source_records | [cargo-interactions-15-contract](../cases/cargo-interactions-15-contract/case.json) |
| cargo | cargo interaction: registry, split, single, renamed, normal | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, source_records | [cargo-interactions-16-contract](../cases/cargo-interactions-16-contract/case.json) |
| cargo | cargo interaction: registry, split, single, renamed, optional | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, source_records | [cargo-interactions-17-contract](../cases/cargo-interactions-17-contract/case.json) |
| cargo | cargo interaction: registry, split, single, renamed, target | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, source_records | [cargo-interactions-18-contract](../cases/cargo-interactions-18-contract/case.json) |
| cargo | cargo interaction: registry, split, workspace, canonical, normal | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, source_records | [cargo-interactions-19-contract](../cases/cargo-interactions-19-contract/case.json) |
| cargo | cargo interaction: registry, split, workspace, canonical, optional | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, source_records | [cargo-interactions-20-contract](../cases/cargo-interactions-20-contract/case.json) |
| cargo | cargo interaction: registry, split, workspace, canonical, target | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, source_records | [cargo-interactions-21-contract](../cases/cargo-interactions-21-contract/case.json) |
| cargo | cargo interaction: registry, split, workspace, renamed, normal | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, source_records | [cargo-interactions-22-contract](../cases/cargo-interactions-22-contract/case.json) |
| cargo | cargo interaction: registry, split, workspace, renamed, optional | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, source_records | [cargo-interactions-23-contract](../cases/cargo-interactions-23-contract/case.json) |
| cargo | cargo interaction: registry, split, workspace, renamed, target | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, source_records | [cargo-interactions-24-contract](../cases/cargo-interactions-24-contract/case.json) |
| cargo | cargo interaction: git, single, single, canonical, normal | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, source_records | [cargo-interactions-25-contract](../cases/cargo-interactions-25-contract/case.json) |
| cargo | cargo interaction: git, single, single, canonical, optional | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, source_records | [cargo-interactions-26-contract](../cases/cargo-interactions-26-contract/case.json) |
| cargo | cargo interaction: git, single, single, canonical, target | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, source_records | [cargo-interactions-27-contract](../cases/cargo-interactions-27-contract/case.json) |
| cargo | cargo interaction: git, single, single, renamed, normal | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, source_records | [cargo-interactions-28-contract](../cases/cargo-interactions-28-contract/case.json) |
| cargo | cargo interaction: git, single, single, renamed, optional | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, source_records | [cargo-interactions-29-contract](../cases/cargo-interactions-29-contract/case.json) |
| cargo | cargo interaction: git, single, single, renamed, target | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, source_records | [cargo-interactions-30-contract](../cases/cargo-interactions-30-contract/case.json) |
| cargo | cargo interaction: git, single, workspace, canonical, normal | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, source_records | [cargo-interactions-31-contract](../cases/cargo-interactions-31-contract/case.json) |
| cargo | cargo interaction: git, single, workspace, canonical, optional | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, source_records | [cargo-interactions-32-contract](../cases/cargo-interactions-32-contract/case.json) |
| cargo | cargo interaction: git, single, workspace, canonical, target | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, source_records | [cargo-interactions-33-contract](../cases/cargo-interactions-33-contract/case.json) |
| cargo | cargo interaction: git, single, workspace, renamed, normal | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, source_records | [cargo-interactions-34-contract](../cases/cargo-interactions-34-contract/case.json) |
| cargo | cargo interaction: git, single, workspace, renamed, optional | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, source_records | [cargo-interactions-35-contract](../cases/cargo-interactions-35-contract/case.json) |
| cargo | cargo interaction: git, single, workspace, renamed, target | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, source_records | [cargo-interactions-36-contract](../cases/cargo-interactions-36-contract/case.json) |
| cargo | cargo interaction: git, split, single, canonical, normal | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, source_records | [cargo-interactions-37-contract](../cases/cargo-interactions-37-contract/case.json) |
| cargo | cargo interaction: git, split, single, canonical, optional | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, source_records | [cargo-interactions-38-contract](../cases/cargo-interactions-38-contract/case.json) |
| cargo | cargo interaction: git, split, single, canonical, target | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, source_records | [cargo-interactions-39-contract](../cases/cargo-interactions-39-contract/case.json) |
| cargo | cargo interaction: git, split, single, renamed, normal | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, source_records | [cargo-interactions-40-contract](../cases/cargo-interactions-40-contract/case.json) |
| cargo | cargo interaction: git, split, single, renamed, optional | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, source_records | [cargo-interactions-41-contract](../cases/cargo-interactions-41-contract/case.json) |
| cargo | cargo interaction: git, split, single, renamed, target | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, source_records | [cargo-interactions-42-contract](../cases/cargo-interactions-42-contract/case.json) |
| cargo | cargo interaction: git, split, workspace, canonical, normal | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, source_records | [cargo-interactions-43-contract](../cases/cargo-interactions-43-contract/case.json) |
| cargo | cargo interaction: git, split, workspace, canonical, optional | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, source_records | [cargo-interactions-44-contract](../cases/cargo-interactions-44-contract/case.json) |
| cargo | cargo interaction: git, split, workspace, canonical, target | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, source_records | [cargo-interactions-45-contract](../cases/cargo-interactions-45-contract/case.json) |
| cargo | cargo interaction: git, split, workspace, renamed, normal | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, source_records | [cargo-interactions-46-contract](../cases/cargo-interactions-46-contract/case.json) |
| cargo | cargo interaction: git, split, workspace, renamed, optional | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, source_records | [cargo-interactions-47-contract](../cases/cargo-interactions-47-contract/case.json) |
| cargo | cargo interaction: git, split, workspace, renamed, target | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, source_records | [cargo-interactions-48-contract](../cases/cargo-interactions-48-contract/case.json) |
| go-vendor | go vendor metadata: none, single, direct, extra, unused | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, go_replacements, forbidden_packages | [go-vendor-none-contract](../cases/go-vendor-none-contract/case.json) |
| go-vendor | A vendored core package imports leaf while the module inventory and vendor index stay fixed. | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, go_replacements, forbidden_packages | [go-vendor-core-imports-leaf-contract](../cases/go-vendor-core-imports-leaf-contract/case.json) |
| go-mvs | The left parent requires the selected higher core version in the exact requirement graph. | coordinate_recall, coordinate_precision, dependency_edges, root_dependencies, forbidden_packages | [go-mvs-left-higher-contract](../cases/go-mvs-left-higher-contract/case.json) |
| go-mvs | The right parent requires the selected higher core version in the exact requirement graph. | coordinate_recall, coordinate_precision, dependency_edges, root_dependencies, forbidden_packages | [go-mvs-right-higher-contract](../cases/go-mvs-right-higher-contract/case.json) |
| go-vendor | go vendor metadata: module, single, direct, extra, unused | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, go_replacements, forbidden_packages | [go-vendor-module-contract](../cases/go-vendor-module-contract/case.json) |
| go-vendor | go vendor metadata: local, single, direct, extra, unused | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, go_replacements, forbidden_packages | [go-vendor-local-contract](../cases/go-vendor-local-contract/case.json) |

| pnpm | pnpm literal interactions: single, single, prod, canonical, absent | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, source_records, record_dependencies, forbidden_packages | [pnpm-interactions-01-contract](../cases/pnpm-interactions-01-contract/case.json) |
| pnpm | pnpm literal interactions: single, single, prod, canonical, applied | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, source_records, record_dependencies, forbidden_packages | [pnpm-interactions-02-contract](../cases/pnpm-interactions-02-contract/case.json) |
| pnpm | pnpm literal interactions: single, single, prod, renamed, absent | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, source_records, record_dependencies, forbidden_packages | [pnpm-interactions-03-contract](../cases/pnpm-interactions-03-contract/case.json) |
| pnpm | pnpm literal interactions: single, single, prod, renamed, applied | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, source_records, record_dependencies, forbidden_packages | [pnpm-interactions-04-contract](../cases/pnpm-interactions-04-contract/case.json) |
| pnpm | pnpm literal interactions: single, single, dev, canonical, absent | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, source_records, record_dependencies, forbidden_packages | [pnpm-interactions-05-contract](../cases/pnpm-interactions-05-contract/case.json) |
| pnpm | pnpm literal interactions: single, single, dev, canonical, applied | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, source_records, record_dependencies, forbidden_packages | [pnpm-interactions-06-contract](../cases/pnpm-interactions-06-contract/case.json) |
| pnpm | pnpm literal interactions: single, single, dev, renamed, absent | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, source_records, record_dependencies, forbidden_packages | [pnpm-interactions-07-contract](../cases/pnpm-interactions-07-contract/case.json) |
| pnpm | pnpm literal interactions: single, single, dev, renamed, applied | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, source_records, record_dependencies, forbidden_packages | [pnpm-interactions-08-contract](../cases/pnpm-interactions-08-contract/case.json) |
| pnpm | pnpm literal interactions: single, single, optional, canonical, absent | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, source_records, record_dependencies, forbidden_packages | [pnpm-interactions-09-contract](../cases/pnpm-interactions-09-contract/case.json) |
| pnpm | pnpm literal interactions: single, single, optional, canonical, applied | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, source_records, record_dependencies, forbidden_packages | [pnpm-interactions-10-contract](../cases/pnpm-interactions-10-contract/case.json) |
| pnpm | pnpm literal interactions: single, single, optional, renamed, absent | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, source_records, record_dependencies, forbidden_packages | [pnpm-interactions-11-contract](../cases/pnpm-interactions-11-contract/case.json) |
| pnpm | pnpm literal interactions: single, single, optional, renamed, applied | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, source_records, record_dependencies, forbidden_packages | [pnpm-interactions-12-contract](../cases/pnpm-interactions-12-contract/case.json) |
| pnpm | pnpm literal interactions: single, split, prod, canonical, absent | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, source_records, record_dependencies, forbidden_packages | [pnpm-interactions-13-contract](../cases/pnpm-interactions-13-contract/case.json) |
| pnpm | pnpm literal interactions: single, split, prod, canonical, applied | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, source_records, record_dependencies, forbidden_packages | [pnpm-interactions-14-contract](../cases/pnpm-interactions-14-contract/case.json) |
| pnpm | pnpm literal interactions: single, split, prod, renamed, absent | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, source_records, record_dependencies, forbidden_packages | [pnpm-interactions-15-contract](../cases/pnpm-interactions-15-contract/case.json) |
| pnpm | pnpm literal interactions: single, split, prod, renamed, applied | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, source_records, record_dependencies, forbidden_packages | [pnpm-interactions-16-contract](../cases/pnpm-interactions-16-contract/case.json) |
| pnpm | pnpm literal interactions: single, split, dev, canonical, absent | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, source_records, record_dependencies, forbidden_packages | [pnpm-interactions-17-contract](../cases/pnpm-interactions-17-contract/case.json) |
| pnpm | pnpm literal interactions: single, split, dev, canonical, applied | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, source_records, record_dependencies, forbidden_packages | [pnpm-interactions-18-contract](../cases/pnpm-interactions-18-contract/case.json) |
| pnpm | pnpm literal interactions: single, split, dev, renamed, absent | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, source_records, record_dependencies, forbidden_packages | [pnpm-interactions-19-contract](../cases/pnpm-interactions-19-contract/case.json) |
| pnpm | pnpm literal interactions: single, split, dev, renamed, applied | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, source_records, record_dependencies, forbidden_packages | [pnpm-interactions-20-contract](../cases/pnpm-interactions-20-contract/case.json) |
| pnpm | pnpm literal interactions: single, split, optional, canonical, absent | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, source_records, record_dependencies, forbidden_packages | [pnpm-interactions-21-contract](../cases/pnpm-interactions-21-contract/case.json) |
| pnpm | pnpm literal interactions: single, split, optional, canonical, applied | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, source_records, record_dependencies, forbidden_packages | [pnpm-interactions-22-contract](../cases/pnpm-interactions-22-contract/case.json) |
| pnpm | pnpm literal interactions: single, split, optional, renamed, absent | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, source_records, record_dependencies, forbidden_packages | [pnpm-interactions-23-contract](../cases/pnpm-interactions-23-contract/case.json) |
| pnpm | pnpm literal interactions: single, split, optional, renamed, applied | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, source_records, record_dependencies, forbidden_packages | [pnpm-interactions-24-contract](../cases/pnpm-interactions-24-contract/case.json) |
| pnpm | pnpm literal interactions: workspace, single, prod, canonical, absent | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, source_records, record_dependencies, forbidden_packages | [pnpm-interactions-25-contract](../cases/pnpm-interactions-25-contract/case.json) |
| pnpm | pnpm literal interactions: workspace, single, prod, canonical, applied | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, source_records, record_dependencies, forbidden_packages | [pnpm-interactions-26-contract](../cases/pnpm-interactions-26-contract/case.json) |
| pnpm | pnpm literal interactions: workspace, single, prod, renamed, absent | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, source_records, record_dependencies, forbidden_packages | [pnpm-interactions-27-contract](../cases/pnpm-interactions-27-contract/case.json) |
| pnpm | pnpm literal interactions: workspace, single, prod, renamed, applied | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, source_records, record_dependencies, forbidden_packages | [pnpm-interactions-28-contract](../cases/pnpm-interactions-28-contract/case.json) |
| pnpm | pnpm literal interactions: workspace, single, dev, canonical, absent | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, source_records, record_dependencies, forbidden_packages | [pnpm-interactions-29-contract](../cases/pnpm-interactions-29-contract/case.json) |
| pnpm | pnpm literal interactions: workspace, single, dev, canonical, applied | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, source_records, record_dependencies, forbidden_packages | [pnpm-interactions-30-contract](../cases/pnpm-interactions-30-contract/case.json) |
| pnpm | pnpm literal interactions: workspace, single, dev, renamed, absent | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, source_records, record_dependencies, forbidden_packages | [pnpm-interactions-31-contract](../cases/pnpm-interactions-31-contract/case.json) |
| pnpm | pnpm literal interactions: workspace, single, dev, renamed, applied | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, source_records, record_dependencies, forbidden_packages | [pnpm-interactions-32-contract](../cases/pnpm-interactions-32-contract/case.json) |
| pnpm | pnpm literal interactions: workspace, single, optional, canonical, absent | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, source_records, record_dependencies, forbidden_packages | [pnpm-interactions-33-contract](../cases/pnpm-interactions-33-contract/case.json) |
| pnpm | pnpm literal interactions: workspace, single, optional, canonical, applied | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, source_records, record_dependencies, forbidden_packages | [pnpm-interactions-34-contract](../cases/pnpm-interactions-34-contract/case.json) |
| pnpm | pnpm literal interactions: workspace, single, optional, renamed, absent | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, source_records, record_dependencies, forbidden_packages | [pnpm-interactions-35-contract](../cases/pnpm-interactions-35-contract/case.json) |
| pnpm | pnpm literal interactions: workspace, single, optional, renamed, applied | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, source_records, record_dependencies, forbidden_packages | [pnpm-interactions-36-contract](../cases/pnpm-interactions-36-contract/case.json) |
| pnpm | pnpm literal interactions: workspace, split, prod, canonical, absent | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, source_records, record_dependencies, forbidden_packages | [pnpm-interactions-37-contract](../cases/pnpm-interactions-37-contract/case.json) |
| pnpm | pnpm literal interactions: workspace, split, prod, canonical, applied | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, source_records, record_dependencies, forbidden_packages | [pnpm-interactions-38-contract](../cases/pnpm-interactions-38-contract/case.json) |
| pnpm | pnpm literal interactions: workspace, split, prod, renamed, absent | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, source_records, record_dependencies, forbidden_packages | [pnpm-interactions-39-contract](../cases/pnpm-interactions-39-contract/case.json) |
| pnpm | pnpm literal interactions: workspace, split, prod, renamed, applied | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, source_records, record_dependencies, forbidden_packages | [pnpm-interactions-40-contract](../cases/pnpm-interactions-40-contract/case.json) |
| pnpm | pnpm literal interactions: workspace, split, dev, canonical, absent | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, source_records, record_dependencies, forbidden_packages | [pnpm-interactions-41-contract](../cases/pnpm-interactions-41-contract/case.json) |
| pnpm | pnpm literal interactions: workspace, split, dev, canonical, applied | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, source_records, record_dependencies, forbidden_packages | [pnpm-interactions-42-contract](../cases/pnpm-interactions-42-contract/case.json) |
| pnpm | pnpm literal interactions: workspace, split, dev, renamed, absent | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, source_records, record_dependencies, forbidden_packages | [pnpm-interactions-43-contract](../cases/pnpm-interactions-43-contract/case.json) |
| pnpm | pnpm literal interactions: workspace, split, dev, renamed, applied | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, source_records, record_dependencies, forbidden_packages | [pnpm-interactions-44-contract](../cases/pnpm-interactions-44-contract/case.json) |
| pnpm | pnpm literal interactions: workspace, split, optional, canonical, absent | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, source_records, record_dependencies, forbidden_packages | [pnpm-interactions-45-contract](../cases/pnpm-interactions-45-contract/case.json) |
| pnpm | pnpm literal interactions: workspace, split, optional, canonical, applied | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, source_records, record_dependencies, forbidden_packages | [pnpm-interactions-46-contract](../cases/pnpm-interactions-46-contract/case.json) |
| pnpm | pnpm literal interactions: workspace, split, optional, renamed, absent | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, source_records, record_dependencies, forbidden_packages | [pnpm-interactions-47-contract](../cases/pnpm-interactions-47-contract/case.json) |
| pnpm | pnpm literal interactions: workspace, split, optional, renamed, applied | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, source_records, record_dependencies, forbidden_packages | [pnpm-interactions-48-contract](../cases/pnpm-interactions-48-contract/case.json) |
| yarn-berry | yarn-berry literal interactions: npm, single, single, prod | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, source_records, record_dependencies | [yarn-berry-interactions-01-contract](../cases/yarn-berry-interactions-01-contract/case.json) |
| yarn-berry | yarn-berry literal interactions: npm, single, single, dev | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, source_records, record_dependencies | [yarn-berry-interactions-02-contract](../cases/yarn-berry-interactions-02-contract/case.json) |
| yarn-berry | yarn-berry literal interactions: npm, single, single, optional | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, source_records, record_dependencies | [yarn-berry-interactions-03-contract](../cases/yarn-berry-interactions-03-contract/case.json) |
| yarn-berry | yarn-berry literal interactions: npm, single, two, prod | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, source_records, record_dependencies | [yarn-berry-interactions-04-contract](../cases/yarn-berry-interactions-04-contract/case.json) |
| yarn-berry | yarn-berry literal interactions: npm, single, two, dev | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, source_records, record_dependencies | [yarn-berry-interactions-05-contract](../cases/yarn-berry-interactions-05-contract/case.json) |
| yarn-berry | yarn-berry literal interactions: npm, single, two, optional | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, source_records, record_dependencies | [yarn-berry-interactions-06-contract](../cases/yarn-berry-interactions-06-contract/case.json) |
| yarn-berry | yarn-berry literal interactions: npm, workspace, single, prod | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, source_records, record_dependencies | [yarn-berry-interactions-07-contract](../cases/yarn-berry-interactions-07-contract/case.json) |
| yarn-berry | yarn-berry literal interactions: npm, workspace, single, dev | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, source_records, record_dependencies | [yarn-berry-interactions-08-contract](../cases/yarn-berry-interactions-08-contract/case.json) |
| yarn-berry | yarn-berry literal interactions: npm, workspace, single, optional | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, source_records, record_dependencies | [yarn-berry-interactions-09-contract](../cases/yarn-berry-interactions-09-contract/case.json) |
| yarn-berry | yarn-berry literal interactions: npm, workspace, two, prod | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, source_records, record_dependencies | [yarn-berry-interactions-10-contract](../cases/yarn-berry-interactions-10-contract/case.json) |
| yarn-berry | yarn-berry literal interactions: npm, workspace, two, dev | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, source_records, record_dependencies | [yarn-berry-interactions-11-contract](../cases/yarn-berry-interactions-11-contract/case.json) |
| yarn-berry | yarn-berry literal interactions: npm, workspace, two, optional | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, source_records, record_dependencies | [yarn-berry-interactions-12-contract](../cases/yarn-berry-interactions-12-contract/case.json) |
| yarn-berry | yarn-berry literal interactions: url, single, single, prod | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, source_records, record_dependencies | [yarn-berry-interactions-13-contract](../cases/yarn-berry-interactions-13-contract/case.json) |
| yarn-berry | yarn-berry literal interactions: url, single, single, dev | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, source_records, record_dependencies | [yarn-berry-interactions-14-contract](../cases/yarn-berry-interactions-14-contract/case.json) |
| yarn-berry | yarn-berry literal interactions: url, single, single, optional | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, source_records, record_dependencies | [yarn-berry-interactions-15-contract](../cases/yarn-berry-interactions-15-contract/case.json) |
| yarn-berry | yarn-berry literal interactions: url, single, two, prod | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, source_records, record_dependencies | [yarn-berry-interactions-16-contract](../cases/yarn-berry-interactions-16-contract/case.json) |
| yarn-berry | yarn-berry literal interactions: url, single, two, dev | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, source_records, record_dependencies | [yarn-berry-interactions-17-contract](../cases/yarn-berry-interactions-17-contract/case.json) |
| yarn-berry | yarn-berry literal interactions: url, single, two, optional | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, source_records, record_dependencies | [yarn-berry-interactions-18-contract](../cases/yarn-berry-interactions-18-contract/case.json) |
| yarn-berry | yarn-berry literal interactions: url, workspace, single, prod | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, source_records, record_dependencies | [yarn-berry-interactions-19-contract](../cases/yarn-berry-interactions-19-contract/case.json) |
| yarn-berry | yarn-berry literal interactions: url, workspace, single, dev | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, source_records, record_dependencies | [yarn-berry-interactions-20-contract](../cases/yarn-berry-interactions-20-contract/case.json) |
| yarn-berry | yarn-berry literal interactions: url, workspace, single, optional | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, source_records, record_dependencies | [yarn-berry-interactions-21-contract](../cases/yarn-berry-interactions-21-contract/case.json) |
| yarn-berry | yarn-berry literal interactions: url, workspace, two, prod | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, source_records, record_dependencies | [yarn-berry-interactions-22-contract](../cases/yarn-berry-interactions-22-contract/case.json) |
| yarn-berry | yarn-berry literal interactions: url, workspace, two, dev | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, source_records, record_dependencies | [yarn-berry-interactions-23-contract](../cases/yarn-berry-interactions-23-contract/case.json) |
| yarn-berry | yarn-berry literal interactions: url, workspace, two, optional | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, source_records, record_dependencies | [yarn-berry-interactions-24-contract](../cases/yarn-berry-interactions-24-contract/case.json) |
| yarn-berry | yarn-berry literal interactions: patch, single, single, prod | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, source_records, record_dependencies | [yarn-berry-interactions-25-contract](../cases/yarn-berry-interactions-25-contract/case.json) |
| yarn-berry | yarn-berry literal interactions: patch, single, single, dev | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, source_records, record_dependencies | [yarn-berry-interactions-26-contract](../cases/yarn-berry-interactions-26-contract/case.json) |
| yarn-berry | yarn-berry literal interactions: patch, single, single, optional | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, source_records, record_dependencies | [yarn-berry-interactions-27-contract](../cases/yarn-berry-interactions-27-contract/case.json) |
| yarn-berry | yarn-berry literal interactions: patch, single, two, prod | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, source_records, record_dependencies | [yarn-berry-interactions-28-contract](../cases/yarn-berry-interactions-28-contract/case.json) |
| yarn-berry | yarn-berry literal interactions: patch, single, two, dev | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, source_records, record_dependencies | [yarn-berry-interactions-29-contract](../cases/yarn-berry-interactions-29-contract/case.json) |
| yarn-berry | yarn-berry literal interactions: patch, single, two, optional | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, source_records, record_dependencies | [yarn-berry-interactions-30-contract](../cases/yarn-berry-interactions-30-contract/case.json) |
| yarn-berry | yarn-berry literal interactions: patch, workspace, single, prod | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, source_records, record_dependencies | [yarn-berry-interactions-31-contract](../cases/yarn-berry-interactions-31-contract/case.json) |
| yarn-berry | yarn-berry literal interactions: patch, workspace, single, dev | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, source_records, record_dependencies | [yarn-berry-interactions-32-contract](../cases/yarn-berry-interactions-32-contract/case.json) |
| yarn-berry | yarn-berry literal interactions: patch, workspace, single, optional | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, source_records, record_dependencies | [yarn-berry-interactions-33-contract](../cases/yarn-berry-interactions-33-contract/case.json) |
| yarn-berry | yarn-berry literal interactions: patch, workspace, two, prod | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, source_records, record_dependencies | [yarn-berry-interactions-34-contract](../cases/yarn-berry-interactions-34-contract/case.json) |
| yarn-berry | yarn-berry literal interactions: patch, workspace, two, dev | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, source_records, record_dependencies | [yarn-berry-interactions-35-contract](../cases/yarn-berry-interactions-35-contract/case.json) |
| yarn-berry | yarn-berry literal interactions: patch, workspace, two, optional | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, source_records, record_dependencies | [yarn-berry-interactions-36-contract](../cases/yarn-berry-interactions-36-contract/case.json) |
| yarn-classic | yarn-classic literal interactions: single, single, single, prod | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies | [yarn-classic-interactions-01-contract](../cases/yarn-classic-interactions-01-contract/case.json) |
| yarn-classic | yarn-classic literal interactions: single, single, single, dev | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies | [yarn-classic-interactions-02-contract](../cases/yarn-classic-interactions-02-contract/case.json) |
| yarn-classic | yarn-classic literal interactions: single, single, single, optional | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies | [yarn-classic-interactions-03-contract](../cases/yarn-classic-interactions-03-contract/case.json) |
| yarn-classic | yarn-classic literal interactions: single, single, two, prod | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies | [yarn-classic-interactions-04-contract](../cases/yarn-classic-interactions-04-contract/case.json) |
| yarn-classic | yarn-classic literal interactions: single, single, two, dev | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies | [yarn-classic-interactions-05-contract](../cases/yarn-classic-interactions-05-contract/case.json) |
| yarn-classic | yarn-classic literal interactions: single, single, two, optional | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies | [yarn-classic-interactions-06-contract](../cases/yarn-classic-interactions-06-contract/case.json) |
| yarn-classic | yarn-classic literal interactions: single, workspace, single, prod | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies | [yarn-classic-interactions-07-contract](../cases/yarn-classic-interactions-07-contract/case.json) |
| yarn-classic | yarn-classic literal interactions: single, workspace, single, dev | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies | [yarn-classic-interactions-08-contract](../cases/yarn-classic-interactions-08-contract/case.json) |
| yarn-classic | yarn-classic literal interactions: single, workspace, single, optional | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies | [yarn-classic-interactions-09-contract](../cases/yarn-classic-interactions-09-contract/case.json) |
| yarn-classic | yarn-classic literal interactions: single, workspace, two, prod | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies | [yarn-classic-interactions-10-contract](../cases/yarn-classic-interactions-10-contract/case.json) |
| yarn-classic | yarn-classic literal interactions: single, workspace, two, dev | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies | [yarn-classic-interactions-11-contract](../cases/yarn-classic-interactions-11-contract/case.json) |
| yarn-classic | yarn-classic literal interactions: single, workspace, two, optional | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies | [yarn-classic-interactions-12-contract](../cases/yarn-classic-interactions-12-contract/case.json) |
| yarn-classic | yarn-classic literal interactions: union, single, single, prod | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies | [yarn-classic-interactions-13-contract](../cases/yarn-classic-interactions-13-contract/case.json) |
| yarn-classic | yarn-classic literal interactions: union, single, single, dev | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies | [yarn-classic-interactions-14-contract](../cases/yarn-classic-interactions-14-contract/case.json) |
| yarn-classic | yarn-classic literal interactions: union, single, single, optional | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies | [yarn-classic-interactions-15-contract](../cases/yarn-classic-interactions-15-contract/case.json) |
| yarn-classic | yarn-classic literal interactions: union, single, two, prod | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies | [yarn-classic-interactions-16-contract](../cases/yarn-classic-interactions-16-contract/case.json) |
| yarn-classic | yarn-classic literal interactions: union, single, two, dev | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies | [yarn-classic-interactions-17-contract](../cases/yarn-classic-interactions-17-contract/case.json) |
| yarn-classic | yarn-classic literal interactions: union, single, two, optional | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies | [yarn-classic-interactions-18-contract](../cases/yarn-classic-interactions-18-contract/case.json) |
| yarn-classic | yarn-classic literal interactions: union, workspace, single, prod | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies | [yarn-classic-interactions-19-contract](../cases/yarn-classic-interactions-19-contract/case.json) |
| yarn-classic | yarn-classic literal interactions: union, workspace, single, dev | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies | [yarn-classic-interactions-20-contract](../cases/yarn-classic-interactions-20-contract/case.json) |
| yarn-classic | yarn-classic literal interactions: union, workspace, single, optional | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies | [yarn-classic-interactions-21-contract](../cases/yarn-classic-interactions-21-contract/case.json) |
| yarn-classic | yarn-classic literal interactions: union, workspace, two, prod | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies | [yarn-classic-interactions-22-contract](../cases/yarn-classic-interactions-22-contract/case.json) |
| yarn-classic | yarn-classic literal interactions: union, workspace, two, dev | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies | [yarn-classic-interactions-23-contract](../cases/yarn-classic-interactions-23-contract/case.json) |
| yarn-classic | yarn-classic literal interactions: union, workspace, two, optional | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies | [yarn-classic-interactions-24-contract](../cases/yarn-classic-interactions-24-contract/case.json) |
| pnpm | pnpm literal interactions: single, single, prod, canonical, absent | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, source_records, record_dependencies, forbidden_packages | [pnpm-v6-single-records-contract](../cases/pnpm-v6-single-records-contract/case.json) |
| pnpm | pnpm literal interactions: single, split, prod, canonical, absent | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, source_records, record_dependencies, forbidden_packages | [pnpm-v6-split-records-contract](../cases/pnpm-v6-split-records-contract/case.json) |
| gradle | valid locked configurations with no modules | empty_inventory | [gradle-empty-configurations-contract](../cases/gradle-empty-configurations-contract/case.json) |
| gradle | context=project, layout=single, versions=shared | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, configuration_memberships | [gradle-interactions-01-contract](../cases/gradle-interactions-01-contract/case.json) |
| gradle | context=project, layout=single, versions=split | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, configuration_memberships | [gradle-interactions-02-contract](../cases/gradle-interactions-02-contract/case.json) |
| gradle | context=project, layout=nested, versions=shared | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, configuration_memberships | [gradle-interactions-03-contract](../cases/gradle-interactions-03-contract/case.json) |
| gradle | context=project, layout=nested, versions=split | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, configuration_memberships | [gradle-interactions-04-contract](../cases/gradle-interactions-04-contract/case.json) |
| gradle | context=buildscript, layout=single, versions=shared | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, configuration_memberships | [gradle-interactions-05-contract](../cases/gradle-interactions-05-contract/case.json) |
| gradle | context=buildscript, layout=single, versions=split | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, configuration_memberships | [gradle-interactions-06-contract](../cases/gradle-interactions-06-contract/case.json) |
| gradle | context=buildscript, layout=nested, versions=shared | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, configuration_memberships | [gradle-interactions-07-contract](../cases/gradle-interactions-07-contract/case.json) |
| gradle | context=buildscript, layout=nested, versions=split | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, configuration_memberships | [gradle-interactions-08-contract](../cases/gradle-interactions-08-contract/case.json) |
| gradle | context=both, layout=single, versions=shared | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, configuration_memberships | [gradle-interactions-09-contract](../cases/gradle-interactions-09-contract/case.json) |
| gradle | context=both, layout=single, versions=split | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, configuration_memberships | [gradle-interactions-10-contract](../cases/gradle-interactions-10-contract/case.json) |
| gradle | context=both, layout=nested, versions=shared | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, configuration_memberships | [gradle-interactions-11-contract](../cases/gradle-interactions-11-contract/case.json) |
| gradle | context=both, layout=nested, versions=split | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, configuration_memberships | [gradle-interactions-12-contract](../cases/gradle-interactions-12-contract/case.json) |
| gradle | equivalent ordering and line endings (ordered) | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, configuration_memberships | [gradle-ordered-contract](../cases/gradle-ordered-contract/case.json) |
| gradle | equivalent ordering and line endings (reordered) | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, configuration_memberships | [gradle-reordered-contract](../cases/gradle-reordered-contract/case.json) |
| poetry | scope=base, manifest=modern, source=registry | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, source_records | [poetry-interactions-01-contract](../cases/poetry-interactions-01-contract/case.json) |
| poetry | scope=base, manifest=modern, source=git | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, source_records | [poetry-interactions-02-contract](../cases/poetry-interactions-02-contract/case.json) |
| poetry | scope=base, manifest=classic, source=registry | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, source_records | [poetry-interactions-03-contract](../cases/poetry-interactions-03-contract/case.json) |
| poetry | scope=base, manifest=classic, source=git | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, source_records | [poetry-interactions-04-contract](../cases/poetry-interactions-04-contract/case.json) |
| poetry | scope=extra, manifest=modern, source=registry | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, source_records | [poetry-interactions-05-contract](../cases/poetry-interactions-05-contract/case.json) |
| poetry | scope=extra, manifest=modern, source=git | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, source_records | [poetry-interactions-06-contract](../cases/poetry-interactions-06-contract/case.json) |
| poetry | scope=extra, manifest=classic, source=registry | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, source_records | [poetry-interactions-07-contract](../cases/poetry-interactions-07-contract/case.json) |
| poetry | scope=extra, manifest=classic, source=git | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, source_records | [poetry-interactions-08-contract](../cases/poetry-interactions-08-contract/case.json) |
| poetry | scope=group, manifest=modern, source=registry | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, source_records | [poetry-interactions-09-contract](../cases/poetry-interactions-09-contract/case.json) |
| poetry | scope=group, manifest=modern, source=git | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, source_records | [poetry-interactions-10-contract](../cases/poetry-interactions-10-contract/case.json) |
| poetry | scope=group, manifest=classic, source=registry | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, source_records | [poetry-interactions-11-contract](../cases/poetry-interactions-11-contract/case.json) |
| poetry | scope=group, manifest=classic, source=git | coordinate_recall, coordinate_precision, dependency_edges, declared_origins, root_dependencies, source_records | [poetry-interactions-12-contract](../cases/poetry-interactions-12-contract/case.json) |
| bun | empty-locked-inventory | empty_inventory | [bun-empty-locked-inventory-contract](../cases/bun-empty-locked-inventory-contract/case.json) |
| bun | git-unknown-version | coordinate_precision, coordinate_recall, declared_origins, dependency_edges, root_dependencies | [bun-git-unknown-version-contract](../cases/bun-git-unknown-version-contract/case.json) |
| bun | format=v0, alias=canonical, scope=prod | coordinate_precision, coordinate_recall, declared_origins, dependency_edges, root_dependencies | [bun-interactions-01-contract](../cases/bun-interactions-01-contract/case.json) |
| bun | format=v0, alias=canonical, scope=dev | coordinate_precision, coordinate_recall, declared_origins, dependency_edges, root_dependencies | [bun-interactions-02-contract](../cases/bun-interactions-02-contract/case.json) |
| bun | format=v0, alias=canonical, scope=optional | coordinate_precision, coordinate_recall, declared_origins, dependency_edges, root_dependencies | [bun-interactions-03-contract](../cases/bun-interactions-03-contract/case.json) |
| bun | format=v0, alias=renamed, scope=prod | coordinate_precision, coordinate_recall, declared_origins, dependency_edges, root_dependencies | [bun-interactions-04-contract](../cases/bun-interactions-04-contract/case.json) |
| bun | format=v0, alias=renamed, scope=dev | coordinate_precision, coordinate_recall, declared_origins, dependency_edges, root_dependencies | [bun-interactions-05-contract](../cases/bun-interactions-05-contract/case.json) |
| bun | format=v0, alias=renamed, scope=optional | coordinate_precision, coordinate_recall, declared_origins, dependency_edges, root_dependencies | [bun-interactions-06-contract](../cases/bun-interactions-06-contract/case.json) |
| bun | format=v1, alias=canonical, scope=prod | coordinate_precision, coordinate_recall, declared_origins, dependency_edges, root_dependencies | [bun-interactions-07-contract](../cases/bun-interactions-07-contract/case.json) |
| bun | format=v1, alias=canonical, scope=dev | coordinate_precision, coordinate_recall, declared_origins, dependency_edges, root_dependencies | [bun-interactions-08-contract](../cases/bun-interactions-08-contract/case.json) |
| bun | format=v1, alias=canonical, scope=optional | coordinate_precision, coordinate_recall, declared_origins, dependency_edges, root_dependencies | [bun-interactions-09-contract](../cases/bun-interactions-09-contract/case.json) |
| bun | format=v1, alias=renamed, scope=prod | coordinate_precision, coordinate_recall, declared_origins, dependency_edges, root_dependencies | [bun-interactions-10-contract](../cases/bun-interactions-10-contract/case.json) |
| bun | format=v1, alias=renamed, scope=dev | coordinate_precision, coordinate_recall, declared_origins, dependency_edges, root_dependencies | [bun-interactions-11-contract](../cases/bun-interactions-11-contract/case.json) |
| bun | format=v1, alias=renamed, scope=optional | coordinate_precision, coordinate_recall, declared_origins, dependency_edges, root_dependencies | [bun-interactions-12-contract](../cases/bun-interactions-12-contract/case.json) |
| bun | format=v2, alias=canonical, scope=prod | coordinate_precision, coordinate_recall, declared_origins, dependency_edges, root_dependencies | [bun-interactions-13-contract](../cases/bun-interactions-13-contract/case.json) |
| bun | format=v2, alias=canonical, scope=dev | coordinate_precision, coordinate_recall, declared_origins, dependency_edges, root_dependencies | [bun-interactions-14-contract](../cases/bun-interactions-14-contract/case.json) |
| bun | format=v2, alias=canonical, scope=optional | coordinate_precision, coordinate_recall, declared_origins, dependency_edges, root_dependencies | [bun-interactions-15-contract](../cases/bun-interactions-15-contract/case.json) |
| bun | format=v2, alias=renamed, scope=prod | coordinate_precision, coordinate_recall, declared_origins, dependency_edges, root_dependencies | [bun-interactions-16-contract](../cases/bun-interactions-16-contract/case.json) |
| bun | format=v2, alias=renamed, scope=dev | coordinate_precision, coordinate_recall, declared_origins, dependency_edges, root_dependencies | [bun-interactions-17-contract](../cases/bun-interactions-17-contract/case.json) |
| bun | format=v2, alias=renamed, scope=optional | coordinate_precision, coordinate_recall, declared_origins, dependency_edges, root_dependencies | [bun-interactions-18-contract](../cases/bun-interactions-18-contract/case.json) |
| bun | nested-version-context | coordinate_precision, coordinate_recall, declared_origins, dependency_edges, root_dependencies | [bun-nested-version-context-contract](../cases/bun-nested-version-context-contract/case.json) |
| bun | url-unknown-version | coordinate_precision, coordinate_recall, declared_origins, dependency_edges, root_dependencies | [bun-url-unknown-version-contract](../cases/bun-url-unknown-version-contract/case.json) |
| bundler | empty-lock | empty_inventory | [bundler-empty-lock-contract](../cases/bundler-empty-lock-contract/case.json) |
| bundler | source=registry, platform=ruby, topology=chain | coordinate_precision, coordinate_recall, declared_origins, dependency_edges, root_dependencies | [bundler-interactions-01-contract](../cases/bundler-interactions-01-contract/case.json) |
| bundler | source=registry, platform=ruby, topology=missing | coordinate_precision, coordinate_recall, declared_origins, dependency_edges, root_dependencies | [bundler-interactions-02-contract](../cases/bundler-interactions-02-contract/case.json) |
| bundler | source=registry, platform=native, topology=chain | coordinate_precision, coordinate_recall, declared_origins, dependency_edges, root_dependencies | [bundler-interactions-03-contract](../cases/bundler-interactions-03-contract/case.json) |
| bundler | source=registry, platform=native, topology=missing | coordinate_precision, coordinate_recall, declared_origins, dependency_edges, root_dependencies | [bundler-interactions-04-contract](../cases/bundler-interactions-04-contract/case.json) |
| bundler | source=git, platform=ruby, topology=chain | coordinate_precision, coordinate_recall, declared_origins, dependency_edges, root_dependencies | [bundler-interactions-05-contract](../cases/bundler-interactions-05-contract/case.json) |
| bundler | source=git, platform=ruby, topology=missing | coordinate_precision, coordinate_recall, declared_origins, dependency_edges, root_dependencies | [bundler-interactions-06-contract](../cases/bundler-interactions-06-contract/case.json) |
| bundler | source=git, platform=native, topology=chain | coordinate_precision, coordinate_recall, declared_origins, dependency_edges, root_dependencies | [bundler-interactions-07-contract](../cases/bundler-interactions-07-contract/case.json) |
| bundler | source=git, platform=native, topology=missing | coordinate_precision, coordinate_recall, declared_origins, dependency_edges, root_dependencies | [bundler-interactions-08-contract](../cases/bundler-interactions-08-contract/case.json) |
| bundler | source=path, platform=ruby, topology=chain | coordinate_precision, coordinate_recall, declared_origins, dependency_edges, root_dependencies | [bundler-interactions-09-contract](../cases/bundler-interactions-09-contract/case.json) |
| bundler | source=path, platform=ruby, topology=missing | coordinate_precision, coordinate_recall, declared_origins, dependency_edges, root_dependencies | [bundler-interactions-10-contract](../cases/bundler-interactions-10-contract/case.json) |
| bundler | source=path, platform=native, topology=chain | coordinate_precision, coordinate_recall, declared_origins, dependency_edges, root_dependencies | [bundler-interactions-11-contract](../cases/bundler-interactions-11-contract/case.json) |
| bundler | source=path, platform=native, topology=missing | coordinate_precision, coordinate_recall, declared_origins, dependency_edges, root_dependencies | [bundler-interactions-12-contract](../cases/bundler-interactions-12-contract/case.json) |
| composer | conflicting-literal-pin | coordinate_precision, coordinate_recall, declared_origins, dependency_edges, root_dependencies | [composer-conflicting-literal-pin-contract](../cases/composer-conflicting-literal-pin-contract/case.json) |
| composer | The exact virtual requirement selects the provide link. | coordinate_recall, coordinate_precision, dependency_edges, forbidden_packages | [composer-lock-provide-contract](../cases/composer-lock-provide-contract/case.json) |
| composer | The exact virtual requirement selects the replace link. | coordinate_recall, coordinate_precision, dependency_edges, forbidden_packages | [composer-lock-replace-contract](../cases/composer-lock-replace-contract/case.json) |
| composer | An exact 8.0.0 request selects the fork with a self.version replacement present. | coordinate_recall, coordinate_precision, dependency_edges, forbidden_packages | [composer-self-version-match-contract](../cases/composer-self-version-match-contract/case.json) |
| composer | An exact 1.0.0 request selects the provider with a self.version replacement present. | coordinate_recall, coordinate_precision, dependency_edges, forbidden_packages | [composer-self-version-miss-contract](../cases/composer-self-version-miss-contract/case.json) |
| composer | An exact 1.0.0 request selects a concrete API lock record with the same self.version replacement present. | coordinate_recall, coordinate_precision, dependency_edges, forbidden_packages | [composer-concrete-api-contract](../cases/composer-concrete-api-contract/case.json) |
| composer | scope=prod, source=dist, graph=chain | coordinate_precision, coordinate_recall, declared_origins, dependency_edges, root_dependencies | [composer-interactions-01-contract](../cases/composer-interactions-01-contract/case.json) |
| composer | scope=prod, source=dist, graph=diamond | coordinate_precision, coordinate_recall, declared_origins, dependency_edges, root_dependencies | [composer-interactions-02-contract](../cases/composer-interactions-02-contract/case.json) |
| composer | scope=prod, source=git, graph=chain | coordinate_precision, coordinate_recall, declared_origins, dependency_edges, root_dependencies | [composer-interactions-03-contract](../cases/composer-interactions-03-contract/case.json) |
| composer | scope=prod, source=git, graph=diamond | coordinate_precision, coordinate_recall, declared_origins, dependency_edges, root_dependencies | [composer-interactions-04-contract](../cases/composer-interactions-04-contract/case.json) |
| composer | scope=prod, source=path, graph=chain | coordinate_precision, coordinate_recall, declared_origins, dependency_edges, root_dependencies | [composer-interactions-05-contract](../cases/composer-interactions-05-contract/case.json) |
| composer | scope=prod, source=path, graph=diamond | coordinate_precision, coordinate_recall, declared_origins, dependency_edges, root_dependencies | [composer-interactions-06-contract](../cases/composer-interactions-06-contract/case.json) |
| composer | scope=dev, source=dist, graph=chain | coordinate_precision, coordinate_recall, declared_origins, dependency_edges, root_dependencies | [composer-interactions-07-contract](../cases/composer-interactions-07-contract/case.json) |
| composer | scope=dev, source=dist, graph=diamond | coordinate_precision, coordinate_recall, declared_origins, dependency_edges, root_dependencies | [composer-interactions-08-contract](../cases/composer-interactions-08-contract/case.json) |
| composer | scope=dev, source=git, graph=chain | coordinate_precision, coordinate_recall, declared_origins, dependency_edges, root_dependencies | [composer-interactions-09-contract](../cases/composer-interactions-09-contract/case.json) |
| composer | scope=dev, source=git, graph=diamond | coordinate_precision, coordinate_recall, declared_origins, dependency_edges, root_dependencies | [composer-interactions-10-contract](../cases/composer-interactions-10-contract/case.json) |
| composer | scope=dev, source=path, graph=chain | coordinate_precision, coordinate_recall, declared_origins, dependency_edges, root_dependencies | [composer-interactions-11-contract](../cases/composer-interactions-11-contract/case.json) |
| composer | scope=dev, source=path, graph=diamond | coordinate_precision, coordinate_recall, declared_origins, dependency_edges, root_dependencies | [composer-interactions-12-contract](../cases/composer-interactions-12-contract/case.json) |
| deno | empty-lock | empty_inventory | [deno-empty-lock-contract](../cases/deno-empty-lock-contract/case.json) |
| deno | format=v2, evidence=standalone, topology=chain | coordinate_precision, coordinate_recall, declared_origins, dependency_edges, root_dependencies | [deno-interactions-01-contract](../cases/deno-interactions-01-contract/case.json) |
| deno | format=v2, evidence=standalone, topology=cycle | coordinate_precision, coordinate_recall, declared_origins, dependency_edges, root_dependencies | [deno-interactions-02-contract](../cases/deno-interactions-02-contract/case.json) |
| deno | format=v2, evidence=source, topology=chain | coordinate_precision, coordinate_recall, declared_origins, dependency_edges, root_dependencies | [deno-interactions-03-contract](../cases/deno-interactions-03-contract/case.json) |
| deno | format=v2, evidence=source, topology=cycle | coordinate_precision, coordinate_recall, declared_origins, dependency_edges, root_dependencies | [deno-interactions-04-contract](../cases/deno-interactions-04-contract/case.json) |
| deno | format=v3, evidence=standalone, topology=chain | coordinate_precision, coordinate_recall, declared_origins, dependency_edges, root_dependencies | [deno-interactions-05-contract](../cases/deno-interactions-05-contract/case.json) |
| deno | format=v3, evidence=standalone, topology=cycle | coordinate_precision, coordinate_recall, declared_origins, dependency_edges, root_dependencies | [deno-interactions-06-contract](../cases/deno-interactions-06-contract/case.json) |
| deno | format=v3, evidence=source, topology=chain | coordinate_precision, coordinate_recall, declared_origins, dependency_edges, root_dependencies | [deno-interactions-07-contract](../cases/deno-interactions-07-contract/case.json) |
| deno | format=v3, evidence=source, topology=cycle | coordinate_precision, coordinate_recall, declared_origins, dependency_edges, root_dependencies | [deno-interactions-08-contract](../cases/deno-interactions-08-contract/case.json) |
| deno | format=v4, evidence=standalone, topology=chain | coordinate_precision, coordinate_recall, declared_origins, dependency_edges, root_dependencies | [deno-interactions-09-contract](../cases/deno-interactions-09-contract/case.json) |
| deno | format=v4, evidence=standalone, topology=cycle | coordinate_precision, coordinate_recall, declared_origins, dependency_edges, root_dependencies | [deno-interactions-10-contract](../cases/deno-interactions-10-contract/case.json) |
| deno | format=v4, evidence=source, topology=chain | coordinate_precision, coordinate_recall, declared_origins, dependency_edges, root_dependencies | [deno-interactions-11-contract](../cases/deno-interactions-11-contract/case.json) |
| deno | format=v4, evidence=source, topology=cycle | coordinate_precision, coordinate_recall, declared_origins, dependency_edges, root_dependencies | [deno-interactions-12-contract](../cases/deno-interactions-12-contract/case.json) |
| deno | format=v5, evidence=standalone, topology=chain | coordinate_precision, coordinate_recall, declared_origins, dependency_edges, root_dependencies | [deno-interactions-13-contract](../cases/deno-interactions-13-contract/case.json) |
| deno | format=v5, evidence=standalone, topology=cycle | coordinate_precision, coordinate_recall, declared_origins, dependency_edges, root_dependencies | [deno-interactions-14-contract](../cases/deno-interactions-14-contract/case.json) |
| deno | format=v5, evidence=source, topology=chain | coordinate_precision, coordinate_recall, declared_origins, dependency_edges, root_dependencies | [deno-interactions-15-contract](../cases/deno-interactions-15-contract/case.json) |
| deno | format=v5, evidence=source, topology=cycle | coordinate_precision, coordinate_recall, declared_origins, dependency_edges, root_dependencies | [deno-interactions-16-contract](../cases/deno-interactions-16-contract/case.json) |
| deno | jsr-v4-dependency | coordinate_precision, coordinate_recall, declared_origins, dependency_edges, root_dependencies | [deno-jsr-v4-dependency-contract](../cases/deno-jsr-v4-dependency-contract/case.json) |
| deno | jsr-v5-dependency | coordinate_precision, coordinate_recall, declared_origins, dependency_edges, root_dependencies | [deno-jsr-v5-dependency-contract](../cases/deno-jsr-v5-dependency-contract/case.json) |
| bundler | contradictory literal pin cannot establish a selected dependency edge | coordinate_precision, coordinate_recall, declared_origins, dependency_edges, root_dependencies | [bundler-conflicting-literal-pin-contract](../cases/bundler-conflicting-literal-pin-contract/case.json) |
| composer | contradictory literal constraint | coordinate_precision, coordinate_recall, dependency_edges, recorded_origins | [composer-installed-conflicting-pin-contract](../cases/composer-installed-conflicting-pin-contract/case.json) |
| composer | virtual capability version differs from provider release | coordinate_precision, coordinate_recall, dependency_edges, recorded_origins | [composer-installed-virtual-capability-contract](../cases/composer-installed-virtual-capability-contract/case.json) |
| helm | Helm chart lock dependencies | coordinate_precision, coordinate_recall | [helm-chart-lock-contract](../cases/helm-chart-lock-contract/case.json) |
| helm | Helm chart manifest dependencies | coordinate_precision, coordinate_recall, declared_origins | [helm-chart-manifest-contract](../cases/helm-chart-manifest-contract/case.json) |
| npm | npm v2 local link and compatibility tree | coordinate_precision, coordinate_recall, declared_origins, dependency_edges, root_dependencies | [npm-v2-local-link-contract](../cases/npm-v2-local-link-contract/case.json) |
| npm-archive | npm archive identity and exact digest | artifact_sha256, coordinate_precision, coordinate_recall, declared_origins, dependency_edges, forbidden_packages | [npm-archive-payload-contract](../cases/npm-archive-payload-contract/case.json) |
| gem-archive | gem archive identity and exact digest | artifact_sha256, coordinate_precision, coordinate_recall, declared_origins, dependency_edges, forbidden_packages | [gem-archive-payload-contract](../cases/gem-archive-payload-contract/case.json) |
| gem-archive | The pinned dependency is present as a nested gem. | coordinate_recall, coordinate_precision, containment_edges, archive_references | [gem-archive-pinned-dependency-bundled-contract](../cases/gem-archive-pinned-dependency-bundled-contract/case.json) |
| shards | Crystal Shards v1 Git identity | coordinate_precision, coordinate_recall, declared_origins, dependency_edges | [shards-v1-git-contract](../cases/shards-v1-git-contract/case.json) |
| shards | Crystal Shards v2 Git identity | coordinate_precision, coordinate_recall, declared_origins, dependency_edges | [shards-v2-git-contract](../cases/shards-v2-git-contract/case.json) |
| github-actions | Action subpath and reusable workflow | coordinate_precision, coordinate_recall, declared_origins, dependency_edges, forbidden_packages | [github-actions-uses-contract](../cases/github-actions-uses-contract/case.json) |
| pear | PEAR and PECL releases, custom channel and ignored backup | coordinate_recall, coordinate_precision, forbidden_packages | [pear-installed-channels-contract](../cases/pear-installed-channels-contract/case.json) |
| wordpress | WordPress plugin dependencies by slug | coordinate_precision, coordinate_recall, declared_origins, dependency_edges | [wordpress-plugin-headers-contract](../cases/wordpress-plugin-headers-contract/case.json) |
| maven-tree | Resolved Maven JSON dependency tree | coordinate_precision, coordinate_recall, declared_origins, dependency_edges, root_dependencies | [maven-tree-resolved-contract](../cases/maven-tree-resolved-contract/case.json) |
| maven-tree | The runtime leaf is a direct project dependency alongside the compile and test dependencies. | coordinate_recall, coordinate_precision, declared_origins, dependency_edges, root_dependencies | [maven-tree-direct-leaf-contract](../cases/maven-tree-direct-leaf-contract/case.json) |
| maven-tree | The same transitive leaf moves from the compile dependency to the test dependency with fixed direct roots. | coordinate_recall, coordinate_precision, declared_origins, dependency_edges, root_dependencies | [maven-tree-transitive-parent-contract](../cases/maven-tree-transitive-parent-contract/case.json) |
| sbt | sbt Scala binary suffix and multiple artifacts | coordinate_precision, coordinate_recall, declared_origins, dependency_edges | [sbt-lock-cross-build-contract](../cases/sbt-lock-cross-build-contract/case.json) |
| conda-lock | Conda unified lock with pip records | coordinate_precision, coordinate_recall, declared_origins, dependency_edges | [conda-lock-managers-contract](../cases/conda-lock-managers-contract/case.json) |
| pixi | Pixi v6 selected package records | coordinate_precision, coordinate_recall, declared_origins, dependency_edges | [pixi-v6-environment-contract](../cases/pixi-v6-environment-contract/case.json) |
| pixi | Pixi v7 selected package records | coordinate_precision, coordinate_recall, declared_origins, dependency_edges | [pixi-v7-environment-contract](../cases/pixi-v7-environment-contract/case.json) |
| apk | Fuzzy constraints end at version component boundaries | coordinate_recall, coordinate_precision, dependency_edges | [apk-fuzzy-boundary-contract](../cases/apk-fuzzy-boundary-contract/case.json) |
| poetry | Marker-specific ranges select distinct locked releases | coordinate_recall, coordinate_precision, dependency_edges, root_dependencies | [poetry-range-forks-contract](../cases/poetry-range-forks-contract/case.json) |
| poetry | Sole locked version outside the required range | coordinate_recall, coordinate_precision, dependency_edges, root_dependencies | [poetry-range-mismatch-contract](../cases/poetry-range-mismatch-contract/case.json) |

The Pixi v6 and v7 environment cases supersede the two `-selected-` cases
from `ec75008`. Rattler rejected scalar channels in both inputs and the v6
package records lacked the Conda locator. The corrected cases retain the
original expected files byte for byte. The validation suite now reads both
locks and the unified conda-lock fixture through Rattler and checks the
selected packages, distribution URLs and locked Conda edges offline.
For the two PyPI populations, the raw lock records and Rattler's decoded
requirements establish the empty dependency edge sets.
The same `--rattler` option checks the
[installed Conda prefix](../cases/conda-installed-prefix-contract/case.json).
Rattler's `PackageRecord` supplies installed coordinates, and its `MatchSpec`
matches dependency targets within that prefix. Literal `url` values from
`conda-meta` supply recorded archive origins.

The default `apk-installed` reader uses the `P` and `V` fields in the four
supplied installed databases for package coordinates. It checks numeric
`=` and `>=` requirements and numeric `~` prefixes at version component
boundaries. Versioned `p` records supply the capability version for the
comparison, and the installed provider supplies the edge endpoint.
[apk-tools version comparison](https://github.com/alpinelinux/apk-tools/blob/v2.14.6/src/version.c)

With `--debian`, `dpkg-query` reads the supplied status databases. The reader
preserves version epochs, checks the exclusion of configuration-only records,
and uses `dpkg --compare-versions` to find a unique installed target for each
checked dependency. Versioned `Provides` entries supply comparison versions
and point to the installed provider's coordinate. [Debian policy on relationships](https://www.debian.org/doc/debian-policy/ch-relationships.html)

The same flag uses `dpkg-deb` to check the empty-payload archive. Its control
member supplies the package coordinate and the explicit external dependency.
The payload stream establishes the absence of additional contained packages.
[dpkg-deb manual](https://manpages.debian.org/bookworm/dpkg/dpkg-deb.1.en.html)

The `helm` reader checks chart dependencies from the supplied v2 manifest
and lock. It uses each dependency's `name` field as the package identity.
The manifest's tilde range supplies an unknown release version and its
literal repository supplies a declared origin. The lock supplies a fixed
numeric version. The reader projects these declarations before chart
activation and reads the YAML offline.
[Helm chart dependencies](https://helm.sh/docs/v3/topics/charts/#chart-dependencies) · [Helm lock behavior](https://helm.sh/docs/v3/helm/helm_dependency_build/)

## Scored fields by ecosystem

Counts are scoped populations, not independent project samples or accuracy
scores. Coordinates counts populations with coordinate recall. Empty-only contracts have a separate column. Declared and installation-recorded source assertions are kept separate.

| Ecosystem | Coordinates | Package edges | Root declarations | Declared origins | Recorded origins | Source records | Empty inventories | Go replacements | Record edges | Configuration memberships | Archive SHA-256 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| apk | 8 | 4 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| cargo | 62 | 60 | 55 | 58 | 0 | 51 | 0 | 0 | 2 | 0 | 0 |
| cocoapods | 1 | 1 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| composer | 23 | 22 | 13 | 14 | 3 | 0 | 0 | 0 | 0 | 0 | 0 |
| conan | 2 | 2 | 0 | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| conda | 4 | 4 | 0 | 3 | 1 | 0 | 0 | 0 | 0 | 0 | 0 |
| deb | 8 | 4 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| gem | 30 | 25 | 17 | 21 | 0 | 2 | 1 | 0 | 2 | 0 | 1 |
| github-actions | 1 | 1 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| golang | 85 | 81 | 83 | 79 | 0 | 0 | 0 | 79 | 0 | 0 | 0 |
| hackage | 2 | 2 | 0 | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| helm | 2 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| hex | 3 | 3 | 0 | 3 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| jsr | 3 | 2 | 2 | 2 | 0 | 0 | 1 | 0 | 0 | 0 | 0 |
| julia | 2 | 2 | 0 | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| maven | 110 | 103 | 83 | 104 | 0 | 0 | 2 | 0 | 0 | 17 | 0 |
| npm | 246 | 229 | 167 | 218 | 0 | 143 | 4 | 0 | 91 | 0 | 1 |
| nuget | 70 | 64 | 60 | 62 | 1 | 0 | 0 | 0 | 0 | 0 | 0 |
| pub | 2 | 2 | 0 | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| pear | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| pypi | 102 | 79 | 66 | 75 | 1 | 56 | 1 | 0 | 0 | 0 | 4 |
| r | 2 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| rpm | 2 | 2 | 0 | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| shards | 2 | 2 | 0 | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| swift | 5 | 0 | 0 | 4 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| wordpress | 1 | 1 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |

The NuGet cache case compares the feed recorded for each package when the
cache entry was populated. NuGet restore-graph cases check whether the inputs
declare a package origin. SwiftPM pins do not establish package dependency edges. A zero means no assertion for that field, rather than
a producer failure. Counts include explicit empty edge/origin sets: for example,
Gradle and Conan 2 check that an inventory is not turned into a package graph.
Mix Git revisions are compared as source refs, not distribution versions.
Conan 2 populations inventory locked candidates, not selected installations.

The `swiftpm` reader checks the five `Package.resolved` contracts. For v1
it reads the legacy pin's package name and repository URL. For v2/v3 it uses
the pin's identity and source kind. Remote SCM pins retain the location
spelling and recorded revision. Branch and revision-only pins carry an
unknown release version. A registry pin with an empty location carries only
its coordinate; `originalLocation` describes the prior SCM mapping.
[SwiftPM resolved package storage](https://github.com/swiftlang/swift-package-manager/blob/237cd2fe1946eb6c38391a0974144bd320d668d6/Sources/PackageGraph/ResolvedPackagesStore.swift#L1911-L2255)

## Deliberate gaps

This corpus does not currently establish complete ecosystem coverage, physical
placement counts, physical peer graphs, evaluated platform markers,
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
| Go | Compiled build metadata |
| OS database variants | RPM Berkeley DB and NDB |

Within the newly represented families, Mix path dependencies need manifest/source
analysis because upstream Path SCM does not lock them. Julia weak dependencies,
Manifest 2.1 registry records and Pub SDK records
also remain outside these basic contracts. Coordinate identity in schema v1
cannot distinguish equal name/version pairs that differ only in Julia UUID or
Conan context; this limitation is not claimed as covered by adding cases.


Artifact populations cover names and versions of JAR, WAR, Wheel, Egg, Python sdist,
NuGet, Debian, RPM, npm and RubyGems files. The JAR and WAR containment contracts
score physical membership separately from dependency declarations. The JAR case
includes a group-prefixed library identified by its POM. The
[WAR contrast without the launcher](../cases/war-without-launcher-containment-contract/case.json)
removes just `support/startup.jar`, preserving the provided library, outer
metadata and direct dependency declaration. The common CI report includes all
three JAR/WAR cases. The reader identifies packaged JARs by their archive bytes
and [Maven descriptors](https://maven.apache.org/shared/maven-archiver/#pom-properties-content)
wherever they are stored, and reads direct POM declarations as literal metadata.
Source-only requirements inside
POM, METADATA, nuspec and control files are not additional bundled artifacts.

The common CI report includes three static NuGet archive cases. The reader
checks `.nuspec` identities and literal framework-scoped dependency declarations,
plus nested `.nupkg` containment. Each embedded JAR has its own path and byte
digest, with a Maven identity when its descriptors supply one. The manifest-only
JAR retains a filename and unknown version. The
[single shared JAR contrast](../cases/nuget-archive-single-shared-jar-contract/case.json)
removes one of two entries with identical bytes. Its surviving copy and the
opaque JAR retain their separate records, and the NuGet inventory stays the same.

The static npm tarball reader checks three cases in the common CI report.
Physical package manifests supply coordinates and containment, including
scoped package paths. Manifest declarations and v3 shrinkwrap records supply
archive references. The [outside package contrast](../cases/npm-archive-outside-bundled-contract/case.json)
adds one manifest for the package already named in the shrinkwrap. It adds a
coordinate and containment edge while preserving every archive reference.
The standalone payload case checks the exact runtime pin absent from its
physical inventory and the SHA-256 digest of its compressed bytes.

The static wheel and egg reader checks three cases in the common CI report.
It reads the outer Python metadata and checks whether a vendored
`.dist-info/RECORD` names a Python payload present in the archive. The
[egg payload contrast](../cases/egg-vendored-payload-present-contract/case.json)
adds that one named file, leaving the existing `METADATA`, `RECORD` and
outer `PKG-INFO` byte-identical. The added file makes the vendored package
eligible for inventory and containment. The outer requirement remains an
archive declaration reference.

The [sdist containment case](../cases/sdist-physical-containment-contract/case.json)
has its own static reader in the common CI report. It uses the same
`RECORD` evidence for contained Python payloads and reads the outer `PKG-INFO`.
The adjacent `Cargo.toml` supplies a declaration under the Rust package name
specified by the manifest alias. `Cargo.lock` supplies separate locked references.
The Rust `leaf` reference retains its Cargo ecosystem even though it shares a
name and version with the contained Python `leaf`.

The RPM SQLite contract is an isolated two-package database built from first-party
empty-payload specs and queried independently with RPM. It is not an OS snapshot.
Archive variants, executable contents, signature verification, package hash metrics,
rich RPM requirements and file ownership links remain unscored.


## Interaction design: bounded complete assignments

The 48 `npm-interactions-*` contracts cover every complete assignment of
these five axes (including all 48 pairs, 104 triples and 112 four-factor tuples):

| Axis | Values |
| --- | --- |
| Topology | Two branches with a shared leaf name (`diamond` label), explicit cross-branch cycle, missing target |
| Source | Shared archive host, occurrence-specific archive hosts |
| Layout | One project, two independent nested projects |
| Versions | Equal versions, two versions of the shared dependency |
| Manifest | Matches the recorded lock, deliberately stale declaration |

Each case includes `evidence/conditions.json`; data validation checks that all
48 full assignments remain represented exactly once. Validity is scoped to metadata inventory: stale or
missing-target locks are not asserted to be installable. A stale manifest does
not authorize silently replacing literal locked versions with declared ranges.
Workspace links have a separate contract and are not conflated with nested
independent projects. The `diamond` label describes the shared-name branch
shape: choosing two leaf versions splits its coordinate-level convergence.
This is not a second assertion that the coordinate graph is always a diamond. The `source_records` assertions check each record's input
file, decoded record pointer, coordinate and own declared sources. They do not
collapse equal-coordinate source facts into a single undifferentiated URL union.

For v3 locks, the reader checks exclusions using missing ordinary dependencies
with canonical exact versions in the requesting lock records. Equivalent
locked releases anywhere in the case are excluded from these candidates.
The [locked-target contrast](../cases/npm-missing-exact-target-locked-contract/case.json)
adds a single nested record for the unchanged exact request. That record adds
one coordinate, one dependency edge, and one source record with an explicit
download URL.

This is complete assignment coverage only for these explicitly selected npm
factors, not complete format coverage or statistical accuracy. It does not cover
additional factors such as cross-platform activation, malformed/unsupported input
outcomes, arbitrary file-order permutations, occurrence-level graphs, package
hashes or license normalization. Empty-inventory cases test dependency-free
metadata and metadata-looking prose alongside a recognized empty project;
README-only rejection is not reinterpreted as a successful empty scan.

A separate control keeps the shrinkwrap fixed and adds a conflicting
`package-lock.json` beside it. A package-lock-only control uses the exact
competing bytes. An agreeing pair checks the source filename even when
coordinates are indistinguishable. A manifest-backed pair lets both locks
satisfy the same version range while selecting different versions. Arborist
checks the chosen filename and reads the virtual lock tree. These cases
assert static lock selection and do not execute an install. Each independent
project directory chooses its own lock.


## Python interaction design

The `python-installed` reader checks two installed-metadata contracts. It
reads distribution coordinates from a single supplied `site-packages` tree
and compares unmarked `Requires-Dist` requirements against those records.
It preserves both directions of a cycle and checks exclusions for candidate
versions that match an unsatisfied requirement. A literal README example can
also supply a negative coordinate while inventory comes from `METADATA`.
[Python package metadata](https://packaging.python.org/en/latest/specifications/core-metadata/#requires-dist-multiple-use)

The 18 split-version contracts use new IDs ending in `-qualified-contract`.
Each reference to an ambiguous name includes the exact target source and
version. CI reads all 36 frozen locks offline with `uv tree --universal`
and checks coordinates, root scopes and targets, edges, and the explicit
origin at each lock entry across all branches.

The 36 `uv-interactions-*` contracts cover all complete assignments of these
four factors, including all 37 pairs and 60 triples:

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

A separate pair pins the same release to two explicit indexes under
complementary Windows and non-Windows markers. Swapping the indexes preserves
the single base target and the package's set of registry URLs. Only the
origins assigned to `/package/1` and `/package/2` change in the answers.

The static Python origin reader checks both populations in the
[same-coordinate origin case](../cases/python-declared-installed-origin-boundary-contract/case.json).
The standalone `uv.lock` supplies the declared registry for its literal
package row. The installed `METADATA` supplies the same coordinate, and the
[direct URL record](https://packaging.python.org/en/latest/specifications/direct-url-data-structure/)
supplies an HTTP(S) archive origin through its `url` and `archive_info` fields.
Each origin is compared within its own lifecycle population.

Three Poetry contracts independently check base/extra/group root declarations
and version-pinned package dependencies across two locked versions. The corpus
requires all recorded forks and locators, without selecting a host environment.
`root_dependencies` scores potential target/scope pairs; marker activation and
Boolean equivalence remain unscored. This is neither full Python format coverage
nor coverage of unspecified factors, and the input checks are maintainer-authored,
not independent third-party review.


## Maven declaration interactions

The 72 `maven-interactions-*` rows cover all complete assignments of these five
factors, including all 57 pairs, 134 triples and 156 four-factor tuples:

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
Two further cases use a local parent with a matching relative path and
coordinates. Only the declared child's version changes when it supplies an
explicit override. Another pair imports a BOM from a declared file repository.
The import coordinates match both the repository path and the supplied POM.
Only a matching management entry in the application changes the direct version.
The BOM and unused entries stay outside the package population. A further
pair reverses two local imports that manage the same jar. With no local
override, the first import supplies its version in each order. The Maven
model reader checks the effective direct coordinates and root scopes of
these three pairs, the management precedence pair, and 24 interaction cases
whose POMs have no external parent or BOM import. Nested independent projects
are read separately and their declarations are combined within each case.
Nested imports,
broader inheritance, profiles, reactor modules, transitive mediation and
repository selection remain gaps.


## NuGet restore-graph interactions

The 48 `nuget-interactions-*` contracts cover all complete assignments of these
five factors, including all 48 pairs, 104 triples and 112 four-factor tuples. Target/version multiplicity is one factor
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

In a separate pair of v2 locks the leaf changes from `Transitive` to `Direct`
with a matching request. This adds one net8.0 root while preserving both
coordinates and the incoming package edge.

Project nodes are outside the NuGet distribution population. Potential project
targets include their recorded outgoing package links, without inventing which
projects the outer root references when lock metadata does not say. Input-record
project identities and physical graph placement are not asserted. Feed mappings
only restrict eligible endpoints: no per-package acquisition records are supplied.
Therefore the origin assertions are negative, not positive feed provenance.
The optional `nuget-central` reader checks coordinates and framework-scoped
roots in four single-framework cases. Its XML projection uses the closest
supplied `Directory.Packages.props` and `Directory.Build.props` within the
fixture. It handles literal properties, per-project version overrides,
central opt-out and global package references. Unused central version entries
do not supply roots. NuGet.Versioning identifies exact version requirements
and leaves the release unknown for a range. See the input conventions in
[Central Package Management](https://learn.microsoft.com/en-us/nuget/consume-packages/central-package-management)
and [version ranges](https://learn.microsoft.com/en-us/nuget/concepts/package-versioning#version-ranges).

The reader also checks the four conditional fixtures. It takes the framework
list from the project and selects central versions for each entry. The
supported `PackageVersion` conditions compare literal properties for
equality and combine comparisons through `And`, `Or`, and parentheses.
Changing the fixture's flag switches the net9.0 pin while net8.0 and net10.0
keep their versions. The root scopes retain these assignments across equal
coordinate sets. The reader uses an offline XML projection of these cases.
[Conditional central versions](https://learn.microsoft.com/en-us/nuget/consume-packages/central-package-management#using-different-versions-for-different-target-frameworks) · [MSBuild conditions](https://learn.microsoft.com/en-us/visualstudio/msbuild/msbuild-conditions)


## Finite-model coverage and statistical limits

[interaction-models.json](../interaction-models.json) is declarative data, not a
fixture generator or scanner runner. `tools/validate_interactions.py` checks its
Cartesian assignments against catalogued condition records. Existing data tests
also decode the JSON/TOML/XML/YAML and compare factor claims, identities, origin
records and asserted graph/root sets. Removing or duplicating one assignment
fails validation. All original 32 interaction rows remain unchanged.

| Model | Original rows | Added rows | Full assignments | 3-way tuples |
| --- | ---: | ---: | ---: | ---: |
| npm | 6 | 42 | 48 | 104/104 |
| uv | 9 | 27 | 36 | 60/60 |
| Maven | 9 | 63 | 72 | 134/134 |
| NuGet | 8 | 40 | 48 | 104/104 |
| Go | 0 | 72 | 72 | 134/134 |
| Cargo | 0 | 48 | 48 | 104/104 |
| pnpm | 0 | 48 | 48 | 104/104 |
| Yarn Berry | 0 | 36 | 36 | 60/60 |
| Yarn Classic | 0 | 24 | 24 | 44/44 |
| Gradle | 0 | 12 | 12 | 12/12 |
| Poetry | 0 | 12 | 12 | 12/12 |
| Bun | 0 | 18 | 18 | 18/18 |
| Deno | 0 | 16 | 16 | 16/16 |
| Composer | 0 | 12 | 12 | 12/12 |
| Bundler | 0 | 12 | 12 | 12/12 |
| Total | 32 | 482 | 514 | 930/930 |

These counts are exhaustive for the fixed axes and values above. No claim of
integer-programming optimality is needed: the added rows are exactly the missing
full assignments. Different assignments may have equal coordinate expectations;
their inputs, graph, scope, source or declaration conditions can still differ.

This finite suite is not an independent random sample of projects, formats or
unknown interactions. Reusing its results does not justify a real-world accuracy
confidence interval. A future generated statistical evaluation needs a defined
input population, distribution, sampling unit, validated oracle and prospective
holdout policy. A quota such as 1,000 cases alone supplies none of these. No
statistical evaluation corpus or independent third-party oracle review is claimed
by this increment. The deliberate gaps and unrepresented input families above
remain open.


## Go declaration interactions

The 72 `go-interactions-*` cases exhaust these five axes:

| Axis | Values |
| --- | --- |
| Replacement | None, another module/version, local directory |
| Layout | Single module, two nested independent modules, two go.work members |
| Requirement | Direct, indirect |
| Checksum history | Absent, extra checksum-only module |
| Exclusion | Absent, an unused version exclusion |

Coordinates describe `go.mod` requirements, not a selected MVS build list or
replacement distribution identity. `go_replacements` checks explicit module
path/version or local-path replacement declarations separately. Local and
module replacements are not registry URLs. An unused exclusion and a checksum
record must not introduce dependencies. No package-to-package edges can be
proven from these manifests; root assertions cover only direct require records.
Workspace members are inventoried independently, without interpreting an
effective go.work replacement graph. External resolutions are not run.

The [checksum history contrast](../cases/go-sum-required-module-contract/case.json)
keeps `go.sum` byte-identical to the single-module control and adds one direct
`require`. The previous checksum-only module enters the declaration inventory
while the older excluded core version stays outside it. The Go reader checks
exclusion claims against literal evidence in cases with both an `exclude`
directive and checksum history, including versioned replacement destinations
absent from any member's requirements.

Three focused vendor contracts add `vendor/modules.txt`, corresponding tiny
first-party Go package stubs and adjacent go.mod/go.sum metadata, for no/module/
local replacement. Listed source-package records are the vendor inventory;
trailing replacement-only headers do not add modules. The locked declaration
coordinate and its replacement annotation remain distinct. No package import
graph, compiled identity or proof of a buildable source tree is asserted.

The Go reader runs `go list -mod=vendor -m` to check that the Go tool agrees
with the supplied requirements and replacement records. It also matches
listed packages under the original module headers to the directories that
contain Go source files in the fixture. Both checks run offline.
[Go module vendoring](https://go.dev/ref/mod#vendoring)

## Cargo declaration interactions

The 48 `cargo-interactions-*` cases exhaust these five axes:

| Axis | Values |
| --- | --- |
| Primary source | Explicit alternate registry, immutable Git revision |
| Leaf versions | One version, two versions selected by different package records |
| Layout | One package, explicit members of a virtual workspace |
| Dependency key | Canonical name, renamed key with an explicit package name |
| Potential activation | Ordinary dependency, optional feature dependency, cfg(windows) target dependency |

Each project declares both the primary package and a sidecar. Their recorded
leaf dependencies differ when two versions are present. Cargo.lock candidate
coordinates, package edges, per-record sources and potential project conditions
are all asserted. Source-less lock records matching literal member manifests
are projects outside the registry-distribution population. The manifest key is
not a substitute for the canonical package identity. No current target/feature
selection or feature propagation is evaluated.

The two source-qualified record cases exchange the targets selected by two
parents. The distinct coordinates, package edges and source records stay
constant. Only the record-level edges distinguish the two locks.

A separate pair keeps the virtual workspace and lock fixed while one member
switches from a direct version pin to `workspace = true`. Both declarations
give the same normal root. The [other inherited pin contrast](../cases/cargo-workspace-unused-inherited-contract/case.json)
keeps the workspace manifest unchanged and switches the member's inherited
dependency to the other workspace pin. The lock inventory and normal root
follow that dependency, and core becomes the excluded coordinate. In all
three cases, the Cargo reader checks exclusions against exact default-registry pins in
[`[workspace.dependencies]`](https://doc.rust-lang.org/cargo/reference/workspaces.html#the-dependencies-table)
that are unused by member manifests and absent from the lock.

In a patch pair, changing the exact requirement moves one Git revision from
`patch.unused` to the lock's
`package` array in place of the registry release. The lock determines the
selected source. General patch resolution, inherited package metadata, glob
membership, selected features and occurrence-level member graphs remain gaps.

The Go/Cargo expansion brought the six models to 324 full assignments and 640
three-factor tuples. Those Go/Cargo models added 120 assignments; vendor contributes three
focused cases outside the factorial model. These authored additions are not
independent random project samples or a statistical accuracy guarantee.


## pnpm and Yarn declaration interactions

The 48 pnpm v9 rows exhaust project layout (single/workspace), peer context
(single/split), declaration group (prod/dev/optional), dependency key
(canonical/renamed), and overrides (absent/applied). Two focused v6 rows cover
the older package-record layout. Snapshot links preserve distinct peer contexts
when coordinates coincide. Overrides are already reflected in locked versions;
unused override rules do not introduce packages. No resolver is executed.

A v9 control test reuses four of the existing rows with fixed layout, group
and override settings. It checks all four alias/peer combinations and rejects
an alias used as the canonical name, a collapsed snapshot, a reference to the
wrong same-coordinate snapshot, and a missing record edge. The v9 bridge pair
continues to test swapping the selected snapshot with the same coordinate set.

The pnpm reader checks override exclusions when both the workspace and the
v9 lock contain the matching exact pin. A separate case preserves the
override and adds a direct importer dependency, package entry and snapshot
for the formerly unused target.

The 36 Yarn Berry rows exhaust npm/URL/relative-patch descriptors, single/member
layouts, one/two leaf versions, and prod/dev/optional declarations. A relative
patch descriptor is bound to its parent's locator. A sidecar makes the unpatched
npm record independently reachable; URL/patch and npm records may have equal
coordinates but different sources. Berry virtual packages are derived in memory
by Yarn and are not serialized as invented lock entries. The 24 Classic rows
exhaust single/combined selectors, single/member layouts, one/two versions and
prod/dev/optional groups. Classic is a separate grammar, not parsed as YAML.

`source_records` selects decoded YAML mapping entries. `record_dependencies`
checks their exact directed links for pnpm and Berry; it does not establish
physical installation, effective peer resolution or occurrence-level graphs.
Root scopes describe potential manifest/importer groups, not an active install.
Yarn registry defaults do not supply explicit source URLs. Patch hashes/bytes
are fictional metadata; content authenticity is not evaluated.

Data tests independently decode these 110 inputs, compare group/selector/source
and graph expectations, and reject swapped peer endpoints that coordinate
unions would conceal. These additions leave all prior 429 cases unchanged.

A separate pnpm v9 pair swaps the default and named catalog pins for a single
package name. The root and tools member retain their production and development
declarations. Both versions remain locked, but their root scopes switch.
The lock records no explicit download URLs.


## Gradle configuration memberships

The Gradle model enumerates all 12 assignments of lock context (project,
buildscript, both), layout (single, nested independent projects) and versions
(shared, configuration-specific). The `configuration_memberships` metric checks
the literal configuration names for each coordinate in each input file.
Equal coordinates in project/buildscript/nested inputs must not be collapsed
into a project-wide configuration union. Comment-only module lookalikes and the
`empty=` sentinel do not introduce packages. A separate pair changes record
order, configuration order, blank lines and LF/CRLF while retaining identical
expectations and a prerelease version. A valid empty lock tests false positives.

Four cases cover legacy locks and migration. A unified record, including
an explicit empty configuration, supersedes the corresponding legacy lock
in the same project and build context. Unmigrated configurations retain their
own files as evidence. The [annotation processor contrast](../cases/gradle-annotation-processor-legacy-contract/case.json)
removes only `annotationProcessor` from the unified empty list. The unchanged
legacy file now supplies the retired pin to that configuration. The separate
legacy compile classpath pin is still superseded by the unified compile record.

The static reader checks 20 cases in CI, including 17 with configuration
memberships and two with explicit empty inventories. See the
[Gradle migration guide](https://docs.gradle.org/current/userguide/dependency_locking.html#migrating_your_legacy_lockfile)
and the [Gradle 8.14.7 fallback implementation](https://github.com/gradle/gradle/blob/v8.14.7/platforms/software/dependency-management/src/main/java/org/gradle/internal/locking/DefaultDependencyLockingProvider.java#L147-L154).
Build execution, dependency graphs, acquisition URLs, settings scripts, custom
locations, configuration activation, hashes and licenses are outside this
reader's scope.

## Poetry manifest scopes

The Poetry model enumerates all 12 assignments of root scope (base, optional
extra, dependency group), manifest syntax (PEP 621/735, classic Poetry tables)
and core source (registry, Git). It checks package edges, named potential root
scopes and record-local sources. In particular, a classic optional dependency
referenced by `tool.poetry.extras` retains the extra name; a PEP 735 group is not
silently lost when `poetry.lock` is the selected inventory.

The lock content-hash is deliberately a placeholder: this does not validate
manifest freshness, solve dependencies, activate extras/markers, or verify an
installation. Legacy lock categories and fork selection are outside the bounded
model. Existing dedicated fork contracts remain unchanged.

A separate pair keeps `poetry.lock` identical. The leaf always belongs to
`check` through a dependency of the lint tool. Adding `test` to the Poetry
`include-groups` list also makes the leaf a direct root of `check`.

A second pair keeps the manifest and requested Git branches fixed. The
`stable` branch applies below Python 3.12 and `next` applies from 3.12
onward. Both lock entries have the same name, version and repository URL.
Exchanging the two `resolved_reference` values changes only the revision
at each source record. The package-level set of origins stays the same.


## Bun and Deno declaration interactions

Bun covers all 18 assignments of text lock generation (0/1/2), dependency key
(canonical/alias) and project scope (prod/dev/optional). Registry-silent pins do
not establish explicit distribution URLs. Additional cases preserve nested
version selection, Git/URL locators whose distribution version is unknown, and
a valid empty inventory. Git records include the format's resolved tag field;
that tag is not a distribution release version. Workspace selection, platform
activation, peer contexts, overrides and binary bun.lockb files remain gaps.

The default `bun-v2` reader checks nine existing text locks offline. Six
cases exercise exact registry pins in flat slots with canonical and aliased
names and production, development and optional scopes. It reads root
declarations from `workspaces['']` and checks them against `package.json`
where the manifest is present. Two other cases retain explicit Git or archive
URL origins and an unknown release version. The Git origin includes the
recorded commit ID. One case requires an explicit empty `packages` table.
The reader covers the single-root layouts exercised here.
[Bun lockfile writer](https://github.com/oven-sh/bun/blob/8b442ad85c8ca2ef6c6e60a50bd382849cd62d54/src/install/lockfile/bun.lock.rs#L3524-L3688)

Deno covers all 16 assignments of lock version (2/3/4/5), evidence (standalone
lock/literal runtime import) and package graph (chain/cycle). All modeled records
belong to the package closure, so this is not a stale-record filtering benchmark.
Standalone specifiers do not create application roots; actual source imports
supply the potential runtime root. Dedicated v4/v5 JSR cases score package edges,
and a valid empty v5 lock scores npm and JSR negative populations.
JSR dependency requests are registered in the specifier table as well as the
package inventory; tests reject a missing request definition. The pinned
first-party parser requires that reference independently of package presence.
Remote module resolution, mixed protocol edges, workspaces, peer activation and stale-record
selection remain outside this model.

The shared static Deno reader runs separately as `deno-v2`, `deno-v3`,
`deno-v4` and `deno-v5` and checks 22 cases in the common CI report.
The v2 and v3 invocations each check four existing npm cases. Their dependency
maps supply exact selected records in the values. The two source-backed cases
per legacy version use bare specifier mappings for v2 and protocol-qualified
mappings for v3 to establish direct targets and runtime scope.
[Deno lockfile conversion](https://github.com/denoland/deno_lockfile/blob/43ed4953fe91d630088134c7609bf3a0b5f48253/src/transforms.rs#L1686-L1727)

The v4 invocation checks eight cases. The v5 invocation checks seven
populations across six cases, including five nonempty cases and
one lock with explicit empty npm and JSR tables. Both invocations read selected
npm and JSR coordinates and follow exact npm dependency entries and requests
in the JSR specifier table. Two cases per version supply literal source imports
that establish direct targets and their runtime scope. Lock-only cases supply
the selected records and their links. Per-package registry URLs are absent
from these fixtures. The reader projects the recorded graph and literal source
imports from the supplied files offline.

## Composer and Bundler declaration interactions

Composer covers all 12 assignments of project scope (prod/dev), source
(distribution/Git/path) and package graph (chain/diamond). PHP/extensions are
platform requirements, not additional package records. Path metadata does not
establish an explicit registry URL. A conflicting literal pin must not become a
selected edge; the same boundary is represented in installed metadata. A
separate installed capability case distinguishes a provider's own release from
the version of its virtual capability, without inventing a physical virtual
package. Two locks vary only the required version of that capability. The
edge moves between the unique matching `provide` and `replace` records while
the physical inventory stays fixed. A second pair uses `replace: self.version`.
Only the request matching the fork's own release selects the fork. A different
version selects the separate provider. The [concrete API contrast](../cases/composer-concrete-api-contract/case.json)
substitutes the provider's lock record with the API release it offered. The
exact request now selects that release, and the fork's replacement version
remains excluded. The reader checks exclusions supported by three-component release pins in
[`provide`](https://getcomposer.org/doc/04-schema.md#provide) and
[`replace`](https://getcomposer.org/doc/04-schema.md#replace) versions, including
`self.version`, that are absent as concrete lock records. Version ranges are
outside this exclusion check. Ambiguous alternatives, general solver semantics,
branch aliases and platform activation remain gaps.

The Composer reader also checks the
[runtime](../cases/composer-installed-runtime-contract/case.json),
[conflicting pin](../cases/composer-installed-conflicting-pin-contract/case.json)
and [virtual capability](../cases/composer-installed-virtual-capability-contract/case.json)
cases using `installed.json`. Composer's package loader supplies the installed
coordinates, and its dependency pool matches literal requirements against
candidates in that inventory. ZIP locators from these installed records are
compared as `recorded_origins`. The lock cases compare source locators as
`declared_origins`.

Bundler covers all 12 assignments of core source (registry/Git/path), leaf
platform (ruby/native), and dependency target (present/missing). Native artifact
platform suffixes are separate from the release version. The lock's direct
dependencies are declared roots; Gemfile groups cannot be inferred from them.
The direct version pair keeps both locked records and switches the exact
version in `DEPENDENCIES`. The package inventory and edges stay fixed while
the declared root target moves to the matching version.
Separate cases distinguish valid empty lock state and a contradictory numeric
pin. Two more contracts check spec-line links across native variants and
generic Ruby fallback, with one registry per GEM section. Host activation,
multiple remotes in one section, and full RubyGems prerelease semantics
remain gaps.

These models use independent fictional metadata, not real projects or producer
outputs. Their minimized input shapes and labels are checked by data-only tests.
Passing them does not prove installability, full specification conformance or
accuracy on an independently sampled software population.

## Repository runtime declarations

The 28 cases below opt into a closed set of runtime declarations. They cover
36 runtime or SDK names and six meanings of a version. Nine existing cases
also retain their original package assertions. The pnpm protocol case checks
both interpreter releases and an ordinary registry package named `node`.

| Fixture | Runtime declarations | Names |
| --- | ---: | --- |
| [bundler-empty-lock-contract](../cases/bundler-empty-lock-contract/expected.json) | 0 | Empty set |
| [go-pseudo-version-contract](../cases/go-pseudo-version-contract/expected.json) | 2 | go |
| [julia-v2-uuid-dependencies-contract](../cases/julia-v2-uuid-dependencies-contract/expected.json) | 1 | julia |
| [npm-empty-lock-contract](../cases/npm-empty-lock-contract/expected.json) | 0 | Empty set |
| [pipenv-default-develop-contract](../cases/pipenv-default-develop-contract/expected.json) | 1 | python |
| [poetry-marker-forks-contract](../cases/poetry-marker-forks-contract/expected.json) | 1 | python |
| [pub-hosted-git-path-contract](../cases/pub-hosted-git-path-contract/expected.json) | 1 | dart |
| [renv-source-records-contract](../cases/renv-source-records-contract/expected.json) | 1 | r |
| [runtime-ci-and-development-contract](../cases/runtime-ci-and-development-contract/expected.json) | 5 | go, node, python |
| [runtime-ci-language-actions-contract](../cases/runtime-ci-language-actions-contract/expected.json) | 19 | bun, dart, deno, dotnet-sdk, elixir, erlang, flutter, gleam, go, haskell, java, julia, php, python, r, ruby, rust, swift |
| [runtime-composer-platform-contract](../cases/runtime-composer-platform-contract/expected.json) | 6 | php |
| [runtime-dotnet-frameworks-contract](../cases/runtime-dotnet-frameworks-contract/expected.json) | 4 | dotnet, dotnet-sdk |
| [runtime-environment-managers-contract](../cases/runtime-environment-managers-contract/expected.json) | 5 | go, java, node, python |
| [runtime-javascript-manifests-contract](../cases/runtime-javascript-manifests-contract/expected.json) | 5 | node |
| [runtime-jvm-toolchains-contract](../cases/runtime-jvm-toolchains-contract/expected.json) | 3 | java |
| [runtime-mise-asdf-contract](../cases/runtime-mise-asdf-contract/expected.json) | 7 | bun, deno, node, python |
| [runtime-mobile-sdks-contract](../cases/runtime-mobile-sdks-contract/expected.json) | 6 | dart, flutter, swift-tools |
| [runtime-other-language-manifests-contract](../cases/runtime-other-language-manifests-contract/expected.json) | 7 | crystal, elm, gleam, haskell, julia, meteor, unity |
| [runtime-pnpm-runtime-protocol-contract](../cases/runtime-pnpm-runtime-protocol-contract/expected.json) | 6 | bun, deno, node |
| [runtime-python-lock-targets-contract](../cases/runtime-python-lock-targets-contract/expected.json) | 2 | python |
| [runtime-python-manifests-contract](../cases/runtime-python-manifests-contract/expected.json) | 5 | python |
| [runtime-ruby-and-engine-contract](../cases/runtime-ruby-and-engine-contract/expected.json) | 5 | jruby, ruby |
| [runtime-rust-go-workspace-contract](../cases/runtime-rust-go-workspace-contract/expected.json) | 5 | go, rust |
| [runtime-unresolved-selectors-contract](../cases/runtime-unresolved-selectors-contract/expected.json) | 0 | Empty set |
| [runtime-version-files-1-contract](../cases/runtime-version-files-1-contract/expected.json) | 12 | bun, deno, go, java, node, php, python, ruby |
| [runtime-version-files-2-contract](../cases/runtime-version-files-2-contract/expected.json) | 12 | crystal, elixir, erlang, julia, kotlin, lua, perl, r, scala, swift |
| [runtime-version-files-3-contract](../cases/runtime-version-files-3-contract/expected.json) | 8 | gleam, haskell, nim, ocaml, opentofu, terraform, xcode, zig |
| [uv-environment-forks-contract](../cases/uv-environment-forks-contract/expected.json) | 1 | python |

These fixtures cover static repository metadata. Dynamic build evaluation, installed runtimes in images, all possible environment combinations, and exporter fidelity require separate evidence.

## Installed runtime observations

Ten Linux/arm64 images include independently observed executable versions.
Each command ran against the manifest pinned by the case. These observations have
their own timestamps and do not expand the 28 project declaration cases.

| Image | Version query | Observation |
| --- | --- | --- |
| [Node](../cases/node-24-arm64/expected.json) | `process.versions.node` | 24.22.3 |
| [Python](../cases/python-3.13-arm64/expected.json) | `platform.python_version()` | 3.13.18 |
| [Ruby](../cases/ruby-3.3-arm64/expected.json) | `RUBY_VERSION` | 3.3.14 |
| [Deno](../cases/deno-2.2.2-arm64/expected.json) | `Deno.version.deno` | 2.2.2 |
| [Go](../cases/go-1.26.11-arm64/expected.json) | `go env GOVERSION` | 1.26.11 |
| [Rust](../cases/rustc-1.91.1-arm64/expected.json) | `rustc --version` | 1.91.1 |
| [Wolfi Python](../cases/wolfi-python-arm64/expected.json) | `platform.python_version()` | 3.15.3 |
| [Distroless Node](../cases/distroless-node22-arm64/expected.json) | `process.versions.node` | 22.22.0 |
| [Temurin JRE](../cases/temurin-jre-arm64/expected.json) | `java --version` | 21.0.13+9-LTS |
| [Maven JDK](../cases/maven-jdk17-arm64/expected.json) | `java --version` | 17.0.20.1+1 |

### Deployment and image installation coverage

Four images additionally supply six tool inventory groups for Java compilers,
.NET frameworks and SDKs. Empty listings are retained.

| Target | Scored observation |
| --- | --- |
| [Wolfi Python](../cases/wolfi-python-arm64) | Installed APK database under `/usr/lib` and executable interpreter version |
| [Distroless Node](../cases/distroless-node22-arm64) | Node in a nonstandard installation root |
| [Chiseled ASP.NET](../cases/dotnet8-chiseled-arm64) and [Alpine .NET SDK](../cases/dotnet8-sdk-amd64) | Exact framework and SDK lists, including a runtime installation with no SDK |
| [Temurin JRE](../cases/temurin-jre-arm64) and [Maven JDK](../cases/maven-jdk17-arm64) | Java runtime build, compiler version on PATH or its observed absence |
| [Helm chart manifest](../cases/helm-chart-manifest-contract) and [chart lock](../cases/helm-chart-lock-contract) | Unknown version under a range, declared repository and independently locked version |
| [Rendered Kubernetes List](../cases/kubernetes-rendered-list-contract) | A Pod and CronJob share a pinned image, including an init container and an image-like ConfigMap value outside the inventory |

These cases exercise specific installation layouts and deployment declarations.
Live clusters, admission-time mutations, managed cloud inventories and other CPU
architectures are outside these observations.

## Observed container images

The catalog pins each image by its platform-specific manifest digest. Use the
digest and platform in its case file when preparing inputs. Image layers
remain at their upstream registries.

| Image | Platform | Known observations |
| --- | --- | --- |
| [Alpine 3.23](../cases/alpine-3.23-arm64/case.json) | linux/arm64 | APK installed records |
| [Debian Bookworm slim](../cases/debian-bookworm-arm64/case.json) | linux/arm64 | dpkg installed records |
| [Python 3.13 slim](../cases/python-3.13-arm64/case.json) | linux/arm64 | dpkg, Python distributions, and executable version |
| [Ruby 3.3 slim](../cases/ruby-3.3-arm64/case.json) | linux/arm64 | dpkg, installed and default RubyGems, and executable version |
| [Node 24 Alpine](../cases/node-24-arm64/case.json) | linux/arm64 | APK, npm's global installation tree, and Node version |
| [Composer 2.8](../cases/composer-2.8-arm64/case.json) | linux/arm64 | APK and Composer PHAR runtime packages |
| [pggb 0.7.4](../cases/pggb-0.7.4-amd64/case.json) | linux/amd64 | dpkg, system and virtual environment Python, and R libraries |
| [Deno 2.2.2](../cases/deno-2.2.2-arm64/case.json) | linux/arm64 | Deno executable version |
| [Go 1.26.11 Alpine](../cases/go-1.26.11-arm64/case.json) | linux/arm64 | Go command version |
| [Rust 1.91.1 Alpine](../cases/rustc-1.91.1-arm64/case.json) | linux/arm64 | rustc executable version |
| [Wolfi Python](../cases/wolfi-python-arm64/case.json) | linux/arm64 | Merged-/usr APK records and Python interpreter version |
| [Distroless Node](../cases/distroless-node22-arm64/case.json) | linux/arm64 | Node executable version |
| [Chiseled ASP.NET](../cases/dotnet8-chiseled-arm64/case.json) | linux/arm64 | Shared frameworks and an empty SDK list |
| [Alpine .NET SDK](../cases/dotnet8-sdk-amd64/case.json) | linux/amd64 | Shared frameworks and installed SDK |
| [Temurin JRE](../cases/temurin-jre-arm64/case.json) | linux/arm64 | Java runtime build and absent compiler on PATH |
| [Maven JDK](../cases/maven-jdk17-arm64/case.json) | linux/arm64 | Java runtime build and installed compiler |
