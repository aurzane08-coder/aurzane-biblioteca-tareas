import asyncio, sys
from playwright.async_api import async_playwright
sys.path.insert(0,'/tmp/qa/canal'); from qa import rutas
Q='/tmp/qa/canal'
CLARO="""(()=>{const h=document.documentElement;h.classList.add('az-claro');h.removeAttribute('data-tema');
const v={'--bg':'#F2F1ED','--gold':'#183D32','--gold-light':'#183D32','--ink':'#252724','--ink-2':'#45473F','--ink-3':'#5E605A','--line':'rgba(82,84,80,.16)','--line-2':'rgba(202,205,204,.16)','--navy':'#F6F5F0','--navy-2':'#FFFFFF','--navy-3':'#EFEDE6','--navy-4':'#E4E1D8'};
const st=document.createElement('style'); st.textContent='html,body,.cw,.main,.app,.shell{'+Object.entries(v).map(([k,x])=>k+':'+x+' !important').join(';')+'} body{background:#F6F5F0!important;color:#252724!important}'; document.head.appendChild(st);})()"""
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch()
        for w,hh,suf in [(1280,900,'pc'),(390,844,'movil')]:
            ctx=await b.new_context(viewport={'width':w,'height':hh}); pg=await ctx.new_page(); err=[]; await rutas(pg,err)
            await pg.goto('http://127.0.0.1:8765/colegio.html?qa=dece'); await pg.wait_for_selector('#canalCol .cn-card')
            await pg.evaluate(CLARO); await pg.evaluate("document.getElementById('cajaCanal').scrollIntoView()")
            await pg.screenshot(path=f'{Q}/c-{suf}-dece.png')
            await pg.click('#canalCol [data-nueva=charla]'); await pg.wait_for_timeout(400); await pg.click('#cnEd [type=submit]'); await pg.wait_for_timeout(300)
            await (await pg.query_selector('#cnEd')).screenshot(path=f'{Q}/c-{suf}-editor.png')
            await pg.click('#canalCol [data-tab=preg]'); await pg.wait_for_timeout(300)
            await (await pg.query_selector('#cajaCanal')).screenshot(path=f'{Q}/c-{suf}-preg.png')
            await ctx.close()
            ctx=await b.new_context(viewport={'width':w,'height':hh}); pg=await ctx.new_page(); await rutas(pg,err)
            await pg.goto('http://127.0.0.1:8765/portal.html?qa=ana'); await pg.wait_for_timeout(2500); await pg.evaluate(CLARO)
            await pg.screenshot(path=f'{Q}/c-{suf}-inicio.png')
            await pg.evaluate("goToPage('colegio')"); await pg.wait_for_timeout(1200)
            await pg.screenshot(path=f'{Q}/c-{suf}-canal.png')
            c=pg.locator('#ovCanal .cn-card').nth(1); await c.locator('[data-acc=util]').click(); await pg.wait_for_timeout(400)
            c=pg.locator('#ovCanal .cn-card').nth(1); await c.locator('[data-acc=preguntar]').click(); await c.locator('textarea').fill('mi insta es @ana_99'); await c.locator('[type=submit]').click(); await pg.wait_for_timeout(500)
            await c.screenshot(path=f'{Q}/c-{suf}-card.png')
            print(suf, err); await ctx.close()
        await b.close()
asyncio.run(main())
