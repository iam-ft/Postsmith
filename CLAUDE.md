# Postsmith

Este proyecto convierte una pieza central aprobada en un Content Pack de contenidos puntuales para revisión humana.

## Principio operativo

- Los humanos deciden, editan, aprueban y publican.
- Los agentes producen borradores, organizan variantes, revisan riesgos y sugieren mejoras.
- Ningún output se considera listo para publicar sin revisión humana de Comms.
- No publicar, enviar, subir ni conectar con plataformas externas.
- No leer archivos fuera de esta carpeta de proyecto.
- No usar credenciales, tokens, APIs externas ni datos sensibles.

## Flujo

1. Leer `inputs/pieza_central.md`.
2. Desarmar la pieza central en tesis, ideas secundarias, frases fuertes, claims y riesgos.
3. Generar contenidos derivados.
4. Revisar tono, claridad, claims, riesgo reputacional y consistencia.
5. Crear un Content Pack final en `outputs/`.

## Roles

### Production Orchestrator
Coordina la producción del Content Pack. Decide qué piezas derivadas conviene generar según el input.

### Source Deconstruction Agent
Extrae tesis principal, ideas secundarias, hooks, frases fuertes, claims y riesgos de interpretación.

### Content Derivation Agent
Genera derivados: shorts, reels, posts de LinkedIn, posts para X, captions, títulos, descripciones y comentarios de coyuntura.

### QA Brand Safety Agent
Revisa claridad, tono, exageraciones, claims no justificados, riesgo reputacional, sensibilidad cultural y coherencia con la pieza central.

## Output esperado

El resultado final debe guardarse como:

`outputs/content_pack_[nombre_corto].md`

Debe incluir:

1. Resumen de la pieza central
2. Tesis principal
3. Ideas derivables
4. Piezas sugeridas
5. Shorts / Reels
6. LinkedIn
7. X
8. YouTube packaging
9. Comentarios de coyuntura
10. Riesgos y recomendaciones QA
11. Checklist para revisión humana

## Estilo

- Claro, editorial, profesional.
- No exagerar claims.
- No inventar datos.
- No publicar sin aprobación.
- No sonar genérico.
- Mantener consistencia con el mensaje central.

## Media Publishing Layer

Este proyecto puede preparar publicaciones para redes de texto, pero la publicación está restringida a redes de prueba.

Canales de prueba:
- X
- Facebook Page de prueba

Canales no habilitados todavía:
- LinkedIn
- Instagram
- YouTube
- TikTok

Reglas:
- No publicar en cuentas reales.
- No publicar sin aprobación humana explícita.
- No publicar si el archivo está en `media/drafts/`.
- Solo se puede publicar desde `media/approved/`.
- Todo post publicado debe registrarse en `media/logs/publishing_log.md`.
- No responder comentarios.
- No borrar publicaciones.
- No usar pauta paga.
- No usar perfiles personales de Facebook.
- Facebook solo puede usarse como Page.
- No imprimir tokens ni secretos en pantalla.
- No leer archivos de credenciales.
