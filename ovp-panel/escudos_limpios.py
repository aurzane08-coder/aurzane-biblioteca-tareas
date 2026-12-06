"""Escudos y firmas sin fondo blanco (06/12/2026, petición de Adrián: «que se vea solo el diseño del escudo»).
Repasa los membretes: si el escudo o la firma tienen fondo blanco (o casi blanco) pegado a los bordes, lo quita, recorta los
márgenes vacíos y sube la versión nueva al bucket «escudos» (la anterior se queda donde estaba: nunca se borra nada).
También corrige el color del texto de la banda cuando no se lee bien sobre el color elegido (contraste WCAG 4,5:1).
Usa SUPABASE_SERVICE_KEY. Uso: python3 ovp-panel/escudos_limpios.py [--probar archivo.png]"""
import io, json, os, sys, time, urllib.request, urllib.error
from PIL import Image

URL = 'https://chtfpqwrrarfdjcivlad.supabase.co'
KEY = os.environ.get('SUPABASE_SERVICE_KEY', '')
ULTIMO_BORDE = 0
H = {'apikey': KEY, 'Authorization': 'Bearer ' + KEY}


def limpiar(im):
    """Devuelve (imagen RGBA, cambió). Mismo criterio que ovpLimpiarFondo del portal."""
    im = im.convert('RGBA'); w, h = im.size
    if w < 4 or h < 4: return im, False
    px = im.load()
    def tipo(x, y):
        r, g, b, a = px[x, y]
        if a < 16: return 2
        mn, mx = min(r, g, b), max(r, g, b)
        return 1 if mn >= 226 and mx - mn <= 30 else 0
    borde = [(x, 0) for x in range(w)] + [(x, h - 1) for x in range(w)] + [(0, y) for y in range(1, h - 1)] + [(w - 1, y) for y in range(1, h - 1)]
    cambio = False
    global ULTIMO_BORDE
    ULTIMO_BORDE = sum(1 for p in borde if tipo(*p) == 1) / len(borde)
    if ULTIMO_BORDE >= .45:
        vis = bytearray(w * h); pila = []
        for x, y in borde:
            if tipo(x, y) and not vis[y * w + x]: vis[y * w + x] = 1; pila.append((x, y))
        while pila:
            x, y = pila.pop(); r, g, b, a = px[x, y]; px[x, y] = (r, g, b, 0)
            for nx, ny in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
                if 0 <= nx < w and 0 <= ny < h and not vis[ny * w + nx] and tipo(nx, ny): vis[ny * w + nx] = 1; pila.append((nx, ny))
        for y in range(h):
            for x in range(w):
                if vis[y * w + x]: continue
                if not any(0 <= nx < w and 0 <= ny < h and vis[ny * w + nx] for nx, ny in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1))): continue
                r, g, b, a = px[x, y]; mn = min(r, g, b)
                if mn > 170 and max(r, g, b) - mn < 40: px[x, y] = (r, g, b, min(a, round(255 * (255 - mn) / 85)))
        cambio = True
    caja = im.getchannel('A').point(lambda v: 255 if v > 12 else 0).getbbox()
    if caja:
        x0, y0, x1, y1 = max(0, caja[0] - 2), max(0, caja[1] - 2), min(w, caja[2] + 2), min(h, caja[3] + 2)
        if (x0, y0, x1, y1) != (0, 0, w, h): im = im.crop((x0, y0, x1, y1)); cambio = True
    return im, cambio


def lum(hexa):
    try: n = int(hexa.strip().lstrip('#'), 16)
    except Exception: return None
    f = lambda c: c / 12.92 if c <= .03928 else ((c + .055) / 1.055) ** 2.4
    return .2126 * f((n >> 16 & 255) / 255) + .7152 * f((n >> 8 & 255) / 255) + .0722 * f((n & 255) / 255)


def contraste(a, b):
    x, y = lum(a), lum(b)
    return 0 if x is None or y is None else (max(x, y) + .05) / (min(x, y) + .05)


def texto_banda(fondo, guardado):
    if lum(fondo or '') is None: return guardado
    if guardado and contraste(fondo, guardado) >= 4.5: return guardado
    return '#FFFFFF' if contraste(fondo, '#FFFFFF') >= contraste(fondo, '#1A1A1A') else '#1A1A1A'


def pedir(metodo, ruta, datos=None, cab=None):
    req = urllib.request.Request(URL + ruta, data=datos, method=metodo, headers={**H, **(cab or {})})
    with urllib.request.urlopen(req, timeout=40) as r: return r.read()


def main():
    if '--probar' in sys.argv:
        f = sys.argv[sys.argv.index('--probar') + 1]
        im, c = limpiar(Image.open(f)); im.save(f.rsplit('.', 1)[0] + '-limpio.png'); print('cambió:', c, im.size); return
    if not KEY: print('::warning::Falta SUPABASE_SERVICE_KEY'); return
    ms = json.loads(pedir('GET', '/rest/v1/membretes?select=id,nombre_marca,escudo_url,firma_url,color_banda,color_texto_banda'))
    hechos = 0
    for m in ms:
        cambios = {}
        for campo, tipo in (('escudo_url', 'escudo'), ('firma_url', 'firma')):
            u = (m.get(campo) or '').strip()
            if not u.startswith('https://') or '-limpio' in u: continue
            try:
                crudo = urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'Mozilla/5.0 AURZANE'}), timeout=30).read()
                im = Image.open(io.BytesIO(crudo))
                if getattr(im, 'is_animated', False): im.seek(0)
                im.thumbnail((900, 900) if tipo == 'firma' else (600, 600))
                im2, cambio = limpiar(im)
            except Exception as ex:
                print(f'::warning::{m["nombre_marca"]}: no se pudo leer el {tipo} ({ex})'); continue
            print(f'{m["nombre_marca"]}: {tipo} {im.size[0]}×{im.size[1]} {im.mode}, borde claro {ULTIMO_BORDE:.0%}, {"se limpia" if cambio else "ya estaba bien"} ({u[-60:]})')
            if not cambio: continue
            b = io.BytesIO(); im2.save(b, 'PNG', optimize=True)
            ruta = f'col/{m["id"]}/{tipo}-limpio-{int(time.time())}.png'
            try:
                pedir('POST', '/storage/v1/object/escudos/' + ruta, b.getvalue(), {'Content-Type': 'image/png', 'Cache-Control': 'max-age=31536000', 'x-upsert': 'false'})
            except urllib.error.HTTPError as ex:
                print(f'::warning::{m["nombre_marca"]}: no se pudo subir ({ex.code} {ex.read()[:200]})'); continue
            cambios[campo] = f'{URL}/storage/v1/object/public/escudos/{ruta}'
            print(f'{m["nombre_marca"]}: {tipo} sin fondo blanco ({im2.size[0]}×{im2.size[1]})')
        if m.get('color_banda'):
            t = texto_banda(m['color_banda'], m.get('color_texto_banda'))
            if t and t != m.get('color_texto_banda'):
                cambios['color_texto_banda'] = t
                print(f'{m["nombre_marca"]}: texto de la banda {m.get("color_texto_banda")} → {t} sobre {m["color_banda"]}')
        if cambios:
            pedir('PATCH', '/rest/v1/membretes?id=eq.' + m['id'], json.dumps(cambios).encode(), {'Content-Type': 'application/json', 'Prefer': 'return=minimal'})
            hechos += 1
    print(f'::notice title=Escudos::{len(ms)} membretes revisados, {hechos} actualizados')


if __name__ == '__main__':
    main()
