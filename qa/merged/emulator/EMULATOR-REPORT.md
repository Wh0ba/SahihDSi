# SahihDSi merged release emulator QA

Tested exact merged ROM `SahihDSi.nds`, size 482,844,672 bytes, SHA-256 `91f330a362b07ef0e0299e68282157a86ef27d3ce8eee230240b38d707a3c741` (direct read; verified before and after). The tested ROM includes six books, 337 chapter groups, 26,390 source entries, and 75,621 screen pages. Source entries include edition/context material; app ordinals are distinct from source numbering.

**PASS: 56 complete emulated top-screen captures, each 49,152/49,152 exact RGB555 pixels matching the independent decoder of the expected embedded ROM page and palette (2,752,512 pixels checked).** Official melonDS 1.1 x86_64 AppImage, release ZIP SHA-256 `bf377420a2e95f2cd2cdda17d5372b51c2534f858b038db9ec6d129554875124`. DS mode, built-in free BIOS (no Nintendo BIOS, firmware, or NAND), isolated Xvfb authenticated localhost TCP display, actual Qt GUI, software rendering, scripted keyboard/touch controls. Separate writable DLDI virtual SD image kept on cloud overlay disk, folder synchronization disabled to avoid duplicating the large padded ROM. Actual save and emulator restart tested separately from HisnDSi/QuranDSi.

| Test | Result / screenshot |
|---|---|
| Boot first page, next/prev | PASS, 01–03 |
| Book and chapter menus, corrected Amiri-rendered chapter labels (no previous boxed parentheses) | PASS, 04–06, 14 |
| Switch Bukhari to Muslim, chapter opens screen 32122 | PASS, 05–06 |
| Save bookmark, advance and restore; night/day theme | PASS, 07–10 |
| Muslim's exact source-label lookup #1 and restore bookmark | PASS, 10b–10d |
| Touch navigation from Muslim back to Bukhari, chapter, entry list | PASS, 11–16 |
| Ordinal keypad #12 and About/source credits | PASS, 17–19 |
| Bukhari source-label lookup #1 and max #7124, distinctly separate from ordinal #12 | PASS, 19b–19f |
| Supplementary collection 3, Abu Dawud selection, chapter, source lookup; opens screen 58262 | PASS, 19g-book3-* |
| Collection 4, Ibn Majah selection, chapter, source lookup; opens screen 64047 | PASS, 19g-book4-* |
| Collection 5, Tirmidhi selection, chapter, source lookup; opens screen 69263 (above 16-bit limit) | PASS, 19g-book5-* |
| Collection 6, Nasa'i selection, chapter, source lookup; opens screen 70412 | PASS, 19g-book6-* |
| Jump back to ordinal #12; select final ordinal 26390, traverse final 3 screen parts | PASS, 19h, 20–22 |
| End clamp retains final screen 75621/75621 without wrapping | PASS, 23 |
| Save night/final bookmark, quit and relaunch actual emulator; same screen and theme, jump to start, restore persisted bookmark | PASS, 24–27 |

Complete detailed matching pixel counts and expected page/record metadata: `pixel-results.txt`; authentic 256×384 combined screen captures `evidence/*.png`. Compact six-panel `proof-sheet.png`; full 56-panel `contact-sheet.png`.

**Limits:** Physical DSi/TWL mode and performance untested; this is real DS-mode emulator QA. No all-pages visual or religious certification claimed; complete corpus and host verification are separate. melonDS rounded the unpadded homebrew ROM internally to advertised cartridge capacity, then successfully direct-booted and accessed data through SD/NitroFS. The emulator process segfaulted on quit (code 139) in the cloud, after successful app save and visible final screen; next launch restored the exact saved screen/theme/bookmark. Cause not established, no mid-run navigation crash observed. Source-number labels are edition-specific and can repeat or skip (lookup uses first mapped occurrence). No BIOS/firmware obtained or distributed.
