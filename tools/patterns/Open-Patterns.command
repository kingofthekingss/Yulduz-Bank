#!/bin/bash
set -eu
cd "$(dirname "$0")"
cli="/Applications/Visual Studio Code.app/Contents/Resources/app/bin/code"
if [ ! -x "$cli" ]; then cli="$HOME/Applications/Visual Studio Code.app/Contents/Resources/app/bin/code"; fi
if [[ ! -f ../../PATTERNS.md || ! -f Yulduz-Patterns.code-workspace ]]; then
  echo "Launch this file from tools/patterns in the Yulduz Bank repository."
  exit 1
fi
exec "$cli" --new-window --extensionDevelopmentPath="$PWD/Yulduz-Navigator" "$PWD/Yulduz-Patterns.code-workspace"
