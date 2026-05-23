#!/usr/bin/env python3
"""
Smart Notification Hub — Unified notification system (Email, Slack, Telegram, Webhook).
"""
import os, sys, json, argparse, requests, smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from pathlib import Path
from datetime import datetime
from dataclasses import dataclass
from typing import List, Optional

@dataclass
class Notification:
    title: str
    message: str
    level: str = "info"  # info, warning, error, critical
    channels: List[str] = None
    metadata: dict = None

class SlackChannel:
    def __init__(self, webhook_url=None):
        self.webhook_url = webhook_url or os.environ.get("SLACK_WEBHOOK_URL")
    
    def send(self, notification: Notification) -> bool:
        if not self.webhook_url:
            return False
        emoji = {"info": "ℹ️", "warning": "⚠️", "error": "❌", "critical": "🚨"}.get(notification.level, "📢")
        payload = {
            "text": f"{emoji} *{notification.title}*\n{notification.message}",
            "username": "Notification Hub",
        }
        try:
            resp = requests.post(self.webhook_url, json=payload, timeout=10)
            return resp.status_code == 200
        except:
            return False

class TelegramChannel:
    def __init__(self, bot_token=None, chat_id=None):
        self.bot_token = bot_token or os.environ.get("TELEGRAM_BOT_TOKEN")
        self.chat_id = chat_id or os.environ.get("TELEGRAM_CHAT_ID")
    
    def send(self, notification: Notification) -> bool:
        if not self.bot_token or not self.chat_id:
            return False
        emoji = {"info": "ℹ️", "warning": "⚠️", "error": "❌", "critical": "🚨"}.get(notification.level, "📢")
        text = f"{emoji} <b>{notification.title}</b>\n\n{notification.message}"
        try:
            resp = requests.post(f"https://api.telegram.org/bot{self.bot_token}/sendMessage", json={
                "chat_id": self.chat_id, "text": text, "parse_mode": "HTML"
            }, timeout=10)
            return resp.status_code == 200
        except:
            return False

class WebhookChannel:
    def __init__(self, url=None):
        self.url = url or os.environ.get("WEBHOOK_URL")
    
    def send(self, notification: Notification) -> bool:
        if not self.url:
            return False
        payload = {
            "title": notification.title,
            "message": notification.message,
            "level": notification.level,
            "timestamp": datetime.now().isoformat(),
            "metadata": notification.metadata,
        }
        try:
            resp = requests.post(self.url, json=payload, timeout=10)
            return resp.status_code < 400
        except:
            return False

class EmailChannel:
    def __init__(self, smtp_host=None, smtp_port=None, username=None, password=None, from_addr=None):
        self.smtp_host = smtp_host or os.environ.get("SMTP_HOST", "smtp.gmail.com")
        self.smtp_port = int(smtp_port or os.environ.get("SMTP_PORT", "587"))
        self.username = username or os.environ.get("SMTP_USERNAME")
        self.password = password or os.environ.get("SMTP_PASSWORD")
        self.from_addr = from_addr or self.username
    
    def send(self, notification: Notification, to_addrs=None) -> bool:
        if not self.username or not self.password:
            return False
        to_addrs = to_addrs or os.environ.get("NOTIFY_EMAIL_TO", "").split(",")
        if not to_addrs:
            return False
        
        msg = MIMEMultipart()
        msg["From"] = self.from_addr
        msg["To"] = ", ".join(to_addrs)
        msg["Subject"] = f"[{notification.level.upper()}] {notification.title}"
        msg.attach(MIMEText(notification.message, "plain"))
        
        try:
            with smtplib.SMTP(self.smtp_host, self.smtp_port) as server:
                server.starttls()
                server.login(self.username, self.password)
                server.send_message(msg)
            return True
        except:
            return False

class NotificationHub:
    """Central hub for sending notifications across channels."""
    
    def __init__(self, config=None):
        self.channels = {}
        if config:
            self._load_config(config)
    
    def _load_config(self, config_path):
        config = json.loads(Path(config_path).read_text())
        for name, settings in config.get("channels", {}).items():
            ctype = settings.get("type")
            if ctype == "slack":
                self.channels[name] = SlackChannel(settings.get("webhook_url"))
            elif ctype == "telegram":
                self.channels[name] = TelegramChannel(settings.get("bot_token"), settings.get("chat_id"))
            elif ctype == "webhook":
                self.channels[name] = WebhookChannel(settings.get("url"))
            elif ctype == "email":
                self.channels[name] = EmailChannel()
    
    def add_channel(self, name, channel):
        self.channels[name] = channel
    
    def notify(self, notification: Notification) -> dict:
        """Send notification to specified channels (or all)."""
        targets = notification.channels or list(self.channels.keys())
        results = {}
        
        for name in targets:
            channel = self.channels.get(name)
            if channel:
                success = channel.send(notification)
                results[name] = "✅" if success else "❌"
            else:
                results[name] = "⚠️ not found"
        
        return results
    
    def send(self, title, message, level="info", channels=None):
        """Shortcut to send notification."""
        n = Notification(title=title, message=message, level=level, channels=channels)
        return self.notify(n)

def main():
    parser = argparse.ArgumentParser(description="Smart Notification Hub")
    parser.add_argument("title", nargs="?", help="Notification title")
    parser.add_argument("message", nargs="?", help="Notification message")
    parser.add_argument("-l", "--level", choices=["info", "warning", "error", "critical"], default="info")
    parser.add_argument("-c", "--channels", nargs="*", help="Target channels")
    parser.add_argument("--config", help="Config file path")
    parser.add_argument("--test", action="store_true", help="Send test notification")
    args = parser.parse_args()
    
    hub = NotificationHub(args.config) if args.config else NotificationHub()
    
    # Auto-detect channels from env
    if not hub.channels:
        if os.environ.get("SLACK_WEBHOOK_URL"):
            hub.add_channel("slack", SlackChannel())
        if os.environ.get("TELEGRAM_BOT_TOKEN"):
            hub.add_channel("telegram", TelegramChannel())
        if os.environ.get("WEBHOOK_URL"):
            hub.add_channel("webhook", WebhookChannel())
    
    if args.test:
        results = hub.send("Test Notification", "This is a test from Smart Notification Hub", "info")
        print(f"Results: {results}")
    elif args.title and args.message:
        results = hub.send(args.title, args.message, args.level, args.channels)
        print(f"Sent to {len(results)} channels: {results}")
    else:
        parser.print_help()

if __name__ == "__main__":
    main()
