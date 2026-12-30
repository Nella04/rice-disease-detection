import pytest
import torch
import sys
import importlib
import io

from torchvision.models import resnet18
from fastapi.testclient import TestClient
from PIL import Image


@pytest.fixture
def client(monkeypatch):

    # 1. Créer un modèle ResNet18 de test
    test_model = resnet18(weights=None)

    # 2. Adapter la couche finale à 2 classes
    test_model.fc = torch.nn.Linear(
        test_model.fc.in_features,
        2
    )

    # 3. Simuler le chargement des poids
    monkeypatch.setattr(
        torch,
        "load",
        lambda *args, **kwargs: test_model.state_dict()
    )

    # 4. Importer main après avoir installé le mock
    sys.modules.pop("main", None)

    main = importlib.import_module("main")

    return TestClient(main.app)


# Test 1 : route racine
def test_read_root(client):

    response = client.get("/")

    assert response.status_code == 200
    assert response.json()["status"] == "online"


# Test 2 : route de prédiction
def test_predict_endpoint(client):

    # Créer une fausse image de feuille de riz
    img = Image.new(
        "RGB",
        (224, 224),
        color="green"
    )

    img_byte_arr = io.BytesIO()
    img.save(img_byte_arr, format="JPEG")
    img_byte_arr.seek(0)

    # Envoyer l'image à l'API
    response = client.post(
        "/predict",
        files={
            "file": (
                "test_leaf.jpg",
                img_byte_arr,
                "image/jpeg"
            )
        }
    )

    # Vérifier la réponse
    assert response.status_code == 200

    json_data = response.json()

    assert "diagnostic" in json_data
    assert "confiance" in json_data
    assert "est_malade" in json_data
    assert json_data["diagnostic"] in ["pyriculariose", "saine"]
