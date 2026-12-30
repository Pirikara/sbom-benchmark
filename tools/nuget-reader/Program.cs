using System.Text.Json;
using NuGet.ProjectModel;

// Read existing assets only. Never load the project or invoke a restore.
var format = new LockFileFormat();
var results = args.ToDictionary(path => path, path =>
{
    var file = format.Read(path);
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
});
Console.Write(JsonSerializer.Serialize(results));
