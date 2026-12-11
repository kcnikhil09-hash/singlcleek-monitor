import asyncio
import os
import random
import time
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

async def wait_for_nowpayments(context, main_page, timeout: float = 25.0) -> str:
    """Ignores ad popunders and waits specifically for a nowpayments.io URL across all tabs."""
    deadline = time.monotonic() + timeout

    while time.monotonic() < deadline:
        for p in list(context.pages):
            try:
                current_url = p.url
                if "nowpayments.io" in current_url:
                    return current_url

                # Close third-party ad popunder tabs so they don't interfere
                if p != main_page and current_url not in ("", "about:blank"):
                    if "singlcleek.site" not in current_url and "nowpayments.io" not in current_url:
                        await p.close()
            except Exception:
                pass

        await asyncio.sleep(0.5)

    # Gather remaining URLs for debugging if it timed out
    open_urls = [p.url for p in context.pages if not p.is_closed()]
    raise RuntimeError(f"Timed out waiting for nowpayments.io. Open URLs: {open_urls}")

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

        # 3. Click Purchase Button & Wait Specifically for NOWPayments
        purchase_btn = page.locator(PURCHASE_BTN)
        await purchase_btn.wait_for(state="visible", timeout=20000)
        await purchase_btn.click()
        print(f"[Cycle {cycle}] Clicked purchase button...", flush=True)

        checkout_url = await wait_for_nowpayments(context, page, timeout=25.0)
        print(f"[Cycle {cycle}] PASS -> Redirected to {checkout_url}", flush=True)
        return True

    except Exception as e:
        print(f"[Cycle {cycle}] FAIL -> {e}", flush=True)
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        try:
            if not page.is_closed():
                await page.screenshot(
                    path=str(diagnostics / f"error_cycle_{cycle}_{stamp}.png"),
                    full_page=True,
                )
        except Exception:
            pass
        return False

    finally:
        # Close all tabs opened during this cycle to ensure a clean state
        for p in list(context.pages):
            if not p.is_closed():
                await p.close()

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
