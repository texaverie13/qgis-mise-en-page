# -*- coding: utf-8 -*-
"""
Planche depuis les couches cochées — algorithme pour la boîte à outils QGIS.

Copyright (C) 2026 Valérie Texier — GPL v2 ou ultérieure, voir LICENSE.

CE QUI MANQUAIT
    Composer une planche à imprimer demande, chaque fois, les mêmes vingt
    minutes : poser un cadre de carte, une légende, un titre, un bloc de
    sources, la date, l'échelle, un logo, et aligner tout cela sur la page.
    QGIS sait enregistrer un modèle, mais un modèle ne connaît pas les couches
    du jour : sa légende montre ce qu'elle montrait, et il faut la reprendre à
    la main.

CE QU'IL FAIT
    Il crée une mise en page A4, portrait ou paysage, dont la LÉGENDE NE
    CONTIENT QUE LES COUCHES COCHÉES dans le panneau des couches, dans leur
    ordre d'affichage, avec leur symbologie réelle. Et il remplit les blocs :
    titre, sources, date, format et échelle, logo, filet de couleur.

    La planche s'ouvre ensuite dans le composeur, où tout reste déplaçable :
    cet algorithme fait le travail ingrat, il ne décide de rien d'irréversible.

CE QU'IL NE FAIT PAS
    Il n'exporte pas. Il ne touche à aucune couche. Il ne modifie pas une mise
    en page existante : si le nom est déjà pris, il refuse plutôt que d'écraser
    un travail (voir le refus dans preparer_mise_en_page).
"""
import os

from qgis.core import (QgsLayoutItemLabel, QgsScaleBarSettings,
                       QgsLayoutItemLegend, QgsLayoutItemMap,
                       QgsLayoutItemPicture, QgsLayoutItemScaleBar,
                       QgsLayoutItemShape, QgsLayoutPoint, QgsLayoutSize,
                       QgsPrintLayout, QgsProcessingAlgorithm,
                       QgsProcessingException,
                       QgsProcessingParameterBoolean,
                       QgsProcessingParameterColor,
                       QgsProcessingParameterEnum,
                       QgsProcessingParameterExtent,
                       QgsProcessingParameterFile,
                       QgsProcessingParameterString, QgsProject,
                       QgsRectangle, QgsSimpleFillSymbolLayer, QgsFillSymbol,
                       QgsUnitTypes)
from qgis.PyQt.QtCore import QDate, Qt
from qgis.PyQt.QtGui import QColor, QFont

from . import couches as c


def _enum(portee, famille, nom):
    """Une valeur d'énumération, en Qt6 (rangée dans sa famille) comme en Qt5.

    Reprise telle quelle de l'extension « Cartographie TerrArgos » : sans
    elle, un plugin écrit pour QGIS 3 tombe sur un AttributeError sous QGIS 4,
    où les énumérations sont rangées dans leur famille.
    """
    try:
        return getattr(getattr(portee, famille), nom)
    except AttributeError:
        return getattr(portee, nom)

# Les formats, en millimètres. Ajouter l'A3 ou l'A5 plus tard, c'est ajouter
# une ligne ici : tout le reste se calcule à partir de la page.
FORMATS = {
    "A4 portrait": (210.0, 297.0),
    "A4 paysage": (297.0, 210.0),
}
NOMS_FORMATS = list(FORMATS)

PLACES_LEGENDE = ["sous la carte", "à droite de la carte", "dans la carte"]

MARGE = 10.0          # marge de page, en mm
H_TITRE = 16.0        # bandeau du titre
H_PIED = 13.0         # (ancien) bandeau du pied — remplacé par PIED_BAS + H_TEXTE_PIED
H_OUTILS = 12.0       # bande sous la carte (légende dans la carte) : échelle et nord
L_NORD = 7.0          # flèche du nord
H_NORD = 9.5
ECART_NORD = 9.0      # entre la barre (son dernier chiffre déborde) et la flèche
PIED_BAS = 3.0        # le texte du pied s'arrête à 3 mm du bas de la feuille
H_TEXTE_PIED = 6.0    # deux lignes de 7 pt ; une seule ligne se pose en bas
H_LEGENDE = 45.0      # bande de légende, quand elle est sous la carte
L_LEGENDE = 58.0      # colonne de légende, quand elle est à droite
FILET = 1.2           # épaisseur du filet de couleur


def _police(taille, gras=False):
    police = QFont()
    police.setPointSizeF(taille)
    police.setBold(gras)
    return police


def _etiquette(mise_en_page, texte, x, y, largeur, hauteur, taille,
               gras=False, couleur=None, alignement_droite=False):
    """Pose une étiquette et la renvoie. Les coordonnées sont en mm."""
    item = QgsLayoutItemLabel(mise_en_page)
    item.setText(texte or "")
    item.setFont(_police(taille, gras))
    if couleur is not None:
        item.setFontColor(couleur)
    item.attemptMove(QgsLayoutPoint(x, y, QgsUnitTypes.LayoutMillimeters))
    item.attemptResize(QgsLayoutSize(largeur, hauteur, QgsUnitTypes.LayoutMillimeters))
    if alignement_droite:
        item.setHAlign(_enum(Qt, "AlignmentFlag", "AlignRight"))
    mise_en_page.addLayoutItem(item)
    return item


def _filet(mise_en_page, x, y, largeur, hauteur, couleur):
    """Un aplat de couleur : le seul élément peint de la planche."""
    forme = QgsLayoutItemShape(mise_en_page)
    forme.setShapeType(_enum(QgsLayoutItemShape, "Shape", "Rectangle"))
    remplissage = QgsFillSymbol()
    couche_symbole = QgsSimpleFillSymbolLayer(couleur)
    couche_symbole.setStrokeColor(couleur)
    remplissage.changeSymbolLayer(0, couche_symbole)
    forme.setSymbol(remplissage)
    forme.attemptMove(QgsLayoutPoint(x, y, QgsUnitTypes.LayoutMillimeters))
    forme.attemptResize(QgsLayoutSize(largeur, hauteur, QgsUnitTypes.LayoutMillimeters))
    mise_en_page.addLayoutItem(forme)
    return forme


def _restreindre_legende(legende, retenues):
    """Ne laisse dans la légende que les couches retenues.

    setAutoUpdateModel(False) fige une COPIE de l'arbre des couches : on y
    retire les nœuds qui ne sont pas dans la liste, l'ordre des autres reste
    celui du panneau. Sans ce figeage, QGIS remettrait tout à la première
    occasion et la restriction ne tiendrait pas.
    """
    legende.setAutoUpdateModel(False)
    gardees = {id(couche) for couche in retenues}
    racine = legende.model().rootGroup()
    for noeud in list(racine.findLayers()):
        couche = noeud.layer()
        if couche is None or id(couche) not in gardees:
            parent = noeud.parent()
            if parent is not None:
                parent.removeChildNode(noeud)
    return legende


class PlancheDepuisCouchesCochees(QgsProcessingAlgorithm):
    FORMAT = "FORMAT"
    TITRE = "TITRE"
    SOUS_TITRE = "SOUS_TITRE"
    SOURCES = "SOURCES"
    DATE = "DATE"
    LOGO = "LOGO"
    COULEUR = "COULEUR"
    LEGENDE = "LEGENDE"
    ETENDUE = "ETENDUE"
    NOM = "NOM"
    ECHELLE = "ECHELLE"
    NORD = "NORD"

    def createInstance(self):                                   # noqa: N802
        return PlancheDepuisCouchesCochees()

    def flags(self):
        """Exécution sur le thread principal de QGIS.

        03/12/2026 — « rendering map persiste ». Processing lance par défaut
        l'algorithme dans un thread de travail ; la mise en page et sa carte
        y étaient créées et restaient rattachées à ce thread, qui disparaît à
        la fin du calcul : la carte attendait un rendu qui ne venait jamais.
        Une mise en page appartient au projet, donc au thread principal.

        Le drapeau a changé de place en QGIS 3.36 ; on prend celui qui existe.
        """
        base = super().flags()
        sans_fil = getattr(QgsProcessingAlgorithm, "FlagNoThreading", None)
        if sans_fil is None:
            try:
                from qgis.core import Qgis
                sans_fil = Qgis.ProcessingAlgorithmFlag.NoThreading
            except Exception:                                   # noqa: BLE001
                return base
        return base | sans_fil

    def name(self):
        return "planche_couches_cochees"

    def displayName(self):                                      # noqa: N802
        return "Planche depuis les couches cochées"

    def shortHelpString(self):                                  # noqa: N802
        return (
            "Crée une mise en page A4 dont la <b>légende ne contient que les "
            "couches vecteur cochées</b> dans le panneau des couches, dans leur ordre "
            "d'affichage et avec leur symbologie réelle."
            "<p>Les blocs sont remplis : titre, sous-titre, sources, date, "
            "format et échelle, logo, filet de couleur. L'échelle et le nord "
            "sont posés hors du cadre de la carte, en bas à droite. Le bloc « sources » ne "
            "cite que le fond de carte (couches raster cochées) : ses droits, "
            "sinon son fichier, sinon son nom. Les sources des données vecteur "
            "se complètent à la main.</p>"
            "<p>La planche s'ouvre ensuite dans le composeur, où tout reste "
            "déplaçable. Rien n'est exporté, aucune couche n'est modifiée, et "
            "une mise en page du même nom n'est jamais écrasée.</p>"
        )

    def group(self):
        return "Mise en page"

    def groupId(self):                                          # noqa: N802
        return "mise_en_page"

    def initAlgorithm(self, config=None):                       # noqa: N802
        self.addParameter(QgsProcessingParameterEnum(
            self.FORMAT, "Format", options=NOMS_FORMATS, defaultValue=0))
        self.addParameter(QgsProcessingParameterString(
            self.TITRE, "Titre", defaultValue=""))
        self.addParameter(QgsProcessingParameterString(
            self.SOUS_TITRE, "Sous-titre", defaultValue="", optional=True))
        self.addParameter(QgsProcessingParameterExtent(
            self.ETENDUE, "Étendue de la carte", optional=True))
        self.addParameter(QgsProcessingParameterEnum(
            self.LEGENDE, "Place de la légende", options=PLACES_LEGENDE, defaultValue=0))
        self.addParameter(QgsProcessingParameterString(
            self.SOURCES, "Sources (vide = déduites des couches cochées)",
            defaultValue="", optional=True))
        self.addParameter(QgsProcessingParameterString(
            self.DATE, "Date (vide = aujourd'hui)", defaultValue="", optional=True))
        self.addParameter(QgsProcessingParameterFile(
            self.LOGO, "Logo", optional=True,
            fileFilter="Images (*.png *.jpg *.jpeg *.svg)"))
        self.addParameter(QgsProcessingParameterColor(
            self.COULEUR, "Couleur d'accent", defaultValue=QColor(38, 70, 83),
            opacityEnabled=False))
        self.addParameter(QgsProcessingParameterBoolean(
            self.ECHELLE, "Barre d'échelle", defaultValue=True))
        self.addParameter(QgsProcessingParameterBoolean(
            self.NORD, "Flèche du nord", defaultValue=True))
        self.addParameter(QgsProcessingParameterString(
            self.NOM, "Nom de la mise en page (vide = le titre)",
            defaultValue="", optional=True))

    # ------------------------------------------------------------------
    def processAlgorithm(self, parameters, context, feedback):  # noqa: N802
        projet = context.project() or QgsProject.instance()
        retenues = c.couches_cochees(projet.layerTreeRoot())
        if not retenues:
            raise QgsProcessingException(
                "Aucune couche n'est cochée dans le panneau des couches : il n'y "
                "aurait rien à mettre dans la légende. Cochez les couches à "
                "porter sur la planche, puis relancez.")
        feedback.pushInfo("%d couche(s) cochée(s) : %s"
                          % (len(retenues), ", ".join(x.name() for x in retenues)))

        nom_format = NOMS_FORMATS[self.parameterAsEnum(parameters, self.FORMAT, context)]
        titre = (self.parameterAsString(parameters, self.TITRE, context) or "").strip()
        sous_titre = (self.parameterAsString(parameters, self.SOUS_TITRE, context) or "").strip()
        sources = (self.parameterAsString(parameters, self.SOURCES, context) or "").strip()
        date = (self.parameterAsString(parameters, self.DATE, context) or "").strip()
        logo = (self.parameterAsString(parameters, self.LOGO, context) or "").strip()
        couleur = self.parameterAsColor(parameters, self.COULEUR, context)
        place = self.parameterAsEnum(parameters, self.LEGENDE, context)
        avec_echelle = self.parameterAsBool(parameters, self.ECHELLE, context)
        avec_nord = self.parameterAsBool(parameters, self.NORD, context)
        nom = (self.parameterAsString(parameters, self.NOM, context) or "").strip()

        if logo and not os.path.isfile(logo):
            raise QgsProcessingException("Logo introuvable : %s" % logo)
        if not sources:
            sources = c.texte_sources_fond(retenues)
            if not sources:
                feedback.pushWarning(
                    "Aucune couche cochée ne déclare de source et aucune n'a de "
                    "fichier nommable : le bloc « sources » reste vide, à "
                    "compléter dans le composeur.")
        if not date:
            date = QDate.currentDate().toString("dd/MM/yyyy")

        etendue = self.parameterAsExtent(parameters, self.ETENDUE, context,
                                         projet.crs())
        if etendue is None or etendue.isEmpty():
            etendue = self._etendue_des_couches(retenues, projet, feedback)

        mise_en_page = self._construire(projet, nom or titre or "Planche", nom_format,
                                        titre, sous_titre, sources, date, logo,
                                        couleur, place, etendue, avec_echelle,
                                        avec_nord, retenues, feedback)
        projet.layoutManager().addLayout(mise_en_page)
        feedback.pushInfo("Mise en page « %s » créée. Ouvrez-la par Projet → "
                          "Mises en page." % mise_en_page.name())
        return {"NOM": mise_en_page.name()}

    # ------------------------------------------------------------------
    def _etendue_des_couches(self, retenues, projet, feedback):
        """Réunion des étendues des couches cochées, dans le CRS du projet."""
        from qgis.core import QgsCoordinateTransform
        totale = QgsRectangle()
        totale.setMinimal()
        ecartees = []
        for couche in retenues:
            if c.couche_du_web(couche):
                # Un fond Google, OSM, un flux WMS… couvre le monde entier :
                # le compter cadrait la carte sur la planète, et QGIS restait
                # sur « Rendering map » (03/12/2026).
                ecartees.append(couche.name())
                continue
            etendue = couche.extent()
            if etendue.isEmpty():
                continue
            if couche.crs() != projet.crs():
                transformation = QgsCoordinateTransform(couche.crs(), projet.crs(), projet)
                etendue = transformation.transformBoundingBox(etendue)
            totale.combineExtentWith(etendue)
        if totale.isEmpty():
            raise QgsProcessingException(
                "Aucune étendue utilisable : les couches cochées sont vides, et "
                "aucune étendue n'a été donnée (les fonds en ligne ne comptent pas). Renseignez « Étendue de la "
                "carte » (le bouton propose l'emprise du canevas).")
        if ecartees:
            feedback.pushInfo("Fonds en ligne non comptés dans l'étendue : %s"
                              % ", ".join(ecartees))
        totale.scale(1.05)            # un peu d'air autour des données
        feedback.pushInfo("Étendue déduite des couches cochées.")
        return totale

    def _nom_libre(self, projet, souhaite):
        """Refuse d'écraser une mise en page existante."""
        if projet.layoutManager().layoutByName(souhaite) is not None:
            raise QgsProcessingException(
                "Une mise en page s'appelle déjà « %s ». Donnez un autre nom : "
                "cet outil ne remplace jamais une mise en page existante."
                % souhaite)
        return souhaite

    def _construire(self, projet, nom, nom_format, titre, sous_titre, sources,
                    date, logo, couleur, place, etendue, avec_echelle,
                    avec_nord, retenues, feedback):
        largeur_page, hauteur_page = FORMATS[nom_format]
        mise_en_page = QgsPrintLayout(projet)
        mise_en_page.initializeDefaults()
        mise_en_page.setName(self._nom_libre(projet, nom))
        mise_en_page.pageCollection().page(0).setPageSize(
            QgsLayoutSize(largeur_page, hauteur_page, QgsUnitTypes.LayoutMillimeters))

        x = MARGE
        largeur = largeur_page - 2 * MARGE
        noir = QColor(33, 33, 33)
        gris = QColor(110, 110, 110)

        # --- titre, sous-titre, logo -----------------------------------
        largeur_texte = largeur - (34.0 if logo else 0.0)
        _etiquette(mise_en_page, titre, x, MARGE, largeur_texte, 9.0, 16, True, noir)
        if sous_titre:
            _etiquette(mise_en_page, sous_titre, x, MARGE + 8.5, largeur_texte, 6.0, 10, False, gris)
        if logo:
            image = QgsLayoutItemPicture(mise_en_page)
            image.setPicturePath(logo)
            image.setResizeMode(_enum(QgsLayoutItemPicture, "ResizeMode", "Zoom"))
            image.attemptMove(QgsLayoutPoint(largeur_page - MARGE - 30.0, MARGE,
                                             QgsUnitTypes.LayoutMillimeters))
            image.attemptResize(QgsLayoutSize(30.0, 14.0, QgsUnitTypes.LayoutMillimeters))
            mise_en_page.addLayoutItem(image)

        y_filet = MARGE + H_TITRE - 2.0
        _filet(mise_en_page, x, y_filet, largeur, FILET, couleur)

        # --- carte et légende ------------------------------------------
        y_carte = y_filet + FILET + 3.0
        y_texte_pied = hauteur_page - PIED_BAS - H_TEXTE_PIED
        y_filet_pied = y_texte_pied - 1.0
        bas_utile = y_filet_pied
        largeur_carte, hauteur_carte = largeur, bas_utile - y_carte - 3.0
        # Échelle et nord HORS de la carte (03/12/2026) : sur une photo
        # aérienne la barre se perdait. Où les poser dépend de la légende :
        #   légende dessous   en bas à droite de la bande de légende, juste
        #                     au-dessus du filet du pied ;
        #   légende à droite  en bas de la colonne, alignés sur le bas de
        #                     la carte ;
        #   légende dedans    dans une bande sous la carte.
        outils = avec_echelle or avec_nord
        if outils and place == 2:
            hauteur_carte -= H_OUTILS
        if place == 0:                                  # légende sous la carte
            hauteur_carte -= H_LEGENDE
        elif place == 1:                                # légende à droite
            largeur_carte -= L_LEGENDE
        if largeur_carte <= 20.0 or hauteur_carte <= 20.0:
            raise QgsProcessingException(
                "La page est trop petite pour ce choix de légende : il ne reste "
                "que %.0f × %.0f mm pour la carte." % (largeur_carte, hauteur_carte))

        carte = QgsLayoutItemMap(mise_en_page)
        # Identifiant fixe : le pied de page lit l'échelle de cette carte
        # (08/12/2026 : l'échelle du pied ne suivait pas le zoom).
        carte.setId("Carte")
        carte.attemptMove(QgsLayoutPoint(x, y_carte, QgsUnitTypes.LayoutMillimeters))
        carte.attemptResize(QgsLayoutSize(largeur_carte, hauteur_carte,
                                          QgsUnitTypes.LayoutMillimeters))
        # zoomToExtent et non setExtent : setExtent redimensionne le cadre
        # pour coller aux proportions de l'étendue, et le cadre sortait de
        # la feuille (03/12/2026). Ici le cadre garde sa taille.
        carte.zoomToExtent(etendue)
        carte.setFrameEnabled(True)
        carte.setFrameStrokeColor(QColor(150, 150, 150))
        mise_en_page.addLayoutItem(carte)
        bas_carte = y_carte + hauteur_carte

        # --- échelle et nord : d'abord leur taille, pour placer la légende
        barre = fleche = None
        if avec_echelle:
            barre = QgsLayoutItemScaleBar(mise_en_page)
            barre.setStyle("Single Box")
            barre.setLinkedMap(carte)
            barre.applyDefaultSize()
            if place == 1:
                # La colonne de légende ne fait que L_LEGENDE : la barre se
                # règle sur la place qui reste à côté de la flèche.
                place_barre = L_LEGENDE - 3.0 - (L_NORD + ECART_NORD if avec_nord else 0.0) - 4.0
                try:
                    from qgis.core import Qgis
                    mode = Qgis.ScaleBarSegmentSizeMode.FitWidth
                except AttributeError:
                    mode = QgsScaleBarSettings.SegmentSizeFitWidth
                barre.setSegmentSizeMode(mode)
                barre.setMinimumBarWidth(10.0)
                barre.setMaximumBarWidth(place_barre)
                barre.setNumberOfSegmentsLeft(0)
                barre.resizeToMinimumWidth()
        if avec_nord:
            fleche = QgsLayoutItemPicture(mise_en_page)
            fleche.setPicturePath(
                ":/images/north_arrows/layout_default_north_arrow.svg")
            fleche.attemptResize(QgsLayoutSize(L_NORD, H_NORD,
                                               QgsUnitTypes.LayoutMillimeters))
        l_barre = barre.sizeWithUnits().width() if barre else 0.0
        h_barre = barre.sizeWithUnits().height() if barre else 0.0
        h_outils = max(h_barre, H_NORD if fleche else 0.0)
        l_outils = l_barre + (L_NORD + ECART_NORD if fleche else 0.0)

        if place == 0:
            bas_outils, droite_outils = bas_utile - 1.5, x + largeur
        elif place == 1:
            bas_outils, droite_outils = bas_carte, x + largeur
        else:
            bas_outils, droite_outils = bas_carte + 1.5 + h_outils, x + largeur_carte
        if fleche:
            fleche.attemptMove(QgsLayoutPoint(droite_outils - L_NORD, bas_outils - H_NORD,
                                              QgsUnitTypes.LayoutMillimeters))
            mise_en_page.addLayoutItem(fleche)
        if barre:
            x_barre = (x if place == 2
                       else droite_outils - (L_NORD + ECART_NORD if fleche else 0.0) - l_barre)
            if place == 1:
                x_barre = max(x_barre, x + largeur_carte + 3.0)
            barre.attemptMove(QgsLayoutPoint(x_barre, bas_outils - h_barre,
                                             QgsUnitTypes.LayoutMillimeters))
            mise_en_page.addLayoutItem(barre)

        legende = QgsLayoutItemLegend(mise_en_page)
        legende.setTitle("Légende")
        legende.setLinkedMap(carte)
        # Seuls les vecteurs vont en légende ; un fond de carte n'y a rien
        # à dire (03/12/2026).
        _restreindre_legende(legende, [x for x in retenues if c.est_vecteur(x)])
        if place == 0:
            largeur_legende = largeur - (l_outils + 5.0 if outils else 0.0)
            legende.attemptMove(QgsLayoutPoint(x, bas_carte + 3.0,
                                               QgsUnitTypes.LayoutMillimeters))
            legende.attemptResize(QgsLayoutSize(largeur_legende, H_LEGENDE - 3.0,
                                                QgsUnitTypes.LayoutMillimeters))
            legende.setColumnCount(3 if largeur_legende > 120.0 else 2)
        elif place == 1:
            legende.attemptMove(QgsLayoutPoint(x + largeur_carte + 3.0, y_carte,
                                               QgsUnitTypes.LayoutMillimeters))
            legende.attemptResize(QgsLayoutSize(
                L_LEGENDE - 3.0, hauteur_carte - (h_outils + 3.0 if outils else 0.0),
                QgsUnitTypes.LayoutMillimeters))
        else:                                           # dans la carte
            legende.setBackgroundEnabled(True)
            legende.setBackgroundColor(QColor(255, 255, 255, 215))
            legende.setFrameEnabled(True)
            legende.setFrameStrokeColor(QColor(150, 150, 150))
            legende.attemptMove(QgsLayoutPoint(x + 4.0,
                                               y_carte + hauteur_carte - 4.0 - 40.0,
                                               QgsUnitTypes.LayoutMillimeters))
            legende.attemptResize(QgsLayoutSize(52.0, 40.0, QgsUnitTypes.LayoutMillimeters))
        mise_en_page.addLayoutItem(legende)

        # --- pied : sources, format et échelle, date --------------------
        # Filet et texte au ras du bas : le texte s'arrête à PIED_BAS (3 mm)
        # du bord, calé en bas de sa boîte (03/12/2026 : « le filet et les
        # sources sont bien trop haut »).
        _filet(mise_en_page, x, y_filet_pied, largeur, 0.4, QColor(190, 190, 190))
        bas = _enum(Qt, "AlignmentFlag", "AlignBottom")
        sources_pied = _etiquette(
            mise_en_page, "Sources : " + sources if sources else "Sources : ",
            x, y_texte_pied, largeur * 0.62, H_TEXTE_PIED, 7, False, gris)
        sources_pied.setVAlign(bas)
        # L'échelle est une expression QGIS, recalculée à chaque rendu : elle
        # suit le zoom de la carte au lieu de rester figée à sa valeur de départ
        # (08/12/2026). format_number groupe les milliers selon la langue.
        echelle_vive = ("[% '1/' || format_number("
                        "item_variables('Carte')['map_scale'], 0) %]")
        texte_droite = (nom_format or "") + " — " + echelle_vive + " — " + (date or "")
        droite_pied = _etiquette(mise_en_page, texte_droite, x + largeur * 0.62,
                                 y_texte_pied, largeur * 0.38, H_TEXTE_PIED, 7, False,
                                 gris, alignement_droite=True)
        droite_pied.setVAlign(bas)
        return mise_en_page
