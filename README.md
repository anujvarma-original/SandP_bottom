# Fear Velocity
Extract the ZIP first. Windows users with Python 3.12 and the py launcher can double-click Start-Windows.bat. It creates a local virtual environment and installs dependencies. Alternatively run in an activated Python 3.12 environment

    python -m pip install -r requirements.txt
    python -m streamlit run app.py

For Streamlit Community Cloud, push the extracted files including hidden folders to a new GitHub repository. Select the repository, branch and app.py in Create app. Choose Python 3.12. No dashboard secrets needed. Check source redistribution terms before public hosting.

## Reading the study
Start at Bottom study. Compare negative acceleration (slowing velocity) with an actual turn below zero. A negative acceleration can occur during rising fear or already falling fear. The MA filter uses the close strictly below the trailing 200-session mean. Divergence compares a new low with the previous 20-session fear maximum, which may occur on a different day from the prior price low. A low on day zero means no lower close in that window. A low on the final day may still be part of an ongoing decline. These are local closing lows, not confirmed bear market bottoms. Returns exclude dividends. No trading recommendations or calibrated forecasts.

## Inputs
FRED SP500, VIXCLS and BAMLH0A0HYM2 plus the unofficial whit3rabbit/fear-greed-data GitHub archive. Online history rolls with the feeds and may be delayed, revised or incomplete. Data cache lasts one hour on rerun. These are historical observations, not point-in-time publication vintages. Credit is lagged one session. VIX and spreads must decline from yesterday and sit below the prior ten-session peak. Breadth must rise after a reading below 30 within ten sessions. The score can change with coverage. No automatic breadth feed.

CSV header example

    Date,SP500,FG,VIX,Spread,Breadth

One row per trading session in ISO date format. Include all closing prices. FG is Fear & Greed on 0–100. Last three columns optional, using VIX close, high yield spread in percentage points and percentage of S&P members above their 50-day mean. Leave missing sentiment blank. Supply at least 200 sessions for the MA filter.

## Optional alerts
The included GitHub Actions workflow checks weekdays at 23:40 UTC with fixed 3-session and FG ≤20 defaults. Omit .github if unused. Set repository Actions secrets SMTP_HOST, SMTP_USER (sender address), SMTP_PASSWORD (app password), MAIL_TO. Uses implicit TLS port 465. Without a host it only prints events. Run manually under Actions to check. A delayed feed may repeat a dated alert across runs or skip a transition. Data older than four calendar days is skipped. Recovery checks price and sentiment only. No email is sent by the dashboard.

## Checks
Run python test_app.py for offline checks and python smoke.py for an online Streamlit test. The latter prints unfiltered and MA-filtered metrics.
