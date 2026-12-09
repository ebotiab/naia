#!/usr/bin/env bash
# Prepare a cloud coding session so that `make check` runs there.
#
# In a Claude Code cloud session (claude.ai/code) the SessionStart hook in .claude/settings.json
# runs it when the session starts; on a laptop that hook does nothing, because this script only
# works when CLAUDE_CODE_REMOTE is "true". Another tool's cloud environment calls it from its own
# set-up step with `--force`. Safe to repeat. It never fails the session: when a step does not
# work it says which one, and the agent fixes that first (AGENTS.md, "Cloud sessions").
#
# What differs from a laptop, and what this does about it:
#   - Node comes with an older npm: frontend/.npmrc needs npm 11.10 or newer.
#   - Playwright cannot download its browser (those hosts are outside the default network
#     allowlist): the browser tests use the Chrome the image ships (E2E_CHROME_PATH).
#   - `make setup` has not run: this runs it.
set -uo pipefail
[ "${CLAUDE_CODE_REMOTE:-}" = "true" ] || [ "${1:-}" = "--force" ] || exit 0
cd "$(dirname "$0")/.."

LOG=${TMPDIR:-/tmp}/naia-cloud-setup.log
problems=""

say() { printf '[cloud-setup] %s\n' "$*"; }
problem() { problems="$problems  - $1"$'\n'; }

as_root() {
  if [ "$(id -u)" = 0 ]; then
    "$@"
  elif command -v sudo >/dev/null 2>&1; then
    sudo -n "$@"
  else
    return 1
  fi
}

# keep <name> <value>: a variable for this script and for every later command of the session.
keep() {
  if [ -n "${CLAUDE_ENV_FILE:-}" ]; then
    printf 'export %s=%q\n' "$1" "$2" >> "$CLAUDE_ENV_FILE"
  fi
  export "$1=$2"
}

: > "$LOG"

# Tools ------------------------------------------------------------------------------------
if ! command -v make >/dev/null 2>&1; then
  as_root apt-get install -y -q make >> "$LOG" 2>&1 \
    || problem "make is missing and could not be installed"
fi

if ! command -v uv >/dev/null 2>&1; then
  if curl -LsSf https://astral.sh/uv/install.sh | sh >> "$LOG" 2>&1; then
    keep PATH "$HOME/.local/bin:$PATH"
  else
    problem "uv is missing and could not be installed"
  fi
fi

npm_version=$(npm --version 2>/dev/null || echo 0)
oldest=$(printf '%s\n11.10.0\n' "$npm_version" | sort -V | head -n1)
if [ "$oldest" != "11.10.0" ]; then
  if ! npm install -g npm@11 >> "$LOG" 2>&1 && ! as_root npm install -g npm@11 >> "$LOG" 2>&1; then
    problem "npm $npm_version is older than 11.10 and could not be updated"
  fi
fi

# Browser for Playwright -------------------------------------------------------------------
# Without one, `make setup` tries Playwright's own download and reports it if that fails.
chrome=${CHROME_PATH:-/usr/bin/google-chrome}
if [ -x "$chrome" ]; then
  keep E2E_CHROME_PATH "$chrome"
fi

# The project's own set-up: dependencies, API schema and types ----
if command -v make >/dev/null 2>&1; then
  if ! make setup >> "$LOG" 2>&1; then
    failed=$(grep -E '^  FAIL' "$LOG" | tr '\n' ';')
    problem "make setup failed: $failed"
  fi
fi

if [ -z "$problems" ]; then
  say "ready: make setup passed. Run \`make check\` before a pull request."
else
  say "NOT fully ready. Fix these before relying on \`make check\` (full log: $LOG):"
  printf '%s' "$problems" | while IFS= read -r line; do say "$line"; done
fi
exit 0
