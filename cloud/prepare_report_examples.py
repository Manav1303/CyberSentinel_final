"""Build synthetic status-writing examples in memory. No files, network or model access."""

import hashlib
import json


def build():
    splits = {"train": [], "validation": []}
    for total in range(1, 11):
        split = "validation" if total in (4, 9) else "train"
        for resolved in range(total + 1):
            remaining = total - resolved
            facts = {"total": total, "resolved": resolved, "open": remaining}
            summary = (
                f"Of {total} records, {resolved} are marked resolved and {remaining} remain open. "
                "Independent verification is pending."
            )
            splits[split].append({"input": facts, "output": summary})
    return splits


if __name__ == "__main__":
    for name, examples in build().items():
        payload = json.dumps(examples, sort_keys=True).encode()
        print(name, len(examples), hashlib.sha256(payload).hexdigest())
