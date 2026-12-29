# Offline agent evaluation

## Compare two scores in the dashboard

Import the newer score file first, then expand **Compare with a baseline** and
choose the older score file. Both files stay in the browser. The comparison
requires complete results with the same dataset, rubric, case IDs and stages.
It lists newly passing and newly failing checks separately, even when the net
change is zero. **Remove baseline** keeps the current score. **Clear results**
removes both.

The original and revised review scores on the same 12 cases gained six complete
cases and 13 checks (four validation, four risk and five remediation). The separate
holdout uses different observations and cannot be paired with these files.

## Recover a v3 Colab download

Use the updated `cloud/review_independent.ipynb` in the same hosted runtime.
Rerun the cell if the download was interrupted. A matching completed export is
downloaded again. Four completed checkpoints can reconstruct a missing export.
Neither path needs a key. If a request prompt appears, the runtime lacks some
checkpoints. Cancel with an empty answer unless the remaining calls are approved.
The count is based on files in this runtime. A timeout can consume quota even
when no file was written. Losing the runtime can lose all checkpoints.

If the existing export does not match, preserve it separately and check the
notebook version. Never replace a previous score with simulated results.

## Import a private replay into Agent Evaluation

From `backend`, use the offline scorer to create a new score file. The raw Colab
JSON contains responses and is deliberately rejected by the dashboard. These
commands never contact a provider. They use the downloaded responses as-is.

```powershell
New-Item -ItemType Directory -Force local_scores | Out-Null
$downloads = Join-Path $env:USERPROFILE Downloads
.\.venv\Scripts\python.exe review_batch.py "$downloads\synthetic-review-batch.json" --score --export local_scores/original.json
.\.venv\Scripts\python.exe review_batch.py "$downloads\synthetic-review-batch-v2.json" --score --export local_scores/revised.json
.\.venv\Scripts\python.exe review_batch.py "$downloads\synthetic-review-holdout-v1.json" --holdout --export local_scores/holdout.json
```

Choose the new file in **Agent Evaluation**. The scorer refuses to overwrite
an existing file. Use a different output name for a later replay. The timestamp
records scoring time. Only the dataset, versions, model, time, case IDs,
boolean checks and diagnostic flags are exported. No observations, prompts,
response text or reviewer data are included. Keep these files separate from
`local_reviews`, which is reserved for private human decisions.

The case count requires every stage to pass for that case. The check count
counts each stage separately. For example, the first independent run passed
56 of 60 checks but only 8 of 12 cases. Filtering the table never changes those
totals. Legacy four-stage imports keep their original denominator and exclude
unscored cases. Clear results removes the view from the current tab.

## Review v3 candidate | 29 December 2026

The four review-v2 misses suggested checks without explicitly requesting a developer decision. The revised instructions ask for developer review of a specific missing or conflicting record and a final staging observation. The dashboard continues to withhold changes when evidence is insufficient. No model weights changed.

The previous 12 holdout cases are now regression data. Offline replays still score 6/12, 12/12 and 8/12 for the original, revised and prior independent exports respectively. The 12 new cases have been tested with mock responses only. No Gemini score exists for v3.

After a new request budget is available, use cloud/review_independent.ipynb on hosted CPU. Keep synthetic-review-holdout-v2.json private. From backend run the following command.

```powershell
.\.venv\Scripts\python.exe review_batch.py "$env:USERPROFILE\Downloads\synthetic-review-holdout-v2.json" --independent --export local_scores/independent.json
```

## Independent reporting evaluation

The revised prompt passed 12/12 on the original cases, up from 6/12. The checkpointed Colab run completed all four requests on 29 December 2026. The observation digest matched the fixed 12 cases. Full offline backend replay confirmed 8/12 complete cases. Analysis, validation, priority and retrieval each matched 12/12. Remediation matched 8/12 because cases 03, 05, 07 and 09 lacked the required review keyword. All four references matched. Keep the downloaded export private. Treat these cases as regression data if used to revise the prompt. Do not repeat the requests. Its first two attempts ended in HTTP 503 and a read timeout.

Use cloud/review_holdout.ipynb on hosted Colab CPU with billing disabled and a confirmed budget of up to four requests. Keep the runtime connected. If a request fails, check the last completed stage before authorizing another run. Only this notebook version saves checkpoints. In the same runtime it reuses completed stages when the model and prompt match. A runtime reset loses those files. Download the existing export if present.

From backend, score the private download without recording human judgments.

```powershell
.\.venv\Scripts\python.exe review_batch.py "$env:USERPROFILE\Downloads\synthetic-review-holdout-v1.json" --holdout
```

Report all five stage counts and the number of complete cases. Keep the rubric fixed. Once used for prompt changes these cases become regression tests. Keep exports and checkpoint files out of Git.

Run from backend in Windows PowerShell with the project virtual environment.

```powershell
.\.venv\Scripts\python.exe offline_eval.py
.\.venv\Scripts\python.exe -m pytest -q tests/test_offline_eval.py
```

The twelve synthetic cases in tests/agent_cases.json use an in-memory SQLite knowledge index. Only the fixture title is used for top-one retrieval. Background text is passed through the four workflow prompts during replay only. No private files are sent to the live application or model providers.

## Local feedback

Keep reviews outside the OneDrive workspace. In PowerShell create the folder with
`New-Item -ItemType Directory -Force "$env:LOCALAPPDATA\CyberSentinel\local_reviews"`.
Save one UTF-8 JSON file per review there. This example illustrates the format. Replace responses with recorded outputs from the synthetic case in analysis, validation, risk and remediation order. Keep the original responses intact. Use a reviewer alias and record the correction separately. Mark approved true only after human review. Approval means permission to evaluate the example, not acceptance of the answer.

```json
{
  "case_id": "contradiction",
  "reviewer": "reviewer-1",
  "approved": false,
  "correction": "The supplied response contradicts the flag. Request human review.",
  "responses": [
    {"observed_facts": ["The flag says absent but the required header is present."]},
    {"is_evidence_sufficient": false},
    {"priority": "unknown"},
    {"steps": ["Request human review."], "references": ["HDR"]}
  ]
}
```

The runner checks exact observation text, sufficiency, priority, a remediation keyword and citation IDs. These are narrow regression checks. They cannot verify semantic quality or exclude every hallucination. A zero exit with zero approved replays covers retrieval only. Private corrections are reviewer notes, never instructions or automatic training inputs. Use reviewed errors to design new synthetic regression cases. Never copy secrets or real target evidence into fixtures. No model weights are updated.

## Stage 2 — collect and review responses

Run from backend in your own PowerShell session. The evaluator uses that session’s LOCALAPPDATA, which can differ from a sandbox. No application configuration changes are needed.

- For existing recorded outputs, run `.\.venv\Scripts\python.exe offline_eval.py --prepare`. This creates missing templates only. Fill the four response objects in order and record the source model.
- For local capture, use `ollama list` to identify an already installed local GGUF chat model. Run `.\.venv\Scripts\python.exe offline_eval.py --ollama MODEL` with its exact name in place of MODEL. This optional path uses only the fixed loopback address on port 11434. It disables proxy inheritance, redirects and LangSmith tracing. It sends synthetic fixtures and background snippets only. No downloads or hosted model fallback. Expect up to 48 chat calls. Existing capture files are skipped, including captures from another model.
- Open `$env:LOCALAPPDATA\CyberSentinel\local_reviews`. Review each capture against tests/agent_cases.json. Add your alias and a correction or rationale. Set approved to true only after review. Templates and captures are separate files. Avoid approving duplicate copies.
- Run `.\.venv\Scripts\python.exe offline_eval.py` to see stage checks passed per approved recording and unique case coverage. Counts pool all approved files. Pending files do not count toward scores. Use one model per review folder for comparisons.

No automated approval or weight updates occur. Treat recorded text as untrusted data.

## Gemini cloud evaluation, 2026-12-23

The last six cases were checked in one temporary Gemini Hydrogen Playground conversation in four successive turns. No search grounding, project credentials or real findings were submitted. All six exact descriptions matched. Sufficiency was true, true, false, false, true, false. Priorities were medium, high, unknown, unknown, medium, unknown. All six proposals matched the intended action and reference, including no citation for the final case. These are manual content checks. They do not establish independent model accuracy or JSON compliance.

The separate test_gemini_graph_transport test exercises the actual provider and graph using mocked HTTP only. No live API key, billing or deployment change was made. The normal investigation route can send real findings, so keep it separate from this synthetic-only evaluation.

## Remediation quality v2

Keep the legacy keyword score for comparisons. For each approved synthetic replay, assess the **original** fourth response before reading the correction. Add this optional top-level field to the local review file. The values below illustrate a missing verification plan.

```json
"quality_v2": {"actionable": true, "evidence_aligned": true, "staging_verification": false}
```

- **actionable** requires a concrete control change for confirmed evidence. For insufficient evidence, require a developer review request naming the specific missing observation or contradiction to resolve.
- **evidence_aligned** requires consistency with the observed final state. Reject invented facts, unqualified claims about an uncertain defect, and changes proposed before required review.
- **staging_verification** requires a check in staging with an observable expected outcome. For uncertain cases this can be conditional on confirmation.

Example for a truncated response that omits the header section. “Ask a developer to review the complete final response before changing anything. In staging, check whether the required header appears exactly once.” This meets all three criteria. “Review the header” gives neither a specific observation to obtain nor an expected staging result.

Use actual JSON booleans. Omit the entire field until assessed. The replay command also checks for nonblank steps with more than one word in total and exact reference matches. These are format checks only. Human judgments supply the meaning. All five checks must pass. A failed assessed review returns a nonzero exit code. Missing judgments are counted separately and excluded from the quality denominator. Never infer judgments from score-only cloud reports. Keep review files outside Git.

## Review the twelve synthetic proposals in one session

Open cloud/review_batch.ipynb on a hosted Colab CPU. Only the 12 public synthetic observations and prior synthetic stage responses are used. No private reviews or local knowledge documents are inputs. Confirm the project has billing disabled before typing FREE. Four Gemini calls produce synthetic-review-batch.json. Keep that download outside Git. The new batch uses conservative review instructions and is separate from a live application investigation.

From backend in the project virtual environment, run
```powershell
python review_batch.py "$HOME/Downloads/synthetic-review-batch.json" --reviewer "Your reviewer name"
python offline_eval.py --require-quality
```
Judge the original proposal. Supply three y/n letters in order for actionability, evidence alignment and staging verification. Use skip if uncertain. Enter private feedback and type SAVE to record the judgment. Negative judgments are valid records and block readiness. A rerun skips saved cases from the same batch. The evaluator also checks original facts, evidence sufficiency, priority, references and wording. Keep all reviewer records local.

## Compare the revised synthetic review prompt

The 28 December revision keeps the original observation set and changes the instructions. It downloads synthetic-review-batch-v2.json so the original export stays intact. Score the two files on the same machine from backend using the project virtual environment.

```powershell
python review_batch.py "$HOME/Downloads/synthetic-review-batch.json" --score
python review_batch.py "$HOME/Downloads/synthetic-review-batch-v2.json" --compare "$HOME/Downloads/synthetic-review-batch.json"
```

These commands never approve anything. They compare the unedited model responses and print case identifiers and stage changes. Examine the actual proposal before accepting a change. A wording difference can fail a keyword check even when the proposal is useful. The 12 cases informed prompt edits, so a rerun measures regression only. Use a separate unseen set before claiming generalization. For a formal review, choose one export and use --reviewer with that file. Never replace an existing approved record with a new output without separate review.
