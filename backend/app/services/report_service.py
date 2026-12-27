import hashlib
import os
from collections import Counter
from pathlib import Path

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.entities import Finding, Report, Target

REPORTS_DIR = Path(os.getenv("REPORTS_DIR") or Path(__file__).resolve().parents[3] / ".reports")
LEGACY_REPORTS_DIR = os.getenv("LEGACY_REPORTS_DIR")


def _wrap(text: str, width: int = 85) -> list[tuple[str, bytes]]:
    # Courier at 10 points uses six points per character. Keep the original
    # Unicode alongside printable fallbacks for readers supporting ActualText.
    rows = []
    for line in text.expandtabs(4).splitlines() or [""]:
        start = 0
        visible = bytearray()
        for i, char in enumerate(line):
            try:
                data = char.encode("cp1252") if char.isprintable() else b""
            except UnicodeEncodeError:
                data = b""
            data = data or f"[U+{ord(char):04X}]".encode()
            if len(visible) + len(data) > width:
                rows.append((line[start:i], bytes(visible)))
                start = i
                visible.clear()
            visible.extend(data)
        rows.append((line[start:], bytes(visible)))
    return rows


def _draw(row: tuple[str, bytes], y: int, size: int = 10) -> str:
    original, visible = row
    command = f"BT /F1 {size} Tf 50 {y} Td <{visible.hex().upper()}> Tj ET"
    if original != visible.decode("cp1252"):
        actual = original.encode("utf-16-be").hex()
        return f"/Span << /ActualText <FEFF{actual}> >> BDC\n{command}\nEMC"
    return command


def build_simple_pdf(title: str, lines: list[str]) -> bytes:
    """Keep each record together unless it exceeds a full page."""
    pages: list[list[tuple[str, bytes]]] = [[]]
    heading, *overflow = _wrap(title, 65)
    for rows in [overflow, *map(_wrap, lines)]:
        if len(pages[-1]) + len(rows) > 49 and pages[-1]:
            pages.append([])
        for row in rows:
            if len(pages[-1]) == 49:
                pages.append([])
            pages[-1].append(row)

    kids = " ".join(f"{4 + i * 2} 0 R" for i in range(len(pages)))
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        f"<< /Type /Pages /Kids [{kids}] /Count {len(pages)} >>".encode(),
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Courier /Encoding /WinAnsiEncoding >>",
    ]
    for number, page in enumerate(pages, 1):
        commands = [_draw(heading, 748, 13)]
        commands.extend(_draw(row, 716 - i * 13) for i, row in enumerate(page))
        commands.append(_draw(_wrap(f"Page {number} of {len(pages)}")[0], 42))
        stream = "\n".join(commands).encode("ascii")
        objects.append((
            "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
            "/Resources << /Font << /F1 3 0 R >> >> "
            f"/Contents {len(objects) + 2} 0 R >>"
        ).encode())
        objects.append(f"<< /Length {len(stream)} >>\nstream\n".encode() + stream + b"\nendstream")

    buffer = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for number, obj in enumerate(objects, 1):
        offsets.append(len(buffer))
        buffer.extend(f"{number} 0 obj\n".encode() + obj + b"\nendobj\n")

    xref_pos = len(buffer)
    buffer.extend(f"xref\n0 {len(objects) + 1}\n".encode("ascii"))
    buffer.extend(b"0000000000 65535 f \n")
    for offset in offsets[1:]:
        buffer.extend(f"{offset:010d} 00000 n \n".encode("ascii"))

    buffer.extend(
        (
            f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\n"
            f"startxref\n{xref_pos}\n%%EOF\n"
        ).encode("ascii")
    )
    return bytes(buffer)


# Frozen first sentence from both Colab position decoders. Verification state
# is untracked, so omit the synthetic second sentence and retain PDF limitations.
_STATUS_WORDS = "Of copy0 records, copy1 are marked resolved and copy2 remain open."


def status_summary(findings: list[Finding]) -> str:
    counts = Counter(f.status.value for f in findings)
    if not counts:
        return ""
    if len(findings) == 1 or counts.keys() - {"open", "resolved"}:
        return "Recorded statuses: " + ", ".join(
            f"{key.replace('_', ' ')} ({count})" for key, count in sorted(counts.items())
        )
    slots = {"copy0": len(findings), "copy1": counts["resolved"], "copy2": counts["open"]}
    return " ".join(str(slots.get(word, word)) for word in _STATUS_WORDS.split())


def generate_target_report(
    db: Session, *, target_id: str, report_type: str = "executive"
) -> Report:
    target = db.get(Target, target_id)
    if target is None:
        raise ValueError("Target not found.")

    findings = list(
        db.scalars(
            select(Finding)
            .where(Finding.target_id == target.id)
            .order_by(Finding.created_at.desc())
        ).all()
    )

    latest_version = db.scalar(
        select(func.max(Report.version)).where(
            Report.target_id == target.id, Report.report_type == report_type
        )
    )
    version = int(latest_version or 0) + 1

    linked = sum(bool(f.evidence_id) for f in findings)
    lines = [
        f"Target: {target.canonical_url} (mode={target.mode.value}, status={target.status.value})",
        f"Target ID: {target.id}",
        f"Organization: {target.organization_name} | Owner: {target.owner_name}",
        f"Report Type: {report_type} | Version: {version}",
        f"Total Findings: {len(findings)}",
        "",
        "Findings Summary:",
        f"Evidence links: {linked} linked, {len(findings) - linked} missing",
        *([status_summary(findings)] if findings else []),
    ]
    if not findings:
        lines.append("- No findings recorded.")
    else:
        for f in findings:
            cwe = f.cwe_id or "unknown"
            lines.append(
                f"[{f.severity.value.upper()}] {f.title} ({cwe})\n"
                f"Status: {f.status.value.replace('_', ' ')}\n"
                f"Evidence ID: {f.evidence_id or 'not linked'}\n"
                f"ID: {f.id}\nLocation: {f.location}\n"
                f"Source: {f.scanner_name} | Rule: {f.rule_id} | Confidence: {f.confidence}\n\n"
            )
    lines.extend(
        [
            "",
            "Limitations:\n"
            "- Status reflects the review record at export time. Closure is not proof of a fix.\n"
            "- Evidence IDs reference records only. Raw evidence is excluded.\n"
            "- AI analysis is advisory and does not authorize scanning or prove prod fixes.",
        ]
    )

    pdf_bytes = build_simple_pdf("CyberSentinel Security Assessment Report", lines)
    digest = hashlib.sha256(pdf_bytes).hexdigest()

    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    filename = f"report_{target.id}_v{version}_{digest[:10]}.pdf"
    file_path = (REPORTS_DIR / filename).resolve()
    if not file_path.is_relative_to(REPORTS_DIR.resolve()):
        raise ValueError("Report path resolved outside storage directory.")
    file_path.write_bytes(pdf_bytes)

    report = Report(
        target_id=target.id,
        report_type=report_type,
        version=version,
        storage_reference=f"file://.reports/{filename}",
        sha256_hash=digest,
    )
    db.add(report)
    db.commit()
    db.refresh(report)
    return report


def resolve_report_file_path(report: Report) -> Path:
    """Resolve a report's PDF path while preventing directory traversal."""
    prefix = "file://.reports/"
    if not report.storage_reference.startswith(prefix):
        raise ValueError("Invalid report storage reference.")
    filename = report.storage_reference[len(prefix) :]
    if "/" in filename or "\\" in filename or ".." in filename:
        raise ValueError("Invalid report filename.")
    roots = [REPORTS_DIR]
    if LEGACY_REPORTS_DIR:
        roots.append(Path(LEGACY_REPORTS_DIR))
    for root in roots:
        candidate = root / filename
        resolved = candidate.resolve()
        if candidate.is_symlink() or resolved.parent != root.resolve() or not resolved.is_file():
            continue
        with resolved.open("rb") as stream:
            if hashlib.file_digest(stream, "sha256").hexdigest() == report.sha256_hash:
                return resolved
    raise ValueError("Report file missing or checksum mismatch.")
