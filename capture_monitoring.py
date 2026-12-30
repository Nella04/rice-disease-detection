"""Proposition isolee de capture pour le monitoring rice.

Ce module est hors du repo et n'est pas encore branche a FastAPI.
Il écrit uniquement dans le dossier de monitoring fourni par l'appelant.
"""

import hashlib
import io
import json
import os
import threading
import uuid
from datetime import datetime, timezone
from pathlib import Path

from PIL import Image

_LOCK = threading.Lock()
_EXTENSIONS = {
    "JPEG": ".jpg",
    "PNG": ".png",
    "BMP": ".bmp",
    "WEBP": ".webp",
}


def capture_prediction(
    image_bytes: bytes,
    original_filename: str | None,
    content_type: str | None,
    diagnostic: str,
    confidence: float,
    monitoring_dir: str | Path | None = None,
) -> dict:
    """Valide et enregistre une image + une ligne JSON, puis retourne les métadonnées.

    Le dossier par défaut est hors du repo : ~/.rice-monitoring.
    Toute erreur est laissée à l'appelant, qui devra la journaliser sans faire
    échouer la prédiction.
    """
    if not image_bytes:
        raise ValueError("Le contenu de l'image est vide")
    if not isinstance(diagnostic, str) or not diagnostic.strip():
        raise ValueError("Le diagnostic est invalide")
    if not isinstance(confidence, (int, float)) or not 0 <= float(confidence) <= 100:
        raise ValueError("La confiance doit être comprise entre 0 et 100")

    root = Path(monitoring_dir) if monitoring_dir is not None else Path.home() / ".rice-monitoring"
    root = root.expanduser().resolve()
    images_dir = root / "images"
    images_dir.mkdir(parents=True, exist_ok=True)
    metadata_path = root / "metadata.jsonl"

    # Vérifie le contenu réel plutôt que de faire confiance au nom ou au MIME.
    try:
        with Image.open(io.BytesIO(image_bytes)) as image:
            image.verify()
        with Image.open(io.BytesIO(image_bytes)) as image:
            image_format = (image.format or "").upper()
    except Exception as error:
        raise ValueError("Le contenu n'est pas une image valide") from error

    extension = _EXTENSIONS.get(image_format)
    if extension is None:
        raise ValueError(f"Format d'image non pris en charge : {image_format or 'inconnu'}")

    prediction_id = uuid.uuid4().hex
    image_name = prediction_id + extension
    image_path = images_dir / image_name
    temporary_path = images_dir / f".{prediction_id}.tmp"
    safe_original_name = Path(original_filename or "").name[:255]
    metadata = {
        "id": prediction_id,
        "received_at": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "original_filename": safe_original_name,
        "content_type": content_type,
        "size_bytes": len(image_bytes),
        "sha256": hashlib.sha256(image_bytes).hexdigest(),
        "image_file": f"images/{image_name}",
        "diagnostic": diagnostic,
        "confidence": round(float(confidence), 2),
    }

    # Le verrou protège les écrivains dans ce processus. Une version multi-
    # processus devra utiliser une base de données ou un verrou interprocessus.
    with _LOCK:
        image_created = False
        try:
            with temporary_path.open("xb") as file:
                file.write(image_bytes)
            if image_path.exists():
                raise FileExistsError(f"Fichier déjà présent : {image_path}")
            os.replace(temporary_path, image_path)
            image_created = True
            with metadata_path.open("a", encoding="utf-8") as journal:
                journal.write(json.dumps(metadata, ensure_ascii=False) + "\n")
        except Exception:
            temporary_path.unlink(missing_ok=True)
            if image_created:
                image_path.unlink(missing_ok=True)
            raise

    return metadata
