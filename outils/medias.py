#!/usr/bin/env python3
"""Refait les images et les extraits du site (docs/media/) à partir des médias du 30/12/2026.

  python3 outils/medias.py <dossier des sources> [noms à refaire...]

Le dossier des sources contient :
  ba.mp4        la bande-annonce anglaise, 1920x1080, 60 images par seconde (plans sans texte)
  1-epreuves.mp4, 2-soiree.mp4, 3-physique.mp4, 4-style.mp4   les images animées de Steam (960x540)
  balai-v.mp4   l'extrait vertical du Balai, sans texte (1080x1920)
  caps/         les 20 captures de la page Steam (1920x1080)

Chaque extrait est une liste de morceaux (source, début, fin[, vitesse]) : les coupes évitent les flous de passage.
"""
import os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from PIL import Image, ImageFilter

SRC = os.path.abspath(sys.argv[1])
SEULS = set(sys.argv[2:])
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'docs', 'media')

T, E, S, P, L, V = 'ba.mp4', '1-epreuves.mp4', '2-soiree.mp4', '3-physique.mp4', '4-style.mp4', 'balai-v.mp4'

# nom : (largeur, hauteur, crf, [morceaux])
CLIPS = {
    'hero-720': (1280, 720, 28, 'HERO'),
    'hero-480': (854, 480, 30, 'HERO'),
    # les 3 grands extraits de l'accueil, au carré
    'clip-verre': (600, 600, 26, [(T, 30.80, 32.32), (T, 32.46, 34.43)]),
    'clip-balai': (600, 600, 26, [(V, 0.02, 1.50), (V, 1.70, 2.15)]),
    'clip-feu': (600, 600, 26, [(T, 16.22, 16.96), (T, 17.02, 17.58), (E, 3.42, 4.12)]),
    # les bandes
    'soiree': (960, 540, 26, [(S, 0.02, 6.12)]),
    'physique': (960, 540, 27, [(P, 0.02, 0.88), (P, 1.06, 1.82), (P, 1.98, 2.32), (P, 2.94, 3.64), (P, 3.93, 4.64)]),
    'vestiaire': (960, 540, 25, [(L, 0.0, 6.2)]),
    'couronne': (960, 540, 26, [(T, 59.68, 62.04)]),
    # une carte par épreuve
    'ep/verre': (640, 320, 28, [(T, 32.46, 34.43)]),
    'ep/feu': (640, 320, 28, [(T, 16.22, 16.96), (T, 17.02, 17.58), (E, 3.42, 4.12)]),
    'ep/balai': (640, 320, 28, [(T, 10.52, 11.28), (V, 0.02, 1.50)]),
    'ep/tour': (640, 320, 28, [(T, 11.44, 12.10), (T, 26.08, 26.76), (E, 2.62, 3.24)]),
    'ep/parcours': (640, 320, 28, [(T, 5.36, 6.50), (T, 7.66, 8.36), (T, 22.32, 23.04)]),
    'ep/demenageurs': (640, 320, 28, [(P, 0.02, 0.88), (P, 3.93, 4.64)]),
    'ep/loup': (640, 320, 28, [(T, 2.00, 3.26), (T, 21.36, 22.10)]),
    'ep/couleurs': (640, 320, 28, [(T, 9.62, 10.32), (T, 28.02, 28.76), (T, 42.54, 42.94)]),
    'ep/bascule': (640, 320, 28, [(T, 8.60, 8.95), (T, 9.02, 9.30), (T, 41.12, 41.54), (T, 23.26, 23.58)]),
    'ep/millefeuille': (640, 320, 28, [(T, 45.46, 46.72), (T, 14.28, 14.92)]),
    'ep/balance': (640, 320, 28, [(T, 37.38, 38.12), (T, 12.44, 13.08)]),
    'ep/archipel': (640, 320, 28, [(P, 1.06, 1.82), (T, 40.64, 41.06), (T, 29.40, 29.62)]),
    'ep/pont': (640, 320, 28, [(T, 0.03, 0.92), (T, 6.76, 7.52), (T, 24.22, 24.98)]),
    'ep/chantier': (640, 320, 28, [(T, 27.06, 27.74, 0.5)]),
    'ep/chute': (640, 320, 28, [(T, 43.60, 44.28), (T, 44.54, 45.22), (T, 38.77, 39.15)]),
    # les 3 finales
    'ep/duel': (640, 320, 28, [(T, 52.96, 53.74), (T, 53.98, 54.50)]),
    'ep/bombe': (640, 320, 28, [(T, 54.66, 55.68), (T, 55.86, 57.40)]),
    'ep/danse': (640, 320, 28, [(T, 49.66, 50.34), (T, 50.66, 51.36), (T, 51.60, 51.88)]),
}
HERO = [(T, 2.00, 3.26), (T, 32.46, 34.43), (T, 7.66, 8.36), (T, 44.54, 45.22), (T, 45.46, 46.72), (T, 57.88, 59.32)]

# la hauteur du cadre (0 = tout en haut, 1 = tout en bas) quand on coupe plus large ou plus carré que la source
HAUT = {V: 0.66}
IMAGE = {'ep/couleurs': 0.9, 'ep/duel': 0.35, 'soiree': 5.2, 'ep/bombe': 0.5, 'ep/danse': 0.4}     # l'instant de l'image fixe


def clip(nom):
    w, h, crf, parts = CLIPS[nom]
    parts = HERO if parts == 'HERO' else parts
    cmd, fil = ['ffmpeg', '-v', 'error', '-y'], []
    for i, p in enumerate(parts):
        src, a, b = p[:3]
        v = p[3] if len(p) > 3 else 1
        cmd += ['-ss', '%.3f' % a, '-t', '%.3f' % (b - a), '-i', os.path.join(SRC, src)]
        r, y = w / h, HAUT.get(src, 0.5)
        fil.append(f"[{i}:v]setpts=(PTS-STARTPTS)/{v},fps=30,crop='min(iw,ih*{r:.5f})':'min(ih,iw/{r:.5f})':'(iw-ow)/2':'(ih-oh)*{y}',"
                   f"scale={w}:{h}:flags=lanczos,setsar=1,format=yuv420p[v{i}]")
    fil.append(''.join(f'[v{i}]' for i in range(len(parts))) + f'concat=n={len(parts)}:v=1:a=0[o]')
    out = os.path.join(OUT, nom + '.mp4')
    os.makedirs(os.path.dirname(out), exist_ok=True)
    cmd += ['-filter_complex', ';'.join(fil), '-map', '[o]', '-an', '-map_metadata', '-1', '-c:v', 'libx264', '-preset', 'slow',
            '-crf', str(crf), '-profile:v', 'high', '-movflags', '+faststart', '-threads', '2', out]
    subprocess.run(cmd, check=True)
    # l'image fixe : tirée de l'extrait, pour que la vidéo prenne le relais sans saut
    img = 'hero-poster.jpg' if nom == 'hero-720' else None if nom == 'hero-480' else nom + ('.webp' if nom.startswith('ep/') else '.jpg')
    if img:
        tmp = out + '.png'
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', str(IMAGE.get(nom, 0)), '-i', out, '-frames:v', '1', tmp], check=True)
        Image.open(tmp).convert('RGB').save(os.path.join(OUT, img), quality=82, **({'method': 6} if img.endswith('webp') else {'progressive': True, 'optimize': True}))
        os.remove(tmp)
    return nom, os.path.getsize(out)


# ---- les images fixes

# l'ordre du site : les 12 premières sont montrées dans la page, les 20 sont dans le kit presse
ORDRE = ['traversee', 'loup', 'pont-de-verre', 'demenageurs', 'balai', 'salon-12-joueurs', 'finale-bombe', 'feu-rouge', 'parcours', 'vestiaire',
         'finale-danse', 'podium', 'bascule', 'damier', 'tour', 'mille-feuille', 'archipel', 'balance', 'finale-duel', 'chantier']
# les cartes d'épreuves : la capture Steam (cadrage : hauteur du haut du cadre, de 0 à 1). Le reste garde l'image de l'extrait.
CARTES = {'verre': ('pont-de-verre', .8), 'feu': ('feu-rouge', .6), 'balai': ('balai', .55), 'tour': ('tour', .3), 'parcours': ('parcours', .6),
          'demenageurs': ('demenageurs', .6), 'loup': ('loup', .55), 'couleurs': ('damier', .6), 'bascule': ('bascule', .8),
          'millefeuille': ('mille-feuille', 1), 'balance': ('balance', .9), 'archipel': ('archipel', .6), 'pont': ('traversee', .4),
          'chantier': ('chantier', .5), 'duel': ('finale-duel', .8), 'bombe': ('finale-bombe', .6), 'danse': ('finale-danse', .5)}


def capture(cle):
    f = [x for x in os.listdir(os.path.join(SRC, 'caps')) if x[3:] == cle + '.jpg'][0]
    return Image.open(os.path.join(SRC, 'caps', f)).convert('RGB')


def images():
    for d in ('captures', 'kit', 'ep'):
        os.makedirs(os.path.join(OUT, d), exist_ok=True)
    for i, cle in enumerate(ORDRE, 1):
        im = capture(cle)
        im.save(os.path.join(OUT, 'kit', 'smash-arena-capture-%02d.jpg' % i), quality=90, optimize=True, progressive=True)
        if i <= 12:
            nom = os.path.join(OUT, 'captures', '%02d-%s' % (i, cle))
            im.resize((1600, 900), Image.LANCZOS).save(nom + '.webp', quality=84, method=6)
            im.resize((720, 405), Image.LANCZOS).save(nom + '-p.webp', quality=80, method=6)
    for k, (cle, y) in CARTES.items():
        im = capture(cle)
        haut = round((1080 - 960) * y)
        im.crop((0, haut, 1920, haut + 960)).resize((640, 320), Image.LANCZOS).filter(ImageFilter.UnsharpMask(.6, 40, 0)).save(
            os.path.join(OUT, 'ep', k + '.webp'), quality=82, method=6)
    capture('finale-bombe').resize((1280, 720), Image.LANCZOS).save(os.path.join(OUT, 'bande-annonce.jpg'), quality=84, optimize=True, progressive=True)
    # les 12 du salon, l'écran entier
    capture('salon-12-joueurs').resize((1200, 675), Image.LANCZOS).save(
        os.path.join(OUT, 'douze.jpg'), quality=84, optimize=True, progressive=True)


if __name__ == '__main__':
    noms = [n for n in CLIPS if not SEULS or n in SEULS]
    with ThreadPoolExecutor(3) as ex:
        for nom, poids in ex.map(clip, noms):
            print('%-18s %5d Ko' % (nom, poids // 1024))
    if not SEULS or 'images' in SEULS:
        images()
        print('images ok')
