
import asyncio
from playwright.async_api import async_playwright, TimeoutError

URL = "https://singlcleek.online"

async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page()

        try:
            print("Opening website...")

            response = await page.goto(
                URL,
                wait_until="domcontentloaded",
                timeout=60000
            )

            print("HTTP status:", response.status if response else "Unknown")

            button = page.locator("#monetize-btn")

            await button.wait_for(
                state="visible",
                timeout=40000
            )

            print("SUCCESS: Continue to Content is visible.")

        except TimeoutError:
            print("ERROR: Website or button timed out.")
            raise

        finally:
            await browser.close()
            print("Browser closed.")

if __name__ == "__main__":
    asyncio.run(main())
