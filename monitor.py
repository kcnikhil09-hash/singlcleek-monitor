
import asyncio
import random
from playwright.async_api import async_playwright, TimeoutError

URL = "https://singlcleek.online"
TOTAL_CYCLES = 1000000

async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False)

        for cycle in range(1, TOTAL_CYCLES + 1):
            page = await browser.new_page()

            try:
                print(f"Cycle {cycle}/{TOTAL_CYCLES}: Opening website")

                await page.goto(
                    URL,
                    wait_until="domcontentloaded",
                    timeout=60000
                )

                await page.wait_for_timeout(
                    random.randint(3000, 5000)
                )

                button = page.locator("#monetize-btn")
                await button.wait_for(
                    state="visible",
                    timeout=40000
                )

                await button.click()
                print("Continue to Content clicked once.")

            except TimeoutError:
                print("Page or button timed out.")
            except Exception as error:
                print(f"Error: {error}")

            finally:
                await page.close()
                print("Tab closed.")

            await asyncio.sleep(2)

        await browser.close()

asyncio.run(main())
