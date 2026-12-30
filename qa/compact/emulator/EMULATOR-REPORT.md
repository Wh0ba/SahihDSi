# SahihDSi compact release emulator QA

Exact compact ROM `SahihDSi.nds`, **62,144,512 bytes (59.27 MiB)**, SHA-256 `932800e60360df30e7ebfc8cd542c215e83b026e06fe8c4e0389d4dee130655c`, verified before and after testing. Original merged 482,844,672-byte release SHA-256 `91f330a362b07ef0e0299e68282157a86ef27d3ce8eee230240b38d707a3c741` preserved. The compact ROM has identical six books, 337 chapter groups, 26,390 source entries, and 75,621 screen pages. App ordinals and source numbers remain separately mapped.

**PASS 56/56 full emulator captures.** Independent Python ACDI/ACMP decoder parsed the actual compact NDS NitroFS, reconstructed each expected page from packed 4bpp component masks with max compositing, and verified all 49,152 RGB555 top-screen pixels in every capture (2,752,512 matches). Direct comparison with the same 56 real emulator captures from the uncompressed-size original release: **56/56 top screens AND 56/56 bottom control screens pixel-exact at RGB555** (5,505,024 total matched pixels). Eight representative side-by-side original/compact comparisons all have 100% matching text contours and 0% foreground alpha error. The renderer's independent all-pages byte-for-byte validation is separate from this actual emulator test.

Method: Official melonDS 1.1 x86_64 AppImage, release ZIP SHA-256 `bf377420a2e95f2cd2cdda17d5372b51c2534f858b038db9ec6d129554875124`. DS mode, built-in free BIOS (no Nintendo BIOS, firmware, or NAND), isolated Xvfb authenticated localhost display, actual Qt GUI, software renderer, scripted keyboard/touch controls. Fresh writable virtual DLDI SD for compact variant (`SahihDSiCompact` app save folder); baseline and other readers' state untouched. SD folder sync disabled to avoid duplicate ROM export. Actual quit/relaunch performed.

| Test | Result / evidence |
|---|---|
| Boot, first page, next and previous | PASS, 01–03 |
| Bukhari and Muslim book/chapter menus, exact Arabic labels | PASS, 04–06, 14 |
| Save bookmark, turn, return; night/day | PASS, 07–10 |
| Muslim exact source-label #1 lookup and bookmark return | PASS, 10b–10d |
| Touch navigation and entry menu | PASS, 11–16 |
| Ordinal keypad #12 and actual source credits | PASS, 17–19 |
| Bukhari source-label #1 and #7124; ordinal distinct | PASS, 19b–19f |
| Abu Dawud, Ibn Majah, Tirmidhi, Nasa'i selection, chapter navigation and each collection's source lookup | PASS, 19g-book3-* through 19g-book6-* |
| Direct page navigation above 65535 | PASS, opening 69263 and 70412 |
| Last ordinal 26390 then all final three parts and end clamp, 75621/75621 | PASS, 20–23 |
| Save last page and night, restart actual emulator, jump start then persisted bookmark restore | PASS, 24–27 |

Evidence: `pixel-results.txt`, `baseline-comparison.md`, native 256×384 `evidence/*.png`, compact `proof-sheet.png`, full `contact-sheet.png`, paired `baseline-comparison.png`. All proof images consist of actual emulator screenshots, no synthesized application screens.

**Limits:** No physical DSi/TWL performance test. This is true DS-mode emulator validation, not religious edition certification. The official melonDS GUI again emitted an exit-time segfault (139) after the saved state had persisted, as seen with the original reader as well; next actual launch restored correct bookmarked page and night theme. Cause not established, no mid-run crash or failed navigation. The optional GUI page-turn timing should be considered cloud/emulator-only. No BIOS/firmware obtained or distributed.
