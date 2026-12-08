# Mise en page cartographique — QGIS plugin

Builds an A4 print layout, portrait or landscape, whose **legend contains only
the layers checked in the Layers panel**, and fills in the title, sources, date,
format and scale blocks for you.

Compatible with QGIS 3.22 and QGIS 4. Interface in French.

## Why

A print layout takes the same twenty minutes every time: a map frame, a legend,
a title, a sources block, the date, the scale, a logo, all aligned on the page.
QGIS can save a template, but a template does not know today's layers: its
legend shows what it showed last time and has to be redone by hand.

## What it does

A Processing algorithm (*Processing ▸ Toolbox ▸ Mise en page*) creates the layout
and opens it in the layout designer:

- **Legend** — only the vector layers currently checked, in their display order
  and with their real symbology. Unchecking a group removes its layers, as on
  the map. The legend sits below the map, to its right, or inside it.
- **Blocks** — title, subtitle, sources, date, format and scale, logo and an
  accent rule in the colour of your choice.
- **Live scale** — the scale in the footer (« A4 paysage — 1/25 000 ») is a QGIS
  expression: it follows the map when you zoom in the designer.
- **Scale bar and north arrow** — placed outside the map frame, so they stay
  readable over aerial imagery.
- **Sources** — the block names the basemap only (checked raster layers): the
  rights stored in its metadata, otherwise its file name, otherwise the layer
  name. Vector sources are added by hand. Connection strings (PostgreSQL, WMS)
  are never printed: they may contain credentials.

Everything stays movable in the designer. Nothing is exported, no layer is
modified, and an existing layout with the same name is never overwritten.

## Parameters

| Parameter | Meaning |
|---|---|
| Format | A4 portrait or A4 landscape |
| Titre / Sous-titre | Title and optional subtitle |
| Étendue de la carte | Map extent (empty = the extent of the checked layers) |
| Place de la légende | Below the map, to the right, or inside the map |
| Sources | Sources text (empty = taken from the checked basemap) |
| Date | Date shown in the footer (empty = today) |
| Logo | Optional PNG, JPG or SVG image |
| Couleur d'accent | Colour of the accent rule |
| Barre d'échelle / Flèche du nord | Show them or not |
| Nom de la mise en page | Layout name (empty = the title) |

## Installation

**From QGIS** — Plugins ▸ Manage and Install Plugins ▸ search
« Mise en page cartographique » (once published).

**From this repository** — download the `mise_en_page` folder, zip it, then
Plugins ▸ Install from ZIP.

## Tests

`banc_mise_en_page.py` checks, **outside QGIS**, the rules that need judgement:
which layers count as checked (including inherited group visibility), their
order, the content of the sources block and the scale text.

    python3 banc_mise_en_page.py

Placing items on the page can only be checked inside QGIS.

## Licence

GPL v2 or later — see [LICENSE](LICENSE).

---

## En français

Crée une mise en page A4, portrait ou paysage, dont **la légende ne contient que
les couches vecteur cochées**, dans leur ordre d'affichage et avec leur
symbologie réelle. L'extension remplit aussi les blocs : titre, sous-titre,
sources, date, format et échelle, logo, filet de couleur. L'échelle du pied de
page suit le zoom de la carte. La barre d'échelle et la flèche du nord sont
posées hors du cadre, pour rester lisibles sur une photo aérienne.

Elle n'exporte rien, ne modifie aucune couche et n'écrase jamais une mise en
page existante.

Auteure : Valérie Texier — [naturellement vôtre](https://naturellementvotre.eco/plugin-qgis/#mise-en-page)
