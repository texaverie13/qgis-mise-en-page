# -*- coding: utf-8 -*-
"""
Banc d'essai de mise_en_page/couches.py — SANS QGIS.

    python3 banc_mise_en_page.py

Même principe que moteur/_bancs/banc_srce.py : de fausses couches et un faux
arbre des couches, pour vérifier les règles qui demandent un jugement. Ce
banc ne dit rien de la mise en page elle-même (il faut QGIS pour ça) : il
vérifie la coche, l'ordre, et le bloc « sources ».
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "mise_en_page"))
import couches as c                                           # noqa: E402


class FaussesMetadonnees:
    def __init__(self, droits):
        self._droits = droits

    def rights(self):
        return list(self._droits)


class FausseCouche:
    def __init__(self, nom, source="", droits=()):
        self._nom, self._source, self._droits = nom, source, droits

    def name(self):
        return self._nom

    def source(self):
        return self._source

    def metadata(self):
        return FaussesMetadonnees(self._droits)


class Noeud:
    """Nœud d'arbre : un groupe si 'couche' est None, sinon une couche."""
    def __init__(self, visible=True, couche=None, enfants=()):
        self._visible, self._couche = visible, couche
        self._enfants, self._parent = list(enfants), None
        for e in self._enfants:
            e._parent = self

    def isVisible(self):                                       # noqa: N802
        return self._visible

    def parent(self):
        return self._parent

    def children(self):                                        # noqa: N802
        return list(self._enfants)


class NoeudCouche(Noeud):
    def layer(self):
        return self._couche


ECHECS = []


def verifier(intitule, obtenu, attendu):
    bon = obtenu == attendu
    print("  %-62s %s" % (intitule, "ok" if bon else "ÉCHEC"))
    if not bon:
        print("        obtenu  : %r\n        attendu : %r" % (obtenu, attendu))
        ECHECS.append(intitule)


print("1. LA COCHE, ET L'ORDRE")
a = FausseCouche("Habitats", "/T/SOURCES/habitats.gpkg|layername=zones")
b = FausseCouche("Observations", "/T/SOURCES/obs.gpkg")
d = FausseCouche("Emprise", "/T/SOURCES/emprise.shp")
racine = Noeud(enfants=[NoeudCouche(True, a), NoeudCouche(False, b), NoeudCouche(True, d)])
verifier("une couche décochée sort", [x.name() for x in c.couches_cochees(racine)],
         ["Habitats", "Emprise"])

groupe = Noeud(False, enfants=[NoeudCouche(True, a), NoeudCouche(True, b)])
racine = Noeud(enfants=[groupe, NoeudCouche(True, d)])
verifier("un GROUPE décoché emporte ses couches cochées",
         [x.name() for x in c.couches_cochees(racine)], ["Emprise"])

interne = Noeud(True, enfants=[NoeudCouche(True, a)])
externe = Noeud(False, enfants=[interne])
verifier("groupe imbriqué : le décochage du grand-parent compte",
         [x.name() for x in c.couches_cochees(Noeud(enfants=[externe]))], [])

racine = Noeud(enfants=[NoeudCouche(True, None), NoeudCouche(True, a)])
verifier("une couche cassée (layer() = None) est ignorée",
         [x.name() for x in c.couches_cochees(racine)], ["Habitats"])

groupe = Noeud(True, enfants=[NoeudCouche(True, b)])
racine = Noeud(enfants=[NoeudCouche(True, a), groupe, NoeudCouche(True, d)])
verifier("l'ordre du panneau est conservé, groupes traversés",
         [x.name() for x in c.couches_cochees(racine)], ["Habitats", "Observations", "Emprise"])

print("\n2. LE NOM DE FICHIER")
verifier("GeoPackage avec layername", c.nom_de_fichier("/T/habitats.gpkg|layername=z"), "habitats.gpkg")
verifier("shapefile", c.nom_de_fichier("/T/SOURCES/emprise.shp"), "emprise.shp")
verifier("connexion PostgreSQL -> rien",
         c.nom_de_fichier("dbname='base' host=serveur table=\"public\".\"t\""), "")
verifier("flux WMS -> rien",
         c.nom_de_fichier("crs=EPSG:2154&format=image/png&url=https://data.geopf.fr/wms"), "")
verifier("couche mémoire -> rien", c.nom_de_fichier("memory?geometry=Point"), "")
verifier("source vide -> rien", c.nom_de_fichier(""), "")

print("\n3. LE BLOC SOURCES")
ign = FausseCouche("Communes", "/T/communes.gpkg", droits=["IGN — ADMIN EXPRESS 2026"])
cerema = FausseCouche("Mesures", "/T/mce.gpkg", droits=["Cerema, Licence Ouverte 2.0"])
verifier("les droits des métadonnées passent avant le fichier",
         c.texte_sources([ign, cerema]), "IGN — ADMIN EXPRESS 2026 · Cerema, Licence Ouverte 2.0")
deux = [FausseCouche("Zones", "/T/habitats.gpkg|layername=zones"),
        FausseCouche("Lignes", "/T/habitats.gpkg|layername=lignes")]
verifier("deux couches d'un même fichier ne l'écrivent qu'une fois",
         c.texte_sources(deux), "habitats.gpkg")
verifier("une couche sans droits ni fichier est omise, pas inventée",
         c.texte_sources([FausseCouche("Brouillon", "memory?geometry=Point")]), "")
verifier("droits vides ou blancs : on retombe sur le fichier",
         c.texte_sources([FausseCouche("X", "/T/obs.gpkg", droits=["", "  "])]), "obs.gpkg")

print("\n4. LE BLOC FORMAT")
verifier("échelle groupée par trois", c.texte_format("A4 paysage", 25000),
         "A4 paysage — 1/25 000")
verifier("échelle à six chiffres", c.texte_format("A4 portrait", 100000),
         "A4 portrait — 1/100 000")
verifier("échelle inconnue : le format seul", c.texte_format("A4 portrait", None), "A4 portrait")
verifier("échelle nulle : le format seul", c.texte_format("A4 portrait", 0), "A4 portrait")

print("\n%s" % ("TOUT PASSE." if not ECHECS else "%d ÉCHEC(S) : %s" % (len(ECHECS), ECHECS)))
sys.exit(1 if ECHECS else 0)
