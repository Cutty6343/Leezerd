# -*- coding: utf-8 -*-
# SPDX-License-Identifier: LGPL-2.1-or-later
# Copyright (C) 2026 Cutty6343
# Atelier Leezerd : boîtes à créneaux paramétriques pour la découpe laser.

import FreeCADGui as Gui


class BoiteLaserWorkbench(Gui.Workbench):
    MenuText = "Leezerd"

    def __init__(self):
        import os
        import boitelaser_core
        import boitelaser_langue
        boitelaser_langue.installe()
        self.__class__.ToolTip = boitelaser_langue.tr(
            "Boîtes à créneaux paramétriques pour la découpe laser")
        self.__class__.Icon = os.path.join(
            os.path.dirname(boitelaser_core.__file__), "icones", "atelier.svg"
        )

    def Initialize(self):
        import boitelaser_commandes
        self.appendToolbar("Leezerd", boitelaser_commandes.NOMS)
        self.appendMenu("Leezerd", boitelaser_commandes.NOMS_MENU)

    def Activated(self):
        pass

    def Deactivated(self):
        pass

    def GetClassName(self):
        return "Gui::PythonWorkbench"


Gui.addWorkbench(BoiteLaserWorkbench())
