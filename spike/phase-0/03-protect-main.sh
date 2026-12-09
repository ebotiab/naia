#!/usr/bin/env bash
# Check 3: protect the sandbox's main branch the way NaIA projects will be protected.
#
# Requires the checks Backend, Frontend and Design, applies to administrators too
# (nobody bypasses it, including the owner's own account that the agents use),
# and allows auto-merge.
#
# Usage: ./03-protect-main.sh

source "$(dirname "$0")/lib.sh"
need gh

repo="$(sandbox_repo)"

echo "This changes settings on $repo: branch protection on main and auto-merge."
confirm "Continue?" || exit 1

gh api -X PATCH "repos/$repo" -F allow_auto_merge=true --jq '"allow_auto_merge=\(.allow_auto_merge)"'

if ! gh api -X PUT "repos/$repo/branches/main/protection" --input - >/dev/null <<'JSON'
{
  "required_status_checks": {"strict": false, "contexts": ["Backend", "Frontend", "Design"]},
  "enforce_admins": true,
  "required_pull_request_reviews": null,
  "restrictions": null
}
JSON
then
  cat >&2 <<'EOF'

GitHub refused the branch protection. On a private repository this needs a paid plan.
Recreate the sandbox as a public repository limited to collaborators:
  ./00-create-sandbox.sh --public
EOF
  exit 1
fi

gh api "repos/$repo/branches/main/protection" \
  --jq '"required=\(.required_status_checks.contexts) applies_to_admins=\(.enforce_admins.enabled)"' |
  tee "$RESULTS_DIR/03-protection.txt"
