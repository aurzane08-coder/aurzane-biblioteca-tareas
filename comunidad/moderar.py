"""Revisión con IA de las opiniones de universidades (07/12/2026). Segunda capa, después de la moderación automática de la base
de datos (comunidad/opiniones.sql): lee las opiniones que la IA aún no ha revisado y oculta (las manda a revisión de la
administración) las que tengan insultos, acoso, odio, contenido sexual, datos personales, publicidad o acusaciones de delitos
contra personas concretas. Una opinión negativa pero respetuosa se publica: criticar a una universidad está permitido.
Si la IA no responde, no se toca nada y se reintenta en la siguiente pasada. Uso: python3 comunidad/moderar.py"""
import json, os, sys, urllib.error, urllib.request
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RAIZ, 'ai'))
from ia_respaldo import generar

U = 'https://chtfpqwrrarfdjcivlad.supabase.co'
K = os.environ['SUPABASE_SERVICE_KEY']


def rpc(nombre, datos):
    r = urllib.request.Request(f'{U}/rest/v1/rpc/{nombre}', data=json.dumps(datos).encode(), method='POST',
                               headers={'apikey': K, 'Authorization': f'Bearer {K}', 'Content-Type': 'application/json'})
    b = urllib.request.urlopen(r, timeout=60).read()
    return json.loads(b) if b else None


PROMPT = '''Eres moderador de opiniones de estudiantes sobre universidades en una app usada también por menores de edad.
Decide si esta opinión se puede publicar. NO se publica si contiene: insultos o burlas a personas; acoso; odio o discriminación
(origen, género, orientación, religión, discapacidad...); contenido sexual; violencia o autolesión; datos personales o formas de
contacto (nombres completos de alumnos, teléfonos, redes, correos); publicidad o spam; acusaciones de delitos contra una persona
concreta con nombre. SÍ se publica una crítica negativa pero respetuosa a la universidad, sus profesores en general o sus servicios.
Responde solo JSON: {"ok": true} o {"ok": false, "motivo": "en pocas palabras"}.

Opinión: """%s"""'''


def main():
    try: pendientes = rpc('sistema_opiniones_sin_ia', {'p_limite': 60}) or []
    except urllib.error.HTTPError as e:
        if e.code == 404: print('Las opiniones aún no están creadas en la base de datos (falta comunidad/opiniones.sql).'); return
        raise
    print('Opiniones por revisar:', len(pendientes), flush=True)
    ocultas = 0
    for o in pendientes:
        try:
            bruto = generar(PROMPT % o['texto'].replace('"""', '"'), json_mode=True, temp=0, maxt=200)
            if not bruto: print('  la IA no respondió (cuota o caída); se reintenta en la próxima pasada', flush=True); break
            r = json.loads(bruto)
        except Exception as e:
            print('  la IA no respondió; se reintenta en la próxima pasada:', str(e)[:80], flush=True); break
        if 'ok' not in r: print('  respuesta sin decisión; se reintenta luego', flush=True); continue
        rpc('sistema_marcar_ia', {'p_id': o['id'], 'p_ok': bool(r['ok']), 'p_motivo': (r.get('motivo') or '')[:150] or None})
        if not r['ok']: ocultas += 1
    print(f'Revisadas: {len(pendientes)}. Enviadas a revisión de la administración: {ocultas}.')


if __name__ == '__main__':
    main()
