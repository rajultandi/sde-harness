#!/usr/bin/env node
// Turn a browser-harness recording into a narrated mp4:  node e2e/render.mjs <recording-dir> <out.mp4>
// Frames come from events.jsonl (one per helper call, each timestamped) and are held until the next one, so the video
// runs in real time. Each narration.jsonl line (written by e2e/narrate.mjs) is spoken with macOS `say`; a frame is held
// until the line spoken over it finishes, and lines never overlap, so the voice always matches the screen. Needs ffmpeg.
import { execFileSync } from "node:child_process";
import { existsSync, mkdirSync, mkdtempSync, readFileSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join, resolve } from "node:path";

const VOICE = "Daniel";
const TAIL = 1.5; // seconds the last frame stays up
const SAPI = "Add-Type -AssemblyName System.Speech; $s = New-Object System.Speech.Synthesis.SpeechSynthesizer; $s.SetOutputToWaveFile($env:SAY_OUT); $s.Speak($env:SAY_TEXT); $s.Dispose()";

const [rec, out] = process.argv.slice(2).map(p => p && resolve(p));
if (!rec || !out) {
  console.error("usage: node e2e/render.mjs <recording-dir> <out.mp4>");
  process.exit(2);
}
const jsonl = f => (existsSync(f) ? readFileSync(f, "utf8").split("\n").filter(Boolean).map(l => JSON.parse(l)) : []);
const seconds = f => Number(execFileSync("ffprobe", ["-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f], { encoding: "utf8" }));

const frames = jsonl(join(rec, "events.jsonl")).filter(e => e.frame);
if (!frames.length) {
  console.error(`no frames in ${rec}`);
  process.exit(1);
}
const tmp = mkdtempSync(join(tmpdir(), "e2e-render-"));
const lines = jsonl(join(rec, "narration.jsonl")).map((l, i) => {
  const aiff = join(tmp, `n${i}.aiff`);
  // Windows has no `say`: its built-in voice writes WAV data (ffmpeg reads it whatever the file is called)
  if (process.platform === "win32") execFileSync("powershell", ["-NoProfile", "-Command", SAPI], { env: { ...process.env, SAY_OUT: aiff, SAY_TEXT: l.text } });
  else execFileSync("say", ["-v", VOICE, "-o", aiff, l.text]);
  return { ts: l.ts, aiff, dur: seconds(aiff) };
});

// One pass: each frame starts at t and holds for its real gap, stretched so any line spoken over it finishes.
const timeline = [];
const placed = [];
let t = 0;
let voiceFreeAt = 0;
frames.forEach((f, i) => {
  const next = frames[i + 1]?.ts;
  let hold = next === undefined ? TAIL : next - f.ts;
  for (const l of lines.filter(l => l.ts >= f.ts && (next === undefined || l.ts < next))) {
    const start = Math.max(t + (l.ts - f.ts), voiceFreeAt);
    voiceFreeAt = start + l.dur;
    placed.push({ aiff: l.aiff, start });
    hold = Math.max(hold, voiceFreeAt - t);
  }
  timeline.push({ file: join(rec, f.frame), hold: Math.max(hold, 0.05) });
  t += timeline.at(-1).hold;
});

const list = join(tmp, "frames.txt");
writeFileSync(list, timeline.map(x => `file '${x.file}'\nduration ${x.hold.toFixed(3)}\n`).join("") + `file '${timeline.at(-1).file}'\n`);
const args = ["-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", list, ...placed.flatMap(p => ["-i", p.aiff])];
if (placed.length) {
  const delays = placed.map((p, i) => `[${i + 1}:a]adelay=${Math.round(p.start * 1000)}|${Math.round(p.start * 1000)}[a${i}];`).join("");
  const mix = `${delays}${placed.map((_, i) => `[a${i}]`).join("")}amix=inputs=${placed.length}:normalize=0[aout]`;
  args.push("-filter_complex", mix, "-map", "0:v", "-map", "[aout]", "-c:a", "aac");
}
args.push("-vf", "scale=trunc(iw/2)*2:trunc(ih/2)*2,format=yuv420p", "-r", "10", "-c:v", "libx264", out);
mkdirSync(dirname(out), { recursive: true });
execFileSync("ffmpeg", args, { stdio: "inherit" });
console.log(`${out} (${t.toFixed(1)}s, ${frames.length} frames, ${placed.length} spoken lines)`);
