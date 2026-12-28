# CyberSentinel component plan | 25 December 2026

27 December plan on main. Isolate the image check and test nonempty restore in ci.yml. Exercise mock recommendation through PDF export in test_agents.py. Check the offline review queue, document cloud preparation and record release blockers in HANDOVER.md and CURRENT_STATUS.md.

Build one small change at a time on main. Test each change before moving on. Repeat the integrated workflow twice before release. Use synthetic records in isolation. Keep existing user data and private review notes out of fixtures.

| Order | Component | Completion check |
|---|---|---|
| 1 | Connect targets, findings and reports | Show the target on both tables. PDF includes target ID, status and evidence ID or an explicit missing link. A new version preserves the previous download. |
| 2 | Single-target view | Select one target and see only its findings and reports. Verify with two synthetic targets and an empty result. |
| 3 | Review and closure | Show status history, actor, reason and time on the selected finding. Verify after reload and reject outdated edits. |
| 4 | AI recommendation review | Present the proposed fix alongside evidence, confidence and separately labelled background. Check missing evidence with a mock provider. |
| 5 | Model readiness | Collect approved quality judgments for all 12 synthetic cases. Keep the independent evaluation set separate. Choose a cloud training method before any paid run or upload. |
| 6 | Release | Repeat the browser workflow and inspect PDFs, verify backup restore, monitoring and CI, then confirm GitHub main matches the tested commit. |

## Checkpoint | 25 December 2026

Steps 1 to 4 implemented. Target selection persists between reports and findings. Open history refreshes on status changes. The latest completed proposal accompanies its recorded observation and separate references.

Step 5. Run python offline_eval.py --require-quality in backend. Exit 2 with 0/12 distinct approved quality judgments. Duplicate reviews cannot replace missing cases. Keep independent evaluation data separate. No training, uploads or model changes.

Step 6. API healthy at migration 0006. Prometheus recovered after deploying 26d3f49. Local code permits internal backend GET /metrics in opt-in Docker development. Dashboard filtering and 11 API reads passed twice. GitHub main matched 26d3f49. Hosted dashboard CI failed, detailed logs inaccessible. The subsequent storage change uses /app/.reports and a read-only legacy mount. Both local originals passed two checksum checks. Two runs of python -m pytest tests/test_automation.py -k "pdf or synthetic_report" passed five tests each. After deploying 17a2e31, both downloads returned HTTP 200 twice and all hashes matched. CI failed at browser dependency installation. Playwright is now locked and the workflow prefers runner Chrome. Both browser configurations passed test discovery with --list --repeat-each=2. Actual hosted browser runs and the CI restore are still pending.

## Checks passed twice

Run the backend checks with python -m pytest from backend. The combined run was blocked by automatic review over unrelated telemetry. These focused groups passed independently.

- tests/test_automation.py -k "pdf or synthetic_report" (4). Both eight-page renders included the final record and limitations. Renderer warned about missing fonts.
- tests/test_automation.py -k "roles or synthetic_report" (2). Reopening, history, stale edits and version preservation.
- tests/test_agents.py -k "local_review or langgraph_workflow" (2, mock provider).
- tests/test_offline_eval.py (16, scoring only).
- tests/test_automation.py tests/test_security_phase8.py -k "compose_monitoring or grafana or metrics_endpoint" (3, external connections disabled).
- Frontend node --test targetView.test.mjs connection.test.mjs report.test.mjs (18), tsc --noEmit and node node_modules/vite/bin/vite.js build --outDir node_modules/.cs-release-check.
- Schema-only PostgreSQL restores matched 17 tables and 166 columns. Both disposable databases removed. The PostgreSQL 18 client emitted a transaction_timeout setting unsupported by the server. Only this setting was omitted from the rehearsal SQL. Full data recovery is unverified.

## 27 December repeat checks

- Backend from backend with external connections disabled, pytest -q tests/test_agents.py tests/test_automation.py tests/test_offline_eval.py --tb=short --disable-warnings passed 36 tests twice with two warnings. Includes mock recommendations through manual closure and immutable PDF downloads.
- Frontend from frontend, node --experimental-strip-types --test report.test.mjs connection.test.mjs targetView.test.mjs passed 18 twice. VITE_API_BASE_URL=https://api.ci.invalid with node node_modules/vite/bin/vite.js build --outDir node_modules/.ci-url-check built twice and the URL was present.
- From root, python -m unittest discover -s cloud -p test_report_examples.py passed two tests twice. python cloud/prepare_report_examples.py produced the same two digests twice.
- Backend python offline_eval.py --prepare --require-quality returned 2 twice. All 12 retrieval checks passed. No human judgments were available.
- YAML parsed twice locally. Hosted Docker, browser and restore jobs still need a green run.

Plan for reporting integration. Check offline reviews, refine agent_service guidance, extend cloud examples, validate both checkpoints, integrate the exported sentence in report_service and repeat the tests in test_agents and test_report_examples.

Both runs passed with external connections disabled. From backend, pytest -q tests/test_agents.py tests/test_automation.py tests/test_offline_eval.py --tb=short --disable-warnings passed 37 tests with two warnings per run. From root, python -m unittest discover -s cloud -p test_report_examples.py passed 3 twice. Ruff passed twice on the changed Python files. The mock provider verifies review guidance and PDF versioning. No live customer data was used.

27 December implementation order. Check baseline CI and service health, strengthen container checks in ci.yml, clarify proposal review in App.tsx, add evidence coverage to report_service.py, improve mobile feedback, validate access accounts in config.py, prepare staging in render.yaml and repeat the integrated checks. Keep deployment private until account configuration and persistence are verified.

## Phase checks | 27 December 2026

11. Baseline GitHub run 52076080546 passed backend, frontend and image jobs. Local dashboard 200 and health ok. Updated CI checks both runtime users.
12. In frontend, node --experimental-strip-types --test review.test.mjs passed 2. In backend, python offline_eval.py --require-quality returned 2 with 0/12 judgments.
13. In backend, pytest -q tests/test_agents.py tests/test_automation.py tests/test_offline_eval.py --tb=short --disable-warnings passed 38 with external connections disabled. Coverage includes missing and linked evidence and stable reference order.
14. In frontend, tsc --noEmit, node --experimental-strip-types --test review.test.mjs targetView.test.mjs connection.test.mjs report.test.mjs (20), and node node_modules/vite/bin/vite.js build --outDir node_modules/.cs-release-check passed. Playwright --list found desktop and mobile tests. Browser execution awaits CI.
15. In backend, pytest -q tests/test_release_config.py tests/test_automation.py -k "account or roles or local_docker" passed 7. All six dashboard expressions returned a Prometheus series. Grafana database health ok. Baseline restore tested synthetic rows only.
16. Render YAML parsed and staging settings checked. No public deployment. Integrated backend run added tests/test_release_config.py to the phase 13 command and passed 45 with two warnings. Ruff passed on changed service/configuration code.
From root, python monitoring/check_dashboard.py ran 20 sequential GETs per endpoint on the existing development stack. Median/p95 milliseconds were dashboard 5.32/27.97, health 10.64/31.28, targets 12.75/28.05, findings 12.16/32.96, reports 13.80/34.02. Both PDF hashes matched. This is a local warm-service sample, with no concurrency or browser render measurement.

Release follow-up. Verify hosted jobs, supply a synthetic review notebook and local batch reviewer, clarify remediation prompts, verify dashboard queries and restore, tighten shared configuration and prepare opt-in storage and acceptance checks. Affected areas are cloud, backend, monitoring and release docs.

Follow-up checks from backend with outbound network disabled. pytest -q tests/test_agents.py tests/test_automation.py tests/test_offline_eval.py tests/test_release_config.py --tb=short --disable-warnings passed 48 tests with two warnings. From root, ruff check backend monitoring passed. python monitoring/check_monitoring.py verified the Grafana database and all six Prometheus queries. python monitoring/check_dashboard.py verified 100 reads and two PDF checksums on the previous development build. The notebook compiled and its observations matched the 12 fixtures. The optional blueprint passed local YAML and path checks only.

Google login. Add opt-in Google subject bindings to access configuration, validate Google ID tokens in the backend, expose only the public client ID and add a dashboard button. Test access roles and default local mode before rollout.

Google checks. Backend pip check and ruff check passed. With external access, subprocesses and pytest plugin autoload disabled, pytest -q tests/test_automation.py::test_google_login_scope tests/test_release_config.py --tb=short --disable-warnings passed nine tests with two warnings. Google verification was mocked. Frontend tsc --noEmit, node --experimental-strip-types --test review.test.mjs targetView.test.mjs connection.test.mjs report.test.mjs (20) and node node_modules/vite/bin/vite.js build --outDir node_modules/.cs-release-check passed. Real login remains pending.

Account phase. Add protected session identity to access.py and main.py, render role-aware controls in App.tsx and a local binding preview in GoogleLogin.tsx, and verify role separation with API and browser tests. No automatic enrollment.

Role checks on 27 December. In backend with plugins, DNS, external network and subprocesses disabled, pytest -q tests/test_automation.py tests/test_release_config.py --tb=short --disable-warnings passed 22 tests with two warnings. Frontend tsc --noEmit and node --experimental-strip-types --test review.test.mjs targetView.test.mjs connection.test.mjs report.test.mjs passed 20 tests and the Vite production build succeeded. Browser specs await CI. From root, ruff check monitoring backend passed, python -m unittest discover -s monitoring -p test_monitoring.py passed 2 tests, python monitoring/check_monitoring.py returned six series and python monitoring/check_dashboard.py verified 100 reads and two checksums on the prior running build.

28 December quality pass. Compare the original and revised synthetic batches with the unchanged rubric in backend/review_batch.py. Keep human feedback private. Update cloud/review_batch.ipynb, workflow validation instructions and the dashboard proposal display. Test replay, document rendering, UI and read-only service timings.

28 December results. From backend in a network-isolated test environment, pytest -q tests/test_automation.py tests/test_agents.py tests/test_offline_eval.py tests/test_release_config.py --disable-warnings --tb=short passed 51 tests with two warnings. Ruff passed. From frontend, tsc --noEmit, node --experimental-strip-types --test review.test.mjs targetView.test.mjs connection.test.mjs report.test.mjs (21), and node node_modules/vite/bin/vite.js build --outDir node_modules/.cs-release-check passed. From root, python -m unittest discover -s cloud -p test_report_examples.py passed 3. python monitoring/check_dashboard.py ran 100 GETs on the existing local build with p95 of 24.23 to 36.51 ms by endpoint and both PDF checksums matched. python monitoring/check_monitoring.py verified six expressions and Grafana database health. These figures exclude the new build and concurrent load.

## Release preparation, 28 December

Evaluate the synthetic batch first. Then check both Render blueprints and add configuration regression tests. Rehearse database, report and evidence restoration in disposable storage. Finally run the integrated tests, local timing sample and monitoring checks. Leave local access unchanged and human reviews deferred.

Verification on 28 December. Prior commit 4321c9d passed GitHub run 52295018840, including PostgreSQL restore and two dashboard runs. Offline pytest -q tests/test_automation.py tests/test_agents.py tests/test_offline_eval.py tests/test_release_config.py passed 52 with two warnings. The new SQLite rehearsal restored a synthetic evidence record, related finding and PDF into separate locations, detected changed bytes and a missing PDF, and preserved the originals. python -m unittest discover -s cloud passed 4, and discovery under monitoring passed 2. Frontend tsc --noEmit, node --experimental-strip-types --test review.test.mjs targetView.test.mjs connection.test.mjs report.test.mjs (21), and Vite build passed. python monitoring/check_dashboard.py passed 100 GETs with endpoint p95 between 15.08 and 37.67 ms and both PDF checksums matched. A separate 40-request sample across health, targets, reports and findings with four workers had p95 175.55 ms. python monitoring/check_monitoring.py verified six expressions and Grafana database health. Timings cover local development only.
