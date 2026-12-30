# Site Baguette Forge

Le site de Baguette Forge, le studio de Smash Arena : https://baguetteforge.com

## Comment c'est rangé

- `docs/` : le vrai site. GitHub Pages sert ce dossier tel quel (pages FR à la racine, pages EN dans `en/`).
- `docs/media/` : les images et les vidéos. Elles vivent seulement ici.
- `build.py` : tous les textes, en français et en anglais, une fonction par page.
- `src/` : le style (`site.css`), le script (`site.js`), les polices et l'icône.
- `outils/medias.py` : découpe les extraits, les cartes des épreuves, les captures et le dossier de presse à partir des vidéos et des images sources (elles ne sont pas dans le dépôt).
- `outils/verif.js` : vérifie toutes les pages sur ordi et téléphone. Lancer d'abord `python3 -m http.server 8765 -d docs`, puis `node outils/verif.js`.
- `outils/shot.js` : fait les captures des pages, ordi et téléphone.

## Changer le site

1. Changer un texte dans `build.py`, ou le style dans `src/`.
2. Lancer `python3 build.py`. Il refait `docs/` (sauf `docs/media/`).
3. Envoyer le tout sur la branche `main`. Le site se met à jour en une ou deux minutes.

`build.py` fabrique aussi `apercu/` et `accueil-baguette-forge.html`. Ce sont les pages de l'aperçu privé, elles ne partent pas sur GitHub.

## Réglages dans build.py

- `OUVERT` : `False` tant que le site n'est pas ouvert au public (les moteurs de recherche ne le listent pas). `True` le jour de l'ouverture.
- `DOMAINE_BRANCHE` : `True` écrit `docs/CNAME`. GitHub Pages sert alors le site sur le nom de domaine.
- `EDITEUR` : `'particulier'` (page légale sans nom affiché) ou `'entreprise'` (mentions complètes, à remplir dans la fonction `legal`).
- `CAMPAIGN` : l'étiquette des liens Steam (`utm_campaign`).
- `YOUTUBE` : vide tant que la bande-annonce est un fichier du site (`bande-annonce-fr.mp4` et `-en.mp4`, avec le son, et une version légère `-480` pour les téléphones).
- `DOMAIN` : le nom de domaine.

## À faire plus tard

- Quand la micro-entreprise existe : `EDITEUR = 'entreprise'`, puis remplir nom, adresse, SIRET, téléphone et directeur de la publication.
- Si le site compte un jour ses visites : un outil sans cookie, et le dire sur la page Vie privée.

## Droits

Les textes, les images, les vidéos et les logos de ce dépôt appartiennent à Baguette Forge. Tous droits réservés.
