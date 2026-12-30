# Verified compact NDS ROM

The standalone SahihDSi 1.1 compact release is 62,144,512 bytes (59.27 MiB).
SHA-256: `932800e60360df30e7ebfc8cd542c215e83b026e06fe8c4e0389d4dee130655c`.

GitHub carries five ordered gzip parts here because the publication connector cannot upload one large blob. The gzip stream is exactly 31,174,682 bytes. No changes to the verified ROM are made by decompression.

## Windows / Linux / macOS

Download all five .part files, `manifest.json`, and `reconstruct.py` into one folder (or download/clone the GitHub repository). From the repository root, use Python 3:

    python release/compact/reconstruct.py

On Windows, if the Python launcher is installed:

    py -3 release/compact/reconstruct.py

This verifies the length and SHA-256 of every part, the joined gzip, and the final .nds before creating `SahihDSi.nds`. It refuses to overwrite existing output. You can choose a different output path with `--output`.

Copy the verified NDS to the SD card for your existing homebrew launcher; launch it in DSi mode. The emulator tested the exact release with no Nintendo BIOS/firmware bundled. See `qa/compact/emulator/EMULATOR-REPORT.md` for proof and physical DSi limitations. This ROM carries noncommercial CC BY-NC-SA OpenITI data; license/attribution notices included. Source-only ZIPs contain this manifest and reconstruction script, not the binary pieces; obtain those from the public repository.
