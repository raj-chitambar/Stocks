#!/bin/zsh

set -e

PROJECT_DIR="/Users/rajchitambar/Projects/Stocks"
LOG_FILE="$PROJECT_DIR/daily_email_report.log"
ENV_FILE="$PROJECT_DIR/.env"

cd "$PROJECT_DIR"

if [ -f "$ENV_FILE" ]; then
  set -a
  source "$ENV_FILE"
  set +a
fi

/usr/bin/python3 "$PROJECT_DIR/stock_price_change_table.py" --email >> "$LOG_FILE" 2>&1
