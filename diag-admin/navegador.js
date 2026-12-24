// Diagnóstico del admin con un navegador real (24/12/2026): abre admin.html sin sesión, apunta los errores de red
// y consola, y desde la propia página pide los PHP del panel con un token falso para ver quién responde.
const { chromium } = require('playwright');
const tapar = s => String(s).replace(/eyJ[\w.-]+/g, '[jwt]').replace(/sb_(publishable|secret)_[\w-]+/g, '[clave]').replace(/[\w.%+-]+@[\w.-]+/g, '[correo]').replace(/\b\d{1,3}(\.\d{1,3}){3}\b/g, '[ip]').replace(/\s+/g, ' ').slice(0, 220);
(async () => {
  const b = await chromium.launch();
  const ctx = await b.newContext({ locale: 'es-ES', viewport: { width: 1280, height: 900 } });
  const p = await ctx.newPage(); const ev = [];
  p.on('console', m => { if (m.type() === 'error') ev.push('consola: ' + tapar(m.text())); });
  p.on('response', r => { if (r.status() >= 400) ev.push('HTTP ' + r.status() + ' ' + r.request().method() + ' ' + tapar(r.url().split('?')[0])); });
  await p.goto('https://aurzane.com/admin.html', { waitUntil: 'domcontentloaded', timeout: 45000 });
  for (let k = 0; k < 40; k++) { try { if (!/sgcaptcha/.test(p.url() + (await p.content()).slice(0, 3000))) break; } catch (e) {} await p.waitForTimeout(1000); }
  await p.waitForLoadState('networkidle', { timeout: 25000 }).catch(() => {});
  await p.waitForTimeout(3000);
  console.log('admin.html abierto: ' + tapar(p.url()));
  console.log('Errores al abrir sin sesión:'); ev.forEach(x => console.log('  ' + x));
  const pruebas = await p.evaluate(async () => {
    const out = [];
    const ir = async (n, u, o) => { try { const r = await fetch(u, Object.assign({ cache: 'no-store' }, o)); const t = await r.text(); out.push([n, r.status, r.headers.get('content-type') || '', t.slice(0, 200)]); } catch (e) { out.push([n, 'fallo', '', String(e)]); } };
    const H = { Authorization: 'Bearer a.b.c', 'Content-Type': 'application/json' };
    await ir('control.php sin token', '/panel/control.php', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: '{"accion":"estado"}' });
    await ir('control.php token falso', '/panel/control.php', { method: 'POST', headers: H, body: '{"accion":"estado"}' });
    await ir('datos.php token falso', 'https://aurzane.com/panel/datos.php', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: '{"token":"a.b.c"}' });
    await ir('api.php token falso', '/ai/api.php', { headers: { Authorization: 'Bearer a.b.c' } });
    await ir('solicitudes.php token falso', '/colegios/solicitudes.php', { method: 'POST', headers: H, body: '{}' });
    await ir('patrocinio.php admin', '/patrocinio.php?admin=1', { method: 'POST', headers: H, body: '{}' });
    return out;
  });
  console.log('\nPeticiones desde la página (token falso):');
  pruebas.forEach(x => console.log('  ' + x[0] + ': HTTP ' + x[1] + ' [' + x[2] + '] ' + tapar(x[3])));
  await b.close();
})();
