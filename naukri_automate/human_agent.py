"""
HumanAgent — wraps a Selenium driver with genuinely human-like behaviors.
"""
import random
import time

from selenium.webdriver.common.action_chains import ActionChains
from selenium.webdriver.common.keys import Keys


# ---- Probabilities ----
P_HESITATION        = 0.06
P_THINKING_PAUSE    = 0.10
P_SCROLL_BACK       = 0.35


def _char_delay() -> float:
    r = random.random()
    if r < 0.05:
        return random.uniform(0.025, 0.06)
    if r < 0.80:
        return random.uniform(0.07, 0.16)
    if r < 0.95:
        return random.uniform(0.16, 0.30)
    return random.uniform(0.30, 0.55)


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

    def natural_pause(self):
        r = random.random()
        if r < 0.30:
            time.sleep(random.uniform(2.5, 6.0))
        elif r < 0.65:
            time.sleep(random.uniform(0.8, 2.0))
        else:
            time.sleep(random.uniform(0.2, 0.6))

    def idle_look_away(self, seconds=None):
        time.sleep(seconds or random.uniform(3.0, 8.0))

    # ---------- Mouse ----------
    def move_to(self, element):
        ActionChains(self.driver).move_to_element(element).perform()
        self.micro_pause()

    def hover(self, element):
        self.move_to(element)
        time.sleep(random.uniform(0.2, 0.7))

    # ---------- Click ----------
    def click(self, element):
        ActionChains(self.driver).move_to_element(element).pause(
            random.uniform(0.1, 0.3)
        ).click().perform()
        self.wait(0.3, 0.9)

    # ---------- Typing engine ----------
    def type_into(self, element, text: str, fast: bool = False):
        self.click(element)
        self.micro_pause()

        words = text.split(" ")
        for wi, word in enumerate(words):
            for ci, ch in enumerate(word):
                self._send_key(element, ch)

                if fast:
                    time.sleep(random.uniform(0.045, 0.10))
                else:
                    time.sleep(_char_delay())

                if random.random() < P_HESITATION and 0 < ci < len(word) - 1:
                    time.sleep(random.uniform(0.25, 0.65))

            if wi < len(words) - 1:
                self._send_key(element, " ")
                if random.random() < P_THINKING_PAUSE:
                    self.thinking_pause()
                else:
                    time.sleep(random.uniform(0.10, 0.35))

        self.wait(0.25, 0.6)

    def _send_key(self, element, key):
        try:
            element.send_keys(key)
        except Exception:
            try:
                ActionChains(self.driver).send_keys(key).perform()
            except Exception:
                pass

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
        try:
            self.driver.execute_script(
                "arguments[0].scrollIntoView({behavior:'smooth', block:'center'});",
                element,
            )
        except Exception:
            pass
        time.sleep(random.uniform(0.8, 1.6))

    # ---------- Passive ----------
    def idle(self, seconds=None):
        seconds = seconds or random.uniform(2.0, 5.0)
        time.sleep(seconds)

    def read_page(self):
        self.read_pause(1.2, 2.5)
        self.scroll_like_reading(steps=random.randint(2, 4))
        self.read_pause(0.8, 1.8)