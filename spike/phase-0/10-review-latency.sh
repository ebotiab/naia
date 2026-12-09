#!/usr/bin/env bash
# Checks 8 and 10: who reviewed a pull request, how fast, and who pushed afterwards.
#
# Prints a timeline: when the pull request opened, each review and comment with its
# author and whether that author is a bot, and each commit pushed.
#
# Usage: ./10-review-latency.sh <pr-number>

source "$(dirname "$0")/lib.sh"
need gh jq

pr="${1:?usage: ./10-review-latency.sh <pr-number>}"
repo="$(sandbox_repo)"
out="$RESULTS_DIR/10-timeline-pr$pr-$(stamp).txt"

{
  gh api "repos/$repo/pulls/$pr" \
    --jq '"\(.created_at)  opened      \(.user.login)  \(.head.ref)"'
  gh api "repos/$repo/pulls/$pr/reviews" --paginate \
    --jq '.[] | "\(.submitted_at)  review      \(.user.login) [\(.user.type)]  \(.state)"'
  gh api "repos/$repo/pulls/$pr/comments" --paginate \
    --jq '.[] | "\(.created_at)  inline      \(.user.login) [\(.user.type)]"'
  gh api "repos/$repo/issues/$pr/comments" --paginate \
    --jq '.[] | "\(.created_at)  comment     \(.user.login) [\(.user.type)]  \(.body | split("\n")[0] | .[0:60])"'
  gh api "repos/$repo/issues/$pr/reactions" --paginate \
    --jq '.[] | "\(.created_at)  reaction    \(.user.login) [\(.user.type)]  \(.content)"'
  gh api "repos/$repo/pulls/$pr/commits" --paginate \
    --jq '.[] | "\(.commit.committer.date)  commit      \(.commit.author.name)  \(.commit.message | split("\n")[0] | .[0:60])"'
} | sort | tee "$out"
