import pytest
from src.config import SettingsManager

def test_settings_manager_loads_defaults(tmp_config_path):
    mgr = SettingsManager(tmp_config_path)

    assert mgr.get("alert.enso.attention_threshold") == 0.5
    assert mgr.get("alert.enso.warning_threshold") == 0.8
    assert mgr.get("alert.enso.alarm_threshold") == 1.0
    assert mgr.get("data.update_interval_hours") == 6
    assert mgr.get("ui.language") == "zh"

def test_settings_manager_persists_and_reloads(tmp_config_path):
    mgr = SettingsManager(tmp_config_path)
    mgr.set("alert.enso.attention_threshold", 0.6)
    mgr.save()

    mgr2 = SettingsManager(tmp_config_path)
    assert mgr2.get("alert.enso.attention_threshold") == 0.6

def test_settings_manager_get_nonexistent_returns_default(tmp_config_path):
    mgr = SettingsManager(tmp_config_path)
    assert mgr.get("nonexistent.key", default=42) == 42

def test_settings_manager_set_creates_intermediate_keys(tmp_config_path):
    """set() should create intermediate dicts and values should be readable immediately."""
    mgr = SettingsManager(tmp_config_path)
    mgr.set("new.section.key", 42)
    assert mgr.get("new.section.key") == 42
    assert mgr.get("new.section") == {"key": 42}