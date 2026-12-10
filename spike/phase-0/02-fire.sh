#!/usr/bin/env bash
# Check 2: start a Claude cloud session through the routine's API trigger.
#
# Sends `issue=<n> launch=<code>` as the fire text and saves the raw answer.
# It never retries: the endpoint has no idempotency key, so a retry is a second session.
#
# Usage: ./02-fire.sh <issue-number>

source "$(dirname "$0")/lib.sh"
need curl jq openssl

issue="${1:?usage: ./02-fire.sh <issue-number>}"
nonce="$(new_nonce)"
url="$(secret routine-fire-url)"
token="$(secret routine-fire-token)"
out="$RESULTS_DIR/02-fire-$(stamp)-$nonce.json"

body="$(jq -n --arg text "issue=$issue launch=$nonce" '{text: $text}')"

# The Authorization header goes through stdin so the token is not visible in `ps`.
http_code="$(
  printf 'header = "Authorization: Bearer %s"\n' "$token" |
    curl -sS -K - -o "$out" -w '%{http_code}' -X POST "$url" \
      -H "anthropic-version: 2026-10-21" \
      -H "Content-Type: application/json" \
      --data "$body"
)"

echo "HTTP $http_code   launch=$nonce   saved: $out"
jq '{type, claude_code_session_id, claude_code_session_url, error}' "$out"

if [[ "$http_code" != "200" ]]; then
  echo "Not accepted. Do not run this again blindly: check claude.ai/code for a session first." >&2
  exit 1
fi

echo
echo "Next: ./02-check-claim.sh $issue $nonce   (within about 3 minutes)"
