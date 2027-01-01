// Inspect the v1 lockfile as data. No Yarn project initialization or resolution.
import { readFile } from 'node:fs/promises'
import { structUtils } from '@yarnpkg/core'
import { parseSyml } from '@yarnpkg/parsers'
import { classicRoots } from './read-classic-roots.mjs'

function source(selector, resolved) {
  if (resolved === undefined) return undefined
  if (typeof resolved !== 'string') throw new Error(`Invalid resolved locator for ${selector}`)
  const split = resolved.lastIndexOf('#')
  const locator = split < 0 ? resolved : resolved.slice(0, split)
  const fragment = split < 0 ? null : resolved.slice(split + 1)
  if (/^(git\+|git:\/\/|ssh:\/\/)/.test(locator) || /^https?:\/\/[^?#]+\.git$/.test(locator)) {
    return ['vcs', locator.replace(/^git\+/, ''), fragment || null]
  }
  if (/^https?:\/\//.test(resolved)) {
    // Yarn Classic appends the tarball SHA-1 to a download URL in older locks.
    return ['download_url', /^[\da-f]{40}$/i.test(fragment ?? '') ? locator : resolved, null]
  }
  throw new Error(`Unsupported resolved locator for ${selector}: ${resolved}`)
}

async function read(file) {
  const text = await readFile(file, 'utf8')
  if (!/^(?:#.*\r?\n)*?#\s+yarn\s+lockfile\s+v1\r?\n/.test(text)) {
    throw new Error('Expected a Yarn Classic v1 lock')
  }
  // The legacy grammar expands grouped keys and unquotes each selector.
  const lock = parseSyml(text)
  const selectors = new Map()
  const coordinates = new Map()
  const origins = new Map()
  const edges = new Map()
  for (const [selector, entry] of Object.entries(lock)) {
    const descriptor = structUtils.parseDescriptor(selector, true)
    const alias = descriptor.range.startsWith('npm:')
      ? structUtils.parseDescriptor(descriptor.range.slice(4))
      : null
    const aliasTarget = alias ? structUtils.stringifyIdent(alias) : undefined
    if (!entry || typeof entry.version !== 'string' || !entry.version) {
      throw new Error(`Missing locked version for ${selector}`)
    }
    if (entry.name !== undefined && (
      typeof entry.name !== 'string' ||
      (aliasTarget && entry.name !== aliasTarget)
    )) {
      throw new Error(`Conflicting package identity for ${selector}`)
    }
    const coordinate = [entry.name ?? aliasTarget ?? structUtils.stringifyIdent(descriptor), entry.version]
    selectors.set(selector, coordinate)
    coordinates.set(JSON.stringify(coordinate), coordinate)
    const origin = source(selector, entry.resolved)
    if (origin) {
      const record = [coordinate, origin]
      origins.set(JSON.stringify(record), record)
    }
  }

  const resolveSelector = (name, request) => selectors.get(`${name}@${request}`)
  for (const [selector, entry] of Object.entries(lock)) {
    const requests = [...Object.entries(entry.dependencies ?? {}), ...Object.entries(entry.optionalDependencies ?? {})]
    for (const [name, request] of requests) {
      if (typeof request !== 'string' || !request) throw new Error(`Invalid locked request for ${name}`)
      const target = resolveSelector(name, request)
      if (!target) throw new Error(`Missing exact selector ${name}@${request} requested by ${selector}`)
      const edge = [selectors.get(selector), target]
      edges.set(JSON.stringify(edge), edge)
    }
  }

  return {
    coordinates: [...coordinates.values()],
    edges: [...edges.values()],
    origins: [...origins.values()],
    scopes: await classicRoots(file, resolveSelector),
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
