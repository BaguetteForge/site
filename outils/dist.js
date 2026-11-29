// node outils/dist.js : vérifie le vrai site. Lancer avant : python3 -m http.server 8765 -d docs
const { chromium } = require('playwright');
(async () => {
  const b = await chromium.launch(); const out = [];
  for (const u of ['', 'en/', 'smash-arena.html', 'en/press.html', 'studio.html', 'contact.html', 'en/legal.html', 'vie-privee.html', '404.html']) {
    const ctx = await b.newContext({viewport:{width:1280,height:800}}); const p = await ctx.newPage();
    const errs=[]; const ext=new Set();
    p.on('pageerror',e=>errs.push(e.message)); p.on('requestfailed',r=>errs.push('FAIL '+r.url()));
    p.on('response',r=>{ if(r.status()>=400) errs.push(r.status()+' '+r.url()); });
    p.on('request',r=>{ const h=new URL(r.url()).host; if(h!=='localhost:8765') ext.add(h); });
    await p.goto('http://localhost:8765/'+u,{waitUntil:'load'}); await p.waitForTimeout(700);
    const H = await p.evaluate(()=>document.documentElement.scrollHeight);
    for (let y=0;y<H;y+=700){ await p.evaluate(v=>window.scrollTo(0,v),y); await p.waitForTimeout(60); }
    const info = await p.evaluate(()=>({fonts:[...document.fonts].filter(f=>f.status==='loaded').map(f=>f.family).join(','), sw:document.documentElement.scrollWidth, title:document.title}));
    out.push({u,info,ext:[...ext],errs:errs.slice(0,4)});
    if (u==='') await p.screenshot({path:'work/site-accueil.png'});
    await ctx.close();
  }
  console.log(JSON.stringify(out,null,0).replace(/\},\{/g,'},\n{'));
  await b.close();
})();
