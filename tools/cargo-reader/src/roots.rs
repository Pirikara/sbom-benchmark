//! Match potential declarations against each local project's own lock edges.
use cargo_lock::{Dependency, Lockfile};
use cargo_toml::{AbstractFilesystem, Manifest, SemVer};
use std::collections::{BTreeMap, BTreeSet, HashSet};
use std::error::Error;
use std::fs;
use std::path::Path;

type Roots = BTreeSet<(usize, String)>;
type Coordinates = BTreeSet<(String, SemVer)>;

pub struct Declarations {
    pub roots: Option<Roots>,
    pub exclusions: Option<Coordinates>,
}

// Allow cargo_toml to inherit workspace dependencies without filesystem discovery.
struct ManifestOnly;
impl AbstractFilesystem for ManifestOnly {
    fn file_names_in(&self, _: &str) -> std::io::Result<HashSet<Box<str>>> {
        Ok(HashSet::new())
    }
}

fn projects(path: &Path, root: Manifest) -> Result<Vec<Manifest>, Box<dyn Error>> {
    let Some(workspace) = &root.workspace else {
        return Ok(vec![root]);
    };
    if root.package.is_some() || !workspace.exclude.is_empty() {
        return Err("expected a virtual workspace with explicit members".into());
    }
    let mut projects = Vec::new();
    for member in &workspace.members {
        // Only literal child directories occur in these fixtures.
        if Path::new(member).file_name() != Some(member.as_ref()) {
            return Err(format!("unsupported member {member}").into());
        }
        let file = path.with_file_name(member).join("Cargo.toml");
        let mut manifest = Manifest::from_slice(&fs::read(file)?)?;
        manifest.complete_from_abstract_filesystem(ManifestOnly, Some((&root, path)))?;
        projects.push(manifest);
    }
    Ok(projects)
}

fn workspace_exclusions(root: &Manifest, lock: &Lockfile) -> Option<Coordinates> {
    let workspace = root.workspace.as_ref()?;
    let mut exclusions = None;
    for (key, dep) in &workspace.dependencies {
        let Ok(req) = dep.try_req() else {
            continue;
        };
        if !dep.is_crates_io() || dep.optional() {
            continue;
        }
        // The full version parser rejects partial pins and multiple comparators.
        let exact = req
            .to_string()
            .strip_prefix('=')
            .and_then(|v| SemVer::parse(v).ok());
        let Some(version) = exact else {
            continue;
        };
        let candidates = exclusions.get_or_insert_with(BTreeSet::new);
        let name = dep.package().unwrap_or(key);
        if !lock
            .packages
            .iter()
            .any(|p| p.name.as_str() == name && req.matches(&p.version))
        {
            candidates.insert((name.to_owned(), version));
        }
    }
    exclusions
}

pub fn read(
    path: &Path,
    lock: &Lockfile,
    ids: &BTreeMap<Dependency, usize>,
) -> Result<Declarations, Box<dyn Error>> {
    if !path.try_exists()? {
        return Ok(Declarations {
            roots: None,
            exclusions: None,
        });
    }
    let root = Manifest::from_slice(&fs::read(path)?)?;
    let mut exclusions = workspace_exclusions(&root, lock);
    let projects = projects(path, root)?;
    let mut locals: BTreeMap<_, _> = lock
        .packages
        .iter()
        .filter(|p| p.source.is_none())
        .map(|p| ((p.name.as_str(), &p.version), p))
        .collect();
    let mut roots = Roots::new();
    for manifest in &projects {
        let pkg = manifest.package.as_ref().ok_or("missing member package")?;
        let project = locals
            .remove(&(pkg.name.as_str(), pkg.version.get()?))
            .ok_or_else(|| format!("missing or repeated local project {}", pkg.name))?;
        if !manifest.build_dependencies.is_empty()
            || !manifest.dev_dependencies.is_empty()
            || manifest
                .target
                .values()
                .any(|t| !t.build_dependencies.is_empty() || !t.dev_dependencies.is_empty())
        {
            return Err("unsupported build or development dependencies".into());
        }
        let mut matched = BTreeSet::new();
        let groups = std::iter::once((None, &manifest.dependencies)).chain(
            manifest
                .target
                .iter()
                .map(|(target, t)| (Some(target), &t.dependencies)),
        );
        for (target, group) in groups {
            for (alias, dep) in group {
                let name = dep.package().unwrap_or(alias);
                let req = dep.try_req()?;
                if let Some(candidates) = &mut exclusions {
                    candidates.retain(|(n, v)| n != name || !req.matches(v));
                }
                let mut candidates = project.dependencies.iter().filter(|d| {
                    d.source.is_some() && d.name.as_str() == name && req.matches(&d.version)
                });
                let (Some(locked), None) = (candidates.next(), candidates.next()) else {
                    return Err(format!(
                        "expected one locked target for {}: {alias} ({name} {req})",
                        pkg.name
                    )
                    .into());
                };
                let scope = match (target, dep.optional()) {
                    (None, false) => "normal".to_owned(),
                    (None, true) => "optional".to_owned(),
                    (Some(cfg), false) => format!("target={cfg}"),
                    (Some(_), true) => return Err("unsupported optional target condition".into()),
                };
                matched.insert(locked);
                roots.insert((*ids.get(locked).ok_or("missing locked package")?, scope));
            }
        }
        if matched.len() != project.dependencies.len() {
            return Err(format!("unmatched lock edge for {}", pkg.name).into());
        }
    }
    if !locals.is_empty() {
        return Err("local lock project without a manifest".into());
    }
    Ok(Declarations {
        roots: Some(roots),
        exclusions,
    })
}
