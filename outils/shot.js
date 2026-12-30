// node outils/shot.js <fichier.html ou adresse> <nom> [sélecteur...] : captures ordi + téléphone (page entière, haut, et chaque sélecteur)
const { chromium } = require('playwright');
const path = require('path');
(async () => {
  const [file, name, ...sels] = process.argv.slice(2);
  const browser = await chromium.launch();
  const out = [];
  for (const [dev,w,h] of [['desk',1280,800],['phone',390,780]]) {
    const ctx = await browser.newContext({viewport:{width:w,height:h},deviceScaleFactor:1});
    const page = await ctx.newPage();
    const errs=[]; page.on('console',m=>{ if(m.type()==='error') errs.push(m.text()); }); page.on('pageerror',e=>errs.push('PAGEERR '+e.message));
    page.on('requestfailed',r=>errs.push('FAIL '+r.url()+' '+(r.failure()&&r.failure().errorText)));
    await page.goto(/^http/.test(file) ? file : 'file://'+path.resolve(file),{waitUntil:'load'});
    await page.waitForTimeout(1500);
    await page.screenshot({path:`work/${name}-${dev}-top.png`});
    // on descend toute la page pour charger les images paresseuses
    const H = await page.evaluate(()=>document.documentElement.scrollHeight);
    for (let y=0; y<H; y+=600) { await page.evaluate(v=>window.scrollTo(0,v), y); await page.waitForTimeout(120); }
    for (const [i,s] of sels.entries()) {
      const el = await page.$(s); if (!el) { errs.push('NO '+s); continue; }
      await el.scrollIntoViewIfNeeded(); await page.evaluate(s=>{const e=document.querySelector(s); const r=e.getBoundingClientRect(); window.scrollBy(0, r.top-70);}, s);
      await page.waitForTimeout(700);
      await page.screenshot({path:`work/${name}-${dev}-s${i}.png`});
    }
    await page.evaluate(()=>window.scrollTo(0,0)); await page.waitForTimeout(300);
    const info = await page.evaluate(()=>({sw:document.documentElement.scrollWidth,cw:document.documentElement.clientWidth,h:document.documentElement.scrollHeight,fonts:[...document.fonts].filter(f=>f.status==='loaded').length,broken:[...document.images].filter(i=>i.complete&&!i.naturalWidth).map(i=>i.src)}));
    await page.addStyleTag({content:'.stick{display:none!important}.rise{animation:none!important}'});
    await page.screenshot({path:`work/${name}-${dev}-full.png`,fullPage:true});
    out.push({dev,info,errs:errs.slice(0,6),nerr:errs.length});
    await ctx.close();
  }
  console.log(JSON.stringify(out));
  await browser.close();
})();
