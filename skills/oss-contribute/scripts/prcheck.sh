#!/usr/bin/env bash
# Lists what is new on my open outside PRs since the last run:
# unresolved review threads, comments/reviews newer than the stamp, failing checks.
# State: prcheck.last (ISO time of previous run). Run with the sandbox disabled (gh TLS).
dir=$(cd "$(dirname "$0")" && pwd)
# gh is a Go binary that survives SIGALRM, so kill it with SIGKILL after N seconds
tmo() { perl -e '$t=shift; $p=fork; if(!$p){exec @ARGV; exit 127} $SIG{ALRM}=sub{kill 9,$p}; alarm $t; waitpid($p,0); exit($?>>8)' "$@"; }
last=$(cat "$dir/prcheck.last" 2>/dev/null || echo 2026-11-15T07:35:00Z)
now=$(date -u +%Y-%m-%dT%H:%M:%SZ)
echo "since $last"
tmo 60 gh search prs --author=@me --state=open --created '>=2026-11-14' --limit 100 --json repository,number \
  --jq '.[] | select(.repository.nameWithOwner | test("^(rajultandi|burrows99)/") | not) | "\(.repository.nameWithOwner) \(.number)"' |
while read repo n; do
  # alarm survives exec, so a hung gh call is killed after 45 s instead of stalling the whole run
  out=$(tmo 45 gh api graphql -F o=${repo%/*} -F r=${repo#*/} -F n=$n -f query='
    query($o:String!,$r:String!,$n:Int!){repository(owner:$o,name:$r){pullRequest(number:$n){
      state
      reviewThreads(first:50){nodes{isResolved comments(first:1){nodes{author{login} path body}}}}
      comments(last:15){nodes{author{login} createdAt body}}
      reviews(last:15){nodes{author{login} state submittedAt body}}
      commits(last:1){nodes{commit{statusCheckRollup{contexts(first:100){nodes{
        __typename ... on CheckRun{name conclusion} ... on StatusContext{context state}}}}}}}
    }}}' | jq -r --arg last "$last" '
    .data.repository.pullRequest as $p |
    ([$p.reviewThreads.nodes[] | select(.isResolved|not) | .comments.nodes[0] |
       "  THREAD \(.author.login) \(.path): \(.body|gsub("<!--[^>]*-->";"")|gsub("\\s+";" ")|.[0:220])"]
     + [$p.comments.nodes[] | select(.createdAt > $last) |
       "  COMMENT \(.author.login): \(.body|gsub("<!--[^>]*-->";"")|gsub("\\s+";" ")|.[0:220])"]
     + [$p.reviews.nodes[] | select(.submittedAt != null and .submittedAt > $last) |
       "  REVIEW \(.author.login) \(.state): \(.body|gsub("<!--[^>]*-->";"")|gsub("\\s+";" ")|.[0:160])"]
     + [$p.commits.nodes[0].commit.statusCheckRollup.contexts.nodes[]? |
        select((.conclusion // .state) as $s | ["FAILURE","ERROR","TIMED_OUT","ACTION_REQUIRED"] | index($s)) |
       "  CHECK \(.name // .context) \(.conclusion // .state)"]) | .[]' 2>&1)
  [[ -n $out ]] && echo "== $repo#$n" && echo "$out"
done
echo $now > "$dir/prcheck.last"
