# Postsmith

Convierte una pieza central aprobada (un ensayo, artículo o post largo) en un Content Pack de piezas derivadas — shorts, LinkedIn, X, YouTube packaging, comentarios de coyuntura — listas para revisión humana. Incluye una capa opcional de publicación en canales de prueba (X, Facebook Page) con múltiples guardrails.

Los agentes generan borradores. Ningún contenido se considera listo para publicar sin revisión humana. Ver `CLAUDE.md` para las reglas operativas completas.

## Requisitos

**Para generar Content Packs (uso principal):**
- [Claude Code](https://claude.com/claude-code) instalado.

No hay dependencias de paquetes para esta parte — los agentes solo leen y escriben archivos markdown dentro del proyecto.

**Para publicar en los canales de prueba (X / Facebook Page), opcional:**
- Python 3
- `pip install tweepy requests`
- Credenciales propias en variables de entorno (no se incluyen ni se comparten):
  - `X_API_KEY`, `X_API_SECRET`, `X_ACCESS_TOKEN`, `X_ACCESS_TOKEN_SECRET`
  - `FB_PAGE_ID`, `FB_PAGE_ACCESS_TOKEN`

Sin `--live`, los scripts de publicación corren siempre en modo dry-run — se puede probar el flujo completo sin credenciales.

## Cómo empezar

1. Cloná el repo.
2. Poné tu pieza central en `inputs/pieza_central.md`.
3. Abrí el proyecto con Claude Code y pedile que arranque el flujo (por ejemplo: "generá el content pack a partir de la pieza central").
4. Revisá el resultado en `outputs/content_pack_*.md`.
5. Si vas a usar la capa de publicación de prueba: revisá `config/channels.md` para el flujo de aprobación (borrador → `media/approved/` → dry-run → confirmación humana → live).

## Estructura

```
.claude/agents/   Definiciones de los agentes (orchestrator, deconstruction, derivation, QA, media packager, publisher)
config/           Configuración de canales de publicación de prueba
inputs/           Pieza central a procesar (no versionado en este template)
outputs/          Content Packs generados
templates/        Plantilla del Content Pack
scripts/          Scripts de publicación de prueba (X, Facebook Page) — dry-run por defecto
media/            drafts/ → approved/ → published/, más logs/ de toda publicación
```

## Seguridad

- Las credenciales van solo por variables de entorno, nunca en archivos versionados (`.env` está en `.gitignore`).
- Los scripts de publicación solo aceptan archivos desde `media/approved/`.
- Publicar en modo `--live` requiere confirmación humana explícita en el momento de ejecutar el script.
- No hay integración con cuentas reales — solo canales de prueba (X, Facebook Page de prueba).
