"""
ParameterManager - Manages strategy parameters with versioning and rollback

Responsibilities:
- Load current parameters
- Apply new parameters with automatic backup
- Version control for parameters
- Rollback to previous versions
- Track parameter evolution over time
"""

import json
import logging
import shutil
import subprocess
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Optional

logger = logging.getLogger(__name__)


class ParameterManager:
    """Manages strategy parameters with version control"""

    def __init__(self, freqtrade_container: str = "swarm_freqtrade",
                 strategies_dir: str = "/freqtrade/user_data/strategies",
                 archive_dir: str = "./automation/archive/parameters"):
        """
        Initialize ParameterManager

        Args:
            freqtrade_container: Docker container name
            strategies_dir: Directory containing strategy files (in container)
            archive_dir: Local directory for parameter backups
        """
        self.container = freqtrade_container
        self.strategies_dir = strategies_dir
        self.archive_dir = Path(archive_dir)
        self.archive_dir.mkdir(parents=True, exist_ok=True)

    def get_current_params(self, strategy_name: str) -> Dict[str, any]:
        """
        Load current active parameters for a strategy

        Args:
            strategy_name: Name of strategy (e.g., "NostalgiaForInfinityX7")

        Returns:
            Dict with current parameters
        """
        logger.info(f"Loading current parameters for {strategy_name}")

        try:
            # Path to strategy JSON file
            json_path = f"{self.strategies_dir}/{strategy_name}.json"

            # Copy from container to local temp
            local_temp = f"/tmp/{strategy_name}.json"
            cmd = ["docker", "cp", f"{self.container}:{json_path}", local_temp]
            result = subprocess.run(cmd, capture_output=True, timeout=30)

            if result.returncode != 0:
                logger.warning(f"Parameter file not found: {json_path}")
                return {}

            # Load and return
            with open(local_temp, 'r') as f:
                params = json.load(f)

            logger.info(f"✅ Loaded parameters: {list(params.get('params', {}).keys())}")
            return params

        except Exception as e:
            logger.error(f"Error loading parameters: {e}")
            return {}

    def apply_new_params(self, strategy_name: str, new_params: Dict[str, any],
                        backup: bool = True, reason: str = "Manual update") -> Dict[str, any]:
        """
        Apply new parameters with automatic backup

        Args:
            strategy_name: Strategy name
            new_params: New parameters to apply
            backup: Whether to create backup first
            reason: Reason for parameter change (for changelog)

        Returns:
            Dict with application result
        """
        logger.info(f"Applying new parameters to {strategy_name}")
        logger.info(f"Reason: {reason}")

        result = {
            "success": False,
            "strategy": strategy_name,
            "timestamp": datetime.utcnow().isoformat(),
            "reason": reason
        }

        try:
            # Step 1: Get current parameters
            current_params = self.get_current_params(strategy_name)

            if not current_params:
                logger.warning("No current parameters found - this may be first application")

            # Step 2: Create backup if requested
            if backup and current_params:
                backup_result = self.create_backup(strategy_name, reason=reason)
                result["backup"] = backup_result

            # Step 3: Prepare new parameter file
            param_file = {
                "strategy_name": strategy_name,
                "params": new_params,
                "ft_stratparam_v": 1,
                "export_time": datetime.utcnow().isoformat()
            }

            # Step 4: Write to local temp file
            local_temp = f"/tmp/{strategy_name}_new.json"
            with open(local_temp, 'w') as f:
                json.dump(param_file, f, indent=2)

            # Step 5: Copy to container
            container_path = f"{self.strategies_dir}/{strategy_name}.json"
            cmd = ["docker", "cp", local_temp, f"{self.container}:{container_path}"]
            copy_result = subprocess.run(cmd, capture_output=True, timeout=30)

            if copy_result.returncode != 0:
                raise Exception(f"Failed to copy to container: {copy_result.stderr}")

            # Step 6: Verify the file was updated
            verification = self.get_current_params(strategy_name)
            if not verification:
                raise Exception("Parameter file not found after update")

            # Step 7: Update changelog
            self._update_changelog(strategy_name, current_params, new_params, reason)

            result["success"] = True
            result["message"] = "Parameters applied successfully"
            logger.info("✅ Parameters applied and verified")

        except Exception as e:
            result["error"] = str(e)
            logger.error(f"❌ Failed to apply parameters: {e}")

            # Attempt rollback if backup was created
            if backup and result.get("backup", {}).get("success"):
                logger.warning("Attempting automatic rollback...")
                rollback_result = self.rollback_to_version(
                    strategy_name,
                    result["backup"]["version_id"]
                )
                result["rollback"] = rollback_result

        return result

    def rollback_to_version(self, strategy_name: str, version_id: str) -> Dict[str, any]:
        """
        Rollback to a previous parameter version

        Args:
            strategy_name: Strategy name
            version_id: Version ID (timestamp) to rollback to

        Returns:
            Dict with rollback result
        """
        logger.info(f"Rolling back {strategy_name} to version {version_id}")

        try:
            # Find backup file
            backup_file = self.archive_dir / f"{strategy_name}_{version_id}.json"

            if not backup_file.exists():
                raise FileNotFoundError(f"Backup not found: {backup_file}")

            # Load backup
            with open(backup_file, 'r') as f:
                backup_params = json.load(f)

            # Apply backup parameters
            result = self.apply_new_params(
                strategy_name,
                backup_params.get("params", {}),
                backup=True,  # Create backup before rollback
                reason=f"Rollback to {version_id}"
            )

            if result["success"]:
                logger.info(f"✅ Rolled back to {version_id}")
            else:
                logger.error(f"❌ Rollback failed")

            return result

        except Exception as e:
            logger.error(f"Rollback error: {e}")
            return {
                "success": False,
                "error": str(e)
            }

    def get_param_history(self, strategy_name: str, days: int = 90) -> List[Dict]:
        """
        Get parameter evolution over time

        Args:
            strategy_name: Strategy name
            days: Number of days of history to retrieve

        Returns:
            List of parameter versions (newest first)
        """
        logger.info(f"Retrieving parameter history for {strategy_name} (last {days} days)")

        try:
            # List all backup files for this strategy
            pattern = f"{strategy_name}_*.json"
            backup_files = sorted(
                self.archive_dir.glob(pattern),
                key=lambda x: x.stat().st_mtime,
                reverse=True
            )

            # Filter by age
            cutoff_date = datetime.utcnow().timestamp() - (days * 86400)
            recent_backups = [
                f for f in backup_files
                if f.stat().st_mtime >= cutoff_date
            ]

            # Load and return
            history = []
            for backup_file in recent_backups:
                try:
                    with open(backup_file, 'r') as f:
                        backup = json.load(f)
                        history.append({
                            "version_id": backup_file.stem.replace(f"{strategy_name}_", ""),
                            "timestamp": backup.get("export_time", "unknown"),
                            "reason": backup.get("reason", "unknown"),
                            "params": backup.get("params", {})
                        })
                except:
                    continue

            logger.info(f"Found {len(history)} versions in last {days} days")
            return history

        except Exception as e:
            logger.error(f"Error retrieving history: {e}")
            return []

    def create_backup(self, strategy_name: str, reason: str = "Manual backup") -> Dict[str, any]:
        """
        Create timestamped backup of current parameters

        Args:
            strategy_name: Strategy name
            reason: Reason for backup

        Returns:
            Dict with backup result and version ID
        """
        logger.info(f"Creating parameter backup for {strategy_name}")

        try:
            # Get current parameters
            current_params = self.get_current_params(strategy_name)

            if not current_params:
                return {
                    "success": False,
                    "error": "No current parameters to backup"
                }

            # Generate version ID (timestamp)
            version_id = datetime.utcnow().strftime("%Y-%m-%d_%H-%M-%S")

            # Add metadata
            backup = current_params.copy()
            backup["backup_timestamp"] = version_id
            backup["reason"] = reason

            # Save backup
            backup_file = self.archive_dir / f"{strategy_name}_{version_id}.json"
            with open(backup_file, 'w') as f:
                json.dump(backup, f, indent=2)

            logger.info(f"✅ Backup created: {backup_file.name}")

            return {
                "success": True,
                "version_id": version_id,
                "file": str(backup_file),
                "reason": reason
            }

        except Exception as e:
            logger.error(f"Backup error: {e}")
            return {
                "success": False,
                "error": str(e)
            }

    def compare_params(self, params1: Dict, params2: Dict) -> Dict[str, any]:
        """
        Compare two parameter sets

        Args:
            params1: First parameter set (e.g., current)
            params2: Second parameter set (e.g., new)

        Returns:
            Dict with differences
        """
        comparison = {
            "changed": {},
            "added": {},
            "removed": {},
            "unchanged": {}
        }

        try:
            # Get param dicts
            p1 = params1.get("params", {}) if "params" in params1 else params1
            p2 = params2.get("params", {}) if "params" in params2 else params2

            # Flatten nested params
            p1_flat = self._flatten_params(p1)
            p2_flat = self._flatten_params(p2)

            # Find changes
            all_keys = set(p1_flat.keys()) | set(p2_flat.keys())

            for key in all_keys:
                if key in p1_flat and key in p2_flat:
                    if p1_flat[key] != p2_flat[key]:
                        comparison["changed"][key] = {
                            "old": p1_flat[key],
                            "new": p2_flat[key]
                        }
                    else:
                        comparison["unchanged"][key] = p1_flat[key]
                elif key in p2_flat:
                    comparison["added"][key] = p2_flat[key]
                else:
                    comparison["removed"][key] = p1_flat[key]

            return comparison

        except Exception as e:
            logger.error(f"Comparison error: {e}")
            return comparison

    # Helper methods

    def _flatten_params(self, params: Dict, parent_key: str = '') -> Dict:
        """Flatten nested parameter dict for comparison"""
        items = []
        for k, v in params.items():
            new_key = f"{parent_key}.{k}" if parent_key else k
            if isinstance(v, dict):
                items.extend(self._flatten_params(v, new_key).items())
            else:
                items.append((new_key, v))
        return dict(items)

    def _update_changelog(self, strategy_name: str, old_params: Dict,
                         new_params: Dict, reason: str):
        """Update parameter changelog file"""
        try:
            changelog_file = self.archive_dir / "parameter_changelog.md"

            # Create header if file doesn't exist
            if not changelog_file.exists():
                with open(changelog_file, 'w') as f:
                    f.write("# Parameter Change Log\n\n")

            # Append new entry
            with open(changelog_file, 'a') as f:
                f.write(f"\n## {strategy_name} - {datetime.utcnow().strftime('%Y-%m-%d %H:%M UTC')}\n\n")
                f.write(f"**Reason**: {reason}\n\n")

                # Show changes
                comparison = self.compare_params(old_params, new_params)

                if comparison["changed"]:
                    f.write("**Changed Parameters**:\n")
                    for key, values in comparison["changed"].items():
                        f.write(f"- `{key}`: {values['old']} → {values['new']}\n")

                if comparison["added"]:
                    f.write("\n**Added Parameters**:\n")
                    for key, value in comparison["added"].items():
                        f.write(f"- `{key}`: {value}\n")

                if comparison["removed"]:
                    f.write("\n**Removed Parameters**:\n")
                    for key, value in comparison["removed"].items():
                        f.write(f"- `{key}`: {value}\n")

                f.write("\n---\n")

            logger.info("✅ Changelog updated")

        except Exception as e:
            logger.error(f"Error updating changelog: {e}")


# Example usage
if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)

    pm = ParameterManager()

    # Get current parameters
    current = pm.get_current_params("NostalgiaForInfinityX7")
    print(json.dumps(current, indent=2))

    # Get parameter history
    history = pm.get_param_history("NostalgiaForInfinityX7", days=30)
    print(f"\nFound {len(history)} versions in history")

    # Create backup
    backup_result = pm.create_backup("NostalgiaForInfinityX7", reason="Test backup")
    print(json.dumps(backup_result, indent=2))
