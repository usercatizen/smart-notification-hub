# Smart Notification Hub

Unified notification system — send alerts to Email, Slack, Telegram, and Webhooks from one interface.

## Features

- **4 channels** — Email (SMTP), Slack, Telegram, Webhook
- **Severity levels** — info, warning, error, critical
- **Config-driven** — JSON config for channel setup
- **Auto-detect** — picks up channels from environment variables
- **Extensible** — easy to add custom channels

## Usage

```bash
# Send notification
python3 notifier.py "Deploy Complete" "v2.1.0 deployed to production" --level info

# Send to specific channels
python3 notifier.py "Error Alert" "Database connection failed" -l error -c slack telegram

# Test all channels
python3 notifier.py --test --config channels.json
```

## Setup (env vars)

```bash
export SLACK_WEBHOOK_URL="https://hooks.slack.com/..."
export TELEGRAM_BOT_TOKEN="123:ABC..."
export TELEGRAM_CHAT_ID="12345"
export WEBHOOK_URL="https://your-app.com/webhook"
```

## Project Structure

```
smart-notification-hub/
├── notifier.py    ← Main CLI + library
├── README.md
└── index.html
```
