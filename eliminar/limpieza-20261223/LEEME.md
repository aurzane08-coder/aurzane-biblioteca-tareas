# Limpieza del repositorio (23/12/2026)

Nada se ha borrado: lo retirado está aquí, con la misma ruta que tenía. Para recuperarlo, `git mv` de vuelta.

## univ/data/oficial_cl.json
Oferta académica 2026 del SIES (Subsecretaría de Educación Superior de Chile, mifuturo.cl): carreras, aranceles, duración,
acreditación y pertenencia al CRUCh de 120 instituciones chilenas. Las bases del SIES tienen licencia no comercial (CC BY-NC)
o sin licencia clara, y las webs de AURZANE llevan anuncios, así que Adrian decidió no usar nada del SIES.
Lo sustituyen:
- `univ/data/chile_oferta.json`: oferta definitiva de programas del Proceso de Admisión del DEMRE (CC BY), que baja
  `univ/chile_cifras.py` cada mes (univ-nacionales.yml), para las 47 universidades del Sistema de Acceso.
- `univ/data/chile_instituciones.json`: nombre, tipo y código oficial de cada institución, sin datos del SIES.
El importador del SIES (`chile()` en `univ/oficiales/importar.py`) está apagado con una nota para que no vuelva a descargarse.
