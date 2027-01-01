# SBOM benchmark corpus

Versioned inputs, scoped expectations, and evidence for testing SBOM producers.
Consumers own scanner invocation, output adapters, scoring, and CI integration.
This repository contains **no scanner runners, generated SBOMs, or tool rankings**.

The corpus contains sixteen immutable public container images with observed
package inventories or executable versions, plus 783 independently authored, minimized metadata
contracts. There are 799 cases in total. Package inventories cover 61 input families (distinct labels in the [coverage table](docs/coverage.md), counting mixed inputs separately by family).
The [repository runtime contracts](docs/coverage.md#repository-runtime-declarations) score 130 static declarations across 36 runtime and SDK names, including their source locations and scopes.
The contracts are regression examples; they are not additional real-world projects.
No real-project source trees or copied project lockfiles are included. The
contracts isolate individual formats and conditions; their count is not an
empirical project sample size or a claim of comprehensive ecosystem coverage.

## What is in a case?

- An immutable input: an OCI manifest digest and explicit platform, or hashed fixture files.
- Expected package coordinates within named populations, with explicit lifecycle and scope.
- Original package-manager or runtime observations, their commands, and SHA-256 digests.
- The fields and metrics that can be evaluated, plus explicit limits on those claims.

Start with [catalog.json](catalog.json). Each entry points to a hashed `case.json`,
which references `expected.json` and its supporting evidence. Machine-readable
contracts are in [schema/](schema/); their semantics are in
[docs/data-contract.md](docs/data-contract.md).

## Observed image inputs

| Case | Platform | Known populations |
| --- | --- | --- |
| Alpine 3.23 | linux/arm64 | APK installed records |
| Debian Bookworm slim | linux/arm64 | dpkg installed records |
| Python 3.13 slim | linux/arm64 | dpkg and Python distributions |
| Ruby 3.3 slim | linux/arm64 | dpkg and installed/default RubyGems |
| Node 24 Alpine | linux/arm64 | APK and npm's global installation tree |
| Composer 2.8 | linux/arm64 | APK and Composer PHAR runtime packages |
| Published pggb 0.7.4 image | linux/amd64 | dpkg, system/venv Python, and R libraries |
| Deno 2.2.2 | linux/arm64 | Deno executable version |
| Go 1.26.11 Alpine | linux/arm64 | Go command version |
| Rust 1.91.1 Alpine | linux/arm64 | rustc executable version |
| [Wolfi Python](cases/wolfi-python-arm64) | linux/arm64 | Merged-/usr APK records and Python interpreter |
| [Distroless Node](cases/distroless-node22-arm64) | linux/arm64 | Node executable |
| [Chiseled ASP.NET](cases/dotnet8-chiseled-arm64) | linux/arm64 | Shared frameworks and empty SDK list |
| [Alpine .NET SDK](cases/dotnet8-sdk-amd64) | linux/amd64 | Shared frameworks and installed SDK |
| [Temurin JRE](cases/temurin-jre-arm64) | linux/arm64 | Java runtime build and absent compiler on PATH |
| [Maven JDK](cases/maven-jdk17-arm64) | linux/arm64 | Java runtime build and installed compiler |

Image names describe the observed tags. **Use the digest and platform in the case,
not these mutable tags.** Images remain at their upstream registries; image layers
and third-party application source code are not vendored here.

## Minimized metadata contracts

The [coverage inventory](docs/coverage.md) lists every authored case and its
assertions. Inputs cover npm, pnpm, Yarn Classic/Berry, Bun text locks, Deno
npm/JSR, uv, Poetry, Pipenv, PDM, PEP 621/735 declarations, requirements entrypoints and includes, Go modules and vendor metadata, Cargo, Composer,
Bundler, gemspec, NuGet, SwiftPM, Maven, APK, dpkg, renv, Conda, and Python
installed metadata; Conan 1/2, Gradle locks, Dart Pub, Julia Manifest v1/v2,
Elixir Mix/Rebar Hex/Git, CocoaPods, Cabal/Stack, RPM SQLite records, and
Helm chart manifests and locks, and JAR/WAR, Wheel, NuGet, Debian and RPM artifact metadata. A rendered Kubernetes List separately evaluates workload-to-image relationships. Cases include multiple versions, environment forks, alias
identity, dev/optional records, rootfs/prefix layouts, configuration-only OS
records, an explicitly unknown root version, and explicit registry/archive/Git origins.
Origin assertions also cover npm tarball/Git records, alternate Cargo indexes,
SwiftPM v1/v2/v3 pins, and NuGet records whose configured feeds do not establish
per-package sources. Missing locators remain unknown rather than becoming
explicit source claims. SwiftPM pin lists do not supply dependency edges.

Fifteen bounded interaction models now enumerate every complete assignment:
48 npm, 36 uv, 72 Maven, 48 NuGet, 72 Go, 48 Cargo, 48 pnpm,
36 Yarn Berry, 24 Yarn Classic, 12 Gradle, 12 Poetry, 18 Bun, 16 Deno, 12 Composer and 12 Bundler cases. Their axes are recorded in
[interaction-models.json](interaction-models.json). Data validation rejects a
missing or duplicate assignment, and checks factor labels against actual inputs
and expectations. This exhausts the selected models, not each format's entire
specification. Additional contracts cover Workspace links, equal-coordinate
source records, mixed ecosystems, pinned root scopes and empty inventories.
Go contracts separate requirement identities from local/module replacements,
checksum-only history and unused exclusions. The Go MVS pair uses a captured
module build list and exact versioned requirements to check which parent requires
the selected version. Cargo contracts check explicit
Workspace members, renamed dependencies and potential optional/target scopes.
See the coverage inventory for exact boundaries.

These are small first-party fixtures with fictional package names and reserved
locators. Source expressions are metadata samples and must not be evaluated.

## Use from a producer repository

Pin this repository to a **commit**, not its moving default branch. In your own
repository or CI:

1. Fetch that commit and verify the catalog, case, input, and evidence hashes.
2. Select cases and populations your integration intends to evaluate.
3. Materialize the exact input using the recorded digest/platform or fixture files.
4. Run your producer with your documented scope and configuration.
5. Adapt its output to this data contract and apply only supported metrics.
6. Retain the corpus commit, case ID, producer version/configuration, and results
   in your repository's own logs or artifacts.

A consumer must distinguish preparation failure, unsupported capability, missing
output, incomplete identity, and a coordinate mismatch. None is silently a pass.
These are integration responsibilities: this repository does not implement them.

## What does a passing result establish?

The observed-image populations support **coordinate recall within each recorded
installed population**. Extra output outside that population is unscored. They do
not support image-wide precision or false-positive rates, and they do not prove
complete dependency graphs, registry origin, licensing, or artifact authenticity.

The authored contracts declare narrower closed populations. Only these cases
currently permit coordinate precision and the explicitly listed edge, URL, or
negative-assertion checks. A declared URL does not attest a completed download.

Keep observed images, authored contracts, ecosystems, architectures, and lifecycle
stages separate in reports. A single total score would obscure these boundaries.

## Contribute and maintain

See [CONTRIBUTING.md](CONTRIBUTING.md) for evidence requirements and case versioning.
To check the data locally with Python 3.11 or newer, install the data-validation
dependencies in an isolated environment:

```sh
python3 -m venv .venv
. .venv/bin/activate
python3 -m pip install -r requirements-dev.txt
python3 tools/validate.py
python3 tools/validate_interactions.py
python3 -m unittest discover -s tests -v
```

The checks include JSON Schema, JSON/TOML/YAML/XML fixture syntax, file integrity,
and reference consistency. The validator compares each image package inventory
with its recorded output and checks runtime declaration values at their recorded
locations. These commands validate repository data only. They do
not download images, invoke SBOM producers, execute fixture code, or score a
producer. With `--rattler`, Rattler reads the selected Pixi and conda-lock
environments and checks package coordinates, URLs and Conda edges. For the
two locked PyPI populations, the reader also compares the empty dependency
graph using both the raw declarations and Rattler's decoded requirements.
It checks the installed Conda prefix case using `PackageRecord` for identities,
`MatchSpec` for dependency targets within the prefix and the literal record
URLs for recorded origins.

CI also uses Go, Ruby with Bundler, Node 22.19.0 (npm 10.9.3 with Arborist,
including shrinkwrap support), Rust, the .NET 10.0.1xx SDK, PHP with Composer 2,
a JDK with Maven 3, the Debian `dpkg` tools and the system RPM bindings
(`python3-rpm` on Ubuntu). To repeat the full cross-check,
activate the virtual environment, set `MAVEN_HOME` to the Maven installation
shown by `mvn -v` and run

```sh
npm ci --prefix tools/pnpm-reader --ignore-scripts --no-audit --no-fund
npm ci --prefix tools/yarn-reader --ignore-scripts --no-audit --no-fund
cargo build --locked --manifest-path tools/cargo-reader/Cargo.toml
(cd tools/nuget-reader && dotnet build)
details="$(mktemp)"
python3 tools/verify_native.py --details --rattler --debian --pnpm --yarn-berry --yarn-classic \
  --rpm-python /usr/bin/python3 \
  --cargo-reader tools/cargo-reader/target/debug/read-corpus-locks \
  --nuget-reader tools/nuget-reader/bin/Debug/net10.0/NuGetReader.dll \
  --composer-phar "$(command -v composer)" \
  --maven-home "$MAVEN_HOME" > "$details" &&
  python3 tools/reader_coverage.py "$details"
```

The Cargo and NuGet helpers require separate builds. Cargo uses its own lockfile and
NuGet uses the SDK's bundled assemblies. Pass a trusted Composer PHAR directly
if `composer` is a wrapper script. Omit any reader flag to skip that reader.
The `--debian` flag uses `dpkg-query`, `dpkg` and `dpkg-deb` to check three
installed status fixtures and one empty-payload `.deb` offline.
The `--rpm-python` flag selects a Python with native RPM bindings. It checks one
binary archive and a temporary copy of one SQLite RPM database. It reads
coordinates from the headers, retains nonzero epochs and matches
versioned capabilities with RPM's dependency comparison. A requirement with
its provider outside the archive population adds no edge. The filename hint
is checked as an exclusion, and the reader checks the absence of explicit
distribution or VCS locators in these headers.
See the [RPM header tags](https://rpm.org/docs/4.20.x/manual/tags.html)
and [RPM database backends](https://rpm.org/user_doc/db_recovery.html).
Build from `tools/nuget-reader` so its `global.json` selects the tested SDK
feature band. In local checks the reader bundled with 10.0.300 rejected the
[reordered assets case](cases/nuget-assets-reordered-contract/case.json)
when `version` appeared last. The reader in 10.0.107 read both orders.

Fifty reader entries run by default.

- The Hex readers compare one Mix lock and two Rebar locks as literal data.
  They use the recorded package name for aliased packages and keep Git refs
  and subdirectories separate from release versions. Mix's recorded
  dependency targets supply edges. The PEAR reader compares releases in the
  supplied PEAR and PECL registries and uses backup, API-version and
  requirement records as evidence for exclusions.
  [Mix dependencies](https://hexdocs.pm/mix/Mix.Tasks.Deps.html) ·
  [Rebar3 dependencies](https://rebar3.org/docs/configuration/dependencies/) ·
  [PEAR 1.10.18 registry](https://github.com/pear/pear-core/blob/v1.10.18/PEAR/Registry.php#L1140-L1185)

- The static PyPI readers check two PDM locks, two Pipenv locks and three
  requirements cases, plus five static `pyproject.toml` cases. PDM checks
  dependency targets and explicit origins across recorded groups. Pipenv
  checks the default and development
  inventories and the named indexes used by individual entries.
  The requirements reader follows local includes, uses constraint-only pins
  as exclusion evidence and keeps Git revisions and package subdirectories
  separate from the source URL. The pyproject reader compares base, optional
  and dependency-group declarations, including the group membership created
  by an include. It also checks direct URLs and build-only pins where scored.
  [PEP 621 metadata](https://peps.python.org/pep-0621/#dependencies-optional-dependencies) ·
  [PEP 735 dependency groups](https://peps.python.org/pep-0735/) ·
  [PDM lockfiles](https://pdm-project.org/latest/usage/lockfile/) ·
  [Pipenv indexes](https://pipenv.pypa.io/en/stable/indexes.html#specifying-package-index) ·
  [pip requirements file format](https://pip.pypa.io/en/stable/reference/requirements-file-format/)

- Six static readers check ten fixtures for Conan, renv, Pub, Shards, Hackage
  and WordPress. They use Conan v1 node IDs for dependency edges and preserve
  the entries in v2 candidate lists. The renv, Pub and Shards readers compare
  explicit repository and Git locators where recorded, including a Git
  package subdirectory in Pub. The Hackage reader uses Cabal's exact freeze
  versions and Stack's completed package versions. The WordPress reader
  reads plugin headers and matches dependency slugs to the included plugins.
  [Conan lockfiles](https://docs.conan.io/2/tutorial/versioning/lockfiles.html) ·
  [Pub Git dependencies](https://dart.dev/tools/pub/dependencies#git-packages) ·
  [WordPress plugin headers](https://developer.wordpress.org/plugins/plugin-basics/header-requirements/)

- The static CocoaPods reader checks one `Podfile.lock` fixture. It compares
  root-pod and subspec coordinates, exact dependency links and declared
  origins. Subspecs inherit their root's spec repository. A Git checkout URL
  and commit are kept separately from the pod's release version. Local
  paths add no remote origins.
  [CocoaPods Core 1.16.2 lockfile](https://github.com/CocoaPods/Core/blob/1.16.2/lib/cocoapods-core/lockfile.rb)

- The static Julia reader checks one Manifest v1 and one format 2.0 fixture.
  It matches an unambiguous dependency name or an explicit name and UUID,
  preserves unversioned local packages, and reads Git origins from the
  manifest's repository URL and revision fields.
  [Pkg 1.10 manifest format](https://pkgdocs.julialang.org/v1.10/toml-files/#Manifest.toml)

- The static GitHub Actions reader checks one repository workflow. It
  compares the repository and subpath in each remote step action and reusable
  workflow, the literal ref and the repository URL. The two declarations form
  separate references from the project. A quoted `uses:` example echoed in
  a `run` step supplies evidence for an exclusion.
  [Step actions](https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax#jobsjob_idstepsuses) ·
  [Reusable workflows](https://docs.github.com/en/actions/how-tos/reuse-automations/reuse-workflows#calling-a-reusable-workflow)

- The static Maven tree reader checks three standalone JSON fixtures offline.
  It compares dependency coordinates, nested edges, and the targets and
  recorded scopes of project children. The transitive-parent case moves the
  same leaf between two direct dependencies while keeping the root scopes fixed.
  Its tree was captured offline with Maven Dependency Plugin 3.9.0.
  The fixture format is documented in the
  [Maven Dependency Plugin reference](https://maven.apache.org/components/plugins-archives/maven-dependency-plugin-3.9.0/examples/tree-mojo.html).
- The static Maven declaration reader checks 48 interaction cases with an
  unavailable parent model or BOM. It compares direct dependency coordinates,
  root targets and scopes using the supplied POMs and their local properties
  and management defaults. Versions requiring the missing model remain
  unknown. The edge and origin checks cover declarations in the supplied POMs.
- The static Maven requirements reader compares pins in a standalone POM
  and preserves unknown versions for ranges and unresolved properties. The
  sbt lock reader uses recorded Scala-suffixed module names and versions.
  Multiple artifacts can belong to one module. Its supported lock fields
  have no dependency edges or package origins.
- The static npm installed reader takes package identities from the included
  `node_modules` manifests, including scoped names, and checks the README pin
  as an exclusion. The static NuGet packages.config reader compares exact
  package versions. The two configured feeds do not assign an origin to
  either package.
- The static Helm reader checks an authored manifest and a separate lock.
  It uses dependency names, retains the declared repository for the version
  range, and reads the exact dependency version recorded in the lock.
- The README noise case checks that a README beside an npm-only manifest
  and lock leaves the closed PyPI inventory empty.
- The static Python installed metadata reader checks cyclic dependency edges
  and exclusions in two cases using distribution `METADATA` and unmarked
  `Requires-Dist` declarations. A third case reads the name and version from a
  single-file `.egg-info` in `site-packages`.
- The static apk reader checks four installed database cases. It preserves
  package revisions, matches dependency requirements to installed records
  or their virtual capabilities, and compares numeric fuzzy requests at
  version component boundaries.
- The static SwiftPM reader checks `Package.resolved` v1 through v3. It
  preserves literal Git URLs and revisions, including trailing slashes in
  URLs, and reads release versions only when the pin supplies one.
- The static Bun readers check six v0, twelve v1 and nine v2 text locks. For the
  v0 and v1 interaction cases, they compare exact registry pins, alias targets,
  dependency edges and production, development or optional root scopes. The
  empty registry tarball field carries no explicit origin. The v2 reader also
  covers explicit Git and archive URL origins and an empty package table.
  When present, `package.json` corroborates the lock's root declarations.
  The v1 reader selects dependencies from the requesting package's nearest
  available slot and checks local workspace links against the supplied member
  manifests. It keeps disconnected records in the inventory and includes
  optional edges as lock declarations across platforms.
  [Bun v0 writer](https://github.com/oven-sh/bun/blob/bun-v1.1.39/src/install/bun.lock.zig#L661-L681) ·
  [Bun v1 slot resolution](https://github.com/oven-sh/bun/blob/bun-v1.2.22/src/install/lockfile/bun.lock.zig#L1050-L1109)
- The static Deno reader runs separately for lock versions 2 through 5 and
  checks 22 cases offline. It checks selected npm coordinates and edges,
  plus JSR records in v4 and v5. Two cases per version supply literal imports
  for checking direct runtime roots. The empty v5 case requires explicit
  empty npm and JSR tables.
- The static Python origin reader checks both populations of the same-coordinate
  origin case. It reads the registry declared in a standalone `uv.lock` and
  uses `METADATA` with the HTTP(S) archive URL recorded in `direct_url.json`
  for the installed population.
- The static Python sdist reader checks four cases. It reads the outer
  `PKG-INFO` in gzip and bzip2 archives and compares the SHA-256 digest of
  the submitted bytes where scored. In the containment case, `RECORD` matches
  vendored Python metadata to packaged files. Adjacent Cargo manifests and
  locks supply declaration and locked references.
- The static Python ZIP reader checks five wheel and egg cases. It reads
  the outer metadata and uses vendored `.dist-info` records whose `RECORD`
  names a Python payload present in the archive. The wheel identity case
  checks a requirement version absent from the packaged inventory. The egg
  identity case also checks the SHA-256 digest of the archive.
- The static npm tarball reader checks three cases. It reads physical package
  manifests, scoped and nested containment, literal dependency declarations
  and v3 shrinkwrap records. The payload case also checks an exact runtime pin
  absent from the payload and the SHA-256 digest of the compressed archive.
- The static NuGet archive reader checks four cases. It reads identities and
  dependency declarations, including framework groups, from `.nuspec` files
  and checks nested `.nupkg` containment. The identity case checks an exact
  requirement absent from the archive inventory. Embedded JAR records retain
  paths, SHA-256 digests and identities when Maven descriptors supply them.
- The static NuGet cache reader uses the extracted nuspec and versioned
  cache directory for identity. It compares the installation source recorded
  in each v2 `.nupkg.metadata` file. Package source settings describe which
  feeds were eligible during restore.
- The JAR/WAR reader identifies the host archive and nested JARs from Maven
  descriptors. Three cases compare physical containment and literal archive
  references. Two metadata-only inventory cases compare declared POM versions
  against the physical inventory for exclusions, and check that their restricted
  metadata carries no package origins. The WAR inventory includes JARs under
  `WEB-INF/lib-provided`.
  [Maven archive descriptors](https://maven.apache.org/shared/maven-archiver/)
  · [Spring Boot nested JAR layout](https://docs.spring.io/spring-boot/specification/executable-jar/nested-jars.html)
- Gradle's static reader checks coordinates, per-file configuration memberships,
  and explicit empty inventories in unified and legacy lockfiles. It applies
  legacy fallback separately for each configuration, project, and build context.
  For standalone locks, their coordinate and membership fields establish the empty
  sets of recorded package edges and origins. For the Gradle Module Metadata
  case, the reader compares the published component, its declared edges, and the
  constraint-only coordinate as an exclusion. The fixture uses strict version
  declarations and was checked against local API and runtime resolution.
- Go checks requirements, direct root scopes, and replacements before build
  list selection. It matches workspace members to the supplied modules. Root
  manifests supply project-to-package requirements without package-to-package
  declarations or package origin URLs.
  For four vendor cases, Go checks `go.mod` against `vendor/modules.txt`,
  matches listed packages to the supplied Go source directories and reads
  their direct imports for Linux/amd64 with CGO disabled. The reader compares
  edges across distinct vendored modules using each package's module and version.
  When both an `exclude` directive and checksum history are present, it checks
  exclusions against explicit excluded versions, `go.sum` entries and versioned
  replacement destinations that are absent from the requirements. In the other
  closed declaration cases, exclusions are compared with the complete list of
  requirements.
- Bundler checks lock entries, satisfiable links and each gem's single
  registry remote or Git URL and revision. Local paths contribute no remote.
  Each entry in `DEPENDENCIES` is compared with its matching locked versions
  and pinned source where present. These targets use the `bundler / declared`
  scope.
  The two platform contracts with record edges also check the gem and
  registry at each spec line.
- RubyGems reads built `.gem` files with `Gem::Package`. It checks package
  identities, archive digests, dependency declarations and nested gems.
  An exclusion in these archive cases requires an exact runtime version
  declaration and the absence of that coordinate from the payload.
  Literal JRuby declarations identify JARs at matching Maven paths.
  Other JARs in these cases retain their basenames and no version.
  The gemspec reader uses Ripper to read literal names and versions and
  retains an unknown version for expressions. Installed specs with the
  supported compatibility guards use the typed runtime dependency declarations.
- npm checks virtual trees. For v3 locks, Arborist and npm-package-arg
  distinguish download URLs, Git URLs with revisions and omitted sources at
  each scored location. Only a `resolved` value in the lock counts as explicit.
  The v1 Git and v2 local-link cases also check explicit origins against
  their lock entries. Exclusions use exact missing ordinary dependency
  requests and the labeled pin in the README example, where scored.
- The pinned uv CLI reads frozen universal project and script trees using
  its preview JSON output. Direct dependencies of the script and the base
  project have base scope. Project extras and groups retain their labels.
  The reader matches each external node to one TOML entry by name, version
  and source. It checks the entry's position and explicit registry, direct
  URL or Git URL with a full revision. The separate static uv reader checks
  three standalone locks, comparing explicit registry or archive URLs and
  uniquely identified dependency edges where scored. It keeps both versions
  in an environment fork and reads the PyPI URL in the mixed npm/PyPI case.
- Poetry's `Locker` reads package entries in file order, including standalone
  locks. The reader checks explicit registry and archive URLs and resolved
  Git revisions. It adds an edge for a matching locked dependency, omits
  unsatisfied ranges and rejects ambiguous matches. Where a manifest is
  present, `poetry-core` reads base declarations, extras and groups, including
  optional and included groups. Each direct requirement must match one locked
  package. The checks do not evaluate markers or lock freshness.

The optional pnpm reader uses `@pnpm/lockfile.fs` and `@pnpm/deps.path`
to read v6 and v9 locks. It checks importer scopes, aliases, explicit tarball
URLs and record links. Links preserve peer suffixes and use the original
slash-prefixed `packages` keys in v6 and `snapshots` keys in v9. In the
link-only workspace, referenced members supply names and versions from their
own manifests. For v9 override exclusions, the reader compares the exact
name and version in the workspace and lock, and checks for absence in both
the package and snapshot tables. In the closed pnpm interaction and v6 record
cases, a second reader checks the complete literal lock inventory before
testing exclusion candidates for absence. The same check reads the npm
README baseline's package table. A separate static check compares the
registry `node` package in the runtime-protocol fixture with its importer and
snapshot records. Interpreter binary variations remain runtime declarations.

The Yarn Classic reader uses the pinned `@yarnpkg/parsers` lock grammar
for all 27 v1 cases. It retains grouped selectors, follows exact dependency
requests, checks explicit locators, and derives scoped roots from the supplied
project and workspace manifests. Workspace paths and selector matching are
interpreted offline.

The Yarn Berry reader uses `@yarnpkg/core` and `@yarnpkg/parsers` for the
v8 and v10 locks and requires Node.js 22 or newer. It preserves grouped keys
as single records and follows locked references from workspace manifests,
including relative patch references and name-only root overrides. Standalone
locks supply all external entries. Only explicit tarball URLs count as origins.
The reader is limited to lock and manifest metadata. Archive operations are
outside its scope.

The Cargo reader checks external coordinates, edges and requested source and
record facts. Where a manifest accompanies the lock, `cargo_toml` reads
dependency aliases and workspace inheritance. Each declaration must match one
edge of its own local project by crate name and version requirement. The
reader checks normal, optional and target-specific roots without selecting
features or a host target. It never runs Cargo inside a fixture.
The three workspace pin cases also check exclusions for exact default-registry
versions from `[workspace.dependencies]` unused by members and absent from the lock.
NuGet.ProjectModel reads `project.assets.json` v3 and `packages.lock.json` v1/v2.
It checks package coordinates, dependencies within each target and root packages
by framework and runtime identifier where scored. Roots come from framework
groups in assets or `Direct` entries in locks, plus recorded project-to-package
links. The raw lock audit confirms that package-specific origins are empty in
the supported restore metadata. Feed configuration and source mappings describe
restore candidates. [Package Source Mapping](https://learn.microsoft.com/en-us/nuget/consume-packages/package-source-mapping)

The same `--nuget-reader` option runs `nuget-central` on eight central package
management cases. It reads local build properties and project references from
fixture XML and checks coordinates and framework-scoped roots. The supported
declaration files record project-level dependencies and version constraints,
with empty sets of package-to-package edges and package origin locators. Four
fixtures use conditional central versions, which the reader checks for each
declared framework. NuGet.Versioning identifies exact pins and ranges.

Composer's package loader and dependency pool check both sections of
`composer.lock`, including exact virtual matches and unsatisfied constraints.
The reader compares ZIP URLs, Git URLs and revisions, and production/development
roots from `composer.json` where scored. Ambiguous matches fail the check.
For exclusion checks, the reader compares three-component release pins from
`provide` and `replace`, including `self.version` links, with the concrete
versions in the lock inventory.
The same loader and pool check three `installed.json` cases. They compare
installed coordinates, recorded ZIP locators and dependency edges supported
by literal requirements and matching installed records. The locators come
from installation metadata and are scored as recorded origins.
No fixture plugins or scripts run.

The Java source launcher runs the Maven model reader with the libraries in
`$MAVEN_HOME/lib` (tested locally with JDK 17 and Maven 3.9.11). It compares
direct coordinates and root scopes where scored for 33 cases. These cover
local parents and BOMs, dependency management, local POM properties, and
standalone or nested interaction projects whose effective model can be built
from their own POMs. For 24 interaction cases, the static POM reader and
ModelBuilder must agree for each project. Nested projects contribute to the
same case inventory. The declared graph uses the owner and direct requirements
of each POM. Repository lists describe project-level candidates. The resolver
reads fixture POMs with plugin processing disabled. Six local parent and BOM
cases also compare excluded parent and BOM coordinates and unused managed
versions with the model's direct inventory.

### Independent reader coverage

CI publishes a summary after the readers succeed. The `--details` JSON lines
in the job log or local `$details` file identify the reader, case, population,
checked fields and fields outside its scope. Use output from the same checkout.
`--rattler` includes the Pixi and conda-lock checks in this report. Omitting a
reader leaves its cases in the denominator.

- **Any field** counts an authored case if a reader checked at least one
  scored field. **All fields** requires every scored field of every package
  population in that case. Explicit empty inventories count. Observed images
  and cases without package populations are excluded.
- Each case counts once overall. Each ecosystem row considers just the
  populations in that ecosystem, so a mixed case can appear in multiple rows.
- Field rates use only populations scoring that field. Exact coordinate
  comparison covers recall and precision together. Root targets and scopes
  count separately. Checking a record pointer alone does not verify its source.

These rates describe the scope of automated checks on static metadata. They
do not estimate producer accuracy or establish the correctness of every answer.
CI runs on pushes, pull requests, weekly schedules and manual dispatch.

For pull requests, CI reruns the readers from the base revision in a separate
checkout. Each revision supplies its reader code and invocation. CI compares
the union of checked fields for each case and population.
Cases with the same target and parsed expectations must retain all previously
checked fields, regardless of which reader reports them. The failure lists
each lost case, population and field.

The corpus is maintained by Pirikara, who also develops Ravel. Expectations must
be justified by input metadata, specifications, or independent observations;
Ravel's output and another producer's majority result are not sources of truth.
All producers use the same published expectations, including when they disagree.

## License

Repository-authored material is available under [MIT](LICENSE). Referenced images
and software retain their respective upstream licenses. Provenance records do not
redistribute or relicense those images.

Maven declaration contracts include a bounded complete interaction design,
a management/order-invariance pair, default/override pairs for a local
parent and an imported BOM, and two orders of conflicting local BOM imports.
They assert local version and scope defaults and preserve unknown versions
when external parent or BOM metadata is unavailable.

NuGet restore contracts cover target/version multiplicity, project entries,
package graph shapes and source-mapping configurations. Feed configuration is
not treated as acquisition proof. Portable/RID and object-order checks remain
metadata contracts, with no restore or project-code execution.
