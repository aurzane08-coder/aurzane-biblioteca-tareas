---
name: diseno-aurzane
description: Reglas de diseño de AURZANE y revisión visual de arriba abajo. Úsala siempre antes de dar por terminada cualquier página, sección, panel, correo o pantalla de app de AURZANE (web, OVP, colegios, apps), y cuando Adrian pida revisar o mejorar el diseño.
---

# Diseño AURZANE: reglas y revisión de arriba abajo

Adrian no quiere páginas blancas, planas ni monótonas. Cada cosa nueva tiene que verse cuidada en toda su altura, en modo claro y en modo oscuro, en móvil y en ordenador, y todos los botones tienen que llevar a su sitio al momento. Esta skill dice cómo diseñar y cómo comprobarlo antes de entregar.

## 1. Antes de diseñar

- **El modo claro es el que ve casi todo el mundo** (la web arranca en claro). Diseña pensando primero en claro y comprueba después el oscuro.
- Usa las variables de la página (`--navy`, `--navy-2…4`, `--ink…`, `--gold`, `--gold-light`), nunca colores de texto fijos sobre fondos que cambian con el tema. En claro, `--gold` es verde oscuro y `--navy` es casi blanco: un texto oscuro fijo sobre `--gold` queda «verde sobre verde».
- Un botón con fondo de acento lleva el texto en `var(--navy)`; con fondo fijo claro (#F7F4EC), texto #0E1513.

## 2. Que no quede blanco ni monótono

Cada sección nueva lleva al menos dos de estos recursos:
- **Portada con foto real** a lo ancho, con capa oscura en degradado (verde AURZANE `rgba(15,36,29,.95 → .45)`) y el texto en blanco o crema encima.
- **Datos en la portada** (cifras reales, en cajas translúcidas).
- **Bloques teñidos por categoría**: cada tipo tiene dos tonos, uno suave para fondos o chips (`--t`) y uno intenso para texto e iconos en claro (`--t2`). Fondo de tarjeta con `color-mix(in srgb, color 9–16 %, fondo)`, franja de 4–5 px del color, iconos del color.
- **Tarjeta destacada** («Lo próximo», «Recomendado») más grande y con más color que el resto.
- **Bandas con foto** para las llamadas a la acción (preguntar, inscribirse).
- **Avatares o iconos de color** en listas de personas o mensajes.
- **Estados vacíos con imagen o color**, nunca un texto gris solo.

Colores de categoría ya probados (suave / intenso): azul #A9C6F5 / #2457B0, ámbar #F2D06B / #7A5B00, violeta #C9B2F7 / #6A41C4, naranja #F5A05A / #A84B0C, arena #E8DFC9 / #6B5E40. **Nunca rosa.** Estrellas y notas: dorado #C98A0B (claro) / #F2C14E (oscuro).

Menos ruido: lo secundario o largo va en desplegables (`details`), y lo que ya pasó, lo retirado o lo antiguo, en un desplegable al final.

## 3. Imágenes

- Solo fotos reales de la web (banco de AURZANE: `aurzane-biblioteca-tareas/banco/banco.json`, Unsplash o Pexels), con el crédito «Foto: Autor / Unsplash». Nunca imágenes hechas por IA ni dibujos propios.
- **Ninguna foto se repite en la misma página.** Portadas, accesos rápidos y tarjetas usan listas distintas; cuando el usuario no elige foto, se toma la menos usada de su tipo.
- En portadas de guías y libros: sin retratos, sin rosa, color de portada que contraste con la foto.
- Temas sensibles: paisajes, manos u objetos; nunca una persona presentada como enferma.

## 4. Letra

Se mantiene la pareja de toda la web, que ya funciona bien y da unidad: **Instrument Serif** (en CSS se llama «Bodoni Moda») para títulos y cifras grandes, y **Manrope** (en CSS «Instrument Sans») para el texto. No añadir otras fuentes. Títulos de sección 1,2–2,5 rem; texto 0,88–0,95 rem con interlineado 1,5–1,6; líneas de menos de 70 caracteres. Sin mayúsculas sostenidas en etiquetas.

## 5. Subrayados y texto

- Solo se subrayan los enlaces dentro de un párrafo. Nada de subrayado en títulos, botones, tarjetas, menús ni texto que no es enlace.
- Sin rayas largas (—): comas, puntos o palabras de unión.
- Cifras reales y redondeadas hacia abajo («1000+»), dichas de forma que se entiendan.
- Traducción automática para otros idiomas; nunca archivos duplicados por idioma.

## 6. Botones y funcionamiento

- Cada botón hace lo que dice y lleva a su sitio al momento (sin pasos intermedios ni pantallas que cargan para siempre).
- Mínimo 40 px de alto para tocar con el dedo; texto del botón con verbo («Publicar», «Hacer una pregunta»).
- Nada de `alert()` ni `confirm()`: confirmaciones dentro de la página.
- Errores juntos y claros, junto al botón que los provoca.

## 7. Revisión obligatoria antes de entregar (de arriba abajo)

1. **Script** `scripts/revisar_diseno.py` sobre cada página tocada, en los dos temas y dos anchos:
   ```bash
   python3 scripts/revisar_diseno.py URL [URL...] --salida revision --temas claro,oscuro --anchos 1280,390 \
       [--rutas rutas.py] [--antes "js tras cargar"]
   ```
   Corta la página entera en pantallas y avisa de: contraste insuficiente, **imágenes repetidas**, imágenes rotas, **zonas planas** (casi un solo color, sin foto), **subrayados** fuera de sitio, rayas largas, desbordes, botones pequeños o vacíos y errores de JavaScript. En local (el sandbox no llega a aurzane.com) se sirve la copia del servidor y `--rutas` apunta a un archivo con `async def rutas(page, errores)` que da fuentes, fotos y datos de prueba.
2. **Mirar cada pantalla** que genera (`…-pantallaNN.png`), de la primera a la última, no solo la de arriba. El informe no sustituye mirar.
3. **En la web real**, con Claude in Chrome: abrir la página, pegar `scripts/analisis.js` con `javascript_tool` (devuelve los mismos avisos) y bajar haciendo capturas hasta el final. Así se ve el tema claro real y las fotos reales.
4. **Probar los botones** con un guion de Playwright (o en Chrome sin guardar datos reales): cada botón, formulario, filtro y desplegable.
5. Corregir, repetir 1 a 4 hasta que no queden avisos importantes, y solo entonces entregar.

Si algo no se puede comprobar (por ejemplo, la vista de un estudiante real), decirlo y dar a Adrian la prueba que debe hacer él, con lo que debería ver.
