#!/usr/bin/env sh
# Build independent DSi homebrew from generated renderer assets.
set -eu
cd "$(dirname "$0")"
test -s ../data/index.bin
test -s ../data/pages.bin
test -s ../data/metadata.json
mkdir -p nitrofs/credits
for f in index.bin pages.bin atlas.bin; do
    rm -f "nitrofs/$f"
    ln "../data/$f" "nitrofs/$f" 2>/dev/null || cp "../data/$f" "nitrofs/$f"
done
python3 tools/make_nav.py ../data nitrofs --app SahihDSi
# Preserve exact entry mapping, source notices and fonts required for attribution.
sha256sum ../data/corpus.json ../data/metadata.json > nitrofs/credits/corpus-hashes.txt
for f in ../data/README.md ../data/LICENSE.txt ../data/LICENSE.md ../data/SOURCE.md ../data/PROVENANCE.md ../data/VERIFICATION.json ../data/verification.json; do
    [ ! -f "$f" ] || cp "$f" nitrofs/credits/
done
cp licenses/* nitrofs/credits/
cp ../data/source/*.yml ../data/source/COMMIT.txt nitrofs/credits/
[ ! -d ../data/licenses ] || cp ../data/licenses/* nitrofs/credits/
[ ! -d ../data/credits ] || cp ../data/credits/* nitrofs/credits/
rm -f SahihDSi.nds
make -j2
