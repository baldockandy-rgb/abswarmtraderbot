"""
Strategy Repository Synchronization Service
Downloads and tracks strategy updates from GitHub
Phase 1: Automated Git Sync
"""

import os
import logging
from pathlib import Path
from typing import List, Dict, Optional
from datetime import datetime
from github import Github, GithubException
from psycopg2.extras import Json
import hashlib

from .config import (
    STRATEGY_REPOS, GITHUB_TOKEN, REPO_DIR,
    TELEGRAM_ENABLED, TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID
)
from .database import db

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class TelegramNotifier:
    """Send notifications via Telegram"""

    def __init__(self):
        self.enabled = TELEGRAM_ENABLED and TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID
        self.bot_token = TELEGRAM_BOT_TOKEN
        self.chat_id = TELEGRAM_CHAT_ID

    def send_message(self, message: str):
        """Send message to Telegram"""
        if not self.enabled:
            logger.debug("Telegram notifications disabled")
            return

        try:
            import requests
            url = f"https://api.telegram.org/bot{self.bot_token}/sendMessage"
            data = {
                "chat_id": self.chat_id,
                "text": message,
                "parse_mode": "Markdown"
            }
            response = requests.post(url, data=data, timeout=10)
            response.raise_for_status()
            logger.info("Telegram notification sent")
        except Exception as e:
            logger.error(f"Failed to send Telegram notification: {e}")


class StrategyRepoSync:
    """
    Monitors GitHub repositories for strategy updates
    Fully automated - no human approval needed for discovery
    """

    def __init__(self):
        self.github = Github(GITHUB_TOKEN) if GITHUB_TOKEN else Github()
        self.notifier = TelegramNotifier()
        self.repo_dir = REPO_DIR
        self.repo_dir.mkdir(parents=True, exist_ok=True)

        # Connect to database
        db.connect()

    def sync_all_repos(self) -> List[Dict]:
        """
        Check all repos for updates
        Returns list of new/updated strategies
        """
        logger.info("Starting strategy repository sync...")
        updates = []

        for repo_config in STRATEGY_REPOS:
            try:
                logger.info(f"Checking {repo_config['name']}...")
                update = self.check_repo_for_updates(repo_config)
                if update:
                    updates.append(update)
                    logger.info(f"✓ {repo_config['name']}: {update['status']}")
                else:
                    logger.info(f"✓ {repo_config['name']}: No updates")
            except Exception as e:
                logger.error(f"✗ {repo_config['name']}: Error - {e}")
                self.notifier.send_message(
                    f"⚠️ *Strategy Sync Error*\n\n"
                    f"Strategy: `{repo_config['name']}`\n"
                    f"Error: {str(e)[:200]}"
                )

        # Send summary notification
        if updates:
            self.send_sync_summary(updates)

        logger.info(f"Sync complete. {len(updates)} updates found.")
        return updates

    def check_repo_for_updates(self, repo_config: Dict) -> Optional[Dict]:
        """
        Check single repo for updates
        Returns update info if new version detected, None otherwise
        """
        try:
            # Get GitHub repository
            repo = self.github.get_repo(repo_config['repo'])

            # Get latest commit for the strategy file
            try:
                commits = list(repo.get_commits(path=repo_config['file_path']))
                if not commits:
                    logger.warning(f"No commits found for {repo_config['file_path']} in {repo_config['repo']}")
                    return None
                latest_commit = commits[0]
            except GithubException as e:
                if e.status == 404:
                    logger.warning(f"File not found: {repo_config['file_path']} in {repo_config['repo']}")
                    return None
                raise

            latest_hash = latest_commit.sha
            commit_message = latest_commit.commit.message
            commit_date = latest_commit.commit.author.date

            # Check if we already have this version
            existing_strategy = db.get_strategy_by_name(repo_config['name'])

            if existing_strategy:
                current_hash = db.get_current_commit_hash(existing_strategy['id'])

                if latest_hash == current_hash:
                    # No update needed
                    return None

                # Update detected
                is_new = False
                strategy_id = existing_strategy['id']
            else:
                # New strategy
                is_new = True
                strategy_id = None

            # Download strategy file
            file_content = repo.get_contents(repo_config['file_path'], ref=latest_hash)
            strategy_code = file_content.decoded_content.decode('utf-8')

            # Save to local filesystem
            strategy_dir = self.repo_dir / repo_config['name']
            strategy_dir.mkdir(exist_ok=True)

            # Save main file
            main_file = strategy_dir / f"{repo_config['name']}.py"
            main_file.write_text(strategy_code)

            # Save versioned copy
            version_dir = strategy_dir / "versions"
            version_dir.mkdir(exist_ok=True)
            version_file = version_dir / f"{latest_hash[:7]}.py"
            version_file.write_text(strategy_code)

            # Extract version from commit or tags
            version = self.extract_version(commit_message, latest_hash[:7])

            # Store in database
            if is_new:
                # Insert new strategy
                strategy_data = {
                    'name': repo_config['name'],
                    'display_name': repo_config.get('display_name', repo_config['name']),
                    'source_repo': repo_config['repo'],
                    'repo_path': repo_config['file_path'],
                    'category': repo_config['category'],
                    'status': 'discovered',
                    'file_path': str(main_file),
                    'metadata': Json({
                        'description': repo_config.get('description', ''),
                        'repo_url': f"https://github.com/{repo_config['repo']}",
                        'file_url': file_content.html_url
                    })
                }
                strategy_id = db.insert_strategy(strategy_data)

            # Insert version record
            version_data = {
                'version': version,
                'commit_hash': latest_hash,
                'changes_summary': commit_message,
                'breaking_changes': self.detect_breaking_changes(commit_message),
                'validation_status': 'pending'
            }
            db.update_strategy_version(strategy_id, version_data)

            # Update strategy with latest info
            db.update_strategy_status(
                strategy_id,
                status='discovered',
                commit_hash=latest_hash,
                version=version
            )

            status = 'NEW' if is_new else 'UPDATED'
            return {
                'name': repo_config['name'],
                'display_name': repo_config.get('display_name', repo_config['name']),
                'version': version,
                'commit_hash': latest_hash[:7],
                'is_new': is_new,
                'status': status,
                'changes': commit_message,
                'commit_date': commit_date.strftime('%Y-%m-%d %H:%M'),
                'file_path': str(main_file),
                'strategy_id': strategy_id
            }

        except GithubException as e:
            if e.status == 403 and 'rate limit' in str(e).lower():
                logger.error("GitHub API rate limit exceeded. Consider adding GITHUB_TOKEN to .env")
            raise
        except Exception as e:
            logger.error(f"Error checking {repo_config['name']}: {e}")
            raise

    def extract_version(self, commit_message: str, commit_hash: str) -> str:
        """
        Extract version from commit message or use commit hash
        Looks for patterns like 'v1.2.3', 'version 1.2', etc.
        """
        import re

        # Try to find version pattern
        version_patterns = [
            r'v?(\d+\.\d+\.\d+)',  # v1.2.3 or 1.2.3
            r'version\s+(\d+\.\d+)',  # version 1.2
        ]

        for pattern in version_patterns:
            match = re.search(pattern, commit_message, re.IGNORECASE)
            if match:
                return match.group(1)

        # Default to commit hash
        return commit_hash

    def detect_breaking_changes(self, commit_message: str) -> bool:
        """
        Detect if commit message indicates breaking changes
        """
        breaking_keywords = [
            'breaking',
            'breaking change',
            'major change',
            'incompatible',
            'BREAKING',
        ]

        return any(keyword in commit_message for keyword in breaking_keywords)

    def send_sync_summary(self, updates: List[Dict]):
        """Send summary of sync results via Telegram"""
        new_strategies = [u for u in updates if u['is_new']]
        updated_strategies = [u for u in updates if not u['is_new']]

        message_parts = ["🔄 *Strategy Repository Sync Complete*\n"]

        if new_strategies:
            message_parts.append(f"\n✨ *{len(new_strategies)} New Strateg{'y' if len(new_strategies) == 1 else 'ies'}:*")
            for strat in new_strategies:
                message_parts.append(
                    f"• *{strat['display_name']}*\n"
                    f"  Version: `{strat['version']}`\n"
                    f"  Commit: `{strat['commit_hash']}`"
                )

        if updated_strategies:
            message_parts.append(f"\n🔄 *{len(updated_strategies)} Update{'s' if len(updated_strategies) != 1 else ''}:*")
            for strat in updated_strategies:
                message_parts.append(
                    f"• *{strat['display_name']}*\n"
                    f"  Version: `{strat['version']}`\n"
                    f"  Changes: {strat['changes'][:100]}..."
                )

        message_parts.append(f"\n📊 Next: Validation and backtesting will run automatically")

        self.notifier.send_message('\n'.join(message_parts))

    def close(self):
        """Close database connection"""
        db.close()


def main():
    """Main entry point for strategy sync"""
    syncer = StrategyRepoSync()
    try:
        updates = syncer.sync_all_repos()
        print(f"\n{'='*60}")
        print(f"Strategy Sync Complete")
        print(f"{'='*60}")
        print(f"Total updates: {len(updates)}")
        print(f"New strategies: {len([u for u in updates if u['is_new']])}")
        print(f"Updated strategies: {len([u for u in updates if not u['is_new']])}")

        if updates:
            print(f"\n{'='*60}")
            print("Details:")
            print(f"{'='*60}")
            for update in updates:
                status = "NEW" if update['is_new'] else "UPDATE"
                print(f"\n[{status}] {update['display_name']}")
                print(f"  Version: {update['version']}")
                print(f"  Commit: {update['commit_hash']}")
                print(f"  Date: {update['commit_date']}")
                print(f"  File: {update['file_path']}")
                if not update['is_new']:
                    print(f"  Changes: {update['changes'][:200]}")

    finally:
        syncer.close()


if __name__ == "__main__":
    main()
