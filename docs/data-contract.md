# Data contract, version 1

The JSON Schemas describe the structure. This document defines the evaluation
semantics. The offline validator also checks hashes, references, population
boundaries, and internal consistency; it does not validate a producer's output.

## Identity and reproducibility

A case ID identifies a fixed input and fixed expectations. `catalog.json` hashes
all registered case descriptors. A descriptor hashes expectations, evidence, and
any included input files. SHA-256 values for files are lowercase hex without an
algorithm prefix. OCI references and config digests retain `sha256:`.

OCI targets use a platform-specific **manifest** digest, never a mutable tag or an
unqualified architecture. The registry's original index/manifest and selected
manifest are retained as byte-exact evidence. The selected manifest hash must
match the target reference, and its config digest must match the descriptor.
The initial cases were observed from cached public images. A recorded observation
is not a signature, content attestation, or guarantee of future registry availability.

Files targets contain an exact file inventory under `target.directory`. Paths
are case-relative POSIX paths; absolute paths, traversal, and symlinks are not
allowed. Fixture filenames and directories are part of the input contract. Optional
`target.layout` identifies a project directory, a rootfs, or an installed prefix;
the consumer chooses a suitable materialization and scan mode. Authored inputs
are capped at 16 files, 8 KiB per text file and 32 KiB per text-only case to keep contracts
minimized rather than admitting complete project dumps. Explicit ZIP-based
artifact files, DEB/RPM, npm .tgz and Ruby .gem archives and `rpmdb.sqlite` may be up to 64 KiB each,
with a 128 KiB case cap. ZIP and tar fixtures are limited to 64 entries, 8 KiB per
uncompressed member and 64 KiB total uncompressed data. These bounds permit
small binary metadata structures without admitting project dumps. A rootfs fixture
is a metadata subset, not an independently observed complete operating system.

Use a pinned corpus commit in addition to the case ID. New inputs, platforms,
resolution contexts, or observation times receive new case IDs. An incorrect
expectation may be corrected with evidence and a documented review in a PR;
consumers can choose when to advance their corpus commit.

## Populations and evidence

`observed-image` means the expected coordinates were captured from the referenced
image through the recorded package-manager/runtime API. The evidence contains
only observations, never an SBOM producer's own output. Observation containers
had no network and a read-only image filesystem; their limits are recorded.

`authored-contract` means fixture authors define the expected interpretation of
the included metadata. It is a specification/regression example, not empirical
proof that packages were installed. Its provenance cites the input semantics. A `declared` population covers literal
requirements without claiming installation or a complete transitive graph. A
`resolved-declaration` population can include alternative locked environments
without asserting which branch is active. Conan 2 uses this lifecycle for the
locked candidate set, including entries not selected by a current recipe.
`installed-metadata` is authored
metadata, not a measured install. `declared-project` explicitly covers a root
identity, which a consumer may map from document metadata or a project component.
An `artifact` population inventories package identities physically present in the
submitted package/archive metadata, including an enclosing application archive.
It does not imply installation. External requirements recorded inside an artifact
are not other contained packages; development URLs are not acquisition origins.

Each population specifies its ecosystem, lifecycle, evidence, and coverage.
Python system and virtual-environment populations are distinct even when they
share coordinates. Ruby default gems are included when RubyGems reports them.
Composer's own root project and versionless virtual provides are explicitly
excluded from its external runtime-package population. R base packages do not
imply a CRAN registry identity. npm global packages do not cover every npm-format
package elsewhere in an image. These are boundaries, not tool-specific exclusions.

Every `packages` record has a population-local ID, a known name, and either an
exact declared/observed version or `version: null` with `version_status: unknown`.
Unknown means the input does not establish an exact version. It is not a guessed
release or the literal upstream version string `UNKNOWN`. Producer adapters must
map only explicitly unknown/missing versions to null. A dynamic source expression
must not be executed merely to obtain a version.
The initial comparison is **distinct coordinates**, not physical placements,
installation counts, or a dependency-tree occurrence count. Evidence retains
additional facts, such as Debian architecture and Ruby platform, that are not
scored unless a later case explicitly adds them.

Canonical comparison rules:

- PyPI names: lowercase and replace runs of `-`, `_`, or `.` with `-`.
- NuGet IDs: lowercase; the display case is not a distinct package identity.
- SwiftPM: use the recorded resolved package identity, mapping a serialized
  repository locator back to that identity where necessary.
- Composer versions: remove one leading `v` only when followed by a digit.
- Debian versions: retain the complete epoch, upstream version, and revision.
  An output may encode the epoch separately; combine it before comparison.
- Other initial ecosystems: compare names and versions exactly after decoding
  any serialization or PURL escaping. Preserve npm scopes and alias target names.
  Hex package coordinates use the tuple package identity, separately from the Mix application key.
- Do not invent an ecosystem, version, registry, or package URL to make an identity
  comparable. A missing PURL does not by itself mean a package is absent: names,
  versions, and documented evidence/context may establish identity.

The consumer adapter must document how it assigns output records to populations.
An unclassified record is not automatically a false positive. Roots, runtime
binaries, vendored packages, build declarations, and installed distributions must
not be mixed solely because a producer uses the same package type for them.

The GitHub Actions population uses the full repository and optional subpath as
its name and the literal ref as its version. For example, `bench-lab/tools/build`
at `v2` differs both from the repository alone and from the same path at `2`.
PEAR keeps the registry record's `Bench_Core` distinct from `bench_core`.
Composer's `v1.2.3` compares equal to `1.2.3`, while `vnext` keeps its prefix.
In Shards a commit-only pin has
unknown release version and a VCS revision. For npm, a local project explicitly
referenced as a dependency counts as a dependency. Workspace membership alone
does not establish such a reference.

## Metrics

Only evaluate metrics listed in a population's `metrics`.

- `artifact_sha256`: exact set of (coordinate, SHA-256) pairs for a single submitted
  artifact and a single package. The expected package's `artifact_sha256` is the
  lowercase hex digest of the entire input file and must match the descriptor.
  Compare only hashes reported on that artifact. Ignore unrelated algorithms.
  Missing and conflicting SHA-256 values both fail. A successful match establishes
  byte identity, without establishing publisher authenticity.
- `coordinate_recall`: intersection of expected and emitted distinct coordinates,
  divided by the expected count within the named population.
- `coordinate_precision`: intersection divided by emitted coordinates within that
  **closed** population. It is forbidden when `closed_world` is false.
- `dependency_edges`: exact directed `depends_on` pairs between the population-local
  IDs in `dependencies`, after mapping output identities. In Node lockfiles,
  include optional references to locked targets even if inactive on the host.
  A peer constraint alone does not establish a dependency. This says nothing about
  roots or edges outside the explicitly closed contract.
- `declared_distribution_urls`: exact decoded URLs from expected package records.
  These are metadata declarations, not inferred defaults or download attestations.
- `declared_origins`: exact `(coordinate, kind, url, revision, subdirectory)`
  declarations. Every package supplies a `declared_origins` array, which may be
  empty. Kinds are `declared_registry`, `download_url`, and `vcs`; only VCS
  declarations may include `revision` and `subdirectory`. Match cleaned explicit
  locators, keeping refs separate from repository URLs and package versions.
  A ref is the declared ref, not proof that a tag is immutable. Missing and extra
  explicit origins both fail; inferred defaults and development/homepage URLs
  cannot supply these facts. This metric does not score other origin kinds,
  artifact bytes, installation provenance, or the VCS implementation type.
- `recorded_origins`: the same locator/ref comparison, using a separate
  `recorded_origins` package array in an installed population. Only origins
  recorded in installation metadata qualify. A declared lock source, inferred
  default, development URL or claim of actual acquisition does not satisfy it.
  Missing and extra recorded locators both fail.
- `forbidden_packages`: listed coordinates must not be classified inside the
  named population. Examples are ordinary README text, constraints that do not
  introduce a dependency, and configuration-only records outside an installed
  package population. A complete independently read lock inventory supplies
  negative membership evidence for that closed population. Evidence explaining
  the absence can come from a separate declaration or a control input. A record
  in another population or lifecycle stage is evaluated in its own scope.
- `source_records`: exact logical declaration records, separate from distinct
  coordinates. Each `source_records` entry references a population-local package,
  a registered input file and a JSON Pointer selecting its record in the decoded
  JSON/TOML data model, or YAML document stream (a list indexed by document number). Its `declared_origins` belong to that record, not every
  occurrence of the coordinate. Compare both the record set and its explicitly
  declared locator set; missing, extra, collapsed or misattributed records fail.
  A record's origins must be included in the package-level origin union, and
  every expected package must have a record. In npm v3, an entry without
  `resolved` retains an empty origin array even when another entry for the same
  coordinate declares a tarball or Git source. See the
  [paired example](../cases/npm-record-git-left-contract/expected.json).
  The current contracts use npm v3
  `packages`, Cargo/uv/Poetry `package` entries, pnpm v6 package/v9 snapshot
  entries, Yarn Berry entries and Bundler GEM spec lines. For Gemfile.lock,
  `/lines/N` addresses the zero-based physical line in the hashed input,
  including blank lines and comments in the count. Each spec inherits its
  own GEM section's single remote. The two platform contracts compare the
  union of same-target spec pairs over PLATFORMS, preferring the exact native
  variant before the generic Ruby variant. They do not select a host. YAML mapping keys use RFC 6901 escaping;
  `/0/snapshots/foo` addresses document zero. Yarn Classic is not a YAML source
  record format. This does not assert actual installed
  placement, source authenticity, or occurrence-level dependency edges.
- `record_dependencies`: exact directed links between logical source selectors.
  Each `from` and `to` object contains `input` and `pointer` and must reference
  one of this population's `source_records`; `relationship` is `depends_on`.
  A closed population and the source-record metric are required. Compare the
  exact endpoint pairs, preserving context even when coordinates coincide.
  Missing, extra or ambiguously collapsed endpoints fail. Do not construct a
  Cartesian graph from merged coordinate records. This is a lock-record graph,
  not physical placement, effective peer resolution or runtime reachability.
- `configuration_memberships`: a closed resolved-declaration JVM population's
  exact `(coordinate, input, configuration)` membership set, recorded in
  `configuration_memberships`. Each entry identifies a population-local
  `package`, a registered Gradle `input` file and its nonempty `configurations`
  array. Every expected package must have a membership; each package/input pair
  occurs once. Keep project, buildscript and nested-project inputs distinct even
  when coordinates coincide. Missing, extra, collapsed or misattributed
  memberships fail. Names are literal configuration identifiers, not inferred
  runtime/development categories. A configuration membership is neither a
  direct dependency nor a package-to-package edge, and does not assert that a
  configuration was activated. Empty configurations introduce no package;
  their names are unscored, and an entirely empty locked inventory can use
  `empty_inventory`. For Gradle, take configurations from each unified lock
  (`gradle.lockfile` or `buildscript-gradle.lockfile`). In the same project,
  `gradle/dependency-locks/<configuration>.lockfile` supplies only configurations
  absent from the corresponding unified lock, including its explicit empty list.
  A legacy `buildscript-` prefix selects the buildscript context and is stripped
  from the configuration name. Custom locations are unscored.
- `empty_inventory`: an explicit closed negative population with `packages: []`
  and no other metrics. No package may be emitted inside that population.
  Unclassified package records prevent a pass. Recall and precision are not
  assigned synthetic values for an empty denominator. A preparation/parse/scan
  error or an unsupported metric is not a successful empty inventory. Other
  populations still require at least one expected package.
- `root_dependencies`: exact potential project-to-package targets, separately
  from package-to-package `dependency_edges`. Each entry references a package
  with `to`, plus `scope: base|extra|group|maven|nuget|go|cargo|node|deno|composer|bundler` and `name` (empty for base, canonical
  PEP-style extra/group name otherwise; for `maven`, one of compile, runtime, test, provided or system). Compare distinct coordinate/scope/name
  tuples. Missing, extra or unclassified scopes fail. These declarations do not
  assert current marker activation, Boolean equivalence, installation, per-project
  occurrence counts or physical graph placements. The initial contracts cover
  Python uv/Poetry, Maven declarations, NuGet restore targets, Go/Cargo and Node declarations.
  `node` is restricted to npm populations and literal `prod`, `dev` or `optional`
  groups. `deno` applies to npm/JSR populations with `name: runtime` and actual
  literal runtime-import source evidence; an unrooted lock's specifier table does
  not prove application roots. `composer` names potential `prod`/`dev` root
  declarations. `bundler` uses `name: declared`: Gemfile.lock does not establish
  the original Gemfile's development/test groups. Workspace projects contribute their own potential targets without
  inventing a dependency from the repository root to each member. Multiple root records with the same target and scope
  collapse under this metric, just as coordinate inventory collapses placement.

Image observations are open populations in version 1. They permit recall only.
The repository checks that the distinct expected package coordinates equal
the recorded output after the population's documented exclusions. This
equality applies only to the evidence and the answer key.
Reporting every extra package as a false positive, or converting unscored fields
into a universal accuracy percentage, is not supported by this corpus.

Preparation failure, timeout, unreadable evidence, unsupported input, and missing
producer output remain visible non-passing states. A source declaration with an
unknown version is comparable only when the case explicitly records null and
unknown status; never replace it with a convenient guessed version. Do not use
alternative platforms or mutable tags to work around unavailable inputs while
keeping the original case ID.

## Consumer ownership

Producer repositories own fetching/materialization, scanner commands, output
normalization, scoring implementations, configuration, and result retention
for full evaluations. The benchmark owns the input and evidence contract and
its review history. The [reference scoring walkthrough](reference-scoring.md)
illustrates the contract on selected cases with a small CycloneDX example.

The optional `declared_origins`, `recorded_origins`, `source_records` and
`empty_inventory` and `root_dependencies` metrics extend the version-1 data contract.
Cases explicitly request each metric. Consumers that do not implement a requested metric must report
unsupported capability, rather than treating the case as passed. A clean origin
URL excludes userinfo, query and fragment fields; a VCS package subdirectory is
recorded separately. URL escaping must preserve reserved URI delimiters.

For `root_dependencies` with `scope: nuget`, `name` is the exact literal target
record (TFM or TFM/RID), preserving punctuation/case rather than applying Python
name normalization. Potential project-to-package targets include outgoing
project-reference links. They do not assert a root-to-project link absent from
the lock, identify individual source projects, or select a host framework.


`root_dependencies` also supports `scope: go`, `name: direct` for direct require
declarations; indirect requirements remain inventory without an invented direct
root edge. With `scope: cargo`, `name` preserves the literal potential condition
(e.g. normal, optional, or target=cfg(windows)); it is not normalized as a Python
extra name. Workspace member targets collapse by coordinate/condition; these
assertions do not select an active build or retain per-member graph identity.

`go_replacements` extends the version-1 contract for closed Go populations.
`replacements` is an exact set of objects with `package` (expected package ID),
`kind: module|local`, `target`, and `version`. A module replacement has a module
path target and a literal version; a local replacement has a relative path and
explicit null version. The original require coordinate is retained separately.
An empty list forbids invented replacements. Compare only recorded declarations,
not inferred URLs, downloaded sources, effective go.work overrides or installed
artifact identities. This metric does not change the existing URL-origin metric.

## Repository runtime declarations

An authored project may specify a top-level `runtime_requirements` array in
`expected.json`. It describes the complete set of static runtime declarations
in the input tree, independently of its package populations. An omitted array
leaves runtimes unscored. An empty array checks for spurious declarations.
A runtime-only case uses `populations: []`.

Each record consists of a language, runtime or SDK `name`, a literal `value`,
its `relation`, the `scope` relative to the project root (`.` for the root),
the registered evidence `input` relative to the case, and a `selector` within
that input. Script and workflow scopes identify individual files. The
input inventory and evidence registry supply the expected SHA-256. Consumers
can map their evidence representation to these fields.

| Relation | Meaning |
| --- | --- |
| selection | Version or channel requested by this configuration |
| minimum | Explicit minimum toolchain or language version |
| suggested | Suggested toolchain, such as a Go toolchain directive |
| compatibility | Declared acceptable version or range |
| resolved | Concrete release selected in lock metadata |
| recorded | Release identified by authoring, build or environment metadata |

Selectors use JSON Pointer syntax for a logical field (including TOML and
YAML tables and arrays), `line:N` for a line or the start of a declaration
block, and `filename` for filename-based evidence. Named Go directives use
`/go` and `/toolchain`. The Maven path indexes plugins and executions in
document order. Runtime pointers start at a single decoded document. Source
records in YAML use a document index. Preserve empty keys in both. The value
is the version component of a compound field such as `runtime:22.14.0`,
`go@latest` or `ghc-9.6.6`. A single line may supply multiple versions.
The validator checks recorded values and locations in the supported static
forms. This does not establish that every declaration was recorded.
Formatting and absolute checkout locations are outside the
comparison. Score distinct records using exact set equality. Report missing,
extra and unlocatable records, including for expected-empty cases.
The metric does not resolve version ranges, evaluate user code, assert
deployment, or grade additional platform or activation policies.

## Installed runtime observations

An observed OCI image may include an `installed_runtimes` array. Each row names an
interpreter or toolchain executable, its version, its observation time, and the registered output of its
version command. The image manifest and platform apply to that observation.
The target remains read-only and offline. A consumer matches a versioned installed
runtime or its identifiable implementation in the final image. Repository
requirements, tags, application package names and standard libraries embedded in
unrelated binaries cannot establish that fact. This is a positive recall check.
Other runtimes in the image are unscored. The output file preserves the original
command output. For `go env GOVERSION`, compare the value after the leading
`go`. For `rustc --version`, compare the release field and retain the commit and
date in the observation. For Java, use the build string in the runtime line
of `java --version`, including any suffix. The remaining observations print
the version alone.

### Image tool inventories and rendered workloads

Each `tool_inventories` group is an exact set of implementation names and
versions visible to its recorded command in the pinned image. An empty SDK
listing is a successful observation. The group covers the invoked dotnet host
or the javac command on the image PATH. It does not describe other architectures
or installations outside that search path. A distribution package, language
level or application dependency alone does not establish an installed tool.

A files target with layout `kubernetes` has rendered workload declarations in
its input directory. Each `workload_images` record identifies the resource API
version, kind, literal namespace, resource name, Pod-spec container role, name
and image. The expected set is closed. Consumers can verify containment and
image resolution against the pinned manifest. The accompanying empty linux/amd64
OCI manifest and config are evidence outside the scan input. They can be served
on the case's loopback registry without registry credentials or a cluster.

### Archive membership and references

Two optional metrics apply to closed artifact populations. Each compares exact
sets after mapping package IDs to the population's distinct coordinates.

- `containment_edges` lists immediate physical parent and child IDs in `from`
  and `to`. Only the closest packaged owner counts. A nested payload can be
  present even when classpath use is conditional. Containment alone leaves
  dependency resolution unspecified.
- `embedded_jars` lists each immediate Java archive carried by a package of
  another ecosystem. Compare the owner ID, full member path (use `!/` across
  archive boundaries), lowercase SHA-256 of the JAR bytes, name and version.
  Use `groupId:artifactId` with an established version or the basename and a
  null version for an unidentified file. Preserve identical copies at different
  paths. A literal JRuby requirement matching the complete Maven layout
  identifies the enclosing artifact even when it contains a foreign descriptor.
  The metric makes no claim about classpath use or registry of origin.
- `archive_references` lists records by `owner` package ID, relative member
  `path`, `ecosystem`, `name` and `kind`. A `declared` record may include a
  literal `requirement`. A `locked` record requires an exact `version`.
  Optional `scope` identifies a declaration group, framework or lock placement.
  Missing optional values compare as empty strings. A reference cannot establish
  a physical child. Tools may expose it separately from their package inventory.

Both metrics omit unobserved runtime selection, installed state and build
results. A missing metric places that dimension outside the case's scope.
