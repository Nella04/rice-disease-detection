
import io
import logging
import os
import torch
import torch.nn as nn
from torchvision import models, transforms
from PIL import Image
from fastapi import FastAPI, File, UploadFile
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware

from capture_monitoring import capture_prediction
from monitoring_dashboard import router as monitoring_dashboard_router

logger = logging.getLogger(__name__)

# 1. Initialiser l'application FastAPI
app = FastAPI(
    title="API de Détection de la Pyriculariose du Riz",
    description="API MLOps pour identifier la maladie de la Pyriculariose sur les feuilles de riz à partir d'une photo."
)
app.include_router(monitoring_dashboard_router)

# 2. Définir les classes et l'architecture du modèle
class_names = ['pyriculariose', 'saine']
device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

# Reconstruire la structure de ResNet18
model = models.resnet18(weights=None)
num_features = model.fc.in_features
model.fc = nn.Linear(num_features, len(class_names))

# --- CHEMIN DYNAMIQUE ---
# Cherche model.pth dans le dossier courant, sinon dans /content/model.pth
MODEL_PATH = os.getenv(
    "MODEL_PATH",
    next(
        (path for path in ("models/model.pth", "model.pth", "/content/model.pth") if os.path.isfile(path)),
        "models/model.pth",
    ),
)
MODEL_LOADED = os.path.isfile(MODEL_PATH)

if MODEL_LOADED:
    model.load_state_dict(torch.load(MODEL_PATH, map_location=device))
model.to(device)
model.eval()  # Mode évaluation

# 3. Définir les transformations d'image
transform = transforms.Compose([
    transforms.Resize((224, 224)),
    transforms.ToTensor(),
    transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225])
])

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Autorise toutes les origines (pratique pour tester)
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 4. Route racine
@app.get("/")
def read_root():
    return {"status": "online", "message": "API de détection de maladie du riz opérationnelle!"}

# 5. Route de Prédiction (POST)
@app.post("/predict")
async def predict(file: UploadFile = File(...)):
    if not MODEL_LOADED:
        return JSONResponse(content={"error": f"Modèle introuvable : {MODEL_PATH}. Récupérez-le avec DVC."}, status_code=503)
    try:
        contents = await file.read()
        image = Image.open(io.BytesIO(contents)).convert('RGB')
        
        tensor_image = transform(image).unsqueeze(0).to(device)
        
        with torch.no_grad():
            outputs = model(tensor_image)
            probabilities = torch.nn.functional.softmax(outputs[0], dim=0)
            confidence, predicted_idx = torch.max(probabilities, 0)
            
        predicted_class = class_names[predicted_idx.item()]
        confidence_score = float(confidence.item())
        
        # Proposition : conserve l'image après une prédiction réussie.
        # Une panne du monitoring est journalisée sans changer la réponse.
        try:
            capture_prediction(
                image_bytes=contents,
                original_filename=file.filename,
                content_type=file.content_type,
                diagnostic=predicted_class,
                confidence=confidence_score * 100,
            )
        except Exception:
            logger.exception("Impossible d'enregistrer l'image de monitoring")

        return JSONResponse(content={
            "diagnostic": predicted_class,
            "confiance": round(confidence_score * 100, 2),
            "est_malade": True if predicted_class == "pyriculariose" else False,
            "description": "Taches en forme de losange/fuseau avec un centre grisâtre." if predicted_class == "pyriculariose" else "Feuille saine."
        })

    except Exception as e:
        return JSONResponse(content={"error": str(e)}, status_code=500)
