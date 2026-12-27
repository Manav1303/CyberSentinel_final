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


def unseen_counts():
    """Independent interpolation-free stress cases used in Colab."""
    for total in range(11, 101):
        for resolved in range(total + 1):
            yield total, resolved, total - resolved
    for resolved in (0, 1, 500000, 999999, 1000000):
        yield 1000000, resolved, 1000000 - resolved


if __name__ == "__main__":
    for name, examples in build().items():
        payload = json.dumps(examples, sort_keys=True).encode()
        print(name, len(examples), hashlib.sha256(payload).hexdigest())
