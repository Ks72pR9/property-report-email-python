from datetime import date

from property_report_service import InspectionReminder, PropertyReport, inspections_due


def test_due_inspections_are_the_business_send_decision():
    report = PropertyReport(
        "Cedar Court",
        (),
        (),
        (
            InspectionReminder("1A", date(2026, 10, 23), "A. Lee"),
            InspectionReminder("1B", date(2026, 10, 25), "A. Lee"),
        ),
    )

    assert [item.unit for item in inspections_due(report, date(2026, 10, 24))] == ["1A"]
