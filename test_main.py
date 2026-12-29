import importlib
import io
import sys

import pytest
import torch
from fastapi.testclient import TestClient
from PIL import Image


@pytest.fixture
def client(monkeypatch):
    # Le vrai poids est géré par DVC et n'est pas présent dans un checkout frais.
    # Le test vérifie l'API avec un ResNet18 initialisé aléatoirement.
    monkeypatch.setattr(torch, "load", lambda *args, **kwargs: {})
    sys.modules.pop("main", None)
    main = importlib.import_module("main")
    return TestClient(main.app)


def test_read_root(client):
    response = client.get("/")

    assert response.status_code == 200
    assert response.json()["status"] == "online"


def test_predict_endpoint(client):
    image_bytes = io.BytesIO()
    Image.new("RGB", (224, 224), color="green").save(image_bytes, format="JPEG")
    image_bytes.seek(0)

    response = client.post(
        "/predict",
        files={"file": ("test_leaf.jpg", image_bytes, "image/jpeg")},
    )

    assert response.status_code == 200
    result = response.json()
    assert result["diagnostic"] in {"pyriculariose", "saine"}
    assert 0 <= result["confiance"] <= 100
    assert isinstance(result["est_malade"], bool)
    assert isinstance(result["description"], str)
