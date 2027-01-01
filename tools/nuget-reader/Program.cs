using System.Text.Json;
using NuGet.ProjectModel;

// Read restore metadata or literal central declarations without evaluating a project.
var results = args.FirstOrDefault() == "--central"
    ? ReadCentral(args[1..])
    : args.ToDictionary(path => path, path => Path.GetFileName(path) switch
    {
        "project.assets.json" => ReadAssets(path),
        "packages.lock.json" => ReadPackagesLock(path),
        _ => throw new InvalidDataException($"Unsupported NuGet input: {path}")
    });
Console.Write(JsonSerializer.Serialize(results));

static Dictionary<string, object> ReadCentral(string[] paths)
{
    if (paths.Length == 0 || paths.Length % 2 != 0)
        throw new ArgumentException("Expected pairs of input directories and project paths.");
    return paths.Chunk(2).ToDictionary(pair => pair[1], pair => CentralDeclarations.Read(pair[0], pair[1]));
}

static object ReadAssets(string path)
{
    var file = new LockFileFormat().Read(path);
    if (file.Version != 3 || file.Targets.Count == 0)
        throw new InvalidDataException($"Expected v3 assets with targets in {path}");

    return new
    {
        groups = file.ProjectFileDependencyGroups.ToDictionary(
            group => group.FrameworkName, group => group.Dependencies),
        targets = file.Targets.Select(target => new
        {
            framework = target.TargetFramework.GetShortFolderName(),
            rid = target.RuntimeIdentifier,
            libraries = target.Libraries.Select(lib => new
            {
                type = lib.Type,
                name = lib.Name,
                version = lib.Version.ToNormalizedString(),
                dependencies = lib.Dependencies.Select(dep => dep.Id)
            })
        })
    };
}

static object ReadPackagesLock(string path)
{
    var file = PackagesLockFileFormat.Read(path);
    if (file.Version is not (1 or 2) || file.Targets.Count == 0)
        throw new InvalidDataException($"Expected a v1 or v2 package lock with targets in {path}");

    return new
    {
        targets = file.Targets.Select(target => new
        {
            framework = target.TargetFramework.GetShortFolderName(),
            rid = target.RuntimeIdentifier,
            direct = target.Dependencies.Where(dep => dep.Type == PackageDependencyType.Direct)
                .Select(dep => dep.Id),
            libraries = target.Dependencies.Select(dep => new
            {
                type = dep.Type switch
                {
                    PackageDependencyType.Direct or PackageDependencyType.Transitive => "package",
                    PackageDependencyType.Project => "project",
                    _ => throw new InvalidDataException($"Unsupported dependency type {dep.Type} in {path}")
                },
                name = dep.Id,
                version = dep.ResolvedVersion?.ToNormalizedString(),
                dependencies = dep.Dependencies.Select(child => child.Id)
            })
        })
    };
}
