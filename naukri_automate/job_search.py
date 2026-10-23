"""
Naukri job search + scrape with human-like cadence.
"""
import csv
import random
import re
import time
from urllib.parse import quote

from selenium.common.exceptions import NoSuchElementException, TimeoutException
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait

from config import Config
from human_agent import HumanAgent


def search_jobs(driver, keyword: str, location: str = "",
                max_pages: int = 3, output_csv: str = None) -> list:
    agent = HumanAgent(driver)

    print(f"[search] Searching: '{keyword}'")
    _perform_typed_search(driver, agent, keyword, location)

    # Apply "Last 1 day" freshness filter
    agent.read_pause(2.0, 4.0)
    if not _apply_last_1_day_filter(driver, agent):
        raise RuntimeError(
            "Could not confirm the 'Last 1 day' filter. "
            "Check the Naukri page and update the filter selectors."
        )
    time.sleep(random.uniform(2.5, 5.0))
    agent.read_pause(1.5, 3.0)

    _scan_results_like_human(driver, agent)

    if _blocked(driver):
        print("[search] Possible block page. Solve manually.")
        input("Press Enter after resolving...")

    all_jobs = []
    for page in range(1, max_pages + 1):
        jobs = _scrape(driver, agent)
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


def _apply_last_1_day_filter(driver, agent):
    """Click the 'Last 1 day' freshness filter on the left sidebar."""
    print("[search] Applying 'Last 1 day' freshness filter...")
    try:
        freshness_button = WebDriverWait(driver, 8).until(
            lambda d: _find_visible(
                d, [Config.SEL_FRESHNESS_BUTTON], timeout=0.1
            )
        )
        agent.scroll_to_element(freshness_button)
        selected_freshness = (
            freshness_button.get_attribute("title")
            or freshness_button.text
            or ""
        ).strip()
        if selected_freshness != "Last 1 day":
            agent.click(freshness_button)
            option = WebDriverWait(driver, 8).until(
                lambda d: _find_visible(
                    d, [Config.SEL_FRESHNESS_LAST_1_DAY_OPTION], timeout=0.1
                )
            )
            agent.scroll_to_element(option)
            agent.click(option)
            WebDriverWait(driver, 10).until(
                lambda d: _last_day_filter_selected(
                    d, Config.SEL_FRESHNESS_FILTER_LAST_1_DAY[0]
                )
            )
        print("[search] Confirmed the 'Last 1 day' freshness filter.")
        return True
    except TimeoutException:
        pass

    # Retain compatible fallbacks for older Naukri result-page layouts.
    clicked_elements = set()
    for xp in Config.SEL_FRESHNESS_FILTER_LAST_1_DAY:
        try:
            for el in driver.find_elements(By.XPATH, xp):
                if el.is_displayed() and el.is_enabled():
                    if el.id in clicked_elements:
                        continue
                    clicked_elements.add(el.id)
                    agent.scroll_to_element(el)
                    agent.click(el)
                    try:
                        WebDriverWait(driver, 8).until(
                            lambda d: _last_day_filter_selected(d, xp)
                        )
                    except TimeoutException:
                        continue
                    print("[search] Clicked the 'Last 1 day' filter.")
                    return True
        except Exception:
            continue

    print("[search] Could not select the 'Last 1 day' filter on this page.")
    return False


def _last_day_filter_selected(driver, selector):
    if "jobage=1" in driver.current_url.casefold():
        return True

    try:
        button = driver.find_element(By.CSS_SELECTOR, Config.SEL_FRESHNESS_BUTTON)
        selected_value = (
            button.get_attribute("title") or button.text or ""
        ).strip()
        if selected_value == "Last 1 day":
            return True
    except NoSuchElementException:
        pass

    for element in driver.find_elements(By.XPATH, selector):
        try:
            if not element.is_displayed():
                continue
            if element.get_attribute("aria-checked") == "true":
                return True
            if element.get_attribute("aria-pressed") == "true":
                return True
            if element.get_attribute("aria-selected") == "true":
                return True
            if element.tag_name == "input" and element.is_selected():
                return True
            if any(
                field.is_selected()
                for field in element.find_elements(By.CSS_SELECTOR, "input")
            ):
                return True

            for ancestor in (
                element.find_element(By.XPATH, "./.."),
                element.find_element(By.XPATH, "./../.."),
            ):
                classes = (ancestor.get_attribute("class") or "").casefold().split()
                if any(
                    any(marker in name for marker in ("active", "checked", "selected"))
                    for name in classes
                ):
                    return True
                if ancestor.get_attribute("aria-checked") == "true":
                    return True
                if ancestor.get_attribute("aria-selected") == "true":
                    return True
        except Exception:
            continue
    return False


def _perform_typed_search(driver, agent, keyword, location):
    if "/mnjuser/" not in driver.current_url.casefold():
        driver.get(Config.HOME_URL)
    agent.read_pause(2.0, 3.5)

    try:
        _expand_logged_in_search(driver, agent)
    except TimeoutException as exc:
        raise RuntimeError(
            "Naukri's logged-in search header did not open. "
            f"Page: {driver.title!r} ({driver.current_url})."
        ) from exc

    keyword_box = _find_visible(driver, Config.SEL_KEYWORD_BOX, timeout=20.0)
    if not keyword_box:
        keyword_box = _find_keyword_input(driver)
    if not keyword_box:
        inputs = _visible_input_summary(driver)
        raise RuntimeError(
            "Naukri keyword search field was not found. "
            f"Page: {driver.title!r} ({driver.current_url}). "
            f"Visible inputs: {inputs or 'none'}"
        )

    agent.scroll_to_element(keyword_box)
    agent.click(keyword_box)
    keyword_box.send_keys(Keys.CONTROL, "a")
    keyword_box.send_keys(Keys.BACKSPACE)

    print(f"[search] Typing keyword(s): {keyword!r}")
    agent.type_into(keyword_box, keyword)
    typed_value = keyword_box.get_attribute("value") or ""
    if typed_value.strip().casefold() != keyword.strip().casefold():
        keyword_box.send_keys(Keys.CONTROL, "a")
        keyword_box.send_keys(Keys.BACKSPACE)
        keyword_box.send_keys(keyword)
        typed_value = keyword_box.get_attribute("value") or ""
    if typed_value.strip().casefold() != keyword.strip().casefold():
        raise RuntimeError(
            f"Naukri search field did not accept {keyword!r}; "
            f"it contains {typed_value!r}."
        )

    _select_experience(driver, agent, Config.EXPERIENCE_YEARS)

    if location:
        location_box = _find_visible(driver, Config.SEL_LOCATION_BOX)
        if not location_box:
            raise RuntimeError("Naukri location field was not found.")
        agent.click(location_box)
        location_box.send_keys(Keys.CONTROL, "a")
        location_box.send_keys(Keys.BACKSPACE)
        agent.type_into(location_box, location)
        location_value = location_box.get_attribute("value") or ""
        if location_value.strip().casefold() != location.strip().casefold():
            raise RuntimeError(
                f"Naukri location field did not accept {location!r}; "
                f"it contains {location_value!r}."
            )

    submit_error = None
    try:
        search_btn = _find_visible(driver, Config.SEL_SEARCH_BUTTON, timeout=2.0)
        if not search_btn:
            search_btn = _find_search_submit_button(keyword_box)
        if search_btn:
            print("[search] Clicking the Naukri search control.")
            agent.click(search_btn)
        else:
            print("[search] Search control not found; pressing Enter.")
            keyword_box.send_keys(Keys.ENTER)

        WebDriverWait(driver, 10).until(
            lambda d: _is_job_results_page(d, keyword)
        )
        return
    except Exception as exc:
        submit_error = exc

    print(
        "[search] UI submission did not open results; retrying the same "
        "keyword using Naukri's job-search URL."
    )
    _navigate_to_search_results(driver, keyword, location)
    try:
        WebDriverWait(driver, Config.PAGE_LOAD_TIMEOUT).until(
            lambda d: _is_job_results_page(d, keyword)
        )
    except TimeoutException as exc:
        raise RuntimeError(
            "Naukri search did not open job results through the UI or URL. "
            f"Page: {driver.title!r} ({driver.current_url}). "
            f"UI submission error: {submit_error!r}"
        ) from exc


def _select_experience(driver, agent, years):
    """Choose and verify the requested experience in Naukri's search header."""
    selectors = Config.SEL_EXPERIENCE_BOX
    experience_box = _find_visible(driver, selectors, timeout=3.0)
    if not experience_box:
        raise RuntimeError(
            "Naukri experience selector was not found; "
            f"cannot apply the {years}-year experience filter."
        )

    current_value = (experience_box.get_attribute("value") or "").strip()
    requested_value = f"{years} years"
    if current_value.casefold() == requested_value.casefold():
        print(f"[search] Experience already set to {requested_value}.")
        return

    agent.click(experience_box)
    option = WebDriverWait(driver, 8).until(
        lambda d: next(
            (
                element for element in d.find_elements(
                    By.CSS_SELECTOR, ".nI-gNb-search-bar li"
                )
                if element.is_displayed()
                and " ".join((element.text or "").split()).casefold()
                == requested_value.casefold()
            ),
            None,
        )
    )
    agent.scroll_to_element(option)
    agent.click(option)
    WebDriverWait(driver, 5).until(
        lambda d: (
            _find_visible(d, selectors, timeout=0.1).get_attribute("value")
            or ""
        ).strip().casefold() == requested_value.casefold()
    )
    print(f"[search] Selected {requested_value} experience.")


def _navigate_to_search_results(driver, keyword, location):
    slug = re.sub(r"[^a-z0-9]+", "-", keyword.casefold()).strip("-")
    params = [
        f"k={quote(keyword)}",
        f"experience={Config.EXPERIENCE_YEARS}",
    ]
    if location:
        params.append(f"l={quote(location)}")
    driver.get(
        f"https://www.naukri.com/{slug}-jobs?" + "&".join(params)
    )


def _expand_logged_in_search(driver, agent):
    """Open the logged-in header search before locating its hidden input."""
    expander_selectors = [
        "button.nI-gNb-sb__expand",
        "button[aria-label='Search jobs here']",
        ".nI-gNb-sb__placeholder",
    ]
    header_input_selectors = [
        ".nI-gNb-search-bar input.suggestor-input",
        "input[placeholder*='Enter keyword / designation / companies' i]",
    ]

    ready_element = WebDriverWait(
        driver, Config.ELEMENT_WAIT_TIMEOUT
    ).until(
        lambda d: _find_visible(d, expander_selectors, timeout=0.1)
        or _find_visible(d, header_input_selectors, timeout=0.1)
        or _find_visible(d, Config.SEL_KEYWORD_BOX, timeout=0.1)
    )

    if ready_element.tag_name in ("button", "span") and (
        "expand" in (ready_element.get_attribute("class") or "").casefold()
        or "placeholder" in (ready_element.get_attribute("class") or "").casefold()
        or ready_element.get_attribute("aria-label") == "Search jobs here"
    ):
        try:
            agent.click(ready_element)
        except Exception:
            ready_element.click()
        WebDriverWait(driver, Config.ELEMENT_WAIT_TIMEOUT).until(
            lambda d: _find_visible(
                d, header_input_selectors, timeout=0.1
            ) is not None
        )
        print("[search] Expanded the logged-in header search.")
        return True

    return False


def _find_search_submit_button(keyword_box):
    """Find the search control paired with a header search field."""
    try:
        container = keyword_box.find_element(
            By.XPATH, "./ancestor::*[contains(@class,'nI-gNb-search-bar')][1]"
        )
        candidates = container.find_elements(
            By.CSS_SELECTOR,
            ".qsbSubmit, [class*='sb__search'], "
            "button:not(.nI-gNb-sb__expand), [role='button']",
        )
        for candidate in candidates:
            if not candidate.is_displayed() or not candidate.is_enabled():
                continue
            class_name = (candidate.get_attribute("class") or "").casefold()
            if "expand" in class_name:
                continue
            text = " ".join((candidate.text or "").split()).casefold()
            aria_label = (candidate.get_attribute("aria-label") or "").casefold()
            if (
                "qsbsubmit" in class_name
                or "sb__search" in class_name
                or text == "search"
                or aria_label == "search"
            ):
                return candidate
    except Exception:
        return None
    return None


def _is_job_results_page(driver, keyword=None):
    try:
        cards = driver.find_elements(By.CSS_SELECTOR, Config.SEL_JOB_CARD)
        if cards:
            return True
    except Exception:
        pass

    try:
        from urllib.parse import parse_qs, urlsplit

        parsed = urlsplit(driver.current_url)
        query = parse_qs(parsed.query)
        url_keyword = " ".join(query.get("k", [])).replace("+", " ").casefold()
        url_path = parsed.path.casefold()
        keyword_terms = {
            term for term in re.findall(r"[a-z0-9]+", (keyword or "").casefold())
            if len(term) > 2
        }
        path_terms = set(re.findall(r"[a-z0-9]+", url_path))
        query_terms = set(re.findall(r"[a-z0-9]+", url_keyword))
        if (
            parsed.hostname
            and (parsed.hostname == "naukri.com" or parsed.hostname.endswith(".naukri.com"))
            and "jobs" in url_path
            and (
                not keyword_terms
                or keyword_terms.issubset(path_terms | query_terms)
            )
        ):
            return True
    except Exception:
        pass
    return False


def _scan_results_like_human(driver, agent):
    try:
        cards = driver.find_elements(By.CSS_SELECTOR, Config.SEL_JOB_CARD)
    except Exception:
        return
    if not cards:
        return

    scan_count = min(len(cards), random.randint(3, 8))
    sample = random.sample(cards, scan_count) if len(cards) > scan_count else cards
    for card in sample:
        try:
            agent.scroll_to_element(card)
            agent.hover(card)
            agent.read_pause(0.8, 2.2)
        except Exception:
            continue


def _scrape(driver, agent=None):
    jobs = []
    try:
        cards = driver.find_elements(By.CSS_SELECTOR, Config.SEL_JOB_CARD)
    except Exception:
        return jobs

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
            if agent:
                time.sleep(random.uniform(0.05, 0.18))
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


def _find_keyword_input(driver):
    """Find Naukri's keyword field when its CSS class or ID changes."""
    for element in driver.find_elements(By.CSS_SELECTOR, "input"):
        try:
            if not element.is_displayed() or not element.is_enabled():
                continue
            if element.get_attribute("readonly"):
                continue
            attributes = " ".join(
                element.get_attribute(name) or ""
                for name in ("placeholder", "aria-label", "name", "id")
            ).casefold()
            if any(
                term in attributes
                for term in ("skill", "designation", "keyword", "search jobs")
            ):
                return element
        except Exception:
            continue
    return None


def _visible_input_summary(driver):
    details = []
    try:
        for element in driver.find_elements(By.CSS_SELECTOR, "input"):
            if element.is_displayed():
                details.append({
                    "type": element.get_attribute("type"),
                    "placeholder": element.get_attribute("placeholder"),
                    "aria_label": element.get_attribute("aria-label"),
                    "name": element.get_attribute("name"),
                    "id": element.get_attribute("id"),
                })
    except Exception:
        return []
    return details


def _find_visible(driver, selectors, timeout=15.0):
    if isinstance(selectors, str):
        selectors = [selectors]
    end = time.time() + timeout
    while time.time() < end:
        for sel in selectors:
            try:
                for el in driver.find_elements(By.CSS_SELECTOR, sel):
                    if el.is_displayed() and el.is_enabled():
                        return el
            except Exception:
                continue
        time.sleep(0.3)
    return None


def _next(driver, agent) -> bool:
    for xp in ["//a[normalize-space()='Next']",
               "//span[normalize-space()='Next']/..",
               "//a[contains(@class,'styles_btn-secondary')]"]:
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