// node outils/extra.js : menu téléphone, captures en grand, tablette, et tous les liens internes de apercu/
const { chromium } = require('playwright');
const path = require('path');
(async () => {
  const b = await chromium.launch();
  const errs = [];
  const open = async (file, w, h) => { const ctx = await b.newContext({viewport:{width:w,height:h}}); const p = await ctx.newPage(); p.on('pageerror',e=>errs.push(file+' '+e.message)); await p.goto('file://'+path.resolve(file),{waitUntil:'load'}); await p.waitForTimeout(900); return p; };
  let p = await open('apercu/studio.html', 390, 780);
  await p.click('.burger'); await p.waitForTimeout(300); await p.screenshot({path:'work/x-menu.png'});
  p = await open('apercu/smash-arena.html', 1280, 800);
  await p.evaluate(()=>document.querySelector('.shots').scrollIntoView({block:'center'})); await p.waitForTimeout(500);
  await p.click('.shots li:nth-child(2) button'); await p.waitForTimeout(700); await p.screenshot({path:'work/x-lightbox.png'});
  p = await open('apercu/en/index.html', 860, 900); await p.screenshot({path:'work/x-tablet.png'});
  p = await open('apercu/presse.html', 390, 780);
  await p.evaluate(()=>document.querySelector('#images').scrollIntoView()); await p.waitForTimeout(600); await p.screenshot({path:'work/x-presse-tel.png'});
  // tous les liens internes pointent vers un fichier qui existe ?
  const fs = require('fs'); const bad = [];
  const walk = d => fs.readdirSync(d,{withFileTypes:true}).flatMap(e => e.isDirectory() && e.name!=='media' ? walk(d+'/'+e.name) : e.name.endsWith('.html') ? [d+'/'+e.name] : []);
  for (const f of walk('apercu')) {
    const html = fs.readFileSync(f,'utf8');
    for (const m of html.matchAll(/(?:href|src|data-src|data-full|data-lg|data-sm|poster|srcset|data-poster)="([^"#]+)(#[^"]*)?"/g)) {
      const u = m[1]; if (/^(https?:|mailto:|data:)/.test(u)) continue;
      const t = path.resolve(path.dirname(f), u);
      if (!fs.existsSync(t)) bad.push(f+' -> '+u);
    }
  }
  console.log(JSON.stringify({errs, bad:[...new Set(bad)]},null,1));
  await b.close();
})();
