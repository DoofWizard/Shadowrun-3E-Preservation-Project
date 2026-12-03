# MitS Detection Touch: corrected-printing review and Express pilot

Status: review candidate only. Not a canonical record, transaction receipt, source enrollment, or engine pass.

## Bound correction

The FASA7907 p56 prose excludes Detection and Health, while its table includes Detection and the four p53 examples all apply the discount. This is already captured in the [range modifier](https://github.com/DoofWizard/Shadowrun-3E-Preservation-Project/blob/87b374e575341c6d0afa8b966ed4dee8d6e62247/rules/magic/mits-spell-design-drain-modifiers-original-p55-56.yml) (blob 21d6ade16d7ea45918e4d7866dc1283573076350) and [Drain Code](https://github.com/DoofWizard/Shadowrun-3E-Preservation-Project/blob/87b374e575341c6d0afa8b966ed4dee8d6e62247/rules/magic/mits-spell-design-drain-code-original-p53-55.yml) (blob 216b59101c71f9f58e971a91eefc684b2e6ac3b5). Preserve these records as the original-reading evidence. FASA printed pp53, 56 correspond to PDF54, 57.

The [publisher's v3.0 errata, mirrored by NullSheen](https://www.nullsheen.com/posts/erratasr3/#magic-in-the-shadows), explicitly removes Detection from the exclusion on p56. The [FanPro 2005 printing, printed p56/PDF58](https://echopulse.net/game_related/shadowrun/FnPr-SR_MagicShadows.pdf#page=58), agrees in both prose and the C/D/I/M table. The [four worked examples, printed p53/PDF55](https://echopulse.net/game_related/shadowrun/FnPr-SR_MagicShadows.pdf#page=55), independently yield the same final codes. The [credit page, printed p5/PDF7](https://echopulse.net/game_related/shadowrun/FnPr-SR_MagicShadows.pdf#page=7), identifies January 2005 v1.0, based on the corrected 2003 fourth printing. This pass read the later printing and publisher errata reproduction, not a fresh view of the owner-held FASA scan.

Proposed corrected rule: for an eligible Touch spell in Combat, Detection, Illusion or Manipulation, lower **Drain Level** by one, not Drain Power. Health does not take that separate discount. Caster Only contains the Touch adjustment; do not subtract it again. Do not change unrelated categories, floor/overflow rules, target eligibility, or range of the sense itself. Leave the original records and their original contradiction intact; encode the corrected interpretation beside them only after the normal source eligibility and acceptance checks. The narrow owner handoff is to the MitS source owner and Expanded Rules Acceptance: authenticate/enroll the exact later printing or supported publisher errata, then bind this single scoped precedence decision against both pinned records. No book-wide enrollment or credit is implied by this note.

## Reference expectations

| Case | Base Level | Other Level shift | Separate Touch shift | Net Power shift | Final Level |
| --- | --- | --- | --- | --- | --- |
| Detect Life | L | 1 | -1 | 0 | L |
| Analyze Device | S | 0 | -1 | 1 | M |
| Clairvoyance | S | 0 | -1 | 0 | M |
| Mind Probe | D | 0 | -1 | 0 | S |
| Health: Touch already included | M | 0 | 0 | 0 | M |
| Detection: no Touch | S | 0 | 0 | 0 | S |
| Combat: eligible Touch | S | 0 | -1 | 0 | M |
| Caster Only: no separate Touch | D | -3 | 0 | 0 | L |

The first four cases are published results; the last four are isolated regression controls. Eight arithmetic expectations agreed in a local reference check. This was not a run of a Black Ledger, Sprawlborn or preservation acceptance engine. For the production test, run through the real spell-design consumer and assert level and power separately, including the no-stacking control.

## Express transcription trial design

1. **Local input preparation.** Run local OCR/render; select only open slices with exact source/printing, PDF and printed pages, and pin the existing rule blobs. Provide the minimum source excerpts authorized for this use; keep original PDFs and private storage locators local. Never send an entire book to the trial.
2. **Three fixed evaluation packets.** This scope is the conflict case. MitS p61 Oath is the clear prerequisite case (magical-group membership). Original-only degraded p88 is the abstention case: preserve readable results, flag unreadable fields, and do not fill holes with a different edition or an inferred pattern. Keep gold outcomes out of the model input. Request IDs and candidate output only; no publication rights.
3. **Compare like with like.** Run Skyfall and the approved API model against identical labeled inputs after separately approving credit use and source transfer. Use structured fields: source ID/printing, printed page/PDF page, record ID/current blob, rule/qualifier, observed discrepancy, corrected interpretation, abstentions, and proposed test. Grade exact numbers, omission of qualifiers, correct conflict/printing, abstention, duplicates, reviewer minutes, latency and API cost per accepted delta. An invented value in the abstention case fails the pilot. Canonical acceptance and engine checks remain separate.
4. **Then pick the mode.** Use an interactive API call for the controlled comparison. Use [Batch](https://developers.openai.com/api/docs/guides/batch) for approved overnight extraction only after the trial helps: the documented discount is 50%, with up to 24 hours to complete. One request per eligible scope with a stable ID. Reuse unchanged outputs and submit only inputs whose source digest, reviewer decision, or target blob changed. Do not recycle the live-show API approval into an SR3 run.

This review made no model/API calls and changed no canonical rules or worker settings.
