"""
Auto-apply to a limited number of jobs (for testing).
Behavior mimics a real person browsing and applying.
"""
import csv
import json
import os
import random
import re
import time
from datetime import datetime
from urllib.parse import urljoin, urlsplit

from selenium.common.exceptions import (
    ElementClickInterceptedException, StaleElementReferenceException,
)
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import Select

from config import Config
from human_agent import HumanAgent


def apply_to_jobs(driver, max_apply: int = 5, jobs: list = None) -> list:
    agent = HumanAgent(driver)
    applied = []
    skipped = 0
    attempts = 0
    max_attempts = max_apply * 4

    if jobs is None:
        try:
            cards = driver.find_elements(By.CSS_SELECTOR, Config.SEL_JOB_CARD)
        except Exception as e:
            print(f"[apply] Could not find job cards: {type(e).__name__}")
            return applied
        candidates = []
        for card in cards:
            candidates.append({
                "title": _safe_text(card, Config.SEL_JOB_TITLE),
                "company": _safe_text(card, Config.SEL_JOB_COMPANY),
                "location": _safe_text(card, Config.SEL_JOB_LOCATION),
                "salary": _safe_text(card, Config.SEL_JOB_SALARY),
                "link": _safe_attr(card, Config.SEL_JOB_TITLE, "href"),
                "_card": card,
            })
    else:
        candidates = [job for job in jobs if job.get("link")]

    unique_candidates = []
    seen_links = set()
    for candidate in candidates:
        link = str(candidate.get("link") or "").strip()
        if link and link not in seen_links:
            seen_links.add(link)
            unique_candidates.append(candidate)
    candidates = unique_candidates

    if not candidates:
        print("[apply] No job cards found.")
        return applied

    data_analyst_candidates = []
    for candidate in candidates:
        title = str(candidate.get("title") or "").strip()
        if _is_data_analyst_role(title):
            data_analyst_candidates.append(candidate)
        else:
            print(
                "[apply] SKIP (not a Data Analyst/Data Analysis role): "
                f"{title or '(untitled)'}"
            )

    candidates = data_analyst_candidates
    if not candidates:
        print("[apply] No Data Analyst roles found; nothing will be applied to.")
        return applied

    print(f"[apply] Found {len(candidates)} jobs. Target: {max_apply} applications.")

    agent.scroll_like_reading(steps=random.randint(2, 4))
    agent.idle(random.uniform(2.0, 5.0))

    order = list(range(len(candidates)))
    random.shuffle(order)

    for pos in order:
        if len(applied) >= max_apply:
            break
        if attempts >= max_attempts:
            break
        attempts += 1

        try:
            candidate = candidates[pos]
            title = str(candidate.get("title") or "").strip()
            company = str(candidate.get("company") or "").strip()
            location = str(candidate.get("location") or "").strip()
            link = str(candidate.get("link") or "").strip()
            card = candidate.get("_card")
        except Exception:
            continue

        if not title or not link:
            continue

        if card and _card_already_applied(card):
            print(f"[apply] SKIP (badge: already applied): {title}")
            _record_application(candidate, "Already applied")
            skipped += 1
            continue

        if card:
            agent.scroll_to_element(card)
            agent.hover(card)
            _read_card_like_human(agent, driver, card)

        main_handle = driver.current_window_handle
        if not _open_in_new_tab(driver, link):
            print(f"[apply] FAIL (could not open job): {title}")
            _record_application(candidate, "Failed - could not open job")
            skipped += 1
            continue
        time.sleep(random.uniform(1.8, 3.5))

        _browse_job_page(driver, agent)

        if _requires_external_application(driver):
            print(f"[apply] SKIP (company-site application): {title}")
            _record_application(candidate, "Skipped - company-site application")
            skipped += 1
            _back_or_close(driver, agent, main_handle, used_new_tab=True)
            continue

        apply_btn = _find_apply_button(driver)
        if not apply_btn:
            print(
                f"[apply] SKIP (no confirmed on-Naukri apply control): {title}"
            )
            _record_application(candidate, "Skipped - no on-Naukri apply control")
            skipped += 1
            _back_or_close(driver, agent, main_handle, used_new_tab=True)
            continue

        try:
            agent.scroll_to_element(apply_btn)
            agent.hover(apply_btn)
            time.sleep(random.uniform(0.6, 1.6))

            if random.random() < 0.15:
                driver.execute_script(f"window.scrollBy(0, {random.randint(-400, -150)});")
                time.sleep(random.uniform(1.2, 2.8))
                agent.scroll_to_element(apply_btn)
                agent.hover(apply_btn)

            agent.thinking_pause()
            agent.click(apply_btn)
            time.sleep(random.uniform(2.5, 5.0))
            if not _answer_known_application_questions(driver, agent):
                print(
                    f"[apply] NEEDS REVIEW: {title} - required application "
                    "question has no approved answer; submission was not sent."
                )
                _record_application(
                    candidate,
                    "Needs review - unanswered application question",
                )
                skipped += 1
                _back_or_close(driver, agent, main_handle, used_new_tab=True)
                continue
            _submit_application_confirmation(driver, agent)
        except (ElementClickInterceptedException, StaleElementReferenceException) as e:
            print(f"[apply] FAIL (click): {title} - {type(e).__name__}")
            _record_application(candidate, f"Failed - apply click ({type(e).__name__})")
            skipped += 1
            _back_or_close(driver, agent, main_handle, used_new_tab=True)
            continue

        status = _detect_apply_result(driver)
        if status == "applied":
            applied.append({
                "title": title,
                "company": company,
                "location": location,
                "salary": str(candidate.get("salary") or "").strip(),
                "link": link,
                "status": "applied",
            })
            _record_application(candidate, "Applied")
            print(f"[apply] OK ({len(applied)}/{max_apply}): {title} @ {company}")
            _read_confirmation_page(driver, agent)
        elif status == "already":
            print(f"[apply] SKIP (already applied): {title}")
            _record_application(candidate, "Already applied")
            skipped += 1
        elif status == "external":
            print(f"[apply] SKIP (external application site): {title}")
            _record_application(candidate, "Skipped - external application site")
            skipped += 1
        else:
            print(
                f"[apply] NEEDS REVIEW: {title} - no application confirmation "
                "found; any extra questions or profile steps were left untouched."
            )
            _record_application(candidate, "Needs review - confirmation not found")
            skipped += 1

        _back_or_close(driver, agent, main_handle, used_new_tab=True)

        delay = _between_apply_delay()
        print(f"[apply] Waiting {delay:.1f}s before next...")
        time.sleep(delay)

        if random.random() < 0.30:
            agent.scroll_like_reading(steps=random.randint(1, 3))
            agent.idle(random.uniform(2.0, 4.0))

    print(f"[apply] Done. Applied: {len(applied)}, Skipped: {skipped}")
    return applied


# ---------------------------------------------------------------------------
# Human reading / browsing
# ---------------------------------------------------------------------------

def _read_card_like_human(agent, driver, card):
    sub_parts = [
        Config.SEL_JOB_COMPANY,
        Config.SEL_JOB_LOCATION,
        Config.SEL_JOB_EXPERIENCE,
        Config.SEL_JOB_SALARY,
        Config.SEL_JOB_POSTED,
    ]
    random.shuffle(sub_parts)
    for css in sub_parts[: random.randint(1, 3)]:
        try:
            el = card.find_element(By.CSS_SELECTOR, css)
            agent.hover(el)
            time.sleep(random.uniform(0.4, 1.1))
        except Exception:
            continue
    if random.random() < 0.4:
        try:
            driver.execute_script(
                "arguments[0].scrollIntoView({block:'center'});", card
            )
            time.sleep(random.uniform(0.3, 0.8))
        except Exception:
            pass


def _browse_job_page(driver, agent):
    agent.read_pause(1.5, 3.0)

    scroll_steps = random.randint(2, 4)
    for _ in range(scroll_steps):
        px = random.randint(200, 500)
        driver.execute_script(f"window.scrollBy(0, {px});")
        time.sleep(random.uniform(0.6, 1.6))
        if random.random() < 0.3:
            back = random.randint(80, 200)
            driver.execute_script(f"window.scrollBy(0, -{back});")
            time.sleep(random.uniform(0.3, 0.8))

    for css in ["a.comp-name", ".key-skill", "span.dot", ".styles_jhc__exp"]:
        if random.random() < 0.5:
            try:
                el = driver.find_element(By.CSS_SELECTOR, css)
                if el.is_displayed():
                    agent.hover(el)
                    time.sleep(random.uniform(0.5, 1.3))
            except Exception:
                continue

    agent.natural_pause()


def _read_confirmation_page(driver, agent):
    time.sleep(random.uniform(1.5, 3.5))

    if random.random() < 0.5:
        try:
            driver.execute_script(f"window.scrollBy(0, {random.randint(300, 800)});")
            time.sleep(random.uniform(1.5, 3.5))
        except Exception:
            pass

    if random.random() < 0.4:
        try:
            similar = driver.find_elements(
                By.CSS_SELECTOR, "article.similar-jobs, .similar-jobs li"
            )
            for el in random.sample(similar, min(len(similar), 2)):
                try:
                    agent.hover(el)
                    time.sleep(random.uniform(0.5, 1.2))
                except Exception:
                    pass
        except Exception:
            pass

    agent.read_pause(1.0, 2.5)


def _submit_application_confirmation(driver, agent):
    """Submit only a clearly labeled final application-confirmation button."""
    selectors = [
        "//div[@role='dialog']//button[normalize-space()='Submit Application']",
        "//div[@role='dialog']//button[normalize-space()='Submit your application']",
        "//button[normalize-space()='Submit Application']",
        "//button[normalize-space()='Submit your application']",
    ]
    for xp in selectors:
        try:
            for button in driver.find_elements(By.XPATH, xp):
                if button.is_displayed() and button.is_enabled():
                    agent.scroll_to_element(button)
                    agent.click(button)
                    time.sleep(random.uniform(2.0, 4.0))
                    return True
        except (ElementClickInterceptedException, StaleElementReferenceException):
            continue
    return False


def _answer_known_application_questions(driver, agent) -> bool:
    """Fill configured answers only; block submission when a required answer is unknown."""
    answers = _load_application_answers()
    controls = []
    for selector in (
        "[role='dialog'] input, [role='dialog'] textarea, [role='dialog'] select",
        "form input, form textarea, form select",
    ):
        try:
            controls.extend(driver.find_elements(By.CSS_SELECTOR, selector))
        except Exception:
            continue

    seen = set()
    fields = []
    for field in controls:
        try:
            if field.id not in seen and field.is_displayed() and field.is_enabled():
                seen.add(field.id)
                fields.append(field)
        except StaleElementReferenceException:
            continue

    handled_radio_groups = set()
    for field in fields:
        field_type = (field.get_attribute("type") or "").casefold()
        if field_type in {"hidden", "submit", "button", "reset"}:
            continue

        name = field.get_attribute("name") or ""
        required = (
            field.get_attribute("required") is not None
            or (field.get_attribute("aria-required") or "").casefold() == "true"
        )
        if field_type == "checkbox":
            if field.is_selected():
                continue
            label = _application_field_label(driver, field)
            answer_key = _application_answer_key(label, answers)
            answer = _configured_answer(answers, answer_key).casefold()
            if answer in {"yes", "true", "agree", "i agree"}:
                agent.click(field)
                print(f"[apply] Answered application question: {label}")
            elif answer not in {"no", "false", "do not agree", "disagree"}:
                if required:
                    print(
                        "[apply] Required answer not configured: "
                        f"{label or name or field.tag_name}"
                    )
                    return False
            elif required:
                print(
                    f"[apply] Required checkbox conflicts with configured "
                    f"answer for {label}: {answer!r}"
                )
                return False
            continue

        if field_type == "radio" and name:
            if name in handled_radio_groups:
                continue
            handled_radio_groups.add(name)
            group = [
                item for item in fields
                if (item.get_attribute("type") or "").casefold() == "radio"
                and item.get_attribute("name") == name
            ]
            if any(item.is_selected() for item in group):
                continue
            group_required = any(
                item.get_attribute("required") is not None
                or (item.get_attribute("aria-required") or "").casefold() == "true"
                for item in group
            )
            label = " ".join(_application_field_label(driver, item) for item in group)
            answer_key = _application_answer_key(label, answers)
            answer = _configured_answer(answers, answer_key)
            if not answer:
                if group_required:
                    print(
                        "[apply] Required answer not configured: "
                        f"{label or name}"
                    )
                    return False
                continue
            option = _match_answer_option(
                group, answer, lambda item: _application_option_label(driver, item)
            )
            if option is None:
                if group_required:
                    print(
                        "[apply] No radio option matches configured answer "
                        f"for {label or name}: {answer!r}"
                    )
                    return False
                continue
            agent.click(option)
            print(f"[apply] Answered application question: {label}")
            continue

        value = (field.get_attribute("value") or "").strip()
        if field.tag_name.casefold() == "select":
            try:
                selected = Select(field).first_selected_option
                value = (selected.get_attribute("value") or "").strip()
                if (selected.text or "").strip().casefold() in {
                    "select",
                    "choose",
                    "please select",
                    "select an option",
                }:
                    value = ""
            except Exception:
                value = ""
        if value:
            continue
        label = _application_field_label(driver, field)
        answer_key = _application_answer_key(label, answers)
        answer = _configured_answer(answers, answer_key)
        if not answer:
            if not required:
                continue
            print(
                "[apply] Required answer not configured: "
                f"{label or name or field.tag_name}"
            )
            return False

        if field.tag_name.casefold() == "select":
            select = Select(field)
            option = _match_answer_option(
                select.options, answer, lambda item: item.text
            )
            if option is None:
                if required:
                    print(
                        f"[apply] No option matches configured answer for "
                        f"{label}: {answer!r}"
                    )
                    return False
                continue
            select.select_by_visible_text(option.text)
        else:
            field_type = (field.get_attribute("type") or "").casefold()
            if field_type == "number":
                match = re.fullmatch(
                    r"\s*(\d+(?:\.\d+)?)\s*(?:years?|months?)?\s*",
                    answer,
                    flags=re.IGNORECASE,
                )
                if not match:
                    if required:
                        print(
                            f"[apply] Configured answer is not numeric for "
                            f"{label}: {answer!r}"
                        )
                        return False
                    continue
                answer = match.group(1)
            field.send_keys(answer)
        print(f"[apply] Answered application question: {label}")

    return True


def _load_application_answers() -> dict:
    try:
        with open(Config.APPLICATION_ANSWERS_FILE, encoding="utf-8") as answers_file:
            answers = json.load(answers_file)
    except FileNotFoundError as exc:
        raise RuntimeError(
            "Application answer profile is missing. Copy "
            "'application_answers.example.json' to 'application_answers.json' "
            "and fill in your truthful answers."
        ) from exc
    except (OSError, json.JSONDecodeError) as exc:
        raise RuntimeError(
            f"Could not read application answer profile "
            f"{Config.APPLICATION_ANSWERS_FILE!r}."
        ) from exc

    if not isinstance(answers, dict):
        raise RuntimeError("Application answer profile must be a JSON object.")
    if not str(answers.get("total_experience") or "").strip():
        answers["total_experience"] = f"{Config.EXPERIENCE_YEARS} years"
    return answers


def _configured_answer(answers: dict, answer_key):
    if not answer_key:
        return ""
    if answer_key.startswith("tool_experience."):
        tools = answers.get("tool_experience") or {}
        if not isinstance(tools, dict):
            return ""
        return str(tools.get(answer_key.split(".", 1)[1]) or "").strip()
    return str(answers.get(answer_key) or "").strip()


def _application_answer_key(label: str, answers: dict):
    normalized = " ".join(label.casefold().split())
    if not normalized:
        return None

    if re.search(r"\b(?:sponsorship|visa sponsorship|sponsor(?:ship)?)\b", normalized):
        return "sponsorship"
    if re.search(
        r"\b(?:work authorization|authorized to work|right to work|legally "
        r"eligible to work|work permit|visa status|citizenship)\b",
        normalized,
    ):
        return "work_authorization"
    if re.search(
        r"\b(?:notice period|available to join|availability to join|"
        r"when can you join|when can you start|how soon can you join|"
        r"how soon can you start|joining time|time to join|earliest start date)\b",
        normalized,
    ):
        return "notice_period"
    if re.search(
        r"\b(?:expected|expectation|desired)\b.*\b(?:salary|ctc|compensation|pay)\b"
        r"|\b(?:salary|ctc|compensation|pay)\b.*\b(?:expected|expectation|desired)\b",
        normalized,
    ):
        return "expected_salary"
    if re.search(
        r"\b(?:current|present|existing)\b.*\b(?:salary|ctc|compensation|pay)\b"
        r"|\b(?:salary|ctc|compensation|pay)\b.*\b(?:current|present|existing)\b",
        normalized,
    ):
        return "current_salary"
    if re.search(
        r"\b(?:relocat(?:e|ion)|willing to move|open to move)\b",
        normalized,
    ):
        return "relocation"
    tools = answers.get("tool_experience") or {}
    if isinstance(tools, dict):
        for tool in sorted(tools, key=len, reverse=True):
            tool_name = str(tool).strip().casefold()
            if (
                tool_name
                and re.search(rf"(?<!\w){re.escape(tool_name)}(?!\w)", normalized)
                and re.search(
                    r"\b(?:experience|years?|proficien|skill)\b", normalized
                )
            ):
                return f"tool_experience.{tool_name}"

    if re.search(
        r"\b(?:current|present)\s+(?:city|location|residence)\b"
        r"|\bwhere are you (?:currently )?located\b|\bcurrent location\b"
        r"|\bwhere are you based\b|\bcity of residence\b",
        normalized,
    ):
        return "current_location"
    if re.search(r"\brelevant\b.*\bexperience\b", normalized):
        return "relevant_experience"

    if _is_overall_experience_question(normalized):
        return "total_experience"
    return None


def _match_answer_option(options, answer: str, text_getter):
    normalized_answer = " ".join(answer.casefold().split())
    for option in options:
        option_text = " ".join(str(text_getter(option) or "").casefold().split())
        option_value = " ".join(
            str(option.get_attribute("value") or "").casefold().split()
        )
        if (
            normalized_answer in {option_text, option_value}
            or option_text.endswith(f" {normalized_answer}")
        ):
            return option
    return None


def _application_field_label(driver, field) -> str:
    label_parts = [
        field.get_attribute("aria-label") or "",
        field.get_attribute("placeholder") or "",
        field.get_attribute("name") or "",
    ]
    labelled_by = field.get_attribute("aria-labelledby") or ""
    for label_id in labelled_by.split():
        try:
            element = driver.find_element(By.ID, label_id)
            label_parts.append(element.text or "")
        except Exception:
            continue

    field_id = field.get_attribute("id") or ""
    if field_id:
        try:
            labels = driver.find_elements(
                By.XPATH, f"//label[@for={_xpath_literal(field_id)}]"
            )
            label_parts.extend(label.text or "" for label in labels)
        except Exception:
            pass
    try:
        wrapping_label = field.find_element(By.XPATH, "./ancestor::label[1]")
        label_parts.append(wrapping_label.text or "")
    except Exception:
        pass
    try:
        legend = field.find_element(
            By.XPATH, "./ancestor::fieldset[1]/legend"
        )
        label_parts.append(legend.text or "")
    except Exception:
        pass

    return " ".join(" ".join(part.split()) for part in label_parts if part).strip()


def _application_option_label(driver, field) -> str:
    label_parts = [
        field.get_attribute("aria-label") or "",
        field.get_attribute("title") or "",
        field.get_attribute("value") or "",
    ]
    field_id = field.get_attribute("id") or ""
    if field_id:
        try:
            labels = driver.find_elements(
                By.XPATH, f"//label[@for={_xpath_literal(field_id)}]"
            )
            label_parts.extend(label.text or "" for label in labels)
        except Exception:
            pass
    try:
        label = field.find_element(By.XPATH, "./ancestor::label[1]")
        label_parts.append(label.text or "")
    except Exception:
        pass
    return " ".join(" ".join(part.split()) for part in label_parts if part).strip()


def _is_overall_experience_question(label: str) -> bool:
    normalized = " ".join(label.casefold().split())
    if re.search(r"\b(?:in|with)\s+[a-z]", normalized):
        return False
    return bool(
        re.search(
            r"\b(?:total|overall|relevant)\s+(?:work\s+)?experience\b"
            r"|\b(?:total|overall|relevant)\s+years?\s+of\s+experience\b"
            r"|\byears?\s+of\s+(?:total|overall|relevant|work)\s+experience\b"
            r"|\byears?\s+of\s+experience\b"
            r"|\byears?\s+experience\b",
            normalized,
        )
    )


def _xpath_literal(value: str) -> str:
    if "'" not in value:
        return f"'{value}'"
    if '"' not in value:
        return f'"{value}"'
    pieces = value.split("'")
    return "concat(" + ", \"'\", ".join(
        f"'{piece}'" for piece in pieces
    ) + ")"


def _between_apply_delay() -> float:
    r = random.random()
    if r < 0.70:
        return random.uniform(8.0, 18.0)
    elif r < 0.92:
        return random.uniform(18.0, 35.0)
    else:
        return random.uniform(45.0, 75.0)


def _card_already_applied(card) -> bool:
    try:
        txt = (card.text or "").lower()
        return "applied" in txt and "not applied" not in txt
    except Exception:
        return False


# ---------------------------------------------------------------------------
# Tab / navigation
# ---------------------------------------------------------------------------

def _open_in_new_tab(driver, link):
    main_handle = driver.current_window_handle
    if not _is_naukri_url(link):
        return False

    try:
        driver.switch_to.new_window("tab")
        driver.get(link)
        return True
    except Exception:
        try:
            if driver.current_window_handle != main_handle:
                driver.close()
                driver.switch_to.window(main_handle)
        except Exception:
            pass
        return False


def _back_or_close(driver, agent, main_handle, used_new_tab):
    time.sleep(random.uniform(0.5, 1.5))
    try:
        if used_new_tab:
            if len(driver.window_handles) > 1:
                driver.close()
            driver.switch_to.window(main_handle)
        else:
            driver.back()
            time.sleep(random.uniform(1.5, 3.0))
    except Exception:
        try:
            driver.switch_to.window(main_handle)
        except Exception:
            pass


# ---------------------------------------------------------------------------
# Element helpers
# ---------------------------------------------------------------------------

def _safe_text(parent, css):
    try:
        return parent.find_element(By.CSS_SELECTOR, css).text.strip()
    except Exception:
        return ""


def _safe_attr(parent, css, attr):
    try:
        return parent.find_element(By.CSS_SELECTOR, css).get_attribute(attr) or ""
    except Exception:
        return ""


def _find_apply_button(driver):
    selector = "//*[self::button or self::a or @role='button']"
    try:
        for el in driver.find_elements(By.XPATH, selector):
            if not el.is_displayed() or not el.is_enabled():
                continue
            txt = " ".join((el.text or "").split()).casefold()
            if txt not in {"apply", "apply now", "apply on naukri"}:
                continue

            destination = (
                el.get_attribute("href")
                or el.get_attribute("data-href")
                or el.get_attribute("data-url")
                or ""
            ).strip()
            if not destination or _is_naukri_url(destination, driver.current_url):
                return el
    except Exception:
        return None
    return None


def _record_application(job: dict, status: str) -> None:
    tracker_path = Config.APPLICATION_TRACKER_FILE
    columns = [
        "applied_at",
        "company",
        "role",
        "salary",
        "job_link",
        "applied_status",
    ]
    row = {
        "applied_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "company": str(job.get("company") or "").strip(),
        "role": str(job.get("title") or "").strip(),
        "salary": str(job.get("salary") or "").strip(),
        "job_link": str(job.get("link") or "").strip(),
        "applied_status": status,
    }
    try:
        write_header = (
            not os.path.exists(tracker_path) or os.path.getsize(tracker_path) == 0
        )
        with open(tracker_path, "a", newline="", encoding="utf-8") as tracker_file:
            writer = csv.DictWriter(tracker_file, fieldnames=columns)
            if write_header:
                writer.writeheader()
            writer.writerow(row)
    except OSError as exc:
        raise RuntimeError(
            f"Could not record application status in {tracker_path!r}."
        ) from exc


def _is_data_analyst_role(title: str) -> bool:
    return bool(
        re.search(
            r"\bdata[\s-]+(?:analyst|analysis)\b",
            title,
            flags=re.IGNORECASE,
        )
    )


def _requires_external_application(driver) -> bool:
    try:
        page_text = driver.find_element(By.TAG_NAME, "body").text.casefold()
    except Exception:
        return True

    external_markers = (
        "apply on company website",
        "apply on the company website",
        "apply via company website",
        "apply through company website",
        "apply on company site",
        "apply on employer website",
        "apply on the employer website",
        "apply via employer website",
        "apply on external site",
        "company career site",
        "company careers page",
        "external application",
    )
    if any(marker in page_text for marker in external_markers):
        return True

    try:
        controls = driver.find_elements(
            By.XPATH,
            "//*[self::button or self::a or @role='button']",
        )
        for control in controls:
            if not control.is_displayed():
                continue
            label = " ".join((control.text or "").split()).casefold()
            if "apply" not in label:
                continue
            destination = (
                control.get_attribute("href")
                or control.get_attribute("data-href")
                or control.get_attribute("data-url")
                or ""
            ).strip()
            if destination and not _is_naukri_url(destination, driver.current_url):
                return True
    except Exception:
        return True
    return False


def _detect_apply_result(driver, timeout: float = 12.0) -> str:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if not _is_naukri_url(driver.current_url):
            return "external"

        try:
            page = driver.find_element(By.TAG_NAME, "body").text.casefold()
        except Exception:
            page = ""

        if any(marker in page for marker in (
            "already applied",
            "already been applied",
            "you have applied for this job",
        )):
            return "already"

        if any(marker in page for marker in (
            "application submitted",
            "successfully applied",
            "your application has been submitted",
            "application has been sent",
            "you have successfully applied",
        )):
            return "applied"

        try:
            applied_buttons = driver.find_elements(
                By.XPATH,
                "//*[self::button or self::a or @role='button']"
                "[normalize-space()='Applied']",
            )
            if any(button.is_displayed() for button in applied_buttons):
                return "applied"
        except Exception:
            pass
        time.sleep(0.5)

    return "unknown"


def _is_naukri_url(url: str, base_url: str = "https://www.naukri.com/") -> bool:
    resolved_url = urljoin(base_url, url)
    host = (urlsplit(resolved_url).hostname or "").casefold()
    return host == "naukri.com" or host.endswith(".naukri.com")