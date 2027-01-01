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
        var layersByPath = Directory.EnumerateFiles(root, "*", SearchOption.AllDirectories)
            .ToDictionary(path => path, path => Path.GetFileName(path) switch
            {
                "Directory.Build.props" => ReadLayer(path, false),
                "Directory.Packages.props" => ReadLayer(path, false, "PackageVersion", "GlobalPackageReference"),
                _ when path == projectFile => ReadLayer(path, true, "PackageReference"),
                _ => throw new InvalidDataException($"Unsupported central declaration input {path}.")
            });
        var central = layersByPath[centralFile];
        var project = layersByPath[projectFile];
        var properties = new Dictionary<string, string>(StringComparer.OrdinalIgnoreCase);
        var layers = buildFile == null
            ? new[] { central, project }
            : new[] { layersByPath[buildFile], central, project };
        foreach (var property in layers.SelectMany(layer => layer.Elements("PropertyGroup").Elements()))
            properties[property.Name.LocalName] = property.Value.Trim();

        if (!properties.TryGetValue("ManagePackageVersionsCentrally", out var centralProperty) ||
            !bool.TryParse(centralProperty, out var enabled))
            throw new InvalidDataException("Expected a literal central version management setting.");

        var hasSingleTarget = properties.TryGetValue("TargetFramework", out var singleTarget);
        var hasMultipleTargets = properties.TryGetValue("TargetFrameworks", out var multiTarget);
        if (hasSingleTarget == hasMultipleTargets)
            throw new InvalidDataException("Expected either TargetFramework or TargetFrameworks.");
        var frameworks = hasSingleTarget
            ? new[] { singleTarget }
            : multiTarget.Split(';', StringSplitOptions.TrimEntries);
        if (frameworks.Any(tfm => !Regex.IsMatch(tfm, @"\Anet[0-9]+\.[0-9]+\z")) ||
            frameworks.Distinct().Count() != frameworks.Length)
            throw new InvalidDataException("Expected distinct literal .NET target frameworks.");

        var targets = new List<object>();
        foreach (var framework in frameworks)
        {
            properties["TargetFramework"] = framework;
            targets.Add(ReadTarget(framework, central, project, properties, enabled));
        }
        // These validated item types declare either project roots or their version metadata.
        // The supplied layers contain no resolved package relationship or package source records.
        return new { targets, edges = Array.Empty<object>(), origins = Array.Empty<object>() };
    }

    private static object ReadTarget(string framework, XElement central, XElement project,
        IReadOnlyDictionary<string, string> properties, bool enabled)
    {
        var centralVersions = central.Elements("ItemGroup").Elements("PackageVersion")
            .Where(item => MatchesCondition(item, properties))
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

    private static readonly Regex ConditionToken = new(
        @"\G\s*(?:(?<operator>And\b|Or\b|[()])|'\$\((?<property>[A-Za-z_][A-Za-z0-9_.-]*)\)'\s*==\s*'(?<value>[A-Za-z0-9_.-]*)')",
        RegexOptions.IgnoreCase | RegexOptions.CultureInvariant);

    private static bool MatchesCondition(XElement item, IReadOnlyDictionary<string, string> properties)
    {
        var condition = (string)item.Attribute("Condition");
        if (condition == null)
            return true;

        var expression = condition.Trim();
        var tokens = ConditionToken.Matches(expression);
        if (tokens.Count == 0 || tokens[^1].Index + tokens[^1].Length != expression.Length)
            throw new InvalidDataException($"Unsupported central version condition: {condition}.");

        var position = 0;
        var matches = ReadOr();
        if (position != tokens.Count)
            throw new InvalidDataException($"Unexpected token in central version condition: {condition}.");
        return matches;

        bool Take(string op)
        {
            if (position == tokens.Count ||
                !string.Equals(tokens[position].Groups["operator"].Value, op, StringComparison.OrdinalIgnoreCase))
                return false;
            position++;
            return true;
        }

        bool ReadOr()
        {
            var value = ReadAnd();
            while (Take("Or"))
                value |= ReadAnd();
            return value;
        }

        bool ReadAnd()
        {
            var value = ReadTerm();
            while (Take("And"))
                value &= ReadTerm();
            return value;
        }

        bool ReadTerm()
        {
            if (Take("("))
            {
                var grouped = ReadOr();
                if (!Take(")"))
                    throw new InvalidDataException($"Unclosed group in central version condition: {condition}.");
                return grouped;
            }
            if (position == tokens.Count || !tokens[position].Groups["property"].Success)
                throw new InvalidDataException($"Expected a property comparison in condition: {condition}.");
            var token = tokens[position++];
            var name = token.Groups["property"].Value;
            if (!properties.TryGetValue(name, out var value))
                throw new InvalidDataException($"Unknown property {name} in condition: {condition}.");
            return string.Equals(value, token.Groups["value"].Value, StringComparison.OrdinalIgnoreCase);
        }
    }

    private static XElement ReadLayer(string path, bool project, params string[] itemNames)
    {
        using var reader = XmlReader.Create(path,
            new XmlReaderSettings { DtdProcessing = DtdProcessing.Prohibit, XmlResolver = null });
        var layer = XDocument.Load(reader).Root;
        if (layer == null || layer.Name != "Project" || HasDirectText(layer) ||
            layer.Attributes().Any(a => !project || a.Name != "Sdk" || a.Value != "Microsoft.NET.Sdk"))
            throw new InvalidDataException($"Unsupported project root in {path}.");
        foreach (var group in layer.Elements())
        {
            if (group.HasAttributes || HasDirectText(group) || (group.Name != "PropertyGroup" && group.Name != "ItemGroup"))
                throw new InvalidDataException($"Unsupported project declaration {group.Name} in {path}.");
            if (group.Name == "PropertyGroup")
            {
                foreach (var property in group.Elements())
                    if (property.Name.Namespace != XNamespace.None || property.HasElements ||
                        property.HasAttributes || property.Value.Contains('$'))
                        throw new InvalidDataException($"Expected a literal property: {property.Name}.");
                continue;
            }
            foreach (var item in group.Elements())
            {
                var metadata = item.Name == "PackageReference"
                    ? new XName[] { "Version", "VersionOverride", "PrivateAssets" }
                    : new XName[] { "Version" };
                var allowCondition = item.Name == "PackageVersion";
                if (item.Name.Namespace != XNamespace.None || !itemNames.Contains(item.Name.LocalName) || HasDirectText(item) ||
                    item.Attributes().Any(a => a.Name != "Include" &&
                        !(allowCondition && a.Name == "Condition") && !metadata.Contains(a.Name)) ||
                    item.Elements().Any(e => !metadata.Contains(e.Name) || e.HasElements || e.HasAttributes))
                    throw new InvalidDataException($"Unsupported package declaration {item.Name} in {path}.");
            }
        }
        return layer;
    }

    private static bool HasDirectText(XElement element) =>
        element.Nodes().OfType<XText>().Any(node => !string.IsNullOrWhiteSpace(node.Value));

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
