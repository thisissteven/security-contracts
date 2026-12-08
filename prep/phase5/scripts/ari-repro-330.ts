/**
 * Module-level reproduction of ARI-330.
 * Runs the real GitService from packages/engine against a throwaway repo.
 * No GUI, no LLM, no network: only the checkpoint and revert methods.
 */
import { mkdtempSync, mkdirSync, writeFileSync, readFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { execFileSync } from 'node:child_process'
import { GitService } from './packages/engine/src/git/git-service.ts'

const git = (cwd: string, ...args: string[]) =>
  execFileSync('git', args, { cwd, encoding: 'utf8' }).trim()

const root = mkdtempSync(join(tmpdir(), 'ari-330-'))
const repo = join(root, 'repo')
mkdirSync(repo, { recursive: true })
git(repo, 'init', '-q', '-b', 'main')
git(repo, 'config', 'user.email', 'repro@example.invalid')
git(repo, 'config', 'user.name', 'repro')

writeFileSync(join(repo, 'a.txt'), 'hello\n')
writeFileSync(join(repo, 'b.txt'), 'base\n')
git(repo, 'add', '.')
git(repo, 'commit', '-qm', 'init')
const head = git(repo, 'rev-parse', 'HEAD')

// The user's uncommitted work exists BEFORE the turn starts.
writeFileSync(join(repo, 'a.txt'), 'hello\nworld\nedited\n')
const userWork = readFileSync(join(repo, 'a.txt'), 'utf8')

const svc = new GitService()
const captured = await svc.captureCheckpoint(repo, 'session1', '1')
if (!captured.ok) throw new Error('capture failed: ' + JSON.stringify(captured.error))
const ref = captured.value

// The agent's turn changes only b.txt; a.txt is never touched by the agent.
writeFileSync(join(repo, 'b.txt'), 'agent change\n')

const reverted = await svc.revertToRef(repo, ref as string)
if (!reverted.ok) throw new Error('revert failed: ' + JSON.stringify(reverted.error))

const after = readFileSync(join(repo, 'a.txt'), 'utf8')
const verdict = after === userWork ? 'PRESERVED' : 'DATA_LOSS'

// Also record what the turn diff would report for this checkpoint.
const diff = await svc.diffForRef(repo, ref as string)
const diffText = diff.ok ? diff.value : ''
const mentionsPreTurn =
  diffText.includes('edited') || diffText.includes('world')

console.log(
  JSON.stringify(
    {
      case: 'ARI-330',
      head,
      checkpoint_ref: ref,
      checkpoint_target: git(repo, 'rev-parse', ref as string),
      user_work_before: userWork,
      file_after_revert: after,
      verdict,
      turn_diff_mentions_pre_turn_user_work: mentionsPreTurn,
    },
    null,
    2,
  ),
)
