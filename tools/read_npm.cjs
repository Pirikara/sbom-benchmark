// Use the reader bundled with the selected npm, without reifying a dependency tree.
const path = require('node:path')
const Arborist = require(require.resolve('@npmcli/arborist', { paths: [process.argv[2]] }))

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
      resolved: node.resolved,
      dependencies: [...node.edgesOut.values()]
        .filter(edge => edge.type !== 'workspace' && edge.to)
        .map(edge => ({ location: edge.to.target.location, type: edge.type })),
    }))
  }
  process.stdout.write(JSON.stringify(results))
}

readLocks(process.argv.slice(3)).catch(error => {
  console.error(error)
  process.exitCode = 1
})
