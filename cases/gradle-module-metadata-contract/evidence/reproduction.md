# Publication and independent consumer check

Captured 2027-01-01 UTC with Gradle 9.4.1 and OpenJDK 17.0.19. The
[binary distribution](https://downloads.gradle.org/distributions/gradle-9.4.1-bin.zip)
matched the [published SHA-256](https://gradle.org/release-checksums/#9.4.1)
`2ab2958f2a1e51120c326cad6f385153bb11ee93b3c216c5fccebfdfbb7ec6cb`.

Run the script from the case directory with a local JDK 17 selected by
`JAVA_HOME` and the verified distribution unpacked.

```sh
scratch=$(mktemp -d)
sh evidence/reproduce.sh.txt /absolute/path/gradle-9.4.1/bin/gradle "$scratch"
cmp input/benchmark-library-1.0.0.module \
    "$scratch/repository/invalid/example/benchmark-library/1.0.0/benchmark-library-1.0.0.module"
```

The producer used built-in Gradle plugins to publish four first-party
synthetic Java libraries into a local Maven repository. The input is the
unchanged published metadata file for `benchmark-library`. The separate
consumer used that file repository with `gradleMetadata()` as the only
metadata source. Both builds ran with `--offline` and separate Gradle user
homes. The reported graph came from Gradle's `ResolutionResult` API.

[The capture](gradle-resolution.txt) contains the tool version and sorted
edges from three checks. The baseline compile classpath selects
`benchmark-api`. The baseline runtime classpath selects `benchmark-api`
and `benchmark-runtime`. Both baseline graphs omit `benchmark-constraint`,
even though a matching release is available in the local repository. The
control adds a versionless runtime dependency on that module. Gradle
selects `3.4.5` and identifies the publisher's edge to it as a constraint.
The variant in each observation is the selected target variant.

The benchmark grades the union of the two declared dependency sets with
their component-to-dependency edges. The control supplies evidence for the
constraint exclusion. Consumer roots, resolved variant membership, and
the published file references are outside the scored scope.
