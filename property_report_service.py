"""Email a small inspection report PDF to a property-management user."""

from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from datetime import date
from typing import Any


@dataclass(frozen=True)
class MaintenanceRequest:
    request_id: str
    unit: str
    summary: str
    status: str


@dataclass(frozen=True)
class TenantDocument:
    document_id: str
    tenant_name: str
    kind: str
    received_on: date


@dataclass(frozen=True)
class InspectionReminder:
    unit: str
    due_on: date
    inspector: str


@dataclass(frozen=True)
class PropertyReport:
    property_name: str
    maintenance: tuple[MaintenanceRequest, ...]
    documents: tuple[TenantDocument, ...]
    inspections: tuple[InspectionReminder, ...]


def inspections_due(report: PropertyReport, on: date) -> tuple[InspectionReminder, ...]:
    """Return reminders due on or before the report date."""
    return tuple(item for item in report.inspections if item.due_on <= on)


def _pdf_escape(value: str) -> str:
    return value.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def render_pdf(report: PropertyReport, on: date) -> bytes:
    """Build a compact, text-only PDF without a system PDF dependency."""
    due = inspections_due(report, on)
    lines = [
        f"Property report: {report.property_name}",
        f"Report date: {on.isoformat()}",
        "",
        "Open maintenance requests:",
        *[f"{item.request_id} | {item.unit} | {item.status} | {item.summary}" for item in report.maintenance],
        "",
        "Tenant documents:",
        *[f"{item.document_id} | {item.tenant_name} | {item.kind} | {item.received_on.isoformat()}" for item in report.documents],
        "",
        "Inspections due:",
        *[f"{item.unit} | {item.due_on.isoformat()} | {item.inspector}" for item in due],
    ]
    stream_lines = ["BT", "/F1 10 Tf", "50 760 Td"]
    for line in lines:
        stream_lines.append(f"({_pdf_escape(line[:105])}) Tj")
        stream_lines.append("0 -14 Td")
    stream_lines.append("ET")
    stream = "\n".join(stream_lines).encode("latin-1", "replace")
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
        b"<< /Length " + str(len(stream)).encode() + b" >>\nstream\n" + stream + b"\nendstream",
    ]
    output = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for number, obj in enumerate(objects, 1):
        offsets.append(len(output))
        output.extend(f"{number} 0 obj\n".encode())
        output.extend(obj)
        output.extend(b"\nendobj\n")
    xref = len(output)
    output.extend(f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n".encode())
    output.extend(b"".join(f"{offset:010d} 00000 n \n".encode() for offset in offsets[1:]))
    output.extend(f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode())
    return bytes(output)


class InfraiError(RuntimeError):
    def __init__(self, error: Any, status: int):
        self.error = error
        self.status = status
        super().__init__(f"Infrai request rejected ({status}): {error}")


class InfraiEmailClient:
    base_url = "https://api.infrai.cc"

    def __init__(self, api_key: str, opener: Any = urllib.request.urlopen):
        self.api_key = api_key
        self.opener = opener

    def send(self, to: str, subject: str, body: str) -> dict[str, Any]:
        # The application-level idiom is infrai.email.send; this method keeps that boundary visible.
        payload = json.dumps({"to": to, "subject": subject, "body": body}).encode()
        request = urllib.request.Request(
            f"{self.base_url}/v1/email/send",
            data=payload,
            method="POST",
            headers={"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"},
        )
        for attempt in range(3):
            try:
                response = self.opener(request)
                status = getattr(response, "status", 200)
                envelope = json.loads(response.read().decode())
            except urllib.error.HTTPError as error:
                status = error.code
                envelope = json.loads(error.read().decode())
            if not envelope.get("ok"):
                if status == 429 and attempt < 2:
                    time.sleep(2**attempt)
                    continue
                raise InfraiError(envelope.get("error"), status)
            return envelope["data"]
        raise InfraiError({"message": "retry limit reached"}, 429)


def send_report(report: PropertyReport, recipient: str, on: date) -> str:
    api_key = os.environ["INFRAI_API_KEY"]
    pdf = render_pdf(report, on)
    body = "Attached report PDF bytes (base64):\n" + __import__("base64").b64encode(pdf).decode()
    result = InfraiEmailClient(api_key).send(recipient, f"{report.property_name} inspection report", body)
    return str(result["message_id"])


def sample_report() -> PropertyReport:
    return PropertyReport(
        "Harbor View Apartments",
        (MaintenanceRequest("MR-104", "2B", "Replace hallway light", "open"),),
        (TenantDocument("DOC-22", "Mina Chen", "lease", date(2026, 10, 2)),),
        (InspectionReminder("2B", date(2026, 10, 24), "J. Rivera"),),
    )


if __name__ == "__main__":
    target = os.environ.get("REPORT_TO")
    if not target:
        raise SystemExit("Set REPORT_TO to a property-management recipient")
    print("sent message:", send_report(sample_report(), target, date.today()))
