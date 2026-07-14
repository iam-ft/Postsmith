#!/usr/bin/env python3
"""
Post to X — test account. Dry-run by default.

Usage:
    python scripts/post_to_x.py media/approved/post.json
    python scripts/post_to_x.py media/approved/post.json --live

Rules:
    - Only accepts files from media/approved/.
    - Dry-run by default. Requires --live to publish.
    - Reads credentials from env vars only. Never prints them.
    - Logs every run to media/logs/publishing_log.md.
    - Human confirmation required before live publish.

Expected file format (JSON):
    {
        "channel": "x",
        "text": "Post text (max 280 chars)",
        "scheduled_time": "2026-05-11 09:00",   (optional, informational only)
        "approved_by": "Name",
        "approved_date": "2026-05-08",
        "source_pack": "content_pack_v01.md"
    }

    Plain text files are also accepted (text only, no metadata).

Required env vars (set by operator, never logged):
    X_API_KEY
    X_API_SECRET
    X_ACCESS_TOKEN
    X_ACCESS_TOKEN_SECRET

Note on scheduling:
    The X free/basic API tier does not support native post scheduling.
    Use scheduled_time as an editorial reference only.
    For deferred publishing, run this script manually at the indicated time.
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

X_MAX_CHARS = 280


# ---------------------------------------------------------------------------
# Validation
# ---------------------------------------------------------------------------

def validate_source(file_path: Path) -> None:
    """Reject any path not strictly inside media/approved/."""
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
    text = post.get("text", "")
    if not text:
        sys.exit("ERROR: El post no tiene campo 'text'.")
    if len(text) > X_MAX_CHARS:
        sys.exit(
            f"ERROR: El texto supera {X_MAX_CHARS} caracteres ({len(text)}).\n"
            f"Recortar antes de publicar."
        )


# ---------------------------------------------------------------------------
# Credentials — read from env, never printed
# ---------------------------------------------------------------------------

def get_credentials() -> dict:
    required = ["X_API_KEY", "X_API_SECRET", "X_ACCESS_TOKEN", "X_ACCESS_TOKEN_SECRET"]
    missing = [k for k in required if not os.environ.get(k)]
    if missing:
        sys.exit(
            f"\nERROR: Variables de entorno faltantes: {', '.join(missing)}\n"
            "Las credenciales deben estar en el entorno, no en archivos.\n"
            "Ejemplo: export X_API_KEY=... (en la sesión de terminal, no en código)"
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

def dry_run_preview(post: dict, source_file: Path) -> None:
    text = post.get("text", "")
    print("\n" + "=" * 60)
    print("DRY-RUN — sin publicar")
    print("=" * 60)
    print(f"Canal:              X (cuenta de prueba)")
    print(f"Origen:             {source_file}")
    print(f"Aprobado por:       {post.get('approved_by', 'no especificado')}")
    print(f"Fecha aprobación:   {post.get('approved_date', 'no especificada')}")
    print(f"Fecha/hora sugeri.: {post.get('scheduled_time', 'no especificada')}")
    print(f"Caracteres:         {len(text)} / {X_MAX_CHARS}")
    print(f"\nTexto:\n{text}")
    print("\nNOTA: X no soporta programación nativa en tier básico.")
    print("      Usar scheduled_time como referencia editorial y ejecutar manualmente.")
    print("\nNinguna publicación fue enviada.")
    print("Para publicar: python scripts/post_to_x.py <archivo> --live")
    print("=" * 60)


# ---------------------------------------------------------------------------
# Live publish
# ---------------------------------------------------------------------------

def post_live(post: dict, source_file: Path) -> None:
    try:
        import tweepy  # type: ignore
    except ImportError:
        sys.exit(
            "ERROR: tweepy no instalado.\n"
            "Instalar con: pip install tweepy"
        )

    creds = get_credentials()
    client = tweepy.Client(
        consumer_key=creds["X_API_KEY"],
        consumer_secret=creds["X_API_SECRET"],
        access_token=creds["X_ACCESS_TOKEN"],
        access_token_secret=creds["X_ACCESS_TOKEN_SECRET"],
    )

    text = post["text"]
    print(f"\nEnviando a X (cuenta de prueba)...")

    try:
        response = client.create_tweet(text=text)
    except Exception as e:
        # Avoid printing full exception in case it contains credential details
        msg = str(e)
        if any(k in msg for k in ["api_key", "token", "secret", "bearer"]):
            msg = "[detalles omitidos para evitar exposición de credenciales]"
        write_log("X", text, "LIVE", status=f"error")
        sys.exit(f"ERROR al publicar en X: {msg}")

    post_id = str(response.data.get("id", "desconocido")) if response.data else "desconocido"
    print(f"Publicado. Post ID: {post_id}")
    write_log("X", text, "LIVE", post_id=post_id, status="publicado")


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(
        description=(
            "Publica un post en X de prueba. Dry-run por defecto.\n"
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
    args = parser.parse_args()

    source_file = Path(args.file)
    if not source_file.exists():
        sys.exit(f"ERROR: Archivo no encontrado: {source_file}")

    post = load_post(source_file)
    validate_post(post)

    if not args.live:
        dry_run_preview(post, source_file)
        write_log("X", post["text"], "DRY-RUN", status="dry-run")
        return

    # Live path — show full preview and require explicit confirmation
    print("\n" + "=" * 60)
    print("MODO LIVE — esto publicará de verdad en X de prueba")
    print("=" * 60)
    print(f"Canal:    X (cuenta de prueba)")
    print(f"Origen:   {source_file}")
    print(f"Texto:\n{post['text']}")
    print(f"\nCaracteres: {len(post['text'])} / {X_MAX_CHARS}")
    print("=" * 60)
    confirm = input("\nEscribí CONFIRMO para continuar (cualquier otra cosa cancela): ")
    if confirm.strip() != "CONFIRMO":
        sys.exit("Publicación cancelada por el operador.")

    post_live(post, source_file)


if __name__ == "__main__":
    main()
