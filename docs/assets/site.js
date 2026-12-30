/* Baguette Forge : le site. Un seul petit script pour toutes les pages. */
(function(){
  var root = document.querySelector('[data-lang]');
  var en = !!root && root.getAttribute('data-lang') === 'en';
  var T = en ? {
    pause:'Pause the video', play:'Play the video', replay:'Resume the video',
    page:'This page comes at the next step.', lang:'The French version comes at the next step.',
    copied:'Address copied.', pick:'Address selected: copy it with Ctrl+C.',
    dl:'Downloads will work on the real site.'
  } : {
    pause:'Mettre la vidéo en pause', play:'Lancer la vidéo', replay:'Relancer la vidéo',
    page:'Cette page arrive à l\'étape suivante.', lang:'La version anglaise arrive à l\'étape suivante.',
    copied:'Adresse copiée.', pick:'Adresse sélectionnée : copie-la avec Ctrl+C.',
    dl:'Les téléchargements marcheront sur le vrai site.'
  };
  function $(s, c){ return (c || document).querySelector(s); }
  function $$(s, c){ return [].slice.call((c || document).querySelectorAll(s)); }
  var calm = !!window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches;
  var saver = !!(navigator.connection && navigator.connection.saveData);
  var hasIO = 'IntersectionObserver' in window;

  /* --- le petit message en bas --- */
  var toast = $('#toast'), tt;
  function say(m){ if (!toast) return; toast.textContent = m; toast.hidden = false; clearTimeout(tt); tt = setTimeout(function(){ toast.hidden = true; }, 2600); }
  $$('[data-soon]').forEach(function(el){
    el.addEventListener('click', function(ev){ ev.preventDefault(); say(T[el.getAttribute('data-soon')] || T.page); });
  });

  /* --- le menu sur téléphone --- */
  var bar = $('.bar'), burger = $('.burger');
  if (bar) {
    var onScroll = function(){ bar.classList.toggle('scrolled', window.scrollY > 40); };
    window.addEventListener('scroll', onScroll, {passive:true}); onScroll();
  }
  if (bar && burger) {
    var setMenu = function(open){ bar.classList.toggle('open', open); burger.setAttribute('aria-expanded', open ? 'true' : 'false'); };
    burger.addEventListener('click', function(){ setMenu(!bar.classList.contains('open')); });
    $$('.nav a', bar).forEach(function(a){ a.addEventListener('click', function(){ setMenu(false); }); });
    document.addEventListener('keydown', function(ev){ if (ev.key === 'Escape') setMenu(false); });
  }

  /* --- la vidéo du haut : l'image d'abord, la vidéo prend le relais --- */
  var hero = $('.hero'), hv = $('#hero-video'), pauseBtn = $('#hero-pause'), pauseLabel = $('#hero-pause-label');
  if (hero && hv && pauseBtn) {
    var startHero = function(){
      if (hv.getAttribute('src')) return;
      hv.src = window.innerWidth < 760 ? hv.getAttribute('data-sm') : hv.getAttribute('data-lg');
      hv.addEventListener('playing', function(){ hero.classList.add('playing'); hero.classList.remove('paused'); });
      var p = hv.play(); if (p && p.catch) p.catch(function(){ hero.classList.add('paused'); });
    };
    pauseBtn.hidden = false;
    if (calm || saver) { hero.classList.add('paused'); pauseLabel.textContent = T.play; }
    else if (document.readyState === 'complete') startHero();
    else window.addEventListener('load', startHero);
    pauseBtn.addEventListener('click', function(){
      if (!hv.getAttribute('src')) { startHero(); pauseLabel.textContent = T.pause; return; }
      if (hv.paused) { hv.play(); hero.classList.remove('paused'); pauseLabel.textContent = T.pause; }
      else { hv.pause(); hero.classList.add('paused'); pauseLabel.textContent = T.replay; }
    });
  }

  /* --- les petites boucles : elles tournent seulement quand on les voit --- */
  var loops = $$('video.loop');
  function arm(v){ if (!v.getAttribute('src')) v.src = v.getAttribute('data-src'); }
  if (calm || saver) {
    loops.forEach(function(v){ v.controls = true; arm(v); });
  } else if (hasIO) {
    var io = new IntersectionObserver(function(es){
      es.forEach(function(e){
        var v = e.target;
        if (e.isIntersecting) { arm(v); var p = v.play(); if (p && p.catch) p.catch(function(){}); }
        else if (!v.paused) v.pause();
      });
    }, {rootMargin:'120px 0px', threshold:0.15});
    loops.forEach(function(v){ io.observe(v); });
  } else {
    loops.forEach(function(v){ arm(v); v.play(); });
  }

  /* --- les cartes d'épreuves : le jeu bouge sous la souris, ou au milieu de l'écran sur téléphone --- */
  var cards = $$('.ep-v[data-clip]');
  if (cards.length && !calm && !saver) {
    var showClip = function(b){
      var v = $('video', b);
      if (!v) {
        v = document.createElement('video');
        v.muted = true; v.loop = true; v.playsInline = true; v.setAttribute('playsinline', ''); v.setAttribute('aria-hidden', 'true'); v.tabIndex = -1;
        v.addEventListener('playing', function(){ if (b.want) b.classList.add('on'); });
        v.src = b.getAttribute('data-clip'); b.appendChild(v);
      }
      b.want = true;
      var p = v.play(); if (p && p.catch) p.catch(function(){});
      if (v.readyState > 2) b.classList.add('on');
    };
    var hideClip = function(b){
      var v = $('video', b); b.want = false; b.classList.remove('on');
      if (v) { v.pause(); setTimeout(function(){ if (!b.want) { try { v.currentTime = 0; } catch (e) {} } }, 200); }
    };
    if (window.matchMedia && matchMedia('(hover:hover) and (pointer:fine)').matches) {
      cards.forEach(function(b){
        var card = b.parentNode;
        card.addEventListener('mouseenter', function(){ showClip(b); });
        card.addEventListener('mouseleave', function(){ hideClip(b); });
      });
    } else if (hasIO) {
      var eo = new IntersectionObserver(function(es){
        es.forEach(function(e){ if (e.isIntersecting) showClip(e.target); else if (e.target.want) hideClip(e.target); });
      }, {rootMargin:'-36% 0px -36% 0px', threshold:0});
      cards.forEach(function(b){ eo.observe(b); });
    }
  }

  /* --- la bande-annonce : rien ne se charge avant le clic, et elle part avec le son --- */
  var tbox = $('#trailer'), tplay = $('#trailer-play');
  function playTrailer(){
    if (!tbox || $('video', tbox)) { var old = tbox && $('video', tbox); if (old) old.play(); return; }
    var v = document.createElement('video');
    var small = tbox.getAttribute('data-sm');
    v.controls = true; v.playsInline = true; v.volume = 0.7;
    v.poster = tbox.getAttribute('data-poster');
    v.src = small && (saver || Math.min(window.innerWidth, window.innerHeight) < 600) ? small : tbox.getAttribute('data-src');
    tbox.textContent = ''; tbox.appendChild(v);
    /* si le navigateur refuse le son au départ, on lance sans le son : le bouton du lecteur le remet */
    var p = v.play(); if (p && p.catch) p.catch(function(){ v.muted = true; var q = v.play(); if (q && q.catch) q.catch(function(){}); });
  }
  if (tplay) tplay.addEventListener('click', playTrailer);
  $$('[data-trailer]').forEach(function(a){
    a.addEventListener('click', function(ev){
      if (!tbox) return;
      ev.preventDefault();
      tbox.scrollIntoView({behavior: calm ? 'auto' : 'smooth', block:'center'});
      setTimeout(playTrailer, calm ? 0 : 500);
    });
  });

  /* --- le bouton collé en bas : il arrive quand les gros boutons sortent de l'écran --- */
  var stick = $('#stick');
  if (stick) {
    var ctas = $$('[data-cta]');
    if (hasIO && ctas.length) {
      var seen = [];
      var so = new IntersectionObserver(function(es){
        es.forEach(function(e){ seen[ctas.indexOf(e.target)] = e.isIntersecting; });
        stick.classList.toggle('on', !seen.some(function(x){ return x; }));
      }, {threshold:0.2});
      ctas.forEach(function(c, i){ seen[i] = i === 0; so.observe(c); });
    } else stick.classList.add('on');
  }

  /* --- les liens vers une bande de la même page : on glisse --- */
  $$('a[href^="#"]:not([data-soon]):not([data-trailer])').forEach(function(a){
    a.addEventListener('click', function(ev){
      var id = a.getAttribute('href').slice(1), t = id && document.getElementById(id);
      if (!t) return;
      ev.preventDefault(); t.scrollIntoView({behavior: calm ? 'auto' : 'smooth', block:'start'});
    });
  });

  /* --- copier une adresse --- */
  $$('[data-copy]').forEach(function(btn){
    btn.addEventListener('click', function(){
      var el = document.getElementById(btn.getAttribute('data-copy')); if (!el) return;
      var txt = el.textContent;
      function pick(){ var r = document.createRange(); r.selectNodeContents(el); var s = getSelection(); s.removeAllRanges(); s.addRange(r); say(T.pick); }
      if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(txt).then(function(){ say(T.copied); }, pick);
      else pick();
    });
  });

  /* --- les onglets (page presse) --- */
  $$('[data-tabs]').forEach(function(box){
    var tabs = $$('[role="tab"]', box);
    tabs.forEach(function(tab){
      tab.addEventListener('click', function(){
        tabs.forEach(function(t){
          var on = t === tab; t.setAttribute('aria-selected', on ? 'true' : 'false');
          var p = document.getElementById(t.getAttribute('aria-controls')); if (p) p.hidden = !on;
        });
      });
    });
  });

  /* --- les captures en grand --- */
  var box = $('#lightbox');
  if (box) {
    var big = $('img', box);
    $$('.shots button').forEach(function(b){
      b.addEventListener('click', function(){
        var src = b.getAttribute('data-full'), th = $('img', b);
        if (!box.showModal) { window.open(src, '_blank'); return; }
        big.src = src; big.alt = th ? th.alt : '';
        box.showModal();
      });
    });
    box.addEventListener('click', function(ev){ if (ev.target === box) box.close(); });
  }

  /* --- les étincelles de la forge --- */
  $$('[data-sparks]').forEach(function(forge){
    var cv = $('canvas', forge), wide = forge.getAttribute('data-sparks') === 'all';
    if (!cv || calm || !hasIO || !cv.getContext) return;
    var ctx = cv.getContext('2d'), W = 0, H = 0, dpr = Math.min(window.devicePixelRatio || 1, 2), ps = [], on = false, raf = 0, last = 0;
    function size(){ var r = forge.getBoundingClientRect(); W = r.width; H = r.height; cv.width = Math.round(W * dpr); cv.height = Math.round(H * dpr); }
    function spawn(){ return {x: W * (wide ? 0.1 + Math.random() * 0.8 : 0.02 + Math.random() * 0.5), y: H + 6, vx: (Math.random() - 0.3) * 18, vy: -(26 + Math.random() * 62), r: 0.9 + Math.random() * 2.1, life: 0, max: 2.6 + Math.random() * 3.6, w: Math.random() * 6.28}; }
    function tick(t){
      if (!on) return;
      var dt = Math.min((t - last) / 1000, 0.05); last = t;
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0); ctx.clearRect(0, 0, W, H);
      if (ps.length < 48 && Math.random() < 0.5) ps.push(spawn());
      ctx.globalCompositeOperation = 'lighter';
      for (var i = ps.length - 1; i >= 0; i--) {
        var p = ps[i]; p.life += dt;
        if (p.life > p.max || p.y < -10) { ps.splice(i, 1); continue; }
        p.w += dt * 3; p.x += (p.vx + Math.sin(p.w) * 14) * dt; p.y += p.vy * dt;
        var a = Math.sin(Math.PI * p.life / p.max);
        ctx.fillStyle = 'rgba(255,' + (120 + Math.round(90 * a)) + ',40,' + (a * 0.9).toFixed(3) + ')';
        ctx.beginPath(); ctx.arc(p.x, p.y, p.r, 0, 6.283); ctx.fill();
      }
      raf = requestAnimationFrame(tick);
    }
    new IntersectionObserver(function(es){
      on = es[0].isIntersecting;
      cancelAnimationFrame(raf);
      if (on) { size(); last = performance.now(); raf = requestAnimationFrame(tick); }
    }).observe(forge);
    window.addEventListener('resize', function(){ if (on) size(); });
  });
})();
