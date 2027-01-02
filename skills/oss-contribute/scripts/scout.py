# /// script
# requires-python = ">=3.10"
# ///
"""Scout popular, outside-contributor-friendly repos for evidenced-PR candidates.

Read-only: it only queries GitHub through the signed-in `gh` CLI. It never forks,
comments or opens anything.

    python scout.py                         # discover popular repos with open bug/GFI issues
    python scout.py --language TypeScript --min-stars 10000
    python scout.py --repos sveltejs/svelte puppeteer/puppeteer
    python scout.py --history               # repos where you already have merged PRs (trust built)
    python scout.py --json > candidates.json

Ranking favours: repos that merged several outside PRs recently (they take contributions),
more stars (reputation), and issues that are labelled bug/good-first/help-wanted, fresh,
unassigned, with few comments, no linked PR and no "I'm working on it" comment.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import math
import os
import re
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

# Closed to outside/agent PRs, gated, or saturated (see references/BRIEF.md).
SKIP = {
    "openai/codex", "gradio-app/gradio", "modelcontextprotocol/inspector", "anthropics/claude-code",
    "modelcontextprotocol/python-sdk", "google-gemini/gemini-cli", "huggingface/trl",
    "huggingface/smolagents", "huggingface/peft", "huggingface/accelerate", "huggingface/diffusers",
    "huggingface/huggingface_hub", "huggingface/datasets", "NVIDIA/NeMo-Guardrails", "NVIDIA/garak",
    "NVIDIA/KAI-Scheduler", "openai/openai-agents-python", "modelcontextprotocol/typescript-sdk",
    "twentyhq/twenty", "langgenius/dify", "langfuse/langfuse", "vercel/ai",
}
SKIP_OWNERS = {"deepseek-ai"}

GOOD_LABEL = re.compile(r"bug|good.first|help.wanted|accepted|confirmed|regression|defect|ready", re.I)
BAD_LABEL = re.compile(
    r"feature|enhancement|proposal|question|discussion|triage|wontfix|won't|duplicate|invalid|"
    r"stale|blocked|needs.(design|decision|info|repro)|cannot.reproduce|missing.repro|can.t.repro|upstream|"
    r"external|breaking|epic|tracking|rfc|infra", re.I)
CLAIMED = re.compile(
    r"\b(i(['\u2019]| a)m|i will|i['\u2019]ll|i can|let me|i(['\u2019]d| would) like to|can i|could i|may i)\b.{0,40}"
    r"\b(work|tak(e|ing)|tackl(e|ing)|pick|fix|open a pr|submit|raise|assign)|\bassign (it |this )?to me\b|"
    r"\bworking on (it|this|a fix)\b|\bpr (is )?(coming|incoming|ready|up)\b|\bhave a fix\b|"
    # reporters who offer the fix themselves, often in the issue body ("Happy to open a PR")
    r"\b(happy|glad|willing) to (open|send|submit|raise|make|contribute)\b", re.I)
# Rules that decide whether an agent may open the PR at all, or that make opening it an agreement to terms. Only a hint: read the file before relying on it.
POLICY = re.compile(
    r"agentic (prs?|pull requests?)|"
    r"\b(ai|llms?|agents?)\b.{0,80}\b(not (allowed|accepted|permitted)|forbidden|prohibited|banned|never|don['\u2019]t|do not|must not)\b|"
    r"\b(don['\u2019]t|do not|never|must not|no)\b.{0,80}\b(ai|llms?|agents?)\b|"
    r"\b(descriptions?|human note)\b.{0,80}\b(yourself|by hand|own words)\b|"
    r"\bassign(ed)? (it )?to you\b|\bissue first\b|\baccepted issue\b|\bstatus: accepted\b|\bwithout being assigned\b|\bautomatically closed\b|"
    # only listed people may open PRs; a DCO sign-off is the user's own legal statement
    r"\bvouch(ed)?\b|\bpermanent ban\b|\bdeveloper certificate of origin\b|\bsigned-off-by\b|"
    r"\bby (submitting|contributing|opening)\b|\bcontributor license agreement\b|\bcontribution terms\b", re.I)
# One of the parallel aliases below per file; a missing file is null.
POLICY_FILES = {
    "contributing": "CONTRIBUTING.md", "ghContributing": ".github/CONTRIBUTING.md", "agents": "AGENTS.md",
    "claude": "CLAUDE.md", "aiPolicy": "AI_POLICY.md", "template": ".github/PULL_REQUEST_TEMPLATE.md",
    "templateLower": ".github/pull_request_template.md",
}
OUTSIDE = {"CONTRIBUTOR", "FIRST_TIME_CONTRIBUTOR", "FIRST_TIMER", "NONE"}


def gh_path() -> str:
    found = shutil.which("gh")
    if found:
        return found
    win = r"C:\Program Files\GitHub CLI\gh.exe"
    if os.path.exists(win):
        return win
    sys.exit("gh CLI not found; install it and run `gh auth login`.")


GH = gh_path()


def graphql(query: str, **variables: object) -> dict:
    cmd = [GH, "api", "graphql", "-f", f"query={query}"]
    for k, v in variables.items():
        cmd += ["-F" if isinstance(v, int) else "-f", f"{k}={v}"]
    res = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8")
    if res.returncode != 0:
        raise RuntimeError(res.stderr.strip()[:300])
    return json.loads(res.stdout)["data"]


def days_ago(n: int) -> str:
    return (dt.date.today() - dt.timedelta(days=n)).isoformat()


def discover(args) -> list[str]:
    q = f"stars:{args.min_stars}..{args.max_stars or '*'} pushed:>={days_ago(14)} archived:false is:public"
    q += f" good-first-issues:>=1" if args.gfi else ""
    if args.language:
        q += f" language:{args.language}"
    if args.topic:
        q += f" topic:{args.topic}"
    data = graphql(
        """query($q:String!,$n:Int!){search(query:$q,type:REPOSITORY,first:$n){
             nodes{... on Repository{nameWithOwner}}}}""",
        q=q + " sort:updated", n=min(args.top, 100))
    return [n["nameWithOwner"] for n in data["search"]["nodes"] if n]


def history(login: str) -> list[str]:
    data = graphql(
        """query($q:String!){search(query:$q,type:ISSUE,first:100){
             nodes{... on PullRequest{repository{nameWithOwner}}}}}""",
        q=f"is:pr is:merged author:{login} -user:{login}")
    seen: dict[str, None] = {}
    for n in data["search"]["nodes"]:
        if n:
            seen[n["repository"]["nameWithOwner"]] = None
    return list(seen)


REPO_QUERY = """
query($owner:String!,$name:String!,$merged:String!,$issues:String!){
  repository(owner:$owner,name:$name){
    stargazerCount isArchived
    primaryLanguage{name}
    pullRequests(states:OPEN,first:100,orderBy:{field:CREATED_AT,direction:DESC}){nodes{title}}
    %s
  }
  merged: search(query:$merged,type:ISSUE,first:50){
    nodes{... on PullRequest{authorAssociation isCrossRepository}}
  }
  issues: search(query:$issues,type:ISSUE,first:40){
    nodes{... on Issue{
      number title url createdAt updatedAt body
      labels(first:10){nodes{name}}
      comments(last:8){totalCount nodes{body}}
      timelineItems(itemTypes:[CROSS_REFERENCED_EVENT,CONNECTED_EVENT],first:20){nodes{
        ... on CrossReferencedEvent{source{... on PullRequest{state url}}}
        ... on ConnectedEvent{subject{... on PullRequest{state url}}}
      }}
    }}
  }
}""" % "\n    ".join(f'{alias}: object(expression:"HEAD:{path}"){{... on Blob{{text}}}}'
                      for alias, path in POLICY_FILES.items())


def is_outside(pr: dict) -> bool:
    """Staff with a CONTRIBUTOR association push branches to the repo itself; outsiders open PRs from a fork."""
    return pr["authorAssociation"] in OUTSIDE and pr["isCrossRepository"]


def policy_lines(repo_data: dict, limit: int = 4) -> list[str]:
    """Lines of the contribution files that may restrict agent-made or unassigned PRs."""
    found: dict[str, None] = {}
    for alias, path in POLICY_FILES.items():
        for line in ((repo_data.get(alias) or {}).get("text") or "").splitlines():
            if POLICY.search(line):
                found[f"{path}: {line.strip(' -*#>')[:200]}"] = None
    return list(found)[:limit]


def scan(repo: str, args, me: str) -> list[dict]:
    owner, name = repo.split("/", 1)
    data = graphql(
        REPO_QUERY, owner=owner, name=name,
        merged=f"repo:{repo} is:pr is:merged merged:>={days_ago(60)} -author:{me}",
        issues=f"repo:{repo} is:issue is:open no:assignee created:>={days_ago(args.max_age)} sort:updated-desc")
    r = data["repository"]
    if not r or r["isArchived"]:
        return []
    outside = sum(1 for n in data["merged"]["nodes"] if n and is_outside(n))
    if outside < args.min_outside:
        return []

    policy = policy_lines(r)
    # "... to close #12" in a title does not link the PR to the issue on GitHub
    in_titles = {n for pr in r["pullRequests"]["nodes"] for n in re.findall(r"#(\d+)", pr["title"])}
    out = []
    for i in data["issues"]["nodes"]:
        if not i:
            continue
        labels = [l["name"] for l in i["labels"]["nodes"]]
        if any(BAD_LABEL.search(l) for l in labels):
            continue
        if not any(GOOD_LABEL.search(l) for l in labels) and not args.unlabelled:
            continue
        linked = [t.get("source") or t.get("subject") or {} for t in i["timelineItems"]["nodes"] if t]
        if str(i["number"]) in in_titles or any(p.get("state") in ("OPEN", "MERGED") for p in linked):
            continue
        if any(CLAIMED.search(b or "") for b in [i.get("body")] + [c["body"] for c in i["comments"]["nodes"]]):
            continue
        age = (dt.datetime.now(dt.timezone.utc)
               - dt.datetime.fromisoformat(i["createdAt"].replace("Z", "+00:00"))).days
        n_comments = i["comments"]["totalCount"]
        score = (
            math.log10(max(r["stargazerCount"], 10)) * 2
            + min(outside, 20) * 0.3
            + (2 if any(re.search(r"bug|regression|defect", l, re.I) for l in labels) else 0)
            + (1 if any(re.search(r"good.first|help.wanted", l, re.I) for l in labels) else 0)
            - age / 60
            - n_comments * 0.3
        )
        out.append({
            "score": round(score, 1), "repo": repo, "stars": r["stargazerCount"],
            "lang": (r["primaryLanguage"] or {}).get("name"), "outside_merged_60d": outside,
            "issue": i["number"], "title": i["title"], "labels": labels,
            "comments": n_comments, "age_days": age, "url": i["url"], "policy": policy,
            "closed_prs": list(dict.fromkeys(p["url"] for p in linked if p.get("state") == "CLOSED")),
        })
    return out


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--repos", nargs="*", help="scan these OWNER/REPO instead of discovering")
    p.add_argument("--history", action="store_true", help="also scan repos where you already have merged PRs")
    p.add_argument("--language", help="discovery: primary language, e.g. TypeScript, Python, Go, Rust")
    p.add_argument("--topic", help="discovery: GitHub topic, e.g. llm, react, kubernetes")
    p.add_argument("--min-stars", type=int, default=5000)
    p.add_argument("--max-stars", type=int, help="mid-sized repos have fewer rival PRs")
    p.add_argument("--top", type=int, default=30, help="discovery: how many repos to scan")
    p.add_argument("--no-gfi", dest="gfi", action="store_false", help="discovery: don't require good-first-issues")
    p.add_argument("--min-outside", type=int, default=3, help="min outside PRs merged in the last 60 days")
    p.add_argument("--max-age", type=int, default=120, help="ignore issues older than N days")
    p.add_argument("--unlabelled", action="store_true", help="also list issues with no qualifying label")
    p.add_argument("--limit", type=int, default=40)
    p.add_argument("--json", action="store_true")
    args = p.parse_args()

    me = graphql("query{viewer{login}}")["viewer"]["login"]
    repos = list(args.repos or [])
    if args.history:
        repos += history(me)
    if not repos:
        repos = discover(args)
    repos = [r for r in dict.fromkeys(repos)
             if r not in SKIP and r.split("/")[0] not in SKIP_OWNERS and r.split("/")[0] != me]

    def try_scan(repo: str) -> list[dict]:
        try:
            return scan(repo, args, me)
        except Exception as e:  # one bad repo shouldn't stop the scout
            print(f"skip {repo}: {e}", file=sys.stderr)
            return []

    # Few workers: GitHub's secondary rate limit punishes many concurrent searches.
    with ThreadPoolExecutor(max_workers=4) as pool:
        found = [c for candidates in pool.map(try_scan, repos) for c in candidates]
    found.sort(key=lambda c: c["score"], reverse=True)
    found = found[: args.limit]

    if args.json:
        print(json.dumps(found, indent=2, ensure_ascii=False))
        return
    print(f"Scanned {len(repos)} repos as {me}; {len(found)} candidate issues (verify each by hand).\n")
    for c in found:
        print(f"{c['score']:>5}  {c['repo']}#{c['issue']}  ★{c['stars']:,}  outside-merges:{c['outside_merged_60d']}"
              f"  {c['age_days']}d  💬{c['comments']}  [{', '.join(c['labels'])}]")
        print(f"       {c['title'][:100]}\n       {c['url']}")
        for url in c["closed_prs"]:
            print(f"       closed PR, read why (it may live on in another PR): {url}")
    policies = {c["repo"]: c["policy"] for c in found if c["policy"]}
    if policies:
        print("\nPossible limits on agent-made or unassigned PRs, and contribution terms (read the file before picking the repo):")
    for repo, lines in policies.items():
        print(f"  {repo}")
        for line in lines:
            print(f"    {line}")


if __name__ == "__main__":
    main()
