#!/usr/bin/env node
// Condense Claude Code transcripts (~/.claude/projects/*/*.jsonl) into what matters for learning:
// user prompts (incl. mid-turn messages), tool errors/denials, and Claude's reply text, newest-since-last-run only.
// Usage: node digest.mjs [--all] [--since ISO] [--project <dir-name>] [--commit]
//   default since = last committed run (state file); --commit records now as the new watermark.
import fs from 'node:fs'; import path from 'node:path'; import os from 'node:os';

const args = process.argv.slice(2), flag = f => args.includes(f), opt = f => { const i = args.indexOf(f); return i >= 0 ? args[i + 1] : undefined; };
const root = path.join(os.homedir(), '.claude', 'projects');
const stateFile = path.join(os.homedir(), '.claude', 'learn-state.json');
const state = fs.existsSync(stateFile) ? JSON.parse(fs.readFileSync(stateFile, 'utf8')) : {};

if (flag('--commit')) { fs.writeFileSync(stateFile, JSON.stringify({ since: opt('--until') || new Date().toISOString() })); console.log('watermark saved'); process.exit(0); }

const until = new Date().toISOString();
const since = flag('--all') ? '' : (opt('--since') || state.since || '');
const MAX = 400, cut = s => (s.length > MAX ? s.slice(0, MAX) + ' …' : s).replace(/\s+/g, ' ').trim();
const text = c => typeof c === 'string' ? c : Array.isArray(c) ? c.filter(p => p.type === 'text').map(p => p.text).join('\n') : '';
// Injected context, not the user's own words.
const noise = s => !s || /^\s*(<|# Claude in Chrome|Caveat:|\[Request interrupted)/.test(s);

const projects = opt('--project') ? [opt('--project')] : fs.readdirSync(root).filter(d => fs.statSync(path.join(root, d)).isDirectory());
const out = [];
for (const p of projects) {
  for (const f of fs.readdirSync(path.join(root, p)).filter(f => f.endsWith('.jsonl'))) {
    const fp = path.join(root, p, f);
    if (since && fs.statSync(fp).mtime.toISOString() <= since) continue;
    const lines = [], seen = new Set();
    const user = (tag, t) => { const k = cut(t); if (!seen.has(k)) { seen.add(k); lines.push(tag + k); } };
    for (const l of fs.readFileSync(fp, 'utf8').split('\n')) {
      let o; try { o = JSON.parse(l); } catch { continue; }
      if (o.isSidechain || o.isMeta || (since && o.timestamp && o.timestamp <= since) || (o.timestamp && o.timestamp > until)) continue;
      if (o.type === 'queue-operation' && o.operation === 'enqueue' && !noise(o.content)) user('USER: ', o.content);
      else if (o.type === 'user') {
        const c = o.message?.content, t = text(c);
        if (!noise(t)) user('USER: ', t);
        if (Array.isArray(c)) for (const r of c) if (r.type === 'tool_result' && r.is_error) lines.push('  TOOL-ERROR: ' + cut(text(r.content)));
      } else if (o.type === 'assistant') {
        const t = text(o.message?.content); if (t.trim()) lines.push('  CLAUDE: ' + cut(t).slice(0, 200));
      }
    }
    if (lines.some(l => l.startsWith('USER'))) out.push(`\n=== ${p} / ${f} ===\n` + lines.join('\n'));
  }
}
console.log(`# digest since ${since || 'beginning'} until=${until} — ${out.length} session(s)` + out.join('\n'));
