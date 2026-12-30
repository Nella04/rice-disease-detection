# 1. Utiliser une image Python 3.10 légère
FROM python:3.10-slim

# 2. Définir le dossier de travail dans le conteneur
WORKDIR /app

# 3. Empêcher Python d'écrire des fichiers .pyc
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

# 4. Copier et installer les dépendances
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 5. Copier le code de l'API et le modèle entraîné
COPY main.py .

COPY capture_monitoring.py .
COPY monitoring_dashboard.py .
COPY model.pth .

# 6. Exposer le port 8000 pour FastAPI
EXPOSE 8000

# 7. Commande pour démarrer l'API lors du lancement du conteneur
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
