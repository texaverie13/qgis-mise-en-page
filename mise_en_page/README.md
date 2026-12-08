# Mise en page cartographique — extension QGIS

Crée une mise en page A4, portrait ou paysage, dont **la légende ne contient
que les couches vecteur cochées** dans le panneau des couches, dans leur ordre
d'affichage et avec leur symbologie réelle. Décocher un groupe retire ses
couches, comme sur la carte.

L'extension remplit aussi les blocs : titre, sous-titre, sources, date, format
et échelle, logo, filet de couleur. La barre d'échelle et la flèche du nord
sont posées hors du cadre, pour rester lisibles sur une photo aérienne : en
bas à droite au-dessus du pied quand la légende est dessous, en bas de la
colonne de légende quand elle est à droite.

## Ce qu'elle ne fait pas

- elle n'exporte rien : la planche s'ouvre dans le composeur, où tout reste
  déplaçable ;
- elle ne modifie aucune couche ;
- elle n'écrase jamais une mise en page existante : si le nom est pris, elle
  refuse et le dit.

## Le bloc « sources »

Il ne cite que le **fond de carte** : les couches raster cochées (photo
aérienne, Google Satellite, OSM, image géoréférencée). Pour chacune : les
droits inscrits dans ses métadonnées (Propriétés → Métadonnées → Droits),
sinon le nom de son fichier, sinon le nom de la couche. Les sources des
données vecteur se complètent à la main, dans le champ « Sources » ou dans le
composeur.

Une chaîne de connexion (PostgreSQL, WMS) ne donne jamais de mention : elle
peut porter un identifiant, et n'a rien à faire sur une carte imprimée.

## Installation

Extensions → Installer/Gérer les extensions → Installer depuis un ZIP.

## Essais

`banc_mise_en_page.py`, à la racine du dépôt, vérifie **hors QGIS** les règles
qui demandent un jugement : la coche (y compris l'héritage des groupes),
l'ordre, et la composition du bloc « sources ».

    python3 banc_mise_en_page.py

Tout ce qui tient à QGIS lui-même — la pose des éléments sur la page — ne
s'essaie que dans QGIS.

## Licence

GPL v2 ou ultérieure, voir LICENSE.
