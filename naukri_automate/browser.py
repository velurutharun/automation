"""
Launch real installed Chrome via undetected-chromedriver.
"""
import random
import re
import time
from pathlib import Path

import undetected_chromedriver as uc

from config import Config
from stealth import apply_stealth


def _installed_chrome_major_version():
    """Read the installed Chrome version so UC fetches a matching driver."""
    try:
        import winreg
    except ImportError:
        return None

    registry_views = [
        getattr(winreg, "KEY_WOW64_64KEY", 0),
        getattr(winreg, "KEY_WOW64_32KEY", 0),
    ]
    roots = (winreg.HKEY_CURRENT_USER, winreg.HKEY_LOCAL_MACHINE)
    for root in roots:
        for view in registry_views:
            try:
                with winreg.OpenKey(
                    root,
                    r"SOFTWARE\Google\Chrome\BLBeacon",
                    0,
                    winreg.KEY_READ | view,
                ) as key:
                    version, _ = winreg.QueryValueEx(key, "version")
                match = re.match(r"\s*(\d+)", str(version))
                if match:
                    return int(match.group(1))
            except OSError:
                continue
    return None


def build_driver() -> uc.Chrome:
    profile = Path(Config.PROFILE_DIR).resolve()
    profile.mkdir(exist_ok=True)

    options = uc.ChromeOptions()
    options.add_argument(f"--user-data-dir={profile}")
    options.add_argument("--start-maximized")
    options.add_argument("--lang=en-IN")
    options.add_argument("--no-first-run")
    options.add_argument("--no-default-browser-check")
    options.add_argument("--disable-infobars")
    options.add_argument("--disable-blink-features=AutomationControlled")

    if Config.PROXY_URL:
        options.add_argument(f"--proxy-server={Config.PROXY_URL}")

    chrome_version = _installed_chrome_major_version()
    if chrome_version is not None:
        print(f"[browser] Detected Chrome major version {chrome_version}.")

    driver = uc.Chrome(
        options=options,
        use_subprocess=True,
        version_main=chrome_version,
    )

    apply_stealth(driver)
    time.sleep(random.uniform(1.5, 3.0))
    return driver