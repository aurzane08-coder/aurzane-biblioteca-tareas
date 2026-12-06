# Estado oficial de universidades (Perú y Argentina)

Marca qué instituciones pueden admitir estudiantes según el regulador de cada país, para que el catálogo
de NEXUS y la app Carreras no recomienden universidades sin licencia o cerradas.

## Qué cambia

| País | Fuente oficial | Cambio |
|---|---|---|
| Perú | Lista de SUNEDU de universidades con licencia vigente (al 25/08/2026) | 101 universidades del catálogo marcadas como licenciadas, 4 licenciadas nuevas añadidas, 42 sin licencia vigente |
| Argentina | Listado de instituciones universitarias de la SPU (diciembre de 2024) | Tipo de gestión en 31 instituciones que no lo tenían, 4 cerradas o que desistieron, 4 duplicados vacíos ocultos |

Las instituciones sin licencia o cerradas **conservan su ficha y su URL** (nada se rompe), con un aviso claro y
`noindex`, pero salen de los listados, del buscador, de los conteos y del sitemap.

## Cómo aplicarlo

1. En Supabase, SQL Editor (con la traducción automática de Chrome desactivada), ejecutar:
   `supabase/migrations/20261130120000_universidades_estado_oficial.sql`
2. Después ejecutar `tools/univ/salida/estado_oficial.sql`.
   Si algo no cuadra, el SQL se detiene y no cambia nada. Si todo va bien, termina con una tabla resumen:
   Perú 105 licenciadas y 42 sin licencia; Argentina 4 cerradas y 4 ocultas.
3. Volver a generar el portal de NEXUS con `tools/univ/gen/gen.py` (exportación de Supabase actualizada) y subirlo.

Los dos SQL son repetibles: se pueden ejecutar varias veces y dejan el mismo resultado.

## Actualizar en el futuro

Sustituir los ficheros de `tools/univ/fuentes/` por la lista oficial nueva y ejecutar:
`python3 tools/univ/estado_oficial.py tools/univ/salida/estado_oficial.sql`

## Pendiente

- Perú: carreras de las 10 universidades licenciadas que aún no las tienen (las 4 nuevas y 6 licenciadas hace poco).
- Perú: institutos y escuelas de educación superior licenciados por el MINEDU (unos 245). La lista oficial está en gob.pe.
- Argentina: ciudad de unas 38 instituciones; 3 instituciones que no figuran en el listado de la SPU de 2024
  (Instituto Universitario del Iberá, Universidad de Innovación y Tecnología, Universidad Laica Presidente Domingo Faustino Sarmiento) se dejan sin cambios.
- Chile: revisado, cobertura completa (121 instituciones, todas con carreras). Sin cambios.
