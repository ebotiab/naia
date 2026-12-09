#!/usr/bin/env bash
# Checks 9 and 12: the new Codex CLI (0.175.0) against Codex Cloud.
#
# It installs that version in its own folder with its own settings folder, so the
# Codex you already use (and its saved sessions) is left untouched.
#
# Usage: ./09-codex.sh install
#        ./09-codex.sh login
#        ./09-codex.sh run <env-id> "<prompt>"      starts a cloud task, detached
#        ./09-codex.sh resume <thread-uuid> "<message>"
#        ./09-codex.sh signal <HUP|INT>             signals the last detached run
#
# Optional: CODEX_MODEL=<model> to test choosing the model per launch (check 12).

source "$(dirname "$0")/lib.sh"

CODEX_VERSION="0.175.0"
PREFIX="$HOME/.naia-spike/codex-$CODEX_VERSION"
export CODEX_HOME="$HOME/.naia-spike/codex-home"
CODEX="$PREFIX/node_modules/.bin/codex"
PID_FILE="$RESULTS_DIR/09-codex.pid"

model_args=()
[[ -n "${CODEX_MODEL:-}" ]] && model_args=(-m "$CODEX_MODEL")

require_install() {
  [[ -x "$CODEX" ]] || { echo "Run ./09-codex.sh install first." >&2; exit 1; }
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
  run)
    require_install
    env_id="${2:?usage: ./09-codex.sh run <env-id> \"<prompt>\"}"
    prompt="${3:?usage: ./09-codex.sh run <env-id> \"<prompt>\"}"
    out="$RESULTS_DIR/09-run-$(stamp).jsonl"
    # The ${var[@]+...} form keeps macOS's bash 3.2 from failing on an empty array.
    nohup "$CODEX" exec --cloud --env "$env_id" --json \
      ${model_args[@]+"${model_args[@]}"} "$prompt" \
      >"$out" 2>"$out.stderr" &
    echo "$!" >"$PID_FILE"
    echo "Started pid $! detached. Events: $out"
    echo "Follow them: tail -f $out"
    ;;
  resume)
    require_install
    thread="${2:?usage: ./09-codex.sh resume <thread-uuid> \"<message>\"}"
    message="${3:?usage: ./09-codex.sh resume <thread-uuid> \"<message>\"}"
    out="$RESULTS_DIR/09-resume-$(stamp).jsonl"
    "$CODEX" exec --cloud resume "$thread" --json "$message" | tee "$out"
    ;;
  signal)
    sig="${2:?usage: ./09-codex.sh signal <HUP|INT>}"
    pid="$(cat "$PID_FILE")"
    kill "-$sig" "$pid"
    echo "Sent SIG$sig to pid $pid. Now check in ChatGPT whether the cloud task is still running."
    ;;
  *)
    sed -n '2,16p' "$0"
    exit 1
    ;;
esac
