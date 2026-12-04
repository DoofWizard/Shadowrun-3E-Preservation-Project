# German Shadowrun 3.01D supplement source map

Scope: independent source comparison and candidate discovery across SR3. This is
a research handoff, not a release, source enrollment, acceptance change, bulk
import, or worker reassignment. Matrix remains the active book; pp47 and 116
remain settled for project work.

## What is actually available

1. [German NSRCG data, from the maintainer’s downloads page](https://nsrcg.neocities.org/).
   The German DAT ZIP was retrieved and its integrity check passed. It has 23
   DAT files (including metadata and helpers). It covers referenced gear,
   cyberware, bioware, decks/programs, vehicles, spells, adept powers, skills,
   edges/flaws, contacts, and critter powers. The internal book map has 22 named
   source codes, including Core, Matrix, Schattenzauber, Mensch und Maschine,
   Arsenal 2060, Rigger 3.01D, Kompendium, and SOTA 2063. It also includes a
   Custom Gear code and pre-SR3 material. Treat DAT rows as an index of
   candidates with book/page leads, not a published corpus or a source of
   unquestioned values. No legacy program was executed.
   ZIP: 151949 bytes, SHA-256
   `98c81a74c804090d1fe917bfeff49e888e3729878b7e179fd1425cb28f103e8b`.
2. [Archived publisher errata](https://github.com/VanNostrand/Shadowrun-3.01.1D/tree/35c1cc01b45e23f662c778aeef258d1f4431c696/Offizielle_Errata).
   All seven PDFs retrieved and readable (21 total PDF pages): Core 3.01D
   first-to-second printing (7), Arsenal 2060 (2), Kompendium (1), Mensch und
   Maschine (3), Rigger 3.01D (2), Schattenzauber (1), and Critter (5). Preserve
   German printing/page references and whether a correction also belongs to
   the English publication. Separate the publisher PDFs from the repository
   author's fan emendations and SR2 compatibility notes.
3. [Shadowhelix SR3 source catalog](https://shadowhelix.de/Kategorie:Quellen_(Dritte_Edition))
   and [German/English title concordance](https://ex.shadowrun.fr/meta_vergleich_deutsche_und_englische_quellen.html).
   Use to match titles and editions, not as proof of interior rules. The
   [legacy scan inventory](https://fr.scribd.com/document/437193600/ShaderushInventory-Outdated)
   lists German Core, Matrix, Magic, gear, rigging, Companion, SOTA 2063/2064,
   Underworld and other scans. This is an inventory, not a verified download
   or complete rules reference. Actual German imprints surfaced for
   [Schattenzauber](https://de.scribd.com/document/693070767/Shadowrun-3D-Schattenzauber)
   and [First Run](https://de.scribd.com/document/998433239/Shadowrun-3D-First-Run-Searchable).
   No readable German Matrix original was obtained in this pass.
4. [English structured SR3 data](https://github.com/criticalfault/shadowrun-data/tree/ddd4790fcb7e2fc090f81653dbfab943085dce66/SR3)
   has 14 JSON datasets plus 21 legacy DAT files under SR3. Separate the SR2
   tree. Use for item-name aliasing and candidate comparisons only. Neither
   fan-data collection is a complete source of procedures or edge cases.

## Mechanical sample against the current corpus

| Check | Result | Disposition |
| --- | --- | --- |
| Matrix printed p54, optical memory chip base price | Matrix records 5 ¥/Mp in prose and 0.5 in the table. [FanPro's English Core v4.1 errata, p296](https://www.nullsheen.com/posts/erratasr3/) explicitly corrects the same item to 0.5, corroborated by the [corrected Core table](https://anyflip.com/alpfc/nfvi/basic/251-300). German NSRCG prices 50 and 100 Mp at 250 and 500 ¥, retaining the older rate. Its German Core errata PDF does not supply this price correction. | Ready recommendation for the Matrix owner: **0.5 ¥/Mp** effective purchase price for this memory chip only; keep both original Matrix readings and original Core numeric record intact. No changes to code chips, encoder prices, capacity, or engine. Not a Matrix-specific erratum. |
| German Core p220, Deception / Null Operation | German publisher errata and [English errata](https://www.nullsheen.com/posts/erratasr3/) agree; the operation-level record already uses Deception, but the utility summary preserves the older list. | Index/consumer reconciliation candidate only, not a new mechanic. |
| German Core p223, rating 8 × multiplier 4 | German publisher errata gives 256 Mp, matching the live English source-derived row. | Corroboration; no new record. |
| German Schattenzauber p94, Learn Spell astral quest | The [German publisher erratum](https://github.com/VanNostrand/Shadowrun-3.01.1D/blob/35c1cc01b45e23f662c778aeef258d1f4431c696/Offizielle_Errata/Schattenzauber-Errata.pdf) confirms extra learning-test dice equal to Quest Rating. | Already present in `rules/magic/astral-quest-types.yml`. No rewrite or extra credit. |

Sending pins: `equipment/matrix/matrix-optical-chips-encoders-p54-55.yml`
blob `025f7f2bac6c0667093a64e781ef909932f17a6e`; `equipment/sr3-core-skillsoft-chips-btl-market-numeric-p296.yml`
blob `97c69d9f2ce48776d25575d808f69a23d86664ec`; `rules/matrix/sr3-core-matrix-utility-multipliers-effects-p220-222.yml`
blob `bc82c8a104b0ffa29c54ba41b365b959e988655d`. Owner should re-read receiving pins before publication.
Price fixture (even capacities, no rounding inference): 50 Mp → 25 ¥, 100 Mp
→ 50 ¥, 1000 Mp → 500 ¥ before unrelated modifiers.

## Reuse without restarting transcription

For the active packet, join German book/folio and aliases to the current
English stable record. Mark matches as corroboration; preserve actual changes
as small, page-backed candidates. Newer applicable publisher evidence governs
same-scope conflicts; a later German printing date alone is not proof of an
English ruling change. Route a verified correction to its authorized source
owner. Don't import unattributed values, re-open settled patches, or turn a
missing German witness into another blocker. No formal book acceptance or
engine playtest was run from this research note.
