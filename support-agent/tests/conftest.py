import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import pytest
from src.common import config
from src.task2_tools import ticket_tools as tt

@pytest.fixture(autouse=True)
def isolated_store(tmp_path, monkeypatch):
    """Tests never touch the real database, audit log or traces."""
    monkeypatch.setattr(tt, "DB", tmp_path / "state.db")
    monkeypatch.setattr(tt, "AUDIT", tmp_path / "audit.log")
    monkeypatch.setattr(config, "MODE", "offline")
    monkeypatch.setattr(config, "THRESHOLD", 0.12)
    tt.reset_store()
