# -*- coding: utf-8 -*-
"""
Les couches cochées, et le texte des sources — sans aucun import QGIS.

Copyright (C) 2026 Valérie Texier — GPL v2 ou ultérieure, voir LICENSE.

POURQUOI CE FICHIER NE CONNAÎT PAS QGIS
    Tout ce qui demande un jugement est ici, et rien d'autre : quelles couches
    la coche retient, dans quel ordre, et ce qu'on écrit dans le bloc
    « sources ». Ces règles s'essaient donc hors de QGIS, avec de fausses
    couches (voir banc_mise_en_page.py), alors qu'un algorithme Processing ne
    s'essaie qu'à la main, dans QGIS, à chaque correction.
"""
import os


# ----------------------------------------------------------------------
# LA COCHE
# ----------------------------------------------------------------------
def cochee(noeud):
    """Vrai si ce nœud est coché ET que toute sa lignée l'est.

    ATTENTION, c'est le piège de cette fonction : isVisible() ne répond que
    pour le nœud lui-même. Décocher un GROUPE laisse ses couches « visibles »
    au sens de cette méthode, alors qu'elles ont disparu de la carte. On
    remonte donc jusqu'à la racine.
    """
    courant = noeud
    while courant is not None:
        if not courant.isVisible():
            return False
        courant = courant.parent()
    return True


def couches_cochees(racine):
    """Les couches cochées, dans l'ordre du panneau des couches.

    Cet ordre (du haut vers le bas) est celui qu'on attend dans une légende.
    Une couche cassée ou pas encore chargée est ignorée : layer() renvoie
    alors None, et il n'y a rien à mettre dans une légende.
    """
    retenues = []
    for noeud in noeuds_de_couche(racine):
        couche = noeud.layer()
        if couche is not None and cochee(noeud):
            retenues.append(couche)
    return retenues


def noeuds_de_couche(noeud):
    """Les nœuds de couche, groupes traversés, dans l'ordre d'affichage."""
    for enfant in noeud.children():
        if hasattr(enfant, "layer"):
            yield enfant
        else:
            for petit in noeuds_de_couche(enfant):
                yield petit


# ----------------------------------------------------------------------
# LE BLOC « SOURCES »
# ----------------------------------------------------------------------
def texte_sources(couches, separateur=" · "):
    """Le bloc « sources », composé de ce que les couches DÉCLARENT.

    Pour chaque couche, dans l'ordre : les droits inscrits dans ses
    métadonnées (Propriétés → Métadonnées → Droits), sinon le nom de son
    fichier, sans chemin ni paramètres. Les doublons tombent et l'ordre est
    gardé : deux couches tirées du même GeoPackage ne l'écrivent qu'une fois.

    AUCUNE SOURCE N'EST INVENTÉE. Une couche qui ne déclare rien et n'a pas de
    fichier — une couche mémoire, un flux sans nom — est simplement omise, et
    le bloc se complète à la main. Écrire « source inconnue » serait pire que
    de ne rien écrire sur une carte qui sort du bureau.
    """
    vus, sortie = set(), []
    for couche in couches:
        mention = mention_de(couche)
        if mention and mention not in vus:
            vus.add(mention)
            sortie.append(mention)
    return separateur.join(sortie)


def est_raster(couche):
    """Vrai pour une couche raster (image, fond de carte en ligne…)."""
    return hasattr(couche, "bandCount")


def est_vecteur(couche):
    """Vrai pour une couche vecteur (points, lignes, polygones)."""
    return hasattr(couche, "geometryType") and not est_raster(couche)


def texte_sources_fond(couches, separateur=" · "):
    """Le bloc « sources » réduit aux FONDS DE CARTE (couches raster).

    03/12/2026 — « Sources ne garder que le raster fond de carte, le reste est
    mis à la main. » Pour un fond en ligne sans droits déclarés ni fichier
    (Google Satellite, OSM…), le nom de la couche fait la mention : c'est ce
    que la cartographe a sous les yeux dans le panneau des couches.
    """
    vus, sortie = set(), []
    for couche in couches:
        if not est_raster(couche):
            continue
        mention = mention_de(couche) or (couche.name() if hasattr(couche, "name") else "")
        if mention and mention not in vus:
            vus.add(mention)
            sortie.append(mention)
    return separateur.join(sortie)


def mention_de(couche):
    """Ce qu'une couche permet d'écrire : ses droits, sinon son fichier."""
    metadonnees = couche.metadata() if hasattr(couche, "metadata") else None
    if metadonnees is not None and hasattr(metadonnees, "rights"):
        droits = [d.strip() for d in metadonnees.rights() if d and d.strip()]
        if droits:
            return droits[0]
    source = couche.source() if hasattr(couche, "source") else ""
    return nom_de_fichier(source)


def nom_de_fichier(source):
    """Nom lisible d'une source de données, sans chemin ni paramètres.

        /T/SOURCES/habitats.gpkg|layername=zones  ->  habitats.gpkg
        dbname='base' host=serveur table="t"      ->  (rien)

    Une chaîne de connexion ou une requête ne donne pas de nom de fichier : on
    renvoie une chaîne vide plutôt qu'un morceau de connexion, qui n'a rien à
    faire dans un bloc imprimé — et qui peut porter un identifiant.
    """
    if not source:
        return ""
    premier = source.split("|")[0].strip()
    if "=" in premier or "?" in premier:
        return ""
    base = os.path.basename(premier)
    return base if os.path.splitext(base)[1] else ""


# ----------------------------------------------------------------------
# LE BLOC « FORMAT »
# ----------------------------------------------------------------------
def groupes_de_trois(chiffres):
    """« 25000 » -> « 25 000 », par espaces fines insécables."""
    morceaux = []
    while chiffres:
        morceaux.insert(0, chiffres[-3:])
        chiffres = chiffres[:-3]
    return " ".join(morceaux)


def texte_format(nom_format, echelle=None):
    """« A4 paysage — 1/25 000 ». Sans échelle connue, le format seul."""
    if not echelle or echelle <= 0:
        return nom_format
    return "%s — 1/%s" % (nom_format, groupes_de_trois(str(int(round(echelle)))))


# Fournisseurs de fonds en ligne : leur étendue est celle du monde.
FOURNISSEURS_DU_WEB = {"wms", "wmts", "xyz", "arcgismapserver", "arcgisfeatureserver",
                       "wcs", "wfs", "xyzvectortiles", "arcgisvectortileservice",
                       "vectortile", "mbtilesvectortiles"}


def couche_du_web(couche):
    """Vrai pour un fond ou un flux en ligne (Google, OSM, WMS…)."""
    try:
        fournisseur = (couche.providerType() or "").lower()
    except AttributeError:
        fournisseur = ""
    if fournisseur in FOURNISSEURS_DU_WEB:
        return True
    source = ""
    try:
        source = (couche.source() or "").lower()
    except AttributeError:
        pass
    return "type=xyz" in source or source.startswith(("http://", "https://"))
