#!/usr/bin/env bash
# Check 2 (second half): did the session claim the issue with the launch code?
#
# Usage: ./02-check-claim.sh <issue-number> <launch-code>

source "$(dirname "$0")/lib.sh"
need gh

issue="${1:?usage: ./02-check-claim.sh <issue-number> <launch-code>}"
nonce="${2:?usage: ./02-check-claim.sh <issue-number> <launch-code>}"
repo="$(sandbox_repo)"

found="$(
  gh api "repos/$repo/issues/$issue/comments" --paginate \
    --jq ".[] | select(.body | contains(\"launch=$nonce\")) | {id, created_at, user: .user.login, body}"
)"

if [[ -z "$found" ]]; then
  echo "No claim with launch=$nonce on $repo#$issue yet."
  exit 1
fi

echo "$found" | tee "$RESULTS_DIR/02-claim-$nonce.json"
