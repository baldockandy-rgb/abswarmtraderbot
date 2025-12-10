"""
ReportGenerator - Generate HTML reports from backtest results

Creates professional HTML reports with:
- Performance summary
- Risk metrics
- Trade breakdown
- Charts (if data available)
"""

import logging
from datetime import datetime
from pathlib import Path
from typing import Dict, Optional

logger = logging.getLogger(__name__)


class ReportGenerator:
    """Generate HTML reports from backtest results"""

    def __init__(self, reports_dir: str, template_dir: Optional[str] = None):
        """
        Initialize ReportGenerator

        Args:
            reports_dir: Directory to save generated reports
            template_dir: Directory with report templates
        """
        self.reports_dir = Path(reports_dir)
        self.template_dir = Path(template_dir) if template_dir else self.reports_dir / "templates"

        # Create directories
        self.reports_dir.mkdir(parents=True, exist_ok=True)
        self.template_dir.mkdir(parents=True, exist_ok=True)

    def generate_backtest_report(self, backtest_result: Dict,
                                title: Optional[str] = None) -> str:
        """
        Generate HTML report from backtest results

        Args:
            backtest_result: Parsed backtest results dict
            title: Report title

        Returns:
            Path to generated HTML file
        """
        title = title or f"Backtest Report - {datetime.utcnow().strftime('%Y-%m-%d')}"
        timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
        filename = f"backtest_report_{timestamp}.html"
        filepath = self.reports_dir / filename

        logger.info(f"Generating report: {filename}")

        # Generate HTML
        html = self._generate_html(title, backtest_result)

        # Save file
        with open(filepath, 'w') as f:
            f.write(html)

        logger.info(f"✅ Report saved: {filepath}")
        return str(filepath)

    def _generate_html(self, title: str, result: Dict) -> str:
        """Generate HTML content"""
        # Extract metrics
        total_trades = result.get("total_trades", 0)
        win_rate = result.get("win_rate", 0)
        total_profit_pct = result.get("total_profit_pct", 0)
        avg_profit_pct = result.get("avg_profit_pct", 0)
        max_drawdown_pct = result.get("max_drawdown_pct", 0)
        sharpe = result.get("sharpe_ratio", 0)
        winning_trades = result.get("winning_trades", 0)
        losing_trades = result.get("losing_trades", 0)
        avg_win_pct = result.get("avg_winning_profit_pct", 0)
        avg_loss_pct = result.get("avg_losing_profit_pct", 0)
        best_trade = result.get("best_trade_pct", 0)
        worst_trade = result.get("worst_trade_pct", 0)
        avg_duration = result.get("avg_duration_minutes", 0)

        # Determine profit color
        profit_color = "#27ae60" if total_profit_pct > 0 else "#e74c3c"

        # Generate HTML
        html = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{title}</title>
    <style>
        * {{
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }}

        body {{
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Oxygen, Ubuntu, sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            padding: 20px;
            color: #2c3e50;
        }}

        .container {{
            max-width: 1200px;
            margin: 0 auto;
            background: white;
            border-radius: 12px;
            box-shadow: 0 10px 40px rgba(0, 0, 0, 0.2);
            overflow: hidden;
        }}

        header {{
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 30px;
            text-align: center;
        }}

        header h1 {{
            font-size: 2em;
            margin-bottom: 10px;
        }}

        header p {{
            font-size: 1.1em;
            opacity: 0.9;
        }}

        .summary {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
            gap: 20px;
            padding: 30px;
            background: #f8f9fa;
        }}

        .metric-card {{
            background: white;
            padding: 20px;
            border-radius: 8px;
            box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
            transition: transform 0.2s;
        }}

        .metric-card:hover {{
            transform: translateY(-4px);
            box-shadow: 0 4px 12px rgba(0, 0, 0, 0.15);
        }}

        .metric-card h3 {{
            color: #7f8c8d;
            font-size: 0.9em;
            text-transform: uppercase;
            letter-spacing: 1px;
            margin-bottom: 10px;
        }}

        .metric-card .value {{
            font-size: 2em;
            font-weight: bold;
            color: #2c3e50;
        }}

        .metric-card .value.positive {{
            color: #27ae60;
        }}

        .metric-card .value.negative {{
            color: #e74c3c;
        }}

        .metric-card .subtext {{
            margin-top: 8px;
            color: #95a5a6;
            font-size: 0.9em;
        }}

        .section {{
            padding: 30px;
        }}

        .section h2 {{
            color: #2c3e50;
            margin-bottom: 20px;
            padding-bottom: 10px;
            border-bottom: 2px solid #667eea;
        }}

        .trades-breakdown {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 15px;
            margin-top: 20px;
        }}

        .trade-stat {{
            background: #ecf0f1;
            padding: 15px;
            border-radius: 6px;
            text-align: center;
        }}

        .trade-stat .label {{
            color: #7f8c8d;
            font-size: 0.9em;
            margin-bottom: 5px;
        }}

        .trade-stat .stat-value {{
            font-size: 1.5em;
            font-weight: bold;
            color: #2c3e50;
        }}

        .risk-metrics {{
            background: #fff3cd;
            border-left: 4px solid #ffc107;
            padding: 20px;
            margin: 20px 0;
            border-radius: 4px;
        }}

        .risk-metrics h3 {{
            color: #856404;
            margin-bottom: 15px;
        }}

        .risk-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 15px;
        }}

        .risk-item {{
            display: flex;
            justify-content: space-between;
            align-items: center;
            padding: 10px;
            background: white;
            border-radius: 4px;
        }}

        .risk-item span:first-child {{
            color: #856404;
            font-weight: 500;
        }}

        .risk-item span:last-child {{
            font-weight: bold;
            color: #2c3e50;
        }}

        footer {{
            text-align: center;
            padding: 20px;
            background: #2c3e50;
            color: white;
            font-size: 0.9em;
        }}

        .badge {{
            display: inline-block;
            padding: 4px 12px;
            border-radius: 12px;
            font-size: 0.85em;
            font-weight: 600;
            margin-left: 8px;
        }}

        .badge.success {{
            background: #d4edda;
            color: #155724;
        }}

        .badge.danger {{
            background: #f8d7da;
            color: #721c24;
        }}

        .badge.warning {{
            background: #fff3cd;
            color: #856404;
        }}
    </style>
</head>
<body>
    <div class="container">
        <header>
            <h1>{title}</h1>
            <p>Generated on {datetime.utcnow().strftime('%Y-%m-%d %H:%M UTC')}</p>
        </header>

        <div class="summary">
            <div class="metric-card">
                <h3>Total Profit</h3>
                <div class="value {'positive' if total_profit_pct > 0 else 'negative'}">
                    {total_profit_pct:+.2f}%
                </div>
                <div class="subtext">
                    {'📈 Profitable' if total_profit_pct > 0 else '📉 Loss'}
                    <span class="badge {'success' if total_profit_pct > 0 else 'danger'}">
                        {total_trades} trades
                    </span>
                </div>
            </div>

            <div class="metric-card">
                <h3>Win Rate</h3>
                <div class="value">{win_rate:.1f}%</div>
                <div class="subtext">
                    {winning_trades}W / {losing_trades}L
                </div>
            </div>

            <div class="metric-card">
                <h3>Avg Profit/Trade</h3>
                <div class="value {'positive' if avg_profit_pct > 0 else 'negative'}">
                    {avg_profit_pct:+.2f}%
                </div>
                <div class="subtext">Per trade average</div>
            </div>

            <div class="metric-card">
                <h3>Max Drawdown</h3>
                <div class="value negative">{max_drawdown_pct:.2f}%</div>
                <div class="subtext">Maximum equity drop</div>
            </div>

            <div class="metric-card">
                <h3>Sharpe Ratio</h3>
                <div class="value">{sharpe:.2f}</div>
                <div class="subtext">
                    {'Excellent' if sharpe > 2 else 'Good' if sharpe > 1 else 'Fair' if sharpe > 0.5 else 'Poor'}
                    <span class="badge {'success' if sharpe > 1 else 'warning' if sharpe > 0.5 else 'danger'}">
                        Risk-adjusted
                    </span>
                </div>
            </div>

            <div class="metric-card">
                <h3>Avg Duration</h3>
                <div class="value">{avg_duration / 60:.1f}h</div>
                <div class="subtext">{avg_duration:.0f} minutes</div>
            </div>
        </div>

        <div class="section">
            <h2>📊 Trade Breakdown</h2>
            <div class="trades-breakdown">
                <div class="trade-stat">
                    <div class="label">Best Trade</div>
                    <div class="stat-value" style="color: #27ae60">{best_trade:+.2f}%</div>
                </div>
                <div class="trade-stat">
                    <div class="label">Worst Trade</div>
                    <div class="stat-value" style="color: #e74c3c">{worst_trade:+.2f}%</div>
                </div>
                <div class="trade-stat">
                    <div class="label">Avg Win</div>
                    <div class="stat-value" style="color: #27ae60">{avg_win_pct:+.2f}%</div>
                </div>
                <div class="trade-stat">
                    <div class="label">Avg Loss</div>
                    <div class="stat-value" style="color: #e74c3c">{avg_loss_pct:+.2f}%</div>
                </div>
            </div>
        </div>

        <div class="section">
            <div class="risk-metrics">
                <h3>⚠️ Risk Metrics</h3>
                <div class="risk-grid">
                    <div class="risk-item">
                        <span>Max Drawdown:</span>
                        <span>{max_drawdown_pct:.2f}%</span>
                    </div>
                    <div class="risk-item">
                        <span>Sharpe Ratio:</span>
                        <span>{sharpe:.2f}</span>
                    </div>
                    <div class="risk-item">
                        <span>Win/Loss Ratio:</span>
                        <span>{winning_trades}/{losing_trades}</span>
                    </div>
                    <div class="risk-item">
                        <span>Total Trades:</span>
                        <span>{total_trades}</span>
                    </div>
                </div>
            </div>
        </div>

        <footer>
            <p>AI Swarm Trading Bot - Automated Backtest Report</p>
            <p style="margin-top: 8px; opacity: 0.7;">
                This report is for informational purposes only. Past performance does not guarantee future results.
            </p>
        </footer>
    </div>
</body>
</html>
"""
        return html


# Example usage
if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)

    # Sample backtest result
    sample_result = {
        "total_trades": 12,
        "winning_trades": 10,
        "losing_trades": 2,
        "win_rate": 83.3,
        "total_profit_pct": 4.5,
        "avg_profit_pct": 0.375,
        "avg_winning_profit_pct": 0.65,
        "avg_losing_profit_pct": -1.2,
        "max_drawdown_pct": 2.1,
        "sharpe_ratio": 2.3,
        "best_trade_pct": 2.5,
        "worst_trade_pct": -1.8,
        "avg_duration_minutes": 240
    }

    generator = ReportGenerator(reports_dir="./reports/generated")
    report_path = generator.generate_backtest_report(sample_result, "Test Report")
    print(f"Report generated: {report_path}")
