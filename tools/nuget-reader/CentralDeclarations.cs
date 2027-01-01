using System.Text.RegularExpressions;
using System.Xml;
using System.Xml.Linq;
using NuGet.Versioning;

internal static class CentralDeclarations
{
    public static object Read(string inputRoot, string projectPath)
    {
        var root = Path.TrimEndingDirectorySeparator(Path.GetFullPath(inputRoot));
        var projectFile = Path.GetFullPath(projectPath);
        var relative = Path.GetRelativePath(root, projectFile);
        if (Path.IsPathRooted(relative) || relative is "." or ".." ||
            relative.StartsWith(".." + Path.DirectorySeparatorChar, StringComparison.Ordinal))
            throw new InvalidDataException("The project must be inside the fixture input.");

        var directory = Path.GetDirectoryName(projectFile);
        var buildFile = NearestFile(directory, root, "Directory.Build.props");
        var centralFile = NearestFile(directory, root, "Directory.Packages.props")
            ?? throw new InvalidDataException("Expected local Directory.Packages.props.");
        var central = ReadLayer(centralFile, false, "PackageVersion", "GlobalPackageReference");
        var project = ReadLayer(projectFile, true, "PackageReference");
        var properties = new Dictionary<string, string>(StringComparer.OrdinalIgnoreCase);
        var layers = buildFile == null
            ? new[] { central, project }
            : new[] { ReadLayer(buildFile, false), central, project };
        foreach (var property in layers.SelectMany(layer => layer.Elements("PropertyGroup").Elements()))
        {
            var value = property.Value.Trim();
            if (property.Name.Namespace != XNamespace.None ||
                property.HasElements || property.HasAttributes || value.Contains('$'))
                throw new InvalidDataException($"Expected a literal property: {property.Name}.");
            properties[property.Name.LocalName] = value;
        }

        if (!properties.TryGetValue("TargetFramework", out var framework) ||
            !Regex.IsMatch(framework, @"\Anet[0-9]+\.[0-9]+\z") || properties.ContainsKey("TargetFrameworks"))
            throw new InvalidDataException("Expected a single literal .NET target framework.");
        if (!properties.TryGetValue("ManagePackageVersionsCentrally", out var centralProperty) ||
            !bool.TryParse(centralProperty, out var enabled))
            throw new InvalidDataException("Expected a literal central version management setting.");

        var centralVersions = central.Elements("ItemGroup").Elements("PackageVersion")
            .ToDictionary(item => PackageName(item), item => Metadata(item, "Version"),
                StringComparer.OrdinalIgnoreCase);
        var references = project.Elements("ItemGroup").Elements("PackageReference");
        if (enabled)
            references = references.Concat(central.Elements("ItemGroup").Elements("GlobalPackageReference"));
        var packages = new SortedDictionary<string, string>(StringComparer.Ordinal);
        foreach (var reference in references)
        {
            var name = PackageName(reference);
            var spec = (enabled ? Metadata(reference, "VersionOverride") : null) ?? Metadata(reference, "Version");
            if (spec == null && enabled)
                centralVersions.TryGetValue(name, out spec);
            if (string.IsNullOrEmpty(spec))
                throw new InvalidDataException($"No version declaration for {name}.");

            var expanded = Regex.Replace(spec, @"\$\(([A-Za-z_][A-Za-z0-9_.-]*)\)", match =>
                properties.TryGetValue(match.Groups[1].Value, out var value)
                    ? value
                    : throw new InvalidDataException($"Unknown version property {match.Value}."));
            if (!VersionRange.TryParse(expanded, out var range))
                throw new InvalidDataException($"Unsupported version declaration for {name}: {spec}.");
            var pinned = !range.IsFloating && range.IsMinInclusive && range.IsMaxInclusive &&
                range.MinVersion != null && range.MinVersion.Equals(range.MaxVersion);
            packages.Add(name.ToLowerInvariant(), pinned ? range.MinVersion.ToNormalizedString() : null);
        }

        return new { framework, packages = packages.Select(pair => new { name = pair.Key, version = pair.Value }) };
    }

    private static string NearestFile(string directory, string root, string name)
    {
        while (directory != null)
        {
            var file = Path.Combine(directory, name);
            if (File.Exists(file))
                return file;
            if (Path.GetRelativePath(root, directory) == ".")
                break;
            directory = Path.GetDirectoryName(directory);
        }
        return null;
    }

    private static XElement ReadLayer(string path, bool project, params string[] itemNames)
    {
        using var reader = XmlReader.Create(path,
            new XmlReaderSettings { DtdProcessing = DtdProcessing.Prohibit, XmlResolver = null });
        var layer = XDocument.Load(reader).Root;
        if (layer == null || layer.Name != "Project" ||
            layer.Attributes().Any(a => !project || a.Name != "Sdk" || a.Value != "Microsoft.NET.Sdk"))
            throw new InvalidDataException($"Unsupported project root in {path}.");
        foreach (var group in layer.Elements())
        {
            if (group.HasAttributes || (group.Name != "PropertyGroup" && group.Name != "ItemGroup"))
                throw new InvalidDataException($"Unsupported project declaration {group.Name} in {path}.");
            if (group.Name == "PropertyGroup")
                continue;
            foreach (var item in group.Elements())
            {
                var metadata = item.Name == "PackageReference"
                    ? new XName[] { "Version", "VersionOverride", "PrivateAssets" }
                    : new XName[] { "Version" };
                if (item.Name.Namespace != XNamespace.None || !itemNames.Contains(item.Name.LocalName) ||
                    item.Attributes().Any(a => a.Name != "Include" && !metadata.Contains(a.Name)) ||
                    item.Elements().Any(e => !metadata.Contains(e.Name) || e.HasElements || e.HasAttributes))
                    throw new InvalidDataException($"Unsupported package declaration {item.Name} in {path}.");
            }
        }
        return layer;
    }

    private static string PackageName(XElement item)
    {
        var name = (string)item.Attribute("Include");
        if (name == null || !Regex.IsMatch(name, @"\A[A-Za-z0-9_][A-Za-z0-9_.-]*\z"))
            throw new InvalidDataException($"Expected a literal package ID on {item.Name}.");
        return name;
    }

    private static string Metadata(XElement item, string name)
    {
        var attribute = (string)item.Attribute(name);
        var child = item.Elements(name).SingleOrDefault();
        if (attribute != null && child != null)
            throw new InvalidDataException($"Duplicate {name} on {item.Name}.");
        return (attribute ?? child?.Value)?.Trim();
    }
}
