#!/usr/bin/env python3
"""
Performance Analyzer AI
Uses Claude API to analyze backtest performance and identify patterns, risks, and opportunities
"""

import logging
import re
import time
from typing import Dict, List, Optional, Any
import anthropic

from ai_agents.config import (
    AI_CONFIG,
    PERFORMANCE_ANALYSIS_PROMPT_TEMPLATE,
    get_claude_api_key
)
from ai_agents.database import db

logger = logging.getLogger(__name__)


class PerformanceAnalyzerAI:
    """Analyzes performance data using Claude API"""

    def __init__(self):
        """Initialize performance analyzer"""
        self.api_key = get_claude_api_key()
        self.client = anthropic.Anthropic(api_key=self.api_key)
        self.model = AI_CONFIG['model']
        self.max_tokens = AI_CONFIG['max_tokens']
        self.temperature = AI_CONFIG['temperature']
        self.timeout = AI_CONFIG['performance_analysis_timeout']

        logger.info(f"Initialized PerformanceAnalyzerAI with model {self.model}")

    def analyze_performance(self, strategy_id: int) -> Dict[str, Any]:
        """
        Analyze strategy performance using Claude API

        Args:
            strategy_id: Strategy ID to analyze

        Returns:
            Performance analysis dictionary
        """
        logger.info(f"Starting performance analysis for strategy {strategy_id}")

        try:
            # Get strategy info
            strategy_info = self._get_strategy_info(strategy_id)
            if not strategy_info:
                raise ValueError(f"Strategy {strategy_id} not found")

            # Get backtest results
            backtest_results = self._get_backtest_results(strategy_id)
            if not backtest_results:
                raise ValueError(f"No backtest results found for strategy {strategy_id}")

            # Get regime performance
            regime_performance = db.get_regime_performance(strategy_id)

            # Format performance data
            overall_stats = self._calculate_overall_stats(backtest_results)
            pair_breakdown = self._format_pair_breakdown(backtest_results)
            regime_breakdown = self._format_regime_breakdown(regime_performance)
            timeframe_breakdown = self._format_timeframe_breakdown(backtest_results)

            # Format prompt
            prompt = self._format_analysis_prompt(
                strategy_info,
                overall_stats,
                pair_breakdown,
                regime_breakdown,
                timeframe_breakdown
            )

            # Call Claude API
            analysis_text = self._call_claude_api(prompt)

            # Parse response
            parsed_analysis = self._parse_analysis_response(analysis_text)

            # Add metadata
            parsed_analysis['strategy_id'] = strategy_id
            parsed_analysis['strategy_name'] = strategy_info['name']
            parsed_analysis['raw_response'] = analysis_text

            logger.info(f"Completed performance analysis for strategy {strategy_id}")
            return parsed_analysis

        except Exception as e:
            logger.error(f"Error analyzing performance for strategy {strategy_id}: {e}")
            raise

    def _get_strategy_info(self, strategy_id: int) -> Optional[Dict]:
        """Get strategy information"""
        with db.get_cursor() as cursor:
            cursor.execute("""
                SELECT id, name
                FROM strategies
                WHERE id = %s
            """, (strategy_id,))

            result = cursor.fetchone()
            return dict(result) if result else None

    def _get_backtest_results(self, strategy_id: int) -> List[Dict]:
        """Get all backtest results for strategy"""
        with db.get_cursor() as cursor:
            cursor.execute("""
                SELECT *
                FROM backtest_results
                WHERE strategy_id = %s
                ORDER BY test_date DESC
            """, (strategy_id,))

            return [dict(row) for row in cursor.fetchall()]

    def _calculate_overall_stats(self, results: List[Dict]) -> Dict:
        """Calculate overall performance statistics"""
        if not results:
            return {}

        # Find best result
        best_result = max(results, key=lambda x: x.get('total_profit', 0))

        return {
            'total_profit': best_result.get('total_profit', 0.0),
            'sharpe_ratio': best_result.get('sharpe_ratio', 0.0),
            'sortino_ratio': best_result.get('sortino_ratio', 0.0),
            'calmar_ratio': best_result.get('calmar_ratio', 0.0),
            'max_drawdown': abs(best_result.get('max_drawdown', 0.0)),
            'win_rate': best_result.get('win_rate', 0.0),
            'profit_factor': best_result.get('profit_factor', 0.0),
            'total_trades': best_result.get('total_trades', 0),
            'avg_trade_duration': best_result.get('avg_trade_duration', 0)
        }

    def _format_pair_breakdown(self, results: List[Dict]) -> str:
        """Format performance breakdown by trading pair"""
        pair_stats = {}

        for result in results:
            pair = result.get('pair', 'Unknown')
            if pair not in pair_stats:
                pair_stats[pair] = []
            pair_stats[pair].append(result)

        breakdown = []
        for pair, pair_results in sorted(pair_stats.items()):
            best = max(pair_results, key=lambda x: x.get('total_profit', 0))
            breakdown.append(
                f"  {pair}: Profit={best.get('total_profit', 0):.2f}%, "
                f"Sharpe={best.get('sharpe_ratio', 0):.2f}, "
                f"Win Rate={best.get('win_rate', 0):.1f}%, "
                f"Trades={best.get('total_trades', 0)}"
            )

        return '\n'.join(breakdown) if breakdown else "  No pair-specific data available"

    def _format_regime_breakdown(self, regime_data: List[Dict]) -> str:
        """Format performance breakdown by market regime"""
        if not regime_data:
            return "  No regime-specific data available"

        breakdown = []
        for regime in regime_data:
            breakdown.append(
                f"  {regime.get('regime', 'Unknown')}: "
                f"Profit={regime.get('total_profit', 0):.2f}%, "
                f"Win Rate={regime.get('win_rate', 0):.1f}%, "
                f"Trades={regime.get('trade_count', 0)}, "
                f"Sharpe={regime.get('sharpe_ratio', 0):.2f}"
            )

        return '\n'.join(breakdown)

    def _format_timeframe_breakdown(self, results: List[Dict]) -> str:
        """Format performance breakdown by timeframe"""
        timeframe_stats = {}

        for result in results:
            tf = result.get('timeframe', 'Unknown')
            if tf not in timeframe_stats:
                timeframe_stats[tf] = []
            timeframe_stats[tf].append(result)

        breakdown = []
        for tf, tf_results in sorted(timeframe_stats.items()):
            best = max(tf_results, key=lambda x: x.get('total_profit', 0))
            breakdown.append(
                f"  {tf}: Profit={best.get('total_profit', 0):.2f}%, "
                f"Sharpe={best.get('sharpe_ratio', 0):.2f}, "
                f"Trades={best.get('total_trades', 0)}"
            )

        return '\n'.join(breakdown) if breakdown else "  No timeframe-specific data available"

    def _format_analysis_prompt(
        self,
        strategy_info: Dict,
        overall_stats: Dict,
        pair_breakdown: str,
        regime_breakdown: str,
        timeframe_breakdown: str
    ) -> str:
        """Format the Claude API prompt"""
        return PERFORMANCE_ANALYSIS_PROMPT_TEMPLATE.format(
            strategy_name=strategy_info['name'],
            total_profit=overall_stats.get('total_profit', 0.0),
            sharpe_ratio=overall_stats.get('sharpe_ratio', 0.0),
            sortino_ratio=overall_stats.get('sortino_ratio', 0.0),
            calmar_ratio=overall_stats.get('calmar_ratio', 0.0),
            max_drawdown=overall_stats.get('max_drawdown', 0.0),
            win_rate=overall_stats.get('win_rate', 0.0),
            profit_factor=overall_stats.get('profit_factor', 0.0),
            total_trades=overall_stats.get('total_trades', 0),
            avg_trade_duration=overall_stats.get('avg_trade_duration', 0),
            pair_breakdown=pair_breakdown,
            regime_breakdown=regime_breakdown,
            timeframe_breakdown=timeframe_breakdown
        )

    def _call_claude_api(self, prompt: str, retry_count: int = 0) -> str:
        """Call Claude API with retry logic"""
        try:
            logger.debug(f"Calling Claude API (attempt {retry_count + 1})")

            response = self.client.messages.create(
                model=self.model,
                max_tokens=self.max_tokens,
                temperature=self.temperature,
                messages=[{
                    "role": "user",
                    "content": prompt
                }]
            )

            analysis_text = response.content[0].text
            logger.info(f"Received {len(analysis_text)} characters from Claude API")
            return analysis_text

        except anthropic.APIError as e:
            logger.error(f"Claude API error: {e}")

            if retry_count < AI_CONFIG['api_retry_attempts']:
                wait_time = AI_CONFIG['api_retry_delay'] * (retry_count + 1)
                logger.info(f"Retrying in {wait_time} seconds...")
                time.sleep(wait_time)
                return self._call_claude_api(prompt, retry_count + 1)
            else:
                raise

        except Exception as e:
            logger.error(f"Unexpected error calling Claude API: {e}")
            raise

    def _parse_analysis_response(self, response_text: str) -> Dict[str, Any]:
        """Parse Claude's response into structured format"""
        analysis = {
            'performance_assessment': '',
            'consistency_analysis': '',
            'red_flags': [],
            'strengths': [],
            'risks': [],
            'recommended_pairs': [],
            'recommended_allocation': 0.0,
            'deployment_confidence': 0
        }

        try:
            # Extract sections
            sections = {
                'performance_assessment': r'1\.\s*PERFORMANCE ASSESSMENT:?\s*(.+?)(?=\n2\.|\n\n|$)',
                'consistency_analysis': r'2\.\s*CONSISTENCY ANALYSIS:?\s*(.+?)(?=\n3\.|\n\n|$)',
                'red_flags': r'3\.\s*RED FLAGS:?\s*(.+?)(?=\n4\.|\n\n|$)',
                'strengths': r'4\.\s*STRENGTHS:?\s*(.+?)(?=\n5\.|\n\n|$)',
                'risks': r'5\.\s*RISKS:?\s*(.+?)(?=\n6\.|\n\n|$)',
                'recommended_pairs': r'6\.\s*RECOMMENDED PAIRS:?\s*(.+?)(?=\n7\.|\n\n|$)',
                'recommended_allocation': r'7\.\s*RECOMMENDED CAPITAL ALLOCATION:?\s*(.+?)(?=\n8\.|\n\n|$)',
                'deployment_confidence': r'8\.\s*DEPLOYMENT CONFIDENCE:?\s*(.+?)(?=\n|$)'
            }

            for key, pattern in sections.items():
                match = re.search(pattern, response_text, re.DOTALL | re.IGNORECASE)
                if match:
                    content = match.group(1).strip()

                    if key in ['red_flags', 'strengths', 'risks']:
                        analysis[key] = self._extract_bullet_points(content)
                    elif key == 'recommended_pairs':
                        analysis[key] = self._extract_pairs(content)
                    elif key == 'recommended_allocation':
                        analysis[key] = self._extract_percentage(content)
                    elif key == 'deployment_confidence':
                        analysis[key] = self._extract_confidence_score(content)
                    else:
                        analysis[key] = content

            logger.info("Successfully parsed performance analysis response")
            return analysis

        except Exception as e:
            logger.error(f"Error parsing analysis response: {e}")
            analysis['raw_text'] = response_text
            return analysis

    def _extract_bullet_points(self, text: str) -> List[str]:
        """Extract bullet points from text"""
        lines = text.split('\n')
        points = []

        for line in lines:
            line = line.strip()
            line = re.sub(r'^[-•*]\s*', '', line)
            if line and len(line) > 10:
                points.append(line)

        return points if points else [text]

    def _extract_pairs(self, text: str) -> List[str]:
        """Extract trading pairs from text"""
        # Look for patterns like BTC/USDT, ETH/USDT
        pairs = re.findall(r'\b[A-Z]{2,5}/[A-Z]{2,5}\b', text)
        return list(set(pairs)) if pairs else []

    def _extract_percentage(self, text: str) -> float:
        """Extract percentage value from text"""
        # Look for number followed by %
        match = re.search(r'(\d+(?:\.\d+)?)\s*%', text)
        if match:
            return float(match.group(1))

        # Look for standalone number
        match = re.search(r'(\d+(?:\.\d+)?)', text)
        if match:
            value = float(match.group(1))
            # If it's > 1, assume it's already a percentage
            return value if value <= 100 else 0.0

        return 0.0

    def _extract_confidence_score(self, text: str) -> int:
        """Extract confidence score from text"""
        # Look for number 0-100
        match = re.search(r'(\d+)', text)
        if match:
            score = int(match.group(1))
            return max(0, min(100, score))  # Clamp to 0-100
        return 50  # Default middle score


if __name__ == '__main__':
    # Test performance analyzer
    logging.basicConfig(level=logging.INFO)

    analyzer = PerformanceAnalyzerAI()

    # Analyze first strategy with backtest results
    with db.get_cursor() as cursor:
        cursor.execute("""
            SELECT DISTINCT s.id, s.name
            FROM strategies s
            JOIN backtest_results br ON s.id = br.strategy_id
            WHERE s.id > 1
            ORDER BY s.id
            LIMIT 1
        """)
        result = cursor.fetchone()

        if result:
            strategy_id = result['id']
            strategy_name = result['name']

            print(f"\nAnalyzing performance for: {strategy_name} (ID: {strategy_id})\n")

            try:
                analysis = analyzer.analyze_performance(strategy_id)

                print("=" * 80)
                print("PERFORMANCE ANALYSIS RESULTS")
                print("=" * 80)
                print(f"\nPerformance Assessment:")
                print(f"  {analysis['performance_assessment']}")
                print(f"\nConsistency Analysis:")
                print(f"  {analysis['consistency_analysis']}")
                print(f"\nRed Flags ({len(analysis['red_flags'])}):")
                for flag in analysis['red_flags']:
                    print(f"  - {flag}")
                print(f"\nStrengths ({len(analysis['strengths'])}):")
                for strength in analysis['strengths']:
                    print(f"  - {strength}")
                print(f"\nRisks ({len(analysis['risks'])}):")
                for risk in analysis['risks']:
                    print(f"  - {risk}")
                print(f"\nRecommended Pairs: {', '.join(analysis['recommended_pairs'])}")
                print(f"Recommended Allocation: {analysis['recommended_allocation']}%")
                print(f"Deployment Confidence: {analysis['deployment_confidence']}/100")

            except Exception as e:
                print(f"Error: {e}")
        else:
            print("No strategies with backtest results found")
