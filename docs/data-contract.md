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
allowed. Fixture filenames and directories are part of the input contract.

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
proof that packages were installed. Its provenance cites the input semantics.

Each population specifies its ecosystem, lifecycle, evidence, and coverage.
Python system and virtual-environment populations are distinct even when they
share coordinates. Ruby default gems are included when RubyGems reports them.
Composer's own root project and versionless virtual provides are explicitly
excluded from its external runtime-package population. R base packages do not
imply a CRAN registry identity. npm global packages do not cover every npm-format
package elsewhere in an image. These are boundaries, not tool-specific exclusions.

Every `packages` record has a population-local ID and a known name/version.
The initial comparison is **distinct coordinates**, not physical placements,
installation counts, or a dependency-tree occurrence count. Evidence retains
additional facts, such as Debian architecture and Ruby platform, that are not
scored unless a later case explicitly adds them.

Canonical comparison rules:

- PyPI names: lowercase and replace runs of `-`, `_`, or `.` with `-`.
- Composer versions: remove one leading `v` only when followed by a digit.
- Debian versions: retain the complete epoch, upstream version, and revision.
  An output may encode the epoch separately; combine it before comparison.
- Other initial ecosystems: compare names and versions exactly after decoding
  any serialization or PURL escaping. Preserve npm scopes and alias target names.
- Do not invent an ecosystem, version, registry, or package URL to make an identity
  comparable. A missing PURL does not by itself mean a package is absent: names,
  versions, and documented evidence/context may establish identity.

The consumer adapter must document how it assigns output records to populations.
An unclassified record is not automatically a false positive. Roots, runtime
binaries, vendored packages, build declarations, and installed distributions must
not be mixed solely because a producer uses the same package type for them.

## Metrics

Only evaluate metrics listed in a population's `metrics`.

- `coordinate_recall`: intersection of expected and emitted distinct coordinates,
  divided by the expected count within the named population.
- `coordinate_precision`: intersection divided by emitted coordinates within that
  **closed** population. It is forbidden when `closed_world` is false.
- `dependency_edges`: exact directed `depends_on` pairs between the population-local
  IDs in `dependencies`, after mapping output identities. This says nothing about
  roots or edges outside the explicitly closed contract.
- `declared_distribution_urls`: exact decoded URLs from expected package records.
  These are metadata declarations, not inferred defaults or download attestations.
- `forbidden_packages`: the named coordinates in ordinary non-package text must
  not be reported as installed distributions in that contract's scope.

Image observations are open populations in version 1. They permit recall only.
Reporting every extra package as a false positive, or converting unscored fields
into a universal accuracy percentage, is not supported by this corpus.

Preparation failure, timeout, unreadable evidence, unsupported input, and missing
producer output remain visible non-passing states. A correct observation with an
unknown version would need an explicit new contract; never replace it with a
convenient guessed version. Do not use alternative platforms or mutable tags to
work around unavailable inputs while keeping the original case ID.

## Consumer ownership

Producer repositories own fetching/materialization, scanner commands, output
normalization, scoring implementations, configuration, and result retention.
The benchmark owns the input/evidence contract and its review history. No
producer-specific flags, scanner dependencies, adapters, results, or rankings are
maintained here.
