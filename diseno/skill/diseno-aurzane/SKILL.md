---
name: diseno-aurzane
description: Reglas de diseño de AURZANE y revisión visual de cada página entera, de arriba abajo y sección por sección. Úsala antes de dar por terminada cualquier página, sección, panel, correo o pantalla de app de AURZANE (web, OVP, colegios, apps), y siempre que Adrian pida revisar, mejorar o rediseñar algo.
---

# Diseño AURZANE: reglas y revisión de la página entera

Adrian no quiere páginas blancas, planas ni monótonas, ni enlaces subrayados en listas, ni fotos repetidas. El error que más se repite es **revisar solo la parte nueva o solo la de arriba**. Por eso la regla principal es:

> **Se revisa y se arregla la página ENTERA, de la primera sección a la última, también lo que no se ha tocado.** Si se toca una sección del panel del colegio, se revisa todo el panel; si se toca un estilo común, se revisa toda la web.

## 1. Reglas de diseño

**Tema.** El modo claro es el que ve casi todo el mundo (la web arranca en claro): se diseña primero en claro y se comprueba después el oscuro. Se usan las variables de la página (`--navy`, `--navy-2…4`, `--ink…`, `--gold`, `--gold-light`), nunca colores de texto fijos sobre fondos que cambian con el tema: en claro, `--gold` es verde oscuro y `--navy` casi blanco, así que un texto oscuro fijo sobre `--gold` queda «verde sobre verde». Botón con fondo de acento: texto `var(--navy)`; botón crema fijo (#F7F4EC): texto #0E1513.

**Ninguna sección plana.** Cada sección lleva al menos uno de estos recursos, y la página entera alterna varios:
- portada con foto real a lo ancho, capa en degradado verde AURZANE (`rgba(15,36,29,.95 → .45)`) y texto blanco o crema;
- cifras reales en cajas de color o translúcidas sobre la foto;
- bloques teñidos por categoría: tono suave `--t` (fondos, chips) e intenso `--t2` (texto e iconos en claro); tarjeta con `color-mix(in srgb, color 9–16 %, fondo)`, franja de 4–5 px e iconos del color;
- tarjeta destacada («Lo próximo», «Recomendado») más grande y con más color;
- bandas con foto para las llamadas a la acción;
- avatares o iconos de color en listas de personas, mensajes o enlaces;
- estados vacíos con foto o color, nunca un texto gris solo.

Colores de categoría (suave / intenso): azul #A9C6F5 / #2457B0, ámbar #F2D06B / #7A5B00, violeta #C9B2F7 / #6A41C4, naranja #F5A05A / #A84B0C, arena #E8DFC9 / #6B5E40. **Nunca rosa.** Estrellas y notas en dorado #C98A0B (claro) / #F2C14E (oscuro). Nada de verde sobre verde.

**Usar todo el ancho.** En pantallas de ordenador (1100 px o más) el contenido ocupa el ancho de la página (hasta 1280 px), sin una columna estrecha y un gran hueco vacío al lado. Las tarjetas van en rejilla de 3 columnas (4 desde 1500 px). Solo el texto de lectura de un artículo va en una columna cómoda de unos 740 px, y entonces la columna de al lado lleva contenido («También puedes explorar», índice), nunca un hueco. Una columna lateral sin contenido se quita.

**Menos ruido.** Lo secundario o largo va en desplegables; lo pasado, retirado o antiguo, en un desplegable al final.

**Imágenes.** Solo fotos reales de la web (banco `aurzane-biblioteca-tareas/banco/banco.json`, Unsplash, Pexels) con crédito «Foto: Autor / Unsplash»; nunca IA ni dibujos propios. **Ninguna foto se repite en la misma página**: portadas, accesos y tarjetas usan listas distintas, y si el usuario no elige foto se pone la menos usada. Portadas de guías: sin retratos ni rosa, color que contraste con la foto. Temas sensibles: paisajes, manos u objetos.

**Letra.** La pareja de toda la web: Instrument Serif (en CSS «Bodoni Moda») para títulos y cifras, Manrope (en CSS «Instrument Sans») para texto. No se añaden fuentes. Títulos 1,2–2,5 rem; texto 0,88–0,95 rem, interlineado 1,5–1,6, líneas de menos de 70 caracteres. Sin mayúsculas sostenidas en etiquetas («NOMBRE», «EDAD»): sentence case. En móvil, campos de formulario con letra de 16 px o más.

**Subrayados.** Solo se subraya un enlace dentro de un párrafo de texto corrido, con línea fina (1 px, separada 3 px, color atenuado). Nunca en listas de enlaces, tarjetas, tablas, menús, botones ni títulos: ahí el enlace se distingue por el peso, una flecha o un icono, y se subraya solo al pasar el ratón. El arreglo común está en `ai/parches/subrayados.py`.

**Texto.** Sin rayas largas (—). Cifras reales redondeadas a la baja («1000+») y entendibles. Otros idiomas con traducción automática, sin archivos duplicados.

**Rendimiento.** La web tiene que ir rápida en un móvil normal: lo principal visible en menos de 2,5 s (LCP), sin saltos al cargar (CLS menor de 0,1), menos de 1800 elementos por página. Fotos con `width` y `height` (o `aspect-ratio`), con `loading="lazy"` las que están más abajo de la primera pantalla y del tamaño en que se ven (Unsplash con `w=` ajustado; nada de fotos de 3000 px en una tarjeta de 300). Scripts con `defer` salvo `aurzane-paleta.js`, que va sin `defer` a propósito para que no parpadee el tema. Nada de librerías nuevas si se puede hacer con lo que ya hay.

**Botones.** Cada botón hace lo que dice y lleva a su sitio al momento. Alto de 40 px en botones (24 px es el mínimo absoluto de accesibilidad, el que vigila el revisor), texto con verbo («Publicar»), sin `alert()` ni `confirm()`: confirmaciones en la página. Errores juntos y junto al botón que los provoca. Estados: normal, encima, pulsado, foco visible y desactivado.

## 2. Método de revisión (fases)

Inspirado en las revisiones de diseño de equipos como Stripe, Airbnb o Linear y en las guías de interfaz de Vercel, adaptado a AURZANE.

0. **Preparar.** Qué páginas toca el cambio y cuáles comparten estilos con ellas (un CSS común afecta a toda la web). Lista de vistas internas (pestañas del portal, paneles).
1. **Mapa de la página.** Lanzar el revisor (sección 3) y leer el mapa: cada sección de arriba abajo con su veredicto (con foto, con color, con acentos o **plana**). Abrir la captura de **cada** sección y de **cada** pantalla, de la primera a la última.
2. **Interacción.** Probar cada botón, enlace, filtro, desplegable y formulario (Playwright con datos de prueba, o en Chrome sin guardar nada real): que lleve a su sitio al momento, que tenga foco visible, que los formularios avisen de todos los errores a la vez.
3. **Responsive.** 1280, 820 y 390 px siempre: entre 400 y 900 px muchas páginas cambian de menú (la barra lateral pasa a barra de pestañas arriba) y ahí salen errores que no se ven ni en ordenador ni en móvil: sin desborde horizontal, botones de 40 px, letra de campos ≥ 16 px en móvil, menús que se pliegan.
4. **Pulido visual AURZANE.** Las reglas de la sección 1: secciones no planas, colores por categoría, fotos sin repetir, letra, subrayados, mayúsculas, contraste en claro y oscuro.
5. **Accesibilidad.** Contraste 4,5:1 (3:1 en texto grande y componentes), textos alternativos, botones con texto o etiqueta, orden de tabulación lógico, Escape cierra menús, botones de verdad y no divs.
6. **Robustez.** Estados vacíos, cargando y error (con «Reintentar»), textos muy largos, listas largas, sin conexión. Nada que gire para siempre.
7. **Rendimiento.** Los avisos de «Rendimiento» del revisor (saltos al cargar, fotos sin medidas o demasiado grandes, imágenes de abajo sin `lazy`, scripts que frenan, páginas con demasiados elementos) y, en la web real, el tiempo hasta ver lo principal.
8. **Contenido y consola.** Ortografía, sin textos de relleno ni «undefined», sin rayas largas, cifras reales; consola sin errores de JavaScript ni peticiones fallidas.

**Gravedad** (la misma que usa el revisor):
- **Bloqueante**: errores de JavaScript, imágenes rotas, textos de relleno, anclas rotas, desborde horizontal, funciones principales que no van. No se entrega con uno solo.
- **Importante**: espacio mal aprovechado, secciones planas, contraste, fotos repetidas, subrayados, rayas largas, botones vacíos o sin destino. Se corrigen antes de entregar.
- **Mejora**: mayúsculas en etiquetas, botones pequeños, campos con letra pequeña en móvil, imágenes sin alt, fuentes fuera de la marca. Se corrigen si son de la página tocada; si no, se listan.

## 3. El revisor automático

`scripts/revisar_diseno.py` recorre la página entera, recorta cada sección y escribe `informe.html` (con todas las capturas), `informe.md` e `informe.json`.

```bash
# Una o varias páginas, en los dos temas y dos anchos
python3 scripts/revisar_diseno.py URL [URL...] --salida revision --temas claro,oscuro --anchos 1280,820,390

# Desde el sandbox (no llega a aurzane.com): servir la copia del servidor que trae cada día traer.yml
python3 scripts/revisar_diseno.py https://aurzane.com/index.html --espejo /ruta/aurzane-biblioteca-tareas/traer/servidor

# TODA la web de una vez (todas las páginas que hay en la copia del servidor)
python3 scripts/revisar_diseno.py --todo-espejo --espejo traer/servidor --salida revision-web --temas claro --anchos 1280

# Páginas privadas de OVP (portal del estudiante, panel del colegio) con datos de prueba y cada apartado interno
python3 scripts/revisar_diseno.py "https://ovp.aurzane.com/portal.html?qa=estudiante" --espejo traer/servidor \
  --rutas ejemplos/rutas_ovp.py --vistas "inicio=goToPage('resumen');colegio=goToPage('colegio');cuenta=goToPage('cuenta')"
```

Avisa de: espacio mal aprovechado (columna estrecha con hueco vacío al lado), secciones planas, rendimiento (saltos al cargar, fotos sin medidas o enormes, imágenes sin lazy, scripts que frenan), contraste, fotos repetidas (misma foto aunque cambie el tamaño) y rotas, subrayados fuera de un párrafo, rayas largas, mayúsculas sostenidas, textos de relleno, anclas rotas y enlaces sin destino, botones vacíos o pequeños, campos con letra pequeña en móvil, imágenes sin alt, fuentes fuera de la marca, desbordes y errores de JavaScript.

Con `--espejo` las fotos externas se cambian por una imagen neutra de prueba: sirve para la estructura, los colores y los avisos, no para juzgar las fotos. Las fotos y el tema real se miran en la web real (siguiente paso).

**En la web real** (Claude in Chrome o el navegador integrado): abrir la página, ejecutar con `javascript_tool` el contenido de `scripts/analisis.js` como `(FUNCIÓN)()` (devuelve el mapa de secciones y los avisos) y bajar haciendo capturas hasta el final. No se guarda ni publica nada real para probar.

Cada semana, el workflow `revision-diseno.yml` del repositorio pasa el revisor por toda la web (copia del servidor) y deja el informe como artefacto y el resumen en `diseno/revision/resumen.md`. Antes de trabajar en una página, mira ese resumen: si la página tiene avisos, se arreglan también.

## 4. Probar con cuentas reales
**La vista tiene que ser la de verdad.** Una página privada sin sesión redirige al inicio de sesión, y revisar eso no vale (el revisor lo marca como bloqueante «La página no llegó a mostrarse»). Las páginas privadas se revisan con `--rutas` (sesión de prueba) o en el navegador donde Adrian tiene la cuenta abierta. En copias locales sin `aurzane-ds.js` hay que poner el tema claro a mano antes de mirar contrastes.

**Con la cuenta real abierta**: ejecutar `analisis.js` en esa pestaña, al ancho que tenga y en cada apartado del menú, porque es lo que él ve.


Las cuentas las abre Adrian: nunca se escriben contraseñas ni se crean cuentas. Si hace falta una sesión (panel del colegio, portal del estudiante), se le pide que entre él en el navegador que se va a usar. Lo que se cree para probar (una tarea, una publicación) lleva «Prueba» en el título, se dice en el informe y se retira al terminar; nada se borra.

## 5. Antes de entregar

1. Revisor sin bloqueantes ni importantes (y los avisos de rendimiento de las páginas tocadas, resueltos) en las páginas tocadas, en claro y oscuro, 1280, 820 y 390.
2. Todas las capturas de sección y de pantalla miradas, de arriba abajo.
3. Botones probados.
4. Comprobación en la web real con el tema claro y las fotos de verdad.
5. Lo que no se pueda comprobar (la vista de un estudiante real, un móvil concreto) se dice, con la prueba que debe hacer Adrian y lo que debería ver.

El informe para Adrian: qué se revisó (páginas, temas, anchos), lo corregido y lo que queda, por gravedad, con capturas de antes y después de lo importante.
