import pytest

import realdata
from tests.test_core import _melb_raw


@pytest.fixture(autouse=True)
def _no_network(monkeypatch):
    """Tests never hit the network: the 'real data' loader returns a small melb_data-shaped fixture."""
    monkeypatch.setattr(realdata, "load_real", lambda cache=None: realdata.map_melb(_melb_raw(1200)))
