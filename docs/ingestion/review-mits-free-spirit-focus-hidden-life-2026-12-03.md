# Free spirits: focus eligibility and Hidden Life precedence

Review-only. These are tabletop game rules and proposed engine fixtures. No rule record, source manifest, or engine was modified.

## Evidence

Original FASA7907, 178 physical PDF pages, 123,917,505 bytes, SHA-256 d96829f0393ed61052d7d7b8ab9e355c37156788dd5594ff4bd1e30df6eed427. Visually inspected printed p95/PDF96 and pp116–118/PDF117–119. The later [FanPro Spirit Battle](https://echopulse.net/game_related/shadowrun/FnPr-SR_MagicShadows.pdf#page=97) and [Hidden Life](https://echopulse.net/game_related/shadowrun/FnPr-SR_MagicShadows.pdf#page=119) retain the incompatible wording. This is not a newer-printing correction.

## Ready for source-owner review: a standard spirit focus does not work on free spirits

Printed p116/PDF117 distinguishes a category-matched ordinary spirit focus from a focus enchanted for an individual free spirit using its true name. Update the interface that consumes the ordinary rule, not the item catalog. Preserve ordinary spirit-focus eligibility against non-free targets; grant nothing against a free spirit by type match alone. A custom focus is eligible only for the individual it was created against, subject to the normal applicable focus tests. Knowing the name without the purpose-built focus confers no focus dice. Unique enchantments are a separate option, not another source of general focus dice. Do not invent custom prices, bonus stacking, bonding rules or eligibility for tests unrelated to the focus.

| Fixture | Expected decision |
| --- | --- |
| Standard type-matched focus, non-free target | Existing normal resolution unchanged |
| Standard type-matched focus, free target | No focus benefit |
| Matching custom focus, free target | Eligible for applicable focus benefit; not automatic test success |
| Custom focus for A, same-type free spirit B | No focus benefit |
| True name known, only a standard focus equipped | No focus benefit from that focus |

Comparison: rules/magic/spirit-foci.yml (5d030b01231c733f32f29c15512fb00bf7fb9c22); entities/magic/spirit-focus.yml (880a1d15ddf2c748c3163d6630e507fd19f19b17); rules/spirits/true-names.yml (227e217ddb2d0422d0c7f3d08506031d13da8eb3); rules/magic/mits-unique-enchantments-original-p46-47.yml (de1a87899653d64c7f7d3cef83eacb83b3a4c1d2). Preserve the original wording of each pinned record. Route a bounded effect/eligibility delta to MitS owner and Expanded Rules Acceptance; no credit for existing item fields.

## Hidden Life: preserve the conflict; optional playtest ruling

The general quest passage explicitly includes spirits with Hidden Life and describes a terminal Spirit Battle result. The specific power says the spirit cannot be permanently banished or destroyed while the hiding place is intact, even if its name is known; if physical-form regeneration fails, the spirit is only disrupted. Destruction of the hiding place is the power's explicit destruction route. Both original and later printing keep those statements. Neither printing supplies a clear precedence answer.

Suggested **opt-in playtest ruling**: permit the battle but let the specific protection win for the permanent outcome. While the hiding place is intact, a victory cannot set the destroyed flag; use disruption for a would-be fatal outcome in this profile. Destroying the actual hiding place ends the spirit by the specific rule. Leave duration and retrieval to existing disruption rules; no invented timing. Keep this playtest ruling separate from canonical data and always label the condition in runtime results. Do not automatically make a person a valid hiding place: the printed metahuman case is speculative.

- Known name + win at Citadel + intact hiding place -> still not destroyed **under this profile**.
- Failed physical-form regeneration + intact hiding place -> temporary disruption (explicit printed power).
- Destroy the actual hiding place -> spirit destroyed (explicit printed power).
- No Hidden Life -> existing battle and True Name gates apply; no blanket protection.

Comparison: rules/magic/astral-quest-types.yml (8c5be72bfa04050c4e866c76987bef0ea31c9eac) and rules/spirit-powers/hidden-life.yml (6290a8b9b5eb540d1c9c559421048d7d59ebf80e). Keep the source disagreement. These are proposed engine expectations, not executed game behavior.

## Reuse and next handoff

The already registered Astral Gateway guard, death/return boundaries and possession exception match the original p117/PDF118. Do not create a new Gateway rule to restate them. The revised Good Karma record already covers the 2D6 new-power check at Force advancement; do not count that as new from this review. Review the focus exclusion as its own bounded delta. Keep the Hidden Life choice playtest-only unless separately adjudicated. No API use.
