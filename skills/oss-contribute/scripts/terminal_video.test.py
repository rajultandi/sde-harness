"""Offline self-test: python terminal_video.test.py"""
import terminal_video as tv


def refused(call, *args):
    try:
        call(*args)
    except ValueError:
        return True
    return False


for noise in ("git checkout main", "echo BEFORE", "# the bug", "export A=1", "./run_before.sh", "cd app",
              "npm test", "npm run test", "uv run pytest -q", "./mvnw test", "x" * 200, "a\nb"):
    assert refused(tv.check, noise), noise
for fine in ("aws redshift get-resource-policy --resource-arn arn:bad", "gitlab-runner list", "curl localhost:80/a"):
    tv.check(fine)

assert tv.quote("a 'b'") == "\"a 'b'\""
assert tv.quote("""a 'b' "c\"""") == """`a 'b' "c"`"""
assert refused(tv.quote, "\"'`")

visible = tv.tape("thing get x", 2, "o.mp4", "env").split("\nShow\n")[1]
assert [line for line in visible.splitlines() if line.startswith("Type")] == ['Type "thing get x"']

text = "On main, reading a policy with a malformed name makes the whole server fail with an internal error, status 500."
chunks = tv.captions(text)
assert " ".join(chunks) == text and all(len(c.split()) <= 12 for c in chunks), chunks

tv.os.environ.update(CLAUDECODE="1", KEPT_FOR_DEMO="1")
assert "CLAUDECODE" not in tv.viewer_env() and "KEPT_FOR_DEMO" in tv.viewer_env()
print("ok")
