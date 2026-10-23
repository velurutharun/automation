"""
Central configuration: reads .env, defines selectors & timing.
"""
import os
from dotenv import load_dotenv

load_dotenv()


class Config:
    # ---------- Credentials ----------
    EMAIL = os.getenv("NAUKRI_EMAIL", "").strip()
    PASSWORD = os.getenv("NAUKRI_PASSWORD", "").strip()

    # ---------- Proxy ----------
    PROXY_URL = os.getenv("PROXY_URL", "").strip() or None

    # ---------- Browser ----------
    HEADLESS = False
    PROFILE_DIR = "naukri_chrome_profile"
    EXPERIENCE_YEARS = 3
    APPLICATION_TRACKER_FILE = os.path.join(
        os.path.dirname(__file__), "application_tracker.csv"
    )
    APPLICATION_ANSWERS_FILE = os.path.join(
        os.path.dirname(__file__), "application_answers.json"
    )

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

    # Search box selectors (tried in order)
    SEL_KEYWORD_BOX = [
        "input[placeholder*='Enter keyword / designation / companies' i]",
        "input[aria-label*='Enter keyword' i]",
        "input[placeholder*='Search jobs here' i]",
        "input[aria-label*='Search jobs' i]",
        "input.suggestor-input",
        "input#qsb-keyword-sugg",
        "input[placeholder='Enter skills / designations / companies']",
        "input[placeholder*='Skills']",
        "input[placeholder*='Designation']",
        "input[placeholder*='Search']",
    ]
    SEL_LOCATION_BOX = [
        "input#qsb-location-sugg",
        "input[placeholder*='Location']",
        "input[placeholder*='location']",
    ]
    SEL_EXPERIENCE_BOX = [
        ".nI-gNb-search-bar input#experienceDD",
        "input#experienceDD",
        "input[placeholder='Select experience']",
    ]
    SEL_SEARCH_BUTTON = [
        ".nI-gNb-search-bar .qsbSubmit",
        "button.qsbSubmit",
        ".qsbSubmit",
    ]

    # ---------- Timeouts ----------
    PAGE_LOAD_TIMEOUT    = 30
    ELEMENT_WAIT_TIMEOUT = 15

    # ---------- Freshness filter ("Last 1 day") ----------
    SEL_FRESHNESS_BUTTON = "button#filter-freshness"
    SEL_FRESHNESS_LAST_1_DAY_OPTION = (
        "[data-filter-id='freshness'] a[data-id='filter-freshness-1']"
    )
    SEL_FRESHNESS_FILTER_LAST_1_DAY = [
        "//a[@data-id='filter-freshness-1']",
        "//span[normalize-space()='Last 1 day']",
        "//label[contains(., 'Last 1 day')]",
        "//a[normalize-space()='Last 1 day']",
        "//div[contains(@class,'filter')]//span[contains(text(),'1 day')]",
    ]
    SEL_FILTER_APPLY_BUTTON = [
        "//button[normalize-space()='Apply']",
        "//button[contains(., 'Apply')]",
    ]


# All data-analyst-related job titles for the search (comma-joined in main.py)
DATA_ANALYST_KEYWORDS = [
    "Data Analyst",
    "Business Analyst",
    "BI Analyst",
    "Business Intelligence Analyst",
    "Product Analyst",
    "Reporting Analyst",
    "Marketing Analyst",
    "Operations Analyst",
    "Financial Analyst",
    "Risk Analyst",
    "Fraud Analyst",
    "Healthcare Analyst",
    "Technical Analyst",
    "Decision Support Analyst",
    "Power BI Developer",
    "Tableau Developer",
    "MIS Executive",
    "Analytics Consultant",
    "Data Consultant",
    "Insight Analyst",
]