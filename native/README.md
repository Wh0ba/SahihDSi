# Arabic offline DSi reader (shared native code)

This standalone Nintendo DSi reader is built separately for HisnDSi and SahihDSi using data from their own renderer outputs. It is not a modification of the Qur'an reader. The same low-memory reader handles a small collection or tens of thousands of source entries on DS/DSi hardware.

## Controls

- Right / R: previous screen; Left / L: next, consistent with right-to-left reading.
- X: browse books (or topics when only one book); Y: browse chapters (or entries of current topic).
- In browse lists: Up/Down one item, Left/L next four, Right/R previous four, Select last, Start first; A or tap opens. Book A opens chapter list; chapter A opens its first screen, Y opens its entry list. B goes back.
- A saves a bookmark; B returns to bookmark. Select toggles night mode. Start opens More.
- More options: day/night, browse current chapter entries, direct entry ordinal jump, about/source credits, find exact source number within current book, return.
- Numeric keypad: enter entry ordinal or exact source label (depending on mode), tap Go; CLR/DEL clear/delete digits. Hardware without touch: Up/Down ±1, Left/Right ±10, L/R ±100, Select last, Y clears, A goes, B backs out.
- Source-number lookup uses exact pure integer edition labels, scoped to current book and returns first matching occurrence; use app Entry ordinal to browse repeated-number variants and nonnumeric headings/context. No universal hadith numbering claim.

The bottom screen displays a chapter/topic title, app entry ordinal, current screen part, total screens, navigation and status. The upper screen shows exact arranged Arabic text and source reference metadata as supplied by renderer. Navigation labels can ellipsize long titles; full original titles and references are maintained in record data and rendered heading screens.

## Persistence

Works without writable SD. If an SD or FAT root is available, auto-resume uses two alternating 32-byte settings slots in `sd:/data/HisnDSi/` or `sd:/data/SahihDSi/` (FAT alternative permitted). Includes record checksum, index fingerprint, sequence and range validation; interrupted newest save can fall back to previous valid slot. No NAND mounting/writes, no other apps’ saves, no network, no music or audio. Physical power-loss atomicity is not guaranteed.

## Rebuild

Requires BlocksDS 2.1.0, Wonderful ARM GCC 16.2.0, Python 3 + Pillow RAQM for metadata font rendering, system Noto Naskh Arabic and DejaVu Sans fonts. The original article corpus and renderer must first produce `data/{pages.bin,index.bin,metadata.json}`. Set SDK PATH, BLOCKSDS, BLOCKSDSEXT, WONDERFUL_TOOLCHAIN then run `cd native && ./build.sh`. This generates navigational metadata, packs all text pages and source provenance/attribution into NitroFS, and compiles the native app. No runtime external data required. Keep original edition text and citations; do not silently invent references or grades.

Native page format `ARDI` + v1 + page count, 16-byte LE entries offset/size/book/chapter/record; 4bpp 256x192 LZ10. `ARNV` fixed-width indexed lists and `ARNO` sorted numeric source map are validated against every renderer page. Data structures are loaded lazily from NitroFS, not allocated as a 350-MiB in-RAM corpus. The static decoded page is 24,576 bytes and compressed buffer bounded to 32 KiB. Header/offset/length/identifier and LZ10 backreference guards reject malformed input safely.

## Host QA

Compile the shared reader and save state host tests:

    cc -O1 -std=c11 -D_POSIX_C_SOURCE=200809L -Wall -Wextra -Werror -fsanitize=address,undefined -g source/book.c source/state.c tests/test_reader.c -o /tmp/ards-reader-test
    ASAN_OPTIONS=detect_leaks=0 /tmp/ards-reader-test nitrofs/index.bin nitrofs/pages.bin nitrofs/nav.bin nitrofs/labels.bin nitrofs/numbers.bin

Tests decode every real page, validate mapping and all book/chapter/entry navigation, numeric source lookup and interrupted settings fallback. See application QA for actual melonDS evidence, not merely the compile or host tests. Physical DSi remains unverified until tested.
