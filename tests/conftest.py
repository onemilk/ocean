import pytest
import numpy as np
from pathlib import Path


@pytest.fixture
def tmp_config_path(tmp_path):
    return tmp_path / "settings.json"


@pytest.fixture
def sample_sst_grid():
    """20x10 sample SST grid over central Pacific"""
    rng = np.random.default_rng(42)
    lats = np.linspace(-30, 30, 20)
    lons = np.linspace(120, 280, 10)
    sst = 25.0 + 5.0 * np.sin(np.radians(lats[:, None])) + rng.normal(0, 0.5, (20, 10))
    return {"lats": lats, "lons": lons, "sst": sst}


@pytest.fixture
def sample_enso_monthly():
    """6 months of Niño 3.4 values simulating developing El Niño"""
    return [0.2, 0.45, 0.55, 0.62, 0.71, 0.83]