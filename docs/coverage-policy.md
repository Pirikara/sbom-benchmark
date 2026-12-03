# Coverage and completion criteria

The corpus has no fixture-count threshold for sufficiency. A successful replay
establishes agreement with the selected expectations, not specification
completeness, product release readiness or universal comparative accuracy.

[coverage-plan.json](../coverage-plan.json) records an initial requirement
inventory for the 24 currently represented authored-input families. The
[matrix](coverage-matrix.md) renders that data. The inventory review is **pending**;
it is not a completed census of every major specification condition. The current
corpus does **not** meet the criteria for ending proactive pattern analysis.

## Distinguish the purposes

| Purpose | Necessary evidence |
| --- | --- |
| Regression | Existing selected cases pass all declared metrics using verified inputs and a tested adapter. |
| Product release | Every declared product capability has an appropriate test or a documented limit; consumer support, negative cases, failure reporting and exported formats are evaluated. A shared corpus may supply some of this evidence. |
| Tool comparison | The evaluated scope and oracle are declared independently of producers. Inputs, lifecycle and populations are equivalent. Each adapter is tested; unsupported, incomplete and unscored results remain visible. |
| Specification coverage | A reviewed requirement inventory covers the scoped revisions, representations, major semantics, contextual negatives, available fields and important interactions. Every required item is asserted or has a justified input-specific non-applicability decision. |

The corpus deliberately owns no producer runner, adapter, scanner configuration,
benchmark scores or release workflow. Those obligations belong to consumers.
It also does not inherit the complete feature declaration of any one producer.
A consumer must map its own declared formats and modes to the corpus and its
other tests before using a passing replay as release evidence.

## Meaning of an audit state

- `asserted`: an identified population and expectation check the named claim.
  This does not say that a producer passed, or that every feature in that family
  is covered. Basic coordinate equality is not a source, context or graph oracle.
- `gap`: the named claim is applicable, but a case, assertion, metric, review or
  consumer capability is missing. This is not evidence of a producer defect.
- `not_applicable`: the named representation does not contain the information,
  with a reason tied to its specification. This does not exempt other
  representations in the same ecosystem.
- `unassessed`: applicability or the revision/feature envelope still needs review.
  Uncertainty is not coverage and cannot close the inventory.

Gap kinds distinguish `missing_case`, `missing_assertion`, `missing_metric`,
`missing_review` and `consumer_side`. A producer that cannot read an input and a
consumer that cannot score a field are separate capability limitations. Neither
is silently converted to a matching result.

For example, SwiftPM pins do not encode dependency adjacency; a different
resolved input could. A Go root's go.mod does not contain every dependency
module's requirements, but its direct/indirect declarations can be checked.
Maven dependency-tree JSON can supply edges absent from a plain POM inventory.
NuGet source configuration is not per-package feed provenance; installation
metadata can provide additional evidence. These distinctions should determine
the test, rather than adding empty edge or origin arrays to obtain a pass.

## Conditions for moving from proactive expansion to maintenance

Freeze and review an explicit evaluation scope, then require all of the following:

1. **Input baseline:** each scoped revision, protocol, representation and relevant
   placement has a baseline. A family name alone does not satisfy this condition.
2. **Specification analysis:** enumerate major identity, dependency selection,
   source and uncertainty rules from authoritative specifications. Record the
   references and review the validity of minimized input metadata independently
   of every producer. Mark inventory review complete only after this work.
3. **Contextual negatives:** check principal confounders such as roots versus
   external packages, configuration versus inventory, local versus registry
   identity and installed versus declared state. Precision on one closed
   coordinate set does not cover all these boundaries.
4. **Available fields:** assert relevant fields that the scoped input can supply.
   Separate unknown evidence from a missing expectation or missing metric.
   Directness, PURLs, conditions, hashes, licenses and serialization cannot be
   credited from name/version equality.
5. **Interactions:** identify combinations that can change identity, source,
   selection or placement; test their joint relationships in the same scoped
   population. Separate single-axis cases do not establish their interaction.
   Start with the named pairs in the plan, then review further pairs from the
   specifications and observed implementation boundaries.
6. **Remaining scope:** no required applicable item remains a gap or unassessed.
   Non-applicability and exclusions need a written rationale. Changing the scope
   is a reviewable policy change, not a way to silently remove an inconvenient
   requirement. Corpus closure does not close consumer-specific obligations.

The validator checks links to actual metrics, non-empty positive oracles,
family assignments and same-population interaction references. It computes
whether recorded corpus requirements are closed. It cannot prove that the
inventory is exhaustive or that a semantic review was performed correctly.
Consequently, no aggregate requirement percentage or statistical project-level
accuracy is inferred from this inventory.

## Keep the inventory alive

When adding an authored case, assign it to a family and map the actual
expectations to relevant requirements. A field present only in input or native
output earns no assertion credit. Positive origins require a non-empty source
expectation; empty origin arrays remain useful negative checks. Graph coverage
requires a non-empty edge expectation. Update the plan when specifications or
the intended scope change, not only after a user reports a bug.

Run `python3 tools/render_coverage.py` after editing the data, then the normal
validator and tests. CI rejects unknown references, unsupported credits and stale
rendered documentation. No scanner or target program is run by these commands.
