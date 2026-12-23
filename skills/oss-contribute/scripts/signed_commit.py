"""Re-create a local commit as a GitHub-signed (verified) commit via GraphQL createCommitOnBranch.
Usage: python signed_commit.py <owner/repo of fork> <target-branch> <local-commit> <git-dir>
Creates the commit on top of <local-commit>^ (which must exist on GitHub), then force-moves
<target-branch> to it. Author = the token's user (GitHub web-flow signs it)."""
import base64, json, subprocess, sys
fork, branch, commit, gitdir = sys.argv[1:5]
g = lambda *a: subprocess.run(["git", "-C", gitdir, *a], capture_output=True, check=True).stdout
gh = lambda *a, inp=None: subprocess.run(["gh", *a], input=inp, capture_output=True, check=True).stdout
parent = g("rev-parse", commit + "^").decode().strip()
msg = g("log", "-1", "--format=%B", commit).decode().strip()
headline, _, body = msg.partition("\n")
adds, dels = [], []
for line in g("diff", "--name-status", "--no-renames", parent, commit).decode().splitlines():
    st, path = line.split("\t", 1)
    if st == "D": dels.append({"path": path})
    else: adds.append({"path": path, "contents": base64.b64encode(g("show", f"{commit}:{path}")).decode()})
tmp = f"tmp-sign-{commit[:8]}"
gh("api", f"repos/{fork}/git/refs", "-f", f"ref=refs/heads/{tmp}", "-f", f"sha={parent}")
q = """mutation($i:CreateCommitOnBranchInput!){createCommitOnBranch(input:$i){commit{oid}}}"""
inp = {"branch": {"repositoryNameWithOwner": fork, "branchName": tmp}, "expectedHeadOid": parent,
       "message": {"headline": headline, "body": body.strip()},
       "fileChanges": {"additions": adds, "deletions": dels}}
out = json.loads(gh("api", "graphql", "--input", "-", inp=json.dumps({"query": q, "variables": {"i": inp}}).encode()))
oid = out["data"]["createCommitOnBranch"]["commit"]["oid"]
gh("api", "-X", "PATCH", f"repos/{fork}/git/refs/heads/{branch}", "-f", f"sha={oid}", "-F", "force=true")
gh("api", "-X", "DELETE", f"repos/{fork}/git/refs/heads/{tmp}")
v = json.loads(gh("api", f"repos/{fork}/commits/{oid}"))["commit"]["verification"]
print(oid, "verified=", v["verified"], v["reason"])
