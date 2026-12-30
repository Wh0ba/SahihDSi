#!/usr/bin/env bash
# Build source distribution into a new, isolated work directory. Never changes
# bundled source files, original corpora or any physical DSi/SD/firmware.
set -euo pipefail
root=$(cd "$(dirname "$0")" && pwd)
out="${1:-$root/.build-compact}"
workers="${WORKERS:-6}"
if test -e "$out"; then echo "Refusing to overwrite existing output: $out" >&2; exit 2; fi
test -n "${WONDERFUL_TOOLCHAIN:-}" || { echo 'Set SDK env vars (see repro/README.md) first' >&2; exit 2; }
test -n "${BLOCKSDS:-}" && test -n "${BLOCKSDSEXT:-}"
mkdir -p "$out/main/data" "$out/supplement/data"
out=$(cd "$out" && pwd)
# Independently verify exact main corpus against bundled digitization.
python3 "$root/tools/restore_corpus.py"
python3 "$root/tools/check_sahih_corpus.py"
(cd "$root/fonts" && sha256sum -c SHA256SUMS)
cp "$root/data/corpus.json" "$out/main/data/corpus.json"
cp "$root/data/supplement.json" "$out/supplement/data/corpus.json"
python3 "$root/tools/render_reader.py" "$out/main" --body-size 20 --workers "$workers"
python3 "$root/tools/render_reader.py" "$out/supplement" --body-size 20 --workers "$workers"
python3 "$root/tools/verify_reader.py" "$out/main" --fast
python3 "$root/tools/verify_reader.py" "$out/supplement" --fast
mkdir -p "$out/baseline"
python3 "$root/tools/merge_reader.py" "$out/baseline" "$out/main" "$out/supplement"
python3 "$root/tools/verify_reader.py" "$out/baseline" --fast
# Compare deterministic generated asset hashes, not compressed NDS timestamp/host-dependent bytes.
python3 - "$root/qa/merged/render-summary.json" "$out/baseline/data/render-summary.json" <<'PY'
import json,sys
a,b=[json.load(open(p)) for p in sys.argv[1:]]
for k in ['pages','books','chapters','records','source_body_tokens','size_bytes','pages_sha256','index_sha256','metadata_sha256','source_sha256','segments_sha256']:
    assert a[k]==b[k], f'Asset hash/count mismatch for {k}. Check pinned font/Pillow/RAQM stack.'
print('Reproducible merged asset hashes verified.')
PY
# Lossless layout representation: reusable connected ink masks + C blit commands.
python3 "$root/tools/build_component_atlas.py" "$out/baseline" "$out/SahihDSi" --workers "$workers"
python3 "$root/tools/verify_components.py" "$out/SahihDSi" "$out/baseline"
python3 - "$root/qa/compact/render-summary.json" "$out/SahihDSi/data/render-summary.json" <<'PYHASH'
import json,sys
a,b=[json.load(open(p)) for p in sys.argv[1:]]
for k in ['pages','books','chapters','records','source_body_tokens','size_bytes','atlas_bytes','atlas_components','pages_sha256','index_sha256','atlas_sha256','metadata_sha256','source_sha256']:
    assert a[k]==b[k],f'Compact deterministic asset mismatch {k}'
print('Exact compact asset hashes verified.')
PYHASH
cp -r "$root/native" "$out/SahihDSi/native"
ln -s "$root/fonts" "$out/SahihDSi/fonts"
mkdir -p "$out/SahihDSi/data/source" "$out/SahihDSi/data/credits" "$out/SahihDSi/data/licenses"
cp "$root/data/PROVENANCE.md" "$root/data/verification.json" "$out/SahihDSi/data/"
cp "$root/data/source/"*.yml "$root/data/source/COMMIT.txt" "$out/SahihDSi/data/source/"
cp "$root/data/licenses/"* "$out/SahihDSi/data/licenses/"
cp "$root/data/"{SUPPLEMENT-PROVENANCE.md,supplement-audit.json,supplement-manifest.json,supplement-hadith-api-REFERENCES.md,supplement-hadith-api-UNLICENSE.txt} "$out/SahihDSi/data/credits/"
(cd "$out/SahihDSi/native" && ./build.sh)
python3 "$root/qa/check_rom.py" "$out/SahihDSi" "$out/SahihDSi/native/SahihDSi.nds"
echo "Complete: $out/SahihDSi/native/SahihDSi.nds"
