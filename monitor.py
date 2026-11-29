
import asyncio
import random
from playwright.async_api import async_playwright, TimeoutError

URL = "https://singlcleek.online"
TOTAL_CYCLES = 1000000

async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)

        try:
            for cycle in range(1, TOTAL_CYCLES + 1):
                page = await browser.new_page()

                try:
                    print(f"Cycle {cycle}/{TOTAL_CYCLES}: Opening website")

                    response = await page.goto(
                        URL,
                        wait_until="domcontentloaded",
                        timeout=60000
                    )

                    print(f"HTTP status: {response.status if response else 'Unknown'}")

                    await page.wait_for_timeout(
                        random.randint(3000, 5000)
                    )

                    button = page.locator("#monetize-btn")
                    await button.wait_for(
                        state="visible",
                        timeout=40000
                    )

                    if await button.is_enabled():
                        print("Continue to Content button is visible and enabled.")
                    else:
                        print("Continue to Content button is disabled.")

                except TimeoutError:
                    print("Page or button timed out.")
                except Exception as error:
                    print(f"Error: {error}")

                finally:
                    await page.close()
                    print("Tab closed.")

                await asyncio.sleep(2)

        finally:
            await browser.close()

asyncio.run(main())
