# SahihDSi 1.1 Compact • offline Arabic hadith library

A standalone Nintendo DSi homebrew reader for the complete selected OpenITI digital editions of Sahih al-Bukhari and Sahih Muslim, plus separately attributed and clearly labeled selections from the Four Sunan. No outside runtime data, account, network, music or audio. Launch the separately supplied .nds in DSi mode from a homebrew launcher. This repository is the full rebuildable source distribution. The verified compact .nds is 62,144,512 bytes (59.27 MiB), SHA-256 932800e60360df30e7ebfc8cd542c215e83b026e06fe8c4e0389d4dee130655c. This source-only package excludes the ROM; the matching GitHub repository offers verified compressed ROM parts separately.

## Verified NDS download

[Download and reconstruct the compact ROM from the five verified GitHub parts](release/compact/README.md). No compiler is required if you only want to use the ROM.

## Compact edition

Native C composes the exact shaped Arabic ink-component masks at runtime from reusable atlas and placement records, retaining all diacritics/ligatures and layout **pixel-for-pixel** relative to the previous 482,844,672-byte release. This is a lossless native compositor, not a full runtime Unicode shaping engine. No entry, screen, page pixel, reference or navigation option was removed. Native host verification decoded 75,621 pages and independent verification compared all 1,858,461,696 packed image bytes. Actual melonDS 1.1 captured 56 complete top and bottom screen pairs: every pixel exactly matched the original ROM. Emulator restart and bookmark restore passed. Physical DSi/TWL-mode performance remains untested.

## Contents and scope

- `data/corpus.json.gz` (restore byte-identical `data/corpus.json` with the included script): 20,791 ordered main reader entries, including the complete two selected digitized bodies, author introductions, headings, and context. 14,596 numbered source passages; repeated transmission labels retained. Classical Arabic text as distributed without artificially supplied vowels.
- `data/supplement.json`: 5,599 strictly matched selected reports from Abu Dawud, Ibn Majah, al-Tirmidhi, and al-Nasa'i. The displayed source text is licensed OpenITI digitization; the named al-Albani grade is specifically **as reported by Hadith API**, not an independently recertified judgement. This is not the full Four Sunan and we have not authenticated every grade against printed scholarly works.
- Integrated library: **6 collection tabs, 337 chapters, 26,390 reader entries, 75,621 reading screens**, including non-hadith headings/context/prefaces; not a count of unique hadiths.
- Main source numbering has edition-specific ranges, repeat labels and small numbering gaps documented in `data/PROVENANCE.md`. Do not assign universal numbers or infer authenticity from contextual text. In particular Imam Muslim's introduction discusses weak narrations; it is clearly separated from the numbered collection.
- Exact chosen original OpenITI sources and YAML records in `data/source/` and `data/supplement-source/openiti/`. OpenITI sources, metadata, transformations, counts and integrity hashes are documented. No translations or raw Hadith API editions are bundled.
- Shared native code, font assets and pinned SDK recipe, source generation/verification, and independent build/test evidence.
- Generated hundreds-of-megabytes page bitmap/index/line-manifest files, SDK binary archives, emulator BIOS/firmware and ROM are not in this source-only ZIP.

## Reproduce the data

Python 3.12 recommended. The exact tested rasterization versions are in `qa/RENDER-ENVIRONMENT.txt`; pinned Pillow, NumPy and fontTools in `requirements.txt`. A system C compiler, bash, GNU make and SHA256 tooling are required. Fonts included unchanged with original licenses and exact hashes.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python tools/restore_corpus.py
python tools/check_sahih_corpus.py
```

GitHub stores the exact 19,441,454-byte main corpus compressed in `data/corpus.json.gz`; the restore script checks its exact decompressed SHA-256. The main source extractor is `python tools/build_sahih_corpus.py`; it regenerates the main corpus and verification summary from the exact supplied OpenITI raw bytes. The separate source-span checker independently validates every source line.

The supplied supplement JSON already has its final checked contents and requires **no download** for the normal reader build. If independently reproducing the supplementary source-alignment evidence, you may run the pinned optional data fetch and derivation:

```sh
python data/fetch_supplement.py
python data/prepare_supplement.py
```

The optional fetch retrieves the four grade-reference editions via the exact pinned upstream paths, verifies every hash, and writes local audit files only. Those raw edition files are unnecessary to build the reader and must not be redistributed without applicable permission.

## Build the integrated native ROM

Install a full BlocksDS 2.1.0 / Wonderful ARM GCC 16.2.0 environment using the pinned optional recipe in `repro/README.md`, or point the environment variables to an existing exact compatible SDK. No SDK binaries are bundled. On Linux with the environment configured:

```sh
./rebuild_compact.sh
```

This default is the 1.1 compact build; `rebuild.sh` is a compatibility alias. For the older full-page ROM source see [baseline source commit 2209faa](https://github.com/Wh0ba/SahihDSi/tree/2209faa5887a9cd3b2ee5530f34fe0793ae1c9cd).

This creates a **new** build directory `.build-compact/`. To specify a different unused directory, pass it as the first argument. Set `WORKERS=4` if the host has limited CPU/RAM. It independently renders main and supplemental corpus segments at the tested body size, verifies all page/index/text mapping, merges the exact page streams, compares deterministic hashes against the verified merged result, then generates and independently verifies the lossless reusable component atlas, checks final compact hashes, generates native navigation assets and compiles NitroFS into `.build-compact/SahihDSi/native/SahihDSi.nds`. Allow several GB free disk space and sufficient time for the 75,621 reading screens; generated work files may be safely archived separately after verification. It does not modify any physical DSi or SD card.

Review `native/README.md` for controls, native tests, save behavior and the low-memory reader design. See QA reports/logs under `qa/compact` and its emulator subfolder for exact release evidence; baseline QA remains under `qa/merged`. The one-command wrapper is supplied from the verified individual render/conversion/build steps; the complete wrapper has not been re-run from a fresh SDK installation. Physical DSi behavior and long-term save persistence need independent hardware trials; no guarantee of scholarly certification or error-free OCR is made. Final visible read-only edition details and grade assignments should be checked against printed reliable editions or qualified scholars when used for religious rulings.

## Rights

The historical Arabic works are public domain. OpenITI digitization and this derived reading dataset are licensed **CC BY-NC-SA 4.0**; source attribution and share-alike restrictions retained. Noncommercial/private use only under the provided data license. Original Amiri and Noto fonts are SIL OFL; original DejaVu notices retained. SDK recipe and upstream license files are included, not binaries. Only factual grading attribution fields are pulled from the pinned Hadith API grade source, not raw modern translations or editorial text. See `LICENSES.md`, `data/PROVENANCE.md` and `data/SUPPLEMENT-PROVENANCE.md`.
