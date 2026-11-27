#!/bin/bash
# Create the shared ACE checkout: official ace-agent/ace at 82709de + capstone patches 01 and 03.
# Usage: bash setup_ace.sh /path/to/ace-finer-work [/path/to/.env to copy]
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DEST="${1:?give the folder to create, e.g. ~/ace-finer-work}"
ENVSRC="${2:-}"
[ -e "$DEST" ] && { echo "$DEST already exists, not touching it"; exit 1; }
git clone https://github.com/ace-agent/ace.git "$DEST"
cd "$DEST"
git checkout -b capstone 82709de050e1db6e6ef2f07bcb0393560b94992a
git apply "$HERE/../patches/01-gpt5-temperature.patch"
git apply "$HERE/../patches/03-together-no-thinking.patch"
git commit -qam "Apply capstone patches 01 and 03"
[ -n "$ENVSRC" ] && cp "$ENVSRC" .env
uv sync
echo "setup done: $DEST at $(git rev-parse --short HEAD) (base 82709de + patches 01, 03)"
