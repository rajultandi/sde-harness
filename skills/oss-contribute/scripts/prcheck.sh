#!/usr/bin/env bash
# Lists what is new on my open outside PRs since the last run:
# unresolved review threads, comments/reviews newer than the stamp, failing checks.
# State: ISO time of the previous run, in $PRCHECK_STATE (default ~/.local/state/sde-harness/prcheck.last;
# not next to this script, because a plugin update replaces that folder). Run with the sandbox disabled (gh TLS).
state=${PRCHECK_STATE:-${XDG_STATE_HOME:-$HOME/.local/state}/sde-harness/prcheck.last}
mkdir -p "$(dirname "$state")" || exit 1
# gh is a Go binary that survives SIGALRM, so kill it with SIGKILL after N seconds
tmo() { perl -e '$t=shift; $p=fork; if(!$p){exec @ARGV; exit 127} $SIG{ALRM}=sub{kill 9,$p}; alarm $t; waitpid($p,0); exit($?>>8)' "$@"; }
last=$(cat "$state" 2>/dev/null || echo 1970-01-01T00:00:00Z)
now=$(date -u +%Y-%m-%dT%H:%M:%SZ)
echo "since $last"
me=$(tmo 45 gh api user --jq .login) || { echo "gh is not signed in" >&2; exit 1; }
tmo 60 gh search prs --author=@me --state=open --limit 100 --json repository,number \
  --jq '.[] | "\(.repository.nameWithOwner) \(.number)"' |
grep -v "^$me/" |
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
echo $now > "$state"
