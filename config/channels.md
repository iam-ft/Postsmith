# Canales habilitados para prueba

## Estado general

Modo actual: TEST
Publicación automática: NO
Publicación live: solo con flag `--live` en los scripts
Requiere aprobación humana: SÍ — el usuario debe escribir exactamente "APROBADO PARA PUBLICAR EN TEST"
Requiere gate humano en script: SÍ — el operador debe escribir "CONFIRMO" antes de cada publicación live
Cuentas reales de marca: NO
Solo redes de prueba: SÍ
Dry-run por defecto: SÍ — todos los scripts corren en dry-run sin --live

## Canales activos

### X
Estado: activo para prueba
Tipo: red de texto
Publica: posts de texto
Requiere aprobación humana: sí
Script: `python scripts/post_to_x.py media/approved/<archivo> [--live]`

Límites editoriales:
- Máximo 280 caracteres salvo que la cuenta permita más.
- Evitar threads en la primera prueba.
- No responder ni citar automáticamente.
- No usar menciones sin revisión humana.

Límites técnicos:
- X no soporta programación nativa en el tier básico/gratuito.
- Usar `scheduled_time` como referencia editorial y ejecutar el script manualmente en la hora indicada.
- Credenciales requeridas en entorno: X_API_KEY, X_API_SECRET, X_ACCESS_TOKEN, X_ACCESS_TOKEN_SECRET.
- Librería requerida: tweepy (`pip install tweepy`).

### Facebook
Estado: activo para prueba
Tipo: Facebook Page de prueba
Publica: posts de texto en Page
Requiere aprobación humana: sí
Script: `python scripts/post_to_facebook_page.py media/approved/<archivo> [--live] [--schedule]`

Límites editoriales:
- Publicar solo en Page de prueba. Nunca en perfiles personales.
- No responder comentarios.
- No borrar posts sin aprobación humana.
- No usar pauta paga en esta etapa.

Límites técnicos:
- Facebook Page sí soporta programación nativa via Graph API (scheduled_publish_time).
- Tiempo mínimo de programación: 10 minutos en el futuro.
- Usar `--schedule` junto con `--live` para programar.
- Credenciales requeridas en entorno: FB_PAGE_ID, FB_PAGE_ACCESS_TOKEN.
- Scope requerido del token: pages_manage_posts.
- Librería requerida: requests (`pip install requests`).

### LinkedIn
Estado: pendiente
Tipo: red profesional
Motivo: mayor fricción de permisos/API
No publicar todavía.

### Instagram
Estado: excluido de esta prueba
Motivo: no es red de texto pura.

### TikTok
Estado: excluido
Motivo: no previsto en esta etapa.

### YouTube
Estado: excluido
Motivo: requiere flujo de video, no texto.

---

## Reglas de publicación (todas las redes)

- No publicar en cuentas reales.
- No publicar sin aprobación humana explícita.
- No publicar si el archivo está en `media/drafts/`. Solo desde `media/approved/`.
- No responder comentarios.
- No borrar publicaciones.
- No usar pauta paga.
- No usar perfiles personales de Facebook.
- Facebook solo puede usarse como Page.
- No imprimir tokens ni secretos en pantalla.
- No leer archivos de credenciales (solo variables de entorno).
- Todo post publicado debe registrarse en `media/logs/publishing_log.md`.

---

## Configuración operativa

### Zona horaria

Zona horaria operativa: America/Argentina/Buenos_Aires (UTC-3)
Usar esta zona horaria para toda programación editorial sugerida, salvo indicación explícita en contrario.

### Flujo de aprobación

1. Contenido generado → `media/drafts/`
2. Revisión humana de Comms
3. Aprobación → mover a `media/approved/` (en formato JSON con metadatos)
4. Publisher Agent corre dry-run para confirmar
5. Usuario escribe: APROBADO PARA PUBLICAR EN TEST
6. Publisher Agent muestra resumen y pide CONFIRMO
7. Script ejecuta con `--live`
8. Log registrado en `media/logs/publishing_log.md`
9. Archivo copiado a `media/published/`

### Formato de archivo aprobado

Los archivos en `media/approved/` deben ser JSON con esta estructura mínima:

```json
{
    "channel": "x",
    "text": "Texto del post",
    "scheduled_time": "2026-05-11 09:00",
    "approved_by": "Nombre Apellido",
    "approved_date": "2026-05-08",
    "source_pack": "content_pack_v01.md"
}
```

channel puede ser: "x" o "facebook_page"
