import numpy as np
import pytest
from src.analysis.enso import ENSOMonitor, ENSOState


def test_evaluate_enso_state_el_nino():
    monitor = ENSOMonitor()
    monthly_nino34 = [0.3, 0.5, 0.55, 0.65, 0.7, 0.6]  # ≥0.5 for 5 consecutive
    state = monitor.evaluate_enso_state(monthly_nino34)
    assert state["level"] == ENSOState.EL_NINO
    assert state["confidence"] > 0.5


def test_evaluate_enso_state_la_nina():
    monitor = ENSOMonitor()
    monthly_nino34 = [-0.2, -0.5, -0.6, -0.7, -0.8, -0.55]
    state = monitor.evaluate_enso_state(monthly_nino34)
    assert state["level"] == ENSOState.LA_NINA


def test_evaluate_enso_state_neutral():
    monitor = ENSOMonitor()
    monthly_nino34 = [0.2, 0.3, -0.1, 0.1, -0.2, 0.15]
    state = monitor.evaluate_enso_state(monthly_nino34)
    assert state["level"] == ENSOState.NEUTRAL


def test_compute_soi():
    monitor = ENSOMonitor()
    tahiti_slp = np.array([1013.0, 1012.5, 1014.0])
    darwin_slp = np.array([1010.0, 1011.0, 1009.0])
    soi = monitor.compute_soi(tahiti_slp, darwin_slp)
    assert len(soi) == 3


def test_get_alert_level():
    monitor = ENSOMonitor()
    assert monitor.get_alert_level([1.0, 1.1, 1.2, 1.0], 3) == "alarm"
    assert monitor.get_alert_level([0.8, 0.9, 0.6], 2) == "warning"
    assert monitor.get_alert_level([0.5, 0.4, 0.3], 1) == "attention"
    assert monitor.get_alert_level([0.3, 0.2, 0.1], 3) == "none"