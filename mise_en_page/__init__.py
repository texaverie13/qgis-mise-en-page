# -*- coding: utf-8 -*-
"""Mise en page cartographique — extension QGIS.

Copyright (C) 2026 Valérie Texier — GPL v2 ou ultérieure, voir LICENSE.
"""


def classFactory(iface):                   # noqa: N802 — nom imposé par QGIS
    from .plugin import MiseEnPagePlugin
    return MiseEnPagePlugin()
