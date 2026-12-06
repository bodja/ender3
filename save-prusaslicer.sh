#! /bin/bash
# Copies the PrusaSlicer presets into the repo, so a slicer reset is recoverable.
set -e

if [ -n "$1" ]; then
  src="$1"
elif [ "$(uname)" = Darwin ]; then
  src="$HOME/Library/Application Support/PrusaSlicer"
else
  echo "no known PrusaSlicer config directory on $(uname): pass its path" >&2
  echo "usage: ${BASH_SOURCE[0]} <path to the PrusaSlicer config directory>" >&2
  exit 1
fi
dest="$( dirname -- "${BASH_SOURCE[0]}" )/slicer"

if [ ! -d "$src/filament" ]; then
  echo "no prusaslicer presets under: $src" >&2
  echo "usage: ${BASH_SOURCE[0]} [path to the PrusaSlicer config directory]" >&2
  exit 1
fi

rm -rf "$dest"
mkdir -p "$dest"
for dir in filament print printer; do
  [ -d "$src/$dir" ] && cp -R "$src/$dir" "$dest/"
done

echo "saved $(find "$dest" -name '*.ini' | wc -l | tr -d ' ') presets to slicer/"
