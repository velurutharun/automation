"""
Entry point.
Usage:
    python main.py
(Searches Naukri for Data Analyst jobs.)
"""
import random
from datetime import datetime

from browser import build_driver
from login import ensure_logged_in as login
from job_search import search_jobs
from apply_jobs import apply_to_jobs
from sheets_writer import write_applied_jobs
from human_agent import HumanAgent
from config import Config


SHEET_NAME = "Naukri Applied Jobs"     # exact spreadsheet name in your Drive
WORKSHEET_NAME = "TestRun"             # tab name inside the sheet


def main():
    keyword = "Data Analyst"

    driver = None
    try:
        print(
            "[main] Application answers profile: "
            f"{Config.APPLICATION_ANSWERS_FILE}"
        )
        print("[main] Launching undetected Chrome...")
        driver = build_driver()
        agent = HumanAgent(driver)

        agent.idle(random.uniform(2.0, 4.0))
        login(driver)

        agent.read_page()
        agent.idle(random.uniform(3.0, 6.0))

        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        out = f"naukri_data_roles_{ts}.csv"

        # location="" → all regions
        jobs = search_jobs(driver, keyword, location="",
                           max_pages=2, output_csv=out)
        print(f"[main] Scraped {len(jobs)} jobs -> {out}")

        print("[main] Starting limited auto-apply (5 jobs)...")
        applied = apply_to_jobs(driver, max_apply=5, jobs=jobs)
        print(f"[main] Applied to {len(applied)} jobs.")
        print(
            "[main] Application tracker: "
            f"{Config.APPLICATION_TRACKER_FILE}"
        )

        if applied:
            ok = write_applied_jobs(SHEET_NAME, WORKSHEET_NAME, applied)
            if ok:
                print("[main] Google Sheet updated.")
            else:
                print("[main] Google Sheet write failed.")
        else:
            print("[main] No successful applications - nothing to write.")

        input("[main] Press Enter to close Chrome...")

    except Exception as e:
        print(f"[main] Error: {e}")
        if driver:
            input(
                "[main] Chrome will stay open for inspection. "
                "Press Enter to close it..."
            )
        else:
            input("[main] Browser did not start. Press Enter to exit...")
    finally:
        if driver:
            try:
                driver.quit()
            except Exception:
                pass


if __name__ == "__main__":
    main()