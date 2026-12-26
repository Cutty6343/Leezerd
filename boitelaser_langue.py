# -*- coding: utf-8 -*-
# SPDX-License-Identifier: LGPL-2.1-or-later
# Copyright (C) 2026 Cutty6343
"""Langue de l'atelier Leezerd.

Les textes du code sont en français et servent de clés. Les traductions sont
dans traductions/leezerd_<langue>.qm, produites depuis textes.csv.

- tr(texte) : texte traduit.
- Les listes déroulantes contiennent le texte traduit ; le reste du code ne
  connaît que les valeurs françaises. valeur() lit, choisit() écrit.
- Les noms, groupes et aides des propriétés sont traduits par FreeCAD, qui
  cherche dans le contexte « App::Property » : installe() lui donne le fichier.
"""

import os

import FreeCAD as App

DOSSIER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "traductions")
CHEMIN = "User parameter:BaseApp/Preferences/Mod/BoiteLaser"
CONTEXTE = "Leezerd"
SOURCE = "fr"
REPLI = "en"  # pour toute langue sans traduction
NOMS = {"fr": "Français", "en": "English", "de": "Deutsch", "es": "Español"}

_NOMS_FREECAD = {"French": "fr", "English": "en", "German": "de", "Spanish": "es"}


def _charge():
    """{langue: QTranslator} pour chaque fichier présent."""
    try:
        from PySide import QtCore
    except ImportError:
        return {}
    res = {}
    for nom in sorted(os.listdir(DOSSIER)) if os.path.isdir(DOSSIER) else []:
        if nom.startswith("leezerd_") and nom.endswith(".qm"):
            t = QtCore.QTranslator()
            if t.load(os.path.join(DOSSIER, nom)):
                res[nom[len("leezerd_"):-len(".qm")]] = t
    return res


_traducteurs = _charge()


def disponibles():
    return [SOURCE] + sorted(_traducteurs)


def choix_enregistre():
    """Langue imposée par l'utilisateur, ou "" pour suivre FreeCAD."""
    return App.ParamGet(CHEMIN).GetString("Langue", "")


def enregistre_choix(code):
    App.ParamGet(CHEMIN).SetString("Langue", code)


def _langue_freecad():
    nom = App.ParamGet("User parameter:BaseApp/Preferences/General").GetString("Language", "")
    if not nom and App.GuiUp:
        import FreeCADGui
        nom = FreeCADGui.getLocale()
    if not nom:
        try:
            from PySide import QtCore
            nom = QtCore.QLocale.system().name()
        except ImportError:
            return SOURCE
    for debut, code in _NOMS_FREECAD.items():
        if nom.startswith(debut):
            return code
    return nom[:2].lower()


def _determine():
    code = choix_enregistre() or _langue_freecad()
    if code in disponibles():
        return code
    return REPLI if REPLI in _traducteurs else SOURCE


LANGUE = _determine()


def _traduit(code, contexte, texte):
    t = _traducteurs.get(code)
    return (t.translate(contexte, texte) if t else "") or texte


def tr(texte):
    return _traduit(LANGUE, CONTEXTE, texte)


def _separe(nom):
    """« HauteurHaut » -> « Hauteur Haut », comme l'éditeur de propriétés."""
    res = ""
    for c in nom:
        if c.isupper() and res and res[-1].islower():
            res += " "
        res += c
    return res


def nom_propriete(prop):
    """Nom d'une propriété tel que l'utilisateur le voit."""
    if LANGUE == SOURCE:
        return prop
    return _traduit(LANGUE, "App::Property", _separe(prop))


def installe():
    """Donne les traductions à FreeCAD, pour l'éditeur de propriétés."""
    t = _traducteurs.get(LANGUE)
    if t is not None:
        from PySide import QtCore
        QtCore.QCoreApplication.installTranslator(t)


# ------------------------------------------------------- listes déroulantes


def liste(choix):
    return [tr(c) for c in choix]


def canonique(choix, texte):
    """Valeur française d'un choix, quelle que soit la langue où il est écrit."""
    if texte in choix:
        return texte
    for c in choix:
        if any(_traduit(code, CONTEXTE, c) == texte for code in _traducteurs):
            return c
    return texte
