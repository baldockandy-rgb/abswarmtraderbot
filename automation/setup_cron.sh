#!/bin/bash
#
# setup_cron.sh - Install cron jobs for automation pipelines
#
# This script sets up automated execution:
# - Weekly backtest: Every Monday at 2 AM
# - Monthly hyperopt: First day of month at 3 AM
#

set -e

# Colors
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Paths
AUTOMATION_DIR="/home/amdb/Desktop/abswarmtraderbot/automation"
WEEKLY_SCRIPT="$AUTOMATION_DIR/pipelines/weekly_backtest.py"
MONTHLY_SCRIPT="$AUTOMATION_DIR/pipelines/monthly_hyperopt.py"
LOG_DIR="$AUTOMATION_DIR/reports"

echo -e "${BLUE}======================================${NC}"
echo -e "${BLUE}   Automation Cron Setup${NC}"
echo -e "${BLUE}======================================${NC}"
echo ""

# Check if scripts exist
echo -e "${YELLOW}Checking scripts...${NC}"

if [ ! -f "$WEEKLY_SCRIPT" ]; then
    echo -e "${RED}❌ Weekly backtest script not found: $WEEKLY_SCRIPT${NC}"
    exit 1
fi
echo -e "${GREEN}✅ Weekly backtest script found${NC}"

if [ ! -f "$MONTHLY_SCRIPT" ]; then
    echo -e "${YELLOW}⚠️  Monthly hyperopt script not found (will skip)${NC}"
    MONTHLY_EXISTS=false
else
    echo -e "${GREEN}✅ Monthly hyperopt script found${NC}"
    MONTHLY_EXISTS=true
fi

# Make scripts executable
echo ""
echo -e "${YELLOW}Making scripts executable...${NC}"
chmod +x "$WEEKLY_SCRIPT"
[ "$MONTHLY_EXISTS" = true ] && chmod +x "$MONTHLY_SCRIPT"
echo -e "${GREEN}✅ Scripts are executable${NC}"

# Create log directory
mkdir -p "$LOG_DIR"

# Backup existing crontab
echo ""
echo -e "${YELLOW}Backing up current crontab...${NC}"
crontab -l > "$AUTOMATION_DIR/crontab_backup_$(date +%Y%m%d_%H%M%S).txt" 2>/dev/null || echo "No existing crontab"

# Generate cron entries
echo ""
echo -e "${YELLOW}Generating cron entries...${NC}"

CRON_ENTRIES=""

# Weekly backtest - Every Monday at 2:00 AM
CRON_ENTRIES+="# Automated Weekly Backtest - Every Monday at 2:00 AM\n"
CRON_ENTRIES+="0 2 * * 1 cd $AUTOMATION_DIR && python3 $WEEKLY_SCRIPT >> $LOG_DIR/weekly_backtest_cron.log 2>&1\n"
CRON_ENTRIES+="\n"

# Monthly hyperopt - First day of month at 3:00 AM
if [ "$MONTHLY_EXISTS" = true ]; then
    CRON_ENTRIES+="# Automated Monthly Hyperopt - 1st of each month at 3:00 AM\n"
    CRON_ENTRIES+="0 3 1 * * cd $AUTOMATION_DIR && python3 $MONTHLY_SCRIPT >> $LOG_DIR/monthly_hyperopt_cron.log 2>&1\n"
    CRON_ENTRIES+="\n"
fi

# Show what will be added
echo -e "${BLUE}The following cron jobs will be added:${NC}"
echo ""
echo -e "$CRON_ENTRIES"

# Ask for confirmation
echo -e "${YELLOW}Do you want to install these cron jobs? (y/N)${NC} "
read -r CONFIRM

if [[ ! "$CONFIRM" =~ ^[Yy]$ ]]; then
    echo -e "${RED}❌ Installation cancelled${NC}"
    exit 0
fi

# Install cron jobs
echo ""
echo -e "${YELLOW}Installing cron jobs...${NC}"

# Get current crontab (if exists)
CURRENT_CRON=$(crontab -l 2>/dev/null || echo "")

# Remove old automation entries (if any)
FILTERED_CRON=$(echo "$CURRENT_CRON" | grep -v "Automated Weekly Backtest" | grep -v "Automated Monthly Hyperopt" | grep -v "$WEEKLY_SCRIPT" | grep -v "$MONTHLY_SCRIPT" || echo "")

# Combine filtered cron + new entries
NEW_CRON="$FILTERED_CRON\n\n$CRON_ENTRIES"

# Install new crontab
echo -e "$NEW_CRON" | crontab -

echo -e "${GREEN}✅ Cron jobs installed successfully${NC}"

# Verify installation
echo ""
echo -e "${YELLOW}Verifying installation...${NC}"
echo ""
crontab -l | grep -A 1 "Automated"

# Summary
echo ""
echo -e "${BLUE}======================================${NC}"
echo -e "${BLUE}   Installation Complete!${NC}"
echo -e "${BLUE}======================================${NC}"
echo ""
echo -e "${GREEN}Scheduled Tasks:${NC}"
echo -e "  📊 Weekly Backtest:  Every Monday at 2:00 AM"
[ "$MONTHLY_EXISTS" = true ] && echo -e "  🔧 Monthly Hyperopt: 1st of month at 3:00 AM"
echo ""
echo -e "${YELLOW}Logs:${NC}"
echo -e "  Weekly:  $LOG_DIR/weekly_backtest_cron.log"
[ "$MONTHLY_EXISTS" = true ] && echo -e "  Monthly: $LOG_DIR/monthly_hyperopt_cron.log"
echo ""
echo -e "${YELLOW}Manual Execution:${NC}"
echo -e "  cd $AUTOMATION_DIR"
echo -e "  python3 pipelines/weekly_backtest.py"
[ "$MONTHLY_EXISTS" = true ] && echo -e "  python3 pipelines/monthly_hyperopt.py"
echo ""
echo -e "${YELLOW}Manage Cron Jobs:${NC}"
echo -e "  crontab -l                   # List cron jobs"
echo -e "  crontab -e                   # Edit cron jobs"
echo -e "  crontab -r                   # Remove all cron jobs (use with caution!)"
echo ""
echo -e "${YELLOW}Restore Backup:${NC}"
echo -e "  crontab $AUTOMATION_DIR/crontab_backup_*.txt"
echo ""
echo -e "${GREEN}✅ Setup complete! Automation is now active.${NC}"
