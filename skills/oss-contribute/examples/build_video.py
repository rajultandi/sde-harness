# /// script
# dependencies = ["pillow"]
# ///
# Frames -> narrated, captioned evidence.mp4. Waits are compressed; a frame is held longer
# only where the narration needs the time.
import json
import subprocess
import os
from PIL import Image, ImageDraw, ImageFont

W, H, BAR = 1920, 1080, 120
CAP, HSCALE, GAP = 0.05, 0.9, 0.5
CLIPS = {
    "before": [
        ("start", 0.5, "end", ["Issue 6287. A user opens a script from the home page."]),
        ("editor", 0.2, "end", ["It returns a 300 KB file, data.bin,", "as content and filename."]),
        ("result", 0.2, "end", ["The result is past the inline size cap,", "so the only link is Download as JSON."]),
        ("saved", 0.2, "end", ["The browser saves result.json, the whole JSON, not data.bin."]),
    ],
    "after": [
        ("start", 0.8, "end", ["With the fix, the same steps."]),
        ("result", 0.2, "end", ["The link now names the file: Download data.bin."]),
        ("saved", 0.2, "end", ["The browser saves data.bin, the 300 KB the script returned."]),
    ],
    "checks": [
        ("edge: flow", 0.2, "end", ["Edge case. A flow whose result is the big file", "offers data.bin too."]),
        ("edge: preview", 0.2, "end", ["Edge case. In the runs list,", "the link follows the selected run."]),
        ("unchanged: small", 0.2, "end", ["Unchanged. A small file result still downloads as small.txt."]),
        ("unchanged: json", 0.2, "end", ["Unchanged. A big plain JSON result", "still downloads as result.json."]),
    ],
}


def dur(f):
    return float(
        subprocess.check_output(
            [
                "ffprobe",
                "-v",
                "error",
                "-show_entries",
                "format=duration",
                "-of",
                "csv=p=0",
                f,
            ]
        )
        .decode()
        .strip()
    )


def run(*a):
    subprocess.run(a, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)


SAPI = (
    "Add-Type -AssemblyName System.Speech; $s = New-Object System.Speech.Synthesis.SpeechSynthesizer;"
    " $s.SetOutputToWaveFile($env:SAY_OUT); $s.Speak($env:SAY_TEXT); $s.Dispose()"
)


def say(text, out):
    if os.name == "nt":
        # Windows has no `say`: its built-in voice writes WAV data (ffmpeg reads it whatever the file is called)
        env = {**os.environ, "SAY_OUT": out, "SAY_TEXT": text}
        subprocess.run(["powershell", "-NoProfile", "-Command", SAPI], check=True, env=env)
    else:
        run("say", "-o", out, "-f", out[:-5] + ".txt")


# narration audio first: its length decides the holds
adur = {}
for p, cl in CLIPS.items():
    for i, (_, _, _, ch) in enumerate(cl):
        k = f"{p}_{i + 1}"
        open(f"clip_{k}.txt", "w").write(" ".join(ch) + "\n")
        say(" ".join(ch), f"clip_{k}.aiff")
        adur[k] = dur(f"clip_{k}.aiff")


def timeline(p):
    man = json.load(open(f"frames/{p}/manifest.json"))
    marks = dict(json.load(open(f"{p}.json"))["marks"])
    marks["start"] = 0.0
    ts = [float(m[0][:-4]) for m in man]
    ds = []
    for i, (f, k) in enumerate(man):
        d = (ts[i + 1] - ts[i]) if i + 1 < len(man) else 1.0
        ds.append(min(d, CAP) if k == "w" else min(d, 0.6) * HSCALE)
    idx = lambda t: max([i for i, x in enumerate(ts) if x <= t] or [0])
    cl = CLIPS[p]
    for _ in range(3):  # pad until every clip fits before the next one starts
        acc = [0.0]
        for d in ds:
            acc.append(acc[-1] + d)
        for i, (m, off, where, _) in enumerate(cl):
            a = acc[idx(marks[m])] + off
            nxt = (
                acc[idx(marks[cl[i + 1][0]])] + cl[i + 1][1]
                if i + 1 < len(cl)
                else acc[-1] - 0.3
            )
            need = adur[f"{p}_{i + 1}"] + GAP - (nxt - a)
            if need > 0:
                j = (
                    idx(marks[m])
                    if where == "at" or i + 1 == len(cl) and False
                    else (
                        idx(marks[cl[i + 1][0]]) - 1 if i + 1 < len(cl) else len(ds) - 1
                    )
                )
                if where == "at":
                    j = idx(marks[m])
                ds[j] += need
    acc = [0.0]
    for d in ds:
        acc.append(acc[-1] + d)
    starts = [acc[idx(marks[m])] + off for m, off, _, _ in cl]
    return [(man[i][0], ds[i]) for i in range(len(man))], acc[-1], starts


parts = list(CLIPS)
seg = {}
st = {}
for p in parts:
    o, total, starts = timeline(p)
    st[p] = starts
    with open(f"{p}.ffconcat", "w") as f:
        f.write("ffconcat version 1.0\n")
        for fn, dd in o:
            f.write(f"file 'frames/{p}/{fn}'\nduration {dd:.3f}\n")
        f.write(f"file 'frames/{p}/{o[-1][0]}'\n")
    run(
        "ffmpeg",
        "-y",
        "-f",
        "concat",
        "-safe",
        "0",
        "-i",
        f"{p}.ffconcat",
        "-vf",
        f"fps=25,scale={W}:{H}",
        "-c:v",
        "libx264",
        "-pix_fmt",
        "yuv420p",
        "-crf",
        "20",
        f"seg_{p}.mp4",
    )
    seg[p] = dur(f"seg_{p}.mp4")
open("segs.txt", "w").write("".join(f"file 'seg_{p}.mp4'\n" for p in parts))
run(
    "ffmpeg",
    "-y",
    "-f",
    "concat",
    "-safe",
    "0",
    "-i",
    "segs.txt",
    "-c",
    "copy",
    "silent.mp4",
)
total = dur("silent.mp4")
off = {"before": 0.0, "after": seg["before"], "checks": seg["before"] + seg["after"]}
clips, caps, prev = [], [], 0.0
for p in parts:
    for i, (_, _, _, ch) in enumerate(CLIPS[p]):
        k = f"{p}_{i + 1}"
        s = off[p] + st[p][i]
        a = adur[k]
        assert s >= prev + 0.2, (k, s, prev)
        prev = s + a
        clips.append((k, s))
        n = sum(len(c) for c in ch)
        t = s
        for c in ch:
            assert len(c.split()) <= 13, c
            e = t + a * len(c) / n
            caps.append((t, e, c))
            t = e
    assert prev < off[p] + seg[p], (p, prev, off[p] + seg[p])
assert total <= 90, total


def ts(x):
    return f"{int(x // 3600):02d}:{int(x % 3600 // 60):02d}:{int(x % 60):02d},{int(round((x % 1) * 1000)) % 1000:03d}"


open("captions.srt", "w").write(
    "".join(
        f"{i + 1}\n{ts(a)} --> {ts(b)}\n{c}\n\n" for i, (a, b, c) in enumerate(caps)
    )
)
FONTS = ["/System/Library/Fonts/Helvetica.ttc", "C:/Windows/Fonts/segoeui.ttf",
         "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"]
font = ImageFont.truetype(next(f for f in FONTS if os.path.isfile(f)), 42)
os.makedirs("caps", exist_ok=True)
inputs = []
filt = [f"[0:v]pad=iw:ih+{BAR}:0:0:black[v0]"]
for i, (a, b, c) in enumerate(caps):
    img = Image.new("RGBA", (W, BAR), (0, 0, 0, 0))
    dr = ImageDraw.Draw(img)
    w = dr.textlength(c, font=font)
    assert w < W - 80, c
    dr.text(((W - w) / 2, (BAR - 50) / 2), c, font=font, fill=(255, 255, 255, 255))
    img.save(f"caps/c{i:02d}.png")
    inputs += ["-i", f"caps/c{i:02d}.png"]
    filt.append(
        f"[v{i}][{i + 1}:v]overlay=0:{H}:enable='between(t,{a:.3f},{b:.3f})'[v{i + 1}]"
    )
na = len(caps) + 1
n = len(clips)
amix = (
    "".join(
        f"[{na + j}:a]adelay={int(s * 1000)}|{int(s * 1000)}[a{j}];"
        for j, (k, s) in enumerate(clips)
    )
    + "".join(f"[a{j}]" for j in range(n))
    + f"amix=inputs={n}:normalize=0[a]"
)
cmd = ["ffmpeg", "-y", "-i", "silent.mp4", *inputs]
for k, _ in clips:
    cmd += ["-i", f"clip_{k}.aiff"]
cmd += [
    "-filter_complex",
    ";".join(filt) + ";" + amix,
    "-map",
    f"[v{len(caps)}]",
    "-map",
    "[a]",
    "-c:v",
    "libx264",
    "-pix_fmt",
    "yuv420p",
    "-crf",
    "26",
    "-c:a",
    "aac",
    "-b:a",
    "128k",
    "-movflags",
    "+faststart",
    "evidence.mp4",
]
run(*cmd)
json.dump(
    {
        "segments": seg,
        "offsets": off,
        "clips": clips,
        "adur": adur,
        "total": total,
        "captions": caps,
    },
    open("timing.json", "w"),
    indent=1,
)
print(json.dumps({"segments": seg, "clips": clips, "total": total}, indent=1))
