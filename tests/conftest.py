import pytest

from zugbot import statistik


@pytest.fixture(autouse=True)
def eigene_statistik(tmp_path, monkeypatch):
    """Kein Test schreibt je in die echte daten/statistik.db."""
    monkeypatch.setattr(statistik, "PFAD", tmp_path / "statistik.db")
    statistik._km_versucht.clear()
