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
POPUP_WAIT_SECONDS = float(os.getenv("POPUP_WAIT", "3.0"))
HEADLESS = os.getenv("HEADLESS", "true").lower() == "true"

# Element Selectors
MONETIZE_BTN = "a#monetize-btn"
EMAIL_INPUT = "input#customer_email"
PURCHASE_BTN = "button#purchaseBtn"

def make_email(cycle: int) -> str:
    return f"test{cycle}_{random.randint(1000, 9999)}@example.com"

async def wait_for_nowpayments(context, timeout: float = 25.0) -> str:
    """Allows all popup/popunder tabs to stay open while waiting for nowpayments.io."""
    deadline = time.monotonic() + timeout

    while time.monotonic() < deadline:
        for p in list(context.pages):
            try:
                if not p.is_closed() and "nowpayments.io" in p.url:
                    return p.url
            except Exception:
                pass

        await asyncio.sleep(0.5)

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
        monetize_btn = page.locator(MONETIZE_BTN)
        await monetize_btn.wait_for(state="visible", timeout=20000)
        await monetize_btn.click()
        print(f"[Cycle {cycle}] Clicked 'Continue to Content' button...", flush=True)

        # 2. Input Customer Email
        email_box = page.locator(EMAIL_INPUT)
        await email_box.wait_for(state="visible", timeout=20000)
        await email_box.fill(email_addr)
        print(f"[Cycle {cycle}] Entered email: {email_addr}", flush=True)

        # 3. Click Purchase Button & Allow All Popup/Popunder Tabs
        purchase_btn = page.locator(PURCHASE_BTN)
        await purchase_btn.wait_for(state="visible", timeout=20000)
        await purchase_btn.click()
        print(f"[Cycle {cycle}] Clicked purchase button...", flush=True)

        checkout_url = await wait_for_nowpayments(context, timeout=25.0)

        # Let any opened popup/popunder tabs finish loading before resetting the cycle
        await asyncio.sleep(POPUP_WAIT_SECONDS)
        popup_urls = [
            p.url for p in context.pages
            if not p.is_closed() and p != page and "nowpayments.io" not in p.url
        ]

        print(
            f"[Cycle {cycle}] PASS -> Checkout: {checkout_url} | Popups opened: {len(popup_urls)}",
            flush=True,
        )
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
        # Close all tabs at the end of the cycle to keep memory clean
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
        browser = await p.chromium.launch(
            headless=HEADLESS,
            args=["--disable-popup-blocking"],
        )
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
