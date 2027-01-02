# /// script
# dependencies = ["pillow"]
# ///
"""Record a narrated, captioned terminal demo:  uv run --no-project terminal_video.py demo.json

Only each part's `command` is ever visible. Setup goes in `env` (applied off screen); everything else worth
saying goes in `intro` (spoken while the command is typed) or `say` (spoken once its output is on screen).
Both become captions, word for word. Needs vhs, ffmpeg and a voice (macOS `say`, Windows built-in, espeak-ng).

demo.json, written next to the output evidence.mp4:
  {"parts": [
    {"env": {"API": "http://localhost:4001"}, "command": "thing get bad-id", "wait": 3,
     "intro": "On main, a malformed ID crashes the call.", "say": "The server answers with a 500."},
    {"env": {"API": "http://localhost:4002"}, "command": "thing get bad-id", "wait": 3,
     "say": "With the fix, the same call says not found. Valid IDs answer as before."}]}
A UI part has `"clip": "before.webm"`, a browser recording of the issue's steps, instead of `command`; its `say` starts
`wait` seconds into the clip, when the result is visible. Check frames of the "before" clip: does it show the bug?
`wait` is how many seconds the command needs before its output is complete. A top-level `"height"` (default 560)
fits the screen to the output, so a short one is not lost in an empty window. Too small, and the command scrolls
off once its output appears: look at a frame where both should be visible.
"""
import json
import os
import re
import shlex
import subprocess
import sys
from pathlib import Path

W, H, BAR, FONT, KEY, PAD = 1600, 560, 110, 28, 0.03, 50
# Never part of the issue: the viewer should not see these.
NOISE = re.compile(r"^\s*(#|(git|echo|printf|export|cd|clear|source|sleep|cat)\b|\./|(ba|z)?sh\b)|"
                   r"\b(pytest|jest|vitest|mvnw?|gradlew?)\b|\b(npm|pnpm|yarn|go|cargo|make) (run )?test\b")
SAPI = ("Add-Type -AssemblyName System.Speech; $s = New-Object System.Speech.Synthesis.SpeechSynthesizer;"
        " $s.SetOutputToWaveFile($env:SAY_OUT); $s.Speak($env:SAY_TEXT); $s.Dispose()")
CAPTION_FONTS = ["/System/Library/Fonts/Helvetica.ttc", "C:/Windows/Fonts/segoeui.ttf",
                 "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"]


def check(command: str) -> None:
    """Refuse what does not belong on screen, and commands too long for one line."""
    if NOISE.search(command):
        raise ValueError(f"not a command from the issue, narrate it instead: {command}")
    columns = int((W - 2 * PAD) / (FONT * 0.6)) - 2
    if len(command) > columns or "\n" in command:
        raise ValueError(f"must fit on one line of {columns} characters: {command}")


def quote(text: str) -> str:
    """vhs strings have no escapes, so pick a quote the text does not contain."""
    mark = next((q for q in "\"'`" if q not in text), None)
    if not mark:
        raise ValueError(f"uses all three quote characters, simplify it: {text}")
    return mark + text + mark


def tape(command: str, wait: float, out: str, env_file: str) -> str:
    return "\n".join([
        f"Output {out}", 'Set Shell "bash"', f"Set FontSize {FONT}", f"Set Width {W}", f"Set Height {H}",
        f"Set Padding {PAD}", f"Set TypingSpeed {int(KEY * 1000)}ms",
        # vhs loses the first keystrokes while the shell starts; the throwaway `true` absorbs that.
        "Hide", "Sleep 2s", 'Type "true"', "Enter", "Sleep 1s", f'Type "source ./{env_file} && clear"', "Enter",
        "Sleep 1s", "Show", "Sleep 500ms", f"Type {quote(command)}", "Sleep 300ms", "Enter", f"Sleep {wait}s", ""])


def captions(text: str) -> list[str]:
    """Split at sentence and clause ends, then evenly, into pieces of at most 12 words."""
    out: list[str] = []
    for clause in re.split(r"(?<=[.,:;])\s+", text.strip()):
        words = clause.split()
        if out and out[-1][-1] not in ".:;" and len(out[-1].split()) + len(words) <= 12:
            out[-1] += " " + clause
            continue
        size = -(-len(words) // -(-len(words) // 12))
        out += [" ".join(words[i:i + size]) for i in range(0, len(words), size)]
    return out


def run(*cmd: str, **kw) -> None:
    done = subprocess.run(cmd, capture_output=True, text=True, **kw)
    if done.returncode:
        sys.exit(f"{cmd[0]} failed:\n{done.stderr[-1500:]}")


def viewer_env() -> dict[str, str]:
    """Some CLIs print extra lines when an agent runs them; a viewer's own terminal would not show those."""
    return {k: v for k, v in os.environ.items() if not re.match(r"CLAUDE|AI_AGENT$|CODEX_|CURSOR_", k)}


def duration(path: str) -> float:
    return float(subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path]))


def speak(text: str, out: str) -> None:
    if sys.platform == "darwin":
        run("say", "-o", out, text)
    elif os.name == "nt":
        run("powershell", "-NoProfile", "-Command", SAPI, env={**os.environ, "SAY_OUT": out, "SAY_TEXT": text})
    else:
        run("espeak-ng", "-w", out, text)


def main() -> None:
    global H
    from PIL import Image, ImageDraw, ImageFont

    source = Path(sys.argv[1]).resolve()
    demo = json.loads(source.read_text(encoding="utf-8"))
    parts, H = demo["parts"], demo.get("height", H)
    for p in parts:
        if "clip" not in p:
            check(p["command"])
    os.chdir(source.parent)
    work = Path("build")
    work.mkdir(exist_ok=True)
    voice = "aiff" if sys.platform == "darwin" else "wav"

    clock, clips, lines = 0.0, [], []
    for n, p in enumerate(parts):
        raw = p.get("clip") or f"build/raw{n}.mp4"
        env_file = f"build/env{n}"
        if "clip" not in p:
            Path(env_file).write_text("".join(f"export {k}={shlex.quote(v)}\n" for k, v in p.get("env", {}).items())
                                      + "export PS1='$ '\n", encoding="utf-8")
            Path(f"build/{n}.tape").write_text(tape(p["command"], p["wait"], f"build/raw{n}.mp4", env_file),
                                               encoding="utf-8")
            run("vhs", f"build/{n}.tape", env=viewer_env())
        # `say` describes the output, so it starts only once the output is there.
        spoken_until, shown = 0.3, p["wait"] + (0 if "clip" in p else 0.8 + len(p["command"]) * KEY)
        for key in ("intro", "say"):
            if not p.get(key):
                continue
            clip = f"build/{key}{n}.{voice}"
            speak(p[key], clip)
            start, length = spoken_until if key == "intro" else max(spoken_until, shown), duration(clip)
            clips.append((clip, clock + start))
            chunks = captions(p[key])
            t, total = clock + start, sum(map(len, chunks))
            for c in chunks:
                lines.append((t, t + length * len(c) / total, c))
                t = lines[-1][1]
            spoken_until = start + length + 0.4
        hold = max(0.0, spoken_until + 0.8 - duration(raw))
        run("ffmpeg", "-y", "-i", raw, "-vf",
            f"tpad=stop_mode=clone:stop_duration={hold:.2f},fps=25,scale={W}:{H}", "-an", "-c:v", "libx264",
            "-pix_fmt", "yuv420p", "-crf", "18", f"build/part{n}.mp4")
        clock += duration(f"build/part{n}.mp4")
    if clock > 90:
        sys.exit(f"{clock:.0f} s long, keep it under 90")

    Path("build/parts.txt").write_text("".join(f"file 'part{n}.mp4'\n" for n in range(len(parts))))
    run("ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", "build/parts.txt", "-c", "copy", "build/silent.mp4")

    font = ImageFont.truetype(next(f for f in CAPTION_FONTS if os.path.isfile(f)), 38)
    cmd, graph = ["ffmpeg", "-y", "-i", "build/silent.mp4"], [f"[0:v]pad=iw:ih+{BAR}:0:0:black[v0]"]
    for i, (start, end, text) in enumerate(lines):
        image = Image.new("RGBA", (W, BAR), (0, 0, 0, 0))
        draw = ImageDraw.Draw(image)
        width = draw.textlength(text, font=font)
        if width > W - 60:
            sys.exit(f"caption too wide, shorten: {text}")
        draw.text(((W - width) / 2, (BAR - 46) / 2), text, font=font, fill="white")
        image.save(f"build/caption{i}.png")
        cmd += ["-i", f"build/caption{i}.png"]
        graph.append(f"[v{i}][{i + 1}:v]overlay=0:{H}:enable='between(t,{start:.3f},{end:.3f})'[v{i + 1}]")
    for j, (clip, start) in enumerate(clips):
        cmd += ["-i", clip]
        graph.append(f"[{len(lines) + 1 + j}:a]adelay={int(start * 1000)}|{int(start * 1000)}[a{j}]")
    graph.append("".join(f"[a{j}]" for j in range(len(clips))) + f"amix=inputs={len(clips)}:normalize=0[a]")
    run(*cmd, "-filter_complex", ";".join(graph), "-map", f"[v{len(lines)}]", "-map", "[a]", "-c:v", "libx264",
        "-pix_fmt", "yuv420p", "-crf", "22", "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart",
        "evidence.mp4")
    print(f"evidence.mp4, {clock:.1f} s. Look at one frame per caption:")
    for start, end, text in lines:
        print(f"  {start:5.1f}-{end:5.1f}  {text}")


if __name__ == "__main__":
    main()
