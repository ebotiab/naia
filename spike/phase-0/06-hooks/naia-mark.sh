#!/usr/bin/env bash
# Check 6: can a hook inside a Claude cloud session leave a marker on GitHub?
#
# Copy this file to scripts/naia-mark.sh in the sandbox, and merge
# settings.snippet.json into the sandbox's .claude/settings.json.
#
# Claude Code runs it when the session needs input or ends, with the event as JSON on
# stdin. It comments on the issue the branch is for, so the outcome is visible with no
# server. It records the fields it received, because learning their shape is the point.
# It never fails the session.

set -u

[[ "${CLAUDE_CODE_REMOTE:-}" == "true" ]] || exit 0

kind="${1:-unknown}"
event="$(cat)"

# Branches end in the issue number, as in `claude/add-search-42`.
branch="$(git branch --show-current 2>/dev/null || true)"
issue="$(grep -oE '[0-9]+$' <<<"$branch" || true)"
[[ -n "$issue" ]] || exit 0

fields="$(
  jq -c '{hook_event_name, notification_type, reason, message, keys: (keys | join(","))}' \
    <<<"$event" 2>/dev/null || echo '{"note":"event was not JSON"}'
)"

body_file="$(mktemp)"
cat >"$body_file" <<EOF
<!-- naia:signal kind=$kind session=${CLAUDE_CODE_REMOTE_SESSION_ID:-unknown} -->
NaIA spike hook \`$kind\` on branch \`$branch\`.

\`\`\`json
$fields
\`\`\`
EOF

gh api "repos/{owner}/{repo}/issues/$issue/comments" -F body=@"$body_file" >/dev/null 2>&1 || true
rm -f "$body_file"
exit 0
