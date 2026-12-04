# NSRCG benchmark: standard character generation

This is the first bounded comparison. Matrix workers remain on Matrix.
NSRCG is a behavioral reference to check, not a replacement for SR3 sources.
No canon or game implementation changed.

## Inputs and evidence split

- [NSRCG maintainer downloads](https://nsrcg.neocities.org/) and
  [manual](https://nsrcg.neocities.org/manual), English 3.69-family data
  `nsrcg.dat` Standard/Default preset and the English/German `cyber.dat`
  rows. The two downloaded DAT archives passed ZIP integrity checks.
- Corpus [Core p54 priority table](../../rules/character-creation/sr3-master-priority-numeric-p54.yml),
  [Core p60 creation resources](../../rules/character-creation/resources.yml),
  [Core p63 finish rules](../../rules/character-creation/sr3-core-starting-nuyen-karma-p63.yml),
  and [Companion point-buy resources](../../options/character-creation/srcomp-point-buy-resources-p14-15.yml).
- Native creator ran in a disposable scratch checkout with 16 exact
  dependency pins and Node 24.22.3. Its existing suite reported **29/29
  pass**; the targeted comparisons below ran in addition. The legacy
  **NSRCG executable was not run**. Its stock config, DAT data, and
  documented functionality are not observations of GUI output.

## What matched

- All 15 Standard priority cells (Attributes, Skills, and Resources
  at priorities A–E) matched the native creator and the archived table.
  The comparisons used legal unique assignments, including a Dwarf for
  tests that need to assign priority E outside Race.
- Starting spell budgets matched the NSRCG defaults: Full Magician 25
  and Aspected Magician 35.
- Ordinary datajack is 1,000¥ and costs 0.20 Essence in both NSRCG DATs
  and the native purchase quote. Use the ordinary item, not an older
  sourced rated-datajack entry.

## Reproducible first character

- Human, mundane: Race E; Magic D; Attributes A; Skills B; Resources C.
- Assign 5 to each of the six attributes. Take Etiquette 5 and English 4,
  two level-1 contacts, one month of Low lifestyle, and one standard
  datajack. No other purchases or optional-profile adjustments.
- Expected quote: 90,000¥ starting resources; 2,000¥ spent; 88,000¥
  unspent; Essence 5.80. Set starting-cash dice to 1, 3, 6 for an
  injected-dice native test: 9,800¥, Karma Pool 1. Native result matched.
- Legacy GUI pass: use its Standard profile and save/export the quote
  before finalization. Record whether it displays 88,000¥ unspent and
  5.80 Essence. If it doesn't expose controllable cash dice, don't
  compare a random result against 9,800¥; record the dice or compare
  only the pre-roll quote. Do not install the legacy program on the
  user's live machine solely for benchmarking.

## Real gap to carry forward

**Companion point-buy is in our rules archive but not implemented in the
tested native priority-only creator.** NSRCG documents the mode; its
standard config sets 105 BP and exposes the same eight Resource amounts
recorded in Companion (500¥ through 1,000,000¥). The native quote rejected
the benchmark's point-buy input rather than silently treating it as a
Priority build. This is an implementation coverage gap, not missing
transcription of the Resource table. Next slice: build a Companion
point-buy component fixture from the published signed costs, compare
legal totals/overspend and type restrictions, and maintain separate
profiles rather than imposing optional rules on standard Priority.

Keep checking later official changes even where the old tool looks
thorough. The archive's optical chip examples still quote 5¥/Mp; the
[English publisher errata p296](https://www.nullsheen.com/posts/erratasr3/)
corrects the base price to 0.5¥/Mp. This is a known stale data example,
not a new benchmark discrepancy.
