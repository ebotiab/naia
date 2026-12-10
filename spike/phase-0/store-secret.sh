#!/usr/bin/env bash
# Store a secret in the macOS Keychain. It asks for the value without echoing it,
# so the value never appears in a file, in shell history or in a chat.
#
# Usage: ./store-secret.sh routine-fire-url
#        ./store-secret.sh routine-fire-token

source "$(dirname "$0")/lib.sh"

name="${1:?usage: ./store-secret.sh <name>}"

echo "Paste the value for '$name' and press Enter (it is not shown; you are asked twice)."
security add-generic-password -U -s "$KEYCHAIN_SERVICE" -a "$name" -w
echo "Stored '$name' in the Keychain under service '$KEYCHAIN_SERVICE'."
