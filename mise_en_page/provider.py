# -*- coding: utf-8 -*-
"""Le groupe « Mise en page » dans la boîte à outils.

Copyright (C) 2026 Valérie Texier — GPL v2 ou ultérieure, voir LICENSE.
"""
import os

from qgis.core import QgsProcessingProvider
from qgis.PyQt.QtGui import QIcon

from .algorithme import PlancheDepuisCouchesCochees


class FournisseurMiseEnPage(QgsProcessingProvider):
    def loadAlgorithms(self):              # noqa: N802
        self.addAlgorithm(PlancheDepuisCouchesCochees())

    def id(self):
        return "mise_en_page"

    def name(self):
        return "Mise en page"

    def longName(self):                    # noqa: N802
        return "Mise en page cartographique"

    def icon(self):
        chemin = os.path.join(os.path.dirname(__file__), "icon.png")
        return QIcon(chemin) if os.path.isfile(chemin) else QgsProcessingProvider.icon(self)
