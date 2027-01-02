#!/bin/sh
# Install what a project's /flow and its browser e2e evidence need (the flow-setup skill), the same way every time.
#
#   bootstrap.sh           check, install what is missing, report
#   bootstrap.sh --check   only report (exit 1 if anything REQUIRED is missing)
#
# System tools: macOS via Homebrew, Linux via apt. Something that needs a password (sudo, a missing
# Homebrew) is never attempted: the exact command is printed for you instead, so this never hangs.
# Claude Code plugins: installed at user scope from the claude-harness marketplace, which pins each one to
# a commit (falling back to the plugin's own marketplace, unpinned, if that one is unreachable).
# Safe to re-run: what is present is only reported. Exit 0 when every REQUIRED item is present.
set -u
CHECK=; [ "${1:-}" = "--check" ] && CHECK=1
OS=$(uname -s)
MISSING=; TODO=
export HOMEBREW_NO_AUTO_UPDATE=1 HOMEBREW_NO_INSTALL_CLEANUP=1 DEBIAN_FRONTEND=noninteractive

row() { printf '  %-9s %-20s %s\n' "$1" "$2" "$3"; }
need() { MISSING="$MISSING $1"; }
todo() { TODO="$TODO
  $1"; }
have() { command -v "$1" >/dev/null 2>&1; }
first_line() { "$@" 2>&1 | head -1; }

# The one way this script installs a system package, per OS. Returns 1 if it could not (and says how).
install_pkg() { # $1 brew name, $2 apt name
  [ -n "$CHECK" ] && return 1
  if [ "$OS" = Darwin ]; then
    if ! have brew; then todo "install Homebrew (https://brew.sh), then re-run: /bin/bash -c \"\$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)\""; return 1; fi
    brew install --quiet "$1" >/dev/null 2>&1 || { todo "brew install $1"; return 1; }
  else
    if [ "$(id -u)" = 0 ]; then SUDO=; elif sudo -n true 2>/dev/null; then SUDO="sudo -n"; else todo "sudo apt-get install -y $2"; return 1; fi
    $SUDO apt-get install -y -qq "$2" >/dev/null 2>&1 || { $SUDO apt-get update -qq >/dev/null 2>&1 && $SUDO apt-get install -y -qq "$2" >/dev/null 2>&1; } || { todo "sudo apt-get install -y $2"; return 1; }
  fi
}

# tool: $1 command, $2 required|recommended, $3 brew pkg, $4 apt pkg, $5 version command
tool() {
  cmd=$1; level=$2; brew_pkg=$3; apt_pkg=$4; vcmd=$5
  if have "$cmd"; then row found "$cmd" "$(eval "$vcmd" 2>&1 | head -1)"; return; fi
  if install_pkg "$brew_pkg" "$apt_pkg" && have "$cmd"; then row INSTALLED "$cmd" "$(eval "$vcmd" 2>&1 | head -1)"; return; fi
  row MISSING "$cmd" "($level)"
  [ "$level" = required ] && need "$cmd"
  [ -n "$CHECK" ] && todo "$(if [ "$OS" = Darwin ]; then echo "brew install $brew_pkg"; else echo "sudo apt-get install -y $apt_pkg"; fi)"
}

echo "System tools ($OS)"
# Node: the harness runs TypeScript directly, which needs >= 22.18. An older node is reported, never replaced.
if have node && node -e 'const [a,b]=process.versions.node.split(".").map(Number);process.exit(a>22||(a===22&&b>=18)?0:1)'; then
  row found node "$(node -v), npm $(npm -v 2>/dev/null)"
elif have node; then
  row TOO-OLD node "$(node -v) (needs >= 22.18)"; need node
  if [ "$OS" = Darwin ]; then todo "brew install node@22 && brew link --overwrite --force node@22"; else todo "curl -fsSL https://deb.nodesource.com/setup_22.x | sudo -E bash - && sudo apt-get install -y nodejs"; fi
elif [ "$OS" = Darwin ] && install_pkg node@22 nodejs && brew link --overwrite --force node@22 >/dev/null 2>&1 && have node; then
  row INSTALLED node "$(node -v)"
else
  row MISSING node "(required, >= 22.18)"; need node
  [ "$OS" = Darwin ] || todo "curl -fsSL https://deb.nodesource.com/setup_22.x | sudo -E bash - && sudo apt-get install -y nodejs"
fi
tool git     required    git      git        'git --version'
tool ffmpeg  required    ffmpeg   ffmpeg     'ffmpeg -version | head -1 | cut -d" " -f1-3'
tool vhs     recommended vhs      vhs        'vhs --version'
if have ffprobe; then row found ffprobe "(ships with ffmpeg)"; else row MISSING ffprobe "(required; ships with ffmpeg)"; need ffprobe; fi
tool jq      required    jq       jq         'jq --version'
tool python3 required    python3  python3    'python3 --version'
tool gh      required    gh       gh         'gh --version | head -1'
if [ "$OS" = Darwin ]; then
  if have say; then row found say "macOS speech (narration)"; else row MISSING say "(recommended: narration)"; fi
else
  tool espeak-ng recommended espeak-ng espeak-ng 'espeak-ng --version'
fi
if have browser-harness; then row found browser-harness "$(first_line browser-harness --version)"
elif [ -z "$CHECK" ] && have uv && uv tool install --python 3.12 --quiet browser-harness >/dev/null 2>&1 && have browser-harness; then row INSTALLED browser-harness "$(first_line browser-harness --version)"
else row MISSING browser-harness "(required: drives your Chrome)"; need browser-harness; todo "uv tool install --python 3.12 browser-harness   (uv: https://docs.astral.sh/uv/)"; fi
for opt in docker; do if have $opt; then row found $opt "$(first_line $opt --version)"; else row absent $opt "(optional: compose stacks)"; fi; done
if have gh; then gh auth status >/dev/null 2>&1 && row found "gh auth" "$(gh api user --jq .login 2>/dev/null)" || { row MISSING "gh auth" "(required for /flow)"; need "gh-auth"; todo "gh auth login && gh auth setup-git"; }; fi

echo "Claude Code plugins"
# name, level, marketplace that pins it, fallback marketplace source, fallback marketplace name
# ponytail: the least-code ruleset the /flow implement step runs under.
PLUGINS="ponytail|required|claude-harness|DietrichGebert/ponytail|ponytail"
if ! have claude; then
  row MISSING claude "(required: the Claude Code CLI)"; need claude
else
  installed() { claude plugin list --json 2>/dev/null | python3 -c "import json,sys; n=sys.argv[1]; print(next((p['id']+' '+str(p.get('version')) for p in json.load(sys.stdin) if p['id'].split('@')[0]==n and p.get('scope')=='user'),''))" "$1"; }
  elsewhere() { claude plugin list --json 2>/dev/null | python3 -c "import json,sys; n=sys.argv[1]; s={p.get('scope') for p in json.load(sys.stdin) if p['id'].split('@')[0]==n}; print(', only '+'/'.join(sorted(s))+'-scoped' if s else '')" "$1"; }
  known() { claude plugin marketplace list --json 2>/dev/null | python3 -c "import json,sys; sys.exit(0 if any(m['name']==sys.argv[1] for m in json.load(sys.stdin)) else 1)" "$1"; }
  echo "$PLUGINS" | while IFS='|' read -r name level mkt fsrc fname; do
    got=$(installed "$name")
    if [ -n "$got" ]; then row found "$name" "$got"; continue; fi
    if [ -n "$CHECK" ]; then row MISSING "$name" "($level$(elsewhere "$name"))"; echo "$level $name" >> "${TMPDIR:-/tmp}/bootstrap-missing.$$"; continue; fi
    # The pinning marketplace: already known (the plugin route), else the local checkout install.sh ran from
    # (HARNESS_REPO; needs no auth, and its pins point at public repos), else the private repo on GitHub.
    known "$mkt" || { [ -f "${HARNESS_REPO:-/nonexistent}/.claude-plugin/marketplace.json" ] && claude plugin marketplace add "$HARNESS_REPO" >/dev/null 2>&1; } || true
    known "$mkt" || claude plugin marketplace add burrows99/claude-harness >/dev/null 2>&1 || true
    if known "$mkt" && claude plugin install "$name@$mkt" --scope user -y >/dev/null 2>&1; then row INSTALLED "$name" "$(installed "$name") (pinned)"
    elif { known "$fname" || claude plugin marketplace add "$fsrc" >/dev/null 2>&1; } && claude plugin install "$name@$fname" --scope user -y >/dev/null 2>&1; then row INSTALLED "$name" "$(installed "$name") (UNPINNED: claude-harness marketplace unreachable)"
    else row MISSING "$name" "($level)"; echo "$level $name" >> "${TMPDIR:-/tmp}/bootstrap-missing.$$"; fi
  done
  if [ -f "${TMPDIR:-/tmp}/bootstrap-missing.$$" ]; then
    while read -r lvl n; do
      [ "$lvl" = required ] && need "$n"
      todo "claude plugin marketplace add burrows99/claude-harness && claude plugin install $n@claude-harness --scope user"
    done < "${TMPDIR:-/tmp}/bootstrap-missing.$$"
    rm -f "${TMPDIR:-/tmp}/bootstrap-missing.$$"
  fi
fi

echo "Yours to do (cannot be scripted)"
echo "  - browser-harness drives YOUR running Chrome. Once: open chrome://inspect/#remote-debugging and tick"
echo "    \"Allow remote debugging for this browser instance\", then click Allow when Chrome asks."
echo "    While it is on, anything local you approve can fully control your signed-in browser."
echo "  - macOS: System Settings > Privacy & Security > App Data (or Full Disk Access) for the terminal/IDE that"
echo "    runs claude, so browser-harness can read Chrome's DevToolsActivePort. Restart that app after."
echo "  - PR evidence uploads use your Chrome's GitHub session: be signed in to GitHub there."
if [ -n "$TODO" ]; then echo "Run these yourself:$TODO"; fi
if [ -n "$MISSING" ]; then echo "REQUIRED and missing:$MISSING"; exit 1; fi
echo "All required dependencies present."
