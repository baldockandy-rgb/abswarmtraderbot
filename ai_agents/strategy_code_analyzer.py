#!/usr/bin/env python3
"""
Strategy Code Analyzer
Uses Claude API to analyze trading strategy code for quality, logic, and deployment suitability
"""

import logging
import re
import time
from pathlib import Path
from typing import Dict, Optional, Any
import anthropic

from ai_agents.config import (
    AI_CONFIG,
    CODE_ANALYSIS_PROMPT_TEMPLATE,
    RISK_THRESHOLDS,
    get_claude_api_key
)
from ai_agents.database import db

logger = logging.getLogger(__name__)


class StrategyCodeAnalyzer:
    """Analyzes strategy code using Claude API"""

    def __init__(self):
        """Initialize code analyzer"""
        self.api_key = get_claude_api_key()
        self.client = anthropic.Anthropic(api_key=self.api_key)
        self.model = AI_CONFIG['model']
        self.max_tokens = AI_CONFIG['max_tokens']
        self.temperature = AI_CONFIG['temperature']
        self.timeout = AI_CONFIG['code_analysis_timeout']

        logger.info(f"Initialized StrategyCodeAnalyzer with model {self.model}")

    def analyze_strategy(self, strategy_id: int) -> Dict[str, Any]:
        """
        Analyze a strategy's code using Claude API

        Args:
            strategy_id: Strategy ID to analyze

        Returns:
            Analysis dictionary with structured results
        """
        logger.info(f"Starting code analysis for strategy {strategy_id}")

        try:
            # Get strategy info from database
            strategy_info = self._get_strategy_info(strategy_id)
            if not strategy_info:
                raise ValueError(f"Strategy {strategy_id} not found in database")

            # Read strategy code
            code = self._read_strategy_code(strategy_info['file_path'])
            if not code:
                raise ValueError(f"Could not read strategy code from {strategy_info['file_path']}")

            # Get backtest performance
            backtest = db.get_best_backtest_for_strategy(strategy_id)
            if not backtest:
                logger.warning(f"No backtest results found for strategy {strategy_id}")
                backtest = self._get_default_backtest_data()

            # Format prompt
            prompt = self._format_analysis_prompt(strategy_info, code, backtest)

            # Call Claude API
            analysis_text = self._call_claude_api(prompt)

            # Parse response into structured format
            parsed_analysis = self._parse_analysis_response(analysis_text)

            # Add metadata
            parsed_analysis['strategy_id'] = strategy_id
            parsed_analysis['strategy_name'] = strategy_info['name']
            parsed_analysis['ai_model_version'] = self.model
            parsed_analysis['raw_response'] = analysis_text

            logger.info(f"Completed code analysis for strategy {strategy_id}")
            return parsed_analysis

        except Exception as e:
            logger.error(f"Error analyzing strategy {strategy_id}: {e}")
            raise

    def _get_strategy_info(self, strategy_id: int) -> Optional[Dict]:
        """Get strategy information from database"""
        with db.get_cursor() as cursor:
            cursor.execute("""
                SELECT id, name, file_path, repository_url, description
                FROM strategies
                WHERE id = %s
            """, (strategy_id,))

            result = cursor.fetchone()
            return dict(result) if result else None

    def _read_strategy_code(self, file_path: str) -> Optional[str]:
        """
        Read strategy code from file

        Args:
            file_path: Path to strategy file

        Returns:
            Strategy code as string or None
        """
        try:
            path = Path(file_path)
            if not path.exists():
                # Try relative to project root
                path = Path.cwd() / file_path

            if not path.exists():
                logger.error(f"Strategy file not found: {file_path}")
                return None

            with open(path, 'r', encoding='utf-8') as f:
                code = f.read()

            logger.info(f"Read {len(code)} characters from {file_path}")
            return code

        except Exception as e:
            logger.error(f"Error reading strategy code: {e}")
            return None

    def _get_default_backtest_data(self) -> Dict:
        """Return default backtest data when no results available"""
        return {
            'total_profit': 0.0,
            'sharpe_ratio': 0.0,
            'max_drawdown': 0.0,
            'win_rate': 0.0,
            'total_trades': 0,
            'profit_factor': 0.0
        }

    def _format_analysis_prompt(self, strategy_info: Dict, code: str, backtest: Dict) -> str:
        """
        Format the Claude API prompt

        Args:
            strategy_info: Strategy metadata
            code: Strategy code
            backtest: Backtest results

        Returns:
            Formatted prompt string
        """
        return CODE_ANALYSIS_PROMPT_TEMPLATE.format(
            strategy_name=strategy_info['name'],
            repository_url=strategy_info.get('repository_url', 'Unknown'),
            strategy_code=code,
            total_profit=backtest.get('total_profit', 0.0),
            sharpe_ratio=backtest.get('sharpe_ratio', 0.0),
            max_drawdown=abs(backtest.get('max_drawdown', 0.0)),
            win_rate=backtest.get('win_rate', 0.0),
            total_trades=backtest.get('total_trades', 0),
            profit_factor=backtest.get('profit_factor', 0.0)
        )

    def _call_claude_api(self, prompt: str, retry_count: int = 0) -> str:
        """
        Call Claude API with retry logic

        Args:
            prompt: Analysis prompt
            retry_count: Current retry attempt

        Returns:
            Claude's response text
        """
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

            # Extract text from response
            analysis_text = response.content[0].text

            logger.info(f"Received {len(analysis_text)} characters from Claude API")
            return analysis_text

        except anthropic.APIError as e:
            logger.error(f"Claude API error: {e}")

            # Retry logic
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
        """
        Parse Claude's response into structured format

        Args:
            response_text: Raw response from Claude

        Returns:
            Parsed analysis dictionary
        """
        analysis = {
            'code_analysis': {},
            'overall_assessment': '',
            'strengths': [],
            'weaknesses': [],
            'risk_level': 'MEDIUM',
            'optimal_conditions': '',
            'deployment_recommendation': 'CONDITIONAL_DEPLOY'
        }

        try:
            # Extract sections using regex patterns
            sections = {
                'strategy_type': r'1\.\s*STRATEGY TYPE:?\s*(.+?)(?=\n2\.|\n\n|$)',
                'key_indicators': r'2\.\s*KEY INDICATORS:?\s*(.+?)(?=\n3\.|\n\n|$)',
                'entry_logic': r'3\.\s*ENTRY LOGIC:?\s*(.+?)(?=\n4\.|\n\n|$)',
                'exit_logic': r'4\.\s*EXIT LOGIC:?\s*(.+?)(?=\n5\.|\n\n|$)',
                'risk_management': r'5\.\s*RISK MANAGEMENT:?\s*(.+?)(?=\n6\.|\n\n|$)',
                'strengths': r'6\.\s*STRENGTHS:?\s*(.+?)(?=\n7\.|\n\n|$)',
                'weaknesses': r'7\.\s*WEAKNESSES:?\s*(.+?)(?=\n8\.|\n\n|$)',
                'optimal_conditions': r'8\.\s*OPTIMAL MARKET CONDITIONS:?\s*(.+?)(?=\n9\.|\n\n|$)',
                'risk_assessment': r'9\.\s*RISK ASSESSMENT:?\s*(.+?)(?=\n10\.|\n\n|$)',
                'deployment_recommendation': r'10\.\s*DEPLOYMENT RECOMMENDATION:?\s*(.+?)(?=\n|$)'
            }

            for key, pattern in sections.items():
                match = re.search(pattern, response_text, re.DOTALL | re.IGNORECASE)
                if match:
                    content = match.group(1).strip()

                    if key == 'strengths':
                        # Parse bullet points
                        analysis['strengths'] = self._extract_bullet_points(content)
                    elif key == 'weaknesses':
                        analysis['weaknesses'] = self._extract_bullet_points(content)
                    elif key == 'risk_assessment':
                        # Extract risk level
                        analysis['risk_level'] = self._extract_risk_level(content)
                        analysis['code_analysis']['risk_assessment'] = content
                    elif key == 'optimal_conditions':
                        analysis['optimal_conditions'] = content
                    elif key == 'deployment_recommendation':
                        analysis['deployment_recommendation'] = self._extract_recommendation_action(content)
                        analysis['code_analysis']['deployment_recommendation'] = content
                    else:
                        analysis['code_analysis'][key] = content

            # Create overall assessment
            analysis['overall_assessment'] = self._create_overall_assessment(analysis)

            logger.info("Successfully parsed Claude's analysis response")
            return analysis

        except Exception as e:
            logger.error(f"Error parsing analysis response: {e}")
            # Return basic structure with raw text
            analysis['code_analysis']['raw_text'] = response_text
            analysis['overall_assessment'] = "Failed to parse structured analysis"
            return analysis

    def _extract_bullet_points(self, text: str) -> list:
        """Extract bullet points from text"""
        # Split by common bullet markers
        lines = text.split('\n')
        points = []

        for line in lines:
            line = line.strip()
            # Remove bullet markers
            line = re.sub(r'^[-•*]\s*', '', line)
            if line and len(line) > 10:  # Ignore short lines
                points.append(line)

        return points if points else [text]

    def _extract_risk_level(self, text: str) -> str:
        """Extract risk level from text"""
        text_upper = text.upper()
        if 'HIGH' in text_upper:
            return 'HIGH'
        elif 'LOW' in text_upper:
            return 'LOW'
        else:
            return 'MEDIUM'

    def _extract_recommendation_action(self, text: str) -> str:
        """Extract recommendation action from text"""
        text_upper = text.upper()
        if 'DO_NOT_DEPLOY' in text_upper or 'DO NOT DEPLOY' in text_upper:
            return 'DO_NOT_DEPLOY'
        elif 'CONDITIONAL' in text_upper:
            return 'CONDITIONAL_DEPLOY'
        elif 'DEPLOY' in text_upper:
            return 'DEPLOY'
        else:
            return 'CONDITIONAL_DEPLOY'  # Default to cautious

    def _create_overall_assessment(self, analysis: Dict) -> str:
        """Create overall assessment summary"""
        risk = analysis['risk_level']
        recommendation = analysis['deployment_recommendation']
        strengths_count = len(analysis['strengths'])
        weaknesses_count = len(analysis['weaknesses'])

        assessment = f"Risk Level: {risk} | Recommendation: {recommendation.replace('_', ' ').title()} | "
        assessment += f"Strengths: {strengths_count} | Weaknesses: {weaknesses_count}"

        return assessment


if __name__ == '__main__':
    # Test code analyzer
    logging.basicConfig(level=logging.INFO)

    analyzer = StrategyCodeAnalyzer()

    # Analyze first strategy in database
    with db.get_cursor() as cursor:
        cursor.execute("SELECT id, name FROM strategies WHERE id > 1 ORDER BY id LIMIT 1")
        result = cursor.fetchone()

        if result:
            strategy_id = result['id']
            strategy_name = result['name']

            print(f"\nAnalyzing strategy: {strategy_name} (ID: {strategy_id})\n")

            try:
                analysis = analyzer.analyze_strategy(strategy_id)

                print("=" * 80)
                print("ANALYSIS RESULTS")
                print("=" * 80)
                print(f"\nOverall Assessment: {analysis['overall_assessment']}")
                print(f"\nRisk Level: {analysis['risk_level']}")
                print(f"Recommendation: {analysis['deployment_recommendation']}")
                print(f"\nStrengths ({len(analysis['strengths'])}):")
                for strength in analysis['strengths']:
                    print(f"  - {strength}")
                print(f"\nWeaknesses ({len(analysis['weaknesses'])}):")
                for weakness in analysis['weaknesses']:
                    print(f"  - {weakness}")
                print(f"\nOptimal Conditions:")
                print(f"  {analysis['optimal_conditions']}")

                # Store in database
                analysis_id = db.insert_strategy_analysis(analysis)
                print(f"\nAnalysis stored in database with ID: {analysis_id}")

            except Exception as e:
                print(f"Error: {e}")
        else:
            print("No strategies found in database")
