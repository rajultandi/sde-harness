"""Narrated, captioned slide videos for LinkedIn (1080x1350).

Run: uv run --with pillow python build_video.py <spec.json> <out-dir>
Spec: see example-spec.json. Narration: built-in Windows voice (System.Speech).
Captions: each sentence of a slide's caption (default: its narration), shown while it is
spoken, timed by its share of the slide's words. ffmpeg: $FFMPEG or on PATH.
"""
import json, os, re, shutil, subprocess, sys, wave
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

FFMPEG = os.environ.get("FFMPEG") or shutil.which("ffmpeg") or sys.exit("ffmpeg not found: set FFMPEG")
W, H = 1080, 1350
BG, FG, ACCENT, MUTED, CODEBG = "#0f172a", "#f8fafc", "#38bdf8", "#94a3b8", "#1e293b"
F = r"C:\Windows\Fonts"
font = lambda name, size: ImageFont.truetype(f"{F}\\{name}", size)
TITLE, BODY, CODE, CAP, SMALL = font("segoeuib.ttf", 68), font("segoeui.ttf", 44), font("consola.ttf", 34), font("segoeuib.ttf", 38), font("segoeui.ttf", 30)


def wrap(draw, text, fnt, width):
    lines = []
    for para in text.split("\n"):
        line = ""
        for word in para.split(" "):
            test = (line + " " + word).strip()
            if draw.textlength(test, font=fnt) <= width:
                line = test
            else:
                lines.append(line)
                line = word
        lines.append(line)
    return lines


def frame(slide, caption, path, footer):
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    y = 110
    d.rectangle([80, y, 200, y + 10], fill=ACCENT)
    y += 50
    for line in wrap(d, slide["title"], TITLE, W - 160):
        d.text((80, y), line, font=TITLE, fill=FG)
        y += 84
    y += 30
    for line in wrap(d, slide.get("body", ""), BODY, W - 160):
        d.text((80, y), line, font=BODY, fill=FG)
        y += 60
    if slide.get("code"):
        y += 20
        lines = slide["code"].split("\n")
        d.rounded_rectangle([60, y, W - 60, y + 50 * len(lines) + 40], 18, fill=CODEBG)
        y += 22
        for line in lines:
            d.text((90, y), line, font=CODE, fill=ACCENT if line.startswith(("+", "$")) else FG)
            y += 50
    # caption band
    cap_lines = wrap(d, caption, CAP, W - 160)
    top = H - 140 - 52 * len(cap_lines)
    d.rectangle([0, top - 30, W, H - 90], fill="#020617")
    for i, line in enumerate(cap_lines):
        d.text((W // 2, top + 52 * i), line, font=CAP, fill="#fde047", anchor="ma")
    d.text((80, H - 60), footer, font=SMALL, fill=MUTED)
    img.save(path)


def speak(text, wav):
    ps = (
        "Add-Type -AssemblyName System.Speech; $s=New-Object System.Speech.Synthesis.SpeechSynthesizer; "
        f"$s.Rate=0; $s.SetOutputToWaveFile('{wav}'); $s.Speak([IO.File]::ReadAllText('{wav}.txt')); $s.Dispose()"
    )
    Path(f"{wav}.txt").write_text(text, encoding="utf-8")
    subprocess.run(["powershell", "-NoProfile", "-Command", ps], check=True)
    with wave.open(str(wav)) as w:
        return w.getnframes() / w.getframerate()


def build(spec_path, out_dir):
    spec = json.loads(Path(spec_path).read_text(encoding="utf-8"))
    name = Path(spec_path).stem
    out = Path(out_dir) / name
    out.mkdir(parents=True, exist_ok=True)
    concat, audios = [], []
    for i, slide in enumerate(spec["slides"]):
        wav = out / f"s{i}.wav"
        dur = speak(slide["say"], wav) + 0.4
        audios.append(wav)
        sentences = [s for s in re.split(r"(?<=[.!?])\s+", slide.get("caption", slide["say"])) if s]
        words = sum(len(s.split()) for s in sentences)
        for j, sent in enumerate(sentences):
            png = out / f"s{i}_{j}.png"
            frame(slide, sent, png, spec["footer"])
            concat.append(f"file '{png.as_posix()}'\nduration {dur * len(sent.split()) / words:.3f}")
    concat.append(f"file '{png.as_posix()}'")  # concat demuxer needs the last file repeated
    (out / "frames.txt").write_text("\n".join(concat), encoding="utf-8")
    # 0.4 s of silence after each slide's speech keeps audio and slides aligned
    padded = []
    for a in audios:
        p = a.with_suffix(".pad.wav")
        subprocess.run([FFMPEG, "-y", "-loglevel", "error", "-i", str(a), "-af", "apad=pad_dur=0.4", "-ar", "44100", "-ac", "1", str(p)], check=True)
        padded.append(p)
    (out / "audio.txt").write_text("\n".join(f"file '{p.as_posix()}'" for p in padded), encoding="utf-8")
    mp4 = out.parent / f"{name}.mp4"
    subprocess.run([FFMPEG, "-y", "-loglevel", "error",
                    "-f", "concat", "-safe", "0", "-i", str(out / "frames.txt"),
                    "-f", "concat", "-safe", "0", "-i", str(out / "audio.txt"),
                    "-vf", "fps=30,format=yuv420p", "-c:v", "libx264", "-c:a", "aac", "-b:a", "128k",
                    "-shortest", str(mp4)], check=True)
    print(mp4)


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    build(sys.argv[1], sys.argv[2])
