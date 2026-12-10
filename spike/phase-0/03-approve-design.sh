#!/usr/bin/env bash
# Check 3: what NaIA's "Approve" button will do.
#
# Marks the Design status as approved on the pull request's current head commit,
# then turns on auto-merge. A later push changes the head commit, so the approval
# does not carry over.
#
# Usage: ./03-approve-design.sh <pr-number>

source "$(dirname "$0")/lib.sh"
need gh

pr="${1:?usage: ./03-approve-design.sh <pr-number>}"
repo="$(sandbox_repo)"
out="$RESULTS_DIR/03-approve-pr$pr-$(stamp).txt"

sha="$(gh pr view "$pr" --repo "$repo" --json headRefOid --jq .headRefOid)"

{
  echo "repo=$repo pr=$pr head=$sha"
  gh api "repos/$repo/statuses/$sha" \
    -f state=success -f context=Design -f description="Approved by the owner (NaIA spike)" \
    --jq '"status: \(.context)=\(.state) by \(.creator.login)"'
  # Auto-merge can only be requested while something is still pending. Once every check
  # is green GitHub refuses the request, so merge directly in that case.
  if gh pr merge "$pr" --repo "$repo" --squash --auto 2>/dev/null; then
    echo "auto-merge requested"
  else
    gh pr merge "$pr" --repo "$repo" --squash
    echo "merged directly"
  fi
} | tee "$out"

echo
echo "Watch it: gh pr view $pr --repo $repo --json state,mergedAt,statusCheckRollup"
