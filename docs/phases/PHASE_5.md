# Phase 5 — RAG, Correlation & Remediation Intelligence

**Objective:** ground analysis and fixes in trusted security knowledge.

Tasks:
1. Ingest selected OWASP Top 10, WSTG, ASVS, CWE, CVE/NVD and official framework docs.
2. Preserve source, version, retrieval date and licensing/terms metadata.
3. Chunk, embed and index in Qdrant; evaluate pgvector as an alternative.
4. Retrieve relevant material for finding analysis and remediation.
5. Map supported findings to CWE/CVE/OWASP references.
6. Build relationships among target, technology, framework, dependency, finding, weakness and remediation.
7. Correlate duplicates and shared root causes.
8. Implement explainable contextual risk scoring.
9. Generate framework-aware proposed fixes and patch suggestions.
10. Run static checks/tests in staging and require developer approval.
11. Measure retrieval quality, mapping accuracy, false positives and fix correctness.

Deliverable: evidence-backed correlated findings and specific remediation guidance.

Exit: every recommendation has evidence and references; unknown mappings remain explicitly unknown.
