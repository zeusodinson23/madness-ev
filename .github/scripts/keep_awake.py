"""
Visit the live MadnessEV demo in a headless browser so Streamlit Community Cloud
sees real traffic, and click the wake button if the app has gone to sleep.

Exits with an error if the EV Scanner page does not load, so a failed run shows
up in GitHub Actions (and in your email) instead of failing silently.
"""

import re
import sys
import time

from playwright.sync_api import sync_playwright

APP_URL = "https://madness-ev.streamlit.app"
WAKE_BUTTON = re.compile(r"get this app back up", re.IGNORECASE)
READY_HEADING = "EV Scanner"
TIMEOUT_SECONDS = 6 * 60
FAILURE_SCREENSHOT = "keep-awake-failure.png"


def app_loaded(page):
    # The app runs in an iframe whose address changes after a wake, so check every frame.
    for frame in page.frames:
        try:
            heading = frame.get_by_role("heading", name=READY_HEADING)
            if heading.count() > 0 and heading.first.is_visible():
                return True
        except Exception:
            # A frame can detach mid-check while the app reloads; try again next loop.
            continue
    return False


def main():
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": 1440, "height": 900})
        page.goto(APP_URL, wait_until="domcontentloaded", timeout=120_000)

        wake_button = page.get_by_role("button", name=WAKE_BUTTON)

        clicked = False
        deadline = time.time() + TIMEOUT_SECONDS
        while time.time() < deadline:
            if app_loaded(page):
                status = "woke from sleep" if clicked else "already awake"
                print(f"OK: EV Scanner loaded ({status}).")
                browser.close()
                return 0
            if not clicked and wake_button.count() and wake_button.first.is_visible():
                print("App was asleep. Clicking the wake button.")
                wake_button.first.click()
                clicked = True
            time.sleep(5)

        page.screenshot(path=FAILURE_SCREENSHOT, full_page=True)
        print(f"FAILED: EV Scanner did not load within {TIMEOUT_SECONDS // 60} minutes.")
        browser.close()
        return 1


if __name__ == "__main__":
    sys.exit(main())
