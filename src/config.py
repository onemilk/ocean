import copy
import json
from pathlib import Path
from typing import Any

DEFAULT_SETTINGS = {
    "alert": {
        "enso": {
            "attention_threshold": 0.5,
            "warning_threshold": 0.8,
            "alarm_threshold": 1.0,
            "duration_months": 3,
        },
        "storm": {
            "category_min": 1,
            "landfall_distance_km": 500,
        },
    },
    "data": {
        "update_interval_hours": 6,
        "sources": ["noaa", "ecmwf", "ibtracs"],
        "sst_source_primary": "noaa",
        "sst_source_fallback": "ecmwf",
    },
    "ui": {
        "language": "zh",
        "map_center": [0, -160],
        "map_zoom": 3,
        "show_temperature_labels": True,
    },
}


class SettingsManager:
    def __init__(self, config_path: Path):
        self._config_path = Path(config_path)
        self._settings = copy.deepcopy(DEFAULT_SETTINGS)
        self._load()

    def _load(self) -> None:
        if self._config_path.exists():
            with open(self._config_path, "r", encoding="utf-8") as f:
                user = json.load(f)
            self._deep_merge(self._settings, user)

    def _deep_merge(self, base: dict, override: dict) -> None:
        for key, value in override.items():
            if key in base and isinstance(base[key], dict) and isinstance(value, dict):
                self._deep_merge(base[key], value)
            else:
                base[key] = value

    def get(self, dotted_key: str, default: Any = None) -> Any:
        keys = dotted_key.split(".")
        node = self._settings
        for k in keys:
            if isinstance(node, dict) and k in node:
                node = node[k]
            else:
                return default
        return node

    def set(self, dotted_key: str, value: Any) -> None:
        keys = dotted_key.split(".")
        node = self._settings
        for k in keys[:-1]:
            if k not in node:
                node[k] = {}
            node = node[k]
        node[keys[-1]] = value

    def save(self) -> None:
        self._config_path.parent.mkdir(parents=True, exist_ok=True)
        with open(self._config_path, "w", encoding="utf-8") as f:
            json.dump(self._settings, f, indent=2, ensure_ascii=False)

    @property
    def all(self) -> dict:
        return copy.deepcopy(self._settings)