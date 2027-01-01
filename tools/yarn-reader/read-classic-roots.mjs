import { readFileSync, realpathSync } from 'node:fs'
import { createRequire } from 'node:module'
import { dirname, isAbsolute, join, relative, sep } from 'node:path'

const requireFromYarn = createRequire(import.meta.resolve('@yarnpkg/core'))
const { sync: globSync } = requireFromYarn('fast-glob')
const { satisfies } = requireFromYarn('semver')

const ROOT_SCOPES = [
  ['optionalDependencies', 'optional'],
  ['dependencies', 'prod'],
  ['devDependencies', 'dev'],
]

function readManifest(path) {
  const manifest = JSON.parse(readFileSync(path, 'utf8'))
  if (!manifest || typeof manifest !== 'object' || Array.isArray(manifest)) {
    throw new Error(`Expected a package manifest at ${path}`)
  }
  return manifest
}

function workspaceManifests(directory, root) {
  const patterns = Array.isArray(root.workspaces) ? root.workspaces : root.workspaces?.packages ?? []
  if (!Array.isArray(patterns)) throw new Error('Expected an array of Yarn Classic workspace patterns')
  const workspaces = new Map()
  if (!patterns.length) return workspaces
  if (!root.private) throw new Error('Yarn Classic workspaces require a private root')

  const files = new Set()
  for (const pattern of patterns) {
    if (typeof pattern !== 'string' || !pattern || isAbsolute(pattern) || pattern.split('/').includes('..')) {
      throw new Error('Expected a workspace pattern relative to the Yarn Classic project')
    }
    for (const path of globSync(`${pattern.replace(/\/+$/, '')}/package.json`, {
      cwd: directory,
      followSymbolicLinks: false,
      ignore: ['**/node_modules/**'],
    })) files.add(path)
  }
  for (const file of [...files].sort()) {
    const path = realpathSync(join(directory, file))
    const location = relative(directory, path)
    if (location === 'package.json') continue
    if (location === '..' || location.startsWith(`..${sep}`) || isAbsolute(location)) {
      throw new Error(`Workspace manifest is outside the Yarn Classic project: ${file}`)
    }
    const manifest = readManifest(path)
    if (typeof manifest.name !== 'string' || !manifest.name ||
        typeof manifest.version !== 'string' || !manifest.version) continue
    if (workspaces.has(manifest.name)) throw new Error(`Duplicate workspace ${manifest.name}`)
    workspaces.set(manifest.name, manifest)
  }
  return workspaces
}

function declaredRequests(manifest) {
  // Classic keeps the first scope and the first nontrivial range for each name.
  const requests = new Map()
  for (const [field, scope] of ROOT_SCOPES) {
    const dependencies = manifest[field] ?? {}
    if (typeof dependencies !== 'object' || Array.isArray(dependencies)) {
      throw new Error(`Expected a dependency map in ${field}`)
    }
    for (const [name, request] of Object.entries(dependencies)) {
      if (typeof request !== 'string') throw new Error(`Expected a literal dependency request for ${name}`)
      const previous = requests.get(name)
      if (!previous) {
        requests.set(name, { request, scope })
      } else if ((!previous.request || previous.request === '*') && request && request !== '*') {
        previous.request = request
      }
    }
  }
  return requests
}

export function classicRoots(lockPath, resolveSelector) {
  const directory = realpathSync(dirname(lockPath))
  let root
  try {
    root = readManifest(join(directory, 'package.json'))
  } catch (error) {
    if (error.code === 'ENOENT') return []
    throw error
  }

  const workspaces = workspaceManifests(directory, root)
  const roots = new Map()
  for (const manifest of [root, ...workspaces.values()]) {
    for (const [name, { request, scope }] of declaredRequests(manifest)) {
      const workspace = workspaces.get(name)
      // V1 uses plain semver matching with loose parsing and normal prerelease admission.
      if (workspace && satisfies(workspace.version, request || '*', { loose: true })) continue
      const coordinate = resolveSelector(name, request)
      if (!coordinate) throw new Error(`Missing Yarn Classic lock selector ${name}@${request}`)
      const entry = [coordinate, 'node', scope]
      roots.set(JSON.stringify(entry), entry)
    }
  }
  return [...roots.values()]
}
