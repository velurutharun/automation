"""
One-shot diagnostic — prints what Naukri actually shows and
whether the login fields are found.
"""
import time

from selenium.webdriver.common.by import By

from browser import build_driver


def main():
    d = build_driver()

    print("\n[diag] Navigating to Naukri login page...")
    d.get("https://www.naukri.com/nlogin/login")
    time.sleep(6)

    print("URL:  ", d.current_url)
    print("TITLE:", d.title)
    print("-" * 60)

    email_boxes = d.find_elements(
        By.CSS_SELECTOR, "input[placeholder='Enter Email ID / Username']"
    )
    pwd_boxes = d.find_elements(By.CSS_SELECTOR, "input[type='password']")
    login_btns = d.find_elements(By.XPATH, "//button[normalize-space()='Login']")

    print(f"Email box (old selector): {len(email_boxes)} found")
    print(f"Password box found:       {len(pwd_boxes)} found")
    print(f"Login button found:       {len(login_btns)} found")
    print("-" * 60)

    print("All <input> elements on the page:")
    all_inputs = d.find_elements(By.TAG_NAME, "input")
    if not all_inputs:
        print("  (none)")
    for i, inp in enumerate(all_inputs):
        try:
            ph = inp.get_attribute("placeholder") or ""
            nm = inp.get_attribute("name") or ""
            tp = inp.get_attribute("type") or ""
            idd = inp.get_attribute("id") or ""
            print(f"  [{i}] placeholder={ph!r} name={nm!r} type={tp!r} id={idd!r}")
        except Exception as e:
            print(f"  [{i}] error reading: {e}")

    print("-" * 60)
    print("All <button> elements on the page:")
    all_buttons = d.find_elements(By.TAG_NAME, "button")
    if not all_buttons:
        print("  (none)")
    for i, btn in enumerate(all_buttons):
        try:
            txt = (btn.text or "").strip().replace("\n", " ")
            print(f"  [{i}] {txt!r}")
        except Exception as e:
            print(f"  [{i}] error reading: {e}")

    print("-" * 60)
    input("Press Enter here to close Chrome...")
    d.quit()


if __name__ == "__main__":
    main()