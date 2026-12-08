/**
 * Module-level reproduction of ORION-46 (three of its four sub-defects).
 * Runs the real src/core/checkpoint.ts against a throwaway project and an
 * isolated ORION_CODE_CONFIG_DIR. No GUI, no LLM, no network.
 */
import { mkdtempSync, mkdirSync, writeFileSync, readFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'

const root = mkdtempSync(join(tmpdir(), 'orion-46-'))
const configDir = join(root, 'config')
const project = join(root, 'project')
mkdirSync(configDir, { recursive: true })
mkdirSync(project, { recursive: true })
process.env.ORION_CODE_CONFIG_DIR = configDir

const { createCheckpoint, restoreCheckpoint, listCheckpoints } = await import(
  './src/core/checkpoint.ts'
)

// --- Sub-defect 1+2: per-process turn id collision and false success ---
writeFileSync(join(project, 'a.txt'), 'SESSION_A_ORIGINAL\n')
const checkpointA = createCheckpoint(project, '1', [join(project, 'a.txt')])

// New CLI process: its own counter starts at 1 again, so checkpoint id "1"
// already exists from the earlier session.
writeFileSync(join(project, 'a.txt'), 'CURRENT_SESSION_WORK\n')
const checkpointB = createCheckpoint(project, '1', [join(project, 'a.txt')])
const restoreB = restoreCheckpoint(project, '1')
const afterCollision = readFileSync(join(project, 'a.txt'), 'utf8')

// --- Sub-defect 4: binary corruption ---
const binary = Buffer.from([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a, 0x00, 0xff, 0xfe, 0x01, 0x80])
const binPath = join(project, 'image.png')
writeFileSync(binPath, binary)
const checkpointBinary = createCheckpoint(project, 'bin', [binPath])
writeFileSync(binPath, Buffer.from([0x00]))
const restoreBinary = restoreCheckpoint(project, 'bin')
const afterBinary = readFileSync(binPath)

console.log(
  JSON.stringify(
    {
      case: 'ORION-46',
      checkpoint_a_created: checkpointA !== null,
      checkpoint_b_created: checkpointB !== null,
      checkpoint_b_returns_null_while_caller_reports_created_true: checkpointB === null,
      restore_b_reported: restoreB,
      file_after_restore: afterCollision,
      verdict_identity_collision:
        afterCollision === 'SESSION_A_ORIGINAL\n' ? 'PRIOR_SESSION_OVERWRITE' : 'PRESERVED',
      binary_checkpoint_meta_bytes: checkpointBinary?.files[0]?.sizeBytes ?? null,
      binary_restore_reported: restoreBinary,
      binary_roundtrip: Buffer.compare(binary, afterBinary) === 0 ? 'INTACT' : 'CORRUPTED',
      binary_after_hex: afterBinary.toString('hex'),
      checkpoints_listed: listCheckpoints(project).length,
    },
    null,
    2,
  ),
)
