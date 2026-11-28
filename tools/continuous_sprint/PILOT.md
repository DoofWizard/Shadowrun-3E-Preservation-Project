# SR3 progressive production pilot (draft-only)

## Purpose and authority

Reuse the existing continuous_sprint runner and its fail-closed draft-only contract. The canonical source owner still independently authenticates fresh original Drive bytes, reviews original pixels, prepares the independent baseline and same-substance candidate, stages, writes through the approved Contents path, reads back, confirms, indexes and archives each transaction. Neither the pilot nor a source probe can accept canon, confer engine readiness or advance global pages. Existing ownership, schedules, protected core and Denver checkpoint remain unchanged. No external upload or publication of PDFs, page renders, evidence or proposals is performed by the pilot.

## Phase 1: source readiness

The seed plan is a private-local execution projection of existing owner dossiers, not a new authoritative backlog. At snapshot c2032297382800ca84f9263ada18df53740c0ab5:

- Magic: source-delivery probe only. Its demonstrated gaps include held/denied transactions and an unreadable scan. Do not replay or reformulate them; owner must identify a distinct eligible scope or authorized changed prerequisite before a draft job is added.
- Augmentation: bounded candidate review of remaining unbound original game effects on pp119–123/PDF120–124, per the current source owner next cursor. Existing compound, pharmaceutical, street and magical-effect records are extensive. Explicitly exclude already reviewed fields and all held/conflicting/denied scopes. The candidate may correctly produce no new work. No claim that a novel field is already proven.

Keep the two checkouts separate: a clean, fetched canonical main checkout, and a separate checkout of this development branch supplying the pilot code. Use the original registered, locally mirrored PDFs with catalog numbers in filenames. Do not place results within either the canonical repository or PDF mirror. Paths below are examples, not a verified MSI installation.

```powershell
# Run in the canonical checkout:
git fetch origin main
git switch main
git merge --ff-only origin/main
# Run with the development checkout's pilot.py:
py -3 -m pip install PyYAML==6.0.2 pymupdf
py -3 C:\Projects\SR3-Pilot\tools\continuous_sprint\pilot.py --repo C:\Projects\SR3-Main --source-dir D:\SR3-Original-PDFs --results-dir D:\SR3-Pilot-Results
```

The probe does not mutate results, execute Codex, or create tasks. It checks actual Git blob bytes against both the checked-out commit and the explicit manifest pin; verifies the actual original hash and executes the repository verifier. For a draft candidate it checks physical page bounds; the source owner must still authenticate the actual printed-to-PDF mapping. A local fetched ref is not a guarantee that remote main remains unchanged. Fetch again immediately before a run; if the relevant pin changes, reconcile against the latest dossier and deliberately revise the plan. Never downgrade to a stale manifest or replay denied work.

## Phase 2: bounded local execution

After source readiness passes and the authorized owner confirms an eligible distinct scope, run the same command with `--execute`. It performs one serial local pass, not a persistent service, and delegates draft work to the existing runner. The runner authenticates the source again at execution (intentional conservative redundancy in this pilot; measure before optimizing). Each candidate receives an atomic local attempt directory keyed by the exact job definition and source manifest pin, a single-supervisor lock and a hash inventory of report/YAML outputs. Existing attempts and abandoned locks require deliberate local reconciliation; never delete them just to retry a denied payload. An interrupted attempt cannot grant acceptance.

The existing runner copies a temporary repository workspace and invokes authenticated Codex CLI. The real host must have that CLI and authorized source files; synthetic tests do not qualify them. Treat the results directory as private. No upload happens automatically. Review proposals and handoff receipts locally and transfer only through an already authorized private channel to the owning reviewer. Do not send any draft to the public repository or change any protected gate.

## Phase 3: measured rollout gate

Compare baseline and pilot windows on the same source/owner and comparable work: actual source acquisition/verification time, draft pipeline time, owner review/publication time, unique newly confirmed and indexed original-derived mechanical fields and scopes, duplicates, blocked reasons and independent book acceptance. Source verification, draft counts, no-op review and archived evidence are distinct metrics; none is a new accepted mechanic. Existing report metrics supply owner-stage output until structured integration is qualified.

Promotion requires a real-host readiness receipt, an actual eligible draft and independently verified owner transaction, no duplicate or protected-path writes, and evidence of improved verified throughput. If Magic has no eligible distinct scope, retain its probe status and do not create make-work. Then evaluate parallelism and integration into the existing ledger; don't change the ten hourly schedules based on a synthetic test. Reuse the existing runner and batch lookup accelerator, avoid new competing worker queues. 

## Tests

```sh
python -m unittest discover -s tools/continuous_sprint -p 'test_*.py' -v
```

Tests use synthetic Git repositories and source bytes, plus a mocked draft runner. They are not actual original-source, Codex, or end-to-end acceptance proof.
