#!/usr/bin/env bash
# Checks 5 and 8: send a follow-up message to a Claude cloud session.
#
# Run it right after the launch, after 12 h, after 48 h, and against a session
# that already ended. Each answer is saved with its timestamp.
#
# Usage: ./05-send.sh <session-id> "<message>"

source "$(dirname "$0")/lib.sh"
need claude jq

session="${1:?usage: ./05-send.sh <session-id> \"<message>\"}"
message="${2:?usage: ./05-send.sh <session-id> \"<message>\"}"
out="$RESULTS_DIR/05-send-$(stamp).json"

set +e
claude -p "$message" --cloud "$session" --output-format json >"$out" 2>"$out.stderr"
status=$?
set -e

echo "exit=$status   saved: $out"
if [[ -s "$out" ]]; then jq . "$out"; fi
if [[ -s "$out.stderr" ]]; then
  echo "--- stderr"
  cat "$out.stderr"
fi
