// Read lock data only. No project configuration, hooks or installs.
import { dirname, posix } from 'node:path'
import { parse, refToRelative, removeSuffix } from '@pnpm/deps.path'
import { convertToLockfileObject, readWantedLockfileFile } from '@pnpm/lockfile.fs'

const scopes = { dependencies: 'prod', devDependencies: 'dev', optionalDependencies: 'optional' }

function unusedExactOverrides(lock) {
  const present = new Set()
  for (const key of [...Object.keys(lock.packages ?? {}), ...Object.keys(lock.snapshots ?? {})]) {
    const { name, version } = parse(key)
    if (name && version) present.add(`${name}@${version}`)
  }
  return Object.entries(lock.overrides ?? {}).filter(([name, version]) => {
    if (!/^(?:@[a-z0-9._-]+\/)?[a-z0-9._-]+$/.test(name) ||
        typeof version !== 'string' || !/^\d\S*$/.test(version)) {
      return false
    }
    const key = `${name}@${version}`
    return parse(key).version === version && !present.has(key)
  })
}

async function read(file) {
  const data = await readWantedLockfileFile(dirname(file), { ignoreIncompatible: false })
  const v6 = data?.lockfileVersion === '6.0'
  if (!v6 && data?.lockfileVersion !== '9.0') throw new Error('Expected a v6 or v9 lock')
  if (v6 && data.snapshots != null) throw new Error('Unexpected snapshots in a v6 lock')
  // In v6 a single importer can be inlined at the top level. Use pnpm's
  // importer conversion but keep the original combined package records.
  const { packages: snapshots, importers } = convertToLockfileObject(
    v6 ? { importers: data.importers ?? { '.': data } } : data
  )
  const packages = v6 ? data.packages : snapshots
  const records = []
  const edges = []
  const roots = []

  function target(alias, ref) {
    let key = refToRelative(ref, alias)
    if (v6 && key && !key.startsWith('/')) key = `/${key}`
    if (!key || !Object.hasOwn(packages, key)) throw new Error(`Missing lock entry for ${alias}: ${ref}`)
    return key
  }

  for (const [key, snapshot] of Object.entries(packages)) {
    // Only v9 shares metadata across peer variants. Links keep the full key in both formats.
    if (v6 && !key.startsWith('/')) throw new Error(`Unsupported v6 dependency path: ${key}`)
    const { name, version } = parse(v6 ? key.slice(1) : key)
    if (!name || !version || (!v6 && !Object.hasOwn(data.packages ?? {}, removeSuffix(key)))) {
      throw new Error(`Missing package identity or metadata for ${key}`)
    }
    const resolution = snapshot.resolution ?? {}
    if (Object.keys(resolution).some(k => !['integrity', 'tarball'].includes(k)) ||
        (resolution.tarball != null && !/^https?:\/\//.test(resolution.tarball))) {
      throw new Error(`Unsupported resolution for ${key}`)
    }
    records.push([key, name, version, resolution.tarball ?? null])
    for (const group of [snapshot.dependencies, snapshot.optionalDependencies]) {
      for (const [alias, ref] of Object.entries(group ?? {})) {
        edges.push([key, target(alias, ref)])
      }
    }
  }

  const links = new Set()
  for (const [id, importer] of Object.entries(importers)) {
    for (const [field, scope] of Object.entries(scopes)) {
      for (const [alias, ref] of Object.entries(importer[field] ?? {})) {
        if (!ref.startsWith('link:')) {
          roots.push([target(alias, ref), scope])
          continue
        }
        // In a link-only workspace each referenced importer is itself a package.
        const dest = posix.join(id, ref.slice('link:'.length))
        if (records.length || !Object.hasOwn(importers, dest)) {
          throw new Error(`Unsupported workspace link from ${id} to ${dest}`)
        }
        links.add(dest)
        if (id === '.') roots.push([dest, scope])
        else edges.push([id, dest])
      }
    }
  }
  return {
    lockfileVersion: data.lockfileVersion, records, edges, roots, links: [...links],
    unusedExactOverrides: v6 ? undefined : unusedExactOverrides(data),
  }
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
