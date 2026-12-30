//! Read supplied locks and manifests as data. Never invoke Cargo in a fixture directory.
mod roots;

use cargo_lock::{Dependency, Lockfile};
use serde_json::{json, Value};
use std::collections::BTreeMap;
use std::error::Error;

fn read(path: &str) -> Result<Value, Box<dyn Error>> {
    let lock = Lockfile::load(path)?;
    // Preserve the index in the unfiltered package array for record pointers.
    let mut ids = BTreeMap::new();
    for (index, package) in lock.packages.iter().enumerate() {
        if ids.insert(Dependency::from(package), index).is_some() {
            return Err("duplicate lock package identity".into());
        }
    }
    let mut records = Vec::new();
    for (index, package) in lock.packages.iter().enumerate() {
        let Some(source) = &package.source else {
            continue; // Local projects are outside the external package population.
        };
        let origin = if source.is_git() {
            json!(["vcs", source.url().as_str(), source.precise()])
        } else if source.is_registry() {
            json!(["declared_registry", source.url().as_str(), null])
        } else {
            return Err(format!("unsupported package source {source}").into());
        };
        let mut targets = Vec::new();
        for dep in &package.dependencies {
            // Compare full identities, including source for equal name/version pairs.
            let target = ids.get(dep).ok_or_else(|| format!("unresolved {dep}"))?;
            if dep.source.is_some() {
                targets.push(target);
            }
        }
        records.push(json!({
            "index": index, "name": package.name.as_str(), "version": package.version.to_string(),
            "origin": origin, "targets": targets
        }));
    }
    let declarations = roots::read(
        &std::path::Path::new(path).with_file_name("Cargo.toml"),
        &lock,
        &ids,
    )?;
    Ok(json!({
        "records": records,
        "roots": declarations.roots,
        "exclusions": declarations.exclusions
    }))
}

fn main() -> Result<(), Box<dyn Error>> {
    let mut files = BTreeMap::new();
    for path in std::env::args().skip(1) {
        let records = read(&path).map_err(|err| format!("{path}: {err}"))?;
        files.insert(path, records);
    }
    serde_json::to_writer(std::io::stdout(), &files)?;
    Ok(())
}
