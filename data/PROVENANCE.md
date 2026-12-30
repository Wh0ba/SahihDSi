# The two Sahih collections (Arabic) — source, license and verification

This offline reader includes the entire classical Arabic body of the two selected OpenITI digital editions, including author introductions, isnads, matns, repeated routes and author/contextual headings. It is a noncommercial reading tool, **not an authority on the authenticity of every statement it displays**. Especially, Imam Muslim's introduction discusses weak/unreliable reports and methodological criticisms; its contents are visibly separated from the collection's main numbered source passages. An author remark, Companion report, heading or excerpt is not necessarily a Prophetic hadith. No supplementary grading is assigned by this parser. The text is unvocalized as distributed by OpenITI; no fabricated diacritics, reports, translations or ratings have been added.

## Digital provenance

OpenITI (Open Islamicate Texts Initiative) is an academic digital corpus, supported by researchers at Aga Khan University, University of Vienna, Leipzig University, University of Maryland and associated academic institutes. The corpus documents the origin of its texts rather than claiming perfect proofreading.

- Official project and corpus license: https://openiti.org/documentation/
- OpenITI citation and release details: https://github.com/OpenITI/RELEASE
- Academic corpus record: https://zenodo.org/records/6808108
- mARkdown technical documentation: https://openiti.org/2021IslamicateWorldCourse/openiti-markdown.html
- Pinned data repository commit: `4062e52abe3e15aa12ba492a6cdbd7da57706b3d` in https://github.com/OpenITI/0275AH

### Sahih al-Bukhari, by Muhammad ibn Isma'il al-Bukhari (d. 256 AH)

- OpenITI version URI: `0256Bukhari.Sahih.JK000110-ara1.completed`.
- Source file: https://github.com/OpenITI/0275AH/blob/4062e52abe3e15aa12ba492a6cdbd7da57706b3d/data/0256Bukhari/0256Bukhari.Sahih/0256Bukhari.Sahih.JK000110-ara1.completed
- Bibliographic header: الجامع الصحيح المختصر; editor Mustafa Dib al-Bugha, Dar Ibn Kathir / al-Yamama, Beirut, third edition 1407 AH / 1987 CE. This is the source's edition numbering, not the later 7563-number Sultan/Abd al-Baqi scheme.
- The OpenITI version metadata records collation with a later reprint, notes inconsistent treatment of chapter heading text and explicitly records removal of modern paratext by the OpenITI clean operation (2023). The original source text remains bundled unchanged.
- Source SHA256: `69e95684acfde24171d29dd7ba43ff2c8f9b54ade5e3ab0a73899c06671082b7` (5,524,762 bytes).

### Sahih Muslim, by Muslim ibn al-Hajjaj al-Naysaburi (d. 261 AH)

- OpenITI version URI: `0261Muslim.Sahih.JK000109-ara1`.
- Source file: https://github.com/OpenITI/0275AH/blob/4062e52abe3e15aa12ba492a6cdbd7da57706b3d/data/0261Muslim/0261Muslim.Sahih/0261Muslim.Sahih.JK000109-ara1
- Bibliographic header: صحيح مسلم, editor Muhammad Fu'ad Abd al-Baqi, Dar Ihya' al-Turath al-'Arabi, Beirut; edition date unrecorded. Version YAML has unfilled collation fields, so edition identity is from the source header; independent manual collation against printed volumes has not been claimed.
- Source SHA256: `32b8b949d80d22d3db81be52d8749bc191f12510c8afe19868589bc4b08605e8` (4,560,879 bytes).

The original authors' classical Arabic works are centuries old and public domain. The **OpenITI digitization, markup, metadata and derived data (corpus.json, reader page representation) are used under CC BY-NC-SA 4.0**. The reader's derivative dataset is licensed on identical terms. Credit OpenITI and original source identifiers; clearly indicate that the reader has stripped annotation and reformatted the text. Do not sell or use this dataset commercially without obtaining applicable permissions. Full license legal code is included in `licenses/CC-BY-NC-SA-4.0.txt`, from https://creativecommons.org/licenses/by-nc-sa/4.0/legalcode.txt . No modern translation, separate commentary, scanned edition imagery, or generated grading is included in this main corpus. Program source licensing is separate.

## Transformation

Script: `../tools/build_sahih_corpus.py`. Original source bytes and YAML metadata unchanged. A body boundary is taken at the publisher's metadata delimiter. Source headings, book/chapter labels, numbered source passages and contextual/preface paragraphs become ordered reader entries. Consecutive unnumbered continuation paragraphs within a numbered source passage remain together with that passage until the next numbered record or heading; this can include author remarks as well as the quoted narration. Technical tokens `PageV...P...`, `ms...`, Quran annotation tags `@QB@ @QE@`, JK numeric separator `\ 1 \`, and mARkdown line beginnings are omitted from the display; spacing is regularized. Page tags are preserved as printed-edition range metadata, and exact source file + source line interval is retained on every record. Printed page references are approximate according to the source's end-of-page markers.

Every Arabic-script codepoint (letter, mark and Arabic punctuation) from both source bodies was compared in order against the emitted text fields; exact match, zero Arabic codepoints omitted or inserted. The original source files retain all original markup and punctuation. No deduplication of repeated reports, corrections of source spelling/OCR, inference of missing numbers, or extraction of only a matn was performed.

## Counts and numbering

| Source | App entries inc. headings/context | Numbered source passages | Unique literal source labels | Main first-seen labeled records | Repeated label variants |
| --- | ---: | ---: | ---: | ---: | ---: |
| Bukhari JK000110 | 11,929 | 7,135 | 7,124 | 7,124 | 11 |
| Muslim JK000109 | 8,862 | 7,461 | 3,029 | 3,022 | 4,432 |
| Total | 20,791 | 14,596 | | | |

Additional 11 Muslim preface entries include seven numbered passages in the introduction; the first main collection begins with the source number 8. Both books also include headings/context, so **20,791 is reader entries, not a count of unique hadiths**. These edition numbering systems differ from other Sahih editions. A number repeats when the digitized edition uses it more than once; every occurrence is retained with stable ordinal ID, not conflated.

- Bukhari raw numeric labels cover 1–7,124; 11 recur.
- Muslim raw labels include two malformed/compound digit strings `291429132913` and `293429352935`; the text and literal labels are retained, not silently repaired. Its expected range 1–3,033 has six absent standalone numeric labels: 937, 1065, 1173, 1367, 1683, 1824. An alternate same-editor OpenITI Shamela version (0261Muslim.Sahih.Shamela0001727-ara1.mARkdown) also lacks these six as standalone numbered records. These are source-level numbering issues, not demonstrated missing prophetic texts; corpus extraction preserves the complete body of the chosen snapshot, but we have **not independently established scholarly completeness of every transmission or corrected edition-level errors**. Consult a reliably printed edition and qualified scholar for religious rulings or exact textual criticism.

`verification.json` contains detailed machine-verified counts and hashes, including source duplication labels. Final derived dataset: `corpus.json` SHA256 `f0b6b74ae38105751ce53414e9a70f8e53ca63439a7c82fce5915e415fe7af59`, 19,441,454 bytes. Text integrity check total: 4,228,265 source Arabic-script codepoints preserved.
