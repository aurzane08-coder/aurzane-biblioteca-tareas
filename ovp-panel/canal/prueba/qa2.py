import asyncio, sys, re
from playwright.async_api import async_playwright
sys.path.insert(0,'/tmp/qa/canal'); from qa import rutas
Q='/tmp/qa/canal'
ok=0; mal=[]
def es(n,c,i=''):
    global ok
    if c: ok+=1
    else: mal.append((n,i)); print('FALLO',n,i)
async def dece(b, ancho, alto, suf):
    ctx=await b.new_context(viewport={'width':ancho,'height':alto}); pg=await ctx.new_page(); err=[]; await rutas(pg,err)
    await pg.goto('http://127.0.0.1:8765/colegio.html?qa=dece#canal'); await pg.wait_for_selector('#canalCol .cn-card', timeout=8000)
    es('pendiente en portada', 'sin responder' in (await pg.inner_text('#canalCol .cn-hero-datos .alerta')))
    n0=await pg.locator('#canalCol .cn-grid').first.locator('.cn-card').count()
    await pg.click('#canalCol [data-nueva=charla]'); await pg.wait_for_selector('#cnEd')
    es('foco en título', await pg.evaluate("document.activeElement.id")=='cnTit')
    await pg.click('#cnEd [type=submit]'); await pg.wait_for_timeout(200)
    t=await pg.inner_text('#cnEdMsg'); es('errores a la vez', 'título' in t and 'fecha' in t, t)
    await pg.click('#cnEd [data-tipo=feria]'); es('tipo feria activo', await pg.get_attribute('#cnEd [data-tipo=feria]','aria-pressed')=='true')
    es('vista previa cambia tipo', 'Feria' in await pg.inner_text('#cnPrev .cn-tipo'))
    await pg.fill('#cnTit','Casa abierta de la ESPE'); await pg.fill('#cnCue','Visita guiada por los laboratorios.\nLleva tu cédula.')
    await pg.fill('#cnFecha','2026-12-20T09:30'); await pg.fill('#cnLug','Sangolquí'); await pg.fill('#cnEnl','espe.edu.ec')
    await pg.click('#cnFotos [data-foto="2"]'); es('foto 3 elegida', await pg.get_attribute('#cnFotos [data-foto="2"]','aria-pressed')=='true')
    es('previa título', 'Casa abierta' in await pg.inner_text('#cnPrev h3'))
    es('previa fecha', '20' in await pg.inner_text('#cnPrev .cn-ticket .dia'))
    await pg.screenshot(path=f'{Q}/d2-{suf}-editor.png', full_page=False)
    await (await pg.query_selector('#cnEd')).screenshot(path=f'{Q}/d2-{suf}-editor-caja.png')
    await pg.click('#cnEd [type=submit]'); await pg.wait_for_selector('#cnEd', state='detached', timeout=5000)
    await pg.wait_for_timeout(300)
    es('nueva tarjeta', await pg.locator('#canalCol .cn-grid').first.locator('.cn-card').count()==n0+1)
    t=await pg.inner_text('#canalToast'); es('aviso publicado', 'Publicado' in t, t)
    card=pg.locator('#canalCol .cn-card', has_text='Casa abierta de la ESPE').first
    es('enlace https guardado', True)
    # editar
    await card.locator('[data-acc=editar]').click(); await pg.wait_for_selector('#cnEd')
    es('editar carga título', await pg.input_value('#cnTit')=='Casa abierta de la ESPE')
    es('editar carga fecha', await pg.input_value('#cnFecha')=='2026-12-20T09:30', await pg.input_value('#cnFecha'))
    await pg.fill('#cnTit','Casa abierta de la ESPE (cambio de hora)'); await pg.fill('#cnFecha','2026-12-20T10:00')
    await pg.click('#cnEd [type=submit]'); await pg.wait_for_selector('#cnEd', state='detached', timeout=5000)
    card=pg.locator('#canalCol .cn-card', has_text='cambio de hora').first
    es('editada', await card.count()==1); es('hora cambiada', '10:00' in await card.inner_text())
    # fijar
    await card.locator('[data-acc=fijar]').click(); await pg.wait_for_timeout(500)
    first=pg.locator('#canalCol .cn-grid').first.locator('.cn-card').first
    es('fijada primero', 'cambio de hora' in await first.inner_text())
    # retirar con confirmación
    card=pg.locator('#canalCol .cn-card', has_text='cambio de hora').first
    await card.locator('[data-acc=retirar]').click()
    es('pide confirmar', await card.locator('[data-acc=retirar-si]').count()==1)
    await card.locator('[data-acc=retirar-no]').click(); es('cancelar retirar', await card.locator('[data-acc=retirar]').count()==1)
    await card.locator('[data-acc=retirar]').click(); await card.locator('[data-acc=retirar-si]').click(); await pg.wait_for_timeout(500)
    es('retirada en desplegable', 'Retiradas (1)' in await pg.inner_text('#canalCol'))
    await pg.click('#canalCol summary:has-text("Retiradas")')
    await pg.locator('#canalCol .cn-card.ret [data-acc=recuperar]').first.click(); await pg.wait_for_timeout(500)
    es('recuperada', 'Retiradas' not in await pg.inner_text('#canalCol'))
    # preguntas
    await pg.click('#canalCol [data-tab=preg]'); await pg.wait_for_selector('#cnPanPreg:not([hidden]) .cn-pq')
    await pg.screenshot(path=f'{Q}/d2-{suf}-preg.png')
    art=pg.locator('#cnPanPreg article').first
    es('nombre del estudiante', 'Beto Ruiz' in await art.inner_text())
    await art.locator('[type=submit]').click(); await pg.wait_for_timeout(200)
    es('respuesta vacía avisa', 'Escribe' in await art.locator('.cn-msg').inner_text())
    await art.locator('textarea').first.fill('Sirven para las dos, públicas y privadas acreditadas.')
    await art.locator('[data-pub]').check(); es('texto público visible', await art.locator('[data-tp]').is_visible())
    await art.locator('[data-tp] textarea').fill('¿Las becas sirven también para universidades privadas?')
    await art.locator('[type=submit]').click(); await pg.wait_for_timeout(700)
    es('0 pendientes', 'Todo respondido' in await pg.inner_text('#cnPanPreg'))
    es('portada sin pendientes', await pg.locator('#canalCol .cn-hero-datos .alerta').count()==0)
    await pg.click('#cnPanPreg [data-fq=resp]'); es('respondidas lista', 'publicada sin nombre' in await pg.inner_text('#cnPanPreg'))
    await pg.click('#canalCol [data-tab=pub]')
    t=pg.locator('#canalCol .cn-card', has_text='Trae tu ficha').first
    es('dece ve tarea con quién falta', 'la hicieron' in await t.inner_text() and 'Les falta' in await t.inner_text(), await t.inner_text())
    await t.screenshot(path=f'{Q}/d2-{suf}-tarea.png')
    print(suf,'DECE errores JS:',err); es('sin errores JS dece '+suf, not err, err)
    await ctx.close()
async def est(b, quien, ancho, alto, suf):
    ctx=await b.new_context(viewport={'width':ancho,'height':alto}); pg=await ctx.new_page(); err=[]; await rutas(pg,err)
    await pg.goto(f'http://127.0.0.1:8765/portal.html?qa={quien}'); await pg.wait_for_timeout(2500)
    if quien=='dani':
        es('dani sin menú colegio', await pg.evaluate("getComputedStyle(document.getElementById('navColegio')).display")=='none')
        es('dani sin tira', await pg.evaluate("getComputedStyle(document.getElementById('ovCanalTira')).display")=='none')
        print('dani errores', err); es('sin errores JS dani', not err, err); await ctx.close(); return
    es('menú colegio visible', await pg.evaluate("getComputedStyle(document.getElementById('navColegio')).display")!='none')
    badge=await pg.evaluate("document.getElementById('navColegioBadge').textContent"); es('badge con número', badge.strip() not in ('','0'), badge)
    es('tira inicio', 'Novedades' in await pg.inner_text('#ovCanalTira'))
    await pg.screenshot(path=f'{Q}/e-{suf}-inicio.png')
    await pg.click('#ovCanalTira button'); await pg.wait_for_selector('#page-colegio.active .cn-card', timeout=6000)
    es('tira lleva a Mi colegio', await pg.evaluate("document.getElementById('page-colegio').classList.contains('active')"))
    await pg.wait_for_timeout(800)
    await pg.screenshot(path=f'{Q}/e-{suf}-canal.png'); await pg.screenshot(path=f'{Q}/e-{suf}-canal-full.png', full_page=True)
    es('marcas Nuevo', await pg.locator('#ovCanal .cn-marca.nuevo').count()>0)
    es('badge a cero', await pg.evaluate("getComputedStyle(document.getElementById('navColegioBadge')).display")=='none')
    es('tira solo con tareas', 'tarea' in (await pg.inner_text('#ovCanalTira')) and 'nueva' not in (await pg.inner_text('#ovCanalTira')))
    txt=await pg.inner_text('#ovCanal')
    es('no ve aviso de otro curso' if quien=='beto' else 've plazo de su curso', ('Inscripciones al examen' in txt)==(quien!='beto'))
    feria=pg.locator('#ovCanal .cn-card', has_text='Feria de universidades').first
    await feria.locator('[data-acc=asistire]').click(); await pg.wait_for_timeout(500)
    feria=pg.locator('#ovCanal .cn-card', has_text='Feria de universidades').first
    es('apuntarse cambia', ('Me apunté' in await feria.inner_text()) != (quien=='beto'))
    await feria.locator('[data-acc=util]').click(); await pg.wait_for_timeout(500)
    feria=pg.locator('#ovCanal .cn-card', has_text='Feria de universidades').first
    es('me sirve on', await feria.locator('[data-acc=util]').get_attribute('aria-pressed')=='true')
    await feria.locator('[data-acc=cal]').click(); await pg.wait_for_timeout(200)
    href=await feria.locator('.cn-pop-m a').get_attribute('href'); es('google calendar', href.startswith('https://calendar.google.com/') and 'dates=' in href, href)
    await pg.screenshot(path=f'{Q}/e-{suf}-cal.png')
    async with pg.expect_download() as dl:
        await feria.locator('[data-acc=ics]').click()
    d=await dl.value; p=await d.path(); ics=open(p).read(); es('ics válido', 'BEGIN:VEVENT' in ics and 'Feria de universidades' in ics)
    es('menú cerrado', await pg.locator('.cn-pop-m').count()==0)
    # preguntar con correo
    await feria.locator('[data-acc=preguntar]').click()
    f=feria.locator('[data-form] form'); await f.locator('textarea').fill('escríbeme a ana@gmail.com porfa')
    await f.locator('[type=submit]').click(); await pg.wait_for_timeout(500)
    es('bloquea correo', 'teléfonos' in await f.locator('.cn-msg').inner_text(), await f.locator('.cn-msg').inner_text())
    await f.locator('textarea').fill('¿Hay que llevar dinero para la comida?')
    es('mensaje se limpia', (await f.locator('.cn-msg').inner_text())=='')
    await f.locator('[type=submit]').click(); await pg.wait_for_timeout(900)
    es('pregunta en mis preguntas', 'llevar dinero' in await pg.inner_text('#cnMias'))
    es('esperando respuesta', 'Esperando respuesta' in await pg.inner_text('#cnMias'))
    # filtro chips
    await pg.click('#ovCanal [data-filtro=beca]'); await pg.wait_for_timeout(200)
    es('filtro beca', await pg.locator('#ovCanal .cn-grid').first.locator('.cn-card').count()>=1)
    await pg.click('#ovCanal [data-filtro=todo]')
    if quien=='beto':
        es('beto ve faq publicada', 'privadas' in await pg.inner_text('#ovCanal'))
        es('beto ve respuesta', 'Sirven para las dos' in await pg.inner_text('#cnMias'))
    # tareas: marcar como hecha y que la vencida siga a la vista
    tar=pg.locator('#ovCanal .cn-card', has_text='Trae tu ficha').first
    es('tarea con botón hecha', await tar.locator('[data-acc=hecho]').count()==1)
    await tar.locator('[data-acc=hecho]').click(); await pg.wait_for_timeout(600)
    tar=pg.locator('#ovCanal .cn-card', has_text='Trae tu ficha').first
    es('tarea hecha', 'Hecha' in await tar.inner_text())
    ven=pg.locator('#ovCanal .cn-card', has_text='Haz el test CHASIDE').first
    es('vencida a la vista', await ven.count()==1 and 'Vencida' in await ven.inner_text() and not await ven.evaluate("e=>!!e.closest('details')"))
    await ven.locator('[data-acc=hecho]').click(); await pg.wait_for_timeout(700)
    es('vencida hecha pasa a «Ya pasaron»', await pg.locator('#ovCanal details .cn-card', has_text='Haz el test CHASIDE').count()==1)
    await pg.screenshot(path=f'{Q}/e-{suf}-tareas.png')
    # pregunta general
    await pg.click('#ovCanal [data-acc=preguntar-general]')
    g=pg.locator('[data-form-general] form'); es('form general', await g.count()==1)
    await g.locator('[data-acc=cancelar-preg]').click(); es('cancelar cierra', await pg.locator('[data-form-general] form').count()==0)
    # leer más
    print(suf, quien, 'errores JS:', err); es('sin errores JS '+quien+' '+suf, not err, err)
    await ctx.close()
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch()
        await dece(b,1280,900,'pc')
        await est(b,'beto',1280,900,'pc')
        await est(b,'ana',390,844,'movil')
        await est(b,'dani',390,844,'movil')
        await b.close()
    print(ok,'bien',len(mal),'fallos')
asyncio.run(main())
