# NSRCG reconciliation ledger — Priority first

Owner scope: the Dot reconciles NSRCG separately. All fifteen transcription
workers remain on Matrix. Preserve Companion point-buy as optional; don't make
it the baseline or interrupt Priority work. Use the same checklist instead of
resetting or reselecting coverage each pass.

Evidence states: **native checked** = code actually exercised in scratch;
**data checked** = old tool's shipped data inspected; **app pending** =
NSRCG's executable was not exercised. A passing native check or DAT match
doesn't certify the legacy app or the whole feature. Resolve rule conflicts
using the applicable SR3 printing and publisher corrections, not DAT alone.

## Ordered coverage and resume status

| Sequence | Family | Current evidence / next work |
|---|---|---|
| 1 | Generation mode, Priority budgets and eligibility | Standard Priority: all 15 values and 2,400 race/magic/assignment combinations checked. Street/High source profiles compared separately in pass 9. |
| 2 | Race, innate traits and attributes | All five baseline racial attribute vectors and derived Reaction native checked. Both optional META data tables compared, 21 variants. Innate traits, optional limits and advancement not closed. |
| 3 | Skills, specialization, knowledge and language | All 45 numeric-folio Core Active Skill names/links in English DAT normalized against actual native lookup; 60 rating/threshold pairs native checked. Five derived knowledge/language cases passed. Specializations and complete language catalogs remain open. |
| 4 | Basic data, contacts and lifestyles | Six monthly tiers and all three paid contact levels native checked; both DATs agree on monthly tiers. Legacy contact UI/save plus permanent ownership remain open; biography fields are UI, not SR3 mechanics. |
| 5 | Augments; Essence, Bio Index and derived Magic | Ten bilingual market rows and native grade/Magic cases checked. Alpha-memory minimum defect and Bio Index correction staged. Remaining compatibility catalog and GUI coverage are open. |
| 6 | Magic traditions, spells and adept purchases | Base selection/spending checked; 94 named NSRCG Core duration rows compared and one native focus defect staged. Adepts and advanced Magic remain open. |
| 7 | Gear, purchases and encumbrance | Purchase caps, pricing, and GM approval checked natively; 16 bilingual Core market rows checked. Five legal supplemental medkit ratings rejected. Remaining: optional carrying rules and broader catalog, tracked separately. |
| 8 | Vehicles and decks | Eight stock decks and six stock vehicle acquisition paths checked; five effective vehicle market rows staged. Larger fleet, variants, custom designs and deck configuration remain open. |
| 9 | Edges/flaws and Companion/other optional generation modes | GM-gated trait selection and Street/High profile boundaries source-checked; nine native controls/gap probes. Individual trait behavior, optional modes, and legacy GUI still open. Preserve Standard Priority. |
| 10 | Finalize, starting money and Karma, export/reopen | **Next runnable cluster:** native finalization, persistence and reopen. Standard starting-money control passed; legacy app and compatible export/reopen are still pending. |
| 11 | Existing character and advancement, NoRules, GM overrides | Separate profiles; compare advancement, save/reopen, and bypasses without treating NoRules as canon. |
| 12 | Actual NSRCG GUI replay | Still unrun. Use a disposable Windows-compatible sandbox and public synthetic fixtures; do not install on the MSI merely for research. |

The [NSRCG manual](https://nsrcg.neocities.org/manual) identifies the legacy
sections and behavior boundaries, not the executable results. [Initial
benchmark](nsrcg-standard-chargen-benchmark-2026-12-03.md) records the first
character and the Companion budget distinction.

## Executed results for the next passes

- Native Priority: 120 permutations × 5 core metatypes × 4 Magic choices
  produced 210 legal accepts and 2,190 correct rejects against Core p54's
  assignment, race and Magic policy. No change to the game engine.
- Native foundation: checked 30 base racial attribute outputs, 5
  Reaction outputs and 5 sets of Knowledge/Language and literacy
  calculations. These are core cases, not a claim about optional variants.
- Skill projection: 45/45 referenced base Active Skill links matched the
  English DAT after five explicit name aliases; 60/60 cost cells (ratings
  1–6 crossed with linked values 1–10) matched Core's two-step costs.
- Optional META: all 14 metahuman variants and 7 shapeshifters in both
  packs compared to the source archive across **175 structured numeric
  fields per language**. EN and DE agree on those fields. Two rows have
  differences against the English archive; all others match on the fields
  tested. Trait descriptions and conditional bonuses were not included in
  this number.

## Dispositions: two disagreements, not two imports

1. **Hobgoblin Body +2, not −2.** Both packs give +2. The later
   [FanPro Shadowrun Companion eBook, January 2006, sixth-printing basis,
   printed p39](https://www.scribd.com/document/773600996/Shadowrun-Third-Edition-Revised-Companion)
   independently gives +2. The [current variant record](../../options/character-creation/srcomp-metahuman-variants-p37-43.yml)
   has −2. Stage the effective +2 for the source owner; preserve the
   historical record unless the enrolled scan is also independently reread.
   No other Hobgoblin field changes.
2. **Satyr: don't import NSRCG's +4 Body/+3 Strength.** The same FanPro
   SR3 primary text at printed p42 corroborates the current +3 Body/+2
   Strength. The EN/DE DATs agree with one another but not the book.
   No record update and no second review absent newer applicable evidence.

## Contact and lifestyle pricing cluster

- The Core p62 [starting extras table](../../equipment/sr3-core-starting-extras-price-table-p62.yml)
  and actual native creation quote match the two free Level 1 contacts and
  additional prices of 5,000¥ / 10,000¥ / 200,000¥. The NSRCG manual
  corroborates the two free contacts, not each price through the GUI.
- All six baseline monthly tiers agreed across both pack datasets, Core p62,
  and native quotes: 0 / 100 / 1,000 / 5,000 / 10,000 / 100,000¥.
  Four negative native cases passed: too few free contacts, duplicate
  contact, missing lifestyle, and unsupported permanent ownership input.
- German DAT exposes explicit permanent lifestyle rows, with the published
  100× cost. The native Priority builder only accepts monthly prepayments;
  it is not an ownership model. Keep that as a distinct scope gap, not a
  claim that a 100-month prepayment equals permanent ownership or that the
  legacy executable was observed permitting one at creation.

Resume at the augmentation cluster, keeping pending contact/lifestyle GUI,
save, and permanent-ownership checks visible instead of calling them closed.

## Augmentation and starting Magic cluster

Native Black Ledger creator checked in disposable scratch with the same 16
byte-verified source inputs as the first pass. Both NSRCG DAT ZIPs passed CRC
and their named rows were compared directly. The [NSRCG manual](https://nsrcg.neocities.org/manual)
documents choosing grade and displaying Essence, but legacy GUI behavior
was not observed.

- Market comparison: ten exact EN/DE data rows match the native price and
  index inputs: ordinary datajack and chipjack, plus all four ratings each
  of Muscle Toner and Muscle Augmentation. Native checked basic/alpha on
  both jacks, Beta/Delta creation rejection on both, and both muscle-bioware
  incompatibilities with Muscle Replacement. The [Core p61 worked example](../../rules/character-creation/sr3-core-alpha-cyberware-worked-p61.yml)
  still matches: 150 Mp in alpha costs 45,000¥ and 0.40 Essence.
- Starting Magic: tested four mixed alpha-datajack/Toner quotes and seven
  cumulative Magic boundaries. At Essence 5.80, Bio Index 1.600 gives
  Magic 5 and 1.601 gives Magic 4. This matches the combined-then-round-down
  rule in [M&M publisher errata, p78](https://www.nullsheen.com/posts/erratasr3/).
- **Native defect, staged:** 3 Mp of alpha headware memory costs 900¥ and
  the creator charged **0.008 Essence**, finalizing at **5.992**. The [M&M
  grade text, p45](https://www.scribd.com/document/697678733/Fasa-7126-Man-and-Machine)
  sets **0.01** as the minimum after grade reduction. Expected final
  Essence is **5.99**. The standalone grade helper already enforces this
  minimum; the typed memory purchase path does not. Keep the 150 Mp case
  as a regression control. This reproduces an engine gap without inferring
  a general rounding policy for unrelated subroutes. No engine patch made.
- **Source precedence, staged:** the older [Bio Index archive record](../../rules/bioware/bio-index.yml)
  rounds the ordinary effect up. The later M&M p78 errata counts **full
  pairs** of Bio Index points for the ordinary resistance Power penalty.
  Native already matches that correction across eight boundary cases.
  At Bio Index **1.6**, the ordinary resistance modifier is **0**;
  the separate healing target-number modifier is still **+1**. Preserve
  the original reading and add only a narrowly scoped effective correction.

The immediate next comparison is starting Magic selection and spending.
Standalone grade minimum, targeted next cases and optional profiles remain
visible; this is not blanket augmentation certification.

## Starting Magic selection and spend cluster

- Ran 21 native creation probes on the pinned creator in disposable
  scratch: 8 accepted/verified cases, 12 expected rejection checks, and
  1 reproduced unexpected rejection. [Core pp54–55](../../rules/character-creation/sr3-core-starting-full-aspected-adept-magic-p54-55.yml),
  [p60](../../rules/character-creation/sr3-core-spell-points-foci-restrictions-p60.yml)
  and [p160](../../options/magic/sr3-core-aspected-conjurer-sorcerer-shamanist-p160.yml)
  support the checked Force and spend caps, 25,000¥ per additional point,
  mundane/aspected restrictions, starting spirit cost and Bear shamanist
  permissions. At 35 starting Spell Points, 15 extras were accepted with
  sufficient nuyen and 16 correctly rejected; unspent points discarded.
- Compared all 96 English NSRCG rows marked Core in `SPELLS.DAT` to
  native sustaining-focus eligibility for an otherwise legal full magician.
  Matched 94 distinct named spells after normalizing aliases and parameter
  labels. Two general Detect family labels are headings, not independently
  buyable selections, and were left unbound. 93 matches and one difference
  at the duration-screening layer; this is not a full spell or focus audit.
- **Native defect, staged: Mind Probe.** English NSRCG lists it sustained
  at SR3 p193, and German NSRCG lists its counterpart Geistessonde as
  maintained. [FanPro SR3 core, p193](https://echopulse.net/game_related/shadowrun/FnPr-SR_RPG3rdEdition.pdf#page=195)
  independently marks it sustained; [Core p190](../../rules/magic/sr3-core-sustaining-focus-spell-selection-p190.yml)
  sets the general bonding/designation rule. A full hermetic magician can
  buy Mind Probe at Force 2 but native rejects bonding a Force 2
  sustaining focus to that ordinary spell. Same setup with Mindlink is
  accepted. The list explicitly excluded Mind Probe; the original rule
  does not give it a special exclusion. Keep the separate prohibition on
  Exclusive spells and the Force/target restrictions. No engine patch made.

Legacy NSRCG GUI not run. Next broad cluster: gear purchasing, creation
Rating/Availability caps, no Street Index and alias-supported prices.
Adept powers, advanced tradition rules and actual operational spell casting
remain open, not implicitly closed by these purchase probes.

## Gear: market projections and Standard Priority purchase boundaries

Dec 4 2026 UTC. Native projection pinned to the same creator revision as the
initial benchmark; both legacy data ZIP hashes match the bilingual intake.
The 29 existing creator tests passed; this pass ran 16 additional catalog
quote cases and 11 additional expected creator outcomes (including
rejections). It also reproduced five incorrect rejections separately.

- In both legacy data packs, the 16 normalized Core price and numeric
  Availability pairs match the native catalog and checked source rows:
  four p284 armor/shield rows; eight p288 tool rows (specialty aliases
  folded only where price and Availability match); the p290 external
  simrig; p292 HB500 Portacam; two p304 stabilization units. This is a
  selected subset, not a complete catalog census.
- [Core p60](https://echopulse.net/game_related/shadowrun/FnPr-SR_RPG3rdEdition.pdf#page=62):
  Availability 8 and Rating 6 allowed; above-cap items rejected. Verified
  the exact-budget edge and rejection when exceeding it by 10¥, refusal
  on GM denial, full listed price without Street Index, and quantity
  multiplication. Treat 'Always' as purchasable, not as an actual target
  number during play. Carrying/encumbrance is a GM-option gameplay rule
  on p274, not a universal purchase gate; worn armor and encumbrance
  were not runtime-tested in this pass.
- **Native market support gap:** Core p304's standard Rating 3 medkit
  works at 200¥ / 2. The [Man & Machine p138 Medical Tools table](https://tehtable.wordpress.com/wp-content/uploads/2009/12/fasa-7126-man-and-machine.pdf#page=139)
  adds rated medkits: cost 40¥ × (Rating + 2), Availability (Rating − 1)
  / 24 hours. English DAT rows 1–10 and German rows 1–6 match the
  numeric formula. Native creation rejects all five legal alternate
  ratings (1, 2, 4, 5, 6), even with approval. Expected Rating 6:
  320¥ and 5/24h; Rating 7 must still fail Core's creation cap.
  Preserve the existing implicit Rating 3 item and saved identity; test
  explicit rated choices separately from the Savior model and surgical
  tools. This is a candidate for implementation, not a canon or game patch.
- **Legacy discrepancies not adopted:** for camo jacket/full suit, the
  German DAT transposes Availability 4/5; English DAT and native match
  the [publisher p284 correction](https://www.nullsheen.com/posts/erratasr3/).
  Both DATs list the small shield at 8/14 hours; printed English Core
  p284 has 8/14 days. That timing does not change creation eligibility.
  The native starting quote only carries the numeric score; do not
  mistake that for verified street acquisition time. No claim is made
  about the corresponding German printed small-shield timing.

No legacy executable, no production changes, and no Matrix worker changes.

## Stock vehicles and decks: corrected SR3 source versus live-rule candidate

December 4 UTC. Both legacy data ZIPs matched prior hashes and passed CRC.
Executed 8 stock deck quote probes and 7 full creation probes (6 vehicles
and the CMT Avatar) against the same hash-verified native revision as the
previous benchmarks; these are not results from the legacy executable or
the user's live game.

### Vehicles
Visually verified the acquisition tables of [FanPro Rigger 3 Revised](https://store.catalystgamelabs.com/products/shadowrun-rigger-3-revised-pdf),
printed pp165, 168 and 170 (physical PDF pages 167, 170 and 172).
Source SHA-256 88c3670ad4f39efebb1ee0545c222e4153bc4a5e1114e138e063e4f845a36909.
The provisional implementation deltas below apply to these stock models,
not to variants or custom designs. Preserve the older rows as historical
readings. Availability includes the lead time for post-creation purchases.

| Stock vehicle | Native price / Availability score | Revised price / Availability | Expected creation boundary |
|---|---:|---:|---|
| Jackrabbit, electric | 16,300 / 2 | 20,500 / 2 per 24 hours | Eligible at corrected price, subject to budget/GM |
| Jackrabbit, methane | 18,000 / 2 | 16,500 / 2 per 24 hours | Eligible at corrected price, subject to budget/GM |
| Ford-Canada Bison | 150,000 / 8 | 145,000 / 8 per 8 days | Eligible at corrected price, subject to budget/GM |
| Chrysler-Nissan Patrol-1 | 174,000 / 9 | 43,700 / 9 per 9 days | Remains excluded from default starting gear |
| Ares Citymaster | 582,000 / 30 | 136,300 / 13 per 13 days | Remains excluded from default starting gear |
| Ares Roadmaster (control) | 45,000 / 3 | 45,000 / 3 per 3 days | Matches on price and score |

English NSRCG agrees with all six revised price/score pairs. German NSRCG
agrees on five, but lists 15,500 for the electric Jackrabbit and older
Speed 60 / Acceleration 4 / Load 50, not the verified Revised 80 / 5 /
100. The [publisher's Rigger 3 errata](https://www.nullsheen.com/posts/erratasr3/)
specifically corroborate the electric correction. Don't import German
roster data over the corrected original.

### Stock decks
All eight ordinary stock models have matching purchase price and
Availability score between the two NSRCG packs, the pinned native
catalog, Core p304 and English Matrix p167 (physical PDF page 168,
SHA-256 b5be5f7d6b51823ea51545b7816f3813ddc9f3bf4b674e4aa261030edbdb02fe).
Avoid NSRCG's separate zero-price CybDeck rows as purchase data. Native
returned four accepted and four Availability rejections for those eight
quotes; accepted quotes have no MPCP metadata. This does not exercise
actual deck configuration, memory, utilities or post-creation buying.

CMT Avatar is explicitly MPCP 7 in Matrix p167; native starting creation
accepts it at Availability 6 / 250,000 and loses that rating in the quote.
Do not automatically reverse that acceptance: [Core's published Combat
Decker starter, p326](https://echopulse.net/game_related/shadowrun/FnPr-SR_RPG3rdEdition.pdf#page=328)
also starts with an MPCP-7 Avatar despite the general p60 Rating 6 limit.
The published example makes a blanket MPCP rule unsafe to infer; preserve
the observed option while separately reconciling the general cap and
representing MPCP explicitly. No production changes or worker changes.


## Optional Edges/Flaws and generation profiles

December 4 UTC. Checked the owner's FASA 7905A third-edition Companion
scan (printed pp13 and 16, physical PDF pages 14 and 17; SHA-256
`8c52409108459a130ff6292722d98dc1f7a65cf870e63e363c34dc1dc299afd5`),
and later [publisher errata for Companion](https://www.nullsheen.com/posts/erratasr3/#shadowrun-companion).
Checked the FanPro 25003 [Mr. Johnson’s Little Black Book](https://store.catalystgamelabs.com/products/shadowrun-sourcebook-mr-johnsons-little-black-book-pdf)
PDF printed pp118–119 (physical pages 119–120; SHA-256
`2426699e60652473e1d1be3387c6baf45fa950d3b1ae05e8cfd07302bc34cd5d`).
Both legacy data ZIPs matched the previously pinned hashes and passed CRC.
No old executable was run.

**Edges/Flaws are an opt-in overlay, not a reason to switch to point-buy.**
Companion p16 lets a GM enable a zero-net package under Standard Priority,
with at most five of each kind (maximum ten total). It can also use zero-net
packages under point-buy, but exchanging points with the build budget
requires a distinct GM option; the recommended exchange ceiling is six
build points, not six traits or an unconditional Priority cap. Normal
starting rating limits apply unless a rule explicitly says otherwise;
Edge/Flaw-modified target numbers cannot go below 2. Incompatible choices
such as the two degrees of Pacifism cannot be stacked. Selecting a Flaw
and implementing its actual in-play effect are different checks.

- Companion p31 errata values for Combat Paralysis (−4) and Bad Karma (−5)
  agree with both language packs’ trait rows, as does the printed p16
  example's Color-Blind value (−1). These are data comparisons, not proof
  of runtime application. NSRCG’s manual confirms the Priority balance
  check, not its enforcement of the per-kind count. No trait import.
- In the pinned Black Ledger creator, even a trusted allow-all test policy
  cannot submit Edges or Flaws: each field produces `Unexpected fields`.
  This is missing support for a published optional route, not an incorrect
  rejection of a character when the option is off. Add an explicit
  server-owned GM flag and test balanced and unbalanced packages, five
  versus six of each kind, incompatibilities, and rejection while off.
  Test trait effects and persistence separately.
- Companion p13 recommends 120 BP for Standard point-buy. The English
  NSRCG data’s 105 preset is not the rule. FanPro’s later Street (85 BP)
  and High (140 BP) are explicitly separate campaign profiles; neither
  replaces Standard Priority or Standard point-buy.

**Street and High profiles are more than different budgets.**
In English NSRCG configuration, all 30 Street/High Priority attribute,
skill, and resource cells matched, as did both modes' full/aspected
Spell Points and Availability caps (six checks). All six printed Street
point-buy resource choices and seven printed High choices appear in
the preset. High also has a 10,000¥ data slot that the published High
table does not offer (its minimum is 50,000¥ at zero BP). Do not import
the extra slot; its exposure to the legacy GUI was not tested.
German archive contains no corresponding `nsrcg.dat`; no German
profile parity claim.

- Street makes Adept a Priority A choice, reduces starting gear Rating and
  Availability to 5, and uses 1D6 × 100¥ for starting cash.
- High retains Adept at B, allows gear Rating 8 / Availability 10, allows
  skill 8 and base attribute 7 before ancestry modifiers, and uses
  3D6 × 1,000¥ for starting cash. Its optional adept purchase changes
  are profile-specific: 20 Spell Points buys one extra Power Point,
  up to two, and adept Spell Points can serve focus bonding.
- Nine controls/gap probes passed on the hash-verified Black Ledger
  revision `2d3de36ae9478f75caffc084626f258e02d08774`. The creator
  rejects trait fields, a campaign profile field, and a point-buy budget
  field. The underlying Standard path rejects a Street adept at A,
  allows a Standard adept at B, and gives a B aspected build Standard
  rather than Street budgets. Standard quote and 3D6 × 100¥ starting-money
  controls passed. The numeric tests do not prove playable alternate
  profiles. No production or Matrix worker changes.
