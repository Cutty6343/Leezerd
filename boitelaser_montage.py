# -*- coding: utf-8 -*-
# SPDX-License-Identifier: LGPL-2.1-or-later
# Copyright (C) 2026 Cutty6343
"""Coffret monté : le bas et le haut d'une boîte en deux parties, avec leurs
ferrures, en deux objets séparés pour les ouvrir ou les relier dans Assembly.

Les ferrures sont simplifiées. Leurs trous suivent les cotes de la boîte ; le
reste (épaisseurs, contours) est relevé sur de petites ferrures en laiton et
ne sert qu'à l'affichage : rien d'ici ne part à la découpe.
"""

import FreeCAD as App
import Part

import boitelaser_core as core
from boitelaser_langue import tr

V = App.Vector

EP_PLAQUE = 0.7
RAYON_NOEUD = 1.2  # charnon : l'axe est à cette distance de la paroi arrière
JEU_NOEUD = 0.1
LAITON = (0.72, 0.53, 0.20)
BOIS = (0.85, 0.68, 0.45)


def axe_charniere(p):
    """Point de l'axe des charnières (parallèle à X)."""
    return V(0, p.l + RAYON_NOEUD, p.h_bas())


def _plaque(points, y0, y1):
    """Plaque verticale : contour (x, z) extrudé de y0 à y1."""
    fil = Part.makePolygon([V(x, y0, z) for x, z in points + points[:1]])
    return Part.Face(fil).extrude(V(0, y1 - y0, 0))


def _vis(p, x, z, arriere):
    """Vis : tête posée sur la ferrure, tige dans la paroi et la cale."""
    y, sens = (p.l + EP_PLAQUE, 1.0) if arriere else (-EP_PLAQUE, -1.0)
    fond = 2 * p.e if p.cales or p.bordure else p.e
    tete = Part.makeCylinder(1.9, 0.4, V(x, y, z), V(0, sens, 0))
    tige = Part.makeCylinder(p.trou_ferrure / 2.0, EP_PLAQUE + fond - 0.2,
                             V(x, y, z), V(0, -sens, 0))
    return tete.fuse(tige)


def _abscisses(x, entraxe):
    return (x - entraxe / 2.0, x + entraxe / 2.0) if entraxe > 0 else (x,)


def _aile(p, x, entraxe, dist, bas):
    """Une aile de charnière avec ses charnons (3 pour le bas, 2 pour le haut)."""
    zj, s = p.h_bas(), -1.0 if bas else 1.0
    demi = entraxe / 2.0 + 2.5
    y0 = p.l
    bord, loin = zj + s * (RAYON_NOEUD + JEU_NOEUD), zj + s * (dist + 2.0)
    pas = 2 * demi / 5.0
    formes = [core._box(x - demi, x + demi, y0, y0 + EP_PLAQUE, min(bord, loin), max(bord, loin))]
    for i in (0, 2, 4) if bas else (1, 3):
        a = x - demi + i * pas
        b = x - demi + (i + 1) * pas
        formes.append(core._box(a, b, y0, y0 + EP_PLAQUE, min(zj, bord), max(zj, bord)))
        formes.append(Part.makeCylinder(RAYON_NOEUD, b - a, V(a, y0 + RAYON_NOEUD, zj), V(1, 0, 0)))
    return core._nettoie(core._fusion(formes))


def _bras(x, demi, z):
    """Contour (x, z) d'une patte de fermoir, à bouts pointus."""
    return [(x - demi, z), (x - demi + 3.0, z - 2.6), (x + demi - 3.0, z - 2.6),
            (x + demi, z), (x + demi - 3.0, z + 2.6), (x - demi + 3.0, z + 2.6)]


def _fermoir(p, x, entraxe, dist, bas):
    zj, s = p.h_bas(), -1.0 if bas else 1.0
    z = zj + s * dist
    bras = _plaque(_bras(x, entraxe / 2.0 + 3.7, z), -EP_PLAQUE, 0.0)
    corps = max(6.0, 0.6 * entraxe) / 2.0
    a, b = sorted((zj + s * 0.2, z + s * 2.7))
    if bas:
        return bras.fuse(core._box(x - corps, x + corps, -EP_PLAQUE, 0.0, a, b))
    # le haut porte le volet à bouton, qui recouvre la partie basse
    y0, y1 = -EP_PLAQUE - 1.3, -EP_PLAQUE - 0.5
    bout = zj - p.distance_fermoir_bas - 4.3
    c = 1.5
    volet = _plaque([(x - corps, z), (x - corps, bout + c), (x - corps + c, bout),
                     (x + corps - c, bout), (x + corps, bout + c), (x + corps, z)], y0, y1)
    return core._fusion([
        bras, core._box(x - corps, x + corps, -EP_PLAQUE, 0.0, a, b),
        core._box(x - corps, x + corps, y0, -EP_PLAQUE + 0.1, z - 1.0, z + 2.0), volet,
        Part.makeSphere(1.8, V(x, y0, zj - p.distance_fermoir_bas), V(0, -1, 0), 0, 90, 360)])


def ferrures(p, haut):
    """Ferrures vissées sur une des deux parties, boîte fermée."""
    res = []
    for nom, x, entraxe, dist, face, bas in core.ferrures(p):
        if bas == haut:
            continue
        arriere = face == "Arrière"
        res.append((_aile if arriere else _fermoir)(p, x, entraxe, dist, bas))
        z = p.h_bas() + (-dist if bas else dist)
        res += [_vis(p, xv, z, arriere) for xv in _abscisses(x, entraxe)]
    return res


def bois(p, haut):
    return [s for n, s in core.construit_boite(p)
            if (n == "Dessus" or n.endswith(" haut")) == haut]


class Partie:
    """Le bas ou le haut du coffret, avec ses ferrures."""

    def __init__(self, obj, source, haut):
        obj.Proxy = self
        self.Type = "BoiteLaserMontage"
        self.haut = haut
        g = "Coffret monté"
        obj.addProperty("App::PropertyLink", "Source", g, "Boîte d'origine")
        obj.Source = source
        if haut:
            obj.addProperty("App::PropertyAngle", "Ouverture", g,
                            "Angle d'ouverture du haut, de 0 (fermé) à 180°. Laisser 0 pour "
                            "relier les deux parties dans Assembly")

    def execute(self, obj):
        self.faces_bois = 0
        if obj.Source is None:
            obj.Shape = Part.Shape()
            return
        p = core.Params.depuis_objet(obj.Source)
        try:
            if not p.ferrures:
                raise core.ErreurBoite(tr("Cette boîte n'a pas de charnières extérieures."))
            pieces = bois(p, self.haut)
        except core.ErreurBoite as err:
            App.Console.PrintError("Leezerd : %s\n" % err)
            obj.Shape = Part.Shape()
            return
        self.faces_bois = sum(len(s.Faces) for s in pieces)
        pieces += ferrures(p, self.haut)
        if self.haut and float(obj.Ouverture):
            angle = max(0.0, min(180.0, float(obj.Ouverture)))
            # pièce par pièce : FreeCAD remplace le placement de la forme entière
            pieces = [s.copy() for s in pieces]
            for s in pieces:
                s.rotate(axe_charniere(p), V(1, 0, 0), -angle)
        obj.Shape = Part.makeCompound(pieces)

    def dumps(self):
        return self.haut

    def loads(self, state):
        self.Type = "BoiteLaserMontage"
        self.haut = bool(state)
        self.faces_bois = 0

    __getstate__, __setstate__ = dumps, loads  # FreeCAD 0.19 à 0.21


def cree_montage(source):
    """Crée (ou retrouve) les deux parties ; renvoie (bas, haut)."""
    doc = source.Document
    parties = {}
    for o in source.InList:
        proxy = getattr(o, "Proxy", None)
        if getattr(proxy, "Type", "") == "BoiteLaserMontage":
            parties[proxy.haut] = o
    for haut in (False, True):
        if haut in parties:
            continue
        obj = doc.addObject("Part::FeaturePython", source.Name + ("_Haut" if haut else "_Bas"))
        obj.Label = (tr("%s haut, monté") if haut else tr("%s bas, monté")) % source.Label
        Partie(obj, source, haut)
        obj.Placement = source.Placement
        if App.GuiUp:
            from boitelaser_objets import VueMontage
            VueMontage(obj.ViewObject)
        parties[haut] = obj
    doc.recompute()
    return parties[False], parties[True]


# ------------------------------------------------------------ atelier Assembly


def _cercle_joint(obj, p):
    """Arête ronde au contact du premier charnon du bas et du premier du haut."""
    x = core.ferrures(p)[0][1] - (p.entraxe_charniere / 2.0 + 2.5) * 3.0 / 5.0
    centre = axe_charniere(p) + V(x, 0, 0)
    forme = obj.Shape.copy()
    forme.Placement = App.Placement()
    for i, a in enumerate(forme.Edges):
        try:
            c = a.Curve
        except TypeError:  # arête dégénérée (pôle du bouton du fermoir)
            continue
        if (isinstance(c, Part.Circle) and abs(c.Radius - RAYON_NOEUD) < 1e-6
                and (c.Center - centre).Length < 1e-4):
            return "Edge%d" % (i + 1)
    return None


def cree_assemblage(source):
    """Assemblage FreeCAD : le bas fixe, le haut qui tourne sur ses charnières."""
    try:
        import JointObject  # atelier Assembly, fourni avec FreeCAD depuis la 1.0
        import UtilsAssembly
    except ImportError:
        raise core.ErreurBoite(tr("il faut FreeCAD 1.0 ou plus récent."))
    bas, haut = cree_montage(source)
    haut.Ouverture = 0
    doc = source.Document
    doc.recompute()
    p = core.Params.depuis_objet(source)
    aretes = [_cercle_joint(o, p) for o in (bas, haut)]
    if None in aretes:
        raise core.ErreurBoite(tr("Les charnières ne se touchent pas : liaison impossible."))

    asm = doc.addObject("Assembly::AssemblyObject", "Assembly")
    asm.Type = "Assembly"
    asm.Label = tr("Assemblage de %s") % source.Label
    liaisons = asm.newObject("Assembly::JointGroup", "Joints")
    liens = []
    for o in (bas, haut):
        lien = asm.newObject("App::Link", o.Name + "_Lien")
        lien.LinkedObject = o
        lien.Label = o.Label
        lien.Placement = o.Placement
        liens.append(lien)
    doc.recompute()
    fixe = liaisons.newObject("App::FeaturePython", "GroundedJoint")
    JointObject.GroundedJoint(fixe, liens[0])
    pivot = liaisons.newObject("App::FeaturePython", "Revolute")
    JointObject.Joint(pivot, JointObject.JointTypes.index("Revolute"))
    if App.GuiUp:
        JointObject.ViewProviderGroundedJoint(fixe.ViewObject)
        JointObject.ViewProviderJoint(pivot.ViewObject)
        for o in (source, bas, haut):
            o.ViewObject.Visibility = False
    pivot.Label = tr("Charnières")
    if UtilsAssembly.getMovingPart.__code__.co_argcount == 2:
        # FreeCAD 1.0 : références données depuis l'assemblage
        refs = [[asm, ["%s.%s" % (li.Name, a)] * 2] for li, a in zip(liens, aretes)]
    else:
        refs = [[li, [a, a]] for li, a in zip(liens, aretes)]
    pivot.Proxy.setJointConnectors(pivot, refs)
    # 0 = fermé, -180 = haut rabattu contre la paroi arrière
    pivot.AngleMin, pivot.AngleMax = -180, 0
    pivot.EnableAngleMin = pivot.EnableAngleMax = True
    doc.recompute()
    return asm, liens, pivot
