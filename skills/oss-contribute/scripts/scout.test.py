"""Offline self-test: python scout.test.py"""
import argparse
import datetime as dt

import scout

pr = {"authorAssociation": "CONTRIBUTOR", "isCrossRepository": True}
assert scout.is_outside(pr)
assert not scout.is_outside({**pr, "isCrossRepository": False})  # staff branch in the repo itself
assert not scout.is_outside({**pr, "authorAssociation": "MEMBER"})

for rule in (
    "We encourage external contributions, but fully agentic PRs are not allowed.",
    "**Please don't ask an AI agent to search the codebase for bugs to report or fix.**",
    "Issue and PR descriptions: write the description yourself.",
    "By submitting a contribution to X you agree to condition 2 of the license:",
    "Please open an issue, and wait for a maintainer to assign it to you.",
    "The issue is open and labelled `status: accepted`.",
):
    assert scout.policy_lines({"agents": {"text": f"# Rules\n\n- {rule}\n"}}), rule
assert scout.policy_lines({"agents": {"text": "Run the tests.\nUse tabs."}, "claude": None}) == []


def issue(number, *linked):
    return {
        "number": number, "title": "t", "url": "u", "createdAt": dt.datetime.now(dt.timezone.utc).isoformat(),
        "body": "", "labels": {"nodes": [{"name": "bug"}]}, "comments": {"totalCount": 0, "nodes": []},
        "timelineItems": {"nodes": [{"source": {"state": s, "url": f"pr-{s}"}} for s in linked]},
    }


def fake_graphql(query, **_):
    return {
        "repository": {"isArchived": False, "stargazerCount": 10, "primaryLanguage": None,
                       "pullRequests": {"nodes": [{"title": "Fix the parser to close #5"}]}},
        "merged": {"nodes": [pr] * 3},
        "issues": {"nodes": [issue(1), issue(2, "CLOSED"), issue(3, "OPEN"), issue(4, "CLOSED", "MERGED"), issue(5)]},
    }


scout.graphql = fake_graphql
args = argparse.Namespace(max_age=120, min_outside=3, unlabelled=False)
found = {c["issue"]: c["closed_prs"] for c in scout.scan("o/r", args, "me")}
assert found == {1: [], 2: ["pr-CLOSED"]}, found

for rule in ("ERPNext only accepts pull requests from people in the [list of vouched users]", "Any pull request without being assigned first is closed",
             "Add a `Signed-off-by` line to every commit"):
    assert scout.POLICY.search(rule), rule
assert not scout.POLICY.search("Run the tests before you push")
print("ok")
