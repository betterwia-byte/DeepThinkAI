#!/bin/sh
# Copies the demo project into a fresh folder for recording. Usage: demos/video/prepare.sh <empty-folder>
set -e
[ -n "$1" ] || { echo "usage: $0 <empty-folder>"; exit 2; }
HERE=$(cd "$(dirname "$0")" && pwd)
mkdir -p "$1"
cp -R "$HERE/../../evals/thinking/dev/EXP-05-D/workspace/." "$1/"
echo "Demo project copied to $1"
