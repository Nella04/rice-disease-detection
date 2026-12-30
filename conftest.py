"""Isole le stockage de monitoring pendant les tests, sans toucher au vrai HOME."""

import pytest


@pytest.fixture(autouse=True)
def isolate_monitoring_storage(tmp_path, monkeypatch):
    # HOME pour Linux/macOS, USERPROFILE pour Windows.
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("USERPROFILE", str(tmp_path))
