# CyberSentinel handoff

## Resume here | 2 January 2027

The verified application revision is f4b083d232cbb2feed980186ed2f6b2ebf32f4b1 on main. [Run 52715070801](https://github.com/Manav1303/CyberSentinel_final/actions/runs/52715070801) passed all 20 required steps. Verify subsequent revisions separately. The development dashboard and API responded with HTTP 200 and the database was connected. Google sign-in was in setup mode. Docker management access was denied.

1. Resume the [independent v3 notebook](https://colab.research.google.com/github/Manav1303/CyberSentinel_final/blob/f4b083d232cbb2feed980186ed2f6b2ebf32f4b1/cloud/review_independent.ipynb) only with a fresh request allocation or completed checkpoints. Use docs/AGENT_EVALUATION.md for the private export and scoring command. The offline notebook, scorer and frontend comparison detected a deliberately missing remediation step. This is a pipeline test only. There is no new model score.
2. For hosted checks, first confirm a deployment endpoint and approved hosting plan. Use docs/RUNBOOK_OPERATIONS.md for origin checks, roles, persistence, recovery and rollback. Record actual hosted timings and revisions. Do not downgrade migration 0006 to revert the application.
3. Verify Grafana panels with authenticated access and confirm both running image labels and non-root users. Human review remains deferred.

## Release checks | 30 December 2026

GitHub main at bc88116 passed run 52558275160, attempt 1. All three jobs and 20 required steps passed, including the browser comparison tests, PostgreSQL rehearsal and Grafana verification. These results apply to that published revision. They supersede the earlier browser verification gap for that build only.

The new changes add a CI checker, a hosted frontend API origin check and an optional dashboard origin check in verify_release.py. Local verification passed 35 frontend, 30 backend configuration, 15 monitoring and 9 cloud tests. Use docs/RUNBOOK_OPERATIONS.md after publishing. Verify the new main SHA with its own Actions run ID, then confirm the running image revisions. Keep local and hosted results separate.

Still open are local Docker replacement, hosted login and role checks, protected backup recovery, performance and rollback. Independent v3 has no real result in this handover. Human review remains deferred. No new Gemini calls were made.

## Release candidate | 29 December 2026

Start with the release checklist in docs/RELEASE_CHECKLIST.md. The code checkpoint is aefbd89. The latest documentation accompanies it. Confirm GitHub main and CI before rebuilding. Use the revision check in docs/RUNBOOK_OPERATIONS.md on both images. A healthy development API does not identify the deployed revision.

The offline checks passed for recovery, score comparisons, configuration and packaging. Two clean frontend builds passed. Browser verification of the new comparison controls and extended stability testing were interrupted by a telemetry restriction. Docker access was denied. Hosted Google sign-in, PostgreSQL recovery, live performance and rollback remain unverified.

For independent review v3 use cloud/review_independent.ipynb from the published checkpoint. See docs/AGENT_EVALUATION.md for recovery and scoring. No real v3 export was found. Prior request allocations are spent. Do not make new calls without authorization or promote mock results. Human review remains deferred.

## Recovery verification | 29 December 2026

Confirmed GitHub main at 05bf657. The subsequent monitoring and recovery commits are local. The focused release, storage and recovery suite passed 39 tests with synthetic data. The independent SQLite copy passed with 202 files, failed after a same-size change beyond the first 100 rows and passed after repair. See docs/RUNBOOK_OPERATIONS.md.

Extended checks stopped during automatic review of unrelated telemetry. No sustained result is available for this run. Next verify CI on the published commits, rebuild the deployment and rehearse a separate PostgreSQL restore. Hosted OAuth, performance checks and the independent v3 evaluation remain pending. No additional Gemini requests.

## Dashboard score import | 29 December 2026

The offline scorer now supports --export. See docs/AGENT_EVALUATION.md. The dashboard separates complete cases from individual checks and accepts five-stage score files as well as legacy four-stage files. Verified original 6/12 (47/60 checks), revised 12/12 (60/60) and independent holdout 8/12 (56/60). Three private score files are in backend/local_scores in the working project only. Keep them and raw responses out of Git. No new provider requests or model training.

Production preview passed the offline score import test twice including mobile width. Publish the pending main commits and rebuild before expecting this view on the running Docker installation. Review v3 remains unmeasured. Previous release blockers still apply.

## Shared deployment checks | 29 December 2026

The API image now includes a configuration check. See docs/RUNBOOK_OPERATIONS.md. Both Render templates passed with synthetic environment settings and rejected a missing administrator. This run passed 74 focused backend tests, 5 cloud tests, 5 monitoring tests and 21 frontend tests. The running local installation served 100 reads, matched two PDF checksums and returned six valid metric series. The highest route p95 was 36.46 ms.

Pending external checks include publishing main, verifying CI and Docker replacement, running the review-v3 notebook with a new request allocation, and testing real sign-in, storage recovery and performance on an approved deployment. The new image has not been deployed. Human review remains deferred.

## Review v3 candidate | 29 December 2026

The four review-v2 misses suggested checks without explicitly requesting a developer decision. The revised instructions ask for developer review of a specific missing or conflicting record and a final staging observation. The dashboard continues to withhold changes when evidence is insufficient. No model weights changed.

The previous 12 holdout cases are now regression data. Offline replays still score 6/12, 12/12 and 8/12 for the original, revised and prior independent exports respectively. The 12 new cases have been tested with mock responses only. No Gemini score exists for v3.

After a new request budget is available, use cloud/review_independent.ipynb on hosted CPU. Keep synthetic-review-holdout-v2.json private. From backend run the following command.

```powershell
.\.venv\Scripts\python.exe review_batch.py "$env:USERPROFILE\Downloads\synthetic-review-holdout-v2.json" --independent
```

## Shared login verification | 29 December 2026

Local checks passed for staging and production settings with a simulated Google provider. Tests covered dashboard origin handling, signed-out requests, admin and reviewer identity mapping, unlisted identities and provider downtime. Local login policy is unchanged. Real hosted sign-in still requires the deployed origin, enrolled accounts and provider verification. The latest local run passed 27 focused tests and 100 dashboard/API reads with two matching PDF checksums. The largest per-route p95 was 38.48 ms. These timings apply to the running local build only.

## Recovery and monitoring | 29 December 2026

Main only. The local rehearsal passed 24 backend checks and five monitoring tests. The live local check confirmed a fresh API scrape, both alert rules evaluated and all six series valid. The earlier local timing run checked 100 responses and two PDF checksums. These results do not certify production.

Next push the pending main commits and verify CI, including the new disposable backend replacement check. Direct Docker engine access was denied here. The two-process storage rehearsal used temporary folders without a container replacement. See docs/RUNBOOK_OPERATIONS.md for separate source and restored inventory checks. Paid hosting, production identity enforcement, live recovery remain pending. Human reviews remain deferred.

## Release checks | 28 December 2026

**Resume here.** Main only. Local Google enforcement and human reviews deferred by the owner. CI passed on 4321c9d. Offline replay confirmed 6/12 baseline and 12/12 review-v2 on the same synthetic cases. All 13 changed checks improved. No human decisions or model training. The checkpointed Colab run completed all four requests on 29 December 2026. The observation digest matched the fixed 12 cases. Full offline backend replay confirmed 8/12 complete cases. Analysis, validation, priority and retrieval each matched 12/12. Remediation matched 8/12 because cases 03, 05, 07 and 09 lacked the required review keyword. All four references matched. Keep the downloaded export private. Treat these cases as regression data if used to revise the prompt. Do not repeat the requests. Score the separate export from backend with python review_batch.py <private-export> --holdout. Do not commit raw responses. See docs/AGENT_EVALUATION.md.

Both Render blueprints now have offline validation. See docs/RUNBOOK_OPERATIONS.md for isolated recovery verification. No paid resources were provisioned. Next verify the current commit in CI, approve hosting and test actual storage after restart and recovery before release.

## AI review and reporting | 28 December 2026

**Resume here.** Main only. Google verification succeeded and the owner explicitly deferred enforcement. Keep local development access. GitHub run 52291722138 passed all three jobs on dbca14e. Recheck CI for the next revision. Docker access was denied to this workspace.

Original 12-case replay passed 6 complete cases. Validation and priority failed for contradiction, incomplete, early_sample and cache_conflict. Remediation missed incomplete, untrusted, early_sample, cache_conflict and final_log. The final log suggested masking but missed the rubric keyword. Keep the original rubric. Earlier independent-v3 files still show 14/16 remediation for v2 and 0/16 for v6. These historical results do not score the revised prompt.

Run the revised cloud/review_batch.ipynb only on confirmed free-tier hosted Colab, then use the comparison and private review commands in docs/AGENT_EVALUATION.md. No new live score recorded here. Human coverage remains 0/12. Do not promote until reviewed and tested on unseen data. The UI now withholds suggested changes for unlinked or insufficient observations. Raw evaluation outputs stay unchanged. Production hosting, storage and recovery acceptance remain pending.

## Session and role management | 27 December 2026

**Resume here.** Rebuild frontend and backend together. GET /api/v1/auth/session reports the caller's actor, role and login method after access checks. The dashboard hides administrator actions for reviewers and clears the in-memory credential at sign-out. Local owner setup only prepares a configuration line after Google verification. It never writes account permissions. Verify a real sign-in and bind the owner using docs/GOOGLE_LOGIN.md before shared use.

The prior commit 27b7712 is running with local setup enabled. GitHub run 52081536605 failed during monitoring. Job log access returned 403. New CI separates container startup from readiness and metric checks. Verify the next hosted run. Local Docker API access remains denied.

## Google sign-in | 27 December 2026

**Resume here.** Google Auth Platform and local Web client created. Follow docs/GOOGLE_LOGIN.md for the rebuild, owner verification and explicit role binding. Local access remains enabled. No real sign-in, production activation or live Docker rebuild confirmed. This implementation supports Google ID tokens only. Earlier OIDC status below is historical.

## Release follow-up | 27 December 2026

**Resume here.** Baseline 8b68243 passed all three jobs in GitHub Actions run 52077486093 including both dashboard runs and disposable database restore. Confirm the new revision separately. The revised prompt supplies validation to the remediation step. Follow docs/AGENT_EVALUATION.md for batch review. No live Gemini score or human approval claimed.

Local Grafana database and six Prometheus expressions passed. An authenticated visual check is pending. An isolated PDF backup round trip passed with an existing test database. No production data recovery was performed. The optional cloud/render-persistent.yaml is a paid Render blueprint, not deployed. Before activation confirm service costs, storage ownership and writability for the runtime user, independent backups, explicit HTTPS origins and distinct access accounts. Shared startup rejects missing administrators or development access. OIDC remains unimplemented. Keep staging private, check health, reviewer/admin isolation, report retrieval after restart and the restore procedure before public release.

## Phases 11 to 16 | 27 December 2026

**Resume here.** Main only. Baseline f9f1f2c passed all three jobs in GitHub Actions run 52076080546. Verify the next run for the new non-root checks, mobile navigation and dashboard timings. Rebuild both containers and check the six Grafana panels. Docker engine access was denied in this session. Live metrics were verified at Prometheus only. See docs/COMPONENT_PLAN.md for timings and functional results.

Keep deployment private. The Render configuration requires ACCESS_ACCOUNTS and CORS_ORIGINS as JSON arrays. Use distinct reviewer and administrator identities and the exact web origin. The staging kill switch remains on. No identity provider, durable cloud file storage, backup recovery of private evidence or external deployment was configured. Confirm these before release. The local workflow remains unchanged for access. Human quality remains 0/12. Follow docs/AGENT_EVALUATION.md for genuine private reviews. The PDF notification is in-app only.

## Report formatter | 27 December 2026

**Resume here.** Main only. Two hosted Colab position decoders (seeds 27 and 28) each reproduced the fixed synthetic wording for 50 training, 15 validation and 5,090 additional count combinations. Only the numeric slots vary. This measures formatting alone. The PDF uses the frozen first sentence for multiple open/resolved records. Other statuses use explicit totals. The report omits the synthetic verification claim. Rebuild the backend to deploy. No Gemini weights changed.

Run python offline_eval.py --prepare --require-quality in backend under the actual reviewer account. The sandbox had no visible reviews and created 12 blank templates in its own local storage. Collect original proposals and independent human judgments outside Git. Both quality checks returned 2 with 0/12 judged. Follow docs/AGENT_EVALUATION.md. Production and hosted CI verification remain open.

## Release checks | 27 December 2026

**Resume here.** Main only. Verify the new frontend-image job, Playwright and the disposable three-row restore on GitHub. Run 51804438781 failed during frontend image verification. The new workflow separates build, URL checks and service readiness. The original cause remains unconfirmed. The local dashboard, API health, both stored PDF hashes, Grafana database and Prometheus target passed twice. Shared production release is pending hosted CI, access configuration and recovery verification.

The local review queue has 12 pending templates. Collect genuine synthetic proposals and independent human judgments following docs/AGENT_EVALUATION.md. Keep these files private. Run python offline_eval.py --require-quality from backend before considering model changes. The gate returned 2 twice with 0/12 judged.

Cloud preparation covers status writing only. In a hosted notebook import build from prepare_report_examples.py and call build() to obtain 50 synthetic training and 15 validation examples. These exercise formatting only. Keep validation separate and compare factual counts and verification language against the deterministic template before considering deployment. No provider selected for tuning, no upload, no weights changed.

## Historical checkpoint | Product verification | 25 December 2026

**Resume here.** Main only. Deployed 17a2e31. Both historical PDFs returned 200 with matching checksums twice. API, database, dashboard, Prometheus and Grafana passed twice. Backend CI passed. Browser dependency installation failed in [frontend CI](https://github.com/Manav1303/CyberSentinel_final/actions/runs/51801564647). Next verify the revised workflow on GitHub. No Docker rebuild needed for this CI-only change. Training still awaits 12 human judgments.

The offline regression suite covers pagination, dashboard API reads, report persistence and hashes, local reference matching after generation, and role-controlled finding history. Reference excerpts stay local. Unsupported PDF glyphs display as Unicode codes. Access accounts require configuration for shared use (see README). Keep V2 and pause prompt experiments.

## Previous evaluation checkpoint

[Independent V6 comparison](cloud/independent_v6.ipynb) on T01 through T16 used five hosted requests. All 48 shared checks passed. [V2](cloud/independent-v3-v2.json) passed 14/16 remediation checks with reference mismatches on T03 and T08. [V6](cloud/independent-v3-v6.json) passed 0/16. The cached responses used title strings instead of the required keys for all 12 named cases. The four unclassified cases returned empty lists but lacked the review keyword. T03 requested evidence without explicitly asking for review. These are rubric results only. Both transcribed reports matched Colab checksums. No human quality score was inferred.

[Independent V5 comparison](cloud/independent_v5.ipynb) finished on 25 December 2026. [V2](cloud/independent-v2-v2.json) and [V5](cloud/independent-v2-v5.json) both passed 64/64 checks on S01 through S16. Five calls shared the first three stages. Both passed all 16 remediation checks including the six insufficient named cases and four unclassified cases. No advantage measured. The transcribed score files matched the sorted JSON checksums from Colab. Do not compare percentages across different case sets as a measure of improvement.

### Independent comparison completed 25 December 2026

[Notebook](cloud/independent_v4.ipynb) used Gemini 3.1 Flash-Lite, rubric v1 and 16 new cases. Five requests shared analysis, validation and risk, each 16/16. The case set was new, with the same project rubric and evaluator. This single run cannot establish general accuracy.

| Report | Total | Remediation | Reference mismatches |
| --- | --- | --- | --- |
| [V2](cloud/independent-v1-v2.json) | 62/64 | 14/16 | R07, R12 |
| [V4](cloud/independent-v1-v4.json) | 58/64 | 10/16 | R04, R05, R08, R10, R13, R15 |

V4 corrected two unclassified cases and regressed on all six insufficient cases with named topics. Only references_match failed. Exact returned keys were not retained. Both score reports were transcribed and verified against Colab SHA-256 digests of sorted JSON. Local dashboard imports matched both totals and all IDs. All 11 read endpoints responded 200, Redis returned PONG and PostgreSQL matched migration head 0006. The production frontend build, typecheck, 11 report tests and 30 focused backend tests passed. Backend tests emitted two dependency deprecation warnings. External deployment remains unverified.

### Earlier paired-v2 comparison

| Report | Analysis | Validation | Risk | Remediation | Total |
| --- | --- | --- | --- | --- | --- |
| [V2](cloud/paired-v2-v2.json) | 8/8 | 8/8 | 8/8 | 7/8 | 31/32 |
| [V4](cloud/paired-v2-v4.json) | 8/8 | 8/8 | 8/8 | 8/8 | 32/32 |

Gemini 3.1 Flash-Lite, rubric v1, cases Q01 through Q08, notebook at 3e2e8e0. Q07 alone changed. V2 failed references_match on that unclassified case. V4 returned the expected empty list. Both passed Q02. No other diagnostic flags failed. Keep V2 as the reference and test V4 on an independent synthetic set before considering promotion. One changed case does not establish general improvement.

Colab initially timed out retrieving the secret before any model call. After access was granted the three shared stages and V2 completed. V4 timed out reading the response. The same hosted session recovered V2 and replayed the three shared outputs, checking exact prompt equality before retrying only the failed V4 request. Both reports were transcribed from cloud output and verified against the original SHA-256 digests using Python json.dumps(report, sort_keys=True). Keep secrets out of Git and use hosted free-tier synthetic evaluation only.

## Previous results | 24 December 2026

Phase 9 scoring finished. Import [the score-only report](cloud/cybersentinel-holdout-24.json) in Agent Evaluation after rebuilding the frontend. The saved report is transcribed from the hosted run. H01-H18 were reconstructed from the earlier summary and H12 exception. H19-H24 ran individually. Do not rerun the resume notebook for a baseline.

Gemini 3.1 Flash-Lite matched 93/96 checks. Analysis, validation and priority each matched 24/24. Remediation matched 21/24. H19 and H24 differed on references. H12's original response is unavailable, so the cause is unresolved. These are synthetic rubric checks, not real-world accuracy or model training.

The baseline runner now labels prompt v3, dataset baseline-v1 and rubric v1. It selects references by title even for uncertain evidence and records only diagnostic flags and scores. The dashboard shows the check total and remediation reasons. The historical holdout has no recorded prompt version.

### Paired run saved 24 December 2026

[Hosted notebook at 8d2a844](https://colab.research.google.com/github/Manav1303/CyberSentinel_final/blob/8d2a844a6b71a28243f8d2ab5e58ec18b163c9ba/cloud/paired_eval.ipynb) used Gemini 3.1 Flash-Lite, paired-v1 and rubric v1. Five requests shared the first three stages. Each shared stage passed 8/8.

| Prompt | Remediation | Total | Failed cases |
| --- | --- | --- | --- |
| V2 | 6/8 | 30/32 | P02 and P07 |
| V3 | 0/8 | 24/32 | P01 through P08 |

V2 missed the expected empty reference lists on both unclassified cases. V3 had unknown document keys and reference mismatches on every case. Step and keyword checks passed throughout. Exact returned keys and the underlying cause are unknown. This summary was verified against both score files in Colab. Local copies were unavailable. The original 93/96 holdout remains separate. Deployed dashboard verification is still pending.

## Historical checkpoints (superseded)

**Latest checkpoint, 24 December 2026.** H20 and H21 passed all four checks each in Colab. H22 stopped on HTTP 503 after two retries. H22-H24 remain unscored. Resume with cloud/resume_holdout.ipynb. Current result 82/84, including 71/72 transcribed from H01-H18. H12 and H19 remain remediation misses. Do not infer the cause of H12. Transient errors retry after 10 and 20 seconds. Quota and authentication errors stop immediately.

Earlier snapshot follows.

24 December 2026 | H19 passed analysis, validation and risk. Remediation failed reference matching only. See cloud/holdout-v1-H19.json. Two Gemini HTTP 503 responses prevented H20 completion. Resume H20-H24 with the updated notebook. Total so far 74/76 including 71/72 transcribed from the original summary.

## Start here | 23 December 2026 | Phase 9 in progress

**Next case is H22.** Start from GitHub main with this handoff, after baseline commit 8be08fd. Use a fresh clone. The original working directory has a separate publication clone and an older Git index. Do not stage that nested folder.

### Resume in Google Colab

1. Open [resume_holdout.ipynb](cloud/resume_holdout.ipynb) in a hosted CPU runtime. The other notebook runs the original 12-case comparison. You do not need Docker, the previous owner's Drive or local Ollama.
2. Verify an unbilled free-tier Google AI Studio project. Add your own key to Colab Secrets as `CYBERSENTINEL_FREE_KEY` and enable access for this notebook only. Never commit or share keys. Only synthetic cases are approved for cloud use.
3. Run the cell and type `FREE` only after checking billing. H22-H24 run individually, four calls each. Stop on quota errors. On timeout, rerun in the same runtime. Completed cases are skipped. A partially finished case restarts. Save the holdout-v1-H*.json checkpoints before disconnecting and restore them to the runtime working directory if needed.
4. Verify 24 unique cases and 96 boolean checks in cybersentinel-holdout-24.json. Record the four totals, unexpected decisions and any transport failures separately. Keep prompts and labels fixed. The existing dashboard accepts the 12-case format only.

### Evidence at handoff

- Baseline 28/48, revised 46/48 on the same 12 synthetic cases. Prompt refinement only. No weight training.
- Unseen cases H01-H18 returned 71/72. Analysis, validation and risk each passed 18/18. Remediation passed 17/18. H12, a stored synthetic alias requiring masking, was the only mismatch. Its original response is unavailable. Investigate separately without replacing the original score.
- Originally H19-H24 were unscored after repeated 90-second timeouts. No failures or successes have been imputed for these cases. The resume notebook reconstructs the first 18 flags from the observed summary and H12 exception. Original raw outputs are unavailable. The changed batch size limits comparisons.
- Resume logic passed a simulated timeout after one completed case. No live results for H19-H24 yet. Previous project verification recorded 57 backend tests and frontend build passing. A later combined rerun was blocked by automatic review over unexpected telemetry. Resolve that before rerunning.
- Next steps: import partial and complete holdout reports, verify rebuild and monitoring, then complete access-control and recovery checks. See [progress and roadmap](docs/CyberSentinel_Progress_and_Roadmap.pdf) for phases 9-14. Older notes below are historical.

## Historical notes
### Phase 7 audit and Phase 8
### Phase 7 audit fixes
- Added **Scan Jobs** status/history table to `frontend/src/App.tsx`.
- Added **Acknowledge** action for `sent` disclosures in the disclosure approval inbox.
- Added `target="_blank" rel="noopener noreferrer"` to PDF download links.

### Phase 8 implementation
- Added hardened non-root `backend/Dockerfile` and multi-stage `frontend/Dockerfile` + `frontend/nginx.conf` (security headers).
- Added GitHub Actions CI workflow (`.github/workflows/ci.yml`) running `pip check`, `ruff check .`, `pytest -v`, `npm run typecheck`, and `npm run build`.
- Added Prometheus `/metrics` endpoint (`backend/app/api/v1/metrics.py`) and scrape config (`monitoring/prometheus.yml`).
- Added operational runbook (`docs/RUNBOOK_OPERATIONS.md`) and MVP release checklist (`docs/RELEASE_CHECKLIST.md`).
- Added security regression tests (`backend/tests/test_security_phase8.py`).

## Verification results
- `pip check`: No broken requirements found.
- `ruff check .`: passed (0 errors).
- `pytest -v`: **32 passed**.
- Frontend `npm run typecheck` & `npm run build`: passed (0 errors).

## 2026-12-23 Phase 8 deployment check

The frontend Docker build now accepts VITE_API_BASE_URL from Compose. Rebuild after changes. CI checks the packaged JavaScript for a custom URL. Docker Desktop's Linux engine was unavailable, so image execution and full service integration remain unverified. Public release remains pending access-control review (OQ-01) and release checks.
- Backend (activated project venv equivalents): `python -m pip check`, `ruff check .`, `python -m pytest -q --tb=short` passed (39 tests, two dependency warnings).
- Frontend: `npm.cmd run typecheck` and `npm.cmd run build` passed. With VITE_API_BASE_URL=https://api.ci.invalid, `npm.cmd run build -- --outDir $out` in a temporary directory embedded that URL in assets/*.js.
- Root: `docker compose config -q` passed. Compose JSON contained the override. Workflow YAML parsed. Run the new frontend CI step on a Docker host to verify the image.

### Live verification after user started Compose (2026-12-23)
Open http://localhost:8000/api/v1/health and confirm status ok and database connected. Open http://localhost:5173/ and wait for Refresh to replace Syncing. Both passed in the browser. The dashboard showed API & DB Online and 34 catalog entries. This supersedes the earlier connectivity limitation. Docker engine access from the workspace remained denied. Redis, custom image URL override and scan execution were not verified live.

### Phase 8 inventory review, 2026-12-23

All 127 previously tracked paths were present. Added two Grafana provisioning files, linked the existing dashboard, configured non-root Nginx on internal port 8080, and corrected the dashboard smoke test. The original Dockerfile already supported VITE_API_BASE_URL. Removed the redundant declaration introduced during review.

- Backend in backend/ using the project virtual environment: `ruff check .` passed, `python -m pytest -q --tb=short` passed 40 tests, `python -m pytest -q tests/test_security_phase8.py --disable-warnings` passed 3 tests. Two dependency warnings remain.
- Frontend in frontend/: `npm.cmd run typecheck` and `npm.cmd run build` passed. Registry DNS failed during Playwright installation. Verified the equivalent navigation in the browser against the running build and compared all six live metrics with dashboard queries.
- Root: `docker compose --profile monitoring config -q` and `docker compose --env-file .env.example --profile monitoring config -q` passed. Confirmed read-only mount sources and parsed workflow and monitoring YAML.
- Pending: CI browser run, rebuilt image and Grafana startup verification per docs/RUNBOOK_OPERATIONS.md. Workspace Docker access denied. Existing containers were not changed.

### 2026-12-23 Offline AI evaluation
Added synthetic retrieval and four-stage response replay, stricter evidence handling and local review instructions in docs/AGENT_EVALUATION.md. Private reviews stay under LOCALAPPDATA outside OneDrive. No new environment variables or migrations. No live retrieval, model calls, fine-tuning or deployment. In backend with the project venv, `ruff check .` passed, `python -m pytest -q --tb=short --disable-warnings` passed 47 tests with two warnings, and `python offline_eval.py` passed 6 retrieval cases with zero approved replays. Real model quality remains unmeasured.

### 2026-12-23 Local review and scoring
Added optional loopback Ollama capture, manual templates and stage pass counts. Backend venv commands: `ruff check . --fix` passed, `python -m pytest -q --tb=short --disable-warnings` passed 49 tests with two warnings, `python offline_eval.py --prepare` produced six sandbox templates and zero approved scores. Mock transport exercised 24 stage calls. No local chat model or reviewed recordings were available. Use docs/AGENT_EVALUATION.md in the host session. No weights changed.
