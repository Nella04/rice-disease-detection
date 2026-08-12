
import pytest
from fastapi.testclient import TestClient
from main import app
import io
from PIL import Image

# Initialiser le client de test FastAPI
client = TestClient(app)

# 1. Test de la route racine (GET /)
def test_read_root():
    response = client.get("/")
    assert response.status_code == 200
    assert response.json()["status"] == "online"

# 2. Test de la route de prédiction (POST /predict)
def test_predict_endpoint():
    # Créer une fausse image de riz en mémoire (224x224 pixels RGB)
    img = Image.new('RGB', (224, 224), color = 'green')
    img_byte_arr = io.BytesIO()
    img.save(img_byte_arr, format='JPEG')
    img_byte_arr.seek(0)

    # Envoyer la fausse image à l'API
    response = client.post(
        "/predict",
        files={"file": ("test_leaf.jpg", img_byte_arr, "image/jpeg")}
    )

    # Vérifications (Assertions)
    assert response.status_code == 200
    json_data = response.json()
    assert "diagnostic" in json_data
    assert "confiance" in json_data
    assert "est_malade" in json_data
