"""Dashboard des captures de monitoring rice.

La page /dashboard lit le meme dossier que capture_monitoring.py et se recharge
toutes les 30 secondes.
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
            f'<img src="/monitoring/images/{name}" '
            'alt="Feuille de riz analysée" loading="lazy">'
        )
    else:
        image_html = '<div class="missing">Image indisponible</div>'

    received_at = html.escape(str(record.get("received_at", "Date inconnue")))
    filename = html.escape(str(record.get("original_filename", "Nom inconnu")))
    diagnostic = html.escape(str(record.get("diagnostic", "Diagnostic inconnu")))
    raw_confidence = record.get("confidence")
    confidence = html.escape(str(raw_confidence)) if raw_confidence is not None else "—"
    confidence_html = f"{confidence} %" if raw_confidence is not None else confidence

    return f"""
    <article class="card">
      <div class="image-wrapper">{image_html}</div>
      <div class="details">
        <div class="result">
          <span class="label">Diagnostic</span>
          <strong class="diagnostic">{diagnostic}</strong>
        </div>
        <div class="confidence">
          <span>Confiance</span>
          <strong>{confidence_html}</strong>
        </div>
        <dl class="metadata">
          <div><dt>Reçue (UTC)</dt><dd>{received_at}</dd></div>
          <div><dt>Fichier</dt><dd>{filename}</dd></div>
        </dl>
      </div>
    </article>"""


PAGE_START = """<!doctype html>
<html lang="fr">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta http-equiv="refresh" content="30">
  <title>Monitoring des feuilles de riz</title>
  <style>
    :root {
      color-scheme: light;
      --green-900: #123c2b;
      --green-700: #23654a;
      --green-100: #e4f1e9;
      --ink: #18352a;
      --muted: #64766d;
      --line: #dce8e0;
      --surface: #ffffff;
      --background: #f3f7f4;
    }
    * { box-sizing: border-box; }
    body {
      margin: 0;
      min-height: 100vh;
      font-family: Inter, ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
      background: radial-gradient(circle at top right, #e2f0e7 0, transparent 34rem), var(--background);
      color: var(--ink);
    }
    main { width: min(1180px, calc(100% - 32px)); margin: 0 auto; padding: 48px 0 40px; }
    .header { display: flex; align-items: flex-end; justify-content: space-between; gap: 24px; margin-bottom: 26px; }
    .eyebrow { color: var(--green-700); font-size: .74rem; font-weight: 800; letter-spacing: .13em; }
    h1 { margin: .45rem 0 .55rem; color: var(--green-900); font-size: clamp(1.8rem, 4vw, 2.65rem); line-height: 1.12; }
    .subtitle { margin: 0; color: var(--muted); }
    .refresh {
      display: inline-flex;
      align-items: center;
      gap: .5rem;
      flex-shrink: 0;
      padding: .65rem .85rem;
      border: 1px solid var(--line);
      border-radius: 999px;
      background: #ffffffb8;
      color: var(--green-700);
      font-size: .8rem;
      font-weight: 700;
    }
    .refresh-dot { width: 8px; height: 8px; border-radius: 50%; background: #3a9b6d; box-shadow: 0 0 0 4px #3a9b6d1c; }
    .summary { margin: 0 0 16px; color: var(--muted); font-size: .9rem; }
    .grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(280px, 1fr)); gap: 22px; }
    .card {
      overflow: hidden;
      border: 1px solid var(--line);
      border-radius: 20px;
      background: var(--surface);
      box-shadow: 0 8px 28px #173d2a0d;
      transition: transform .18s ease, box-shadow .18s ease;
    }
    .card:hover { transform: translateY(-3px); box-shadow: 0 14px 34px #173d2a14; }
    .image-wrapper { background: #e8eee9; }
    img { display: block; width: 100%; height: 240px; object-fit: cover; }
    .missing { display: grid; place-items: center; width: 100%; height: 240px; color: var(--muted); }
    .details { display: grid; gap: 15px; padding: 20px; }
    .result { display: grid; gap: 5px; }
    .label { color: var(--muted); font-size: .72rem; font-weight: 800; letter-spacing: .08em; text-transform: uppercase; }
    .diagnostic { color: var(--green-900); font-size: 1.3rem; text-transform: capitalize; overflow-wrap: anywhere; }
    .confidence { display: flex; align-items: center; justify-content: space-between; gap: 12px; padding: 10px 12px; border-radius: 10px; background: var(--green-100); color: var(--green-700); font-size: .88rem; }
    .confidence strong { color: var(--green-900); font-size: 1rem; }
    .metadata { display: grid; gap: 10px; margin: 0; padding-top: 14px; border-top: 1px solid var(--line); }
    .metadata div { display: grid; grid-template-columns: 92px minmax(0, 1fr); gap: 12px; font-size: .8rem; }
    .metadata dt { color: var(--muted); }
    .metadata dd { margin: 0; text-align: right; overflow-wrap: anywhere; }
    .empty { padding: 48px 24px; border: 1px dashed #b8cfc0; border-radius: 18px; background: #ffffff80; color: var(--muted); text-align: center; }
    @media (max-width: 640px) {
      main { padding-top: 30px; }
      .header { align-items: flex-start; flex-direction: column; }
      .grid { grid-template-columns: 1fr; }
      .metadata div { grid-template-columns: 1fr; gap: 3px; }
      .metadata dd { text-align: left; }
    }
  </style>
</head>
<body><main>
  <header class="header">
    <div>
      <span class="eyebrow">SUIVI DES PRÉDICTIONS</span>
      <h1>Monitoring des feuilles de riz</h1>
      <p class="subtitle">Les dernières images reçues et leurs résultats.</p>
    </div>
    <span class="refresh"><span class="refresh-dot"></span>Actualisation auto · 30 s</span>
  </header>
"""

PAGE_END = """
</main></body></html>
"""


@router.get("/dashboard", response_class=HTMLResponse, include_in_schema=False)
def dashboard() -> HTMLResponse:
    captures = read_captures()
    recent = list(reversed(captures[-50:]))
    if recent:
        content = '<section class="grid">' + "".join(render_card(record) for record in recent) + "</section>"
    else:
        content = '<p class="empty">Aucune capture pour le moment.</p>'
    summary = f'<p class="summary">{len(captures)} capture(s) enregistrée(s)</p>'
    return HTMLResponse(PAGE_START + summary + content + PAGE_END)


@router.get("/monitoring/images/{image_name}", include_in_schema=False)
def monitoring_image(image_name: str) -> FileResponse:
    image_path = find_image(image_name)
    if image_path is None:
        raise HTTPException(status_code=404, detail="Image introuvable")
    return FileResponse(image_path)
