import asyncio
import os
from pathlib import Path

from playwright.async_api import async_playwright

URL = os.getenv("SITE_URL", "https://www.singlcleek.site")
MONETIZE_BTN_SELECTOR = "a#monetize-btn"
EMAIL_INPUT_SELECTOR = "input#customer_email"
PURCHASE_BTN_SELECTOR = "button#purchaseBtn"

async def main():
    diagnostics = Path("diagnostics")
    diagnostics.mkdir(exist_ok=True)

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page()

        try:
            response = await page.goto(
                URL,
                wait_until="domcontentloaded",
                timeout=60000,
            )
            print(f"URL: {page.url}")
            print(f"HTTP status: {response.status if response else 'No response'}")
            print(f"Title: {await page.title()}")

            if response and response.status >= 400:
                raise RuntimeError(f"Website returned HTTP {response.status}")

            monetize = page.locator(MONETIZE_BTN_SELECTOR)
            await monetize.wait_for(state="visible", timeout=20000)
            print("PASS: Continue-to-content link is visible.")

            await monetize.click()

            email = page.locator(EMAIL_INPUT_SELECTOR)
            await email.wait_for(state="visible", timeout=20000)
            print("PASS: Customer email field is visible.")

            # Presence check only: never initiate a live purchase.
            purchase = page.locator(PURCHASE_BTN_SELECTOR)
            await purchase.wait_for(state="visible", timeout=20000)
            print("PASS: Purchase button is visible (not clicked).")
            print("SMOKE TEST PASSED.")
        except Exception:
            await page.screenshot(
                path=str(diagnostics / "failure.png"),
                full_page=True,
            )
            raise
        finally:
            await browser.close()

if __name__ == "__main__":
    asyncio.run(main())
