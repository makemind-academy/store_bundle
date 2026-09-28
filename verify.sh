#!/bin/bash
# store-bundle — verified in AppPlayer. Prerequisites: tools/appplayer.py header.
set -euo pipefail
cd "$(dirname "$0")"
echo "   [1/3] bundle is only json"
BUILDISH=$(find unmanned_store.mbd -type f ! -name '*.json' | wc -l | tr -d ' ')
[ "$BUILDISH" -eq 0 ] || { echo "   bundle contains non-json files"; exit 1; }
echo "   [2/3] store_server (dart analyze)"
( cd store_server && dart pub get >/dev/null && dart analyze | tail -1 )
echo "   [3/3] open in AppPlayer, walk it, capture"
rm -f captures/*.png
python3 verify.py
COUNT=$(ls captures/*.png | wc -l | tr -d ' ')
[ "$COUNT" -eq 4 ] || { echo "   expected 4 captures, got $COUNT"; exit 1; }
