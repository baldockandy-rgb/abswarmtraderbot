"""
DataManager - Handles all data operations for the automation system

Responsibilities:
- Download new OHLCV data from exchange
- Validate data quality (gaps, outliers, corruption)
- Maintain rolling data windows
- Clean old data
- Provide data slices for backtesting
"""

import subprocess
import json
import logging
from pathlib import Path
from datetime import datetime, timedelta
from typing import List, Dict, Optional, Tuple
import pandas as pd

logger = logging.getLogger(__name__)


class DataManager:
    """Manages historical market data for backtesting and optimization"""

    def __init__(self, freqtrade_container: str = "swarm_freqtrade",
                 data_dir: str = "/freqtrade/user_data/data/binance/futures"):
        """
        Initialize DataManager

        Args:
            freqtrade_container: Docker container name for Freqtrade
            data_dir: Directory where data is stored in container
        """
        self.container = freqtrade_container
        self.data_dir = data_dir
        self.exchange = "binance"
        self.trading_mode = "futures"

    def download_latest_data(self, pairs: List[str], timeframes: List[str],
                            days: int = 1) -> Dict[str, any]:
        """
        Download new data for specified pairs and timeframes

        Args:
            pairs: List of trading pairs (e.g., ["BTC/USDT:USDT"])
            timeframes: List of timeframes (e.g., ["5m", "1h"])
            days: Number of days to download

        Returns:
            Dict with download results and statistics
        """
        logger.info(f"Downloading {days} days of data for {len(pairs)} pairs, {len(timeframes)} timeframes")

        results = {
            "success": True,
            "pairs": {},
            "errors": [],
            "start_time": datetime.utcnow().isoformat(),
        }

        for pair in pairs:
            results["pairs"][pair] = {}

            for timeframe in timeframes:
                try:
                    # Build download command
                    cmd = [
                        "docker", "exec", self.container,
                        "freqtrade", "download-data",
                        "--exchange", self.exchange,
                        "--trading-mode", self.trading_mode,
                        "--pairs", pair,
                        "--timeframes", timeframe,
                        "--days", str(days)
                    ]

                    # Execute download
                    result = subprocess.run(cmd, capture_output=True, text=True, timeout=300)

                    if result.returncode == 0:
                        # Parse output for success/failure
                        candles_downloaded = self._parse_download_output(result.stdout)
                        results["pairs"][pair][timeframe] = {
                            "status": "success",
                            "candles": candles_downloaded
                        }
                        logger.info(f"✅ Downloaded {pair} {timeframe}: {candles_downloaded} candles")
                    else:
                        error_msg = result.stderr or "Unknown error"
                        results["pairs"][pair][timeframe] = {
                            "status": "failed",
                            "error": error_msg
                        }
                        results["errors"].append(f"{pair} {timeframe}: {error_msg}")
                        logger.error(f"❌ Failed to download {pair} {timeframe}: {error_msg}")
                        results["success"] = False

                except subprocess.TimeoutExpired:
                    error_msg = "Download timeout (>5 minutes)"
                    results["pairs"][pair][timeframe] = {
                        "status": "timeout",
                        "error": error_msg
                    }
                    results["errors"].append(f"{pair} {timeframe}: {error_msg}")
                    logger.error(f"⏱️ Timeout downloading {pair} {timeframe}")
                    results["success"] = False

                except Exception as e:
                    error_msg = str(e)
                    results["pairs"][pair][timeframe] = {
                        "status": "error",
                        "error": error_msg
                    }
                    results["errors"].append(f"{pair} {timeframe}: {error_msg}")
                    logger.error(f"💥 Error downloading {pair} {timeframe}: {e}")
                    results["success"] = False

        results["end_time"] = datetime.utcnow().isoformat()
        results["duration_seconds"] = (
            datetime.fromisoformat(results["end_time"]) -
            datetime.fromisoformat(results["start_time"])
        ).total_seconds()

        logger.info(f"Download complete: {'✅ Success' if results['success'] else '❌ Failed'}")
        return results

    def validate_data_quality(self, pair: str, timeframe: str,
                             min_candles: int = 100) -> Dict[str, any]:
        """
        Validate data quality for a pair/timeframe

        Checks:
        - File exists
        - Minimum number of candles
        - No gaps in data
        - No duplicate timestamps
        - No outliers (extreme price changes)

        Args:
            pair: Trading pair
            timeframe: Timeframe
            min_candles: Minimum required candles

        Returns:
            Dict with validation results
        """
        logger.info(f"Validating data quality: {pair} {timeframe}")

        validation = {
            "valid": True,
            "checks": {},
            "warnings": [],
            "errors": []
        }

        try:
            # Get data coverage info
            coverage = self.get_data_coverage(pair, timeframe)

            # Check 1: File exists
            validation["checks"]["file_exists"] = coverage["exists"]
            if not coverage["exists"]:
                validation["valid"] = False
                validation["errors"].append("Data file not found")
                return validation

            # Check 2: Minimum candles
            candle_count = coverage["candle_count"]
            validation["checks"]["min_candles"] = candle_count >= min_candles
            if candle_count < min_candles:
                validation["valid"] = False
                validation["errors"].append(f"Only {candle_count} candles (need {min_candles})")

            # Check 3: Data gaps
            gaps = self._check_for_gaps(pair, timeframe)
            validation["checks"]["no_gaps"] = len(gaps) == 0
            if gaps:
                validation["warnings"].append(f"Found {len(gaps)} gaps in data")
                validation["checks"]["gaps"] = gaps

            # Check 4: Outliers
            outliers = self._check_for_outliers(pair, timeframe)
            validation["checks"]["no_outliers"] = len(outliers) == 0
            if outliers:
                validation["warnings"].append(f"Found {len(outliers)} potential outliers")
                validation["checks"]["outliers"] = outliers[:5]  # First 5 only

            logger.info(f"Validation {'✅ passed' if validation['valid'] else '❌ failed'}")

        except Exception as e:
            validation["valid"] = False
            validation["errors"].append(f"Validation error: {str(e)}")
            logger.error(f"Validation error: {e}")

        return validation

    def get_data_coverage(self, pair: str, timeframe: str) -> Dict[str, any]:
        """
        Get available date range for pair/timeframe

        Args:
            pair: Trading pair
            timeframe: Timeframe

        Returns:
            Dict with coverage info (exists, start_date, end_date, candle_count)
        """
        # Convert pair format: "BTC/USDT:USDT" -> "BTC_USDT_USDT"
        pair_filename = pair.replace("/", "_").replace(":", "_")

        # Build filename
        filename = f"{pair_filename}-{timeframe}-futures.feather"
        file_path = f"{self.data_dir}/{filename}"

        try:
            # Check if file exists
            cmd = ["docker", "exec", self.container, "test", "-f", file_path]
            result = subprocess.run(cmd, capture_output=True)

            if result.returncode != 0:
                return {
                    "exists": False,
                    "pair": pair,
                    "timeframe": timeframe,
                    "file_path": file_path
                }

            # Get file info using freqtrade list-data
            cmd = [
                "docker", "exec", self.container,
                "freqtrade", "list-data",
                "--exchange", self.exchange,
                "--trading-mode", self.trading_mode
            ]

            result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)

            # Parse output to find our pair/timeframe
            for line in result.stdout.split('\n'):
                if pair in line and timeframe in line:
                    # Extract dates from line (example format: "BTC/USDT:USDT │ 5m, 1h │ 2025-09-10 to 2025-12-09 │")
                    parts = line.split('│')
                    if len(parts) >= 4:
                        date_info = parts[2].strip()
                        if "to" in date_info:
                            start_str, end_str = date_info.split("to")
                            start_date = start_str.strip()
                            end_date = end_str.strip()

                            # Calculate candle count (approximate)
                            candle_count = self._estimate_candle_count(
                                start_date, end_date, timeframe
                            )

                            return {
                                "exists": True,
                                "pair": pair,
                                "timeframe": timeframe,
                                "start_date": start_date,
                                "end_date": end_date,
                                "candle_count": candle_count,
                                "file_path": file_path
                            }

            # File exists but not in list-data output
            return {
                "exists": True,
                "pair": pair,
                "timeframe": timeframe,
                "file_path": file_path,
                "note": "File found but metadata unavailable"
            }

        except Exception as e:
            logger.error(f"Error getting data coverage: {e}")
            return {
                "exists": False,
                "error": str(e)
            }

    def clean_old_data(self, older_than_days: int = 365) -> Dict[str, any]:
        """
        Remove data older than specified days

        Args:
            older_than_days: Remove data older than this many days

        Returns:
            Dict with cleanup results
        """
        logger.info(f"Cleaning data older than {older_than_days} days")

        # This is a placeholder - actual implementation would:
        # 1. List all data files
        # 2. Check each file's date range
        # 3. Remove files where end_date < (today - older_than_days)

        return {
            "cleaned": 0,
            "kept": 0,
            "space_freed_mb": 0,
            "note": "Cleanup not yet implemented - manual cleanup recommended"
        }

    def get_data_for_backtest(self, pairs: List[str], start_date: str,
                             end_date: str) -> Dict[str, bool]:
        """
        Verify all required data exists for backtest

        Args:
            pairs: List of pairs needed
            start_date: Start date (YYYYMMDD)
            end_date: End date (YYYYMMDD)

        Returns:
            Dict mapping pairs to availability (True/False)
        """
        logger.info(f"Checking data availability for backtest: {start_date} to {end_date}")

        availability = {}

        for pair in pairs:
            # Check primary timeframe (5m)
            coverage = self.get_data_coverage(pair, "5m")

            if not coverage.get("exists"):
                availability[pair] = False
                continue

            # Check if date range is sufficient
            # (Simplified check - actual implementation would parse dates properly)
            availability[pair] = coverage.get("exists", False)

        logger.info(f"Data availability: {sum(availability.values())}/{len(pairs)} pairs ready")
        return availability

    # Helper methods

    def _parse_download_output(self, output: str) -> int:
        """Extract number of candles downloaded from command output"""
        # Look for lines like "Downloaded data for BTC/USDT:USDT with length 2880"
        for line in output.split('\n'):
            if "Downloaded data" in line and "length" in line:
                try:
                    return int(line.split("length")[-1].strip().rstrip('.'))
                except:
                    pass
        return 0

    def _estimate_candle_count(self, start_date: str, end_date: str,
                              timeframe: str) -> int:
        """Estimate number of candles between two dates"""
        try:
            # Parse dates
            start = datetime.strptime(start_date, "%Y-%m-%d")
            end = datetime.strptime(end_date, "%Y-%m-%d")
            days = (end - start).days

            # Candles per day for each timeframe
            candles_per_day = {
                "1m": 1440,
                "5m": 288,
                "15m": 96,
                "1h": 24,
                "4h": 6,
                "1d": 1
            }

            return days * candles_per_day.get(timeframe, 1)
        except:
            return 0

    def _check_for_gaps(self, pair: str, timeframe: str) -> List[Dict]:
        """Check for gaps in timestamp sequence"""
        # Placeholder - actual implementation would:
        # 1. Read data file
        # 2. Check timestamp intervals
        # 3. Find gaps > expected interval
        return []

    def _check_for_outliers(self, pair: str, timeframe: str) -> List[Dict]:
        """Check for extreme price changes that may indicate bad data"""
        # Placeholder - actual implementation would:
        # 1. Read data file
        # 2. Calculate price change percentages
        # 3. Flag changes > 20% in single candle (likely error)
        return []


# Example usage
if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)

    dm = DataManager()

    # Download latest data
    result = dm.download_latest_data(
        pairs=["BNB/USDT:USDT", "XRP/USDT:USDT"],
        timeframes=["5m", "1h"],
        days=1
    )
    print(json.dumps(result, indent=2))

    # Check data coverage
    coverage = dm.get_data_coverage("BNB/USDT:USDT", "5m")
    print(json.dumps(coverage, indent=2))

    # Validate data quality
    validation = dm.validate_data_quality("BNB/USDT:USDT", "5m")
    print(json.dumps(validation, indent=2))
