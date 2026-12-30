#!/usr/bin/env python3
"""Baguette Forge : fabrique le site.

  python3 build.py            -> docs/ (le vrai site, servi par GitHub Pages) + apercu/ (les pages de l'aperçu)
                                 + accueil-baguette-forge.html (la page principale de l'aperçu)

Tout le texte est ici, en français et en anglais. Les pages partagent src/site.css et src/site.js.
Les images et les vidéos vivent une seule fois, dans docs/media/ : ce script n'y touche pas.
"""
import json, os, re, shutil, sys, zipfile

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(ROOT, 'src'))

STEAM = 'https://store.steampowered.com/app/5608870/Smash_Arena/'
CAMPAIGN = 'site-v2'           # l'étiquette utm_campaign des liens Steam
DOMAIN = 'https://baguetteforge.com'
OUT = 'docs'                   # le dossier que GitHub Pages sert
OUVERT = True                  # False : le site demande aux moteurs de recherche de ne pas le lister. True le jour de l'ouverture.
DOMAINE_BRANCHE = True         # True : écrit docs/CNAME, GitHub Pages sert alors le site sur le nom de domaine
EDITEUR = 'particulier'        # 'particulier' : édité par un particulier, sans nom affiché. 'entreprise' : mentions complètes.
YOUTUBE = ''                   # l'adresse YouTube de la bande-annonce, quand elle se lancera au clic. Vide : le fichier du site.
MAIL = 'smasharena@baguetteforge.com'
SOCIAL = [
    ('Discord', 'https://discord.gg/RAGFC8N2cF'),
    ('YouTube', 'https://www.youtube.com/@SmashArena-1'),
    ('TikTok', 'https://www.tiktok.com/@smash.arena1'),
    ('X', 'https://x.com/BaguetteForge'),
]
FONTS = 'https://fonts.googleapis.com/css2?family=Alfa+Slab+One&family=Lilita+One&family=Nunito:wght@600;800;900&display=swap'

# clé : (fichier français, fichier anglais)
FILES = {
    'home': ('index.html', 'index.html'),
    'game': ('smash-arena.html', 'smash-arena.html'),
    'studio': ('studio.html', 'studio.html'),
    'press': ('presse.html', 'press.html'),
    'contact': ('contact.html', 'contact.html'),
    'legal': ('mentions-legales.html', 'legal.html'),
    'privacy': ('vie-privee.html', 'privacy.html'),
}
NAMES = {
    'home': ('Accueil', 'Home'),
    'game': ('Smash Arena', 'Smash Arena'),
    'studio': ('Studio', 'Studio'),
    'press': ('Presse', 'Press'),
    'contact': ('Contact', 'Contact'),
    'legal': ('Mentions légales', 'Legal notice'),
    'privacy': ('Vie privée', 'Privacy'),
}

# les 15 épreuves : (image, nom français, nom anglais), les noms sont ceux du jeu
EPREUVES = [
    ('verre', 'Le Pont de verre', 'The Glass Bridge'),
    ('feu', 'Feu rouge, feu vert', 'Red Light, Green Light'),
    ('balai', 'Le Balai', 'The Sweeper'),
    ('tour', 'La Tour', 'The Tower'),
    ('parcours', 'Le Parcours', 'The Obstacle Course'),
    ('demenageurs', 'Les Déménageurs', 'The Movers'),
    ('loup', 'Le Loup', 'The Wolf'),
    ('couleurs', 'Le Damier des couleurs', 'The Colour Checkerboard'),
    ('bascule', 'La Bascule', 'The Seesaw'),
    ('millefeuille', 'Le Mille-feuille', 'The Mille-feuille'),
    ('balance', 'La Balance', 'The Balance'),
    ('archipel', "L'Archipel", 'The Archipelago'),
    ('pont', 'La Traversée', 'The Crossing'),
    ('chantier', 'Le Chantier', 'The Building Site'),
    ('chute', 'Dernier debout', 'Last One Standing'),
]

# les 3 finales de L'Archipel : (image, noms, règles), tirées des textes du jeu
FINALES = [
    ('duel', 'Le Duel des canons', 'The Cannon Duel',
     'Chacun sa dalle et son canon. Démolis celles des autres.', 'Everyone gets a slab and a cannon. Wreck the other slabs.'),
    ('bombe', 'La Bombe', 'The Bomb',
     'Passe-la vite : quand elle explose, celui qui la tient est éliminé.', 'Pass it on fast: when it blows, whoever holds it is out.'),
    ('danse', 'La Danse', 'The Dance',
     "Suis les flèches en rythme. Trop de ratés, et ta dalle s'ouvre.", 'Follow the arrows to the beat. Miss too many and your slab opens.'),
]

PAGES = {}      # clé -> fonction(c) -> dict(title, desc, main, hero)
BUILT = set()   # (clé, langue) des pages prêtes


def page(key, langs=('fr', 'en')):
    def deco(fn):
        PAGES[key] = fn
        for l in langs:
            BUILT.add((key, l))
        return fn
    return deco


class Ctx:
    """Ce qu'une page sait d'elle-même : sa langue, son nom, et où elle sera posée."""

    def __init__(self, key, lang, mode):
        self.key, self.lang, self.mode = key, lang, mode      # mode : 'site' ou 'apercu'
        self.abs = False       # True : chemins depuis la racine (page 404 du vrai site)
        self.up = '../' if lang == 'en' else ''

    def t(self, fr, en):
        return en if self.lang == 'en' else fr

    def m(self, path):
        return self.up + 'media/' + path

    def steam(self, pos):
        return '%s?utm_source=site&amp;utm_campaign=%s&amp;utm_content=%s' % (STEAM, CAMPAIGN, pos)

    def path(self, key, lang=None):
        """Lien relatif vers une page, ou None si elle n'existe pas encore."""
        lang = lang or self.lang
        if (key, lang) not in BUILT:
            return None
        f = FILES[key][1 if lang == 'en' else 0]
        if key == 'home':
            if self.mode == 'site':
                f = ''
            elif lang == 'fr':
                f = 'accueil.html'     # dans l'aperçu, l'accueil a aussi une copie sous ce nom
        if self.abs:
            return '/' + ('en/' if lang == 'en' else '') + f
        if lang == self.lang:
            return f or './'
        return ('en/' + f) if lang == 'en' else ('../' + f)

    def a(self, key, label=None, cls='', frag='', fallback=None, cur=False):
        """Un lien vers une page. Si elle n'est pas prête : un lien qui dit qu'elle arrive."""
        label = label or NAMES[key][1 if self.lang == 'en' else 0]
        p = self.path(key)
        c = (' class="%s"' % cls) if cls else ''
        if p is None:
            if fallback:
                return '<a%s href="%s">%s</a>' % (c, fallback, label)
            return '<a%s href="#" data-soon="page">%s</a>' % (c, label)
        cur_attr = ' aria-current="page"' if (cur and key == self.key) else ''
        return '<a%s href="%s%s"%s>%s</a>' % (c, p, frag, cur_attr, label)


def strip(s):
    return '\n'.join(l for l in s.split('\n') if l.strip())


# ---------------------------------------------------------------- morceaux communs

def header(c, glass):
    t = c.t
    other = 'en' if c.lang == 'fr' else 'fr'
    op = c.path(c.key, other)
    if c.lang == 'fr':
        lang = '<span aria-current="true">FR</span>' + (
            '<a href="%s" lang="en" hreflang="en">EN</a>' % op if op else '<a href="#" data-soon="lang">EN</a>')
    else:
        lang = ('<a href="%s" lang="fr" hreflang="fr">FR</a>' % op if op else '<a href="#" data-soon="lang">FR</a>') + \
            '<span aria-current="true">EN</span>'
    on_home = c.key == 'home'
    nav = '\n      '.join([
        c.a('game', cur=True, fallback='#jeu' if on_home else None),
        c.a('studio', cur=True, fallback='#studio' if on_home else None),
        c.a('press', cur=True),
        c.a('contact', cur=True),
    ])
    home = c.path('home') or '#haut'
    return strip('''
<header class="bar on-dark%s">
  <div class="wrap bar-in">
    <a class="brand" href="%s"><img src="%s" width="62" height="48" alt=""><span>Baguette Forge</span></a>
    <nav class="nav" id="menu" aria-label="Menu">
      %s
    </nav>
    <div class="lang" role="group" aria-label="%s">%s</div>
    <a class="brick sm" href="%s" target="_blank" rel="noopener">Wishlist</a>
    <button type="button" class="burger" aria-expanded="false" aria-controls="menu"><svg class="m" viewBox="0 0 20 20" aria-hidden="true"><path d="M3 5.500h14M3 10h14M3 14.500h14"/></svg><svg class="x" viewBox="0 0 20 20" aria-hidden="true"><path d="M4.500 4.500l11 11M15.500 4.500l-11 11"/></svg><span class="sr">Menu</span></button>
  </div>
</header>''' % ('' if glass else ' solid', home if c.key != 'home' else '#haut', c.m('baguette-forge-marque.webp'), nav,
                t('Langue', 'Language'), lang, c.steam('barre')))


def footer(c):
    t = c.t
    soc = '\n        '.join('<li><a href="%s" target="_blank" rel="noopener">%s</a></li>' % (u, n) for n, u in SOCIAL)
    on_home = c.key == 'home'
    return strip('''
<footer class="foot on-dark">
  <div class="wrap">
    <div class="foot-top">
      <div class="foot-brand">
        <a class="brand" href="%(home)s"><img src="%(mark)s" width="62" height="48" alt=""><span>Baguette Forge</span></a>
        <p>%(slogan)s</p>
      </div>
      <div>
        <h3>%(h_game)s</h3>
        <ul>
          <li>%(game)s</li>
          <li><a href="%(steam)s" target="_blank" rel="noopener">%(steam_l)s</a></li>
        </ul>
      </div>
      <div>
        <h3>%(h_studio)s</h3>
        <ul>
          <li>%(studio)s</li>
          <li>%(press)s</li>
          <li>%(contact)s</li>
        </ul>
      </div>
      <div>
        <h3>%(h_follow)s</h3>
        <ul>
        %(soc)s
        </ul>
      </div>
    </div>
    <div class="foot-end">
      <span>© 2026 Baguette Forge</span>
      <ul>
        <li>%(legal)s</li>
        <li>%(privacy)s</li>
      </ul>
      <span>%(valve)s</span>
    </div>
  </div>
</footer>''' % dict(
        home=(c.path('home') or '#haut') if c.key != 'home' else '#haut', mark=c.m('baguette-forge-marque.webp'),
        slogan=t('Des jeux tout chauds, sortis de la forge.', 'Games served hot from the forge.'),
        h_game=t('Le jeu', 'The game'), h_studio=t('Le studio', 'The studio'), h_follow=t('Suivre', 'Follow'),
        game=c.a('game', fallback='#jeu' if on_home else None),
        steam=c.steam('pied'), steam_l=t('Page Steam', 'Steam page'),
        studio=c.a('studio', fallback='#studio' if on_home else None), press=c.a('press'), contact=c.a('contact'),
        soc=soc, legal=c.a('legal'), privacy=c.a('privacy'),
        valve=t('Steam est une marque de Valve Corporation.', 'Steam is a trademark of Valve Corporation.')))


def tail(c):
    return strip('''
<div class="stick" id="stick"><a class="brick" href="%s" target="_blank" rel="noopener">%s</a></div>
<div class="toast" id="toast" role="status" hidden></div>''' % (c.steam('colle'), c.t('Wishlist sur Steam', 'Wishlist on Steam')))


def studs(n):
    return '<div class="st" aria-hidden="true">' + '<i></i>' * n + '</div>'


def sh(eyebrow, title, out=False, tag='h2'):
    return '<div class="sh rise"><p class="eyebrow">%s</p><%s%s>%s</%s></div>' % (
        eyebrow, tag, ' class="out"' if out else '', title, tag)


PLAY = '<svg viewBox="0 0 16 16" aria-hidden="true"><path d="M3.500 1.800v12.400a.8.8 0 0 0 1.250.650l9-6.200a.8.8 0 0 0 0-1.300l-9-6.200A.8.8 0 0 0 3.500 1.800z"/></svg>'
CHECK = '<svg viewBox="0 0 26 26" aria-hidden="true"><circle cx="13" cy="13" r="12" fill="#FFCD1C"/><path d="M7.500 13.500l3.700 3.700 7.300-8" fill="none" stroke="#0D1220" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/></svg>'


IC_BRICK = '<svg class="pic" viewBox="0 0 64 64" aria-hidden="true"><g transform="rotate(-16 32 36)"><rect x="18" y="19" width="10" height="9" rx="2"/><rect x="36" y="19" width="10" height="9" rx="2"/><rect x="11" y="26" width="42" height="24" rx="4"/></g><path d="M7 12l6 5M3 25h7M52 6l-3 7" fill="none"/></svg>'
IC_BOT = '<svg class="pic" viewBox="0 0 64 64" aria-hidden="true"><path d="M32 14V7" fill="none"/><circle cx="32" cy="6" r="3.500"/><rect x="5" y="25" width="7" height="14" rx="3"/><rect x="52" y="25" width="7" height="14" rx="3"/><rect x="11" y="14" width="42" height="36" rx="9"/><circle cx="24" cy="29" r="4.500" fill="#0D1220"/><circle cx="40" cy="29" r="4.500" fill="#0D1220"/><path d="M24 40h16" fill="none"/></svg>'
IC_CROWN = '<svg class="pic" viewBox="0 0 64 64" aria-hidden="true"><path d="M9 47L5 19l15 12 12-20 12 20 15-12-4 28z"/><path d="M9 55h46" fill="none"/></svg>'


def mail_line(c, ident='mail'):
    return '<p class="mail"><span>%s</span> <code id="%s">%s</code> <button type="button" class="copy" data-copy="%s">%s</button></p>' % (
        c.t('Une question, une vidéo, un article ?', 'A question, a video, an article?'), ident, MAIL, ident, c.t('Copier', 'Copy'))


def socials(c):
    return '<div class="socials">' + ''.join(
        '<a href="%s" target="_blank" rel="noopener">%s</a>' % (u, n) for n, u in SOCIAL) + '</div>'


def steam_band(c, pos='cadre', edge=True):
    t = c.t
    return strip('''
<section class="band b-dark%(edge)s on-dark" id="steam">
  <div class="steam-clip" aria-hidden="true"><div class="steam-bg" style="background-image:url('%(cap)s')"></div></div>
  <div class="wrap">
    %(sh)s
    <div class="steam rise">
      <img src="%(cap)s" width="616" height="353" loading="lazy" alt="%(alt)s">
      <div class="steam-txt">
        <h3>Smash Arena</h3>
        <p>%(p)s</p>
        <p class="meta">%(meta)s</p>
        <a class="brick" data-cta href="%(url)s" target="_blank" rel="noopener">%(cta)s</a>
      </div>
    </div>
  </div>
</section>''' % dict(
        edge=' edge' if edge else '', cap=c.m('capsule.jpg'),
        sh=sh(t('Accès anticipé · Début 2027', 'Early Access · Early 2027'), t('Bientôt sur Steam', 'Coming soon to Steam')),
        alt=t("L'affiche de Smash Arena", 'The Smash Arena key art'),
        p=t('Survis au pont de verre, ne bouge plus au feu rouge et fais tomber les autres. Un party game multijoueur en ligne, jusqu\'à 12 joueurs.',
            'Survive the Glass Bridge, freeze on Red Light and knock the others off. An online multiplayer party game for up to 12 players.'),
        meta=t('PC · Manette ou clavier · 11 langues', 'PC · Controller or keyboard · 11 languages'),
        url=c.steam(pos), cta=t('Ajouter à ma liste Steam', 'Add to your Steam wishlist')))


# ---------------------------------------------------------------- l'accueil

@page('home')
def home(c):
    t = c.t
    ticker = ticker_run(c)
    ep = lambda dup: ''.join(
        '<li%s><img src="%s" width="640" height="320" loading="lazy" alt=""><span>%s</span></li>' % (
            ' class="dup" aria-hidden="true"' if dup else '', c.m('ep/%s.webp' % k), t(fr, en)) for k, fr, en in EPREUVES[3:])
    clip = lambda f, cap, label: (
        '<figure class="clip"><video class="loop" muted loop playsinline preload="none" poster="%s" data-src="%s" aria-label="%s"></video><figcaption>%s</figcaption></figure>'
        % (c.m('clip-%s.jpg' % f), c.m('clip-%s.mp4' % f), label, cap))
    more = c.path('game')
    main = strip('''
<section class="hero on-dark" id="haut">
  <div class="hero-media">
    <img src="%(poster)s" alt="" fetchpriority="high">
    <video id="hero-video" muted loop playsinline preload="none" aria-hidden="true" tabindex="-1" data-lg="%(v720)s" data-sm="%(v480)s"></video>
  </div>
  <div class="wrap hero-in">
    <h1><img src="%(logo)s" width="880" height="480" alt="Smash Arena"></h1>
    <p class="say"><span>%(say1)s</span><span class="g">%(say2)s</span></p>
    <div class="cta-row">
      <a class="brick" id="cta-haut" data-cta href="%(steam_haut)s" target="_blank" rel="noopener">%(cta)s</a>
      <a class="ghost" href="#bande-annonce" data-trailer>%(play)s%(watch)s</a>
    </div>
    <p class="when"><i></i>%(when)s</p>
  </div>
  <button type="button" class="hero-pause" id="hero-pause" hidden>
    <svg class="i-pause" viewBox="0 0 16 16" aria-hidden="true"><rect x="2.5" y="2" width="4" height="12" rx="1"/><rect x="9.5" y="2" width="4" height="12" rx="1"/></svg>
    <svg class="i-play" viewBox="0 0 16 16" aria-hidden="true"><path d="M4 2.200v11.600a.7.7 0 0 0 1.100.600l8.400-5.800a.7.7 0 0 0 0-1.200L5.100 1.600A.7.7 0 0 0 4 2.200z"/></svg>
    <span class="sr" id="hero-pause-label">%(pause)s</span>
  </button>
</section>

<div class="ticker" aria-label="%(tick_label)s"><div class="ticker-run">%(ticker)s</div></div>

<section class="band b-light" id="jeu">
  <div class="wrap">
    %(sh_trailer)s
    %(trailer)s
  </div>
</section>

<section class="band b-blue edge on-dark" id="epreuves">
  <div class="wrap">
    %(sh_ep)s
    <div class="clips rise">
      %(clip1)s
      %(clip2)s
      %(clip3)s
    </div>
    <p class="reel-head">%(reel_head)s</p>
  </div>
  <div class="reel"><ul class="reel-run">%(reel)s</ul></div>
  %(more)s
</section>

<section class="band b-paper edge">
  <div class="wrap">
    %(sh_wall)s
    <div class="wall">
      <article class="bk a k-sky rise">%(st4)s
        <img src="%(douze_jpg)s" width="1200" height="675" loading="lazy" alt="%(douze_alt)s">
        <div class="bk-t"><span class="num">12</span><div><h3>%(a_h)s</h3><p>%(a_p)s</p></div></div>
      </article>
      <article class="bk b ic k-orange rise">%(st4)s%(ic_b)s<h3>%(b_h)s</h3><p>%(b_p)s</p></article>
      <article class="bk c k-red rise">%(st2)s<span class="num">15</span><h3>%(c_h)s</h3><p>%(c_p)s</p></article>
      <article class="bk d k-night rise">%(st2)s<span class="num">3</span><h3>%(d_h)s</h3><p>%(d_p)s</p></article>
      <article class="bk e ic k-sea rise">%(st4)s%(ic_e)s<h3>%(e_h)s</h3><p>%(e_p)s</p></article>
      <article class="bk f ic k-gold rise">%(st4)s%(ic_f)s<h3>%(f_h)s</h3><p>%(f_p)s</p></article>
    </div>
  </div>
</section>

%(locker)s

%(steam)s

<section class="forge on-dark" id="studio" data-sparks>
  <canvas aria-hidden="true"></canvas>
  <div class="wrap forge-in">
    <img class="forge-logo" src="%(forge_logo)s" width="1200" height="675" loading="lazy" alt="%(forge_alt)s">
    <div>
      <h2>%(slogan)s</h2>
      <p>%(forge_p)s</p>
      <p class="oven"><i></i>%(oven)s</p>
      <p class="forge-more">%(studio_more)s</p>
      %(socials)s
      %(mail)s
    </div>
  </div>
</section>''' % dict(
        poster=c.m('hero-poster.jpg'), v720=c.m('hero-720.mp4'), v480=c.m('hero-480.mp4'), logo=c.m('logo-smash-arena.webp'),
        say1=t('12 joueurs. 15 épreuves.', '12 players. 15 trials.'), say2=t('1 seule couronne.', 'Only 1 crown.'),
        steam_haut=c.steam('haut'), cta=t('Ajouter à ma liste Steam', 'Add to your Steam wishlist'),
        play=PLAY, watch=t('Voir la bande-annonce', 'Watch the trailer'),
        when=t('Accès anticipé · Début 2027 · PC', 'Early Access · Early 2027 · PC'),
        pause=t('Mettre la vidéo en pause', 'Pause the video'),
        tick_label=t('Le jeu en quelques mots', 'The game in a few words'), ticker=ticker,
        sh_trailer=sh(t('Bande-annonce', 'Trailer'), t('Regarde, tu vas comprendre', "Watch, you'll get it")),
        trailer=trailer_block(c),
        sh_ep=sh(t('15 épreuves', '15 trials'), t('Chaque manche, une nouvelle chute', 'Every round, a new way to fall'), out=True),
        clip1=clip('verre', t('Le Pont de verre', 'The Glass Bridge'),
                   t('Un joueur passe à travers une dalle de verre', 'A player falls through a glass tile')),
        clip2=clip('balai', t('Le Balai', 'The Sweeper'),
                   t('Une barre qui tourne balaie les joueurs', 'A spinning bar sweeps the players away')),
        clip3=clip('feu', t('Feu rouge, feu vert', 'Red Light, Green Light'),
                   t('Le robot du feu rouge vise un joueur qui a bougé', 'The Red Light robot aims at a player who moved')),
        reel_head=t('Et 12 autres pour te faire tomber', 'And 12 more to knock you down'),
        reel=ep(False) + ep(True),
        more=('<p class="more"><a class="ghost" href="%s#epreuves">%s</a></p>' % (more, t('Voir les 15 épreuves', 'See all 15 trials'))) if more else '',
        sh_wall=sh(t('Le jeu', 'The game'), t("Ce qui t'attend", 'What awaits you')),
        st4=studs(4), st2=studs(2), ic_b=IC_BRICK, ic_e=IC_BOT, ic_f=IC_CROWN,
        douze_jpg=c.m('douze.jpg'),
        douze_alt=t('Le salon du jeu : douze personnages prêts à partir', 'The game lobby: twelve characters ready to go'),
        a_h=t('joueurs en ligne', 'players online'),
        a_p=t('Tout le monde part ensemble. Un seul garde la couronne.', 'Everyone starts together. Only one keeps the crown.'),
        b_h=t('De la vraie physique', 'Real physics'),
        b_p=t('Ça pousse, ça glisse, ça tombe. Jamais deux fois la même partie.', 'Shove, slip, fall. No two games are ever the same.'),
        c_h=t('épreuves', 'trials'),
        c_p=t('Des courses, de la survie, et des équipes.', 'Races, survival, and teams.'),
        d_h=t('finales', 'finales'), d_p=t('Un duel de canons, une bombe, une danse.', 'A cannon duel, a bomb, a dance.'),
        e_h=t('En ligne, ou contre des robots', 'Online, or against bots'),
        e_p=t('Crée ta partie ou rejoins-en une. Ou entraîne-toi, de Tranquille à Brutal.', 'Host a game or join one. Or train against bots, from Easy to Brutal.'),
        f_h=t('Rien à payer pour gagner', 'Nothing to pay to win'),
        f_p=t('Plein de cosmétiques se gagnent en jouant, gratuitement. Les achats ne changent que ton look.',
              'Lots of cosmetics are earned for free, just by playing. Purchases only change your look.'),
        steam=steam_band(c), locker=locker_band(c), studio_more=c.a('studio', t('Découvrir le studio', 'Discover the studio'), cls='go-link') if c.path('studio') else '',
        forge_logo=c.m('baguette-forge.webp'),
        forge_alt=t('Baguette Forge : une baguette brûlante posée sur une enclume, frappée au marteau',
                    'Baguette Forge: a red-hot baguette on an anvil, struck by a hammer'),
        slogan=t('Des jeux tout chauds, sortis de la forge.', 'Games served hot from the forge.'),
        forge_p=t('Baguette Forge est un tout petit studio français. À la forge, il y a <b>HugZ</b>, qui tape sur ses jeux jusqu\'à ce qu\'ils soient bons. Smash Arena est le premier.',
                  'Baguette Forge is a tiny French studio. At the forge there is <b>HugZ</b>, hammering on every game until it is good. Smash Arena is the first one.'),
        oven=t('Prochain jeu : encore au four.', 'Next game: still in the oven.'),
        socials=socials(c), mail=mail_line(c)))
    return dict(
        title=t('Smash Arena, le party game en ligne de Baguette Forge', 'Smash Arena, the online party game by Baguette Forge'),
        desc=t('Baguette Forge est un petit studio français de jeux vidéo. Son premier jeu : Smash Arena, un party game multijoueur en ligne, jusqu\'à 12 joueurs. Bientôt sur Steam.',
               'Baguette Forge is a small French game studio. Its first game: Smash Arena, an online multiplayer party game for up to 12 players. Coming soon to Steam.'),
        main=main, hero=True)


# ---------------------------------------------------------------- morceaux partagés par plusieurs pages

# la règle de chaque épreuve en une ligne (tirée des textes du jeu, passée au « tu »)
RULES = {
    'verre': ('2 colonnes, 1 panneau sur 2 est en verre. Regarde qui tient.', '2 columns, 1 panel in 2 is glass. Watch who holds.'),
    'feu': ('Au vert, cours. Au rouge, fige-toi : le robot te regarde.', 'Run on green. On red, freeze: the robot is watching.'),
    'balai': ('2 barres tournent : saute la basse, glisse sous la haute.', '2 bars spin: jump the low one, slide under the high one.'),
    'tour': ("Saute de marche en marche jusqu'au sommet : le bas tombe derrière toi.", 'Jump from step to step to the top: the bottom falls away behind you.'),
    'parcours': ('Portes, marteaux, tapis, boules géantes. Les premiers arrivés gagnent.', 'Doors, hammers, conveyor belts, giant balls. The first to arrive win.'),
    'demenageurs': ('2 camps. Rapporte des briques chez toi, et fais lâcher celles des autres.', '2 teams. Bring bricks home, and make the others drop theirs.'),
    'loup': ("Les canons visent le loup. Pousse quelqu'un pour lui passer la marque.", 'The cannons aim at the wolf. Push someone to pass on the mark.'),
    'couleurs': ('Retiens les couleurs : seule la couleur annoncée tient.', 'Remember the colours: only the called colour holds.'),
    'bascule': ("2 camps sur une planche qui penche. Fais tomber l'autre camp.", '2 teams on a tilting plank. Make the other team fall.'),
    'millefeuille': ('4 étages de dalles. Tire des tenons, fais tomber les autres.', '4 floors of slabs. Fire studs, make the others fall.'),
    'balance': ('Tous ensemble sur une dalle. Garde la balance à plat.', 'All together on one slab. Keep the balance level.'),
    'archipel': ('Des dalles en équilibre sur des mâts. Tiens bon, puis la finale.', 'Slabs balanced on masts. Hold on, then the finale.'),
    'pont': ('Un long pont sous le feu des canons. Rejoins le quai.', 'A long bridge under cannon fire. Reach the pier.'),
    'chantier': ('Empile tes pièces plus haut que la ligne, et tiens.', 'Stack your pieces above the line, and hold.'),
    'chute': ('Les dalles rougissent, puis tombent. Reste le dernier debout.', 'Slabs turn red, then fall. Be the last one standing.'),
}

# les 12 captures de la page du jeu (outils/medias.py en fabrique 20 pour le kit presse, dans le même ordre)
SHOTS = [
    ('01-traversee', 'La Traversée : quatre joueurs courent sur le pont', 'The Crossing: four players run along the bridge'),
    ('02-loup', 'Le Loup : une dalle bascule sous un joueur', 'The Wolf: a slab tips over under a player'),
    ('03-pont-de-verre', 'Le Pont de verre : une dalle éclate juste derrière', 'The Glass Bridge: a tile shatters right behind'),
    ('04-demenageurs', 'Les Déménageurs : toute une équipe porte une brique', 'The Movers: a whole team carries a brick'),
    ('05-balai', 'Le Balai : la barre arrive dans le dos', 'The Sweeper: the bar comes from behind'),
    ('06-salon-12-joueurs', 'Le salon : 12 joueurs prêts à partir', 'The lobby: 12 players ready to go'),
    ('07-finale-bombe', 'La Bombe : deux finalistes face à face', 'The Bomb: two finalists face to face'),
    ('08-feu-rouge', 'Feu rouge, feu vert : le laser a trouvé un joueur', 'Red Light, Green Light: the laser found a player'),
    ('09-parcours', 'Le Parcours : des rouleaux géants se balancent', 'The Obstacle Course: giant rollers swing across'),
    ('10-vestiaire', 'Le Vestiaire : trois tenues gardées de côté', 'The Locker Room: three saved outfits'),
    ('11-finale-danse', 'La Danse : huit finalistes sur scène', 'The Dance: eight finalists on stage'),
    ('12-podium', 'Le podium, sous les confettis', 'The podium, under the confetti'),
]

IC_CHAT = '<svg class="ico" viewBox="0 0 64 64" aria-hidden="true"><path d="M8 12h48a4 4 0 0 1 4 4v26a4 4 0 0 1-4 4H30L16 58V46H8a4 4 0 0 1-4-4V16a4 4 0 0 1 4-4z"/><path d="M18 24h28M18 34h18" fill="none"/></svg>'
IC_CAM = '<svg class="ico" viewBox="0 0 64 64" aria-hidden="true"><rect x="4" y="16" width="38" height="32" rx="6"/><path d="M42 27l16-9v28l-16-9z"/><circle cx="23" cy="32" r="7" fill="#fff"/></svg>'
IC_BUG = '<svg class="ico" viewBox="0 0 64 64" aria-hidden="true"><path d="M22 14l-6-8M42 14l6-8M12 30H3M61 30h-9M13 44l-8 6M51 44l8 6" fill="none"/><rect x="14" y="14" width="36" height="42" rx="18"/><path d="M14 32h36M32 32v24" fill="none"/></svg>'
IC_KEY = '<svg class="ico" viewBox="0 0 64 64" aria-hidden="true"><circle cx="20" cy="32" r="14"/><circle cx="20" cy="32" r="4" fill="#fff"/><path d="M34 32h26v10M48 32v8" fill="none"/></svg>'
IC_HEART = '<svg class="ico" viewBox="0 0 64 64" aria-hidden="true"><path d="M32 56S6 40 6 22a13 13 0 0 1 26-4 13 13 0 0 1 26 4c0 18-26 34-26 34z"/></svg>'
IC_EAR = '<svg class="ico" viewBox="0 0 64 64" aria-hidden="true"><path d="M8 12h48a4 4 0 0 1 4 4v26a4 4 0 0 1-4 4H30L16 58V46H8a4 4 0 0 1-4-4V16a4 4 0 0 1 4-4z"/><path d="M22 30l7 7 14-15" fill="none"/></svg>'


def ticker_run(c):
    tick = c.t(['Multijoueur en ligne', "Jusqu'à 12 joueurs", '15 épreuves', '3 finales', '1 seule couronne', 'De la vraie physique', 'Manette ou clavier', '11 langues'],
               ['Online multiplayer', 'Up to 12 players', '15 trials', '3 finales', 'Only 1 crown', 'Real physics', 'Controller or keyboard', '11 languages'])
    return ''.join('<span>%s</span>' % x for x in tick * 2) + \
        ''.join('<span class="dup" aria-hidden="true">%s</span>' % x for x in tick * 2)


def ticker(c):
    return '<div class="ticker" aria-label="%s"><div class="ticker-run">%s</div></div>' % (
        c.t('Le jeu en quelques mots', 'The game in a few words'), ticker_run(c))


def trailer_block(c):
    t = c.t
    return strip(f'''
    <div class="trailer-wrap rise" id="bande-annonce">
      <div class="trailer" id="trailer" data-src="{c.m('bande-annonce-%s.mp4' % c.lang)}" data-sm="{c.m('bande-annonce-%s-480.mp4' % c.lang)}" data-poster="{c.m('bande-annonce.jpg')}">
        <img src="{c.m('bande-annonce.jpg')}" width="1280" height="720" loading="lazy" alt="{t('La finale de la Bombe : deux joueurs sous une bombe géante', 'The Bomb finale: two players under a giant bomb')}">
        <button type="button" class="play" id="trailer-play">{PLAY}<span class="sr">{t('Lancer la bande-annonce', 'Play the trailer')}</span></button>
      </div>
    </div>''')


def locker_band(c):
    t = c.t
    tags = ''.join('<li>%s</li>' % x for x in t(['Tenues légendaires', 'Visages animés', 'Traînées', 'Effets de victoire', '12 gestes à gagner'],
                                                ['Legendary outfits', 'Animated faces', 'Trails', 'Victory effects', '12 gestures to earn']))
    return strip(f'''
<section class="band b-sky edge" id="vestiaire">
  <div class="wrap locker">
    <div class="locker-shot"><video class="loop" muted loop playsinline preload="none" poster="{c.m('vestiaire.jpg')}" data-src="{c.m('vestiaire.mp4')}" aria-label="{t('Le Vestiaire : les tenues défilent sur un personnage', 'The Locker Room: outfits cycle on a character')}"></video></div>
    <div class="rise">
      <p class="eyebrow">{t('Le Vestiaire', 'The Locker Room')}</p>
      <h2 class="out">{t('Crée ton style', 'Create your style')}</h2>
      <p class="lead">{t('Habille ton personnage de la tête aux pieds, puis va tomber avec classe.', 'Dress your character from head to toe, then go fall in style.')}</p>
      <ul class="tags">{tags}</ul>
      <p class="fair">{CHECK}<span><b>{t('Beaucoup de cosmétiques se gagnent gratuitement, en jouant.', 'Lots of cosmetics are earned for free, just by playing.')}</b> {t('Les achats ne changent que ton look : rien à payer pour gagner.', 'Purchases only change your look: nothing to pay to win.')}</span></p>
    </div>
  </div>
</section>''')


def ticks(items):
    return '<ul class="ticks">' + ''.join('<li>%s<span>%s</span></li>' % (CHECK, x) for x in items) + '</ul>'


def follow_band(c):
    """La bande « forge » du bas : le studio, les réseaux, le mail."""
    t = c.t
    more = c.path('studio')
    return strip(f'''
<section class="forge on-dark" id="suivre" data-sparks>
  <canvas aria-hidden="true"></canvas>
  <div class="wrap forge-in">
    <img class="forge-logo" src="{c.m('baguette-forge.webp')}" width="1200" height="675" loading="lazy" alt="{t('Baguette Forge : une baguette brûlante posée sur une enclume, frappée au marteau', 'Baguette Forge: a red-hot baguette on an anvil, struck by a hammer')}">
    <div>
      <h2>{t('Suis la forge', 'Follow the forge')}</h2>
      <p>{t("Les nouvelles du jeu, les vidéos et les coulisses, c'est par ici.", 'Game news, videos and behind the scenes: this way.')}</p>
      {socials(c)}
      {mail_line(c)}
    </div>
  </div>
</section>''')


# ---------------------------------------------------------------- la page du jeu

def ep_card(c, k, name, rule, cls=''):
    """Une épreuve : l'image, puis le vrai jeu en mouvement (à la souris, ou au milieu de l'écran sur téléphone)."""
    return (f'<article class="ep rise {cls}"><div class="ep-v" data-clip="{c.m("ep/%s.mp4" % k)}">'
            f'<img src="{c.m("ep/%s.webp" % k)}" width="640" height="320" loading="lazy" alt=""></div>'
            f'<div class="ep-t"><h3>{name}</h3><p>{rule}</p></div></article>').replace('rise "', 'rise"')


@page('game')
def game(c):
    t = c.t
    eps = '\n      '.join(
        ep_card(c, k, t(fr, en), t(*RULES[k])) for k, fr, en in EPREUVES)
    fins = '\n      '.join(ep_card(c, k, t(fr, en), t(rf, re_), 'fin') for k, fr, en, rf, re_ in FINALES)
    stat = lambda k, num, lab: f'<div class="bk {k} rise">{studs(2)}<span class="num">{num}</span><h3>{lab}</h3></div>'
    shots = '\n      '.join(
        f'<li><button type="button" data-full="{c.m("captures/%s.webp" % f)}"><img src="{c.m("captures/%s-p.webp" % f)}" width="720" height="405" loading="lazy" alt="{t(fr, en)}"></button></li>'
        for f, fr, en in SHOTS)
    film = lambda f, alt: f'<div class="frame rise"><video class="loop" muted loop playsinline preload="none" poster="{c.m(f + ".jpg")}" data-src="{c.m(f + ".mp4")}" aria-label="{alt}"></video></div>'
    shot = lambda f, alt: f'<div class="frame rise"><img src="{c.m("captures/%s.webp" % f)}" width="1600" height="900" loading="lazy" alt="{alt}"></div>'
    qa = t([
        ("C'est quoi, l'accès anticipé ?", "Le jeu sort avant d'être fini. Tu peux déjà y jouer, et il grandit avec les retours des joueurs."),
        ('Ça va durer combien de temps ?', "Entre 6 et 12 mois, d'après le plan actuel."),
        ("Qu'est-ce qui arrive pendant l'accès anticipé ?", "Plus d'épreuves, plus de cartes et plus de tenues."),
        ('Le prix va changer ?', "Non : le prix reste le même pendant et après l'accès anticipé. Il n'est pas encore annoncé."),
        ('Il faut payer pour gagner ?', 'Non. Les achats en jeu ne changent que ton look, et beaucoup de cosmétiques se gagnent en jouant.'),
        ('Comment donner mon avis ?', 'Sur le Discord et sur les forums Steam du jeu. C\'est là que HugZ lit les retours.'),
    ], [
        ('What is Early Access?', 'The game comes out before it is finished. You can already play it, and it grows with player feedback.'),
        ('How long will it last?', 'Between 6 and 12 months, according to the current plan.'),
        ('What happens during Early Access?', 'More trials, more maps and more outfits.'),
        ('Will the price change?', 'No: the price stays the same during and after Early Access. It has not been announced yet.'),
        ('Do you have to pay to win?', 'No. In-game purchases only change your look, and lots of cosmetics are earned by playing.'),
        ('How can I give feedback?', "On Discord and on the game's Steam forums. That is where HugZ reads feedback."),
    ])
    faq = '\n      '.join(f'<details><summary>{q}</summary><p>{a}</p></details>' for q, a in qa)
    spec = lambda title, rows: f'<div class="spec rise"><h3>{title}</h3><dl>' + ''.join(f'<dt>{k}</dt><dd>{v}</dd>' for k, v in rows) + '</dl></div>'
    k = t(['Système', 'Processeur', 'Mémoire', 'Carte graphique', 'DirectX', 'Réseau', 'Disque'],
          ['OS', 'Processor', 'Memory', 'Graphics', 'DirectX', 'Network', 'Storage'])
    go, gb, net = t('Go', 'GB'), t('64 bits', '64-bit'), t('Connexion haut débit', 'Broadband connection')
    ou = t('ou', 'or')
    mini = spec(t('Minimale', 'Minimum'), zip(k, [
        f'Windows 10 ({gb})', f'Intel Core i5-6600 {ou} AMD Ryzen 5 1600', f'8 {go}',
        f'GeForce GTX 1050 Ti 4 {go} {ou} Radeon RX 570 4 {go}', t('Version 11', 'Version 11'), net, f'3 {go}']))
    reco = spec(t('Recommandée', 'Recommended'), zip(k, [
        f'Windows 10 {ou} 11 ({gb})', f'Intel Core i5-10400 {ou} AMD Ryzen 5 3600', f'16 {go}',
        f'GeForce GTX 1660 Super {ou} Radeon RX 5600 XT', t('Version 12', 'Version 12'), net, f'3 {go}']))
    main = strip(f'''
<section class="hero still on-dark" id="haut">
  <div class="hero-media"><picture><source media="(max-width:760px)" srcset="{c.m('sa-large-tel.webp')}"><img src="{c.m('sa-large.webp')}" alt="" fetchpriority="high"></picture></div>
  <div class="wrap hero-in">
    <h1><img src="{c.m('logo-smash-arena.webp')}" width="880" height="480" alt="Smash Arena"></h1>
    <p class="lead">{t("Un party game multijoueur en ligne, jusqu'à 12 joueurs. Des épreuves déjantées, et tout est physique.",
                      'An online multiplayer party game for up to 12 players. Wild trials, and everything is physics.')}</p>
    <div class="cta-row">
      <a class="brick" id="cta-haut" data-cta href="{c.steam('jeu-haut')}" target="_blank" rel="noopener">{t('Ajouter à ma liste Steam', 'Add to your Steam wishlist')}</a>
      <a class="ghost" href="#bande-annonce" data-trailer>{PLAY}{t('Voir la bande-annonce', 'Watch the trailer')}</a>
    </div>
    <p class="when"><i></i>{t('Accès anticipé · Début 2027 · PC', 'Early Access · Early 2027 · PC')}</p>
  </div>
</section>

{ticker(c)}

<section class="band b-light" id="jeu">
  <div class="wrap">
    {sh(t('Bande-annonce', 'Trailer'), t('Regarde, tu vas comprendre', "Watch, you'll get it"))}
    {trailer_block(c)}
    <div class="stats">
      {stat('k-sky', '12', t('joueurs en ligne', 'players online'))}
      {stat('k-red', '15', t('épreuves', 'trials'))}
      {stat('k-orange', '11', t('langues', 'languages'))}
      {stat('k-gold', '1', t('couronne à gagner', 'crown to win'))}
    </div>
  </div>
</section>

<section class="band b-blue edge on-dark" id="epreuves">
  <div class="wrap">
    {sh(t('15 épreuves', '15 trials'), t('Des épreuves qui ne pardonnent pas', 'Trials that show no mercy'), out=True)}
    <p class="intro">{t('Courses, survie, équipes : chaque épreuve a ses règles.', 'Races, survival, teams: every trial has its own rules.')} <span class="souris">{t('Passe la souris sur une épreuve pour la voir en jeu.', 'Hover over a trial to see it in action.')}</span></p>
    <div class="ep-grid">
      {eps}
    </div>
    <div class="fins" id="finales">
      <h3 class="out rise">{t('Et 3 finales pour une seule couronne', 'And 3 finales for a single crown')}</h3>
      <p class="intro">{t("À la fin de L'Archipel, une finale est tirée au sort.", 'At the end of The Archipelago, one finale is drawn at random.')}</p>
      <div class="ep-grid">
      {fins}
      </div>
    </div>
  </div>
</section>

<section class="band b-paper edge" id="modes">
  <div class="wrap">
    <div class="duo">
      {shot('06-salon-12-joueurs', t('Le salon du jeu : douze joueurs prêts à partir', 'The game lobby: twelve players ready to go'))}
      <div class="rise">
        <p class="eyebrow">{t('Multijoueur en ligne', 'Online multiplayer')}</p>
        <h2>{t("Jusqu'à 12 dans la même partie", 'Up to 12 in the same game')}</h2>
        <p>{t("Crée ta partie ou rejoins-en une, avec un code ou dans la liste. Et pour t'entraîner, affronte des robots, de Tranquille à Brutal.",
              'Host a game or join one, with a code or from the list. And to train, take on bots, from Easy to Brutal.')}</p>
        {ticks(t(['Clavier-souris ou manette (Xbox, PlayStation)', '11 langues, dont le français', 'Un défi du jour et des records à battre', 'Un éditeur pour créer tes propres cartes'],
                 ['Keyboard and mouse or controller (Xbox, PlayStation)', '11 languages, English included', 'A daily challenge and records to beat', 'An editor to build your own maps']))}
      </div>
    </div>
    <div class="duo flip">
      {film('soiree', t('Le vote sur la roue, une finale, puis le podium', 'The vote on the wheel, a finale, then the podium'))}
      <div class="rise">
        <p class="eyebrow">{t('Le mode Soirée', 'Party Night mode')}</p>
        <h2>{t('Tout le monde vote, la roue décide', 'Everyone votes, the wheel decides')}</h2>
        <p>{t("Enchaîne les épreuves avec les mêmes joueurs, manche après manche, jusqu'au podium. Les points tombent, le classement bouge.",
              'Play trial after trial with the same players, round after round, all the way to the podium. Points drop, rankings shift.')}</p>
        {ticks(t(['Plus une épreuve a de voix, plus sa part de roue est grande', 'Des points à chaque manche, doublés à la finale', 'Le dernier du classement devient le Meneur : à lui les canons'],
                 ['The more votes a trial gets, the bigger its slice of the wheel', 'Points every round, doubled in the finale', 'Last on the scoreboard becomes the Leader: the cannons are theirs']))}
      </div>
    </div>
    <div class="duo">
      {film('physique', t('Des briques géantes tombent et bousculent les joueurs', 'Giant bricks fall and knock the players around'))}
      <div class="rise">
        <p class="eyebrow">{t('La physique', 'Physics')}</p>
        <h2>{t('Tout est physique', 'Everything is physics')}</h2>
        <p>{t('Les briques tombent, roulent et te bousculent pour de vrai. Aucune partie ne se passe deux fois de la même façon.',
              'Bricks fall, roll and knock you around for real. No two games ever play out the same way.')}</p>
      </div>
    </div>
  </div>
</section>

{locker_band(c)}

<section class="band b-light edge" id="images">
  <div class="wrap">
    {sh(t('En images', 'In pictures'), t('Le jeu en 12 captures', 'The game in 12 screenshots'))}
    <ul class="shots rise">
      {shots}
    </ul>
  </div>
  <dialog class="lightbox" id="lightbox" aria-label="{t('Capture en grand', 'Full-size screenshot')}"><form method="dialog"><button>{t('Fermer', 'Close')}</button></form><img alt=""></dialog>
</section>

<section class="band b-paper edge" id="acces-anticipe">
  <div class="wrap">
    {sh(t('Accès anticipé', 'Early Access'), t("Ce qu'il faut savoir", 'What you need to know'))}
    <div class="faq">
      {faq}
    </div>
    <h3 class="sub">{t('Configuration PC', 'PC requirements')}</h3>
    <div class="specs">
      {mini}
      {reco}
    </div>
  </div>
</section>

{steam_band(c, 'jeu-cadre')}
{follow_band(c)}''')
    return dict(
        title=t('Smash Arena · Party game en ligne, jusqu\'à 12 joueurs', 'Smash Arena · Online party game for up to 12 players'),
        desc=t(*GAME_DESC),
        main=main, hero=True)


# ---------------------------------------------------------------- la page du studio

@page('studio')
def studio(c):
    t = c.t
    game_link = c.path('game')
    main = strip(f'''
<section class="phead night on-dark" id="haut" data-sparks="all">
  <canvas aria-hidden="true"></canvas>
  <div class="wrap">
    <img class="phead-logo" src="{c.m('baguette-forge.webp')}" width="1200" height="675" alt="Baguette Forge">
    <h1>{t('Des jeux tout chauds, sortis de la forge.', 'Games served hot from the forge.')}</h1>
    <p class="lead">{t('Baguette Forge est un tout petit studio français de jeux vidéo.', 'Baguette Forge is a tiny French video game studio.')}</p>
  </div>
</section>

<section class="band b-paper" id="histoire">
  <div class="wrap">
    <div class="duo">
      <div class="frame rise"><video class="loop" muted loop playsinline preload="none" poster="{c.m('couronne.jpg')}" data-src="{c.m('couronne.mp4')}" aria-label="{t('Le personnage orange de Smash Arena, couronné sur le podium', 'The orange Smash Arena character, crowned on the podium')}"></video></div>
      <div class="rise">
        <p class="eyebrow">{t('Le studio', 'The studio')}</p>
        <h2>{t('Un studio, un forgeron', 'One studio, one blacksmith')}</h2>
        <p>{t("À la forge, il y a <b>HugZ</b>. De la première brique au dernier bouton, tout passe par ses mains.",
              'At the forge there is <b>HugZ</b>. From the first brick to the last button, everything goes through the same pair of hands.')}</p>
        <p>{t("Et un jeu ne sort pas de la forge tant qu'il n'est pas bon.", 'And no game leaves the forge until it is good.')}</p>
        <p>{t('Le premier jeu de la forge s\'appelle Smash Arena. Il sort en accès anticipé début 2027.',
              'The first game from the forge is called Smash Arena. It comes out in Early Access in early 2027.')}</p>
      </div>
    </div>
  </div>
</section>

<section class="band b-light edge" id="recette">
  <div class="wrap">
    {sh(t('La recette', 'The recipe'), t('Comment on forge un jeu ici', 'How a game is forged here'))}
    <div class="cards">
      <article class="card rise">{IC_HEART}<h3>{t("Du fun d'abord", 'Fun first')}</h3><p>{t('Des jeux simples à comprendre, pour rire à plusieurs dès la première partie.', 'Games that are easy to pick up, for laughs together from the very first round.')}</p></article>
      <article class="card rise">{IC_CROWN.replace('class="pic"', 'class="ico"')}<h3>{t('Rien à payer pour gagner', 'Nothing to pay to win')}</h3><p>{t('Les achats ne changent que le look. Jamais la partie.', 'Purchases only change the look. Never the game.')}</p></article>
      <article class="card rise">{IC_EAR}<h3>{t("À l'écoute des joueurs", 'Listening to players')}</h3><p>{t('Les retours du Discord et de Steam comptent. Le jeu grandit avec eux.', 'Feedback from Discord and Steam matters. The game grows with it.')}</p></article>
    </div>
  </div>
</section>

<section class="band b-night edge on-dark" id="jeux">
  <div class="wrap">
    {sh(t('Les jeux', 'The games'), t('Sortis de la forge', 'Out of the forge'))}
    <div class="cards two">
      <article class="card game rise">
        <img src="{c.m('capsule.jpg')}" width="616" height="353" loading="lazy" alt="{t("L'affiche de Smash Arena", 'The Smash Arena key art')}">
        <div>
          <span class="pill">{t('Accès anticipé · Début 2027', 'Early Access · Early 2027')}</span>
          <h3>Smash Arena</h3>
          <p>{t("Un party game multijoueur en ligne, jusqu'à 12 joueurs. 15 épreuves, 1 seule couronne.", 'An online multiplayer party game for up to 12 players. 15 trials, only 1 crown.')}</p>
          <p class="go">{('<a href="%s">%s</a>' % (game_link, t('Voir le jeu', 'See the game'))) if game_link else ''}<a href="{c.steam('studio')}" target="_blank" rel="noopener">{t('Page Steam', 'Steam page')}</a></p>
        </div>
      </article>
      <article class="card dash rise"><p class="oven"><i></i>{t('Prochain jeu : encore au four.', 'Next game: still in the oven.')}</p></article>
    </div>
  </div>
</section>

{follow_band(c)}''')
    return dict(
        title=t('Le studio · Baguette Forge', 'The studio · Baguette Forge'),
        desc=t('Baguette Forge est un tout petit studio français de jeux vidéo, tenu par HugZ, développeur indépendant. Son premier jeu : Smash Arena.',
               'Baguette Forge is a tiny French video game studio run by HugZ, an indie developer. Its first game: Smash Arena.'),
        main=main, hero=True)


# ---------------------------------------------------------------- la page presse

LANGS = ('français, anglais, allemand, espagnol, portugais du Brésil, polonais, russe, turc, japonais, coréen, chinois simplifié',
         'English, French, German, Spanish, Brazilian Portuguese, Polish, Russian, Turkish, Japanese, Korean, Simplified Chinese')


@page('press')
def press(c):
    t = c.t

    def dl(path, label=None):
        """Un lien de téléchargement. Dans l'aperçu, les téléchargements ne marchent pas : on le dit."""
        label = label or t('Télécharger', 'Download')
        if c.mode == 'site':
            return f'<a href="{c.m(path)}" download>{label}</a>'
        return f'<a href="#" data-soon="dl">{label}</a>'

    rows = [
        (t('Jeu', 'Game'), 'Smash Arena'),
        (t('Studio', 'Studio'), 'Baguette Forge (France)'),
        (t('Développeur', 'Developer'), t('HugZ, développeur indépendant', 'HugZ, indie developer')),
        (t('Genre', 'Genre'), t('Party game multijoueur en ligne, à physique', 'Online multiplayer party game, physics-driven')),
        (t('Joueurs', 'Players'), t("Jusqu'à 12 en ligne, ou seul contre des robots", 'Up to 12 online, or solo against bots')),
        (t('Plateforme', 'Platform'), 'PC (Steam)'),
        (t('Sortie', 'Release'), t('Accès anticipé, début 2027', 'Early Access, early 2027')),
        (t('Prix', 'Price'), t('Pas encore annoncé', 'Not announced yet')),
        (t('Langues', 'Languages'), '11 : ' + t(*LANGS) if c.lang == 'fr' else '11: ' + LANGS[1]),
        (t('Manette', 'Controller'), t('Oui (Xbox, PlayStation)', 'Yes (Xbox, PlayStation)')),
        (t('Moteur', 'Engine'), 'Unreal Engine'),
        (t('Page Steam', 'Steam page'), f'<a href="{c.steam("presse")}" target="_blank" rel="noopener">store.steampowered.com/app/5608870</a>'),
        (t('Contact', 'Contact'), MAIL),
    ]
    sheet = '<div class="spec rise"><h3>%s</h3><dl>%s</dl></div>' % (
        t('La fiche du jeu', 'Fact sheet'), ''.join(f'<dt>{k}</dt><dd>{v}</dd>' for k, v in rows))
    copies = [
        ('t1', t('En une phrase', 'In one sentence'),
         t("Smash Arena est un party game multijoueur en ligne où jusqu'à 12 joueurs s'affrontent dans 15 épreuves déjantées.",
           'Smash Arena is an online multiplayer party game where up to 12 players battle through 15 wild trials.')),
        ('t2', t('En quelques lignes', 'In a few lines'),
         t("Smash Arena est un party game multijoueur en ligne jusqu'à 12 joueurs, où tout est physique. Survivez à 15 épreuves, créez vos propres cartes dans l'éditeur et débloquez des tenues en jouant. Un seul repart avec la couronne.",
           'Smash Arena is an online multiplayer party game for up to 12 players, where everything is physics. Survive 15 trials, build your own maps in the editor, and unlock outfits by playing. Only one takes the crown.')),
        ('t3', t('Le studio', 'The studio'),
         t('Baguette Forge est un tout petit studio français de jeux vidéo, tenu par HugZ, développeur indépendant. Smash Arena est son premier jeu.',
           'Baguette Forge is a tiny French video game studio run by HugZ, an indie developer. Smash Arena is its first game.')),
    ]
    boxes = '\n        '.join(
        f'<div class="copybox rise"><h3>{h}<button type="button" class="copy" data-copy="{i}">{t("Copier", "Copy")}</button></h3><p id="{i}">{txt}</p></div>'
        for i, h, txt in copies)

    def asset(th, cls, name, info, f):
        return (f'<article class="asset rise"><div class="th {cls}"><img src="{c.m(th)}" loading="lazy" alt=""></div>'
                f'<div class="tx"><b>{name}</b><small>{info}</small>{dl(f if f.endswith(".mp4") else "kit/" + f)}</div></article>')
    ba = lambda l: 'bande-annonce-%s.mp4' % l
    assets = '\n      '.join([
        asset('bande-annonce.jpg', 'full', t('Bande-annonce, en français', 'Trailer, in French'), t('MP4, 720p, 1 min 05, avec le son', 'MP4, 720p, 1 min 05, with sound'), ba('fr')),
        asset('couronne.jpg', 'full', t('Bande-annonce, en anglais', 'Trailer, in English'), t('MP4, 720p, 1 min 05, avec le son', 'MP4, 720p, 1 min 05, with sound'), ba('en')),
        asset('logo-smash-arena.webp', '', t('Logo Smash Arena', 'Smash Arena logo'), t('PNG, fond transparent', 'PNG, transparent background'), 'smash-arena-logo.png'),
        asset('baguette-forge.webp', 'dark', t('Logo Baguette Forge', 'Baguette Forge logo'), 'PNG, 1672 × 941', 'baguette-forge-logo.png'),
        asset('capsule.jpg', 'full', t("L'affiche", 'Key art'), 'PNG, 1232 × 706', 'smash-arena-affiche.png'),
        asset('sa-large.webp', 'full', t("L'affiche large", 'Wide key art'), 'PNG, 3840 × 1240', 'smash-arena-art-large.png'),
    ] + [
        asset(f'captures/{f}-p.webp', 'full', t('Capture %d', 'Screenshot %d') % i, 'JPG, 1920 × 1080', 'smash-arena-capture-%02d.jpg' % i)
        for i, (f, _, _) in enumerate(SHOTS[:10], 1)])
    yt = SOCIAL[1][1]
    main = strip(f'''
<section class="phead on-dark" id="haut">
  <div class="wrap">
    <p class="eyebrow">{t('Presse et créateurs', 'Press and creators')}</p>
    <h1 class="out">{t('Tout pour parler de Smash Arena', 'Everything to talk about Smash Arena')}</h1>
    <p class="lead">{t('Les infos, les textes, les images. Sers-toi.', 'The facts, the texts, the images. Help yourself.')}</p>
  </div>
</section>

<section class="band b-light" id="fiche">
  <div class="wrap">
    {sh(t('Les infos', 'The facts'), t('Le jeu en bref', 'The game in brief'))}
    <div class="press">
      {sheet}
      <div class="copies">
        {boxes}
      </div>
    </div>
  </div>
</section>

<section class="band b-paper edge" id="images">
  <div class="wrap">
    {sh(t('Le kit presse', 'Press kit'), t('Images et logos', 'Images and logos'))}
    <div class="assets">
      {assets}
    </div>
    <p class="center">{dl('kit-presse-smash-arena.zip', t('Tout télécharger (.zip)', 'Download everything (.zip)')).replace('<a ', '<a class="brick" ')}</p>
    <p class="intro" style="margin:26px auto 0">{t('Dans le .zip : 20 captures, les logos et les affiches. Les autres vidéos sont sur', 'In the .zip: 20 screenshots, the logos and the key art. More videos on')} <a class="go-link" href="{yt}" target="_blank" rel="noopener">{t('la chaîne YouTube du jeu', "the game's YouTube channel")}</a>.</p>
  </div>
</section>

<section class="band b-blue edge on-dark" id="createurs">
  <div class="wrap">
    {sh(t('Le coin des créateurs', "Creators' corner"), t('Tu fais des vidéos ou du stream ?', 'Do you make videos or stream?'), out=True)}
    <div class="cards">
      <article class="card rise">{IC_CAM}<h3>{t('Filme, streame, monétise', 'Record, stream, monetise')}</h3><p>{t('Tu peux faire des vidéos et des lives de Smash Arena, et les monétiser. Pas besoin de demander.', 'You can make videos and live streams of Smash Arena, and monetise them. No need to ask.')}</p></article>
      <article class="card rise">{IC_KEY}<h3>{t('Demande une clé', 'Ask for a key')}</h3><p>{t('Tu veux tester le jeu pour ta chaîne ? Écris-nous avec le lien de ta chaîne.', 'Want to try the game for your channel? Write to us with a link to your channel.')}</p></article>
      <article class="card rise">{IC_CHAT}<h3>{t('Montre-nous ça', 'Show us')}</h3><p>{t('Poste ta vidéo sur le Discord : on adore regarder les chutes.', 'Post your video on Discord: we love watching the falls.')}</p><p class="go"><a href="{SOCIAL[0][1]}" target="_blank" rel="noopener">Discord</a></p></article>
    </div>
  </div>
</section>

<section class="band b-light edge" id="contact-presse">
  <div class="wrap">
    <div class="bigmail rise">
      <p class="eyebrow">{t('Contact presse', 'Press contact')}</p>
      <code id="mail-presse">{MAIL}</code>
      <div class="row"><button type="button" class="copy" data-copy="mail-presse">{t("Copier l'adresse", 'Copy the address')}</button></div>
      <p>{t('Article, vidéo, interview, clé : écris à cette adresse.', 'Article, video, interview, key: write to this address.')}</p>
    </div>
  </div>
</section>

{steam_band(c, 'presse-cadre')}''')
    return dict(
        title=t('Presse et créateurs · Smash Arena', 'Press and creators · Smash Arena'),
        desc=t('Le kit presse de Smash Arena : la fiche du jeu, des textes prêts à copier, les logos, les captures et le coin des créateurs.',
               'The Smash Arena press kit: fact sheet, ready-to-copy texts, logos, screenshots and the creators\' corner.'),
        main=main, hero=True)


# ---------------------------------------------------------------- la page contact

@page('contact')
def contact(c):
    t = c.t
    forums = 'https://steamcommunity.com/app/5608870/discussions/'
    discord = SOCIAL[0][1]
    press_link = c.path('press')
    mailto = f'<a class="brick" href="mailto:{MAIL}">{t("Écrire un mail", "Write an email")}</a>' if c.mode == 'site' else ''
    main = strip(f'''
<section class="phead sky" id="haut">
  <div class="wrap">
    <p class="eyebrow">Contact</p>
    <h1 class="out">{t('On se parle ?', "Let's talk")}</h1>
    <p class="lead">{t('Une question, un bug, une vidéo ? Voici où écrire.', 'A question, a bug, a video? Here is where to write.')}</p>
  </div>
</section>

<section class="band b-light" id="ou">
  <div class="wrap">
    <div class="cards">
      <article class="card rise">{IC_CHAT}<h3>{t('Tu joues', 'You play')}</h3><p>{t('Le plus rapide, c\'est le Discord. Tu peux aussi écrire sur les forums Steam du jeu.', 'Discord is the fastest way. You can also post on the game\'s Steam forums.')}</p><p class="go"><a href="{discord}" target="_blank" rel="noopener">Discord</a><a href="{forums}" target="_blank" rel="noopener">{t('Forums Steam', 'Steam forums')}</a></p></article>
      <article class="card rise">{IC_BUG}<h3>{t('Tu as trouvé un bug', 'You found a bug')}</h3><p>{t('Dis ce que tu faisais, et ajoute une capture si tu peux. Sur le Discord ou sur les forums Steam.', 'Say what you were doing, and add a screenshot if you can. On Discord or on the Steam forums.')}</p><p class="go"><a href="{discord}" target="_blank" rel="noopener">Discord</a><a href="{forums}" target="_blank" rel="noopener">{t('Forums Steam', 'Steam forums')}</a></p></article>
      <article class="card rise">{IC_CAM}<h3>{t('Presse et créateurs', 'Press and creators')}</h3><p>{t('Les infos, les images et les logos sont sur la page presse. Pour le reste, écris par mail.', 'Facts, images and logos are on the press page. For anything else, send an email.')}</p><p class="go">{('<a href="%s">%s</a>' % (press_link, t('Page presse', 'Press page'))) if press_link else ''}</p></article>
    </div>
  </div>
</section>

<section class="band b-paper edge" id="mail-band">
  <div class="wrap">
    <div class="bigmail rise">
      <p class="eyebrow">{t('Par mail', 'By email')}</p>
      <code id="mail-contact">{MAIL}</code>
      <div class="row"><button type="button" class="copy" data-copy="mail-contact">{t("Copier l'adresse", 'Copy the address')}</button>{mailto}</div>
      <p>{t("C'est HugZ qui lit et qui répond. Laisse-lui un peu de temps.", 'HugZ reads and answers every message. Please allow a little time.')}</p>
    </div>
  </div>
</section>

{follow_band(c)}''')
    return dict(
        title=t('Contact · Baguette Forge', 'Contact · Baguette Forge'),
        desc=t('Contacter Baguette Forge, le studio de Smash Arena : Discord, forums Steam et adresse mail.',
               'Contact Baguette Forge, the studio behind Smash Arena: Discord, Steam forums and email address.'),
        main=main, hero=True)


# ---------------------------------------------------------------- les pages légales (brouillons)

UNREAL = 'Smash Arena uses the Unreal® Engine. Unreal® is a trademark or registered trademark of Epic Games, Inc. in the United States of America and elsewhere. Unreal® Engine, Copyright 1998 – 2026, Epic Games, Inc. All rights reserved.'


def todo(c, fr='à compléter', en='to be completed'):
    return '<span class="todo">%s</span>' % c.t(fr, en)


def draft_note(c, fr, en):
    return '<p class="note"><span><b>%s</b> %s</span></p>' % (c.t('Brouillon.', 'Draft.'), c.t(fr, en))


@page('legal')
def legal(c):
    t = c.t
    td = todo(c)
    if EDITEUR == 'particulier':
        who = f'''<div class="prose">
      <h2>{t('Qui édite ce site', 'Who publishes this site')}</h2>
      <p>{t("Ce site est édité par HugZ, un particulier, à titre non professionnel. Baguette Forge n'est pas encore une entreprise, et ce site ne vend rien.",
            'This site is published by HugZ, a private individual, on a non-professional basis. Baguette Forge is not a registered business yet, and this site sells nothing.')}</p>
      <p>{t("Comme la loi le permet à un particulier (article 1-1 de la loi du 21 juin 2004), son nom et son adresse ne sont pas affichés ici.",
            'As French law allows for a private individual (article 1-1 of the law of 21 June 2004), their name and address are not shown here.')}</p>
      <p>{t('Pour lui écrire :', 'Contact:')} {MAIL}</p>'''
    else:
        who = f'''{draft_note(c, "Cette page sera complétée quand la micro-entreprise sera créée. Le site ne doit pas ouvrir au public avec des cases vides.",
                   'This page will be completed once the business is registered. The site must not open to the public with empty fields.')}
    <div class="prose">
      <h2>{t('Qui édite ce site', 'Who publishes this site')}</h2>
      <dl>
        <dt>{t('Éditeur', 'Publisher')}</dt><dd>{todo(c, 'prénom et nom', 'first and last name')}, {t('entrepreneur individuel (EI)', 'sole trader (EI, France)')}</dd>
        <dt>{t('Nom commercial', 'Trading name')}</dt><dd>Baguette Forge</dd>
        <dt>{t('Adresse', 'Address')}</dt><dd>{td}</dd>
        <dt>SIRET</dt><dd>{td}</dd>
        <dt>{t('Mail', 'Email')}</dt><dd>{MAIL}</dd>
        <dt>{t('Téléphone', 'Phone')}</dt><dd>{td}</dd>
        <dt>{t('Directeur de la publication', 'Publication director')}</dt><dd>{td}</dd>
      </dl>'''
    main = strip(f'''
<section class="phead slim on-dark" id="haut">
  <div class="wrap">
    <h1 class="out">{t('Mentions légales', 'Legal notice')}</h1>
  </div>
</section>

<section class="band b-paper">
  <div class="wrap">
    {who}
      <h2>{t('Qui héberge ce site', 'Who hosts this site')}</h2>
      <p>GitHub Pages, {t('un service de', 'a service of')} GitHub, Inc.</p>
      <p>88 Colin P. Kelly Jr. St., San Francisco, CA 94107, {t('États-Unis', 'United States')}</p>
      <p>{t('Site : github.com', 'Website: github.com')}</p>
      <h2>{t('À qui appartient le contenu', 'Who owns the content')}</h2>
      <p>{t("Smash Arena, Baguette Forge, leurs logos, leurs images et leurs textes appartiennent à Baguette Forge.", 'Smash Arena, Baguette Forge, their logos, images and texts belong to Baguette Forge.')}</p>
      <p>{t('Tu peux les utiliser pour parler du jeu : un article, une vidéo, un stream. Pour un autre usage, écris-nous.', 'You may use them to talk about the game: an article, a video, a stream. For any other use, write to us.')}</p>
      <h2>{t('Les marques', 'Trademarks')}</h2>
      <p>{t('Steam et le logo Steam sont des marques de Valve Corporation.', 'Steam and the Steam logo are trademarks of Valve Corporation.')}</p>
      <p lang="en">{UNREAL}</p>
      <p>{t('Les autres marques citées appartiennent à leurs propriétaires.', 'All other trademarks belong to their respective owners.')}</p>
      <h2>{t('Les liens vers d\'autres sites', 'Links to other sites')}</h2>
      <p>{t("Ce site contient des liens vers Steam, Discord, YouTube, TikTok et X. Baguette Forge n'est pas responsable de leur contenu.", 'This site links to Steam, Discord, YouTube, TikTok and X. Baguette Forge is not responsible for their content.')}</p>
    </div>
  </div>
</section>''')
    return dict(title=t('Mentions légales · Baguette Forge', 'Legal notice · Baguette Forge'),
                desc=t('Les mentions légales du site Baguette Forge.', 'Legal notice for the Baguette Forge website.'),
                main=main, hero=True)


@page('privacy')
def privacy(c):
    t = c.t
    td = todo(c)
    main = strip(f'''
<section class="phead slim on-dark" id="haut">
  <div class="wrap">
    <h1 class="out">{t('Vie privée', 'Privacy')}</h1>
  </div>
</section>

<section class="band b-paper">
  <div class="wrap">
    <div class="prose">
      <h2>{t('En bref', 'In short')}</h2>
      <p>{t('Ce site ne pose aucun cookie. Pas de pub, pas de pisteur, pas de compte à créer.', 'This site sets no cookies. No ads, no trackers, no account to create.')}</p>
      <p>{t('Les images, les vidéos et les polices viennent du site lui-même.', 'Images, videos and fonts are served by the site itself.')}</p>
      <h2>{t('Ce que le site compte', 'What the site counts')}</h2>
      <p>{t("Pour l'instant, le site ne compte pas ses visites.", 'For now, the site does not count its visits.')}</p>
      <p>{t("S'il le fait un jour, ce sera sans cookie, et sans te reconnaître d'une visite à l'autre. Cette page le dira.", 'If it does one day, it will be without cookies, and without recognising you from one visit to the next. This page will say so.')}</p>
      <h2>{t("Ce que garde l'hébergeur", 'What the host keeps')}</h2>
      <p>{t("Comme pour tout site, l'hébergeur enregistre des journaux techniques (adresse IP, date, page demandée). Ils servent à la sécurité.", 'As with any website, the host records technical logs (IP address, date, page requested). They are used for security.')}</p>
      <p>{t("L'hébergeur est GitHub Pages, un service de GitHub, Inc., aux États-Unis. Ces journaux peuvent donc être gardés là-bas.", 'The host is GitHub Pages, a service of GitHub, Inc., in the United States. These logs may therefore be kept there.')}</p>
      <h2>{t('Les boutons Steam', 'The Steam buttons')}</h2>
      <p>{t("Les liens vers Steam portent une petite étiquette (par exemple « utm_source=site »). Elle dit à Steam que la visite vient de ce site. Elle ne dit pas qui tu es.", 'Links to Steam carry a small tag (for example "utm_source=site"). It tells Steam the visit comes from this site. It does not say who you are.')}</p>
      <h2>{t('La bande-annonce', 'The trailer')}</h2>
      <p>{t("La vidéo YouTube ne se charge que si tu cliques dessus. Avant le clic, YouTube ne reçoit rien.", 'The YouTube video only loads if you click on it. Before the click, YouTube receives nothing.') if YOUTUBE else t("La bande-annonce est un fichier du site. Elle ne vient pas de YouTube.", 'The trailer is a file served by the site. It does not come from YouTube.')}</p>
      <h2>{t('Les autres sites', 'Other sites')}</h2>
      <p>{t("Steam, Discord, YouTube, TikTok et X ont leurs propres règles. Elles s'appliquent dès que tu cliques sur un lien vers eux.", 'Steam, Discord, YouTube, TikTok and X have their own rules. They apply as soon as you click a link to them.')}</p>
      <h2>{t('Si tu nous écris', 'If you write to us')}</h2>
      <p>{t("Ton adresse mail sert seulement à te répondre. Elle n'est ni vendue ni partagée.", 'Your email address is only used to reply to you. It is neither sold nor shared.')}</p>
      <h2>{t('Tes droits', 'Your rights')}</h2>
      <p>{t('Tu peux demander à voir, corriger ou effacer les données qui te concernent. Écris à', 'You can ask to see, correct or delete the data about you. Write to')} {MAIL}.</p>
      <p>{t('Tu peux aussi saisir la CNIL, sur cnil.fr.', 'You can also lodge a complaint with the French data protection authority (CNIL, cnil.fr).')}</p>
    </div>
  </div>
</section>''')
    return dict(title=t('Vie privée · Baguette Forge', 'Privacy · Baguette Forge'),
                desc=t('Comment le site Baguette Forge traite tes données : pas de cookie, pas de pub, pas de pisteur.',
                       'How the Baguette Forge website handles your data: no cookies, no ads, no trackers.'),
                main=main, hero=True)



# ---------------------------------------------------------------- la page perdue

def notfound(c):
    return dict(
        title='404 · Baguette Forge', desc='Cette page est tombée dans le vide. This page fell into the void.',
        hero=True, main=strip(f'''
<section class="void" id="haut">
  <div class="wrap">
    <span class="num" aria-hidden="true">404</span>
    <h1>Cette page est tombée dans le vide.</h1>
    <p lang="en">This page fell into the void.</p>
    <div class="cta-row" style="justify-content:center">
      <a class="brick" href="{c.path('home', 'fr')}">Retour à l'accueil</a>
      <a class="ghost" href="{c.path('home', 'en')}" lang="en">Back to home</a>
    </div>
  </div>
</section>'''))


# ---------------------------------------------------------------- l'assemblage

GAME_DESC = ("Smash Arena : un party game multijoueur en ligne jusqu'à 12 joueurs, où tout est physique. 15 épreuves, 1 seule couronne. Accès anticipé sur Steam, début 2027.",
             'Smash Arena: an online multiplayer party game for up to 12 players, where everything is physics. 15 trials, only 1 crown. Early Access on Steam, early 2027.')


def ld(c):
    """L'étiquette cachée pour les moteurs de recherche : qui est le studio, et que Smash Arena est un jeu vidéo."""
    studio = {'@type': 'Organization', '@id': DOMAIN + '/#studio', 'name': 'Baguette Forge', 'url': DOMAIN + '/',
              'logo': DOMAIN + '/media/icone-512.png', 'email': MAIL, 'sameAs': [u for _, u in SOCIAL]}
    site = {'@type': 'WebSite', '@id': DOMAIN + '/#site', 'name': 'Baguette Forge', 'url': DOMAIN + '/',
            'inLanguage': ['fr', 'en'], 'publisher': {'@id': studio['@id']}}
    graph = [studio, site]
    if c.key in ('home', 'game', 'press'):
        graph.append({
            '@type': 'VideoGame', '@id': DOMAIN + '/#smash-arena', 'name': 'Smash Arena',
            'url': DOMAIN + '/' + ('en/' if c.lang == 'en' else '') + FILES['game'][0],
            'description': c.t(*GAME_DESC), 'image': DOMAIN + '/media/partage.jpg',
            'genre': c.t(['Party game', 'Jeu multijoueur', 'Jeu de physique'], ['Party game', 'Multiplayer', 'Physics game']),
            'gamePlatform': 'PC', 'operatingSystem': 'Windows', 'applicationCategory': 'Game',
            'playMode': ['MultiPlayer', 'SinglePlayer'],
            'numberOfPlayers': {'@type': 'QuantitativeValue', 'minValue': 1, 'maxValue': 12},
            'inLanguage': c.lang, 'author': {'@id': studio['@id']}, 'publisher': {'@id': studio['@id']},
            'trailer': {'@type': 'VideoObject', 'name': c.t('Smash Arena, la bande-annonce', 'Smash Arena, the trailer'),
                        'description': c.t(*GAME_DESC), 'thumbnailUrl': DOMAIN + '/media/bande-annonce.jpg',
                        'uploadDate': '2026-12-30T12:00:00+01:00', 'duration': 'PT1M5S',
                        'contentUrl': DOMAIN + '/media/bande-annonce-%s.mp4' % c.lang},
            'sameAs': STEAM})
    data = json.dumps({'@context': 'https://schema.org', '@graph': graph}, ensure_ascii=False, separators=(',', ':'))
    return '<script type="application/ld+json">%s</script>' % data.replace('</', '<\\/')

def read(p):
    with open(os.path.join(ROOT, p), encoding='utf-8') as f:
        return f.read()


def write(p, s):
    p = os.path.join(ROOT, p)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'w', encoding='utf-8') as f:
        f.write(s)


def nbsp(s):
    """Le français met une espace avant : ; ? ! Elle ne doit pas partir seule à la ligne."""
    return re.sub(r'(?<=[\w»)>]) ([:;?!])(?=[\s<&"]|$)', '\u00a0\\1', s, flags=re.M)


def body(c, d):
    if c.lang == 'fr':
        d = dict(d, main=nbsp(d['main']))
    return '\n'.join([
        header(c, glass=d.get('hero', False)),
        '<main data-lang="%s">' % c.lang, d['main'], '</main>',
        footer(c), tail(c)])


def full_doc(c, d, css, js):
    """Une page complète. css/js : le texte à mettre dans la page (aperçu) ou None (vrai site : fichiers à part)."""
    url = lambda lang: DOMAIN + '/' + ('en/' if lang == 'en' else '') + ('' if c.key == 'home' else FILES[c.key][1 if lang == 'en' else 0])
    head = ['<!doctype html>', '<html lang="%s">' % c.lang, '<head>', '<meta charset="utf-8">',
            '<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">',
            '<title>%s</title>' % d['title'], '<meta name="description" content="%s">' % d['desc'].replace('"', '&quot;'),
            '<meta name="theme-color" content="#070D1C">']
    if c.key == '404' or (c.mode == 'site' and not OUVERT):
        head += ['<meta name="robots" content="noindex">']
    if c.mode == 'site' and c.key != '404':
        head += ['<link rel="canonical" href="%s">' % url(c.lang)]
        if (c.key, 'fr') in BUILT and (c.key, 'en') in BUILT:
            head += ['<link rel="alternate" hreflang="fr" href="%s">' % url('fr'),
                     '<link rel="alternate" hreflang="en" href="%s">' % url('en'),
                     '<link rel="alternate" hreflang="x-default" href="%s">' % url('en')]
        head += ['<meta property="og:type" content="website">', '<meta property="og:site_name" content="Baguette Forge">',
                 '<meta property="og:title" content="%s">' % d['title'],
                 '<meta property="og:description" content="%s">' % d['desc'].replace('"', '&quot;'),
                 '<meta property="og:url" content="%s">' % url(c.lang),
                 '<meta property="og:image" content="%s/media/partage.jpg">' % DOMAIN,
                 '<meta name="twitter:card" content="summary_large_image">',
                 '<link rel="icon" href="%sfavicon.ico" sizes="48x48">' % c.up,
                 '<link rel="icon" type="image/png" sizes="192x192" href="%smedia/icone-192.png">' % c.up,
                 '<link rel="apple-touch-icon" href="%smedia/icone-180.png">' % c.up,
                 ld(c)]
    if c.mode == 'site':     # le vrai site sert ses propres polices : rien ne part chez Google
        head += ['<link rel="preload" href="%sassets/fonts/lilita-one-latin.woff2" as="font" type="font/woff2" crossorigin>' % c.up,
                 '<link rel="preload" href="%sassets/fonts/nunito-latin.woff2" as="font" type="font/woff2" crossorigin>' % c.up,
                 '<link rel="stylesheet" href="%sassets/fonts.css">' % c.up]
    else:
        head += ['<link rel="preconnect" href="https://fonts.googleapis.com">',
                 '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>',
                 '<link rel="stylesheet" href="%s">' % FONTS]
    head += ['<style>\n%s</style>' % css] if css else ['<link rel="stylesheet" href="%sassets/site.css">' % c.up]
    head += ['</head>', '<body>']
    end = ['<script>\n%s</script>' % js] if js else ['<script src="%sassets/site.js" defer></script>' % c.up]
    return '\n'.join(head + [body(c, d)] + end + ['</body>', '</html>', ''])


def artifact_main(c, d, css, js):
    """La page principale de l'aperçu : sans <html>/<head>/<body>, tout dedans."""
    return '\n'.join([
        '<title>Accueil Baguette Forge</title>',
        '<meta name="claude:search" content="Aperçu privé du site du studio de jeux Baguette Forge : la page d\'accueil qui présente Smash Arena, un party game multijoueur en ligne, avec la bande-annonce, les épreuves, le Vestiaire et le lien Steam. Site de jeu vidéo coloré, en français et en anglais, avec les pages du jeu, du studio, de la presse et du contact.">',
        '<meta name="claude:viewport-fit-sides" content="cover">',
        '<link rel="stylesheet" href="%s">' % FONTS,
        '<style>\n%s</style>' % css, '', body(c, d), '', '<script>\n%s</script>' % js, ''])


def clean_out():
    """Vide docs/ sauf media/ (les images et les vidéos ne sont pas refaites)."""
    out = os.path.join(ROOT, OUT)
    os.makedirs(os.path.join(out, 'media'), exist_ok=True)
    for f in os.listdir(out):
        if f == 'media':
            continue
        p = os.path.join(out, f)
        shutil.rmtree(p) if os.path.isdir(p) else os.remove(p)


def press_zip():
    """Le kit presse en un seul fichier. Dates fixes : le zip ne change que si une image change."""
    kit = os.path.join(ROOT, OUT, 'media/kit')
    if not os.path.isdir(kit):
        return
    with zipfile.ZipFile(os.path.join(ROOT, OUT, 'media/kit-presse-smash-arena.zip'), 'w', zipfile.ZIP_STORED) as z:
        for f in sorted(os.listdir(kit)):
            info = zipfile.ZipInfo('kit-presse-smash-arena/' + f, date_time=(2026, 12, 30, 12, 0, 0))
            info.external_attr = 0o644 << 16
            with open(os.path.join(kit, f), 'rb') as src:
                z.writestr(info, src.read())


def build():
    css, js = read('src/site.css'), read('src/site.js')
    clean_out()
    shutil.rmtree(os.path.join(ROOT, 'apercu'), ignore_errors=True)
    made = []
    for key, fn in PAGES.items():
        for lang in ('fr', 'en'):
            if (key, lang) not in BUILT:
                continue
            f = ('en/' if lang == 'en' else '') + FILES[key][1 if lang == 'en' else 0]
            # le vrai site
            c = Ctx(key, lang, 'site')
            write(OUT + '/' + f, full_doc(c, fn(c), None, None))
            # l'aperçu
            c = Ctx(key, lang, 'apercu')
            d = fn(c)
            if key == 'home' and lang == 'fr':
                write('accueil-baguette-forge.html', artifact_main(c, d, css, js))
                f = 'accueil.html'
            write('apercu/' + f, full_doc(c, d, css, js))
            made.append(f)
    # la page perdue (une seule, dans les deux langues)
    c = Ctx('404', 'fr', 'site'); c.abs = True; c.up = '/'
    write(OUT + '/404.html', full_doc(c, notfound(c), None, None))
    c = Ctx('404', 'fr', 'apercu')
    write('apercu/404.html', full_doc(c, notfound(c), css, js)); made.append('404.html')
    os.symlink('../%s/media' % OUT, os.path.join(ROOT, 'apercu', 'media'))     # pour regarder l'aperçu en local
    # le vrai site : style, script, polices, kit presse, icône, plan du site
    write(OUT + '/assets/site.css', css)
    write(OUT + '/assets/site.js', js)
    write(OUT + '/assets/fonts.css', read('src/fonts/fonts.css'))
    os.makedirs(os.path.join(ROOT, OUT, 'assets/fonts'), exist_ok=True)
    for f in sorted(os.listdir(os.path.join(ROOT, 'src/fonts'))):
        if f.endswith('.woff2'):
            shutil.copy(os.path.join(ROOT, 'src/fonts', f), os.path.join(ROOT, OUT, 'assets/fonts', f))
    press_zip()
    shutil.copy(os.path.join(ROOT, 'src/favicon.ico'), os.path.join(ROOT, OUT, 'favicon.ico'))
    urls = []
    for key in PAGES:
        if key in ('legal', 'privacy'):
            continue
        for lang in ('fr', 'en'):
            if (key, lang) in BUILT:
                urls.append(DOMAIN + '/' + ('en/' if lang == 'en' else '') + ('' if key == 'home' else FILES[key][1 if lang == 'en' else 0]))
    write(OUT + '/sitemap.xml', '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
          + ''.join('  <url><loc>%s</loc></url>\n' % u for u in urls) + '</urlset>\n')
    write(OUT + '/robots.txt', 'User-agent: *\nAllow: /\n' + ('\nSitemap: %s/sitemap.xml\n' % DOMAIN if OUVERT else ''))
    # GitHub Pages : le nom de domaine du site, et « pas de Jekyll » (les fichiers sont servis tels quels)
    if DOMAINE_BRANCHE:
        write(OUT + '/CNAME', DOMAIN.split('//')[1] + '\n')
    write(OUT + '/.nojekyll', '')
    print('pages :', ' '.join(made))
    print('site  : %s/ (%s)' % (OUT, 'ouvert aux moteurs de recherche' if OUVERT else 'pas encore listé par les moteurs de recherche'))


if __name__ == '__main__':
    build()
