#!/usr/bin/env bash
# Create the throwaway repository the checks run against: a project generated from
# full-stack-blueprint with every default answer, pushed to a new GitHub repository.
#
# Usage: ./00-create-sandbox.sh            private repository (needs a paid GitHub plan
#                                          for branch protection)
#        ./00-create-sandbox.sh --public   public repository, limited to collaborators

source "$(dirname "$0")/lib.sh"
need gh copier git

visibility="--private"
[[ "${1:-}" == "--public" ]] && visibility="--public"

repo="$(sandbox_repo)"
dir="${SANDBOX_DIR:-$HOME/Documents/naia-sandbox}"

[[ -e "$dir" ]] && { echo "$dir already exists. Remove it or set SANDBOX_DIR." >&2; exit 1; }

cat <<EOF
This will:
  1. generate $dir from gh:ebotiab/full-stack-blueprint (default answers)
  2. create the ${visibility#--} GitHub repository $repo and push to it
  3. create the agent workflow's labels and queue issue (make github-setup)
EOF
confirm "Continue?" || exit 1

copier copy --defaults \
  --data project_name="NaIA sandbox" \
  --data project_slug="naia-sandbox" \
  --data github_repo="$repo" \
  --data postgres_port="${SANDBOX_PG_PORT:-5437}" \
  gh:ebotiab/full-stack-blueprint "$dir"

cd "$dir"
# Writes the lockfiles and the API types. Without them the first CI run fails.
make setup
git init -q -b main
git add -A
git commit -q -m "Generate from full-stack-blueprint"
gh repo create "$repo" "$visibility"
# Push over HTTPS with gh's own login, so it works whether or not an SSH key is loaded.
git remote add origin "https://github.com/$repo.git"
git -c credential.helper= -c credential.helper='!gh auth git-credential' push -u origin main

if [[ "$visibility" == "--public" ]]; then
  # Strangers must not be able to comment: comments can steer agents.
  gh api -X PUT "repos/$repo/interaction-limits" -f limit=collaborators_only -f expiry=six_months >/dev/null
  echo "Interaction limited to collaborators for six months."
fi

make github-setup

echo
echo "Sandbox ready: https://github.com/$repo"
echo "Local checkout: $dir"
