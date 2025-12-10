"""
Logging configuration for automation system

Provides structured logging with rotation, levels, and multiple handlers
"""

import logging
import logging.handlers
from pathlib import Path
from datetime import datetime


def setup_logging(log_dir: str = "./automation/logs",
                 log_level: str = "INFO",
                 console_output: bool = True) -> logging.Logger:
    """
    Set up logging for automation system

    Creates multiple log files:
    - automation.log: Main log with all automation events
    - decisions.log: Parameter application decisions only
    - alerts.log: Warning and error alerts only

    Args:
        log_dir: Directory for log files
        log_level: Logging level (DEBUG, INFO, WARNING, ERROR)
        console_output: Whether to also log to console

    Returns:
        Configured logger instance
    """
    # Create log directory
    log_path = Path(log_dir)
    log_path.mkdir(parents=True, exist_ok=True)

    # Get root logger
    logger = logging.getLogger()
    logger.setLevel(getattr(logging, log_level.upper()))

    # Remove existing handlers
    logger.handlers = []

    # Create formatters
    detailed_formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )

    simple_formatter = logging.Formatter(
        '%(asctime)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )

    # Handler 1: Main automation log (rotating, 10MB max, keep 10 files)
    main_log = log_path / "automation.log"
    main_handler = logging.handlers.RotatingFileHandler(
        main_log,
        maxBytes=10*1024*1024,  # 10 MB
        backupCount=10
    )
    main_handler.setLevel(logging.DEBUG)
    main_handler.setFormatter(detailed_formatter)
    logger.addHandler(main_handler)

    # Handler 2: Decisions log (parameter changes only)
    decisions_log = log_path / "decisions.log"
    decisions_handler = logging.handlers.RotatingFileHandler(
        decisions_log,
        maxBytes=5*1024*1024,  # 5 MB
        backupCount=5
    )
    decisions_handler.setLevel(logging.INFO)
    decisions_handler.setFormatter(detailed_formatter)
    decisions_handler.addFilter(DecisionFilter())
    logger.addHandler(decisions_handler)

    # Handler 3: Alerts log (warnings and errors only)
    alerts_log = log_path / "alerts.log"
    alerts_handler = logging.handlers.RotatingFileHandler(
        alerts_log,
        maxBytes=5*1024*1024,  # 5 MB
        backupCount=5
    )
    alerts_handler.setLevel(logging.WARNING)
    alerts_handler.setFormatter(detailed_formatter)
    logger.addHandler(alerts_handler)

    # Handler 4: Console output (if enabled)
    if console_output:
        console_handler = logging.StreamHandler()
        console_handler.setLevel(logging.INFO)
        console_handler.setFormatter(simple_formatter)
        logger.addHandler(console_handler)

    logger.info("=" * 80)
    logger.info(f"Logging initialized - Level: {log_level}")
    logger.info(f"Log directory: {log_path.absolute()}")
    logger.info("=" * 80)

    return logger


class DecisionFilter(logging.Filter):
    """Filter to capture only parameter decision messages"""

    def filter(self, record):
        # Only log messages containing decision keywords
        decision_keywords = [
            "apply", "reject", "rollback", "parameter",
            "hyperopt", "decision", "approved"
        ]
        message = record.getMessage().lower()
        return any(keyword in message for keyword in decision_keywords)


# Module-level logger instance
_logger = None


def get_logger(name: str = None) -> logging.Logger:
    """
    Get logger instance

    Args:
        name: Logger name (usually __name__)

    Returns:
        Logger instance
    """
    global _logger

    if _logger is None:
        _logger = setup_logging()

    if name:
        return logging.getLogger(name)
    else:
        return _logger


# Example usage
if __name__ == "__main__":
    # Set up logging
    logger = setup_logging(log_level="DEBUG")

    # Test different log levels
    logger.debug("Debug message - detailed information")
    logger.info("Info message - general information")
    logger.warning("Warning message - something unexpected")
    logger.error("Error message - something failed")

    # Test decision logging
    logger.info("Decision: Applying new parameters due to 15% Sharpe improvement")
    logger.info("Decision: Rejecting parameters - insufficient trades")

    print("\nCheck ./automation/logs/ for log files")
