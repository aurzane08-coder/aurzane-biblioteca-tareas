import asyncio, sys, os, itertools
from playwright.async_api import async_playwright
Q='/tmp/qa/canal'; TR='/home/claude/aurzane-biblioteca-tareas/traer/servidor/aurzane.com'
FX='/tmp/qa/fx/node_modules'
fotos=itertools.cycle(['china.jpg','rocket.jpg','flower.jpg','retina.jpg'])
async def rutas(page, errores):
    async def r(route):
        u=route.request.url
        if '127.0.0.1:8765' in u:
            if u.split('?')[0].endswith('/aurzane-id.js'): return await route.fulfill(path=Q+'/fake-id.js', content_type='application/javascript')
            return await route.continue_()
        if 'images.unsplash.com' in u: return await route.fulfill(path=Q+'/'+next(fotos), content_type='image/jpeg')
        if 'manrope' in u: return await route.fulfill(path=FX+'/@fontsource-variable/manrope/files/manrope-latin-wght-normal.woff2', content_type='font/woff2')
        if 'instrument-serif' in u: return await route.fulfill(path=FX+'/@fontsource/instrument-serif/files/instrument-serif-latin-400-'+('italic' if 'italic' in u else 'normal')+'.woff2', content_type='font/woff2')
        if 'aurzane-ds.css' in u: return await route.fulfill(path=TR+'/aurzane-ds.css', content_type='text/css')
        if 'aurzane-paleta.js' in u: return await route.fulfill(path=TR+'/aurzane-paleta.js', content_type='application/javascript')
        if u.endswith('.js') or '.js?' in u: return await route.fulfill(body='', content_type='application/javascript')
        return await route.abort()
    await page.route('**/*', r)
    page.on('pageerror', lambda e: errores.append('JS: '+str(e)))
    page.on('console', lambda m: errores.append('console: '+m.text) if m.type=='error' and 'net::' not in m.text and 'Failed to load resource' not in m.text else None)
async def main():
    modo=sys.argv[1] if len(sys.argv)>1 else 'todo'
    async with async_playwright() as p:
        b=await p.chromium.launch()
        for ancho,alto,suf in [(1280,900,'pc'),(390,844,'movil')]:
            ctx=await b.new_context(viewport={'width':ancho,'height':alto}, device_scale_factor=1)
            pg=await ctx.new_page(); err=[]; await rutas(pg, err)
            # ---- DECE
            await pg.goto('http://127.0.0.1:8765/colegio.html?qa=dece'); await pg.wait_for_timeout(1500)
            await pg.evaluate("document.getElementById('cajaCanal').scrollIntoView()"); await pg.wait_for_timeout(500)
            await pg.screenshot(path=f'{Q}/d-{suf}-1.png', full_page=False)
            el=await pg.query_selector('#cajaCanal'); await el.screenshot(path=f'{Q}/d-{suf}-caja.png')
            print(suf,'DECE errores:',err)
            await ctx.close()
        await b.close()
if __name__=="__main__": asyncio.run(main())
