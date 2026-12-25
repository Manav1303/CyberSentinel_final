# CyberSentinel component plan | 25 December 2026

Build one small change at a time on main. Test each change before moving on. Repeat the integrated workflow twice before release. Use synthetic records in isolation. Keep existing user data and private review notes out of fixtures.

| Order | Component | Completion check |
|---|---|---|
| 1 | Connect targets, findings and reports | Show the target on both tables. PDF includes target ID, status and evidence ID or an explicit missing link. A new version preserves the previous download. |
| 2 | Single-target view | Select one target and see only its findings and reports. Verify with two synthetic targets and an empty result. |
| 3 | Review and closure | Show status history, actor, reason and time on the selected finding. Verify after reload and reject outdated edits. |
| 4 | AI recommendation review | Present the proposed fix alongside evidence, confidence and separately labelled background. Check missing evidence with a mock provider. |
| 5 | Model readiness | Collect approved quality judgments for all 12 synthetic cases. Keep the independent evaluation set separate. Choose a cloud training method before any paid run or upload. |
| 6 | Release | Repeat the browser workflow and inspect PDFs, verify backup restore, monitoring and CI, then confirm GitHub main matches the tested commit. |

## Checkpoint

Step 1 implemented and tested locally. Deployment and visual checks remain open. Next build step 2. No model weights updated.

Backend from backend/ — Python -m pytest tests/test_automation.py -q --tb=short (10 passed, two dependency warnings). Ruff passed on app/services/report_service.py and tests/test_automation.py.
Frontend from frontend/ — node --test connection.test.mjs report.test.mjs (16 passed), tsc --noEmit and vite build --outDir node_modules/.cs-review-check passed.
