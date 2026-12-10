#!/usr/bin/env bash
# Check the tools this project needs, and say how to fix whatever is missing. `make doctor`.
set -uo pipefail

problems=0
ok() { printf '  ok    %s\n' "$1"; }
bad() { printf '  FAIL  %s\n        fix: %s\n' "$1" "$2"; problems=$((problems + 1)); }

# version_at_least <found> <wanted>: true if found >= wanted (dotted numbers).
version_at_least() { [ "$(printf '%s\n%s\n' "$2" "$1" | sort -V | head -n1)" = "$2" ]; }

printf 'Checking tools for %s\n' NaIA

if command -v git >/dev/null 2>&1; then ok "git $(git --version | awk '{print $3}')"
else bad "git is not installed" "install it from https://git-scm.com/downloads"; fi

if command -v uv >/dev/null 2>&1; then
  uv_version=$(uv --version | awk '{print $2}')
  # 0.9.17 reads the relative `exclude-newer = "7 days"` of backend/pyproject.toml.
  if version_at_least "$uv_version" "0.9.17"; then ok "uv $uv_version (installs the project's Python by itself when needed)"
  else bad "uv $uv_version is too old (0.9.17 or newer is needed)" "uv self update  (or: brew upgrade uv)"; fi
else
  bad "uv is not installed" "curl -LsSf https://astral.sh/uv/install.sh | sh  (or: brew install uv)"
fi

if command -v node >/dev/null 2>&1; then
  node_version=$(node --version | sed 's/^v//')
  if version_at_least "$node_version" "22.12.0"; then ok "node $node_version"
  else bad "node $node_version is too old (22.12 or newer is needed)" "install Node 26 LTS: https://nodejs.org (or: nvm install 26 / brew install node@26)"; fi
else
  bad "node is not installed" "install Node 26 LTS: https://nodejs.org (or: nvm install 26 / brew install node@26)"
fi
if command -v npm >/dev/null 2>&1; then
  npm_version=$(npm --version)
  # 11.10 applies `min-release-age` (frontend/.npmrc); older versions ignore it with a warning.
  if version_at_least "$npm_version" "11.10.0"; then ok "npm $npm_version"
  else bad "npm $npm_version is too old (11.10 or newer applies the 7-day wait in frontend/.npmrc)" "npm install -g npm@11  (or install Node 26 LTS: https://nodejs.org)"; fi
else
  bad "npm is not installed" "it comes with Node: reinstall Node 26 LTS from https://nodejs.org"
fi

if [ "$problems" -gt 0 ]; then
  printf '\n%d problem(s) found. Fix them and run `make doctor` again.\n' "$problems"
  exit 1
fi
printf '\nAll tools are ready. Next: `make setup`.\n'
