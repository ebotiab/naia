#!/usr/bin/env bash
# The copy of NaIA that stays running on the owner's Mac. `make install`, `make uninstall`.
#
#   naia-service.sh install     Bring `main` into ~/.naia/app, build it, and have macOS keep it
#                               running (from login on) at http://localhost:6242. Safe to repeat:
#                               it also repairs a copy that an update left half done.
#   naia-service.sh uninstall   Stop it and forget it. The copy and the owner's data stay.
#
# The running copy is its own git checkout of `main`, apart from every working copy: nothing an
# agent edits in a worktree reaches it. After this, it changes only when the owner presses
# "Update NaIA" in the visor (backend/src/naia/version.py), or runs `make install` again.
#
# It listens on its own port, so `make dev` (8000 and 5173) still works beside it.
#
# For a trial beside the real one, every name can be given: NAIA_APP (the folder), NAIA_REPO
# (where `main` comes from), NAIA_PORT, NAIA_LABEL. A trial copy still runs with the owner's
# logins and reads and writes his data in ~/.naia, his record included: give its plist a
# NAIA_DATA_FILE of its own before it updates anything.
set -euo pipefail

here=$(cd "$(dirname "$0")/.." && pwd)
app=${NAIA_APP:-$HOME/.naia/app}
port=${NAIA_PORT:-6242}
label=${NAIA_LABEL:-dev.naia.app}
plist="$HOME/Library/LaunchAgents/$label.plist"
log="$HOME/.naia/$label.log"
domain="gui/$(id -u)"

say() { printf '%s\n' "$*"; }
fail() { printf 'NaIA: %s\n' "$*" >&2; exit 1; }

stop() {
  launchctl bootout "$domain/$label" >/dev/null 2>&1 || true
  # bootout returns before the service is gone, and a second one cannot start until it is.
  for _ in $(seq 1 50); do
    launchctl print "$domain/$label" >/dev/null 2>&1 || return 0
    sleep 0.2
  done
  fail "macOS did not stop the copy that was running ($label). Nothing else was changed."
}

# xml <text>: the text, safe inside a plist's <string>.
xml() { printf '%s' "$1" | sed -e 's/&/\&amp;/g' -e 's/</\&lt;/g' -e 's/>/\&gt;/g'; }

install() {
  case "$port" in *[!0-9]* | "") fail "NAIA_PORT must be a number, not '$port'." ;; esac
  [ "$(uname)" = "Darwin" ] || fail "not installed: it stays running through macOS's launchd, and this is not a Mac."
  for tool in git uv npm node gh curl; do
    command -v "$tool" >/dev/null 2>&1 || fail "not installed: $tool is missing. Run make doctor."
  done
  repo=${NAIA_REPO:-$(git -C "$here" remote get-url origin 2>/dev/null || true)}
  [ -n "$repo" ] || fail "not installed: this checkout has no origin to bring main from."

  say "Bringing main into $app"
  if [ -d "$app/.git" ]; then
    git -C "$app" remote set-url origin "$repo"
  else
    [ ! -e "$app" ] || fail "not installed: $app exists and is not a copy of NaIA. Move it away first."
    mkdir -p "$(dirname "$app")"
    git clone --quiet --no-checkout "$repo" "$app"
  fi
  git -C "$app" fetch --quiet origin main
  git -C "$app" checkout --quiet --detach origin/main
  commit=$(git -C "$app" rev-parse HEAD)

  say "Installing its packages and building the visor (about a minute)"
  # From here the folder holds the new code. If a step fails, a copy that was already running
  # keeps running on the code it loaded, over folders that are half new: say so.
  half="main is in $app but could not be made ready. If NaIA was running it still is, on its old code: fix what failed above and run make install again."
  (cd "$app/backend" && uv sync --frozen --no-dev --quiet) || fail "$half"
  (cd "$app/frontend" && npm ci --no-audit --no-fund --silent && npm run --silent build) || fail "$half"
  (cd "$app/backend" && .venv/bin/python -c "import naia.api.main") || fail "$half"

  # launchd starts it with almost no PATH: give it where this shell found the tools an update
  # and the GitHub CLI need.
  path=""
  for tool in uv npm node git gh; do
    folder=$(dirname "$(command -v "$tool")")
    case ":$path:" in *":$folder:"*) ;; *) path="$path:$folder" ;; esac
  done
  path="${path#:}:/usr/bin:/bin:/usr/sbin:/sbin"

  mkdir -p "$(dirname "$plist")" "$(dirname "$log")"
  stop
  : >"$log"
  cat >"$plist" <<EOF
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>Label</key><string>$(xml "$label")</string>
  <key>ProgramArguments</key>
  <array>
    <string>$(xml "$app/backend/.venv/bin/uvicorn")</string>
    <string>naia.api.main:app</string>
    <string>--host</string><string>127.0.0.1</string>
    <string>--port</string><string>$port</string>
    <string>--no-access-log</string>
  </array>
  <key>WorkingDirectory</key><string>$(xml "$app/backend")</string>
  <key>EnvironmentVariables</key>
  <dict>
    <key>PATH</key><string>$(xml "$path")</string>
    <key>NAIA_INSTALL_FOLDER</key><string>$(xml "$app")</string>
    <key>NAIA_VISOR_ORIGINS</key><string>["http://localhost:$port","http://127.0.0.1:$port"]</string>
  </dict>
  <key>RunAtLoad</key><true/>
  <key>KeepAlive</key><true/>
  <key>StandardOutPath</key><string>$(xml "$log")</string>
  <key>StandardErrorPath</key><string>$(xml "$log")</string>
</dict>
</plist>
EOF
  launchctl bootstrap "$domain" "$plist" || fail "it is installed, and macOS refused to start it. See $plist."

  # It is this copy that must answer, at this commit: another program may hold the port.
  for _ in $(seq 1 60); do
    answer=$(curl -fsS --max-time 2 "http://127.0.0.1:$port/api/version" 2>/dev/null || true)
    case "$answer" in
      *"\"commit\":\"$commit\""*)
        say "NaIA is running: http://localhost:$port"
        say "It starts by itself when you log in, and tells you when a newer version is ready."
        return 0 ;;
    esac
    sleep 0.5
  done
  fail "it is installed and macOS keeps starting it, but it did not answer at http://localhost:$port. Its log: $log"
}

uninstall() {
  stop
  rm -f "$plist"
  say "NaIA no longer runs by itself. Its copy is still in $app, and your data in ~/.naia."
}

case "${1:-}" in
  install) install ;;
  uninstall) uninstall ;;
  *) say "usage: naia-service.sh install | uninstall"; exit 2 ;;
esac
