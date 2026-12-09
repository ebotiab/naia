#!/usr/bin/env bash
# Shared helpers for the phase 0 checks.
# Throwaway code: none of this becomes part of NaIA.

set -euo pipefail

SPIKE_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
RESULTS_DIR="$SPIKE_DIR/results"
KEYCHAIN_SERVICE="naia-spike"

mkdir -p "$RESULTS_DIR"

# The throwaway repository every check runs against. Override with SANDBOX_REPO=owner/name.
sandbox_repo() {
  if [[ -n "${SANDBOX_REPO:-}" ]]; then
    echo "$SANDBOX_REPO"
  else
    echo "$(gh api user --jq .login)/naia-sandbox"
  fi
}

# Read a secret from the macOS Keychain. Secrets never touch files or shell history.
secret() {
  local name="$1"
  if ! security find-generic-password -s "$KEYCHAIN_SERVICE" -a "$name" -w 2>/dev/null; then
    echo "Missing secret '$name'. Run: ./store-secret.sh $name" >&2
    return 1
  fi
}

stamp() { date -u +%Y%m%dT%H%M%SZ; }

# Short random code that ties one launch to the session it created.
new_nonce() { openssl rand -hex 4; }

confirm() {
  local answer
  read -r -p "$1 [y/N] " answer
  [[ "$answer" == "y" || "$answer" == "Y" ]]
}

need() {
  local tool
  for tool in "$@"; do
    command -v "$tool" >/dev/null 2>&1 || { echo "Missing tool: $tool" >&2; exit 1; }
  done
}
