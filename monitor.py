import asyncio
from playwright.async_api import async_playwright, TimeoutError as PlaywrightTimeoutError

URL = "https://singlcleek.online"

async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page()
        try:
            response = await page.goto(URL, wait_until="domcontentloaded", timeout=60000)
            status = response.status if response else "unknown"
            print(f"HTTP status: {status}")
            if response and response.status >= 400:
                raise RuntimeError(f"Website returned HTTP {response.status}")

            button = page.locator("#monetize-btn")
            await button.wait_for(state="visible", timeout=30000)
            if not await button.is_enabled():
                raise RuntimeError("#monetize-btn is visible but disabled")

            print("PASS: Continue to Content link is visible and enabled.")
            print("No click was performed; this monitor does not generate monetization events.")
        except PlaywrightTimeoutError as exc:
            print(f"FAIL: Website or button timed out: {exc}")
            raise
        finally:
            await browser.close()

if __name__ == "__main__":
    asyncio.run(main())
