# Tech Stock Dashboard

This project fetches stock data for five large tech companies plus a second sports-company table, compares the latest close to the 30-trading-day average, updates an HTML dashboard, and can send the same report by email.

For stocks that move more than `+/-5%` versus the 30-trading-day average, the report also includes a curated article link and one-sentence driver summary when a useful article is available.

The sports-company table tracks Nike, Adidas, and On Holding / OnCloud.

## Update the Dashboard

```bash
python3 /Users/rajchitambar/Projects/Stocks/stock_price_change_table.py
```

## Send the Email Report

Set these values before sending:

```bash
export RESEND_API_KEY="your_resend_api_key"
export REPORT_TO="recipient@example.com"
export REPORT_FROM="Stock Report <onboarding@resend.dev>"
```

Then run:

```bash
python3 /Users/rajchitambar/Projects/Stocks/stock_price_change_table.py --email
```

## Run Daily

Create a local `.env` file from the example:

```bash
cp /Users/rajchitambar/Projects/Stocks/.env.example /Users/rajchitambar/Projects/Stocks/.env
```

Edit `.env` and add your real values:

```bash
RESEND_API_KEY=your_resend_api_key
REPORT_TO=recipient@example.com
REPORT_FROM="Stock Report <onboarding@resend.dev>"
```

Test the daily runner:

```bash
/Users/rajchitambar/Projects/Stocks/run_daily_email_report.sh
```

Install the cron schedule:

```bash
crontab /Users/rajchitambar/Projects/Stocks/crontab.example
```

The included cron schedule sends the report every day at 8:00 AM local time.
Output and errors are written to:

```bash
/Users/rajchitambar/Projects/Stocks/daily_email_report.log
```
