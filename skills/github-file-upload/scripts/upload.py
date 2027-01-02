"""Upload files to GitHub and print one user-attachments URL per file, in order:

    uv run --no-project upload.py OWNER/REPO evidence.mp4 [more files]     (before your PR exists)
    uv run --no-project upload.py https://github.com/OWNER/REPO/pull/N evidence.mp4
    uv run --no-project upload.py --check URL evidence.mp4     (once the PR body uses the URL)

An MP4 URL alone on its line in a PR body plays inline, with sound. Drives the user's running Chrome through
browser-harness (Chrome's remote debugging on, signed in to GitHub). Works in its own background tab through the
comment box of a PR (a recent one of the repo if you name only the repo); it never submits, never touches an
existing draft, then clears the box and closes the tab. GitHub
shows an upload to the public only once a PR, issue or comment uses it, so run --check after that: it downloads
the URL as an anonymous visitor and compares it with the file.
Exit codes: 2 = bad arguments, 3 = Chrome not reachable, 4 = not signed in, 5 = no usable comment box, 1 = other.
"""
import json
import os
import re
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

MAX_MB = 10  # GitHub's video limit for free accounts; larger files are refused after a long wait
TYPES = {".mp4", ".mov", ".webm", ".gif", ".png", ".jpg", ".jpeg", ".webp"}
TARGET = re.compile(r"(https://github\.com/)?([\w.-]+/[\w.-]+)(/pull/\d+|/issues/\d+)?/?")

# Runs inside browser-harness, which provides new_tab, js, wait, upload_file and close_tab.
DRIVER = r'''
import json
URL, FILES = json.loads(%r)
BOX = "document.querySelector('#new_comment_field')"
URLS = r"https://github\.com/user-attachments/(?:assets|files)/[\w./-]+"
def finish(**result): print("RESULT " + json.dumps(result))
def upload():
    wait_for_load()
    if not js("document.querySelector('meta[name=\"user-login\"]')?.content"):
        return finish(error="not signed in to GitHub in this Chrome", code=4)
    js("window.scrollTo(0, document.body.scrollHeight)")
    if not wait_for_element("#fc-new_comment_field", timeout=15):
        return finish(error="no comment box with a file input on this page (locked, or a new editor)", code=5)
    if js(BOX + ".value"):
        return finish(error="the comment box already holds a draft; left it alone", code=5)
    import re
    urls = []
    try:
        for f in FILES:
            upload_file("#fc-new_comment_field", [f])
            for _ in range(120):
                wait(0.5)
                text = js(BOX + ".value") or ""
                found = re.findall(URLS, text)
                if len(found) > len(urls) and "Uploading" not in text:
                    break
            else:
                return finish(error="upload did not finish: " + f.replace("\\", "/").split("/")[-1], code=1)
            urls = found
    finally:
        js("(()=>{const t=" + BOX + ";t.value='';t.dispatchEvent(new Event('input',{bubbles:true}));"
           "t.dispatchEvent(new Event('change',{bubbles:true}))})()")
        wait(1)
    finish(urls=urls)
tab = new_tab(URL)
try:
    upload()
finally:
    close_tab(tab)
'''


def problem(target: str, files: list[str]) -> str | None:
    if not TARGET.fullmatch(target):
        return "first argument must be OWNER/REPO or a github.com pull request URL"
    if not files:
        return "no files given"
    for f in map(Path, files):
        if not f.is_file():
            return f"no such file: {f}"
        if f.suffix.lower() not in TYPES:
            return f"not an image or video: {f}"
        if f.stat().st_size > MAX_MB * 1024 * 1024:
            return f"over {MAX_MB} MB, re-encode it smaller: {f}"
    return None


def pages(target: str) -> list[str]:
    """PR pages to try. Issue pages have a different editor, so an issue stands for its repo."""
    _, repo, page = TARGET.fullmatch(target).groups()
    if page and page.startswith("/pull/"):
        return [f"https://github.com/{repo}{page}"]
    listed = subprocess.run(["gh", "pr", "list", "-R", repo, "--state", "all", "--limit", "3", "--json", "url"],
                            capture_output=True, text=True)
    return [pr["url"] for pr in json.loads(listed.stdout or "[]")]


def drive(page: str, files: list[str]) -> dict:
    env = {**os.environ, "BH_OWNER": os.environ.get("BH_OWNER", "gh-upload")}
    try:
        # Chrome's "Allow remote debugging?" prompt blocks everything, so find out fast.
        subprocess.run(["browser-harness"], input="list_tabs()", env=env, capture_output=True, text=True, timeout=25)
        done = subprocess.run(["browser-harness"], input=DRIVER % json.dumps([page, files]), env=env,
                              capture_output=True, text=True, timeout=60 + 60 * len(files))
    except FileNotFoundError:
        return {"error": "browser-harness is not installed (run flow-setup)", "code": 3}
    except subprocess.TimeoutExpired:
        return {"error": "timed out; Chrome is probably showing 'Allow remote debugging?': ask the user to click Allow "
                         "(never accept it for them, also not with `browser-harness mac-approve`), then run this again", "code": 3}
    line = next((x for x in done.stdout.splitlines() if x.startswith("RESULT ")), None)
    return json.loads(line[7:]) if line else {
        "error": "could not drive Chrome; is remote debugging on (chrome://inspect/#remote-debugging)?\n"
                 + (done.stderr or done.stdout)[-600:], "code": 3}


def same(url: str, file: str) -> bool | None:
    """Whether an anonymous visitor gets exactly this file; None if they get nothing."""
    try:
        with urllib.request.urlopen(url, timeout=30) as response:
            return response.read() == Path(file).read_bytes()
    except OSError:
        return None


def check(url: str, file: str, tries: int = 7, pause: float = 10) -> int:
    match = same(url, file)
    while match is None and (tries := tries - 1) > 0:  # GitHub can take a minute to make a new PR's file public
        time.sleep(pause)
        match = same(url, file)
    print({True: "public and identical to the file", False: "GitHub serves something else than this file",
           None: "not public: no PR uses it yet, or the repo is private"}[match])
    return 0 if match else 1


def main() -> int:
    if len(sys.argv) == 4 and sys.argv[1] == "--check":
        return check(sys.argv[2], sys.argv[3])
    target, files = (sys.argv[1] if len(sys.argv) > 1 else ""), sys.argv[2:]
    if error := problem(target, files):
        print(error, file=sys.stderr)
        return 2
    files = [str(Path(f).resolve()) for f in files]
    result = {"error": "no pull request found to upload from", "code": 1}
    for page in pages(target):
        result = drive(page, files)
        if result.get("code") != 5:  # 5: this page cannot be used, another one may
            break
    if "error" in result:
        print(result["error"], file=sys.stderr)
        return result["code"]
    print("\n".join(result["urls"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
