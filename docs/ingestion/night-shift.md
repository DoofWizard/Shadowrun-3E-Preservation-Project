# SR3 Night Shift — emergency supplement v1

**Status: pilot, proposal preparation only.** This is supplemental and isolated.
It does not replace the scheduled specialists, loosen any gate or change the
canonical rules. No Codex or Work mode calls. Normal ChatGPT conversations may
independently review local handoffs when supplied with bounded source evidence.
There is no automated ChatGPT login or browser interface automation.

## MSI setup (Windows, Python 3.12, Git)

Use a separate clean checkout of this branch, not a developer's dirty
workspace. Source PDFs must be lawfully held, locally readable and matched
to the repository's primary manifest hashes. Supply a folder containing only
relevant originals (e.g. Drive for desktop pinned/offline files). No Drive-wide
sync or public upload is needed. The existing source verifier is called for
each admitted manifest. PDFs and proposal output stay outside Git.

Install a compatible llama.cpp Windows CUDA release and obtain a suitable
locally licensed instruct GGUF (start with a quantized 7–8B model; qualify
against real SR3 pages). Use existing local infrastructure if available.
Night Shift itself does not download a model or use a paid API. An optional
existing loopback OpenAI-compatible endpoint can replace llama-server. No
endpoint means extraction-only.

From a separate checkout, open PowerShell and run:

~~~powershell
cd tools\continuous_sprint\night_shift
.\setup.ps1 -SourceDir "D:\SR3-originals" -LlamaServer "D:\llama\llama-server.exe" -ModelFile "D:\models\instruct.gguf"
.\start.ps1 -InventoryOnly
.\start.ps1 -Hours 0.25 -Source FASA7908 -MaxJobs 8
.\status.ps1
~~~

These paths are examples, not detected paths. Use the actual MSI paths.
If scripts are restricted, run only a trusted reviewed copy using the
appropriate process-scoped PowerShell execution policy. Setup creates
a venv and installs PyMuPDF/PyYAML, runs fast contract tests and writes
configuration outside the checkout. No administrator privileges required.

OCR is optional (-EnableOCR) and requires Tesseract language data available
to PyMuPDF. Table discovery uses PyMuPDF. Docling/RapidOCR and a visual
multimodal reader are future adapters, not installed by this pilot.
Inspect the original image when layout, columns, tables or glyphs are suspect.
Do not count OCR or valid JSON as independent review.

For an existing local endpoint:

~~~powershell
.\setup.ps1 -SourceDir "D:\SR3-originals" -Endpoint "http://127.0.0.1:8080/v1" -ModelName "your-loaded-model"
~~~

For extraction only:

~~~powershell
.\setup.ps1 -SourceDir "D:\SR3-originals"
.\start.ps1 -Hours 8 -ExtractOnly
~~~

## Qualify before an unattended run

1. Verify that inventory.json identifies intended source editions,
   hash matches, protected core/Denver exclusions, missing manifests and
   parse failures. Resolve source folder and authentication issues first.
2. Run the bounded Cannon Companion pilot above. Review a known accepted
   page blind against its original (including table cells and exceptions),
   a genuinely missing scope, a contradiction and an unreadable page.
   Measure wall time, omissions, false assertions, numeric fidelity and
   independent review effort. The built-in contract tests are not a real
   SR3 semantic benchmark; a local model is unqualified until this review.
3. Force-stop the supervisor during extraction and inference; restart
   against the same snapshot. Check no duplicate jobs or false completion.
4. Check GPU temperature/VRAM, disk usage and local model availability.
   Leave the MSI plugged in, ventilated, with lid open; prevent automatic
   sleep. The launcher requests system-awake state during its lifetime.
   It is not a reboot-resuming scheduled task.
5. Launch .\start.ps1 -Hours 8 (or start with a catalog filter). The
   launcher permits one supervisor restart within the remaining budget.
   A reboot or logout requires a new manual launch; the database resumes.

## Private results

Default root: %LOCALAPPDATA%\SR3NightShift. Contains config.json,
nightshift.sqlite, inventory.json, morning-report.json, HANDOFF.md, and
jobs/<sha256>/input.json, evidence.json, proposal.json. Do not commit or
share raw copyrighted pages or source cache in the public repository.
The STOP file requests a bounded safe stop; a new manual launch clears it.

Jobs are pinned to original PDF hash, manifest hash, physical page,
current matching-record content, extraction profile and model profile.
A changed source, context or model is a new job. Existing queue pages
are prioritized, then pages without known matching direct-source records,
then pages with records. A page match is not proof of complete mechanics.
Legacy sources retain edition scope and require precedence adjudication.

Each local model response must cite extracted segments and known IDs;
numeric-token checks reject unsupported numbers. These are conservative
syntactic checks only. They do not prove cell alignment, omitted exceptions,
source accuracy or complete original-page mapping. All results are unreviewed.
No printed page is inferred from a PDF offset. The source-owner handoff
must independently derive printed folio and original baseline.

The original gates remain mandatory: fresh original Drive acquisition,
independent original-source baseline/candidate, source-owner transaction
stage/prepare, ordinary supported Contents write, exact readback, confirm,
and source index. The existing expanded_acceptance validators and receipt
adapters remain authoritative. Use them on independently prepared inputs,
not fabricated receipts. Night Shift never writes canonical records,
never fabricates independent review or grants mechanical/page credit.

Existing workers continue as before. The MSI cannot automatically inject
private handoff files into those scheduled conversations. Share a small,
authorized review package in normal ChatGPT, or use the existing approved
transfer bridge. No routine Codex or Work mode usage. Reserve those modes
only if the owner separately authorizes final engineering.

## Morning acceptance dashboard

Distinguish authenticated sources, queued physical pages, extracted pages,
draft proposals, review-only results, blocked jobs and canonical acceptance.
The report leaves the denominator of outstanding mechanical obligations
unknown until independently inventoried. It does not promise full rules in
8 hours. V1 is a local preparation pipeline, not an independent acceptance
factory.

Existing reconciliation audits with original hash matches and referenced live blob checks
are listed in inventory.json. These are leads, not acceptance. Optional
-AcceptanceInputs points to a private folder containing inputs.json with a sets
array: each entry has id, review, review_sha, bindings, bindings_sha, evidence,
and evidence_sha. Paths are relative to that folder, and the three hashes must
be independently established. The existing blocker_triage.py runs before
local inference and reports diagnostics in receipt-triage.json. Do not make
up pins or reconstruct historical receipts. No acceptance is implied.

Remaining engineering: exact multi-source obligation inventory, independent
review routing, measured semantic qualification, Docling/visual table
recovery, scheduled reboot recovery and portable acceptance export.
