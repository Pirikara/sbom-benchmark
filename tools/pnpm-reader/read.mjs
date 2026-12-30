// Read lock data only. No project configuration, hooks or installs.
import { dirname, posix } from 'node:path'
import { parse, refToRelative, removeSuffix } from '@pnpm/deps.path'
import { convertToLockfileObject, readWantedLockfileFile } from '@pnpm/lockfile.fs'

const scopes = { dependencies: 'prod', devDependencies: 'dev', optionalDependencies: 'optional' }

async function read(file) {
  const data = await readWantedLockfileFile(dirname(file), { ignoreIncompatible: false })
  if (data?.lockfileVersion === '6.0') return null // v6 has no snapshots table
  if (data?.lockfileVersion !== '9.0') throw new Error('Expected a v9 lock')
  const { packages, importers } = convertToLockfileObject(data)
  const records = []
  const edges = []
  const roots = []

  function target(alias, ref) {
    const key = refToRelative(ref, alias)
    if (!key || !Object.hasOwn(packages, key)) throw new Error(`Missing snapshot for ${alias}: ${ref}`)
    return key
  }

  for (const [key, snapshot] of Object.entries(packages)) {
    // Strip the peer suffix only for the shared metadata. Links use the full key.
    const { name, version } = parse(key)
    if (!name || !version || !Object.hasOwn(data.packages ?? {}, removeSuffix(key))) {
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
  return { records, edges, roots, links: [...links] }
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
