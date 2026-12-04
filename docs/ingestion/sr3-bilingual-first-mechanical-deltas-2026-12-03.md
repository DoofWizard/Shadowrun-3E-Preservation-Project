# Bilingual SR3 intake: first mechanical deltas

The goal is to ingest **what the corpus lacks**, not import a second copy of
every English or German row. The [machine-readable intake](sr3-bilingual-source-intake-2026-12-03.json) indexes
all 25 English and 23 German DAT files from the [NSRCG maintainer](https://nsrcg.neocities.org/).
Both ZIP integrity checks passed. It found 9,929 English and 5,966 German
non-comment lines with a possible book/page key. These are search leads, not
unique rules or rules added. The source codes include fan, custom and
earlier-edition material, and grouped rows can reuse page keys. Join by edition,
book, section, variant and mechanic; the same page number is not enough.

First pass compared sampled candidates to 7,280 corpus records at `788ddc79f9802f110f35fb7a054f7f9c921b00fa`.
Here is what actually turned up. Matched originals stay unchanged; the
effective corrections and the localized additions are separate tracks.

## Ready for source-owner publication review: two mechanical corrections

Publisher evidence: [English Shadowrun Companion errata](https://www.nullsheen.com/posts/erratasr3/)
and [German Kompendium 3.01D errata v1.1](https://github.com/VanNostrand/Shadowrun-3.01.1D/raw/35c1cc01b45e23f662c778aeef258d1f4431c696/Offizielle_Errata/Kompendium-Errata.pdf).
The printed originals in our records retain the old readings.

- **Jack Itch**, English Companion p29 / German p28: after disconnecting,
  lower the penalty by one each **(10 − Willpower) minutes**. This replaces
  the old **(Willpower + 2)** interval still present in the corpus's
  [Matrix Edge/Flaw record](../../options/character-creation/srcomp-matrix-edges-flaws-p28-29.yml).
  No change to onset, progression while connected, or forced disconnect.
  Boundary fixtures: Willpower 3, start +3 → no decay at 6 minutes, +2
  at 7, +1 at 14; Willpower 5 → one step each 5 minutes. Do not infer an
  interval floor for out-of-range input from this correction alone.
- **Natural Immunity**, English Companion p20 / German p21: the English
  publisher explicitly replaces **both** third-paragraph intervals with
  **(30 − Body) / 2 hours**. The [live historical record](../../options/character-creation/srcomp-physical-edges-flaws-p19-22.yml)
  currently uses a days formula. Apply the correction to both the repeat-use
  interval and the recovery interval in the fictional rules. Keep the Edge's
  eligibility and outcomes otherwise intact. At Body 6 both intervals are
  12 hours; at Body 7 they are 11.5 hours. No rounding rule is inferred.

## Localized additions: three vehicle entries across two models

Publisher evidence: [Rigger 3.01D errata v1.5](https://github.com/VanNostrand/Shadowrun-3.01.1D/raw/35c1cc01b45e23f662c778aeef258d1f4431c696/Offizielle_Errata/Rigger3-Errata.pdf).
Neither model name nor the City Scooter alias occurred in the English NSRCG
vehicle DAT or the searched live corpus. This is an identified addition to the
current project, not a claim the models never appeared in older publications.

- **VW CityScooter**, German p194. The publisher directly confirms game
  Speed **60** and entry code **1kh**. Keep the original code until the
  legend is checked. German DAT also lists a price of 5,975¥ and other
  fields; don't promote those without the book page. Stage a partial
  localized record with just the verified fields.
- **Dornier Intercity**, German p196. German DAT lists separate passenger
  and freight variants. The erratum verifies the model and correct vehicle
  column headings, **not** the numeric rows. Stage two source-check targets
  rather than just one merged roster entry. Do not fill either production
  row from the fan data alone.

## One variant to keep distinct, one duplicate to skip

- **GMC-Nissan Hovertruck:** German Rigger errata pp190/228 supports street
  index **1** and availability **10/10 days** for that printing. The German
  DAT still says 4/4 days, and the current original-English record marks the
  availability unclear. Preserve this as a German witness/variant; do not
  overwrite the already recovered English Revised cost and economy.
- **Ballast tanks:** the German p116 formulas already match the [English
  Revised design enhancements](../../rules/vehicles/r3-revised-design-enhancements-p116-118.yml).
  No new work.

## Next in the intake

If a published chapter is already in the English corpus, skip covered
mechanics and retain only a variant or a newer applicable correction.
Prioritize German-localized Rigger roster entries and Arsenal 2060's regional
catalog, not their English duplicates. The German code-page inventory gives
owners the exact search targets, not a claim those lists are all unique.
For the active **Matrix** book, Jack Itch is a relevant Companion dependency;
route the correction to the Companion owner rather than making every worker
retranscribe it. Do not change the active-book order, the settled Matrix table
rulings, the archival original data or worker authority. This packet stages
findings. It does not register canonical records or claim engine integration.
