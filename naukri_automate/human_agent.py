"""
HumanAgent — wraps a Selenium driver with human-like behaviors.
"""
import random
import time

from selenium.webdriver.common.action_chains import ActionChains
from selenium.webdriver.common.keys import Keys


P_THINKING_PAUSE    = 0.08
P_TYPO              = 0.03
P_SCROLL_BACK       = 0.35
P_DOUBLE_TAKE       = 0.10
P_READ_BEFORE_CLICK = 0.60


class HumanAgent:
    def __init__(self, driver):
        self.driver = driver

    # ---------- Pauses ----------
    def wait(self, lo=0.4, hi=1.2):
        time.sleep(random.uniform(lo, hi))

    def read_pause(self, lo=1.5, hi=4.0):
        time.sleep(random.uniform(lo, hi))

    def micro_pause(self):
        time.sleep(random.uniform(0.05, 0.20))

    def thinking_pause(self):
        time.sleep(random.uniform(0.6, 1.8))

    # ---------- Mouse ----------
    def _move_mouse_random(self):
        try:
            ActionChains(self.driver).move_by_offset(
                random.randint(-80, 80), random.randint(-80, 80)
            ).perform()
            self.micro_pause()
        except Exception:
            pass

    def move_to(self, element):
        self._move_mouse_random()
        ActionChains(self.driver).move_to_element(element).perform()
        self.micro_pause()

    def hover(self, element):
        self.move_to(element)
        time.sleep(random.uniform(0.2, 0.7))

    # ---------- Click ----------
    def click(self, element):
        self.move_to(element)
        if random.random() < P_DOUBLE_TAKE:
            self._move_mouse_random()
            self.micro_pause()
            self.move_to(element)
        if random.random() < P_READ_BEFORE_CLICK:
            self.thinking_pause()
        try:
            element.click()
        except Exception:
            self.driver.execute_script("arguments[0].click();", element)
        self.wait(0.3, 0.9)

    # ---------- Type ----------
    def type_into(self, element, text: str, fast: bool = False):
        self.click(element)
        lo, hi = (0.05, 0.12) if fast else (0.08, 0.22)

        for ch in text:
            if random.random() < P_TYPO and ch.isalpha():
                wrong = random.choice("abcdefghijklmnopqrstuvwxyz")
                element.send_keys(wrong)
                time.sleep(random.uniform(0.05, 0.15))
                element.send_keys(Keys.BACKSPACE)
                time.sleep(random.uniform(0.05, 0.15))

            element.send_keys(ch)
            time.sleep(random.uniform(lo, hi))

            if random.random() < P_THINKING_PAUSE:
                self.thinking_pause()

        self.wait(0.2, 0.5)

    # ---------- Scroll ----------
    def scroll_like_reading(self, steps: int = None):
        if steps is None:
            steps = random.randint(3, 6)
        for _ in range(steps):
            px = random.randint(180, 620)
            self.driver.execute_script(f"window.scrollBy(0, {px});")
            time.sleep(random.uniform(0.4, 1.3))
            if random.random() < P_SCROLL_BACK:
                back = random.randint(60, 220)
                self.driver.execute_script(f"window.scrollBy(0, -{back});")
                time.sleep(random.uniform(0.2, 0.6))
            if random.random() < 0.15:
                time.sleep(random.uniform(1.0, 2.5))

    def scroll_to_element(self, element):
        self.driver.execute_script(
            "arguments[0].scrollIntoView({behavior:'smooth', block:'center'});",
            element,
        )
        time.sleep(random.uniform(0.8, 1.6))

    # ---------- Passive behavior ----------
    def idle(self, seconds=None):
        seconds = seconds or random.uniform(2.0, 5.0)
        end = time.time() + seconds
        while time.time() < end:
            self._move_mouse_random()
            time.sleep(random.uniform(0.4, 1.2))

    def read_page(self):
        self.read_pause(1.2, 2.5)
        self.scroll_like_reading(steps=random.randint(2, 4))
        self.read_pause(0.8, 1.8)