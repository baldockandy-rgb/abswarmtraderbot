# n8n Workflows Directory

This directory is reserved for n8n automation workflows.

## Purpose
Store n8n workflow JSON files for:
- Automated alert notifications
- Trading performance reports
- System health monitoring
- Backup automation
- Data pipeline orchestration

## Current Status
📍 **Placeholder** - No workflows currently configured.

## n8n Service
The n8n service is running at: http://localhost:5679
- **Username:** admin (from environment)
- **Password:** Check `N8N_PASSWORD` in `.env`

## Planned Workflows
1. **Daily Performance Report** - Send summary to Telegram/Email
2. **Alert Escalation** - Forward critical Prometheus alerts
3. **Automated Backups** - Schedule database backups
4. **Data Export** - Export trading data to external systems
5. **Health Check** - Periodic system health verification

## Getting Started
1. Access n8n web interface: http://localhost:5679
2. Create workflows using the visual editor
3. Export workflows as JSON
4. Save workflow JSON files to this directory
5. Version control your workflows

## Priority
🟡 **MEDIUM** - Optional automation, not critical for trading operations.
