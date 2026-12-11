import asyncio
import os
import random
from datetime import datetime
from pathlib import Path

from playwright.async_api import async_playwright

# Configuration
URL = os.getenv("SITE_URL", "https://www.singlcleek.site")
TOTAL_CYCLES = int(os.getenv("TOTAL_CYCLES", "0"))  # 0 = unlimited cycles
DELAY_SECONDS = float(os.getenv("CYCLE_DELAY", "3.0"))
HEADLESS = os.getenv("HEADLESS", "true").lower() == "true"

# Element Selectors
MONETIZE_BTN = "a#monetize-btn"
EMAIL_INPUT = "input#customer_email"
PURCHASE_BTN = "button#purchaseBtn"

def make_email(cycle: int) -> str:
    return f"test{cycle}_{random.randint(1000, 9999)}@example.com"

async def run_cycle(context, cycle: int, diagnostics: Path) -> bool:
    page = await context.new_page()
    email_addr = make_email(cycle)

    try:
        print(f"[Cycle {cycle}] Opening {URL}...", flush=True)
        response = await page.goto(URL, wait_until="domcontentloaded", timeout=60000)
        if response and response.status >= 400:
            raise RuntimeError(f"HTTP {response.status}")

        # 1. Click Continue to Content
        await page.locator(MONETIZE_BTN).wait_for(state="visible", timeout=20000)
        await page.locator(MONETIZE_BTN).click()

        # 2. Input Customer Email
        email_box = page.locator(EMAIL_INPUT)
        await email_box.wait_for(state="visible", timeout=20000)
        await email_box.fill(email_addr)
        print(f"[Cycle {cycle}] Entered email: {email_addr}", flush=True)

        # 3. Click Purchase Button & Detect Redirect (Same Tab or New Tab)
        purchase_btn = page.locator(PURCHASE_BTN)
        await purchase_btn.wait_for(state="visible", timeout=20000)

        popup_task = asyncio.create_task(context.wait_for_event("page", timeout=25000))
        redirect_task = asyncio.create_task(
            page.wait_for_url(lambda u: "nowpayments.io" in u, timeout=25000)
        )

        await purchase_btn.click()
        print(f"[Cycle {cycle}] Clicked purchase button...", flush=True)

        done, pending = await asyncio.wait(
            [popup_task, redirect_task],
            return_when=asyncio.FIRST_COMPLETED,
        )
        for task in pending:
            task.cancel()

        checkout_url = page.url
        for task in done:
            new_tab = task.result()
            if new_tab is not None:
                await new_tab.wait_for_load_state("domcontentloaded", timeout=15000)
                checkout_url = new_tab.url
                await new_tab.close()

        if "nowpayments.io" not in checkout_url:
            raise RuntimeError(f"Unexpected URL: {checkout_url}")

        print(f"[Cycle {cycle}] PASS -> Redirected to {checkout_url}", flush=True)
        return True

    except Exception as e:
        print(f"[Cycle {cycle}] FAIL -> {e}", flush=True)
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        try:
            await page.screenshot(
                path=str(diagnostics / f"error_cycle_{cycle}_{stamp}.png"),
                full_page=True,
            )
        except Exception:
            pass
        return False

    finally:
        if not page.is_closed():
            await page.close()

async def main():
    diagnostics = Path("diagnostics")
    diagnostics.mkdir(exist_ok=True)

    passed = 0
    failed = 0
    cycle = 0

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=HEADLESS)
        context = await browser.new_context()

        try:
            while TOTAL_CYCLES == 0 or cycle < TOTAL_CYCLES:
                cycle += 1
                success = await run_cycle(context, cycle, diagnostics)
                if success:
                    passed += 1
                else:
                    failed += 1

                print(f"Summary: {passed} Passed | {failed} Failed\n", flush=True)
                await asyncio.sleep(DELAY_SECONDS)
        finally:
            await context.close()
            await browser.close()

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\nStopped by user.")
