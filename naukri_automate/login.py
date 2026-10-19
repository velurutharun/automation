"""
Naukri login logic:
  - If already logged in  ->  skip, return True
  - If not logged in      ->  log in, then return True
"""
import time

from selenium.common.exceptions import TimeoutException
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

from config import Config
from human_agent import HumanAgent


# --- Candidate selectors (tries multiple in case Naukri changes UI) ---
EMAIL_SELECTORS = [
    "input[placeholder='Enter Email ID / Username']",
    "input#usernameField",
    "input[type='text'][placeholder*='Email']",
    "input[type='text'][placeholder*='Username']",
]

PASSWORD_SELECTORS = [
    "input[placeholder='Enter Password']",
    "input#passwordField",
    "input[type='password']",
]

LOGIN_BUTTON_SELECTORS = [
    (By.XPATH, "//button[normalize-space()='Login']"),
    (By.XPATH, "//button[contains(., 'Login')]"),
    (By.CSS_SELECTOR, "button[type='submit']"),
]


# ---------------------------------------------------------------------------
# PUBLIC ENTRY POINT
# ---------------------------------------------------------------------------
def ensure_logged_in(driver) -> bool:
    """
    Guarantees that the driver ends up on a logged-in session.
    Returns True on success, False on failure.
    """
    agent = HumanAgent(driver)

    print("[login] Opening Naukri homepage...")
    driver.get("https://www.naukri.com/")
    agent.read_pause(2.0, 4.0)

    # ---- 1. Are we already logged in? ----
    if _is_logged_in(driver):
        print("[login] ✅ Already logged in — skipping login.")
        agent.idle(random_uniform := __import__("random").uniform(1.5, 3.0))
        return True

    # ---- 2. Not logged in — perform login ----
    print("[login] ❌ Not logged in — starting login flow.")

    # Navigate to dedicated login page
    driver.get("https://www.naukri.com/nlogin/login")
    try:
        WebDriverWait(driver, 15).until(
            EC.presence_of_element_located((By.TAG_NAME, "input"))
        )
    except TimeoutException:
        print("[login] Login page did not render in 15s.")

    agent.read_pause(1.5, 3.0)

    # ---- 2a. Find email field ----
    email_box, email_sel = _find_first(driver, EMAIL_SELECTORS)
    if not email_box:
        print("[login] ❌ Email field not found. Dumping inputs:")
        _dump_inputs(driver)
        return False
    print(f"[login] Email field found: {email_sel}")

    # ---- 2b. Find password field ----
    pwd_box, pwd_sel = _find_first(driver, PASSWORD_SELECTORS)
    if not pwd_box:
        print("[login] ❌ Password field not found.")
        return False
    print(f"[login] Password field found: {pwd_sel}")

    if not Config.EMAIL or not Config.PASSWORD:
        raise ValueError("Set NAUKRI_EMAIL / NAUKRI_PASSWORD in .env")

    # ---- 2c. Type credentials ----
    print(f"[login] Typing email: {Config.EMAIL}")
    agent.scroll_to_element(email_box)
    agent.hover(email_box)
    agent.type_into(email_box, Config.EMAIL)

    print("[login] Typing password...")
    agent.hover(pwd_box)
    agent.type_into(pwd_box, Config.PASSWORD)

    # ---- 2d. Click Login button ----
    login_btn = _find_button(driver, LOGIN_BUTTON_SELECTORS)
    if not login_btn:
        print("[login] ❌ Login button not found.")
        return False

    agent.scroll_to_element(login_btn)
    agent.hover(login_btn)
    agent.thinking_pause()
    print("[login] Clicking Login...")
    agent.click(login_btn)

    # ---- 2e. Wait for dashboard ----
    print("[login] Waiting for dashboard redirect...")
    try:
        WebDriverWait(driver, 25).until(
            lambda d: _is_logged_in(d)
        )
        print("[login] ✅ Login successful.")
        return True
    except TimeoutException:
        print("[login] ⚠️ Login may require OTP / captcha.")
        input("[login] Complete login manually in Chrome, then press Enter here: ")
        return _is_logged_in(driver)


# ---------------------------------------------------------------------------
# HELPERS
# ---------------------------------------------------------------------------
def _is_logged_in(driver) -> bool:
    """
    Detect logged-in state via presence of common dashboard elements.
    Also acts as a fallback: if the URL clearly isn't a login page, treat
    it as logged in only if we find at least one strong marker.
    """
    # Strong markers — these ONLY appear when logged in
    strong_markers = [
        "//div[contains(@class,'nI-gNb-drawer')]",
        "//a[contains(@href,'/mnjuser/profile')]",
        "//a[contains(@href,'/mnjuser/homepage')]",
        "//a[contains(@href,'/mnjuser/recommendedjobs')]",
        "//img[contains(@class,'nI-gNb-icon-img')]",
    ]
    for xp in strong_markers:
        try:
            el = driver.find_element(By.XPATH, xp)
            if el.is_displayed():
                return True
        except Exception:
            continue
    return False


def _find_first(driver, selectors, timeout: float = 15.0):
    """Try each selector until one returns a visible, enabled element."""
    end = time.time() + timeout
    while time.time() < end:
        for sel in selectors:
            try:
                els = driver.find_elements(By.CSS_SELECTOR, sel)
                for el in els:
                    if el.is_displayed() and el.is_enabled():
                        return el, sel
            except Exception:
                continue
        time.sleep(0.4)
    return None, None


def _find_button(driver, selectors, timeout: float = 10.0):
    """Same as _find_first but for (By, selector) tuples."""
    end = time.time() + timeout
    while time.time() < end:
        for by, sel in selectors:
            try:
                els = driver.find_elements(by, sel)
                for el in els:
                    if el.is_displayed() and el.is_enabled():
                        return el
            except Exception:
                continue
        time.sleep(0.4)
    return None


def _dump_inputs(driver):
    """Print every <input> on the page — helps debug selector issues."""
    print("[login] --- All <input> fields on page ---")
    try:
        for i, inp in enumerate(driver.find_elements(By.TAG_NAME, "input")):
            try:
                print(f"  [{i}] placeholder={inp.get_attribute('placeholder')!r} "
                      f"name={inp.get_attribute('name')!r} "
                      f"type={inp.get_attribute('type')!r} "
                      f"id={inp.get_attribute('id')!r}")
            except Exception:
                pass
    except Exception:
        print("  (failed to enumerate)")


# Backward-compatible alias
login = ensure_logged_in