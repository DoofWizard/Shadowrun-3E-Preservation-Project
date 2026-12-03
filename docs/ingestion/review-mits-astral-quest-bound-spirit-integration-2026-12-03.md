# Astral Quest: bound-spirit call integration check (SR3)

Review-only handoff. The mechanic is already registered; no added transcription or page credit.

- Quest group admission: `procedures/magic/astral-quest.yml` blob `0eccd5550d2f9e4b0ea594614f89628a0204f262`, MitS printed pp. 92–95 / PDF pp. 93–96. Travelers must start simultaneously with shared intent; no late join or rejoin after forced return.
- Separate call by a quester: `rules/magic/mits-spirit-movement-original-p96-98.yml` blob `f62e70f2e5a65b10f5828d21dd8b1259b47ff1fb`, printed p. 98 / PDF p. 99; original audit blob `593d008b924122a2afc0e7931cba6a2e046f7852`. A quester may bring or call an already-bound spirit on the metaplanes. That automatically triggers the spirit's opposed attempt to go free: spirit Force versus quester's Charisma. The spirit uses twice its Force on its native plane for this test only.

| Case | Action after the Dweller | Expected behavior before dice resolution |
|---|---|---|
| Independent traveler | Attempt to join a quest already underway | Refuse late group admission; no spirit-freedom test. |
| Bound spirit, other plane | Active quester calls own bound Force 3 spirit; Charisma 5 | Allow separate call; initiate exactly one opposed freedom test using Force 3 versus Charisma 5. |
| Bound spirit, native plane | Same call on that spirit's native plane | Initiate exactly one opposed freedom test using Force 6 versus Charisma 5; stored Force remains 3. |

Do not route the spirit call through group admission or create a general late-join exception. Do not treat calling a bound spirit as unrestricted summoning or bypass the separate disrupted-spirit recall and banishment rules. No assumption here about opposed-test tiebreaks; use the existing engine procedure. Next: wire and run the fixture through actual runtime dispatch. No engine run is claimed.