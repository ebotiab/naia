#!/usr/bin/env bash
# Checks 9 and 12: the new Codex CLI against Codex Cloud (`codex exec --cloud`).
#
# It uses a copy of the CLI installed in its own folder with its own settings folder, so the
# Codex you already use (and its saved sessions) is left untouched.
#
# Usage: ./09-codex.sh install
#        ./09-codex.sh login
#        ./09-codex.sh launch <issue>                 starts a cloud task on a sandbox issue, detached
#        ./09-codex.sh ask "<prompt>"                 one short attached turn; prints its events
#        ./09-codex.sh resume <thread-uuid> "<message>"
#        ./09-codex.sh signal <HUP|INT|TERM|KILL>     signals the last detached launch
#
# Optional: CODEX_MODEL=<model> chooses the model of a new thread (check 12).
#           CODEX_ENV=<env-id> names a saved Cloud environment; without it the CLI finds the
#           environment from the folder it runs in, which is the sandbox's checkout.
#           SANDBOX_DIR=<path> is that checkout (default ~/Documents/naia-sandbox).

source "$(dirname "$0")/lib.sh"

CODEX_VERSION="${CODEX_VERSION:-0.177.1}"
PREFIX="$HOME/.naia-spike/codex-$CODEX_VERSION"
export CODEX_HOME="$HOME/.naia-spike/codex-home"
CODEX="$PREFIX/node_modules/.bin/codex"
PID_FILE="$RESULTS_DIR/09-codex.pid"
SANDBOX_DIR="${SANDBOX_DIR:-$HOME/Documents/naia-sandbox}"

# The ${var[@]+...} form below keeps macOS's bash 3.2 from failing on an empty array.
thread_args=()
[[ -n "${CODEX_MODEL:-}" ]] && thread_args+=(-m "$CODEX_MODEL")
[[ -n "${CODEX_ENV:-}" ]] && thread_args+=(--env "$CODEX_ENV")

require_install() {
  [[ -x "$CODEX" ]] || { echo "Run ./09-codex.sh install first." >&2; exit 1; }
}

# What NaIA would send: the task, a launch code, and the marks that tie the work to the launch.
launch_prompt() {
  local issue="$1" code="$2"
  cat <<PROMPT
You are working unattended in this repository for its owner. Your task is issue #$issue; your launch code is $code.

1. Before anything else, comment on issue #$issue with exactly this first line, then a second line saying "Claimed by a Codex cloud task.":
   <!-- naia:claim launch=$code engine=codex -->
2. Read the issue's comments again. If an earlier comment already holds a naia:claim marker with a different launch code, comment "Yielding: already claimed." and stop without changing anything.
3. Otherwise do the issue as AGENTS.md says. Name the branch codex/<short-name>-$issue, open a pull request into main whose description says "Closes #$issue", and end that description with:
   <!-- naia: engine=codex launch=$code -->
PROMPT
}

case "${1:-}" in
  install)
    need npm
    echo "This downloads @openai/codex@$CODEX_VERSION from npm into $PREFIX."
    confirm "Continue?" || exit 1
    mkdir -p "$PREFIX" "$CODEX_HOME"
    npm install --prefix "$PREFIX" "@openai/codex@$CODEX_VERSION"
    "$CODEX" --version
    ;;
  login)
    require_install
    "$CODEX" login
    ;;
  launch)
    require_install
    issue="${2:?usage: ./09-codex.sh launch <issue>}"
    code="$(new_nonce)"
    out="$RESULTS_DIR/09-launch-$(stamp)-$code.jsonl"
    cd "$SANDBOX_DIR"
    nohup "$CODEX" exec --cloud --json ${thread_args[@]+"${thread_args[@]}"} \
      "$(launch_prompt "$issue" "$code")" </dev/null >"$out" 2>"$out.stderr" &
    echo "$!" >"$PID_FILE"
    echo "Started pid $! detached. launch=$code   events: $out"
    ;;
  ask)
    require_install
    prompt="${2:?usage: ./09-codex.sh ask \"<prompt>\"}"
    out="$RESULTS_DIR/09-ask-$(stamp).jsonl"
    cd "$SANDBOX_DIR"
    set +e
    "$CODEX" exec --cloud --json ${thread_args[@]+"${thread_args[@]}"} "$prompt" \
      </dev/null >"$out" 2>"$out.stderr"
    echo "exit=$?   saved: $out"
    set -e
    cat "$out"
    grep -v -e "Untrusted project-local" -e "Reading additional input" "$out.stderr" || true
    ;;
  resume)
    require_install
    thread="${2:?usage: ./09-codex.sh resume <thread-uuid> \"<message>\"}"
    message="${3:?usage: ./09-codex.sh resume <thread-uuid> \"<message>\"}"
    out="$RESULTS_DIR/09-resume-$(stamp).jsonl"
    cd "$SANDBOX_DIR"
    set +e
    "$CODEX" exec --cloud --json resume "$thread" "$message" </dev/null >"$out" 2>"$out.stderr"
    echo "exit=$?   saved: $out"
    set -e
    cat "$out"
    grep -v -e "Untrusted project-local" -e "Reading additional input" "$out.stderr" || true
    ;;
  signal)
    sig="${2:?usage: ./09-codex.sh signal <HUP|INT|TERM|KILL>}"
    pid="$(cat "$PID_FILE")"
    kill "-$sig" "$pid"
    echo "Sent SIG$sig to pid $pid at $(date -u +%H:%M:%S) UTC."
    ;;
  *)
    sed -n '2,18p' "$0"
    exit 1
    ;;
esac
