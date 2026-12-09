import test from 'node:test'
import assert from 'node:assert/strict'
import { spawnSync } from 'node:child_process'
import { copyFile, mkdtemp, mkdir, writeFile, readFile, rm } from 'node:fs/promises'
import { fileURLToPath, pathToFileURL } from 'node:url'
import { tmpdir } from 'node:os'
import { join } from 'node:path'

test('standalone package includes static and public assets', async () => {
  const cwd = await mkdtemp(join(tmpdir(), 'nexus package Ω '))
  try {
    for (const dir of ['.next/static', '.next/standalone', 'public']) await mkdir(join(cwd, dir), {recursive:true})
    for (const dir of ['.next/static', 'public']) await writeFile(join(cwd, dir, 'fixture.txt'), dir)
    const helper = pathToFileURL(join(cwd, 'package-standalone.mjs'))
    await copyFile(new URL('../scripts/package-standalone.mjs', import.meta.url), helper)
    const result = spawnSync(process.execPath, [fileURLToPath(helper)], {cwd,encoding:'utf8'})
    assert.equal(result.status, 0, result.stderr)
    for (const dir of ['.next/static', 'public']) assert.equal(await readFile(join(cwd,'.next/standalone',dir,'fixture.txt'),'utf8'), dir)
  } finally { await rm(cwd, {recursive:true,force:true}) }
})

test('root ignore rules protect local secrets, database files and build outputs', () => {
  const ignored = ['.env', 'client/.env.local', 'db/test.db-wal', 'db/test.db', '.next/server.js',
    'client/dist/index.html', 'node_modules/pkg/index.js', 'server/Nexus.Api/obj/test.json']
  for (const file of ignored) {
    assert.equal(spawnSync('git', ['check-ignore', '--no-index', '--quiet', '--', file]).status, 0, file)
  }
  for (const file of ['.env.example', 'tests/packaging.test.mjs']) {
    assert.equal(spawnSync('git', ['check-ignore', '--no-index', '--quiet', '--', file]).status, 1, file)
  }
})
