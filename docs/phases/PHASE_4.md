# Phase 4 — Agentic AI Architecture

**Objective:** introduce bounded AI investigation workflows.

Agents/workflows:
- Finding Analysis Agent: explain scanner evidence.
- Validation Agent: assess evidence completeness and confidence.
- Risk Assessment Agent: contextual priority.
- Remediation Agent: grounded fix proposals.
- Report preparation workflow: structured report content.

Tasks:
1. Define typed LangGraph state and agent input/output contracts.
2. Add provider abstraction for OpenAI API and Ollama/local model.
3. Add model configuration, timeout, retry, token/cost limits and traces.
4. Expose only least-privilege tools to agents.
5. Treat scanner output and target content as untrusted.
6. Store agent runs and provenance.
7. Evaluate against lab fixtures and false-positive cases.

Deliverable: traceable multi-step AI analysis for lab findings.

Exit: agents cannot authorize scans, expand scope, fabricate evidence or send external messages.
