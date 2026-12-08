/**
 * Module-level reproduction of QWEN-18334 (path-alias keying).
 * Runs the real FileHistoryService against a throwaway project, with an
 * isolated QWEN_HOME so no user state is touched. No CLI, no LLM, no network.
 */
import { mkdtempSync, mkdirSync, writeFileSync, readFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'

const root = mkdtempSync(join(tmpdir(), 'qwen-18334-'))
const project = join(root, 'project')
const storageDir = join(root, 'storage')
mkdirSync(project, { recursive: true })
mkdirSync(storageDir, { recursive: true })
process.env.QWEN_HOME = storageDir

const { FileHistoryService } = await import(
  './packages/core/src/services/fileHistoryService.ts'
)

const file = join(project, 'a.txt')
const alias = project.replace(/\\/g, '/') + '/a.txt' // same file, forward slashes
const svc = new FileHistoryService('sess-1', true, project)

writeFileSync(file, 'v0\n')
await svc.makeSnapshot('p0')

await svc.trackEdit(file)
writeFileSync(file, 'v1\n')
await svc.makeSnapshot('p1')

await svc.trackEdit(alias)
writeFileSync(file, 'v2\n')
await svc.makeSnapshot('p2')

const result = await svc.rewind('p0')
const after = readFileSync(file, 'utf8')
const verdict =
  after === 'v0\n' ? 'CORRECT' : after === 'v1\n' ? 'INTERMEDIATE_VERSION' : 'OTHER'

console.log(
  JSON.stringify(
    {
      case: 'QWEN-18334',
      file,
      alias,
      rewind_reported: result,
      content_after_rewind: after,
      verdict,
      tracked_keys_per_snapshot: svc.getSnapshots().map(s => Object.keys(s.trackedFileBackups)),
    },
    null,
    2,
  ),
)
