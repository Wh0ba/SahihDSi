# SahihDSi — lossless compact build

This is the isolated compact native build of the original tested SahihDSi
reader. All six collection names, 337 chapter groups, 26,390 source entries
and 75,621 screen boundaries are unchanged. The full original raster image
of every screen is exactly reconstructed (no font approximation, Unicode
normalization, missing diacritics, omitted reports, or reduced resolution).

## Controls and save compatibility

Open the NDS through your usual DSi homebrew launcher. No external assets,
network, accounts or audio are needed.

- Left/L: next screen; Right/R: previous (right-to-left reading).
- X: select book; Y: browse chapters of current book. Chapter A opens first
  screen, Y browses its entries. Touch rows/buttons supports the same actions.
- A: save bookmark; B: return to bookmark; Select: day/night.
- Start: more options, including numeric app entry jump and exact integer
  source-number lookup scoped to current book (first occurrence for repeated
  edition labels; browse entry ordinals for other variants and headings).
- More > Jump by entry number: use numeric touch keypad, or D-pad ±1/±10 and
  L/R ±100; Select selects the last entry. A opens, B returns.
- Optional writable SD: automatic resume/bookmark is stored only in
  `sd:/data/SahihDSiCompact/` or the equivalent FAT path. The old large-ROM
  reader's save folder is not touched; prior bookmarks are not automatically
  imported. Alternating checksummed settings slots are independently checked.

## What changed

The original ~460.5 MiB NDS encoded each 256x192 screen as an independent
LZ10-compressed 4bpp bitmap. This variant stores an exact dictionary of
8-connected nonzero bitmap components and their placements. All pixels are
kept at the original antialiased 16 grayscale levels. There is no text
shaping at runtime; source references and original Arabic remain as before.

- `atlas.bin`: `ACMP` v1, little-endian u32 component count, then 12-byte
  descriptors `<IIHH>`: absolute offset, packed byte length, width, height.
  Payloads are tightly packed row-major 4bpp (even low nibble, odd high).
- `index.bin`: `ACDI` v1 with the same 16-byte page rows as the full reader.
- `pages.bin`: page record `<HH>` count, flags=0, followed by exactly
  count×5 bytes: uint24LE component ID, uint8 x, uint8 y.
- Decoder validates every offset, dimension, packed length, command count,
  placement rectangle, and high component ID; max compositing reconstructs
  exact pixels, including original frame rectangles.
- Small file prefix is loaded in RAM (bounded at 2 MiB): all 1.2 MiB
  descriptors + first 512 KiB frequent shape payload for this corpus.
  Additional 128×2KiB small component and 4×24KiB large-mask caches are
  bounded; if allocations fail, the decoder falls back to checked file reads.
  No entire atlas or full corpus is allocated in RAM.

## Rebuild and verify

Needs BlocksDS 2.1.0 / Wonderful ARM GCC16.2.0; Python 3.10+, Pillow RAQM and
fontTools for labels; pinned Amiri-Regular, Noto Naskh Arabic and DejaVu Sans
fonts in project/native fonts directory or documented system paths.
First produce exact component data using the project-level generator from
the unchanged full-render pages and verified corpus. Place these files at
`../data/{index.bin,pages.bin,atlas.bin,metadata.json,corpus.json}`, with
the source/credit records exactly as in the full project.
Then set WONDERFUL_TOOLCHAIN, BLOCKSDS, BLOCKSDSEXT and PATH and run:

    ./build.sh

This packs separate provenance and attribution notices (OpenITI
CC BY-NC-SA 4.0 and the supplied supplementary grade-metadata notices),
the source identity hashes, fonts' notices and all runtime data into
the NDS. Keep the compact files private/noncommercial.

Native tests:

    cc -O2 -std=c11 -D_POSIX_C_SOURCE=200809L -Wall -Wextra -Werror -fsanitize=address,undefined -g source/book.c source/compact.c source/state.c tests/test_compact.c -o /tmp/ards-compact-guards
    ASAN_OPTIONS=detect_leaks=0 /tmp/ards-compact-guards

    cc -O2 -std=c11 -D_POSIX_C_SOURCE=200809L -Wall -Wextra -Werror -fsanitize=address,undefined -g source/book.c source/compact.c source/state.c tests/test_reader.c -o /tmp/ards-compact-test
    ASAN_OPTIONS=detect_leaks=0 /tmp/ards-compact-test nitrofs/index.bin nitrofs/pages.bin nitrofs/nav.bin nitrofs/labels.bin nitrofs/numbers.bin

    cc -O2 -std=c11 -D_POSIX_C_SOURCE=200809L -Wall -Wextra -Werror source/book.c source/compact.c source/state.c tests/test_exact.c -o /tmp/ards-compact-exact
    /tmp/ards-compact-exact /path/to/full-reader/native/nitrofs nitrofs

The latter compares every original LZ10-decoded page to the actual compact
decoder output byte-for-byte. See separate emulator QA report; hardware
DSi playback remains to be checked.
