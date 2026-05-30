import pytest
from src.alert.manager import AlertManager, AlertLevel, Alert
from src.analysis.enso import ENSOState


def test_alert_manager_evaluate_enso_attention():
    mgr = AlertManager()
    alert = mgr.evaluate_enso([0.5, 0.55, 0.6], ENSOState.EL_NINO, confidence=0.6)
    assert alert is not None
    assert alert.level == AlertLevel.ATTENTION
    assert "Niño" in alert.title_zh


def test_alert_manager_evaluate_enso_warning():
    mgr = AlertManager()
    alert = mgr.evaluate_enso([0.8, 0.85, 0.9], ENSOState.EL_NINO, confidence=0.8)
    assert alert.level == AlertLevel.WARNING


def test_alert_manager_evaluate_enso_alarm():
    mgr = AlertManager()
    alert = mgr.evaluate_enso([1.0, 1.1, 1.2], ENSOState.EL_NINO, confidence=0.9)
    assert alert.level == AlertLevel.ALARM


def test_alert_manager_evaluate_enso_neutral_no_alert():
    mgr = AlertManager()
    alert = mgr.evaluate_enso([0.1, 0.2, 0.15], ENSOState.NEUTRAL, confidence=0.0)
    assert alert is None


def test_alert_manager_evaluate_storm():
    mgr = AlertManager()
    alert = mgr.evaluate_storm(
        storm_name="TestStorm", category="C3", max_wind_kts=105,
        landfall_risk="moderate", landfall_probability=0.55,
    )
    assert alert is not None
    assert alert.level == AlertLevel.WARNING
    assert "C3" in alert.title_zh


def test_alert_manager_format_notification():
    mgr = AlertManager()
    alert = Alert(level=AlertLevel.ALARM, title_zh="厄尔尼诺警报",
                  body_zh="Niño 3.4 指数达到 1.2°C，持续3个月以上。")
    formatted = mgr.format_for_display(alert)
    assert "🔴" in formatted["icon"]
    assert formatted["title"] == "厄尔尼诺警报"


def test_alert_manager_should_notify():
    mgr = AlertManager()
    alert = Alert(level=AlertLevel.ATTENTION, title_zh="test", body_zh="test body")
    assert mgr.should_notify(alert) is True
    assert mgr.should_notify(alert) is False  # dedup