#!/usr/bin/env bash
# Create six small, approved issues on the sandbox for the checks to work on:
# two that touch only the backend, two that change what the page looks like,
# and two that touch only documentation.
#
# Usage: ./01-seed-issues.sh

source "$(dirname "$0")/lib.sh"
need gh

repo="$(sandbox_repo)"

echo "This creates six issues labeled 'approved' on $repo."
confirm "Continue?" || exit 1

create() {
  local title="$1" what="$2" done_when="$3"
  gh issue create --repo "$repo" --title "$title" \
    --label approved --label "level:light" \
    --body "### Why

Test task for the NaIA phase 0 checks. It has no value of its own.

### What to do

$what

### Done when

$done_when

### Out of scope

Anything else."
}

create "Add an /api/spike/one endpoint" \
  "Add a GET endpoint at /api/spike/one that answers {\"spike\": 1}." \
  "A test calls the endpoint and checks the answer."

create "Add an /api/spike/two endpoint" \
  "Add a GET endpoint at /api/spike/two that answers {\"spike\": 2}." \
  "A test calls the endpoint and checks the answer."

create "Show a 'Spike one' line under the main heading" \
  "Add a visible line of text that says 'Spike one' under the main heading of the home page." \
  "A browser test finds the text on the home page."

create "Make the main heading green" \
  "Change the color of the home page's main heading to green." \
  "The heading is green in the browser at desktop and phone widths."

create "Add a 'Spike' section to the README" \
  "Add a section titled 'Spike' to README.md with one sentence saying it is a test." \
  "README.md has the section."

create "Add a second line to the README's 'Spike' section" \
  "Add the sentence 'Second line.' to the 'Spike' section of README.md, creating the section if it is missing." \
  "README.md has the sentence."

gh issue list --repo "$repo" --label approved
