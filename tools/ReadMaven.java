import java.nio.file.Files;
import java.nio.file.Path;
import org.apache.maven.model.Dependency;
import org.apache.maven.model.Parent;
import org.apache.maven.model.Repository;
import org.apache.maven.model.building.DefaultModelBuilderFactory;
import org.apache.maven.model.building.DefaultModelBuildingRequest;
import org.apache.maven.model.building.FileModelSource;
import org.apache.maven.model.building.ModelBuildingRequest;
import org.apache.maven.model.building.ModelSource2;
import org.apache.maven.model.resolution.ModelResolver;
import org.apache.maven.model.resolution.UnresolvableModelException;

// Read the effective direct declarations only. Never build projects or resolve artifacts.
@SuppressWarnings("deprecation")
class ReadMaven {
    private static class LocalPom extends FileModelSource {
        LocalPom(Path path) {
            super(path.toFile());
        }

        @Override
        public ModelSource2 getRelatedSource(String relativePath) {
            Path dir = getPomFile().toPath().getParent();
            if (dir.endsWith("input/app") && "../pom.xml".equals(relativePath)) {
                return new LocalPom(dir.getParent().resolve("pom.xml"));
            }
            return null;
        }
    }

    // Maven resolves relative parents itself. Only BOM imports from the declared
    // fixture repository may fall back to this resolver. There is no remote client.
    private static class LocalResolver implements ModelResolver {
        private final Path repo;
        private boolean registered;

        LocalResolver(Path repo) {
            this.repo = repo;
        }

        public void addRepository(Repository repository) {
            if ("fixture".equals(repository.getId()) && ("file://" + repo).equals(repository.getUrl())) {
                registered = true;
            }
        }

        public void addRepository(Repository repository, boolean replace) {
            addRepository(repository);
        }

        public ModelResolver newCopy() {
            LocalResolver copy = new LocalResolver(repo);
            copy.registered = registered;
            return copy;
        }

        public ModelSource2 resolveModel(Parent parent) throws UnresolvableModelException {
            throw new UnresolvableModelException("Expected a relative parent", parent.getGroupId(),
                                                 parent.getArtifactId(), parent.getVersion());
        }

        public ModelSource2 resolveModel(Dependency dep) throws UnresolvableModelException {
            return resolveModel(dep.getGroupId(), dep.getArtifactId(), dep.getVersion());
        }

        public ModelSource2 resolveModel(String group, String artifact, String version)
                throws UnresolvableModelException {
            Path pom = repo.resolve(group.replace('.', '/')).resolve(artifact).resolve(version)
                           .resolve(artifact + "-" + version + ".pom").normalize();
            if (!registered || !pom.startsWith(repo) || !Files.isRegularFile(pom)) {
                throw new UnresolvableModelException("Missing fixture BOM", group, artifact, version);
            }
            return new LocalPom(pom);
        }
    }

    public static void main(String[] args) throws Exception {
        var builder = new DefaultModelBuilderFactory().newInstance();
        for (String arg : args) {
            Path pom = Path.of(arg).toAbsolutePath();
            var request = new DefaultModelBuildingRequest()
                .setPomFile(pom.toFile())
                .setModelSource(new LocalPom(pom))
                .setModelResolver(new LocalResolver(pom.getParent().resolve("repo")))
                .setProcessPlugins(false)
                .setValidationLevel(ModelBuildingRequest.VALIDATION_LEVEL_MAVEN_3_0);
            var model = builder.build(request).getEffectiveModel();
            for (Dependency dep : model.getDependencies()) {
                System.out.println(String.join("\t", arg, dep.getGroupId() + ":" + dep.getArtifactId(),
                                               dep.getVersion(), dep.getScope()));
            }
        }
    }
}
