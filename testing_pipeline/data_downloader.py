"""
Historical Data Downloader
Downloads OHLCV data from exchanges for backtesting
"""

import logging
import ccxt
import pandas as pd
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional, Tuple
import json
import time

from .config import DATA_CONFIG, DATA_DIR

logger = logging.getLogger('testing_pipeline.data_downloader')


class DataDownloader:
    """
    Downloads and manages historical market data from exchanges
    """

    def __init__(self, exchange_name: str = None):
        """
        Initialize data downloader

        Args:
            exchange_name: Exchange to use (default: binance)
        """
        self.exchange_name = exchange_name or DATA_CONFIG['exchange']
        self.exchange = self._initialize_exchange()
        self.data_dir = DATA_DIR
        self.data_dir.mkdir(parents=True, exist_ok=True)

        logger.info(f"DataDownloader initialized for {self.exchange_name}")

    def _initialize_exchange(self) -> ccxt.Exchange:
        """Initialize CCXT exchange object"""
        try:
            exchange_class = getattr(ccxt, self.exchange_name)
            exchange = exchange_class({
                'enableRateLimit': True,
                'options': {'defaultType': 'spot'}
            })
            logger.info(f"Connected to {self.exchange_name}")
            return exchange
        except Exception as e:
            logger.error(f"Failed to initialize exchange {self.exchange_name}: {e}")
            raise

    def download_historical_data(
        self,
        pair: str,
        timeframe: str,
        days: int = None,
        start_date: datetime = None,
        end_date: datetime = None
    ) -> pd.DataFrame:
        """
        Download historical OHLCV data

        Args:
            pair: Trading pair (e.g., 'BTC/USDT')
            timeframe: Timeframe (e.g., '5m', '1h')
            days: Number of days to download (default: from config)
            start_date: Start date for data
            end_date: End date for data

        Returns:
            DataFrame with OHLCV data
        """
        days = days or DATA_CONFIG['lookback_days']

        if not start_date:
            start_date = datetime.utcnow() - timedelta(days=days)
        if not end_date:
            end_date = datetime.utcnow()

        logger.info(f"Downloading {pair} {timeframe} from {start_date.date()} to {end_date.date()}")

        try:
            # Convert to milliseconds
            since = int(start_date.timestamp() * 1000)
            until = int(end_date.timestamp() * 1000)

            # Download data in chunks
            all_candles = []
            current_since = since

            while current_since < until:
                try:
                    candles = self.exchange.fetch_ohlcv(
                        pair,
                        timeframe=timeframe,
                        since=current_since,
                        limit=1000
                    )

                    if not candles:
                        break

                    all_candles.extend(candles)

                    # Update since to last candle timestamp + 1
                    current_since = candles[-1][0] + 1

                    # Rate limiting
                    time.sleep(self.exchange.rateLimit / 1000)

                    logger.debug(f"Downloaded {len(candles)} candles, total: {len(all_candles)}")

                except Exception as e:
                    logger.warning(f"Error downloading chunk: {e}, retrying...")
                    time.sleep(2)
                    continue

            if not all_candles:
                logger.error(f"No data downloaded for {pair} {timeframe}")
                return pd.DataFrame()

            # Convert to DataFrame
            df = pd.DataFrame(
                all_candles,
                columns=['timestamp', 'open', 'high', 'low', 'close', 'volume']
            )

            # Convert timestamp to datetime
            df['date'] = pd.to_datetime(df['timestamp'], unit='ms')
            df = df.drop('timestamp', axis=1)
            df = df[['date', 'open', 'high', 'low', 'close', 'volume']]

            # Remove duplicates
            df = df.drop_duplicates(subset=['date'])
            df = df.sort_values('date')
            df = df.reset_index(drop=True)

            logger.info(f"Downloaded {len(df)} candles for {pair} {timeframe}")

            # Validate data
            if DATA_CONFIG.get('validate_data', True):
                validation_result = self.validate_data_quality(df)
                if not validation_result['valid']:
                    logger.warning(f"Data validation issues: {validation_result['issues']}")

            return df

        except Exception as e:
            logger.error(f"Failed to download data for {pair} {timeframe}: {e}")
            raise

    def validate_data_quality(self, df: pd.DataFrame) -> Dict:
        """
        Validate data quality

        Args:
            df: DataFrame with OHLCV data

        Returns:
            Dict with validation results
        """
        issues = []

        # Check for missing values
        if df.isnull().any().any():
            null_counts = df.isnull().sum()
            issues.append(f"Missing values: {null_counts[null_counts > 0].to_dict()}")

        # Check for negative prices
        price_cols = ['open', 'high', 'low', 'close']
        for col in price_cols:
            if (df[col] <= 0).any():
                issues.append(f"Negative or zero prices in {col}")

        # Check OHLC validity (high >= low, etc.)
        if not (df['high'] >= df['low']).all():
            issues.append("Invalid OHLC: high < low")
        if not (df['high'] >= df['open']).all():
            issues.append("Invalid OHLC: high < open")
        if not (df['high'] >= df['close']).all():
            issues.append("Invalid OHLC: high < close")
        if not (df['low'] <= df['open']).all():
            issues.append("Invalid OHLC: low > open")
        if not (df['low'] <= df['close']).all():
            issues.append("Invalid OHLC: low > close")

        # Check for gaps
        gaps = self.detect_gaps(df)
        if gaps:
            issues.append(f"Found {len(gaps)} time gaps in data")

        return {
            'valid': len(issues) == 0,
            'issues': issues,
            'gap_count': len(gaps),
            'total_candles': len(df)
        }

    def detect_gaps(self, df: pd.DataFrame, timeframe: str = '5m') -> List[Dict]:
        """
        Detect gaps in time series data

        Args:
            df: DataFrame with date column
            timeframe: Expected timeframe

        Returns:
            List of gaps
        """
        if len(df) < 2:
            return []

        # Convert timeframe to timedelta
        timeframe_map = {
            '1m': timedelta(minutes=1),
            '5m': timedelta(minutes=5),
            '15m': timedelta(minutes=15),
            '1h': timedelta(hours=1),
            '4h': timedelta(hours=4),
            '1d': timedelta(days=1)
        }

        expected_delta = timeframe_map.get(timeframe, timedelta(minutes=5))

        gaps = []
        for i in range(1, len(df)):
            actual_delta = df.iloc[i]['date'] - df.iloc[i-1]['date']

            # Allow 10% tolerance
            if actual_delta > expected_delta * 1.1:
                gaps.append({
                    'start': df.iloc[i-1]['date'],
                    'end': df.iloc[i]['date'],
                    'duration': actual_delta,
                    'expected': expected_delta
                })

        return gaps

    def save_data(self, df: pd.DataFrame, pair: str, timeframe: str) -> Path:
        """
        Save data in Freqtrade-compatible JSON format

        Args:
            df: DataFrame to save
            pair: Trading pair
            timeframe: Timeframe

        Returns:
            Path to saved file
        """
        # Create pair-specific directory
        pair_dir = self.data_dir / pair.replace('/', '_')
        pair_dir.mkdir(parents=True, exist_ok=True)

        # Filename format: pair-timeframe.json
        filename = f"{pair.replace('/', '_')}-{timeframe}.json"
        filepath = pair_dir / filename

        # Convert DataFrame to Freqtrade format
        data_list = []
        for _, row in df.iterrows():
            data_list.append([
                int(row['date'].timestamp() * 1000),  # timestamp in ms
                float(row['open']),
                float(row['high']),
                float(row['low']),
                float(row['close']),
                float(row['volume'])
            ])

        # Save as JSON
        with open(filepath, 'w') as f:
            json.dump(data_list, f)

        logger.info(f"Saved {len(df)} candles to {filepath}")
        return filepath

    def load_existing_data(self, pair: str, timeframe: str) -> Optional[pd.DataFrame]:
        """
        Load existing data from file

        Args:
            pair: Trading pair
            timeframe: Timeframe

        Returns:
            DataFrame or None if file doesn't exist
        """
        pair_dir = self.data_dir / pair.replace('/', '_')
        filename = f"{pair.replace('/', '_')}-{timeframe}.json"
        filepath = pair_dir / filename

        if not filepath.exists():
            return None

        try:
            with open(filepath, 'r') as f:
                data = json.load(f)

            df = pd.DataFrame(
                data,
                columns=['timestamp', 'open', 'high', 'low', 'close', 'volume']
            )
            df['date'] = pd.to_datetime(df['timestamp'], unit='ms')
            df = df.drop('timestamp', axis=1)
            df = df[['date', 'open', 'high', 'low', 'close', 'volume']]

            logger.info(f"Loaded {len(df)} candles from {filepath}")
            return df

        except Exception as e:
            logger.error(f"Failed to load data from {filepath}: {e}")
            return None

    def update_existing_data(self, pair: str, timeframe: str) -> pd.DataFrame:
        """
        Update existing data with latest candles

        Args:
            pair: Trading pair
            timeframe: Timeframe

        Returns:
            Updated DataFrame
        """
        existing_df = self.load_existing_data(pair, timeframe)

        if existing_df is None or len(existing_df) == 0:
            # No existing data, download full history
            logger.info(f"No existing data, downloading full history for {pair} {timeframe}")
            df = self.download_historical_data(pair, timeframe)
        else:
            # Download only new data
            last_date = existing_df['date'].max()
            logger.info(f"Updating data from {last_date} for {pair} {timeframe}")

            new_df = self.download_historical_data(
                pair,
                timeframe,
                start_date=last_date,
                end_date=datetime.utcnow()
            )

            if len(new_df) > 0:
                # Combine and remove duplicates
                df = pd.concat([existing_df, new_df])
                df = df.drop_duplicates(subset=['date'])
                df = df.sort_values('date')
                df = df.reset_index(drop=True)

                logger.info(f"Added {len(new_df)} new candles, total: {len(df)}")
            else:
                logger.info("No new data available")
                df = existing_df

        # Save updated data
        self.save_data(df, pair, timeframe)
        return df

    def get_data_info(self, pair: str, timeframe: str) -> Dict:
        """
        Get information about stored data

        Args:
            pair: Trading pair
            timeframe: Timeframe

        Returns:
            Dict with data information
        """
        df = self.load_existing_data(pair, timeframe)

        if df is None:
            return {'exists': False}

        return {
            'exists': True,
            'candles': len(df),
            'start_date': df['date'].min().isoformat(),
            'end_date': df['date'].max().isoformat(),
            'date_range_days': (df['date'].max() - df['date'].min()).days,
            'file_size_mb': self._get_file_size(pair, timeframe)
        }

    def _get_file_size(self, pair: str, timeframe: str) -> float:
        """Get file size in MB"""
        pair_dir = self.data_dir / pair.replace('/', '_')
        filename = f"{pair.replace('/', '_')}-{timeframe}.json"
        filepath = pair_dir / filename

        if filepath.exists():
            return filepath.stat().st_size / (1024 * 1024)
        return 0.0

    def download_all_configured_data(self, update_only: bool = True) -> Dict:
        """
        Download all data from configuration

        Args:
            update_only: Only update existing data (don't download full history for all pairs)

        Returns:
            Dict with download results
        """
        results = {
            'success': [],
            'failed': [],
            'updated': [],
            'skipped': []
        }

        pairs = DATA_CONFIG.get('pairs', [])
        timeframes = DATA_CONFIG.get('timeframes', [])

        total = len(pairs) * len(timeframes)
        current = 0

        for pair in pairs:
            for timeframe in timeframes:
                current += 1
                logger.info(f"Processing {pair} {timeframe} ({current}/{total})")

                try:
                    if update_only:
                        df = self.update_existing_data(pair, timeframe)
                        results['updated'].append(f"{pair}_{timeframe}")
                    else:
                        df = self.download_historical_data(pair, timeframe)
                        self.save_data(df, pair, timeframe)
                        results['success'].append(f"{pair}_{timeframe}")

                except Exception as e:
                    logger.error(f"Failed to process {pair} {timeframe}: {e}")
                    results['failed'].append(f"{pair}_{timeframe}: {str(e)}")

        logger.info(f"Download complete: {len(results['success'])} success, "
                   f"{len(results['updated'])} updated, {len(results['failed'])} failed")

        return results


def main():
    """Test data downloader"""
    import logging
    logging.basicConfig(level=logging.INFO)

    downloader = DataDownloader()

    # Download all configured data
    results = downloader.download_all_configured_data(update_only=True)

    print("\nDownload Results:")
    print(f"Success: {results['success']}")
    print(f"Updated: {results['updated']}")
    print(f"Failed: {results['failed']}")

    # Show data info for BTC/USDT
    info = downloader.get_data_info('BTC/USDT', '5m')
    print(f"\nBTC/USDT 5m Info: {info}")


if __name__ == '__main__':
    main()
