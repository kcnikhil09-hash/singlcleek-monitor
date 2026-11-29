# Singlcleek Website Monitor

This GitHub Actions project uses Playwright to check that https://singlcleek.online
loads and that the `#monetize-btn` ("Continue to Content") element is visible
and enabled.

**This monitor does not click the button or generate ad impressions, monetization
events, or artificial traffic.** For monetization integration testing, use your
ad provider's approved test mode or a staging environment.

## Import into GitHub

1. Create a new repository on GitHub.
2. Extract this ZIP file.
3. Upload the contents of the `singlcleek-monitor` folder to the repository root.
   Preserve the `.github/workflows/monitor.yml` path.
4. Open the repository's **Actions** tab.
5. Select **Singlcleek Website Monitor** and click **Run workflow**.

The workflow also runs every six hours. GitHub may delay scheduled runs.

## Run locally in Windows PowerShell

```powershell
py -m pip install -r requirements.txt
py -m playwright install chromium
py .\monitor.py
```

## Checks performed

- Website responds without an HTTP error.
- `#monetize-btn` becomes visible.
- The button is enabled.

A failed check causes the GitHub Actions run to fail and provides logs.
