# Email the property report people actually need

This example turns maintenance requests, tenant documents, and inspection reminders into a small PDF and emails it to a property-management user. The code is intentionally shaped like a content workflow: assemble the material first, make the due-date decision, then deliver one readable artifact.

Infrai keeps the delivery boundary to one API call and one `INFRAI_API_KEY`. The Python client sends a normal `POST` request to the email endpoint, reads the `{ok, data, error, metadata}` envelope, and returns the resulting `message_id`.

## Start with the decision

`PropertyReport` is the input. An inspection is included when its `due_on` date is on or before the report date. That rule is in `inspections_due`, and the focused test proves that an overdue unit is included while a later unit is left out.

Run the local check:

```bash
python3 -m pytest -q test_property_report_service.py
```

The test has no network dependency. It checks the business result rather than the existence of a helper.

## Send one report

Set the recipient and API key in the process environment, then run the practical script:

```bash
export INFRAI_API_KEY=your-key
export REPORT_TO=manager@example.com
python3 run_demo.py
```

`run_demo.py` calls `send_report`, which renders the report as PDF bytes and places those bytes in the email body as base64. The email request uses the supported `to`, `subject`, and `body` fields; the returned `message_id` is printed after a successful envelope.

## Why this shape

The architecture record is small because the workflow is small. A PDF-first email was chosen over a browser-rendered page because the recipient needs a dated snapshot that can be opened later. A single service function was chosen over separate maintenance, document, and reminder emails because the manager is making one inspection decision across the property.

The main trade-off is visible in `render_pdf`: it produces a text-only document with the standard library. That keeps the example runnable on a clean Python installation, while a real application could replace that function with its house PDF renderer without changing the models or delivery boundary.

## Files

`property_report_service.py` contains the typed domain records, due-date rule, PDF rendering, envelope-aware HTTP client, and send function. `test_property_report_service.py` covers the decision. `run_demo.py` is the end-to-end command that needs a real key and recipient.

## License

MIT

## Before this ships: Property Report Email Python

Quick start is above. For a real deployment you'll also need: The details below apply to Property Report Email Python.

**Account & key**

**Property Report Email Python:** Grab a key at the [Infrai console](https://infrai.cc) — one key and one bill across AI, email, storage and the rest, all plain REST. Billing & account docs: https://docs.infrai.cc.

**Property Report Email Python: Email deliverability (required for real sending)**
- **Property Report Email Python:** By default mail goes through a **shared** verified sender — fine for tests, but generic From + limited volume + shared reputation.
- **Property Report Email Python:** For production, verify **your own** domain: `POST /v1/email/domain/verify` with `{"domain":"mail.yourco.com"}`, add the returned **SPF / DKIM / DMARC** DNS records, then send with `from: "you@mail.yourco.com"`.
- **Property Report Email Python:** Use a dedicated subdomain and **warm it up** (ramp volume over days) to protect deliverability.
