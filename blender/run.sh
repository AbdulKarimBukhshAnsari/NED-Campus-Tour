#!/bin/sh
# Runs one Blender script at a time: blender/run.sh path/to/script.py [args...]
# Waits for .lock/blender, and always releases it, even if Blender crashes.
root=$(cd "$(dirname "$0")/.." && pwd)
bin=${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender}
script=$1; shift
mkdir -p "$root/.lock"
until mkdir "$root/.lock/blender" 2>/dev/null; do echo "waiting for .lock/blender"; sleep 3; done
trap 'rmdir "$root/.lock/blender"' EXIT
trap 'exit 130' INT TERM
"$bin" -b --factory-startup --python-exit-code 1 -P "$script" -- "$@"
