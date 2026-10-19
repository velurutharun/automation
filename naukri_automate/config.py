"""
Central configuration: reads .env, defines selectors & timing.
"""
import os
from dotenv import load_dotenv

load_dotenv()


class Config:
    # ---------- Credentials (from .env) ----------
    EMAIL = os.getenv("NAUKRI_EMAIL", "").strip()
    PASSWORD = os.getenv("NAUKRI_PASSWORD", "").strip()

    # ---------- Proxy ----------
    PROXY_URL = os.getenv("PROXY_URL", "").strip() or None

    # ---------- Browser ----------
    HEADLESS = False
    PROFILE_DIR = "naukri_chrome_profile"

    # ---------- URLs ----------
    HOME_URL = "https://www.naukri.com/"
    LOGIN_URL = "https://www.naukri.com/nlogin/login"

    # ---------- Selectors ----------
    SEL_EMAIL_INPUT    = "input[placeholder='Enter Email ID / Username']"
    SEL_PASSWORD_INPUT = "input[placeholder='Enter Password']"
    SEL_LOGIN_BUTTON   = "//button[normalize-space()='Login']"

    SEL_JOB_CARD       = "div.srp-jobtuple-wrapper, article.jobTuple"
    SEL_JOB_TITLE      = "a.title"
    SEL_JOB_COMPANY    = "a.comp-name"
    SEL_JOB_LOCATION   = "span.locWdth"
    SEL_JOB_EXPERIENCE = "span.expwdth"
    SEL_JOB_SALARY     = "span.sal"
    SEL_JOB_POSTED     = "span.job-post-day"

    # ---------- Timeouts ----------
    PAGE_LOAD_TIMEOUT    = 30
    ELEMENT_WAIT_TIMEOUT = 15