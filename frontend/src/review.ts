export function reviewChecks(evidence: string | null | undefined, refs: number, steps: number) {
  const checks = [];
  if (!evidence?.trim()) checks.push("Link the original evidence.");
  if (!refs) checks.push("Confirm an applicable reference.");
  if (!steps) checks.push("Request a concrete remediation plan.");
  checks.push("Record the expected outcome and the observed staging result before closure.");
  return checks;
}
