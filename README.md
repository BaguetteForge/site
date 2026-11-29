# Site Baguette Forge

Le site de Baguette Forge, le studio de Smash Arena : https://baguetteforge.com

## Comment c'est rangé

- `docs/` : le vrai site. GitHub Pages sert ce dossier tel quel (pages FR à la racine, pages EN dans `en/`).
- `docs/media/` : les images et les vidéos. Elles vivent seulement ici.
- `build.py` : tous les textes, en français et en anglais, une fonction par page.
- `src/` : le style (`site.css`), le script (`site.js`), les polices et l'icône.
- `outils/` : les scripts de vérification (captures ordi et téléphone avec Playwright).

## Changer le site

1. Changer un texte dans `build.py`, ou le style dans `src/`.
2. Lancer `python3 build.py`. Il refait `docs/` (sauf `docs/media/`).
3. Envoyer le tout sur la branche `main`. Le site se met à jour en une ou deux minutes.

`build.py` fabrique aussi `apercu/` et `accueil-baguette-forge.html`. Ce sont les pages de l'aperçu privé, elles ne partent pas sur GitHub.

## Réglages dans build.py

- `OUVERT` : `False` tant que le site n'est pas ouvert au public (les moteurs de recherche ne le listent pas). `True` le jour de l'ouverture.
- `CAMPAIGN` : l'étiquette des liens Steam (`utm_campaign`).
- `DOMAIN` : le nom de domaine.
- `DOMAINE_BRANCHE` : `True` écrit `docs/CNAME`. GitHub Pages sert alors le site sur le nom de domaine.

## À faire avant l'ouverture

- Mentions légales : nom, adresse, SIRET, téléphone, directeur de la publication.
- Vie privée : l'outil de comptage sans cookie.
- Bande-annonce : la vidéo YouTube au clic, à la place du fichier local.
- Le vrai nom de campagne Steam, puis `OUVERT = True`.

## Droits

Les textes, les images, les vidéos et les logos de ce dépôt appartiennent à Baguette Forge. Tous droits réservés.
