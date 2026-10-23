"""
Write applied jobs to Google Sheets.
Requires:
  - pip install gspread google-auth
  - service_account.json in project root
  - target sheet shared with service account email
"""
import gspread
from google.oauth2.service_account import Credentials


SCOPES = [
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/drive",
]

SERVICE_ACCOUNT_FILE = "service_account.json"


def write_applied_jobs(spreadsheet_name: str, worksheet_name: str, jobs: list) -> bool:
    if not jobs:
        print("[sheets] No jobs to write.")
        return False

    try:
        creds = Credentials.from_service_account_file(
            SERVICE_ACCOUNT_FILE, scopes=SCOPES
        )
        client = gspread.authorize(creds)
        sheet = client.open(spreadsheet_name)

        try:
            ws = sheet.worksheet(worksheet_name)
        except gspread.WorksheetNotFound:
            ws = sheet.add_worksheet(
                title=worksheet_name, rows=1000, cols=10
            )
            ws.append_row(["Title", "Company", "Location", "Link", "Status"])

        for job in jobs:
            ws.append_row([
                job.get("title", ""),
                job.get("company", ""),
                job.get("location", ""),
                job.get("link", ""),
                job.get("status", ""),
            ])

        print(f"[sheets] Wrote {len(jobs)} rows to "
              f"'{spreadsheet_name}' / '{worksheet_name}'")
        return True

    except Exception as e:
        print(f"[sheets] Failed to write: {e}")
        return False