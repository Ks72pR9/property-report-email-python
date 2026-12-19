from datetime import date

from property_report_service import sample_report, send_report


if __name__ == "__main__":
    import os

    recipient = os.environ.get("REPORT_TO")
    if not recipient:
        raise SystemExit("Set REPORT_TO before running the demo")
    print(send_report(sample_report(), recipient, date.today()))
