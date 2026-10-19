"""
Naukri job search + scrape with human-like cadence.
"""
import csv
import random
from urllib.parse import quote

from selenium.common.exceptions import TimeoutException
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait

from config import Config
from human_agent import HumanAgent


def search_jobs(driver, keyword: str, location: str = "",
                max_pages: int = 3, output_csv: str = None) -> list:
    agent = HumanAgent(driver)

    slug = keyword.lower().replace(" ", "-")
    params = [f"k={quote(keyword)}"]
    if location:
        params.append(f"l={quote(location)}")
    url = f"https://www.naukri.com/{slug}-jobs?" + "&".join(params)

    print(f"[search] {url}")
    driver.get(url)

    try:
        WebDriverWait(driver, Config.PAGE_LOAD_TIMEOUT).until(
            lambda d: d.execute_script("return document.readyState") == "complete"
        )
    except TimeoutException:
        print("[search] Load timeout.")

    agent.read_page()
    agent.idle(random.uniform(1.5, 3.5))

    if _blocked(driver):
        print("[search] Possible block page. Solve manually.")
        input("Press Enter after resolving...")

    all_jobs = []
    for page in range(1, max_pages + 1):
        jobs = _scrape(driver)
        all_jobs.extend(jobs)
        print(f"[search] Page {page}: {len(jobs)} jobs")

        agent.scroll_like_reading(steps=random.randint(3, 6))
        agent.idle(random.uniform(2.0, 5.0))

        if page < max_pages:
            if not _next(driver, agent):
                break
            agent.read_page()

    if output_csv and all_jobs:
        _save(all_jobs, output_csv)
        print(f"[search] Saved {len(all_jobs)} jobs -> {output_csv}")

    return all_jobs


def _scrape(driver):
    jobs = []
    try:
        cards = driver.find_elements(By.CSS_SELECTOR, Config.SEL_JOB_CARD)
    except Exception:
        cards = []

    for c in cards:
        try:
            title = _t(c, Config.SEL_JOB_TITLE)
            if not title:
                continue
            jobs.append({
                "title": title,
                "company": _t(c, Config.SEL_JOB_COMPANY),
                "location": _t(c, Config.SEL_JOB_LOCATION),
                "experience": _t(c, Config.SEL_JOB_EXPERIENCE),
                "salary": _t(c, Config.SEL_JOB_SALARY),
                "posted": _t(c, Config.SEL_JOB_POSTED),
                "link": _a(c, Config.SEL_JOB_TITLE, "href"),
            })
        except Exception:
            continue
    return jobs


def _t(p, css):
    try:
        return p.find_element(By.CSS_SELECTOR, css).text.strip()
    except Exception:
        return ""


def _a(p, css, attr):
    try:
        return p.find_element(By.CSS_SELECTOR, css).get_attribute(attr) or ""
    except Exception:
        return ""


def _next(driver, agent) -> bool:
    for xp in ["//a[normalize-space()='Next']",
               "//span[normalize-space()='Next']/.."]:
        try:
            btn = driver.find_element(By.XPATH, xp)
            agent.scroll_to_element(btn)
            agent.hover(btn)
            agent.thinking_pause()
            try:
                btn.click()
            except Exception:
                driver.execute_script("arguments[0].click();", btn)
            agent.read_page()
            return True
        except Exception:
            continue
    return False


def _blocked(driver) -> bool:
    u = driver.current_url.lower()
    t = (driver.title or "").lower()
    return any(k in u for k in ("captcha", "challenge", "blocked")) \
        or any(k in t for k in ("access denied", "just a moment"))


def _save(jobs, path):
    seen, uniq = set(), []
    for j in jobs:
        k = j.get("link") or (j["title"], j["company"])
        if k in seen:
            continue
        seen.add(k)
        uniq.append(j)

    fields = ["title", "company", "location",
              "experience", "salary", "posted", "link"]
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(uniq)