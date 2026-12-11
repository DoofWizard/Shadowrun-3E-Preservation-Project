# Matrix Orange project-profile registration

FASA Corporation, *Matrix* FASA7909, Shadowrun Third Edition fictional tabletop RPG, printed pp. 112, 113, and 115, physical PDF pp. 113, 114, and 116. This is a project-rule workflow, not a source erratum or a printed-page receipt.

The source ingestion command accepts source-record YAML paths. The separate owner-approved profile is JSON, like the prior Matrix p47 and p116 profile documents. The standalone `tools/ingestion/matrix_project_profile_gate.py` validates only the exact Orange candidate and receiving path. It does not change the source gate or make other JSON paths eligible.

The Matrix publication owner uses the approved candidate and private review receipt from the existing handoff. Fetch the current canonical file as exact bytes, and run:

```sh
python tools/ingestion/matrix_project_profile_gate.py prepare baseline.yml candidate.json review.json docs/ingestion/matrix-orange-trigger-step-project-override.json > plan.json
```

Only if the plan passes, check whether the destination already exists. If absent, register those exact reviewed bytes via the ordinary GitHub Contents workflow. If present and identical, use the actual commit and verify readback rather than writing it again. If it differs, stop and reconcile it with the publication owner. Do not change the canonical file.

Fetch the profile and canonical file as exact bytes at the actual commit returned by GitHub, then run:

```sh
python tools/ingestion/matrix_project_profile_gate.py confirm baseline.yml candidate.json review.json docs/ingestion/matrix-orange-trigger-step-project-override.json plan.json readback.json readback-baseline.yml <commit-sha> docs/ingestion/matrix-orange-trigger-step-project-override.json
```

Record the actual commit and verified blob in the project's acceptance handoff as a project override only. Never use this receipt to advance the source manifest or checkpoint, award printed-page credit, claim independent acceptance, or claim that the game runtime has loaded the rule. Do not commit the private review receipt or original PDF. A changed source baseline or a changed approval must go back for targeted review.
