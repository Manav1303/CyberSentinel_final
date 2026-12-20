import hashlib
from pathlib import Path

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.entities import Finding, Report, Target

REPORTS_DIR = Path(__file__).resolve().parents[3] / ".reports"


def _pdf_escape(text: str) -> str:
    return text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def build_simple_pdf(title: str, lines: list[str]) -> bytes:
    """Build a valid minimal single-page PDF-1.4 document with zero external dependencies."""
    content_lines = ["BT", "/F1 14 Tf", "50 760 Td", f"({_pdf_escape(title[:90])}) Tj"]
    content_lines.extend(["/F1 10 Tf", "0 -22 Td"])
    for line in lines[:52]:
        safe = _pdf_escape(line[:96])
        content_lines.append(f"({safe}) Tj")
        content_lines.append("0 -13 Td")
    content_lines.append("ET")
    stream_data = "\n".join(content_lines).encode("latin-1", errors="replace")

    objects = [
        b"1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n",
        b"2 0 obj\n<< /Type /Pages /Kids [3 0 R] /Count 1 >>\nendobj\n",
        (
            b"3 0 obj\n<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
            b"/Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>\nendobj\n"
        ),
        b"4 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>\nendobj\n",
        (
            f"5 0 obj\n<< /Length {len(stream_data)} >>\nstream\n".encode("ascii")
            + stream_data
            + b"\nendstream\nendobj\n"
        ),
    ]

    buffer = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for obj in objects:
        offsets.append(len(buffer))
        buffer.extend(obj)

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

    lines = [
        f"Target: {target.canonical_url} (mode={target.mode.value}, status={target.status.value})",
        f"Organization: {target.organization_name} | Owner: {target.owner_name}",
        f"Report Type: {report_type} | Version: {version}",
        f"Total Findings: {len(findings)}",
        "",
        "Findings Summary:",
    ]
    if not findings:
        lines.append("- No findings recorded.")
    else:
        for f in findings[:25]:
            cwe = f.cwe_id or "unknown"
            lines.append(
                f"- [{f.severity.value.upper()}] {f.title} ({cwe}) @ {f.location}"
            )
    lines.extend(
        [
            "",
            "Limitations:",
            "- Evidence reflects only authorized assessments within approved scope.",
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
    resolved = (REPORTS_DIR / filename).resolve()
    if not resolved.is_relative_to(REPORTS_DIR.resolve()) or not resolved.is_file():
        raise ValueError("Report file not found.")
    return resolved
