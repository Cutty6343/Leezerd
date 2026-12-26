# -*- coding: utf-8 -*-
# SPDX-License-Identifier: LGPL-2.1-or-later
# Copyright (C) 2026 Cutty6343
"""Réglages de l'utilisateur, gardés dans les préférences FreeCAD
(user.cfg, groupe Mod/BoiteLaser) et donc conservés lors des mises à jour
de l'atelier.

- « Defauts » : valeurs reprises par chaque nouvelle boîte.
- « Materiaux » : réglages propres à un matériau (épaisseur réelle, kerf,
  jeux, chanfrein), à choisir dans la propriété Materiau d'une boîte.
Les deux sont stockés en JSON.
"""

import json

import FreeCAD as App

from boitelaser_core import CHOIX
from boitelaser_langue import canonique, tr

CHEMIN = "User parameter:BaseApp/Preferences/Mod/BoiteLaser"
AUCUN = "(aucun)"

# Groupes de propriétés de la boîte que l'on enregistre comme défaut.
GROUPES_DEFAUT = ("Dimensions", "Style", "Créneaux", "Ajustement", "Couvercle",
                  "Glissière", "Deux parties", "Laser poches")

# Cotes de ferrures d'avant la 0.9.5, choisies au hasard. Enregistrées comme
# défaut avec le reste, elles masqueraient les vraies : on les remplace.
VERSION_DEFAUTS = 2
ANCIENNES_FERRURES = {
    "EntraxeCharniere": (12.0, 11.0),
    "DistanceCharniere": (7.0, 4.75),
    "EntraxeFermoirHaut": (12.0, 21.0),
    "DistanceFermoirHaut": (8.0, 4.4),
    "EntraxeFermoirBas": (12.0, 21.0),
    "DistanceFermoirBas": (8.0, 4.1),
}

# Propriétés qui dépendent du matériau.
PROPRIETES_MATERIAU = (
    "Epaisseur", "Kerf", "Ajustement", "Jeu",
    "FermetureLanguette", "JeuLanguette", "Chanfrein", "ChanfreinEncoche", "JeuAimant",
    "PuissancePoche", "VitessePoche", "PassesPoche",
    "PuissanceRainure", "VitesseRainure", "PassesRainure",
)


def _groupe():
    return App.ParamGet(CHEMIN)


def _lit(nom):
    try:
        return json.loads(_groupe().GetString(nom, "") or "{}")
    except ValueError:
        return {}


def _ecrit(nom, valeur):
    _groupe().SetString(nom, json.dumps(valeur, ensure_ascii=False))


def _valeur(obj, prop):
    """Valeur à enregistrer ; les choix le sont en français, quelle que soit la langue."""
    v = getattr(obj, prop)
    if prop in CHOIX:
        return canonique(CHOIX[prop], v)
    return float(v.Value) if hasattr(v, "Value") else v


def _applique(obj, valeurs, ordre):
    """Recopie les valeurs dans l'ordre des propriétés (préréglage avant jeu)."""
    for prop in ordre:
        if prop not in valeurs or prop not in obj.PropertiesList:
            continue
        v = valeurs[prop]
        if prop in CHOIX:
            v = tr(canonique(CHOIX[prop], v))
        try:
            setattr(obj, prop, v)
        except Exception as err:  # valeur devenue invalide : on l'ignore
            App.Console.PrintWarning(tr("Leezerd : réglage %s ignoré (%s)") % (prop, err) + "\n")


# ------------------------------------------------------------- défauts


def defauts():
    valeurs = _lit("Defauts")
    if (valeurs.pop("Version", 1) < VERSION_DEFAUTS
            and all(valeurs.get(p) == avant for p, (avant, _) in ANCIENNES_FERRURES.items())):
        valeurs.update({p: apres for p, (_, apres) in ANCIENNES_FERRURES.items()})
        if valeurs.get("DepassementBordure") == 5.0:
            valeurs["DepassementBordure"] = 0.0  # automatique
    return valeurs


def enregistre_defauts(obj):
    valeurs = {}
    for prop in obj.PropertiesList:
        if obj.getGroupOfProperty(prop) in GROUPES_DEFAUT and "ReadOnly" not in obj.getEditorMode(prop):
            valeurs[prop] = _valeur(obj, prop)
    if "Materiau" in obj.PropertiesList:
        valeurs["Materiau"] = canonique([AUCUN], obj.Materiau)
    _ecrit("Defauts", dict(valeurs, Version=VERSION_DEFAUTS))
    return valeurs


def oublie_defauts():
    _groupe().RemString("Defauts")


def applique_defauts(obj, seulement=None):
    valeurs = defauts()
    if seulement:
        valeurs = {k: v for k, v in valeurs.items() if k in seulement}
    # Le matériau d'abord : le choisir recopie ses réglages, et les valeurs
    # enregistrées comme défaut doivent l'emporter sur eux.
    _applique(obj, valeurs, ["Materiau"] + [p for p in obj.PropertiesList if p != "Materiau"])


# ------------------------------------------------------------- matériaux


def materiaux():
    return _lit("Materiaux")


def noms_materiaux():
    return [tr(AUCUN)] + sorted(materiaux(), key=str.lower)


def enregistre_materiau(nom, obj):
    tous = materiaux()
    tous[nom] = {p: _valeur(obj, p) for p in PROPRIETES_MATERIAU if p in obj.PropertiesList}
    _ecrit("Materiaux", tous)
    return tous[nom]


def supprime_materiau(nom):
    tous = materiaux()
    tous.pop(nom, None)
    _ecrit("Materiaux", tous)


def applique_materiau(obj, nom):
    reglages = materiaux().get(nom)
    if reglages:
        _applique(obj, reglages, PROPRIETES_MATERIAU)


def actualise_liste(obj):
    """Met à jour la liste déroulante Materiau en gardant le choix courant."""
    if "Materiau" not in obj.PropertiesList:
        return
    choix = noms_materiaux()
    actuel = obj.Materiau if obj.getEnumerationsOfProperty("Materiau") else tr(AUCUN)
    if obj.getEnumerationsOfProperty("Materiau") != choix:
        obj.Materiau = choix
    obj.Materiau = actuel if actuel in choix else tr(AUCUN)
