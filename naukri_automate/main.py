"""
Entry point.
Usage:
    python main.py "Data Analyst" "Bangalore"
"""
import random
import sys
from datetime import datetime

from browser import build_driver
from login import ensure_logged_in as login
from job_search import search_jobs
from human_agent import HumanAgent


def main():
    keyword = sys.argv[1] if len(sys.argv) > 1 else "Data Analyst"
    location = sys.argv[2] if len(sys.argv) > 2 else ""

    driver = None
    try:
        print("[main] Launching undetected Chrome...")
        driver = build_driver()
        agent = HumanAgent(driver)

        agent.idle(random.uniform(2.0, 4.0))
        login(driver)

        agent.read_page()
        agent.idle(random.uniform(3.0, 6.0))

        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        out = f"naukri_{keyword.replace(' ', '_')}_{ts}.csv"

        jobs = search_jobs(driver, keyword, location,
                           max_pages=3, output_csv=out)

        print(f"[main] Done. {len(jobs)} jobs -> {out}")
        input("[main] Press Enter to close Chrome...")

    except Exception as e:
        print(f"[main] Error: {e}")
        input("[main] Press Enter to exit...")
    finally:
        if driver:
            try:
                driver.quit()
            except Exception:
                pass


if __name__ == "__main__":
    main()