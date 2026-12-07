"""Comprueba que cada buscador oficial de carreras (univ/data/buscadores.json) responde. Guarda
univ/data/buscadores_estado.json {url: código}; el portal solo enseña los que responden (07/12/2026)."""
import json, os, urllib.request, concurrent.futures as cf
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data')
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36'
urls = [u for v in json.load(open(os.path.join(D, 'buscadores.json'), encoding='utf-8'))['paises'].values() for _, u in v]


def ver(u):
    for m in ('HEAD', 'GET'):
        try:
            r = urllib.request.urlopen(urllib.request.Request(u, method=m, headers={'User-Agent': UA, 'Accept-Language': 'es,en'}), timeout=30); return u, r.status
        except urllib.error.HTTPError as e:
            if m == 'GET': return u, e.code
        except Exception as e:
            if m == 'GET': return u, 0
    return u, 0


with cf.ThreadPoolExecutor(8) as ex: est = dict(ex.map(ver, urls))
for u, c in sorted(est.items(), key=lambda x: x[1]): print(c, u)
json.dump(est, open(os.path.join(D, 'buscadores_estado.json'), 'w'), indent=0)
