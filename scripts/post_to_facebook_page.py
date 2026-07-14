#!/usr/bin/env python3
"""
Post to Facebook Page — test page. Dry-run by default.

Usage:
    python scripts/post_to_facebook_page.py media/approved/post.json
    python scripts/post_to_facebook_page.py media/approved/post.json --live
    python scripts/post_to_facebook_page.py media/approved/post.json --live --schedule

Rules:
    - Only accepts files from media/approved/.
    - Dry-run by default. Requires --live to publish.
    - --schedule requires --live. Uses scheduled_time from the post file.
    - Reads credentials from env vars only. Never prints them.
    - Logs every run to media/logs/publishing_log.md.
    - Human confirmation required before live publish.
    - Only Facebook Page. Never personal profiles.

Expected file format (JSON):
    {
        "channel": "facebook_page",
        "text": "Post text",
        "scheduled_time": "2026-05-11 11:00",   (required for --schedule)
        "approved_by": "Name",
        "approved_date": "2026-05-08",
        "source_pack": "content_pack_v01.md"
    }

    Plain text files are also accepted (text only, no scheduling support).

Required env vars (set by operator, never logged):
    FB_PAGE_ID              — Page ID (not personal profile)
    FB_PAGE_ACCESS_TOKEN    — Page access token with pages_manage_posts scope

Scheduling:
    Facebook Graph API supports scheduling via:
      POST /{page-id}/feed
        message=<text>
        scheduled_publish_time=<unix_timestamp>
        published=false
    Minimum: 10 minutes ahead. Maximum: ~6 months ahead.
    Timezone for parsing scheduled_time: America/Argentina/Buenos_Aires (ART).
"""

import argparse
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
APPROVED_DIR = (PROJECT_ROOT / "media" / "approved").resolve()
LOGS_DIR = PROJECT_ROOT / "media" / "logs"
LOG_FILE = LOGS_DIR / "publishing_log.md"

FB_GRAPH_VERSION = "v19.0"
SCHEDULE_MIN_SECONDS = 600   # Facebook minimum: 10 minutes ahead
TZ_LABEL = "America/Argentina/Buenos_Aires"


# ---------------------------------------------------------------------------
# Timezone helper — supports Python 3.9+ zoneinfo and older fallback
# ---------------------------------------------------------------------------

def get_art_tz():
    try:
        from zoneinfo import ZoneInfo
        return ZoneInfo(TZ_LABEL)
    except ImportError:
        try:
            from backports.zoneinfo import ZoneInfo  # type: ignore
            return ZoneInfo(TZ_LABEL)
        except ImportError:
            # Last resort: fixed UTC-3 offset
            from datetime import timedelta
            class FixedUTCMinus3(timezone):
                pass
            return timezone(timedelta(hours=-3), name=TZ_LABEL)


# ---------------------------------------------------------------------------
# Validation
# ---------------------------------------------------------------------------

def validate_source(file_path: Path) -> None:
    resolved = file_path.resolve()
    if not str(resolved).startswith(str(APPROVED_DIR) + os.sep) and resolved != APPROVED_DIR:
        sys.exit(
            f"\nERROR: Publicación rechazada.\n"
            f"Solo se puede publicar desde: {APPROVED_DIR}\n"
            f"Origen recibido:              {resolved}\n"
            f"Para publicar, mover el archivo a media/approved/ primero."
        )


def load_post(file_path: Path) -> dict:
    validate_source(file_path)
    if file_path.suffix.lower() == ".json":
        try:
            with open(file_path, encoding="utf-8") as f:
                return json.load(f)
        except json.JSONDecodeError as e:
            sys.exit(f"ERROR: No se pudo parsear el JSON: {e}")
    else:
        text = file_path.read_text(encoding="utf-8").strip()
        return {"text": text}


def validate_post(post: dict) -> None:
    if not post.get("text", "").strip():
        sys.exit("ERROR: El post no tiene campo 'text'.")


def parse_scheduled_time(time_str: str) -> int:
    """Parse 'YYYY-MM-DD HH:MM' (ART) and return Unix timestamp (UTC)."""
    time_str = time_str.strip().replace("T", " ")[:16]
    try:
        tz = get_art_tz()
        dt_local = datetime.strptime(time_str, "%Y-%m-%d %H:%M").replace(tzinfo=tz)
        return int(dt_local.timestamp())
    except ValueError as e:
        sys.exit(
            f"ERROR: No se pudo parsear scheduled_time '{time_str}'.\n"
            f"Formato esperado: YYYY-MM-DD HH:MM\n"
            f"Detalle: {e}"
        )


# ---------------------------------------------------------------------------
# Credentials — read from env, never printed
# ---------------------------------------------------------------------------

def get_credentials() -> dict:
    required = ["FB_PAGE_ID", "FB_PAGE_ACCESS_TOKEN"]
    missing = [k for k in required if not os.environ.get(k)]
    if missing:
        sys.exit(
            f"\nERROR: Variables de entorno faltantes: {', '.join(missing)}\n"
            "Las credenciales deben estar en el entorno, no en archivos.\n"
            "Ejemplo: export FB_PAGE_ACCESS_TOKEN=... (en la sesión de terminal)"
        )
    return {k: os.environ[k] for k in required}


# ---------------------------------------------------------------------------
# Logging — no tokens, no secrets
# ---------------------------------------------------------------------------

def write_log(canal: str, texto: str, mode: str, post_id: str = "n/a", status: str = "ok") -> None:
    LOGS_DIR.mkdir(parents=True, exist_ok=True)
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    preview = texto[:80].replace("\n", " ")
    if len(texto) > 80:
        preview += "..."
    header = (
        "# Publishing Log\n\n"
        "| Timestamp | Canal | Modo | Texto (preview) | Post ID | Estado |\n"
        "|---|---|---|---|---|---|\n"
    )
    line = f"| {now} | {canal} | {mode} | {preview} | {post_id} | {status} |\n"
    if not LOG_FILE.exists():
        LOG_FILE.write_text(header, encoding="utf-8")
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(line)


# ---------------------------------------------------------------------------
# Dry-run
# ---------------------------------------------------------------------------

def dry_run_preview(post: dict, source_file: Path, schedule: bool) -> None:
    text = post.get("text", "")
    sched = post.get("scheduled_time", "no especificada")
    print("\n" + "=" * 60)
    print("DRY-RUN — sin publicar")
    print("=" * 60)
    print(f"Canal:              Facebook Page (cuenta de prueba)")
    print(f"Origen:             {source_file}")
    print(f"Aprobado por:       {post.get('approved_by', 'no especificado')}")
    print(f"Fecha aprobación:   {post.get('approved_date', 'no especificada')}")
    print(f"Fecha/hora sugeri.: {sched}  [{TZ_LABEL}]")

    if schedule and sched != "no especificada":
        ts = parse_scheduled_time(sched)
        now_ts = int(datetime.now(timezone.utc).timestamp())
        delta_min = (ts - now_ts) // 60
        print(f"  → Unix timestamp (Graph API): {ts}")
        print(f"  → Tiempo hasta publicación: ~{delta_min} minutos")
        if delta_min < 10:
            print("  ADVERTENCIA: Menos de 10 minutos. Facebook rechazará la programación.")

    print(f"\nTexto:\n{text}")
    print("\nNinguna publicación fue enviada.")
    print("Para publicar ahora:       python scripts/post_to_facebook_page.py <archivo> --live")
    print("Para programar:            python scripts/post_to_facebook_page.py <archivo> --live --schedule")
    print("=" * 60)


# ---------------------------------------------------------------------------
# Live publish
# ---------------------------------------------------------------------------

def post_live(post: dict, source_file: Path, schedule: bool) -> None:
    try:
        import requests  # type: ignore
    except ImportError:
        sys.exit(
            "ERROR: requests no instalado.\n"
            "Instalar con: pip install requests"
        )

    creds = get_credentials()
    page_id = creds["FB_PAGE_ID"]
    token = creds["FB_PAGE_ACCESS_TOKEN"]

    text = post["text"]
    url = f"https://graph.facebook.com/{FB_GRAPH_VERSION}/{page_id}/feed"

    payload: dict = {"message": text, "access_token": token}
    mode_label = "LIVE"

    if schedule:
        sched = post.get("scheduled_time")
        if not sched:
            sys.exit("ERROR: --schedule requiere campo 'scheduled_time' en el archivo.")
        ts = parse_scheduled_time(sched)
        now_ts = int(datetime.now(timezone.utc).timestamp())
        if ts < now_ts + SCHEDULE_MIN_SECONDS:
            sys.exit(
                f"ERROR: scheduled_time debe ser al menos 10 minutos en el futuro.\n"
                f"Ajustar la fecha en el archivo antes de reintentar."
            )
        payload["scheduled_publish_time"] = ts
        payload["published"] = "false"
        mode_label = "LIVE-SCHEDULED"
        print(f"\nModo: publicación programada (timestamp preparado, no impreso).")
    else:
        print(f"\nModo: publicación inmediata.")

    print(f"Enviando a Facebook Page de prueba (ID: {page_id})...")

    try:
        response = requests.post(url, data=payload)
    except Exception as e:
        write_log("Facebook Page", text, mode_label, status="error-conexion")
        sys.exit(f"ERROR de conexión con Graph API: {e}")

    if response.status_code == 200:
        try:
            data = response.json()
            post_id = str(data.get("id", "desconocido"))
        except Exception:
            post_id = "desconocido"
        print(f"Publicado. Post ID: {post_id}")
        write_log("Facebook Page", text, mode_label, post_id=post_id, status="publicado")
    else:
        # Avoid printing full response body — may contain token echoed back
        write_log("Facebook Page", text, mode_label, status=f"error-{response.status_code}")
        sys.exit(
            f"ERROR: Respuesta {response.status_code} de Facebook Graph API.\n"
            "Verificar permisos del token y que sea una Page (no perfil personal)."
        )


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(
        description=(
            "Publica un post en Facebook Page de prueba. Dry-run por defecto.\n"
            "Solo acepta archivos desde media/approved/."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("file", help="Ruta al archivo aprobado (media/approved/)")
    parser.add_argument(
        "--live",
        action="store_true",
        help="Publicar de verdad. Sin este flag, solo dry-run.",
    )
    parser.add_argument(
        "--schedule",
        action="store_true",
        help=(
            "Programar el post usando scheduled_time del archivo. "
            "Requiere --live. Mínimo 10 minutos en el futuro."
        ),
    )
    args = parser.parse_args()

    if args.schedule and not args.live:
        sys.exit("ERROR: --schedule requiere --live.")

    source_file = Path(args.file)
    if not source_file.exists():
        sys.exit(f"ERROR: Archivo no encontrado: {source_file}")

    post = load_post(source_file)
    validate_post(post)

    if not args.live:
        dry_run_preview(post, source_file, schedule=args.schedule)
        write_log("Facebook Page", post["text"], "DRY-RUN", status="dry-run")
        return

    # Live path
    print("\n" + "=" * 60)
    print("MODO LIVE — esto publicará de verdad en Facebook Page de prueba")
    print("=" * 60)
    print(f"Canal:    Facebook Page (cuenta de prueba)")
    print(f"Origen:   {source_file}")
    print(f"Texto:\n{post['text']}")
    if args.schedule:
        print(f"\nProgramado para: {post.get('scheduled_time', 'ver archivo')} [{TZ_LABEL}]")
    print("=" * 60)
    confirm = input("\nEscribí CONFIRMO para continuar (cualquier otra cosa cancela): ")
    if confirm.strip() != "CONFIRMO":
        sys.exit("Publicación cancelada por el operador.")

    post_live(post, source_file, schedule=args.schedule)


if __name__ == "__main__":
    main()
