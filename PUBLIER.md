# Publier « Mise en page cartographique » — étapes

## 0. Vérifié
Essayée dans QGIS le 08/12/2026 : l'échelle suit le zoom. La fiche n'est
plus marquée expérimentale, et `mise_en_page_1.0.5.zip` est à jour.

## 1. GitHub
1. Sur github.com, compte texaverie13 : **New repository**, nom exact
   `qgis-mise-en-page` (c'est celui inscrit dans metadata.txt), public,
   **sans** README, licence ni .gitignore (ils sont fournis).
2. Description du dépôt (champ « About ») :
   Builds a QGIS print layout whose legend contains only the checked layers, and fills in the title, sources, date, format and scale blocks.
   Topics : qgis, qgis-plugin, print-layout, cartography, legend
3. Déposer le contenu de ce dossier, dans le Terminal :
       cd ~/naturellement-votre/07_QGIS/PLUGIN_QGIS/depot-github-mise-en-page
       git init
       git add .
       git commit -m "Version 1.0.5"
       git branch -M main
       git remote add origin https://github.com/texaverie13/qgis-mise-en-page.git
       git push -u origin main
   (ou « uploading an existing file » en glissant les fichiers et le dossier
   `mise_en_page/`, sans PUBLIER.md).
4. Onglet **Issues** : vérifier qu'il est activé (c'est le « tracker » de la fiche).

## 2. plugins.qgis.org
1. Se connecter avec le compte OSGeo.
2. https://plugins.qgis.org/plugins/add/ → téléverser **mise_en_page_1.0.5.zip**
   (celui du dossier PLUGIN_QGIS : il ne contient ni __pycache__ ni .DS_Store).
3. La fiche se remplit depuis metadata.txt (description et about en anglais).
4. Attendre l'approbation. L'adresse sera alors
   https://plugins.qgis.org/plugins/mise_en_page/
