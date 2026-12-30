// python3 -m http.server 8765 -d docs   puis   node outils/verif.js [adresse]
// Toutes les pages, ordi et téléphone : erreurs, fichiers manquants, débordement, textes interdits,
// puis ce qui bouge : cartes d'épreuves, bande-annonce avec le son, captures en grand.
const { chromium } = require('playwright');
const BASE = process.argv[2] || 'http://localhost:8765/';
const PAGES = ['', 'smash-arena.html', 'studio.html', 'presse.html', 'contact.html', 'mentions-legales.html', 'vie-privee.html',
  'en/', 'en/smash-arena.html', 'en/studio.html', 'en/press.html', 'en/contact.html', 'en/legal.html', 'en/privacy.html'];
// Mots à ne jamais voir sur le site. Les autres sont dans outils/mots-prives.txt, un mot par ligne, qui reste hors du dépôt.
const PRIVES = (() => { try { return require('fs').readFileSync(__dirname + '/mots-prives.txt', 'utf8').split('\n').map(m => m.trim()).filter(Boolean).map(m => '\\b' + m + '\\b'); } catch { console.error('outils/mots-prives.txt manque : mots privés non vérifiés'); return []; } })();
const INTERDITS = new RegExp(['jouets? en brique', 'brick[- ]built', 'brick toy', '\\btoys?\\b', '\\bjouets?\\b', 'entre amis', '\\bchallenges\\b', ...PRIVES].join('|'), 'i');
(async () => {
  const browser = await chromium.launch({ args: ['--autoplay-policy=user-gesture-required'] });
  const bad = [], links = new Set();
  const visit = async (dev, opt) => {
    const ctx = await browser.newContext(opt);
    for (const p of PAGES) {
      const page = await ctx.newPage(), errs = [];
      page.on('console', m => m.type() === 'error' && errs.push(m.text()));
      page.on('pageerror', e => errs.push('PAGE ' + e.message));
      page.on('response', r => r.status() >= 400 && errs.push(r.status() + ' ' + r.url()));
      page.on('request', r => !r.url().startsWith(BASE) && !/^(data|blob):/.test(r.url()) && errs.push('DEHORS ' + r.url()));
      await page.goto(BASE + p, { waitUntil: 'load' });
      const H = await page.evaluate(() => document.documentElement.scrollHeight);
      for (let y = 0; y < H; y += 700) { await page.evaluate(v => scrollTo(0, v), y); await page.waitForTimeout(60); }
      await page.waitForTimeout(250);
      const i = await page.evaluate(() => ({
        over: document.documentElement.scrollWidth - document.documentElement.clientWidth,
        broken: [...document.images].filter(x => x.getAttribute('src') && x.complete && !x.naturalWidth).map(x => x.src),
        text: document.title + ' ' + document.querySelector('meta[name=description]').content + ' ' + document.body.textContent + ' ' + [...document.querySelectorAll('[alt],[aria-label]')].map(e => (e.alt || '') + ' ' + (e.getAttribute('aria-label') || '')).join(' '),
        refs: [...document.querySelectorAll('[href],[src],[data-src],[data-sm],[data-lg],[data-clip],[data-full],[poster]')].flatMap(e => ['href', 'src', 'data-src', 'data-sm', 'data-lg', 'data-clip', 'data-full', 'poster'].map(a => e.getAttribute(a)).filter(v => v && !/^(#|mailto:|data:)/.test(v)).map(v => new URL(v, location.href).href.split('#')[0])),
      }));
      i.refs.forEach(u => u.startsWith(BASE) && links.add(u));
      const m = i.text.match(INTERDITS);
      if (errs.length || i.over > 0 || i.broken.length || m) bad.push([dev, p, errs.slice(0, 4), i.over, i.broken, m && m[0]]);
      await page.close();
    }
    await ctx.close();
  };
  await Promise.all([visit('ordi', { viewport: { width: 1280, height: 800 } }), visit('tel', { viewport: { width: 390, height: 780 }, hasTouch: true, isMobile: true })]);

  const req = await browser.newContext();
  const miss = [];
  for (const u of links) { const r = await req.request.head(u); if (r.status() >= 400) miss.push(r.status() + ' ' + u); }

  // ce qui bouge
  const out = {};
  const act = async (dev, opt, lang) => {
    const ctx = await browser.newContext(opt), page = await ctx.newPage();
    await page.goto(BASE + (lang === 'en' ? 'en/' : '') + 'smash-arena.html', { waitUntil: 'load' });
    const n = await page.locator('.ep-v').count(); let ok = 0;
    for (let k = 0; k < n; k++) {
      const c = page.locator('.ep-v').nth(k);
      await c.evaluate(e => { const r = e.getBoundingClientRect(); scrollBy(0, r.top + r.height / 2 - innerHeight / 2); });
      if (dev === 'ordi') await c.hover();
      const good = await page.waitForFunction(e => { const v = e.querySelector('video'); return v && e.classList.contains('on') && !v.paused && v.currentTime > 0.05; }, await c.elementHandle(), { timeout: 4000 }).then(() => 1, () => 0);
      ok += good;
    }
    await page.mouse.move(2, 2);
    await page.locator('#trailer').scrollIntoViewIfNeeded();
    await page.waitForTimeout(400);
    await page.locator('#trailer-play').click();
    await page.waitForTimeout(1800);
    const tr = await page.evaluate(() => { const v = document.querySelector('#trailer video'); return { src: v.currentSrc.split('/').pop(), t: +v.currentTime.toFixed(1), son: !v.muted, d: Math.round(v.duration), w: v.videoWidth, err: v.error && v.error.code }; });
    await page.locator('.shots button').nth(5).click();
    await page.waitForTimeout(500);
    const box = await page.evaluate(() => { const d = document.querySelector('#lightbox'); return d.open && d.querySelector('img').naturalWidth; });
    out[dev + '-' + lang] = { cartes: ok + '/' + n, bande_annonce: tr, capture: box };
    await ctx.close();
  };
  await Promise.all([act('ordi', { viewport: { width: 1280, height: 800 } }, 'fr'), act('tel', { viewport: { width: 390, height: 780 }, hasTouch: true, isMobile: true }, 'en')]);
  console.log(JSON.stringify({ pages: PAGES.length * 2, problemes: bad, fichiers: links.size, manquants: miss, ...out }, null, 1));
  await browser.close();
})();
