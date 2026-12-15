## What does this PR do?

A script that returns `{ "file": { "content": <base64>, "filename": "data.bin" } }` shows a download link named after the file. Once the file is large, the link became "Download as JSON" and saved `result.json`, the whole result as JSON, instead of the file. In the recording a 300 KB file saves as a 400 KB `result.json`.

The backend replaces a stored result over its inline cap (`pg_column_size` of 90 KB in `get_job`) with the string `"WINDMILL_TOO_BIG"`. `DisplayResult.svelte` then cannot see the `file` key, so it falls back to the generic JSON download. This PR asks the result endpoint for `file.filename` alone (`json_path`, which `get_result` and `result_by_id` already support) when a result arrives as `WINDMILL_TOO_BIG`. If it is a string, the viewer shows "Download data.bin", and the click fetches `file.content` the same way and saves it decoded under that name. `fetchViaClient` is split out of `downloadViaClient` in `downloadFile.ts` so both requests carry the same auth. Two files, 54 lines added and 4 removed.

Reproduced on `main` at ca0adbaf (backend CE v1.875.0).

```mermaid
flowchart TD
    A[Script returns a large file result] --> B[Backend sends WINDMILL_TOO_BIG]
    B -->|Before| C[Download as JSON saves result.json]
    B -->|After| D[Viewer reads file.filename]
    D --> E[Download data.bin saves the decoded file]
```

Narrated recording, before then after (sound on):

https://github.com/user-attachments/assets/5a6c1686-f9bb-4cf5-a865-8bd81ab19a7b

The recording is the real app (frontend dev server from this checkout against the `main` backend image). The scripts, the flow and their earlier runs were created through the API before recording. Waits on page loads are shortened, and each part ends on the browser's listing of the download folder to show what was saved; nothing else is edited.

### Edge cases and unchanged behaviour checked

All checked in the running app, on this branch:

- A flow whose result is the large file offers "Download data.bin" and saves the file.
- In the Runs list preview, switching between the large-file run and a large JSON run switches the link with it.
- Unchanged: a small file result still downloads as `small.txt`.
- Unchanged: a large plain JSON result still offers "Download as JSON" and saves `result.json`.

The saved `data.bin` is byte-identical (sha256) to the base64-decoded `file.content` returned by the API.

### Checks run

- `npm run lint` (oxlint): passes.
- `prettier --check` (svelte plugin) on the changed files: passes.
- Not run: `npm run check` (svelte-check needs about 8 GB here) and `npm run check:fast` (no bun on this machine).
- No test added: `docs/validation.md` asks for none on pure UI changes.

## Related issue

Fixes #6287

AI tools (Claude Code) assisted with this change; the bug was reproduced on main and the fix verified in the running app as shown.
