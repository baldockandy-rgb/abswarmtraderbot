"""
Alerter - Multi-channel notification system

Responsibilities:
- Send alerts via multiple channels (console, log, Telegram, email)
- Alert level filtering (INFO, SUCCESS, WARNING, ERROR, CRITICAL)
- Template-based messages
- Rate limiting to prevent spam
"""

import logging
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime, timedelta
from typing import Dict, List, Optional
from enum import IntEnum

logger = logging.getLogger(__name__)


class AlertLevel(IntEnum):
    """Alert severity levels"""
    INFO = 1       # Routine operations (logged only)
    SUCCESS = 2    # Successful operations (Telegram + log)
    WARNING = 3    # Performance degradation (Telegram + email)
    ERROR = 4      # System failure (Telegram + email)
    CRITICAL = 5   # Emergency stop needed (All channels)


class Alerter:
    """Multi-channel alerting system"""

    def __init__(self, config: Optional[Dict] = None):
        """
        Initialize Alerter

        Args:
            config: Configuration dict with notification settings
        """
        self.config = config or {}
        self.telegram_config = self.config.get("telegram", {})
        self.email_config = self.config.get("email", {})

        # Rate limiting (prevent spam)
        self.last_alert_time = {}
        self.alert_cooldown_seconds = 300  # 5 minutes

    def info(self, title: str, message: str, details: Optional[Dict] = None):
        """Send INFO level alert"""
        self._send_alert(AlertLevel.INFO, title, message, details)

    def success(self, title: str, message: str, details: Optional[Dict] = None):
        """Send SUCCESS level alert"""
        self._send_alert(AlertLevel.SUCCESS, title, message, details)

    def warning(self, title: str, message: str, action_required: Optional[str] = None,
                details: Optional[Dict] = None):
        """Send WARNING level alert"""
        self._send_alert(AlertLevel.WARNING, title, message, details,
                        action_required=action_required)

    def error(self, title: str, message: str, error: Optional[str] = None,
              details: Optional[Dict] = None):
        """Send ERROR level alert"""
        if error:
            message = f"{message}\n\nError: {error}"
        self._send_alert(AlertLevel.ERROR, title, message, details)

    def critical(self, title: str, message: str, action_required: str,
                 details: Optional[Dict] = None):
        """Send CRITICAL level alert"""
        self._send_alert(AlertLevel.CRITICAL, title, message, details,
                        action_required=action_required)

    def _send_alert(self, level: AlertLevel, title: str, message: str,
                   details: Optional[Dict] = None, action_required: Optional[str] = None):
        """
        Internal method to send alert through appropriate channels

        Args:
            level: Alert level
            title: Alert title
            message: Alert message
            details: Additional details dict
            action_required: Action needed from user
        """
        # Check rate limiting (except CRITICAL)
        if level != AlertLevel.CRITICAL:
            if self._is_rate_limited(title):
                logger.debug(f"Alert rate limited: {title}")
                return

        # Format full message
        full_message = self._format_message(level, title, message, details, action_required)

        # Log always
        self._log_alert(level, title, full_message)

        # Console output
        self._console_alert(level, title, message)

        # Telegram (if enabled and level >= SUCCESS)
        if level >= AlertLevel.SUCCESS:
            if self.telegram_config.get("enabled") and self._should_notify_telegram(level):
                self._send_telegram(level, title, full_message)

        # Email (if enabled and level >= WARNING)
        if level >= AlertLevel.WARNING:
            if self.email_config.get("enabled") and self._should_notify_email(level):
                self._send_email(level, title, full_message)

    def _format_message(self, level: AlertLevel, title: str, message: str,
                       details: Optional[Dict], action_required: Optional[str]) -> str:
        """Format complete alert message"""
        lines = []

        # Header
        emoji = self._get_emoji(level)
        lines.append(f"{emoji} **{title}**")
        lines.append("")

        # Message
        lines.append(message)

        # Details
        if details:
            lines.append("")
            lines.append("**Details**:")
            for key, value in details.items():
                lines.append(f"- {key}: {value}")

        # Action required
        if action_required:
            lines.append("")
            lines.append(f"**Action Required**: {action_required}")

        # Timestamp
        lines.append("")
        lines.append(f"*{datetime.utcnow().strftime('%Y-%m-%d %H:%M UTC')}*")

        return "\n".join(lines)

    def _log_alert(self, level: AlertLevel, title: str, message: str):
        """Log alert to file"""
        log_level = {
            AlertLevel.INFO: logging.INFO,
            AlertLevel.SUCCESS: logging.INFO,
            AlertLevel.WARNING: logging.WARNING,
            AlertLevel.ERROR: logging.ERROR,
            AlertLevel.CRITICAL: logging.CRITICAL
        }[level]

        logger.log(log_level, f"{title}: {message}")

    def _console_alert(self, level: AlertLevel, title: str, message: str):
        """Print alert to console with color"""
        colors = {
            AlertLevel.INFO: "\033[94m",      # Blue
            AlertLevel.SUCCESS: "\033[92m",   # Green
            AlertLevel.WARNING: "\033[93m",   # Yellow
            AlertLevel.ERROR: "\033[91m",     # Red
            AlertLevel.CRITICAL: "\033[95m"   # Magenta
        }
        reset = "\033[0m"

        emoji = self._get_emoji(level)
        color = colors.get(level, "")

        print(f"{color}{emoji} {title}{reset}")
        print(f"{color}{message}{reset}")

    def _send_telegram(self, level: AlertLevel, title: str, message: str):
        """Send alert via Telegram"""
        try:
            bot_token = self.telegram_config.get("bot_token")
            chat_id = self.telegram_config.get("chat_id")

            if not bot_token or not chat_id:
                logger.warning("Telegram not configured properly")
                return

            # Use telegram API (simplified - would need python-telegram-bot in production)
            import requests

            url = f"https://api.telegram.org/bot{bot_token}/sendMessage"
            payload = {
                "chat_id": chat_id,
                "text": message,
                "parse_mode": "Markdown"
            }

            response = requests.post(url, json=payload, timeout=10)

            if response.status_code == 200:
                logger.info(f"✅ Telegram alert sent: {title}")
            else:
                logger.error(f"❌ Telegram send failed: {response.status_code}")

        except ImportError:
            logger.warning("⚠️ Telegram requires 'requests' library - install with: pip install requests")
        except Exception as e:
            logger.error(f"Telegram error: {e}")

    def _send_email(self, level: AlertLevel, title: str, message: str):
        """Send alert via email"""
        try:
            # Email config
            smtp_server = self.email_config.get("smtp_server")
            smtp_port = self.email_config.get("smtp_port", 587)
            username = self.email_config.get("username")
            password = self.email_config.get("password")
            from_addr = self.email_config.get("from_address")
            to_addrs = self.email_config.get("to_addresses", [])

            if not all([smtp_server, username, password, from_addr, to_addrs]):
                logger.warning("Email not configured properly")
                return

            # Create message
            msg = MIMEMultipart()
            msg["From"] = from_addr
            msg["To"] = ", ".join(to_addrs)
            msg["Subject"] = f"[{level.name}] {title}"

            # Convert markdown to plain text for email
            plain_message = message.replace("**", "").replace("*", "")
            msg.attach(MIMEText(plain_message, "plain"))

            # Send
            with smtplib.SMTP(smtp_server, smtp_port) as server:
                server.starttls()
                server.login(username, password)
                server.send_message(msg)

            logger.info(f"✅ Email alert sent: {title}")

        except Exception as e:
            logger.error(f"Email error: {e}")

    def _is_rate_limited(self, title: str) -> bool:
        """Check if this alert type was sent recently"""
        now = datetime.utcnow()
        last_sent = self.last_alert_time.get(title)

        if last_sent and (now - last_sent).total_seconds() < self.alert_cooldown_seconds:
            return True

        self.last_alert_time[title] = now
        return False

    def _should_notify_telegram(self, level: AlertLevel) -> bool:
        """Check if should notify via Telegram for this level"""
        notify_on = self.telegram_config.get("notify_on", [])
        level_map = {
            AlertLevel.SUCCESS: "parameter_applied",
            AlertLevel.WARNING: "alert_warning",
            AlertLevel.ERROR: "alert_error",
            AlertLevel.CRITICAL: "circuit_breaker_triggered"
        }
        return level_map.get(level) in notify_on

    def _should_notify_email(self, level: AlertLevel) -> bool:
        """Check if should notify via email for this level"""
        notify_on = self.email_config.get("notify_on", [])
        level_map = {
            AlertLevel.WARNING: "alert_warning",
            AlertLevel.ERROR: "alert_error",
            AlertLevel.CRITICAL: "circuit_breaker_triggered"
        }
        return level_map.get(level) in notify_on

    def _get_emoji(self, level: AlertLevel) -> str:
        """Get emoji for alert level"""
        emojis = {
            AlertLevel.INFO: "ℹ️",
            AlertLevel.SUCCESS: "✅",
            AlertLevel.WARNING: "⚠️",
            AlertLevel.ERROR: "❌",
            AlertLevel.CRITICAL: "🚨"
        }
        return emojis.get(level, "📢")


# Example usage
if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)

    # Create alerter (without config, will only log/console)
    alerter = Alerter()

    # Test different alert levels
    alerter.info("System Started", "Automation system initialized successfully")

    alerter.success(
        title="Weekly Backtest Complete",
        message="Completed backtest on 7 pairs",
        details={
            "Total Profit": "+2.5%",
            "Win Rate": "85%",
            "Trades": 12
        }
    )

    alerter.warning(
        title="Performance Degradation",
        message="Win rate dropped below threshold",
        action_required="Review strategy parameters",
        details={
            "Current Win Rate": "42%",
            "Threshold": "45%",
            "Previous Win Rate": "55%"
        }
    )

    alerter.error(
        title="Backtest Failed",
        message="Unable to complete weekly backtest",
        error="Timeout after 10 minutes"
    )

    alerter.critical(
        title="Circuit Breaker Triggered",
        message="Daily loss limit exceeded",
        action_required="IMMEDIATE: Stop all trading and review system",
        details={
            "Loss Today": "-$550",
            "Limit": "-$500",
            "Account Balance": "$9,450"
        }
    )
