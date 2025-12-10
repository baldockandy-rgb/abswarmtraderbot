"""
Strategy Validation Pipeline
Validates downloaded strategies for safety and compliance
Phase 1: Automated Validation
"""

import ast
import logging
from pathlib import Path
from typing import Dict, List, Tuple
import re

from .config import DANGEROUS_PATTERNS, REQUIRED_PATTERNS
from .database import db

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class StrategyValidator:
    """
    Validates strategies before backtesting
    Multi-level security and compliance checks
    """

    def __init__(self):
        self.dangerous_patterns = DANGEROUS_PATTERNS
        self.required_patterns = REQUIRED_PATTERNS

    def full_validation(self, strategy_path: Path, strategy_id: int = None) -> Dict:
        """
        Complete validation suite
        Returns: {passed: bool, results: Dict, errors: List[str]}
        """
        logger.info(f"Validating strategy: {strategy_path.name}")

        results = {
            'strategy_path': str(strategy_path),
            'passed': False,
            'checks': {},
            'errors': [],
            'warnings': []
        }

        # 1. File exists check
        if not strategy_path.exists():
            results['errors'].append(f"Strategy file not found: {strategy_path}")
            return results

        # Read strategy code
        try:
            with open(strategy_path, 'r', encoding='utf-8') as f:
                code = f.read()
        except Exception as e:
            results['errors'].append(f"Failed to read file: {e}")
            return results

        # 2. Syntax validation
        syntax_result = self.validate_syntax(code)
        results['checks']['syntax'] = syntax_result
        if not syntax_result['passed']:
            results['errors'].extend(syntax_result['errors'])

        # 3. Security scan
        security_result = self.scan_for_malicious_code(code)
        results['checks']['security'] = security_result
        if not security_result['passed']:
            results['errors'].extend(security_result['errors'])
        results['warnings'].extend(security_result.get('warnings', []))

        # 4. Freqtrade compliance
        compliance_result = self.check_freqtrade_compliance(code)
        results['checks']['compliance'] = compliance_result
        if not compliance_result['passed']:
            results['errors'].extend(compliance_result['errors'])

        # 5. Structure analysis
        structure_result = self.analyze_structure(code)
        results['checks']['structure'] = structure_result
        results['warnings'].extend(structure_result.get('warnings', []))

        # Overall pass/fail
        results['passed'] = all(
            check.get('passed', False)
            for check in results['checks'].values()
        )

        # Update database if strategy_id provided
        if strategy_id:
            status = 'validated' if results['passed'] else 'validation_failed'
            error_msg = '\n'.join(results['errors']) if results['errors'] else None

            # Update strategy status
            db.update_strategy_status(strategy_id, status)

            # Update version validation status
            with db.get_cursor() as cursor:
                cursor.execute("""
                    UPDATE strategy_versions
                    SET validation_status = %s,
                        validation_errors = %s
                    WHERE strategy_id = %s
                    ORDER BY discovered_at DESC
                    LIMIT 1
                """, (
                    'passed' if results['passed'] else 'failed',
                    error_msg,
                    strategy_id
                ))

        logger.info(f"Validation {'PASSED' if results['passed'] else 'FAILED'}: {strategy_path.name}")
        return results

    def validate_syntax(self, code: str) -> Dict:
        """Validate Python syntax"""
        result = {'passed': False, 'errors': []}

        try:
            compile(code, '<strategy>', 'exec')
            ast.parse(code)
            result['passed'] = True
        except SyntaxError as e:
            result['errors'].append(f"Syntax error at line {e.lineno}: {e.msg}")
        except Exception as e:
            result['errors'].append(f"Compilation error: {str(e)}")

        return result

    def scan_for_malicious_code(self, code: str) -> Dict:
        """
        Advanced security scanning
        Looks for dangerous patterns and suspicious code
        """
        result = {
            'passed': True,
            'errors': [],
            'warnings': []
        }

        # Check for dangerous patterns in raw code
        for pattern in self.dangerous_patterns:
            if pattern in code:
                # Check if it's in a comment or string
                if self.is_in_comment_or_string(code, pattern):
                    result['warnings'].append(
                        f"Pattern '{pattern}' found in comment/string (probably safe)"
                    )
                else:
                    result['errors'].append(
                        f"Dangerous code pattern detected: {pattern}"
                    )
                    result['passed'] = False

        # AST-based analysis for more sophisticated checks
        try:
            tree = ast.parse(code)

            # Check for dangerous imports
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        if alias.name in ['os', 'subprocess', 'sys']:
                            result['warnings'].append(
                                f"Potentially dangerous import: {alias.name}"
                            )

                # Check for dangerous function calls
                if isinstance(node, ast.Call):
                    if hasattr(node.func, 'id'):
                        if node.func.id in ['eval', 'exec', '__import__', 'compile']:
                            result['errors'].append(
                                f"Dangerous function call: {node.func.id}"
                            )
                            result['passed'] = False

        except Exception as e:
            result['warnings'].append(f"AST analysis failed: {e}")

        return result

    def check_freqtrade_compliance(self, code: str) -> Dict:
        """
        Check if strategy complies with Freqtrade requirements
        """
        result = {'passed': True, 'errors': []}

        # Check for required patterns
        for pattern in self.required_patterns:
            if pattern not in code:
                result['errors'].append(f"Missing required pattern: {pattern}")
                result['passed'] = False

        # Check for IStrategy class
        try:
            tree = ast.parse(code)
            found_istrategy_class = False

            for node in ast.walk(tree):
                if isinstance(node, ast.ClassDef):
                    # Check if class inherits from IStrategy
                    for base in node.bases:
                        if hasattr(base, 'id') and base.id == 'IStrategy':
                            found_istrategy_class = True
                            break

            if not found_istrategy_class:
                result['errors'].append("No class inheriting from IStrategy found")
                result['passed'] = False

        except Exception as e:
            result['errors'].append(f"Failed to parse class structure: {e}")
            result['passed'] = False

        return result

    def analyze_structure(self, code: str) -> Dict:
        """
        Analyze strategy structure and provide insights
        """
        result = {
            'passed': True,
            'warnings': [],
            'info': {}
        }

        try:
            tree = ast.parse(code)

            # Count methods
            method_count = 0
            required_methods = {
                'populate_indicators': False,
                'populate_entry_trend': False,
                'populate_exit_trend': False
            }

            for node in ast.walk(tree):
                if isinstance(node, ast.FunctionDef):
                    method_count += 1
                    if node.name in required_methods:
                        required_methods[node.name] = True

            result['info']['method_count'] = method_count
            result['info']['required_methods'] = required_methods

            # Check for missing optional but recommended methods
            if not required_methods.get('populate_exit_trend', False):
                result['warnings'].append(
                    "Strategy doesn't define populate_exit_trend (uses default)"
                )

            # Count lines of code
            lines = code.split('\n')
            result['info']['lines_of_code'] = len(lines)
            result['info']['complexity'] = self.estimate_complexity(len(lines))

        except Exception as e:
            result['warnings'].append(f"Structure analysis incomplete: {e}")

        return result

    def estimate_complexity(self, lines_of_code: int) -> str:
        """Estimate strategy complexity based on LOC"""
        if lines_of_code < 200:
            return "simple"
        elif lines_of_code < 500:
            return "moderate"
        elif lines_of_code < 1000:
            return "complex"
        else:
            return "very_complex"

    def is_in_comment_or_string(self, code: str, pattern: str) -> bool:
        """
        Check if pattern appears only in comments or strings
        Simple heuristic check
        """
        lines = code.split('\n')
        for line in lines:
            if pattern in line:
                stripped = line.strip()
                # Check if line is a comment
                if stripped.startswith('#'):
                    continue
                # Check if in triple-quoted string
                if '"""' in line or "'''" in line:
                    continue
                # Pattern found outside comments/strings
                return False
        return True


def validate_all_strategies():
    """
    Validate all strategies in discovered status
    """
    validator = StrategyValidator()
    db.connect()

    try:
        strategies = db.get_all_strategies(status='discovered')
        logger.info(f"Found {len(strategies)} strategies to validate")

        results = []
        for strategy in strategies:
            strategy_path = Path(strategy['file_path'])
            if strategy_path.exists():
                result = validator.full_validation(strategy_path, strategy['id'])
                results.append({
                    'name': strategy['name'],
                    'passed': result['passed'],
                    'errors': len(result['errors']),
                    'warnings': len(result['warnings'])
                })
            else:
                logger.error(f"Strategy file not found: {strategy_path}")

        # Summary
        passed = sum(1 for r in results if r['passed'])
        failed = len(results) - passed

        print(f"\n{'='*60}")
        print(f"Validation Summary")
        print(f"{'='*60}")
        print(f"Total: {len(results)}")
        print(f"Passed: {passed}")
        print(f"Failed: {failed}")

        for result in results:
            status = "✓" if result['passed'] else "✗"
            print(f"{status} {result['name']}: {result['errors']} errors, {result['warnings']} warnings")

    finally:
        db.close()


if __name__ == "__main__":
    validate_all_strategies()
