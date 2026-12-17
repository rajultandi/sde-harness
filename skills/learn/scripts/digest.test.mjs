// Self-check: node digest.test.mjs — runs digest.mjs against a fake ~/.claude and asserts on the output.
import { execFileSync } from 'node:child_process'; import fs from 'node:fs'; import os from 'node:os'; import path from 'node:path'; import assert from 'node:assert';
const home = fs.mkdtempSync(path.join(os.tmpdir(), 'learn-')), dir = path.join(home, '.claude', 'projects', 'P');
fs.mkdirSync(dir, { recursive: true });
const rec = (o) => JSON.stringify(o);
fs.writeFileSync(path.join(dir, 's.jsonl'), [
  rec({ type: 'user', timestamp: '2026-01-01T00:00:00Z', message: { content: 'old prompt' } }),
  rec({ type: 'queue-operation', operation: 'enqueue', timestamp: '2026-02-01T00:00:00Z', content: 'no, use drive D' }),
  rec({ type: 'user', timestamp: '2026-02-01T00:00:01Z', message: { content: 'no, use drive D' } }),
  rec({ type: 'user', timestamp: '2026-02-01T00:00:02Z', message: { content: '<system-reminder>injected</system-reminder>' } }),
  rec({ type: 'user', timestamp: '2026-02-01T00:00:03Z', message: { content: [{ type: 'tool_result', is_error: true, content: 'Exit code 2 boom' }] } }),
  rec({ type: 'assistant', timestamp: '2026-02-01T00:00:04Z', message: { content: [{ type: 'text', text: 'Moved to D.' }] } }),
  rec({ type: 'user', isSidechain: true, timestamp: '2026-02-01T00:00:05Z', message: { content: 'subagent prompt' } }),
  'not json',
].join('\n'));
const env = { ...process.env, HOME: home, USERPROFILE: home };
const run = (...a) => execFileSync(process.execPath, [path.join(import.meta.dirname, 'digest.mjs'), ...a], { env, encoding: 'utf8' });
const out = run('--since', '2026-01-15T00:00:00Z');
assert.ok(!out.includes('old prompt'), 'respects --since');
assert.equal(out.split('no, use drive D').length - 1, 1, 'dedupes mid-turn copy');
assert.ok(!out.includes('injected') && !out.includes('subagent prompt'), 'drops injected + sidechain');
assert.ok(out.includes('TOOL-ERROR: Exit code 2 boom') && out.includes('CLAUDE: Moved to D.'), 'keeps errors + replies');
run('--commit', '--until', '2026-03-01T00:00:00Z');
assert.ok(run().includes('0 session(s)'), 'watermark skips seen sessions');
fs.rmSync(home, { recursive: true });
console.log('digest ok');
