# Stock Portfolio Email Tracker

Sends a daily portfolio summary email every weekday at 11:30pm Qatar time (8:30pm UTC), 30 minutes after US market close.

## Portfolio

| Ticker | Name | Shares | Cost Basis |
|--------|------|--------|------------|
| VT | Vanguard Total World ETF | 140 | $152.04/share |
| NDAQ | Nasdaq Inc. | 100 | $87.375/share |

## Setup

### 1. Create the GitHub repository

Go to [github.com/new](https://github.com/new) and create a repository named `stock-tracker` under your account (`r-mahfoud`). Leave it empty — do not initialize with a README.

### 2. Create a Gmail App Password

You need an App Password so the script can send email without using your real Gmail password.

1. Go to [myaccount.google.com](https://myaccount.google.com)
2. Click **Security**
3. Enable **2-Step Verification** if not already on
4. Search for **"App passwords"**
5. Create a new app password — name it `stock tracker`
6. Copy the 16-character password shown

### 3. Add GitHub Secrets

In your `stock-tracker` repository:

1. Click **Settings → Secrets and variables → Actions**
2. Click **New repository secret** and add:

| Secret name | Value |
|-------------|-------|
| `GMAIL_APP_PASSWORD` | The 16-character app password from step 2 |
| `GMAIL_FROM` | `rasha.finance24@gmail.com` |

### 4. Push this code to GitHub

```bash
cd ~/stock-tracker
git init
git add .
git commit -m "Initial commit"
git branch -M main
git remote add origin https://github.com/r-mahfoud/stock-tracker.git
git push -u origin main
```

That's it. GitHub Actions will automatically run the script every weekday at 8:30pm UTC.

## Manual test run

To trigger a run immediately without waiting for the schedule:

1. Go to your repository on GitHub
2. Click **Actions → Daily Stock Portfolio Email**
3. Click **Run workflow → Run workflow**

## How it works

- `stock_tracker.py` — fetches prices via `yfinance`, builds the email, sends via Gmail SMTP
- `.github/workflows/daily_stock_email.yml` — the cron job that runs the script automatically
- If the market was closed (holiday), the script detects this and skips sending

## Email format

```
Subject: 📈 Portfolio Update — May 28, 2026 | Total: $34,500 (+$210)

DAILY PORTFOLIO SUMMARY
Date: May 28, 2026
Market: US Close

─────────────────────────
VT — Vanguard Total World ETF
  Shares: 140
  Today's price: $XXX.XX
  Daily change: ✅ +$X.XX (+X.XX%)
  ...

TOTAL PORTFOLIO
  Total invested: $30,023.50
  Current value: $XX,XXX.XX
  Total gain/loss: ✅ +$X,XXX.XX (+XX.XX%)
  Today's move: ✅ +$XXX.XX
```
