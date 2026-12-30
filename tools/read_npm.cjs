// Use the reader bundled with the selected npm, without reifying a dependency tree.
const path = require('node:path')
const Arborist = require(require.resolve('@npmcli/arborist', { paths: [process.argv[2]] }))
const npa = require(require.resolve('npm-package-arg', { paths: [process.argv[2]] }))
const semver = require(require.resolve('semver', { paths: [process.argv[2]] }))

function origin(resolved) {
  if (!resolved) return null
  const spec = npa(resolved)
  if (spec.type === 'remote') return ['download_url', spec.fetchSpec, null]
  if (spec.type === 'git' && spec.gitCommittish) return ['vcs', spec.fetchSpec, spec.gitCommittish]
  return null
}

function missingExact(edge) {
  if (edge.type !== 'prod' || edge.to || edge.error !== 'MISSING') return []
  const version = semver.valid(edge.spec)
  if (!version || version !== edge.spec.trim()) return []
  const spec = npa.resolve(edge.name, edge.spec)
  return spec.type === 'version' ? [{ name: spec.name, version, spec: edge.spec }] : []
}

async function readLocks(files) {
  const results = {}
  for (const file of files) {
    const reader = new Arborist({ path: path.dirname(file), offline: true, ignoreScripts: true })
    const tree = await reader.loadVirtual()
    if (path.resolve(tree.meta.filename) !== file) throw new Error('Unexpected lock source for ' + file)
    results[file] = [...tree.inventory.values()].filter(node => !node.isLink).map(node => ({
      location: node.location,
      name: node.packageName,
      version: node.version,
      normalizedVersion: semver.valid(node.version, { loose: true }),
      resolved: node.resolved,
      origin: origin(node.resolved),
      dependencies: [...node.edgesOut.values()]
        .filter(edge => edge.type !== 'workspace' && edge.to)
        .map(edge => ({ location: edge.to.target.location, type: edge.type })),
      missingExact: [...node.edgesOut.values()].flatMap(missingExact),
    }))
  }
  process.stdout.write(JSON.stringify(results))
}

readLocks(process.argv.slice(3)).catch(error => {
  console.error(error)
  process.exitCode = 1
})
