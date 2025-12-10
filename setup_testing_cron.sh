#!/bin/bash
#
# Setup Cron Job for Weekly Testing Pipeline
# Run this script once to install the weekly automation
#

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
CRON_COMMAND="0 3 * * 0 cd $SCRIPT_DIR && ./run_testing_pipeline.sh >> $SCRIPT_DIR/logs/testing_pipeline.log 2>&1"

echo "=========================================="
echo "Setting up Weekly Testing Pipeline Cron Job"
echo "=========================================="
echo ""
echo "This will run the testing pipeline:"
echo "  - Every Sunday at 3:00 AM"
echo "  - Logs saved to: $SCRIPT_DIR/logs/testing_pipeline.log"
echo ""

# Create logs directory
mkdir -p "$SCRIPT_DIR/logs"

# Check if cron job already exists
if crontab -l 2>/dev/null | grep -q "run_testing_pipeline.sh"; then
    echo "⚠️  Cron job already exists!"
    echo ""
    echo "Current cron jobs:"
    crontab -l | grep "run_testing_pipeline.sh"
    echo ""
    read -p "Do you want to replace it? (y/n) " -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        echo "Aborted."
        exit 0
    fi
    # Remove existing cron job
    crontab -l | grep -v "run_testing_pipeline.sh" | crontab -
fi

# Add new cron job
(crontab -l 2>/dev/null; echo "$CRON_COMMAND") | crontab -

echo ""
echo "✅ Cron job installed successfully!"
echo ""
echo "Cron schedule: Every Sunday at 3:00 AM"
echo "Command: $CRON_COMMAND"
echo ""
echo "To verify: crontab -l"
echo "To remove: crontab -e (then delete the line)"
echo "To test now: ./run_testing_pipeline.sh"
echo ""
echo "=========================================="
