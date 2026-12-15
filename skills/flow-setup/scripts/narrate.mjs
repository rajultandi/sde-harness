#!/usr/bin/env node
// Narrate the active browser-harness recording:  node e2e/narrate.mjs "Before: the menu reads Profile."
// Run it between browser-harness calls while a recording is active (start_recording survives across calls).
// It logs the line to the recording's narration.jsonl, which render.mjs speaks over the video, and shows it as a
// caption on the page so the next frame carries it (so captions need no ffmpeg text filters).
import { execFileSync } from "node:child_process";
import { appendFileSync, existsSync, readFileSync } from "node:fs";
import { homedir } from "node:os";
import { join } from "node:path";

const text = process.argv.slice(2).join(" ").trim();
if (!text) {
  console.error('usage: node e2e/narrate.mjs "<line to say>"');
  process.exit(2);
}

const workspace = process.env.BH_AGENT_WORKSPACE ?? join(process.env.BH_CONFIG_DIR ?? join(homedir(), ".config/browser-harness"), "agent-workspace");
const marker = join(workspace, "recordings", `.active-${process.env.BU_NAME ?? "default"}`);
if (!existsSync(marker)) {
  console.error("no active recording: call start_recording(...) in browser-harness first");
  process.exit(1);
}
const recording = readFileSync(marker, "utf8").trim();
appendFileSync(join(recording, "narration.jsonl"), JSON.stringify({ ts: Date.now() / 1000, text }) + "\n");

const caption = `(() => { let b = document.getElementById('__e2e_caption');
  if (!b) { b = document.createElement('div'); b.id = '__e2e_caption';
    b.style.cssText = 'position:fixed;left:50%;bottom:16px;transform:translateX(-50%);max-width:90%;background:rgba(0,0,0,.78);color:#fff;font:600 15px/1.35 system-ui;padding:8px 14px;border-radius:8px;z-index:2147483647;pointer-events:none';
    document.body.appendChild(b); }
  b.textContent = ${JSON.stringify(text)}; })()`;
execFileSync("browser-harness", { input: `js(${JSON.stringify(caption)})\n`, stdio: ["pipe", "ignore", "inherit"] });
