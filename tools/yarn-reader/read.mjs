// Inspect the stored project only. Never install, fetch, apply patches or load project plugins.
import { existsSync } from 'node:fs'
import { readFile } from 'node:fs/promises'
import { dirname, join } from 'node:path'
import { Configuration, LinkType, Project, structUtils } from '@yarnpkg/core'
import { parseSyml } from '@yarnpkg/parsers'

async function read(file) {
  const dir = dirname(file)
  const config = Configuration.create(dir, dir)
  const { project } = await Project.find(config, dir)
  const { originalPackages, storedResolutions, topLevelWorkspace } = project

  // Yarn maps each descriptor to its resolved locator. Retain the original
  // (possibly grouped) key as the one source record for that locator.
  const keys = new Map()
  const lock = parseSyml(await readFile(file, 'utf8'))
  if (!['8', '10'].includes(String(lock.__metadata?.version))) throw new Error('Unsupported lock format')
  for (const [key, entry] of Object.entries(lock)) {
    if (key === '__metadata') continue
    const { locatorHash } = structUtils.parseLocator(entry.resolution, true)
    if (keys.has(locatorHash)) throw new Error(`Repeated locator ${entry.resolution}`)
    for (const selector of key.split(/ *, */)) {
      const { descriptorHash } = structUtils.parseDescriptor(selector, true)
      if (storedResolutions.get(descriptorHash) !== locatorHash) {
        throw new Error(`Conflicting resolutions for ${selector}`)
      }
    }
    keys.set(locatorHash, key)
  }

  const overrides = new Map()
  for (const { pattern, reference } of topLevelWorkspace.manifest.resolutions) {
    if (pattern.from || pattern.descriptor.description) throw new Error('Expected a name-only resolution')
    overrides.set(pattern.descriptor.fullName, reference)
  }

  function target(parent, dep) {
    const override = overrides.get(structUtils.stringifyIdent(dep))
    if (override) dep = config.normalizeDependency(structUtils.makeDescriptor(dep, override))
    if (dep.range.startsWith('patch:')) {
      dep = structUtils.bindDescriptor(dep, { locator: structUtils.stringifyLocator(parent) })
    }
    const pkg = originalPackages.get(storedResolutions.get(dep.descriptorHash))
    if (pkg?.linkType !== LinkType.HARD) {
      throw new Error(`Expected a locked external target for ${structUtils.stringifyDescriptor(dep)}`)
    }
    return pkg
  }

  const reachable = new Set()
  const roots = []
  if (!existsSync(join(dir, 'package.json'))) {
    // Standalone locks supply an inventory without application roots.
    for (const pkg of originalPackages.values()) if (pkg.linkType === LinkType.HARD) reachable.add(pkg)
  } else {
    for (const { manifest, anchoredLocator } of project.workspaces) {
      if (manifest.errors.length) throw manifest.errors[0]
      const workspace = originalPackages.get(anchoredLocator.locatorHash)
      if (workspace?.linkType !== LinkType.SOFT) throw new Error('Missing locked workspace')
      const pending = new Map(workspace.dependencies)
      for (const [deps, scope] of [[manifest.dependencies, 'prod'], [manifest.devDependencies, 'dev']]) {
        for (const dep of deps.values()) {
          const locked = pending.get(dep.identHash)
          if (locked?.descriptorHash !== config.normalizeDependency(dep).descriptorHash) {
            throw new Error(`Manifest and lock disagree on ${structUtils.stringifyDescriptor(dep)}`)
          }
          pending.delete(dep.identHash)
          const name = structUtils.stringifyIdent(dep)
          const optional = manifest.dependenciesMeta.get(name)?.get(null)?.optional
          if (Boolean(optional) !== Boolean(workspace.dependenciesMeta.get(name)?.get(null)?.optional)) {
            throw new Error(`Manifest and lock disagree on optional dependency ${name}`)
          }
          const pkg = target(workspace, locked)
          reachable.add(pkg)
          roots.push([keys.get(pkg.locatorHash), optional ? 'optional' : scope])
        }
      }
      if (pending.size) throw new Error('Unmatched workspace dependencies in lock')
    }
  }

  // Set iteration also visits newly added targets, once per locator.
  const records = []
  const edges = []
  for (const pkg of reachable) {
    const key = keys.get(pkg.locatorHash)
    const url = /^https?:\/\//.test(pkg.reference) ? pkg.reference : null
    if (!url && !/^(npm|patch):/.test(pkg.reference)) throw new Error(`Unsupported source for ${key}`)
    records.push([key, structUtils.stringifyIdent(pkg), pkg.version, url])
    for (const dep of pkg.dependencies.values()) {
      const child = target(pkg, dep)
      reachable.add(child)
      edges.push([key, keys.get(child.locatorHash)])
    }
  }
  return { records, roots, edges }
}

const result = {}
for (const file of process.argv.slice(2)) {
  try {
    result[file] = await read(file)
  } catch (error) {
    throw new Error(`${file}: ${error.message}`, { cause: error })
  }
}
process.stdout.write(JSON.stringify(result))
