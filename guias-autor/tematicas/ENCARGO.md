# Encargo: guías temáticas AURZANE (español e inglés)

Escribes guías para AURZANE MIND, firmadas por Adrián Sánchez Samaniego, psicólogo clínico. Son guías largas, rigurosas y prácticas para todo el público: alguien sin formación en psicología tiene que entenderlas y poder aplicarlas desde el primer día, y un profesional no tiene que encontrar nada incorrecto.

## Qué entregar por cada guía
1. `guias-autor/tematicas/es/<slug>.json` (español de España, comprensible en Latinoamérica).
2. `guias-autor/tematicas/en/<slug-en>.json` (inglés natural, escrito como un nativo, no traducción literal; adapta ejemplos, refranes y recursos al público angloparlante).

Ruta absoluta del repositorio: /home/claude/aurzane-biblioteca-tareas. No hagas git commit ni push: solo escribe los archivos.

## Formato del JSON (mismas claves en los dos idiomas)
```json
{
  "slug": "calma-la-ansiedad-en-4-semanas",
  "idioma": "es",
  "par": "calm-anxiety-in-4-weeks",
  "tema": "ansiedad",
  "tipo": "Guía práctica",
  "publico": "Para todos",
  "titulo": "Calma la ansiedad en 4 semanas",
  "subtitulo": "Una frase de 15 a 25 palabras que diga qué consigue quien la lea.",
  "autor": {"nombre": "Adrián Sánchez Samaniego", "rol": "Psicólogo clínico"},
  "fecha": "2026-12-22",
  "introduccion": ["párrafo", "párrafo", "párrafo"],
  "capitulos": [
    {"titulo": "...", "entrada": "Una o dos frases que resumen el capítulo.", "html": "<p>...</p>", "consejo": "opcional, una frase práctica"}
  ],
  "conclusion": ["idea clave 1", "idea clave 2", "... 6 a 10"],
  "contra": "Texto de contraportada de 25 a 40 palabras.",
  "pausas": [{"tras": 3, "frase": "Cita real y verificable o refrán", "autor_frase": "Autor real"}],
  "ayuda": true,
  "fuentes": ["Referencia APA 7 completa", "..."],
  "palabras_clave": ["5 a 8 búsquedas reales que haría alguien para encontrar esta guía"]
}
```
- `tema`: una palabra en minúsculas sin tildes que agrupe la guía (ansiedad, animo, relaciones, autoestima, habitos, estudio, trabajo, familia, emociones, bienestar, carrera).
- `par`: el slug de la versión en el otro idioma.
- `ayuda: true` si el tema puede tocar crisis, autolesiones o riesgo (el generador añade los teléfonos de crisis por país; tú no los escribas).

## Extensión y estructura
- Entre **6.000 y 8.000 palabras** en los capítulos de la versión en español (la inglesa, equivalente). Entre 9 y 13 capítulos.
- Recorrido recomendado (adáptalo al tema):
  1. Qué es y qué no es (explicado sin tecnicismos; si usas un término técnico, lo explicas).
  2. Por qué pasa: qué dice la ciencia (modelos actuales, con fuentes).
  3. Cómo saber dónde estás: una autoevaluación breve y orientativa (nunca un diagnóstico), en tabla.
  4. El plan por semanas o por pasos: si el título promete "4 semanas", "30 días" u "8 semanas", el plan cumple exactamente esa duración, con objetivos, tareas diarias y cómo saber que avanzas.
  5. Técnicas con respaldo científico, cada una con: para qué sirve, paso a paso, un ejemplo de la vida real, errores frecuentes.
  6. Fichas de trabajo para rellenar (tablas HTML con columnas y filas vacías) y registros.
  7. Un caso realista (inventado y anonimizado, se dice que es ilustrativo).
  8. Mitos y realidades.
  9. Recaídas y obstáculos: qué hacer cuando no sale.
  10. Cuándo pedir ayuda profesional y qué tipo de profesional.
- HTML permitido en `html`: p, h3, h4, ul, ol, li, strong, em, table, thead, tbody, tr, th, td, blockquote. Nada de estilos, clases, imágenes ni enlaces.

## Rigor (innegociable)
- Solo técnicas y datos con respaldo: terapia cognitivo conductual, activación conductual, exposición, ACT, mindfulness basado en evidencia, higiene y TCC del sueño (CBT-I), entrevista motivacional, DBT, teoría del apego, etc., según el tema.
- **Fuentes reales y verificables**: entre 8 y 15 por guía (metaanálisis, guías clínicas NICE/APA/OMS, manuales y artículos clave). Si dudas de un dato, una cifra o una referencia, compruébalo con WebSearch; si no lo puedes comprobar, no lo pongas. Nunca inventes autores, años, revistas ni cifras.
- Cifras con la fuente al lado en el texto (por ejemplo: "según la OMS (2023)…").
- Nada de promesas de curación ni de sustituir terapia. Lenguaje cuidadoso, sin culpabilizar, sin estigmatizar.
- Las citas de las pausas deben ser reales y con su autor correcto; si no estás seguro, usa un refrán popular con "Refrán".
- Para las guías de niños, adolescentes o docentes, adapta el lenguaje a madres, padres y profesores.

## Estilo
- Cercano, claro, en segunda persona (tú / you), frases cortas, ejemplos cotidianos.
- **Sin rayas largas (—) ni medias (–)**: usa comas, puntos o paréntesis.
- Nada de relleno ni frases de autoayuda vacías. Cada párrafo tiene que enseñar algo o dar algo que hacer.
- Títulos de capítulo concretos y atractivos (no "Capítulo 1").

## Al terminar cada guía
Comprueba con un script de Python que el JSON es válido, que no hay "—" ni "–", y cuenta las palabras de los capítulos. Si no llega a 6.000 palabras, amplía con contenido útil (más técnicas, ejemplos, fichas), nunca con relleno.

Devuelve al final una lista con: slug es, slug en, palabras de cada versión y cualquier duda.
