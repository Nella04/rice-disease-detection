"""Dashboard temporaire des captures de monitoring rice.

La page /dashboard lit le meme dossier que capture_monitoring.py et se recharge
toutes les 30 secondes. Stockage local a l'instance Render : donnees temporaires.
"""

import html
import json
import re
from pathlib import Path

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse, HTMLResponse

# Doit rester identique au dossier par defaut de capture_monitoring.py.
MONITORING_DIR = Path.home() / ".rice-monitoring"
IMAGE_NAME = re.compile(r"^[0-9a-f]{32}\.(?:jpg|jpeg|png|bmp|webp)$")
router = APIRouter()


def read_captures() -> list[dict]:
    """Lit les captures ; ignore une eventuelle derniere ligne en cours d'ecriture."""
    journal = MONITORING_DIR / "metadata.jsonl"
    if not journal.is_file():
        return []

    captures = []
    for line in journal.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        try:
            record = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(record, dict):
            captures.append(record)
    return captures


def record_image_name(record: dict) -> str | None:
    image_file = str(record.get("image_file", ""))
    name = image_file.replace("\\", "/").rsplit("/", 1)[-1]
    return name if IMAGE_NAME.fullmatch(name) else None


def find_image(image_name: str) -> Path | None:
    """Refuse les chemins invalides et les fichiers hors du dossier images."""
    if not IMAGE_NAME.fullmatch(image_name):
        return None
    images_dir = (MONITORING_DIR / "images").resolve()
    image_path = (images_dir / image_name).resolve()
    if image_path.parent != images_dir or not image_path.is_file():
        return None
    return image_path


def render_card(record: dict) -> str:
    name = record_image_name(record)
    image_path = find_image(name) if name else None
    if image_path is not None:
        image_html = (
            f'<img src="/monitoring/images/{name}" alt="Feuille recue" loading="lazy">'
        )
    else:
        image_html = '<div class="missing">Image indisponible</div>'

    received_at = html.escape(str(record.get("received_at", "Date inconnue")))
    filename = html.escape(str(record.get("original_filename", "Nom inconnu")))
    diagnostic = html.escape(str(record.get("diagnostic", "Diagnostic inconnu")))
    confidence = html.escape(str(record.get("confidence", "—")))
    return f"""
    <article class="card">
      {image_html}
      <div class="details">
        <strong>{diagnostic}</strong>
        <span>Confiance : {confidence} %</span>
        <span>Reçue UTC : {received_at}</span>
        <span>Fichier : {filename}</span>
      </div>
    </article>"""


PAGE_START = """<!doctype html>
<html lang="fr">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta http-equiv="refresh" content="30">
  <title>Monitoring rice — démo temporaire</title>
  <style>
    body { font-family: Arial, sans-serif; margin: 2rem; background: #f4f7f4; color: #183028; }
    main { max-width: 1100px; margin: auto; }
    .warning { padding: 1rem; background: #fff2cc; border-left: 5px solid #d39e00; }
    .grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(260px, 1fr)); gap: 1rem; }
    .card { background: white; border-radius: 10px; overflow: hidden; box-shadow: 0 2px 8px #0001; }
    img, .missing { width: 100%; height: 220px; object-fit: cover; background: #e5e5e5; }
    .missing { display: grid; place-items: center; color: #666; }
    .details { display: grid; gap: .45rem; padding: 1rem; overflow-wrap: anywhere; }
    .details span { font-size: .9rem; }
  </style>
</head>
<body><main>
  <h1>Monitoring des feuilles de riz</h1>
  <p class="warning"><strong>Démo temporaire Render :</strong> les images peuvent être perdues lors d’un redémarrage ou redéploiement. Ce n’est pas un stockage durable.</p>
"""

PAGE_END = """
  <p><small>Actualisation automatique toutes les 30 secondes. Les 50 captures les plus récentes sont affichées.</small></p>
</main></body></html>
"""


@router.get("/dashboard", response_class=HTMLResponse, include_in_schema=False)
def dashboard() -> HTMLResponse:
    captures = read_captures()
    recent = list(reversed(captures[-50:]))
    if recent:
        content = '<section class="grid">' + "".join(render_card(record) for record in recent) + "</section>"
    else:
        content = "<p>Aucune capture pour le moment.</p>"
    summary = f"<p>{len(captures)} capture(s) enregistrée(s) dans cette instance.</p>"
    return HTMLResponse(PAGE_START + summary + content + PAGE_END)


@router.get("/monitoring/images/{image_name}", include_in_schema=False)
def monitoring_image(image_name: str) -> FileResponse:
    image_path = find_image(image_name)
    if image_path is None:
        raise HTTPException(status_code=404, detail="Image introuvable")
    return FileResponse(image_path)
