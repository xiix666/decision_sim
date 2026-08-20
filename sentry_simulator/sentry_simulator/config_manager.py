"""Configuration persistence: save/load all simulation parameters as JSON."""
import json
import os
from typing import Dict, Any


class ConfigManager:
    """Manages saving and loading of simulator configuration as JSON files."""

    @staticmethod
    def get_default_config() -> Dict[str, Any]:
        """Return default configuration values."""
        return {
            "receive_llc": {
                "game_progress": 4,
                "stage_remain_time": 300,
                "red_blue": 0,
                "self_hero_hp": 400,
                "self_engineer_hp": 200,
                "self_infantry3_hp": 300,
                "self_infantry4_hp": 300,
                "self_sentry_hp": 400,
                "self_outpost_hp": 1000,
                "self_base_hp": 5000,
                "enemy_outpost_hp": 1000,
                "self_pose_x": 0.0,
                "self_pose_y": 0.0,
                "bullets_allowance": 300,
                "self_hero_pose_x": 0.0,
                "self_hero_pose_y": 0.0,
                "self_engineer_pose_x": 0.0,
                "self_engineer_pose_y": 0.0,
                "self_infantry3_pose_x": 0.0,
                "self_infantry3_pose_y": 0.0,
                "self_infantry4_pose_x": 0.0,
                "self_infantry4_pose_y": 0.0,
                "remain_gold": 0,
                "recovery_buff": 0,
                "defence_buff": 0,
                "defence_debuff": 0,
                "attack_buff": 0,
                "status_info": 0,
                "enemy_invincible": 0,
            },
            "camera": {
                "speed_x": [0.0] * 5,
                "speed_y": [0.0] * 5,
                "cameras": [
                    {
                        "robots": [
                            {"id": 0, "x": 0.0, "y": 0.0},
                            {"id": 0, "x": 0.0, "y": 0.0},
                            {"id": 0, "x": 0.0, "y": 0.0},
                            {"id": 0, "x": 0.0, "y": 0.0},
                            {"id": 0, "x": 0.0, "y": 0.0},
                        ]
                    }
                    for _ in range(4)
                ],
            },
            "other_topics": {
                "lock_enemy_id": 0,
                "cmd_vel_x": 0.0,
                "cmd_vel_y": 0.0,
                "goal_pose_op_x": 0.0,
                "goal_pose_op_y": 0.0,
                "radar_goal_x": 0.0,
                "radar_goal_y": 0.0,
                "time_go": 0,
                "radar_advice_stance": -1,
                "decision_change": 2,
                "aim_enable_nav": 0,
                "tf_pose_x": 0.0,
                "tf_pose_y": 0.0,
            },
        }

    @staticmethod
    def save_config(data: Dict[str, Any], filepath: str) -> bool:
        """Save configuration dictionary to a JSON file.

        Returns True on success, False on failure.
        """
        try:
            os.makedirs(os.path.dirname(filepath), exist_ok=True)
            with open(filepath, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
            return True
        except (OSError, TypeError) as e:
            print(f"[ConfigManager] Failed to save config: {e}")
            return False

    @staticmethod
    def load_config(filepath: str) -> Dict[str, Any]:
        """Load configuration from a JSON file.

        Returns the config dict on success, or default config on failure.
        """
        try:
            with open(filepath, "r", encoding="utf-8") as f:
                data = json.load(f)
            defaults = ConfigManager.get_default_config()
            return ConfigManager._deep_merge(defaults, data)
        except (FileNotFoundError, json.JSONDecodeError, OSError) as e:
            print(f"[ConfigManager] Failed to load config: {e}, using defaults")
            return ConfigManager.get_default_config()

    @staticmethod
    def _deep_merge(base: Dict[str, Any], override: Dict[str, Any]) -> Dict[str, Any]:
        """Recursively merge override dict into base dict, returning a new dict."""
        result = base.copy()
        for key, value in override.items():
            if key in result and isinstance(result[key], dict) and isinstance(value, dict):
                result[key] = ConfigManager._deep_merge(result[key], value)
            else:
                result[key] = value
        return result
