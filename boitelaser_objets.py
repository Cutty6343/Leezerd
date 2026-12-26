# -*- coding: utf-8 -*-
# SPDX-License-Identifier: LGPL-2.1-or-later
# Copyright (C) 2026 Cutty6343
"""Objets paramétriques de l'atelier Leezerd."""

import os

import FreeCAD as App
import Part

import boitelaser_core as core
import boitelaser_langue as langue
import boitelaser_prefs as prefs
from boitelaser_langue import tr

DOSSIER = os.path.dirname(os.path.abspath(__file__))
ICONES = os.path.join(DOSSIER, "icones")


def icone(nom):
    return os.path.join(ICONES, nom + ".svg")


def _ajoute(obj, type_, nom, groupe, doc, defaut=None):
    if nom not in obj.PropertiesList:
        obj.addProperty(type_, nom, groupe, doc)
        if defaut is not None:
            setattr(obj, nom, defaut)


AIDE_POCHE = (" Écrit dans l'export .lac seulement ; 0 = réglage du matériau "
              "dans Bambu Suite")


def _ajoute_reglages_poches(obj, groupe, puissance=True):
    if puissance:
        _ajoute(obj, "App::PropertyFloatConstraint", "PuissancePoche", groupe,
                "Puissance du laser pour graver les logements d'aimants, en %." + AIDE_POCHE,
                (0.0, 0.0, 100.0, 5.0))
    _ajoute(obj, "App::PropertyFloatConstraint", "VitessePoche", groupe,
            "Vitesse de gravure des logements d'aimants, en mm/s." + AIDE_POCHE,
            (0.0, 0.0, 2000.0, 10.0))
    _ajoute(obj, "App::PropertyIntegerConstraint", "PassesPoche", groupe,
            "Nombre de passes pour graver les logements d'aimants." + AIDE_POCHE,
            (0, 0, 50, 1))


def _ajoute_reglages_rainures(obj, groupe, passes=True):
    aide = " 0 = comme pour les poches rondes. Écrit dans l'export .lac seulement"
    _ajoute(obj, "App::PropertyFloatConstraint", "PuissanceRainure", groupe,
            "Puissance du laser pour graver les rainures de glissière, en %." + aide,
            (0.0, 0.0, 100.0, 5.0))
    _ajoute(obj, "App::PropertyFloatConstraint", "VitesseRainure", groupe,
            "Vitesse de gravure des rainures, en mm/s." + aide, (0.0, 0.0, 2000.0, 10.0))
    if passes:
        _ajoute(obj, "App::PropertyIntegerConstraint", "PassesRainure", groupe,
                "Nombre de passes pour graver les rainures : règle leur profondeur." + aide,
                (0, 0, 50, 1))


def _reglages_laser(puissance, vitesse, passes):
    """Réglages au format de Bambu Suite ; ce qui vaut 0 est laissé au matériau."""
    r = {}
    if puissance > 0:
        r["max_power"] = min(100.0, float(puissance))
    if vitesse > 0:
        r["speed"] = float(vitesse)
    if passes > 0:
        r["number_of_passes"] = int(passes)
    return r


def reglages_poches(obj):
    """Réglages laser des poches de l'objet à exporter, une entrée par poche."""
    f = getattr(getattr(obj, "Proxy", None), "reglages_poches", None)
    return f(obj) if f else []


# =================================================================== Boîte


class Boite:
    """Boîte à créneaux paramétrique (vue 3D assemblée)."""

    def __init__(self, obj):
        obj.Proxy = self
        self.Type = "BoiteLaser"
        self.ajoute_proprietes(obj)

    def ajoute_proprietes(self, obj):
        a = _ajoute
        a(obj, "App::PropertyEnumeration", "Cotes", "Dimensions",
          "Sens de Longueur, Largeur et Hauteur. Extérieures : encombrement de la boîte. "
          "Intérieures : place disponible dedans, l'atelier ajoute les épaisseurs")
        self._liste(obj, "Cotes", "Extérieures")
        for nom, aide in (("TailleInterieure", "Place disponible DANS la boîte"),
                          ("TailleExterieure", "Encombrement de la boîte")):
            a(obj, "App::PropertyString", nom, "Dimensions",
              aide + " : longueur × largeur × hauteur (calculé)")
            obj.setEditorMode(nom, 1)
        a(obj, "App::PropertyLength", "Longueur", "Dimensions",
          "Longueur (axe X), extérieure ou intérieure selon Cotes", 100.0)
        a(obj, "App::PropertyLength", "Largeur", "Dimensions",
          "Largeur (axe Y), extérieure ou intérieure selon Cotes", 76.0)
        a(obj, "App::PropertyLength", "Hauteur", "Dimensions",
          "Hauteur (axe Z), selon Cotes : extérieure avec couvercle, ou intérieure", 50.0)
        a(obj, "App::PropertyLength", "Epaisseur", "Dimensions",
          "Épaisseur du matériau (0,1 à 10 mm)", 3.0)
        a(obj, "App::PropertyLength", "EpaisseurFond", "Dimensions",
          "0 = comme les parois. Épaisseur du fond s'il vient d'une autre planche : "
          "l'export fait alors un fichier par épaisseur", 0.0)
        a(obj, "App::PropertyLength", "EpaisseurCouvercle", "Dimensions",
          "0 = comme les parois. Épaisseur du couvercle ou du dessus s'il vient d'une "
          "autre planche", 0.0)

        a(obj, "App::PropertyEnumeration", "Style", "Style",
          "Ouverte. Couvercle : à charnière. Glissière : couvercle coulissant, comme un "
          "plumier. Deux parties : un bas et un haut, avec bordure intérieure ou charnières "
          "et fermoir du commerce")
        self._liste(obj, "Style")
        a(obj, "App::PropertyEnumeration", "PositionFond", "Style",
          "Affleurant : fond au ras du bas, créneaux ouverts. "
          "Surélevé : fond monté d'une demi ou d'une épaisseur, mortaises fermées.")
        self._liste(obj, "PositionFond", anciens=core.ANCIENNES_POSITIONS)

        a(obj, "App::PropertyLength", "LargeurCreneau", "Créneaux",
          "Largeur visée d'un créneau ; le nombre de tenons en découle", 10.5)
        a(obj, "App::PropertyInteger", "TenonsLongueur", "Créneaux",
          "Nombre de tenons sur la longueur du fond (0 = automatique)", 0)
        a(obj, "App::PropertyInteger", "TenonsLargeur", "Créneaux",
          "Nombre de tenons sur la largeur du fond (0 = automatique)", 0)
        a(obj, "App::PropertyInteger", "TenonsHauteur", "Créneaux",
          "Nombre de tenons sur les arêtes verticales (0 = automatique)", 0)
        a(obj, "App::PropertyLength", "Chanfrein", "Créneaux",
          "0 = sans. Petit chanfrein à 45° aux coins du bout des tenons, pour "
          "guider l'entrée (limité au tiers du tenon et à la demi-épaisseur)", 0.4)

        a(obj, "App::PropertyEnumeration", "Materiau", "Ajustement",
          "Matériau enregistré : le choisir recopie son épaisseur, son kerf et ses jeux. "
          "Commande « Enregistrer le matériau » pour en ajouter un")
        self._sans_effet(obj, prefs.actualise_liste)
        a(obj, "App::PropertyEnumeration", "Ajustement", "Ajustement",
          "Préréglage du jeu : Serré −0,05, Standard 0, Collé +0,05, Libre +0,10 mm")
        self._liste(obj, "Ajustement", "Collé")
        a(obj, "App::PropertyFloat", "Jeu", "Ajustement",
          "Créneau femelle moins tenon, en mm (négatif = serré)", 0.05)
        a(obj, "App::PropertyFloat", "Kerf", "Ajustement",
          "Largeur du trait laser en mm ; appliquée à la mise à plat et à l'export", 0.35)
        a(obj, "App::PropertyFloat", "KerfFond", "Ajustement",
          "0 = comme Kerf. Trait laser dans la planche du fond, en mm", 0.0)
        a(obj, "App::PropertyFloat", "KerfCouvercle", "Ajustement",
          "0 = comme Kerf. Trait laser dans la planche du couvercle ou du dessus, en mm", 0.0)

        a(obj, "App::PropertyLength", "JeuCouvercle", "Couvercle",
          "Jeu autour du couvercle et de l'axe de charnière", 0.3)
        a(obj, "App::PropertyLength", "LargeurLanguette", "Couvercle",
          "0 = auto (longueur / 3). Largeur de la patte avant du couvercle, qui se "
          "pose dans l'encoche de la face avant ; la valeur utilisée s'affiche "
          "dans Infos > LanguetteUtilisee", 0.0)
        a(obj, "App::PropertyEnumeration", "FermetureLanguette", "Couvercle",
          "Serrée : la languette coince dans son encoche et le couvercle tient seul. "
          "Libre : jeu latéral (fermeture par aimant, par exemple)")
        self._liste(obj, "FermetureLanguette", "Serrée")
        a(obj, "App::PropertyFloat", "JeuLanguette", "Couvercle",
          "Encoche moins languette, en mm (négatif = serrage). Serrée −0,20, Libre +0,30",
          core.PRESETS_FERMETURE["Serrée"])
        a(obj, "App::PropertyLength", "ChanfreinEncoche", "Couvercle",
          "0 = sans. Chanfrein à 45° aux coins hauts de l'encoche de la face avant, "
          "pour guider la languette", 0.5)
        a(obj, "App::PropertyLength", "SaillieLanguette", "Couvercle",
          "Dépassement de la languette devant la face avant (prise pour ouvrir)", 4.0)
        a(obj, "App::PropertyEnumeration", "TypeCharniere", "Couvercle",
          "Oreilles : axe carré du couvercle dans des oreilles des côtés. "
          "Vis : une vis traverse chaque côté et entre dans la tranche du couvercle "
          "(avant-trou à percer à la main, repéré par un trait gravé). "
          "Barrette : axe carré séparé, collé sous le couvercle ; rien ne dépasse, "
          "les boîtes s'empilent")
        self._liste(obj, "TypeCharniere")
        a(obj, "App::PropertyLength", "JeuBarrette", "Couvercle",
          "Charnière à barrette : espace entre la barrette et le haut de la paroi "
          "arrière ; plus il est grand, plus le couvercle s'ouvre au-delà de 90°", 0.5)
        a(obj, "App::PropertyLength", "DiametreTrouVis", "Couvercle",
          "Charnière à vis : diamètre du trou de passage dans les côtés "
          "(2,8 mm pour une vis autotaraudeuse de 2,6)", 2.8)

        a(obj, "App::PropertyEnumeration", "Aimants", "Couvercle",
          "Deux logements ronds gravés sous le couvercle, aux coins avant "
          "(diamètre × épaisseur de l'aimant)")
        self._liste(obj, "Aimants")
        a(obj, "App::PropertyLength", "DiametreAimant", "Couvercle",
          "Diamètre de l'aimant", 5.0)
        a(obj, "App::PropertyLength", "EpaisseurAimant", "Couvercle",
          "Épaisseur de l'aimant = profondeur du logement. La profondeur réelle se règle "
          "dans le logiciel du laser (puissance, nombre de passes)", 1.0)
        a(obj, "App::PropertyFloat", "JeuAimant", "Couvercle",
          "Diamètre du logement moins diamètre de l'aimant, en mm", 0.1)
        a(obj, "App::PropertyLength", "DistanceBordAimant", "Couvercle",
          "Du bord avant du couvercle au bord du logement", 1.0)
        a(obj, "App::PropertyLength", "DistanceCoteAimant", "Couvercle",
          "Du bord latéral du couvercle au bord du logement", 5.0)
        g = "Glissière"
        a(obj, "App::PropertyEnumeration", "TypeGlissiere", g,
          "Baguettes collées contre les côtés, ou rainures gravées dans les côtés "
          "(planches de 5 mm et plus)")
        self._liste(obj, "TypeGlissiere")
        a(obj, "App::PropertyLength", "ProfondeurRainure", g,
          "Rainures gravées : profondeur visée ; 0 = 40 % de l'épaisseur. Le laser la donne "
          "avec ses passes, à mesurer sur la pièce test", 0.0)
        a(obj, "App::PropertyLength", "JeuFondRainure", g,
          "Rainures gravées : espace entre le bord du couvercle et le fond de chaque rainure", 0.5)
        a(obj, "App::PropertyLength", "HauteurBaguette", g,
          "Hauteur de bois au-dessus du couvercle : celle des baguettes (celles du dessous "
          "font la même), ou de la bande au-dessus des rainures", 5.0)
        a(obj, "App::PropertyLength", "JeuGlissiere", g,
          "Jeu au-dessus du couvercle (rainure moins couvercle) et, avec des baguettes, de chaque côté ; plus grand = coulisse plus libre", 0.3)
        a(obj, "App::PropertyLength", "ChanfreinCouvercle", g,
          "0 = sans. Chanfrein à 45° aux deux coins arrière du couvercle, pour guider "
          "son entrée dans la glissière", 0.5)
        a(obj, "App::PropertyEnumeration", "PriseCouvercle", g,
          "Pouce gravé : creux rond gravé près du bord avant (réglages dans Laser poches). "
          "Trou : rond découpé, pour le doigt. Aucune")
        self._liste(obj, "PriseCouvercle")
        a(obj, "App::PropertyLength", "DiametrePrise", g, "Diamètre du creux ou du trou", 14.0)

        g = "Deux parties"
        a(obj, "App::PropertyLength", "HauteurHaut", g,
          "Hauteur extérieure de la partie haute ; 0 = un tiers de la hauteur totale. "
          "Le bas prend le reste", 0.0)
        a(obj, "App::PropertyString", "HauteursHautBas", g,
          "Hauteurs extérieures des deux parties (calculé)")
        obj.setEditorMode("HauteursHautBas", 1)
        a(obj, "App::PropertyEnumeration", "Assemblage", g,
          "Bordure intérieure : bandes collées dans le bas, qui dépassent et guident le haut. "
          "Charnières extérieures : trous pour deux charnières derrière et un fermoir devant. "
          "Charnières et bordure : les deux")
        self._liste(obj, "Assemblage")
        a(obj, "App::PropertyLength", "DepassementBordure", g,
          "De combien la bordure dépasse du bas ; 0 = automatique (5 mm, moins s'il y a "
          "des ferrures)", 0.0)
        a(obj, "App::PropertyLength", "DescenteBordure", g,
          "De combien la bordure descend dans le bas ; 0 = jusqu'au fond (elle se place "
          "alors toute seule au collage)", 0.0)
        a(obj, "App::PropertyLength", "PositionCharniere", g,
          "Du côté de la boîte au milieu de chaque charnière ; 0 = un quart de la longueur", 0.0)
        a(obj, "App::PropertyLength", "EntraxeCharniere", g,
          "Entre les deux trous d'une même aile de charnière", 11.0)
        a(obj, "App::PropertyLength", "DistanceCharniere", g,
          "Du joint entre haut et bas (axe de la charnière) aux trous", 4.75)
        a(obj, "App::PropertyBool", "Fermoir", g, "Percer aussi les trous du fermoir, devant", True)
        a(obj, "App::PropertyLength", "EntraxeFermoirHaut", g,
          "Entre les deux trous de la partie haute du fermoir ; 0 = un seul trou", 21.0)
        a(obj, "App::PropertyLength", "DistanceFermoirHaut", g,
          "Du joint aux trous de la partie haute du fermoir", 4.4)
        a(obj, "App::PropertyLength", "EntraxeFermoirBas", g,
          "Entre les deux trous de la partie basse du fermoir ; 0 = un seul trou", 21.0)
        a(obj, "App::PropertyLength", "DistanceFermoirBas", g,
          "Du joint aux trous de la partie basse du fermoir", 4.1)
        a(obj, "App::PropertyLength", "DiametreTrouFerrure", g,
          "Diamètre des trous dans les parois (avant-trous des vis)", 1.5)
        a(obj, "App::PropertyBool", "CalesFerrures", g,
          "Ajouter des cales à coller derrière les ferrures, pour que les vis ne "
          "ressortent pas dans la boîte", True)

        _ajoute_reglages_poches(obj, "Laser poches")
        _ajoute_reglages_rainures(obj, "Laser poches")
        for nom in ("PuissancePoche", "VitessePoche", "PassesPoche"):
            if obj.getGroupOfProperty(nom) != "Laser poches":  # anciennes boîtes
                obj.setGroupOfProperty(nom, "Laser poches")

        a(obj, "App::PropertyString", "Etat", "Infos", "Message du dernier calcul")
        obj.setEditorMode("Etat", 1)
        a(obj, "App::PropertyStringList", "Pieces", "Infos", "Pièces générées")
        obj.setEditorMode("Pieces", 1)
        a(obj, "App::PropertyLength", "LanguetteUtilisee", "Infos",
          "Largeur de languette réellement utilisée (couvercle seulement)")
        obj.setEditorMode("LanguetteUtilisee", 1)
        self._montre_groupes(obj)

    def _liste(self, obj, prop, defaut=None, anciens={}):
        """Remplit une liste déroulante, dans la langue de l'atelier, en gardant
        le choix courant (un document peut venir d'une autre langue)."""
        choix = core.CHOIX[prop]
        ancien = obj.getEnumerationsOfProperty(prop)
        if ancien == langue.liste(choix):
            return
        actuel = core.choix(obj, prop) if ancien else defaut
        actuel = anciens.get(actuel, actuel)
        if actuel not in choix:
            actuel = defaut or choix[0]

        def remplit(o):
            setattr(o, prop, langue.liste(choix))
            setattr(o, prop, tr(actuel))
        self._sans_effet(obj, remplit)

    # Groupes propres à certains styles : cachés pour les autres.
    GROUPES_STYLE = {
        "Couvercle": ("Couvercle",),
        "Glissière": ("Glissière",),
        "Deux parties": ("Deux parties",),
        "Laser poches": ("Couvercle", "Glissière"),
    }

    # Propriétés sans effet pour certains choix, cachées aussi.
    SELON_CHOIX = (
        ("Assemblage", ("Bordure intérieure", "Charnières et bordure"),
         ("DepassementBordure", "DescenteBordure")),
        ("Assemblage", ("Charnières extérieures", "Charnières et bordure"),
         ("PositionCharniere", "EntraxeCharniere", "DistanceCharniere", "Fermoir",
          "EntraxeFermoirHaut", "DistanceFermoirHaut", "EntraxeFermoirBas",
          "DistanceFermoirBas", "DiametreTrouFerrure", "CalesFerrures")),
        ("TypeGlissiere", ("Rainures gravées",), ("ProfondeurRainure", "JeuFondRainure")),
    )

    def _montre_groupes(self, obj):
        caches = set()
        style = core.choix(obj, "Style")
        for choix, valeurs, props in self.SELON_CHOIX:
            if choix in obj.PropertiesList and core.choix(obj, choix) not in valeurs:
                caches.update(props)
        for prop in obj.PropertiesList:
            styles = self.GROUPES_STYLE.get(obj.getGroupOfProperty(prop))
            if styles and prop != "HauteursHautBas":
                obj.setEditorMode(prop, 0 if style in styles and prop not in caches else 2)
        if "HauteursHautBas" in obj.PropertiesList:
            obj.setEditorMode("HauteursHautBas", 1 if style == "Deux parties" else 3)

    # -- liaisons préréglage <-> valeur
    LIENS = (
        ("Ajustement", "Jeu", core.PRESETS_AJUSTEMENT),
        ("FermetureLanguette", "JeuLanguette", core.PRESETS_FERMETURE),
    )

    def _sans_effet(self, obj, fonction):
        """Exécute fonction(obj) sans déclencher les liaisons de onChanged."""
        ancien = getattr(self, "_verrou", False)
        self._verrou = True
        try:
            fonction(obj)
        finally:
            self._verrou = ancien

    def onChanged(self, obj, prop):
        if getattr(self, "_verrou", False):
            return
        if (prop in ("Style", "Assemblage", "TypeGlissiere")
                and obj.getEnumerationsOfProperty("Style") == langue.liste(core.STYLES)):
            self._montre_groupes(obj)
            return
        if prop == "Materiau" and obj.Materiau != tr(prefs.AUCUN):
            prefs.applique_materiau(obj, obj.Materiau)
            return
        if prop in ("Aimants", "DiametreAimant", "EpaisseurAimant"):
            self._sans_effet(obj, lambda o: self._lie_aimants(o, prop))
            return
        for choix, valeur, presets in self.LIENS:
            if prop not in (choix, valeur):
                continue
            if not hasattr(obj, choix) or not hasattr(obj, valeur):
                return
            self._verrou = True
            try:
                courant = core.choix(obj, choix)
                if prop == choix and courant in presets:
                    setattr(obj, valeur, presets[courant])
                elif prop == valeur:
                    v = getattr(obj, valeur)
                    attendu = presets.get(courant)
                    if attendu is None or abs(attendu - v) > 1e-9:
                        for nom, val in presets.items():
                            if abs(val - v) < 1e-9:
                                setattr(obj, choix, tr(nom))
                                break
                        else:
                            setattr(obj, choix, tr("Personnalisé"))
            finally:
                self._verrou = False

    def reglages_poches(self, obj):
        gravures = core.gravures_boite(core.Params.depuis_objet(obj))
        fermes = [a for liste in gravures.values() for a in liste if a.isClosed()]
        # même ordre que l'export .lac : les ronds, puis les rainures
        ronds = sum(a.ShapeType == "Edge" for a in fermes)
        return ([_reglages_laser(obj.PuissancePoche, obj.VitessePoche, obj.PassesPoche)] * ronds
                + [_reglages_laser(obj.PuissanceRainure or obj.PuissancePoche,
                                   obj.VitesseRainure or obj.VitessePoche,
                                   obj.PassesRainure or obj.PassesPoche)]
                * (len(fermes) - ronds))

    def _lie_aimants(self, obj, prop):
        if "EpaisseurAimant" not in obj.PropertiesList:
            return  # objet en cours de création
        presets = core.PRESETS_AIMANTS
        if prop == "Aimants":
            if core.choix(obj, "Aimants") in presets:
                obj.DiametreAimant, obj.EpaisseurAimant = presets[core.choix(obj, "Aimants")]
        elif core.choix(obj, "Aimants") != "Aucun":
            cotes = (float(obj.DiametreAimant), float(obj.EpaisseurAimant))
            noms = [n for n, c in presets.items()
                    if all(abs(u - v) < 1e-6 for u, v in zip(c, cotes))]
            obj.Aimants = tr(noms[0] if noms else "Personnalisé")

    def pieces(self, obj):
        return core.construit_boite(core.Params.depuis_objet(obj))

    def gravures(self, obj):
        return core.gravures_boite(core.Params.depuis_objet(obj))

    def planches(self, obj, avec_kerf=True, espacement=5.0):
        p = core.Params.depuis_objet(obj)
        p.creuser = False  # on découpe des pièces pleines ; les poches sont à graver
        return core.planches(p, core.construit_boite(p), core.gravures_boite(p),
                             avec_kerf, espacement)

    def execute(self, obj):
        p = core.Params.depuis_objet(obj)
        obj.HauteursHautBas = (tr("haut %s, bas %s mm") % (core.nombre(p.h_haut()), core.nombre(p.h_bas()))
                               if p.style == "Deux parties" else "")
        obj.TailleInterieure = p.texte_interieur()
        obj.TailleExterieure = p.texte_exterieur()
        try:
            pcs = core.construit_boite(p)
        except core.ErreurBoite as err:
            obj.Etat = str(err)
            App.Console.PrintError("Leezerd : %s\n" % err)
            obj.Shape = Part.Shape()
            return
        # les poches d'aimants (cercles) sont déjà creusées dans le solide
        traits = [a for liste in core.gravures_boite(p).values() for a in liste
                  if not a.isClosed()]
        obj.Shape = Part.makeCompound([s for _, s in pcs] + traits)
        obj.Pieces = [core.nom_piece(n) for n, _ in pcs]
        obj.LanguetteUtilisee = core.largeur_languette(p) if p.style == "Couvercle" else 0.0
        if p.avertissements:
            obj.Etat = tr("OK, attention : ") + " ; ".join(p.avertissements)
            App.Console.PrintWarning("Leezerd : %s\n" % obj.Etat)
        else:
            obj.Etat = "OK"

    def onDocumentRestored(self, obj):
        self.ajoute_proprietes(obj)

    def dumps(self):
        return None

    def loads(self, state):
        self.Type = "BoiteLaser"
        return None

    __getstate__, __setstate__ = dumps, loads  # FreeCAD 0.19 à 0.21


# =================================================================== À plat


class APlat:
    """Pièces de la boîte mises à plat, kerf compris, prêtes à exporter."""

    def __init__(self, obj, source):
        obj.Proxy = self
        self.Type = "BoiteLaserAPlat"
        _ajoute(obj, "App::PropertyLink", "Source", "Mise à plat", "Boîte d'origine")
        obj.Source = source
        _ajoute(obj, "App::PropertyLength", "Espacement", "Mise à plat",
                        "Écart entre les pièces", 5.0)
        _ajoute(obj, "App::PropertyBool", "AppliquerKerf", "Mise à plat",
                        "Décaler les contours de kerf/2 (valeur prise sur la boîte)", True)

    def reglages_poches(self, obj):
        return reglages_poches(obj.Source) if obj.Source else []

    def execute(self, obj):
        src = obj.Source
        if src is None or not hasattr(src, "Proxy") or not hasattr(src.Proxy, "pieces"):
            obj.Shape = Part.Shape()
            return
        try:
            planches = src.Proxy.planches(src, obj.AppliquerKerf, float(obj.Espacement))
        except core.ErreurBoite as err:
            App.Console.PrintError(tr("Mise à plat : %s") % err + "\n")
            obj.Shape = Part.Shape()
            return
        obj.Shape = Part.makeCompound(
            [forme for _, _, faces, traits in planches for _, forme in faces + traits])

    def fichiers(self, obj):
        """[(suffixe du nom, forme, réglages des poches)], un fichier par planche."""
        src = obj.Source
        planches = src.Proxy.planches(src, obj.AppliquerKerf, float(obj.Espacement))
        res = []
        for ep, libelle, faces, traits in planches:
            suffixe = ("_%s_%s mm" % ("-".join(tr(m) for m in libelle.split("-")), ("%.2f" % ep).rstrip("0").rstrip("."))
                       if len(planches) > 1 else "")
            # ronds et rainures peuvent être sur deux planches
            tous = reglages_poches(obj)
            genres = {a.ShapeType for _, a in traits if a.isClosed()}
            ronds = sum(a.ShapeType == "Edge" and a.isClosed()
                        for _, _, _, ts in planches for _, a in ts)
            poches = ((tous[:ronds] if "Edge" in genres else [])
                      + (tous[ronds:] if "Wire" in genres else []))
            res.append((suffixe.replace(" ", ""), Part.makeCompound(
                [f for _, f in faces] + [a for _, a in traits]), poches))
        return res

    def dumps(self):
        return None

    def loads(self, state):
        self.Type = "BoiteLaserAPlat"
        return None

    __getstate__, __setstate__ = dumps, loads  # FreeCAD 0.19 à 0.21


# =================================================================== Pièce test


class PieceTest:
    """Tenon + une série de créneaux de jeux croissants, pour régler le serrage."""

    def __init__(self, obj):
        obj.Proxy = self
        self.Type = "BoiteLaserPieceTest"
        self.ajoute_proprietes(obj)

    def ajoute_proprietes(self, obj, jeux_rainures=(0.2, 0.3, 0.4)):
        g = "Pièce test"
        _ajoute(obj, "App::PropertyLength", "Epaisseur", g, "Épaisseur du matériau", 3.0)
        _ajoute(obj, "App::PropertyLength", "LargeurCreneau", g, "Largeur du tenon", 10.5)
        _ajoute(obj, "App::PropertyFloat", "JeuMin", g,
                "Jeu du créneau n° 1 (1 trou, le plus serré), en mm", -0.10)
        _ajoute(obj, "App::PropertyFloat", "PasJeu", g,
                "Écart de jeu d'un créneau au suivant, en mm", 0.05)
        _ajoute(obj, "App::PropertyInteger", "NombreCreneaux", g,
                "Nombre de créneaux (repérés par 1, 2, 3… trous)", 5)
        _ajoute(obj, "App::PropertyFloat", "Kerf", g, "Largeur du trait laser en mm", 0.35)
        _ajoute(obj, "App::PropertyFloatList", "DiametresAimants", g,
                "Diamètres d'aimants à essayer, une rangée de poches chacun (vide = aucune)",
                [c[0] for c in core.PRESETS_AIMANTS.values()])
        _ajoute(obj, "App::PropertyFloatList", "JeuxAimants", g,
                "Jeux à essayer : diamètre de la poche moins celui de l'aimant, en mm",
                [0.0, 0.1, 0.2])
        _ajoute(obj, "App::PropertyFloatList", "PuissancesPoches", g,
                "Puissances du laser à essayer, en % : une par colonne de poches depuis le "
                "petit trou ; une seule valeur vaut pour toutes ; vide = réglage du "
                "matériau dans Bambu Suite. Écrit dans l'export .lac seulement", [])
        _ajoute_reglages_poches(obj, g, puissance=False)
        _ajoute(obj, "App::PropertyLength", "EpaisseurCouvercle", g,
                "0 = comme Epaisseur. Épaisseur du couvercle à glisser dans les rainures", 0.0)
        _ajoute(obj, "App::PropertyFloatList", "JeuxRainures", g,
                "Rainures de glissière à essayer : hauteur de la rainure moins épaisseur du "
                "couvercle, en mm (vide = aucune)", list(jeux_rainures))
        _ajoute(obj, "App::PropertyIntegerList", "PassesRainures", g,
                "Nombre de passes de chaque rainure depuis le petit trou, pour comparer les "
                "profondeurs. Écrit dans l'export .lac seulement", [2, 3, 4])
        _ajoute_reglages_rainures(obj, g, passes=False)
        _ajoute(obj, "App::PropertyStringList", "Reperes", "Infos",
                "Jeu de chaque créneau selon le nombre de trous")
        obj.setEditorMode("Reperes", 1)
        for ancien in ("Jeu",):
            if ancien in obj.PropertiesList:
                obj.removeProperty(ancien)

    def onDocumentRestored(self, obj):
        self.ajoute_proprietes(obj, ())  # une ancienne pièce test reste telle quelle

    def reglages_poches(self, obj):
        # même ordre que core.piece_test : diamètre par diamètre, jeu par jeu
        puissances = list(obj.PuissancesPoches)
        res = []
        for d in obj.DiametresAimants:
            for i, j in enumerate(obj.JeuxAimants):
                if d > 0 and d + j > 0:
                    w = puissances[min(i, len(puissances) - 1)] if puissances else 0
                    res.append(_reglages_laser(w, obj.VitessePoche, obj.PassesPoche))
        passes = list(obj.PassesRainures)
        for i, j in enumerate(j for j in obj.JeuxRainures if j > -0.5):
            n = passes[min(i, len(passes) - 1)] if passes else obj.PassesPoche
            res.append(_reglages_laser(
                obj.PuissanceRainure or (max(puissances) if puissances else 0),
                obj.VitesseRainure or obj.VitessePoche, n))
        return res

    def execute(self, obj):
        n = max(1, min(12, obj.NombreCreneaux))
        faces, poches = core.piece_test(
            float(obj.Epaisseur), float(obj.LargeurCreneau),
            float(obj.JeuMin), float(obj.PasJeu), n, float(obj.Kerf),
            diametres=list(obj.DiametresAimants), jeux_aimant=list(obj.JeuxAimants),
            jeux_rainure=list(obj.JeuxRainures), e_couvercle=float(obj.EpaisseurCouvercle),
        )
        obj.Shape = Part.makeCompound([f for _, f in faces] + poches)
        obj.Reperes = [
            (tr("%d trous : jeu %+.2f mm") if i else tr("%d trou : jeu %+.2f mm")) % (i + 1, j)
            for i, j in enumerate(core.jeux_test(float(obj.JeuMin), float(obj.PasJeu), n))
        ]
        jr = [j for j in obj.JeuxRainures if j > -0.5]
        if len(poches) > len(jr):
            obj.Reperes = obj.Reperes + [
                tr("Aimant %g, depuis le petit trou : jeu %s mm") % (
                    d, ", ".join("%+.2f" % j for j in obj.JeuxAimants))
                for d in obj.DiametresAimants if d > 0
            ]
        if jr:
            passes = list(obj.PassesRainures)
            obj.Reperes = obj.Reperes + [tr("Rainures, depuis le petit trou : ") + ", ".join(
                tr("jeu %+.2f mm%s") % (j, tr(" en %d passes") % passes[min(i, len(passes) - 1)]
                                    if passes else "") for i, j in enumerate(jr))]

    def dumps(self):
        return None

    def loads(self, state):
        self.Type = "BoiteLaserPieceTest"
        return None

    __getstate__, __setstate__ = dumps, loads  # FreeCAD 0.19 à 0.21


# =================================================================== Vues


class VueBoiteLaser:
    def __init__(self, vobj, nom_icone):
        vobj.Proxy = self
        self.nom_icone = nom_icone

    def attach(self, vobj):
        self.Object = vobj.Object

    def getIcon(self):
        return icone(getattr(self, "nom_icone", "boite"))

    def claimChildren(self):
        return []

    def dumps(self):
        return getattr(self, "nom_icone", "boite")

    def loads(self, state):
        self.nom_icone = state or "boite"
        return None

    __getstate__, __setstate__ = dumps, loads  # FreeCAD 0.19 à 0.21


class VueMontage(VueBoiteLaser):
    """Vue d'une partie de coffret monté : bois et laiton."""

    def __init__(self, vobj):
        super().__init__(vobj, "montage")

    def updateData(self, obj, prop):
        if prop != "Shape":
            return
        import boitelaser_montage as montage
        n = len(obj.Shape.Faces)
        en_bois = getattr(obj.Proxy, "faces_bois", 0)
        if en_bois and n > en_bois:
            obj.ViewObject.DiffuseColor = ([montage.BOIS] * en_bois
                                           + [montage.LAITON] * (n - en_bois))


# =================================================================== Création


def cree_boite(doc=None, nom=None):
    doc = doc or App.ActiveDocument or App.newDocument()
    obj = doc.addObject("Part::FeaturePython", nom or tr("Boite"))
    Boite(obj)
    prefs.applique_defauts(obj)
    if App.GuiUp:
        VueBoiteLaser(obj.ViewObject, "boite")
        obj.ViewObject.ShapeColor = (0.85, 0.68, 0.45)
        obj.ViewObject.LineColor = (0.45, 0.30, 0.15)
    doc.recompute()
    return obj


def cree_a_plat(source, doc=None):
    doc = doc or source.Document
    obj = doc.addObject("Part::FeaturePython", source.Name + "_APlat")
    obj.Label = tr("%s à plat") % source.Label
    APlat(obj, source)
    obj.Placement.Base = App.Vector(core.Params.depuis_objet(source).L + 30.0, 0, 0)
    if App.GuiUp:
        VueBoiteLaser(obj.ViewObject, "aplat")
        obj.ViewObject.ShapeColor = (0.92, 0.80, 0.62)
        obj.ViewObject.LineColor = (0.85, 0.0, 0.0)
        obj.ViewObject.LineWidth = 1.5
    doc.recompute()
    return obj


def cree_piece_test(doc=None, depuis=None):
    doc = doc or App.ActiveDocument or App.newDocument()
    obj = doc.addObject("Part::FeaturePython", "PieceTest")
    obj.Label = tr("Pièce test")
    PieceTest(obj)
    if depuis is not None:
        obj.Epaisseur = depuis.Epaisseur
        obj.LargeurCreneau = depuis.LargeurCreneau
        obj.Kerf = depuis.Kerf
        obj.VitessePoche = depuis.VitessePoche
        obj.PassesPoche = depuis.PassesPoche
        obj.EpaisseurCouvercle = depuis.EpaisseurCouvercle
        obj.PuissanceRainure = depuis.PuissanceRainure
        obj.VitesseRainure = depuis.VitesseRainure
        if depuis.PuissancePoche > 0:
            obj.PuissancesPoches = [depuis.PuissancePoche]
        if core.choix(depuis, "Aimants", "Aucun") != "Aucun":
            obj.DiametresAimants = [float(depuis.DiametreAimant)]
        obj.Placement.Base = App.Vector(0, -60.0, 0)
    else:
        prefs.applique_defauts(obj, ("Epaisseur", "LargeurCreneau", "Kerf", "VitessePoche", "PassesPoche",
                                    "PuissanceRainure", "VitesseRainure"))
        puissance = prefs.defauts().get("PuissancePoche", 0)
        if puissance > 0:
            obj.PuissancesPoches = [puissance]
    if App.GuiUp:
        VueBoiteLaser(obj.ViewObject, "test")
        obj.ViewObject.ShapeColor = (0.92, 0.80, 0.62)
        obj.ViewObject.LineColor = (0.85, 0.0, 0.0)
        obj.ViewObject.LineWidth = 1.5
    doc.recompute()
    return obj
