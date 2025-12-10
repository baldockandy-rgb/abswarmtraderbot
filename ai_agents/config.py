#!/usr/bin/env python3
"""
AI Agents Configuration
Configuration for Claude API integration and AI analysis parameters
"""

import os
from typing import Dict, Any

# ============================================================================
# Claude API Configuration
# ============================================================================

AI_CONFIG = {
    # Claude API Settings
    'claude_api_key': os.getenv('ANTHROPIC_API_KEY'),
    'model': 'claude-3-5-sonnet-20241022',  # Latest Sonnet model
    'max_tokens': 4000,
    'temperature': 0.3,  # Lower for more consistent, analytical responses

    # Analysis Settings
    'analysis_enabled': True,
    'top_strategies_to_analyze': 5,  # Analyze top N strategies after ranking
    'min_confidence_for_deploy': 75,  # Minimum confidence score to recommend deployment
    'min_confidence_for_conditional': 60,  # Minimum for conditional deployment

    # Timeouts (seconds)
    'code_analysis_timeout': 30,
    'performance_analysis_timeout': 30,
    'api_retry_attempts': 3,
    'api_retry_delay': 2,

    # Safety Settings
    'require_human_approval': True,  # Always True - never auto-deploy
    'auto_deploy_threshold': None,   # Never auto-deploy without human approval
    'max_concurrent_analyses': 3,    # Parallel analysis limit
}

# ============================================================================
# Recommendation Weights
# ============================================================================

RECOMMENDATION_WEIGHTS = {
    'code_quality': 0.25,      # How well-written and safe the code is
    'performance': 0.35,       # Backtest performance metrics
    'ranking': 0.20,           # Overall strategy ranking
    'regime_match': 0.10,      # Match with current market regime
    'consistency': 0.10        # Performance consistency across pairs/timeframes
}

# ============================================================================
# Risk Assessment Thresholds
# ============================================================================

RISK_THRESHOLDS = {
    'low': {
        'max_drawdown': 10.0,
        'min_sharpe': 1.5,
        'min_win_rate': 55.0,
        'min_profit_factor': 1.5
    },
    'medium': {
        'max_drawdown': 20.0,
        'min_sharpe': 1.0,
        'min_win_rate': 50.0,
        'min_profit_factor': 1.3
    },
    'high': {
        'max_drawdown': 30.0,
        'min_sharpe': 0.8,
        'min_win_rate': 45.0,
        'min_profit_factor': 1.2
    }
}

# ============================================================================
# Analysis Prompt Templates
# ============================================================================

CODE_ANALYSIS_PROMPT_TEMPLATE = """You are an expert cryptocurrency trading strategy analyst with deep knowledge of technical analysis, risk management, and quantitative trading.

Analyze this Freqtrade strategy code and provide a comprehensive assessment.

STRATEGY INFORMATION:
Name: {strategy_name}
Repository: {repository_url}

CODE:
```python
{strategy_code}
```

BACKTEST PERFORMANCE:
- Total Profit: {total_profit}%
- Sharpe Ratio: {sharpe_ratio}
- Max Drawdown: {max_drawdown}%
- Win Rate: {win_rate}%
- Total Trades: {total_trades}
- Profit Factor: {profit_factor}

Please provide your analysis in the following structured format:

1. STRATEGY TYPE: Classify the strategy (e.g., trend-following, mean-reversion, breakout, scalping, hybrid)

2. KEY INDICATORS: List all technical indicators used and explain how they work together

3. ENTRY LOGIC: Summarize the conditions that trigger buy signals

4. EXIT LOGIC: Summarize the conditions that trigger sell signals (including stoploss, ROI, trailing stop)

5. RISK MANAGEMENT: Evaluate the stoploss, ROI table, trailing stop, and position sizing approach

6. STRENGTHS: What does this strategy do particularly well? What makes it potentially profitable?

7. WEAKNESSES: What are the limitations, risks, or potential issues with this strategy?

8. OPTIMAL MARKET CONDITIONS: In what market conditions (trending, ranging, volatile, calm) should this strategy perform best?

9. RISK ASSESSMENT: Rate the overall risk level as LOW, MEDIUM, or HIGH with detailed reasoning

10. DEPLOYMENT RECOMMENDATION: Should this strategy be deployed? Choose one:
    - DEPLOY: Strong recommendation to deploy
    - CONDITIONAL_DEPLOY: Deploy with caution or specific conditions
    - DO_NOT_DEPLOY: Do not recommend deployment

    Provide clear reasoning for your recommendation.

Be thorough, analytical, and honest in your assessment. Focus on practical trading considerations."""

PERFORMANCE_ANALYSIS_PROMPT_TEMPLATE = """You are an expert quantitative trading analyst specializing in performance evaluation and risk assessment.

Analyze these backtest results for a trading strategy and identify patterns, strengths, and risks.

STRATEGY: {strategy_name}

OVERALL PERFORMANCE:
- Total Profit: {total_profit}%
- Sharpe Ratio: {sharpe_ratio}
- Sortino Ratio: {sortino_ratio}
- Calmar Ratio: {calmar_ratio}
- Max Drawdown: {max_drawdown}%
- Win Rate: {win_rate}%
- Profit Factor: {profit_factor}
- Total Trades: {total_trades}
- Average Trade Duration: {avg_trade_duration} minutes

PERFORMANCE BY PAIR:
{pair_breakdown}

PERFORMANCE BY REGIME:
{regime_breakdown}

PERFORMANCE BY TIMEFRAME:
{timeframe_breakdown}

Please provide your analysis in the following structured format:

1. PERFORMANCE ASSESSMENT: Rate overall performance as EXCELLENT, GOOD, AVERAGE, POOR, or FAILED with detailed reasoning

2. CONSISTENCY ANALYSIS:
   - Is performance consistent across different trading pairs?
   - Is performance consistent across different market regimes?
   - Is performance consistent across different timeframes?
   - Identify any significant discrepancies

3. RED FLAGS: Are there any suspicious patterns that suggest:
   - Overfitting to historical data?
   - Curve-fitting to specific market conditions?
   - Unrealistic expectations?
   - Data quality issues?

4. STRENGTHS: What performance characteristics make this strategy reliable and trustworthy?

5. RISKS: What could cause this strategy to fail or underperform in live trading?

6. RECOMMENDED PAIRS: Which trading pairs should this strategy run on based on the performance data?

7. RECOMMENDED CAPITAL ALLOCATION: What percentage of portfolio capital should be allocated to this strategy? (0-100%)

8. DEPLOYMENT CONFIDENCE: Provide a confidence score from 0-100 for deploying this strategy, with detailed explanation

Be rigorous and skeptical in your analysis. Err on the side of caution when recommending deployment."""

# ============================================================================
# Quality Score Thresholds
# ============================================================================

QUALITY_THRESHOLDS = {
    'excellent': 0.8,
    'good': 0.6,
    'acceptable': 0.4,
    'poor': 0.2
}

# ============================================================================
# Database Configuration
# ============================================================================

# Use environment variables for database connection
# Falls back to strategy_manager database config if not specified
DB_CONFIG = {
    'host': os.getenv('POSTGRES_HOST', 'localhost'),
    'port': int(os.getenv('POSTGRES_PORT', 5434)),
    'database': os.getenv('POSTGRES_DB', 'swarm_db'),
    'user': os.getenv('POSTGRES_USER', 'swarm_user'),
    'password': os.getenv('POSTGRES_PASSWORD', '')
}

# ============================================================================
# Logging Configuration
# ============================================================================

LOG_CONFIG = {
    'level': 'INFO',
    'format': '%(asctime)s [%(levelname)s] %(name)s: %(message)s',
    'log_file': 'logs/ai_agents.log'
}

# ============================================================================
# Helper Functions
# ============================================================================

def validate_config() -> Dict[str, Any]:
    """
    Validate configuration and return any issues

    Returns:
        Dictionary with validation results
    """
    issues = []
    warnings = []

    # Check API key
    if not AI_CONFIG['claude_api_key']:
        issues.append("ANTHROPIC_API_KEY environment variable not set")

    # Check weights sum to 1.0
    weight_sum = sum(RECOMMENDATION_WEIGHTS.values())
    if abs(weight_sum - 1.0) > 0.01:
        warnings.append(f"Recommendation weights sum to {weight_sum}, not 1.0")

    # Check database config
    if not DB_CONFIG['password']:
        warnings.append("POSTGRES_PASSWORD not set, may cause connection issues")

    return {
        'valid': len(issues) == 0,
        'issues': issues,
        'warnings': warnings
    }

def get_claude_api_key() -> str:
    """
    Get Claude API key from environment or raise error

    Returns:
        API key string

    Raises:
        ValueError: If API key not found
    """
    api_key = AI_CONFIG['claude_api_key']
    if not api_key:
        raise ValueError(
            "ANTHROPIC_API_KEY environment variable not set. "
            "Please set it before running AI analysis."
        )
    return api_key

# Run validation on import
_validation = validate_config()
if _validation['warnings']:
    import warnings
    for warning in _validation['warnings']:
        warnings.warn(f"Config warning: {warning}")
