"""
Launch real installed Chrome via undetected-chromedriver.
"""
import random
import time
from pathlib import Path

import undetected_chromedriver as uc

from config import Config
from stealth import apply_stealth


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

    if Config.PROXY_URL:
        options.add_argument(f"--proxy-server={Config.PROXY_URL}")

    driver = uc.Chrome(
        options=options,
        use_subprocess=True,
        version_main=None,
    )

    apply_stealth(driver)
    time.sleep(random.uniform(1.5, 3.0))
    return driver