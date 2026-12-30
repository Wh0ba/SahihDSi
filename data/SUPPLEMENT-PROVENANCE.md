# SahihDSi supplemental selected reports
## Source and scope
This supplemental selection is not a full edition of the Four Sunan, not a new
authentication by us, and is not a replacement for a qualified scholar or printed
edition. The full Sahih al-Bukhari and Sahih Muslim are handled separately.

The original classical Arabic text is extracted from **Open Islamicate Texts
Initiative (OpenITI)** files under [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/).
OpenITI's corpus license is stated on its [documentation](https://openiti.org/documentation/).
The project's [copyright policy](https://openiti.org/docs/Copyright_Questions.html) distinguishes
public-domain historical texts and modern surrounding material. The raw texts,
including each work's edition, are individually named and SHA-256 pinned in
supplement-manifest.json and each accepted record has source_ref and source_edition.
The displayed texts are classical text with markup, line breaks and known
page/milestone annotations removed, not AI-generated wording. The source corpus
and its adaptations (including formatted reading data) remain non-commercial
CC BY-NC-SA 4.0, attribution retained. No modern explanatory commentary or
English translations are taken from Fawaz. Do not commercially distribute this
adapted data without separate permission.

The named grade label **Al-Albani** is specifically attributed in the source
[fawazahmed0/hadith-api](https://github.com/fawazahmed0/hadith-api), pinned commit
df57907be35291c91ad6a6691180e22ca9920784. The repository is published under
Unlicense for copyright held by that publisher; this does not claim rights to
third-party modern editions or translations. Only the factual grade label,
grader name, reference IDs and section number are used from it. Its References.md
identifies al-maktaba.org/books 1755 (Abu Dawud), 810 (Ibn Majah), 782 (Tirmidhi),
783 (Nasa'i) as the grade sources for al-Albani. We have not independently
authenticated each scholar-to-grade claim against a printed al-Albani work,
and the app explicitly marks the grade as a report from Hadith API, not our
certification. Sunni source attribution should not be interpreted as a claim
of unanimity or universal scholarly agreement.

## Exact verification
All four source Arabic editions contain 19,380 records in total. 13,791 have
exactly one Al-Albani grade field with the exact original English labels
Sahih or Hasan Sahih. No Hasan-only, weak, disputed-other-label, chain-only
rating (e.g. Sahih Isnaad), mursal, maqtu, or ambiguous labels are included.
Orthographic-only matches are intentionally excluded.

For each candidate:
- Parse the corresponding OpenITI digitizations using native record numbers.
- Remove structural markup and verified page/milestone annotations from
  OpenITI display text. Never replace letters or generate text.
- Normalize both witnesses using Unicode NFKC, remove combining marks/tatweel
  and formatting marks, tokenize Arabic letters and digits while ignoring
  punctuation, and compare entire ordered token sequences (chain AND content).
  No substitutions of alef/hamza or ya, no fuzzy match; same literal source
  number required, exactly one matching record within the selected digitization.
- Reject source records with Latin letters, malformed markup signs or
  replacement characters; never display any unmatched candidate.
- If multiple independently published OpenITI editions match, select the
  first in documented stable order: Shamela, ShamAY, JK; each filename sorted.
  This is an independent text/number cross-reference, not verification of
  the claimed grade from primary al-Albani editions.

| Selected collection | Candidates | Included | Sahih | Hasan Sahih |
|---|---:|---:|---:|---:|
| Sunan Abu Dawud | 3,558 | 1,904 | 1,778 | 126 |
| Sunan Ibn Majah | 2,995 | 1,692 | 1,601 | 91 |
| Jami al-Tirmidhi | 2,642 | 306 | 292 | 14 |
| Sunan al-Nasa'i (al-Mujtaba) | 4,596 | 1,697 | 1,645 | 52 |
| Total | 13,791 | 5,599 | 5,316 | 283 |

8,192 candidates were excluded for mismatch, ambiguity, noninteger numbering,
orthography-only equivalence, or display markup concerns. IDs stable collection
and source number. Chapter numbers come from Hadith API's in-book references
(not a claim of original chapter labels). Arabic translations of the simple grade
labels are صحيح and حسن صحيح, respectively. The complete reference text in every
record attributes the grade explicitly to al-Albani as reported by Hadith API,
gives رقم المصدر, source edition, and OpenITI provenance.

Rebuild source-only data from this folder:
1. python3 fetch_supplement.py (pinned public downloads; hashes checked).
2. python3 prepare_supplement.py
3. Compare supplement.json SHA-256 and counts against supplement-audit.json:
   53a471eca36d4749ece72e156e9221a50808e927db03d835e48e39b290ee3532

Source files need not be packaged; manifest/fetch script reconstruct them.
