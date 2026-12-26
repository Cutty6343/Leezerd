# -*- coding: utf-8 -*-
# SPDX-License-Identifier: LGPL-2.1-or-later
# Copyright (C) 2026 Cutty6343
"""Géométrie de l'atelier Leezerd (sans interface graphique).

Repère : la boîte occupe [0, L] x [0, l] x [0, H].
  X = longueur, Y = largeur (avant en y = 0, arrière en y = l), Z = hauteur.
Toutes les cotes sont extérieures et en mm.

Principe : chaque panneau part d'une plaque pleine. Là où deux plaques se
chevauchent (arêtes), la zone est découpée en créneaux alternés ; chaque
créneau est attribué à une seule pièce et retiré de l'autre. Le jeu est
réparti : chaque zone retirée est élargie de jeu/4 de chaque côté, de sorte
que créneau femelle - tenon mâle = jeu.
"""

import math

import FreeCAD as App
import Part

import boitelaser_langue as langue
from boitelaser_langue import nom_propriete, tr

V = App.Vector

PRESETS_AJUSTEMENT = {
    "Serré": -0.05,
    "Standard": 0.0,
    "Collé": 0.05,
    "Libre": 0.10,
}
ORDRE_PRESETS = ["Serré", "Standard", "Collé", "Libre", "Personnalisé"]

# Jeu latéral de la languette du couvercle dans l'encoche de la face avant.
PRESETS_FERMETURE = {"Serrée": -0.20, "Libre": 0.30}
ORDRE_FERMETURE = ["Serrée", "Libre", "Personnalisé"]


POSITIONS_FOND = {
    "Affleurant": 0.0,
    "Surélevé ½ épaisseur": 0.5,
    "Surélevé 1 épaisseur": 1.0,
}
ANCIENNES_POSITIONS = {"Surélevé": "Surélevé 1 épaisseur"}


def hauteur_fond(fond, e):
    """Hauteur du dessous du fond au-dessus du bas des parois."""
    fond = ANCIENNES_POSITIONS.get(fond, fond)
    return POSITIONS_FOND.get(fond, 0.0) * e


COTES = ["Extérieures", "Intérieures"]

STYLES = ["Ouverte", "Couvercle", "Glissière", "Deux parties"]
GLISSIERES = ["Baguettes collées", "Rainures gravées"]
EPAISSEUR_MIN_RAINURE = 5.0  # en dessous, simple avertissement
PRISES = ["Pouce gravé", "Trou", "Aucune"]
ASSEMBLAGES = ["Bordure intérieure", "Charnières extérieures", "Charnières et bordure"]


def nombre(x):
    """12.0 -> « 12 », 12.34 -> « 12,3 »."""
    texte = ("%.1f" % x).rstrip("0").rstrip(".")
    return texte if langue.LANGUE == "en" else texte.replace(".", ",")


def texte_cotes(a, b, c):
    return "%s × %s × %s mm" % (nombre(a), nombre(b), nombre(c))


class ErreurBoite(ValueError):
    """Paramètres incohérents (message pour l'utilisateur)."""


# ---------------------------------------------------------------- outils


def _box(x0, x1, y0, y1, z0, z1):
    return Part.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, y0, z0))


def nombre_tenons(longueur, largeur_cible, imposé=0):
    """Nombre de tenons sur un bord : 2n+1 segments égaux, n tenons.

    La règle reproduit les relevés de l'original (40 mm -> 1, 56 -> 2,
    80 -> 3, 90 -> 3, 180 -> 8) avec une largeur cible de 10,5 mm.
    """
    if imposé and imposé > 0:
        return int(imposé)
    n = int(((longueur / largeur_cible) - 1.0) // 2)
    return max(1, n)


def segments(a, b, n):
    """Découpe [a, b] en 2n+1 segments égaux ; renvoie (début, fin, indice)."""
    w = (b - a) / (2 * n + 1)
    return [(a + i * w, a + (i + 1) * w, i) for i in range(2 * n + 1)]


def contour(face):
    """Contour extérieur. Face.OuterWire rend parfois un trou avant FreeCAD 1.0."""
    return max(face.Wires, key=lambda f: f.BoundBox.DiagonalLength)


def _fusion(formes):
    formes = [f for f in formes if f is not None]
    if not formes:
        return None
    if len(formes) == 1:
        return formes[0]
    return formes[0].fuse(formes[1:])


def _nettoie(solide):
    try:
        s = solide.removeSplitter()
    except Exception:
        s = solide
    if s.ShapeType == "Compound" and len(s.Solids) == 1:
        s = s.Solids[0]
    return s


def _prisme_chanfrein(coin, u, v, c, w, longueur):
    """Prisme triangulaire à retirer au coin d'un tenon.

    coin : sommet du coin ; u : direction vers l'intérieur du tenon (le long
    du bout) ; v : direction de la pointe vers la base ; w : direction de
    l'épaisseur, sur `longueur`.
    """
    eps = 0.01
    o = coin - u * eps - v * eps
    a = coin + u * (c + eps) - v * eps
    b = coin - u * eps + v * (c + eps)
    tri = Part.Face(Part.makePolygon([o, a, b, o]))
    return tri.extrude(w * longueur)


def _chanfreins_tenon(bout, cote_a, cote_b, axe_bout, sens_bout, axe_long, w, w0, ep, c):
    """Deux chanfreins aux coins du bout d'un tenon.

    bout : coordonnée du bout le long d'axe_bout ; sens_bout : +1 si la base
    est du côté des coordonnées croissantes ; cote_a < cote_b : bords du tenon
    le long d'axe_long ; w : axe de l'épaisseur, à partir de w0 sur ep.
    """
    def vec(axe, val):
        t = [0.0, 0.0, 0.0]
        t["xyz".index(axe)] = val
        return V(*t)

    res = []
    for bord, sens in ((cote_a, 1.0), (cote_b, -1.0)):
        coin = vec(axe_bout, bout) + vec(axe_long, bord) + vec(w, w0)
        res.append(_prisme_chanfrein(coin, vec(axe_long, sens), vec(axe_bout, sens_bout),
                                     c, vec(w, 1.0), ep))
    return res


# ---------------------------------------------------------------- paramètres

TYPES_CHARNIERE = ["Oreilles", "Vis", "Barrette"]

# Aimants ronds courants : nom -> (diamètre, épaisseur) en mm.
PRESETS_AIMANTS = {"5 × 1": (5.0, 1.0), "6 × 2": (6.0, 2.0)}
ORDRE_AIMANTS = ["Aucun"] + list(PRESETS_AIMANTS) + ["Personnalisé"]


# Attribut de Params <-> propriété de l'objet, pour les options de la 1.0.
PROPRIETES_1_0 = [
    ("e_fond", "EpaisseurFond"),
    ("e_couvercle", "EpaisseurCouvercle"),
    ("kerf_fond", "KerfFond"),
    ("kerf_couvercle", "KerfCouvercle"),
    ("glissiere", "TypeGlissiere"),
    ("profondeur_rainure", "ProfondeurRainure"),
    ("jeu_fond_rainure", "JeuFondRainure"),
    ("hauteur_baguette", "HauteurBaguette"),
    ("jeu_glissiere", "JeuGlissiere"),
    ("chanfrein_couvercle", "ChanfreinCouvercle"),
    ("prise", "PriseCouvercle"),
    ("diametre_prise", "DiametrePrise"),
    ("hauteur_haut", "HauteurHaut"),
    ("assemblage", "Assemblage"),
    ("depassement_bordure", "DepassementBordure"),
    ("descente_bordure", "DescenteBordure"),
    ("position_charniere", "PositionCharniere"),
    ("entraxe_charniere", "EntraxeCharniere"),
    ("distance_charniere", "DistanceCharniere"),
    ("fermoir", "Fermoir"),
    ("entraxe_fermoir_haut", "EntraxeFermoirHaut"),
    ("distance_fermoir_haut", "DistanceFermoirHaut"),
    ("entraxe_fermoir_bas", "EntraxeFermoirBas"),
    ("distance_fermoir_bas", "DistanceFermoirBas"),
    ("trou_ferrure", "DiametreTrouFerrure"),
    ("cales", "CalesFerrures"),
]


# Listes déroulantes des boîtes, en français (voir boitelaser_langue).
CHOIX = {
    "Cotes": COTES,
    "Style": STYLES,
    "PositionFond": list(POSITIONS_FOND),
    "Ajustement": ORDRE_PRESETS,
    "FermetureLanguette": ORDRE_FERMETURE,
    "TypeCharniere": TYPES_CHARNIERE,
    "Aimants": ORDRE_AIMANTS,
    "TypeGlissiere": GLISSIERES,
    "PriseCouvercle": PRISES,
    "Assemblage": ASSEMBLAGES,
}


def choix(obj, prop, defaut=""):
    """Choix courant d'une liste déroulante, en français."""
    return langue.canonique(CHOIX[prop], getattr(obj, prop, defaut))


class Params:
    """Valeurs numériques lues sur l'objet FreeCAD (ou données à la main)."""

    def __init__(self, **kw):
        self.L = 100.0
        self.l = 76.0
        self.H = 50.0
        self.e = 3.0
        self.style = "Ouverte"  # ou "Couvercle"
        self.fond = "Affleurant"  # voir POSITIONS_FOND
        self.largeur_creneau = 10.5
        self.n_long = 0
        self.n_larg = 0
        self.n_haut = 0
        self.jeu = 0.05
        self.kerf = 0.35
        self.jeu_couvercle = 0.3
        self.largeur_languette = 0.0  # 0 = L/3
        self.saillie_languette = 4.0
        self.jeu_languette = -0.20
        self.chanfrein = 0.4
        self.chanfrein_encoche = 0.5
        self.charniere = "Oreilles"  # voir TYPES_CHARNIERE
        self.diametre_vis = 2.8  # trou de passage dans les côtés
        self.jeu_barrette = 0.5  # entre la barrette et le haut de la paroi arrière
        self.aimants = False
        self.diametre_aimant = 5.0
        self.epaisseur_aimant = 1.0
        self.jeu_aimant = 0.1  # logement moins aimant, sur le diamètre
        self.bord_aimant = 1.0  # du bord avant du couvercle au logement
        self.cote_aimant = 5.0  # du bord latéral du couvercle au logement
        # épaisseurs et kerf des pièces prises dans une autre planche (0 = parois)
        self.e_fond = 0.0
        self.e_couvercle = 0.0
        self.kerf_fond = 0.0
        self.kerf_couvercle = 0.0
        # couvercle à glissière
        self.glissiere = "Baguettes collées"  # voir GLISSIERES
        self.profondeur_rainure = 0.0  # 0 = 40 % de l'épaisseur
        self.jeu_fond_rainure = 0.5
        self.creuser = True  # False : pièces sans leurs gravures, pour la découpe
        self.hauteur_baguette = 5.0
        self.jeu_glissiere = 0.3
        self.chanfrein_couvercle = 0.5
        self.prise = "Pouce gravé"  # voir PRISES
        self.diametre_prise = 14.0
        # boîte en deux parties
        self.hauteur_haut = 0.0  # 0 = un tiers de la hauteur
        self.assemblage = "Bordure intérieure"  # voir ASSEMBLAGES
        self.depassement_bordure = 0.0
        self.descente_bordure = 0.0  # 0 = jusqu'au fond
        self.position_charniere = 0.0  # 0 = un quart de la longueur
        self.entraxe_charniere = 11.0
        self.distance_charniere = 4.75
        self.fermoir = True
        self.entraxe_fermoir_haut = 21.0
        self.distance_fermoir_haut = 4.4
        self.entraxe_fermoir_bas = 21.0
        self.distance_fermoir_bas = 4.1
        self.trou_ferrure = 1.5
        self.cales = True
        self.avertissements = []
        for k, v in kw.items():
            setattr(self, k, v)

    @classmethod
    def depuis_objet(cls, obj):
        def f(q):
            return float(getattr(q, "Value", q))

        p = cls(
            L=f(obj.Longueur),
            l=f(obj.Largeur),
            H=f(obj.Hauteur),
            e=f(obj.Epaisseur),
            style=choix(obj, "Style"),
            fond=choix(obj, "PositionFond"),
            largeur_creneau=f(obj.LargeurCreneau),
            n_long=obj.TenonsLongueur,
            n_larg=obj.TenonsLargeur,
            n_haut=obj.TenonsHauteur,
            jeu=f(obj.Jeu),
            kerf=f(obj.Kerf),
            jeu_couvercle=f(obj.JeuCouvercle),
            largeur_languette=f(obj.LargeurLanguette),
            saillie_languette=f(obj.SaillieLanguette),
            jeu_languette=f(getattr(obj, "JeuLanguette", 2 * f(obj.JeuCouvercle))),
            chanfrein=f(getattr(obj, "Chanfrein", 0.0)),
            chanfrein_encoche=f(getattr(obj, "ChanfreinEncoche", 0.0)),
            charniere=choix(obj, "TypeCharniere", "Oreilles"),
            diametre_vis=f(getattr(obj, "DiametreTrouVis", 2.8)),
            jeu_barrette=f(getattr(obj, "JeuBarrette", 0.5)),
            aimants=choix(obj, "Aimants", "Aucun") != "Aucun",
            diametre_aimant=f(getattr(obj, "DiametreAimant", 5.0)),
            epaisseur_aimant=f(getattr(obj, "EpaisseurAimant", 1.0)),
            jeu_aimant=f(getattr(obj, "JeuAimant", 0.1)),
            bord_aimant=f(getattr(obj, "DistanceBordAimant", 1.0)),
            cote_aimant=f(getattr(obj, "DistanceCoteAimant", 5.0)),
        )
        for attribut, prop in PROPRIETES_1_0:
            if hasattr(obj, prop):
                v = choix(obj, prop) if prop in CHOIX else getattr(obj, prop)
                setattr(p, attribut, v if isinstance(v, (str, bool)) else f(v))
        if choix(obj, "Cotes", "Extérieures") == "Intérieures":
            dx, dy, dz = p.epaisseurs_parois()
            p.L, p.l, p.H = p.L + dx, p.l + dy, p.H + dz
        return p

    @property
    def ef(self):
        """Épaisseur du fond."""
        return self.e_fond if self.e_fond > 0 else self.e

    @property
    def ec(self):
        """Épaisseur du couvercle ou du dessus."""
        return self.e_couvercle if self.e_couvercle > 0 else self.e

    @property
    def bordure(self):
        return self.style == "Deux parties" and "ordure" in self.assemblage

    @property
    def ferrures(self):
        return self.style == "Deux parties" and self.assemblage.startswith("Charnières")

    def h_haut(self):
        """Hauteur extérieure de la partie haute d'une boîte en deux parties."""
        if self.hauteur_haut > 0:
            return self.hauteur_haut
        return max(self.H / 3.0, min(self.H / 2.0, self.h_haut_min()))

    def h_haut_min(self):
        """Plus petite hauteur du haut où tiennent tenons et trous de ferrure."""
        zb = hauteur_fond(self.fond, self.e)
        libre = self.e + 3
        if self.ferrures:
            distances = [self.distance_charniere]
            if self.fermoir:
                distances.append(self.distance_fermoir_haut)
            libre = max(libre, max(distances) + max(self.trou_ferrure / 2.0, 1.1))
        return zb + self.ec + libre + 0.01

    def d_bordure(self):
        """Dépassement de la bordure ; automatique, il reste sous les ferrures."""
        if self.depassement_bordure > 0:
            return self.depassement_bordure
        d = min(5.0, self.h_haut() - hauteur_fond(self.fond, self.e) - self.ec)
        if self.ferrures:
            distances = [self.distance_charniere]
            if self.fermoir:
                distances.append(self.distance_fermoir_haut)
            d = min(d, max(1.5, min(distances) - 1.6))
        return d

    def h_bas(self):
        return self.H - self.h_haut()

    @property
    def rainures(self):
        return self.style == "Glissière" and self.glissiere == "Rainures gravées"

    def p_rainure(self):
        """Profondeur des rainures gravées dans les côtés."""
        return self.profondeur_rainure if self.profondeur_rainure > 0 else 0.4 * self.e

    def x_charniere(self):
        """Du côté de la boîte au milieu de chaque charnière extérieure."""
        if self.position_charniere > 0:
            return self.position_charniere
        return max(self.L / 4.0, self.e + 0.51 + (self.entraxe_charniere + self.trou_ferrure) / 2.0)

    def h_glissiere(self):
        """Du dessous du couvercle à glissière au haut des parois."""
        return self.hauteur_baguette + self.jeu_glissiere + self.ec

    def epaisseurs_parois(self):
        """Différence entre cotes extérieures et intérieures, sur les trois axes.

        Le volume intérieur est celui d'un bloc qui entre vraiment : entre les
        baguettes, la bordure ou les cales quand il y en a.
        """
        e = self.e
        dx = dy = 2 * e
        dz = hauteur_fond(self.fond, e) + self.ef
        if self.style == "Couvercle":
            dz += self.ec
        elif self.style == "Glissière":
            if not self.rainures:
                dx += 2 * e
            dz += self.h_glissiere()
        elif self.style == "Deux parties":
            dz += hauteur_fond(self.fond, e) + self.ec
            if self.bordure:
                dx += 2 * e
                dy += 2 * e
            elif self.cales:
                dy += e * (2 if self.fermoir else 1)
        return dx, dy, dz

    def texte_interieur(self):
        """« longueur × largeur × hauteur mm » du volume utile."""
        dx, dy, dz = self.epaisseurs_parois()
        texte = texte_cotes(self.L - dx, self.l - dy, self.H - dz)
        if self.style == "Couvercle" and self.charniere == "Barrette":
            texte += tr(" (hauteur %s sous la barrette)") % nombre(self.H - dz - self.e)
        elif self.style == "Glissière" and not self.rainures:
            texte += tr(" (entre les baguettes)")
        elif self.bordure:
            texte += tr(" (dans la bordure)")
        elif self.ferrures and self.cales:
            texte += tr(" (entre les cales)")
        return texte

    def texte_exterieur(self):
        return texte_cotes(self.L, self.l, self.H)

    def planche(self, nom):
        """(épaisseur, kerf, libellé) de la planche où découper une pièce."""
        if nom == "Fond":
            return self.ef, self.kerf_fond if self.kerf_fond > 0 else self.kerf, "fond"
        if nom in ("Couvercle", "Dessus"):
            return (self.ec, self.kerf_couvercle if self.kerf_couvercle > 0 else self.kerf,
                    "couvercle" if nom == "Couvercle" else "dessus")
        return self.e, self.kerf, "parois"

    def verifie(self):
        e, ef, ec = self.e, self.ef, self.ec
        for val, nom in ((e, "L'épaisseur"), (ef, "L'épaisseur du fond"),
                         (ec, "L'épaisseur du couvercle")):
            if not (0.1 <= val <= 10.0):
                raise ErreurBoite(tr("%s doit être comprise entre 0,1 et 10 mm.") % tr(nom))
        if self.largeur_creneau < 1.0:
            raise ErreurBoite(tr("La largeur de créneau doit faire au moins 1 mm."))
        if self.L < 4 * e + 3 or self.l < 4 * e + 3:
            raise ErreurBoite(
                tr("La boîte est trop petite pour cette épaisseur "
                "(longueur et largeur > 4 × épaisseur + 3 mm).")
            )
        hmin = ef + e + 3 + hauteur_fond(self.fond, e)
        if self.style == "Couvercle":
            hmin += ec
            if self.charniere == "Barrette":
                if self.jeu_barrette < 0:
                    raise ErreurBoite(tr("Le jeu de la barrette ne peut pas être négatif."))
                hmin += e + self.jeu_barrette
        elif self.style == "Glissière":
            if self.hauteur_baguette < 1.0:
                raise ErreurBoite(tr("%s doit faire au moins 1 mm.") % nom_propriete("HauteurBaguette"))
            if self.jeu_glissiere < 0:
                raise ErreurBoite(tr("Le jeu de la glissière ne peut pas être négatif."))
            hmin += self.h_glissiere()
            if self.rainures:
                self._verifie_rainures()
            else:
                hmin += self.hauteur_baguette
        elif self.style == "Deux parties":
            self._verifie_deux_parties(hmin)
        if self.style != "Deux parties" and self.H < hmin:
            raise ErreurBoite(
                tr("La hauteur doit être d'au moins %.1f mm pour ces réglages.") % hmin
            )
        if abs(self.jeu) * 4 > self.largeur_creneau:
            raise ErreurBoite(tr("Le jeu est trop grand par rapport aux créneaux."))

    def _verifie_rainures(self):
        prof = self.p_rainure()
        reste = self.e - prof
        if reste < 0.5:
            raise ErreurBoite(tr("Les rainures sont trop profondes : il ne resterait que "
                              "%s mm de bois.") % nombre(max(0.0, reste)))
        if not 0 <= self.jeu_fond_rainure < prof - 0.3:
            raise ErreurBoite(tr("Le jeu au fond des rainures est trop grand pour leur "
                              "profondeur (%s mm) : le couvercle ne tiendrait pas.")
                              % nombre(prof))
        prise = prof - 2 * self.jeu_fond_rainure  # couvercle poussé d'un côté
        if prise < 0.2:
            self.avertissements.append(
                tr("poussé d'un côté, le couvercle peut sortir de la rainure d'en face : "
                "réduire %s ou creuser plus") % nom_propriete("JeuFondRainure"))
        if self.e < EPAISSEUR_MIN_RAINURE:
            self.avertissements.append(
                tr("rainures gravées déconseillées sous %s mm d'épaisseur, il ne reste que "
                "%s mm de bois derrière ; préférer les baguettes collées")
                % (nombre(EPAISSEUR_MIN_RAINURE), nombre(reste)))

    def _verifie_deux_parties(self, hmin_bas):
        zb = hauteur_fond(self.fond, self.e)
        hmin_haut = self.ec + self.e + 3 + zb
        if self.h_bas() < hmin_bas:
            raise ErreurBoite(tr("La partie basse est trop peu haute (%.1f mm, minimum %.1f) : "
                              "augmenter %s ou réduire %s.")
                              % (self.h_bas(), hmin_bas, nom_propriete("Hauteur"),
                                 nom_propriete("HauteurHaut")))
        if self.h_haut() < hmin_haut:
            raise ErreurBoite(tr("La partie haute est trop peu haute (%.1f mm, minimum %.1f).")
                              % (self.h_haut(), hmin_haut))
        libre_bas = self.h_bas() - zb - self.ef
        libre_haut = self.h_haut() - zb - self.ec
        if self.bordure:
            if self.depassement_bordure > libre_haut:
                raise ErreurBoite(tr("La bordure dépasse plus que la partie haute n'est creuse "
                                  "(%.1f mm).") % libre_haut)
        if self.ferrures:
            r = self.trou_ferrure / 2.0
            if r <= 0:
                raise ErreurBoite(tr("Le diamètre des trous de ferrure doit être positif."))
            for paroi, x, z, face in trous_ferrures(self):
                bas = z < self.h_bas()
                dist = abs(z - self.h_bas())
                if face == "Arrière":
                    reglage = "DistanceCharniere"
                else:
                    reglage = "DistanceFermoirBas" if bas else "DistanceFermoirHaut"
                if dist < r + 0.8:
                    raise ErreurBoite(
                        tr("Trous de ferrure trop près du joint (paroi %s) : %s vaut %s mm, "
                        "minimum %s.") % (tr(paroi), nom_propriete(reglage), nombre(dist), nombre(r + 0.8)))
                libre = libre_bas if bas else libre_haut
                if dist + r > libre:
                    if bas:
                        conseil = (tr("augmenter %s ou réduire %s")
                                   % (nom_propriete("Hauteur"), nom_propriete("HauteurHaut")))
                    else:
                        conseil = (tr("mettre %s à %s mm au moins")
                                   % (nom_propriete("HauteurHaut"), nombre(math.ceil(10 * (zb + self.ec + dist + r)) / 10.0)))
                    raise ErreurBoite(
                        tr("Trous de ferrure hors de la paroi %s : %s vaut %s mm, maximum %s ici. "
                        "Corriger cette distance, ou %s.")
                        % (tr(paroi), nom_propriete(reglage), nombre(dist),
                           nombre(math.floor(10 * (libre - r)) / 10.0), conseil))
                if x - r < self.e + 0.5 or x + r > self.L - self.e - 0.5:
                    raise ErreurBoite(tr("Un trou de charnière tombe trop près d'un angle."))
            if 2 * self.x_charniere() + self.entraxe_charniere + 2 * r > self.L:
                raise ErreurBoite(tr("Les deux charnières se chevauchent : réduire "
                                  "%s.") % nom_propriete("PositionCharniere"))


# ---------------------------------------------------------------- boîte 3D


def _caisse(p, H, ef, h_avant=None, h_arriere=None):
    """Fond et quatre parois à créneaux, de hauteur H et de fond ef.

    Renvoie (pièces, retraits) ; les retraits sont à couper avec _coupe_pieces.
    """
    L, W, e = p.L, p.l, p.e
    d = p.jeu / 4.0  # élargissement de chaque zone retirée
    zb = hauteur_fond(p.fond, e)
    h_avant = H if h_avant is None else h_avant
    h_arriere = H if h_arriere is None else h_arriere

    pieces = {
        "Fond": _box(0, L, 0, W, zb, zb + ef),
        "Avant": _box(0, L, 0, e, 0, h_avant),
        "Arrière": _box(0, L, W - e, W, 0, h_arriere),
        "Côté gauche": _box(0, e, 0, W, 0, H),
        "Côté droit": _box(L - e, L, 0, W, 0, H),
    }
    retraits = {k: [] for k in pieces}

    # Chanfreins d'entrée au bout des tenons (dans le plan de la pièce),
    # limités à un tiers de la largeur du tenon et de l'épaisseur.
    def taille_chanfrein(largeur_tenon):
        return min(p.chanfrein, largeur_tenon / 3.0, e / 2.0)

    # 1. Arêtes verticales : tenons de l'avant / arrière dans les côtés.
    coins = [
        ("Avant", "Côté gauche", 0, e, 0, e),
        ("Avant", "Côté droit", L - e, L, 0, e),
        ("Arrière", "Côté gauche", 0, e, W - e, W),
        ("Arrière", "Côté droit", L - e, L, W - e, W),
    ]
    for face, cote, x0, x1, y0, y1 in coins:
        h = h_arriere if face == "Arrière" else h_avant
        nh = nombre_tenons(h, p.largeur_creneau, p.n_haut)
        for z0, z1, i in segments(0, h, nh):
            perdant = face if i % 2 == 0 else cote  # i impair : tenon de la face
            retraits[perdant].append(_box(x0, x1, y0, y1, z0 - d, z1 + d))
            c = taille_chanfrein(z1 - z0 - 2 * d)
            if i % 2 == 1 and c > 0.05:
                bout, sens = (x0, 1.0) if x0 == 0 else (x1, -1.0)
                retraits[face] += _chanfreins_tenon(
                    bout, z0 + d, z1 - d, "x", sens, "z", "y", y0, e, c)
        # le fond ne possède jamais les coins
        retraits["Fond"].append(_box(x0, x1, y0, y1, zb, zb + ef))

    # 2. Bords du fond : tenons du fond dans les parois
    #    (créneaux ouverts si affleurant, mortaises si surélevé).
    nl = nombre_tenons(L - 2 * e, p.largeur_creneau, p.n_long)
    nw = nombre_tenons(W - 2 * e, p.largeur_creneau, p.n_larg)
    for paroi, y0, y1 in (("Avant", 0, e), ("Arrière", W - e, W)):
        for a, b, i in segments(e, L - e, nl):
            perdant = paroi if i % 2 == 1 else "Fond"
            retraits[perdant].append(_box(a - d, b + d, y0, y1, zb, zb + ef))
            c = taille_chanfrein(b - a - 2 * d)
            if i % 2 == 1 and c > 0.05:
                bout, sens = (y0, 1.0) if y0 == 0 else (y1, -1.0)
                retraits["Fond"] += _chanfreins_tenon(
                    bout, a + d, b - d, "y", sens, "x", "z", zb, ef, c)
    for paroi, x0, x1 in (("Côté gauche", 0, e), ("Côté droit", L - e, L)):
        for a, b, i in segments(e, W - e, nw):
            perdant = paroi if i % 2 == 1 else "Fond"
            retraits[perdant].append(_box(x0, x1, a - d, b + d, zb, zb + ef))
            c = taille_chanfrein(b - a - 2 * d)
            if i % 2 == 1 and c > 0.05:
                bout, sens = (x0, 1.0) if x0 == 0 else (x1, -1.0)
                retraits["Fond"] += _chanfreins_tenon(
                    bout, a + d, b - d, "x", sens, "y", "z", zb, ef, c)
    return pieces, retraits


def _coupe_pieces(pieces, retraits):
    resultat = []
    for nom, s in pieces.items():
        if retraits.get(nom):
            s = s.cut(_fusion(retraits[nom]))
        resultat.append((nom, _nettoie(s)))
    return resultat


def construit_boite(p):
    """Renvoie une liste ordonnée [(nom, solide)] des pièces assemblées."""
    p.verifie()
    if p.style == "Glissière":
        return _boite_glissiere(p)
    if p.style == "Deux parties":
        return _boite_deux_parties(p)
    L, H, e = p.L, p.H, p.e

    # Charnière à barrette : la paroi arrière s'arrête sous la barrette.
    barrette = p.style == "Couvercle" and p.charniere == "Barrette"
    h_arriere = H - p.ec - e - p.jeu_barrette if barrette else H
    pieces, retraits = _caisse(p, H, p.ef, h_arriere=h_arriere)

    couvercle = None
    if p.style == "Couvercle":
        couvercle = _couvercle(p, pieces, retraits)
        poches = [Part.makeCylinder(r, prof + 1, V(x, y, H - p.ec - 1))
                  for x, y, r, prof in logements_aimants(p)]
        if poches and p.creuser:
            couvercle = _nettoie(couvercle.cut(_fusion(poches)))

    resultat = _coupe_pieces(pieces, retraits)
    if couvercle is not None:
        # les oreilles s'ajoutent après les créneaux (au-dessus de H seulement)
        if p.charniere == "Oreilles":
            resultat = [(n, _oreille(p, n, s)) for n, s in resultat]
        resultat.append(("Couvercle", couvercle))
        if barrette:
            yc, zc = _geometrie_charniere(p)[:2]
            resultat.append(("Barrette", _box(0, L, yc - e / 2, yc + e / 2,
                                              zc - e / 2, zc + e / 2)))
    return resultat


def _demi_axe(p):
    """Demi-côté de l'axe carré : barrette (planche des parois) ou couvercle."""
    return (p.e if p.charniere == "Barrette" else p.ec) / 2.0


def _geometrie_charniere(p):
    e = p.e
    jc = p.jeu_couvercle
    a = 2 * _demi_axe(p)
    g = 0.3 * a + 0.5  # recul du couvercle pour que l'axe tourne sans toucher l'arrière
    yc = p.l - e - g - a / 2.0
    zc = p.H - a / 2.0
    r = a / math.sqrt(2.0) + jc  # trou : l'axe carré doit pouvoir tourner
    R = r + max(2.0, 0.5 * e)  # oreille autour du trou
    if p.charniere == "Barrette":
        # Barrette e × e collée sous le couvercle, au ras de son bord arrière.
        zc = p.H - p.ec - 0.5 * e
        # Recul minimal pour que son arête basse passe au-dessus de la paroi...
        passe = math.sqrt(max(0.0, e * e / 2.0 - (e / 2.0 + p.jeu_barrette) ** 2)) + 0.05
        # ... et pour garder assez de bois derrière le trou des côtés.
        yc = p.l - max(e + passe, R)
        g = p.l - e - yc - e / 2.0
    return yc, zc, r, R, g


def largeur_languette(p):
    """Largeur réelle de la languette : la valeur saisie, ou L/3 si 0."""
    wt = p.largeur_languette if p.largeur_languette > 0 else p.L / 3.0
    return max(2.0, min(wt, p.L - 4 * p.e - 2 * max(0.0, p.jeu_languette)))


def _couvercle(p, pieces, retraits):
    L, H, e, ec = p.L, p.H, p.e, p.ec
    demi = _demi_axe(p)
    cl = p.jeu_couvercle
    yc, zc, r, R, g = _geometrie_charniere(p)
    vis = p.charniere == "Vis"
    if vis:
        r = p.diametre_vis / 2.0
        if r <= 0:
            raise ErreurBoite(tr("Le diamètre du trou de vis doit être positif."))
        pont = H - (zc + r)
        if pont < 0.6:
            p.avertissements.append(
                tr("il ne reste que %.1f mm de bois au-dessus du trou de vis") % max(0.0, pont))
        if pont <= 0:
            raise ErreurBoite(tr("Le trou de vis est plus grand que l'épaisseur du couvercle."))
    elif yc - R < e + cl:
        raise ErreurBoite(tr("La boîte est trop étroite pour la charnière."))

    wt = largeur_languette(p)
    xc = L / 2.0
    s = max(0.0, p.saillie_languette)

    # Encoche de la face avant qui reçoit la languette.
    jl = p.jeu_languette / 2.0
    retraits["Avant"].append(_box(xc - wt / 2 - jl, xc + wt / 2 + jl, 0, e, H - ec, H))
    # Chanfreins d'entrée aux deux coins hauts de l'encoche.
    ce = min(p.chanfrein_encoche, ec / 2.0, wt / 4.0)
    if ce > 0.05:
        for xb, sens in ((xc - wt / 2 - jl, -1.0), (xc + wt / 2 + jl, 1.0)):
            retraits["Avant"].append(_prisme_chanfrein(
                V(xb, 0, H), V(sens, 0, 0), V(0, 0, -1), ce, V(0, 1, 0), e))
    # Trous de charnière dans les côtés.
    for nom, x0 in (("Côté gauche", 0.0), ("Côté droit", L - e)):
        retraits[nom].append(
            # cylindre plus long que l'épaisseur : une coupe affleurante peut
            # laisser une face sans trou
            Part.makeCylinder(r, e + 2, V(x0 - 1, yc, zc), V(1, 0, 0))
        )

    corps = _box(e + cl, L - e - cl, e + cl, yc + demi, H - ec, H)
    languette = _box(xc - wt / 2, xc + wt / 2, -s, e + cl + 1.0, H - ec, H)
    if p.charniere == "Barrette":
        return _nettoie(corps.fuse(languette))  # plaque à coller sur la barrette
    if vis:
        # couvercle plat : la vis entre dans sa tranche (avant-trou à percer)
        return _nettoie(corps.fuse(languette))
    bande = _box(0, L, yc - demi, yc + demi, H - ec, H)  # axe : dépasse de e de chaque côté
    return _nettoie(bande.fuse([corps, languette]))


def logements_aimants(p):
    """Logements ronds sous le couvercle, aux coins avant : [(x, y, rayon, profondeur)]."""
    if p.style != "Couvercle" or not p.aimants:
        return []
    r = (p.diametre_aimant + p.jeu_aimant) / 2.0
    prof = p.epaisseur_aimant
    if r <= 0 or prof <= 0:
        raise ErreurBoite(tr("Le diamètre et l'épaisseur de l'aimant doivent être positifs."))
    reste = p.ec - prof
    if reste <= 0:
        raise ErreurBoite(tr("L'aimant est plus épais que le couvercle."))
    if reste < 0.6:
        texte = tr("il ne reste que %.1f mm de bois au fond des logements d'aimants") % reste
        if texte not in p.avertissements:
            p.avertissements.append(texte)
    bord = p.e + p.jeu_couvercle  # bord du couvercle, en x comme en y
    x = bord + p.cote_aimant + r
    y = bord + p.bord_aimant + r
    yc = _geometrie_charniere(p)[0]
    if x + r > p.L / 2.0 - 0.5 or y + r > yc - _demi_axe(p) - 0.5:
        raise ErreurBoite(tr("Le couvercle est trop petit pour ces logements d'aimants."))
    return [(x, y, r, prof), (p.L - x, y, r, prof)]


DEBORD = 0.5  # dépassement d'une rainure au-delà du bord de la pièce


def rectangle(coin, u, v):
    """Contour fermé d'une poche rectangulaire à graver en plein."""
    return Part.makePolygon([coin, coin + u, coin + u + v, coin + v, coin])


def gravures_boite(p):
    """Gravures (pas de découpe), en 3D : {nom de pièce: [arêtes]}.

    Un contour fermé (cercle ou rectangle) est une poche à graver en plein : les
    logements d'aimants, sous le couvercle, ou les rainures, sur la face
    intérieure des côtés. Une arête ouverte est un simple trait.
    Le couvercle est symétrique gauche-droite : on le grave sur la face du
    dessus de la planche, puis on le retourne au montage.

    Charnière à vis : sur le dessus du couvercle, un trait perpendiculaire à
    chaque tranche latérale, à l'endroit où percer l'avant-trou de la vis.
    """
    res = {}
    if p.style == "Glissière":
        prise = prise_glissiere(p)
        if prise and p.prise == "Pouce gravé":
            x, y, r = prise
            res["Couvercle"] = [Part.Edge(Part.Circle(
                V(x, y, p.H - p.hauteur_baguette - p.jeu_glissiere), V(0, 0, 1), r))]
        if p.rainures:
            zc = p.H - p.h_glissiere()
            for nom, x in (("Côté gauche", p.e), ("Côté droit", p.L - p.e)):
                # déborde un peu à l'avant, pour graver jusqu'au bord
                res[nom] = [rectangle(V(x, -DEBORD, zc), V(0, p.l - p.e + DEBORD, 0),
                                      V(0, 0, p.ec + p.jeu_glissiere))]
        return res
    dessous = p.H - p.ec
    poches = [Part.Edge(Part.Circle(V(x, y, dessous), V(0, 0, 1), r))
              for x, y, r, _ in logements_aimants(p)]
    if poches:
        res["Couvercle"] = poches
    if p.style == "Couvercle" and p.charniere == "Vis":
        L, e = p.L, p.e
        H = dessous if poches else p.H  # une seule face gravée
        cl = p.jeu_couvercle
        yc = _geometrie_charniere(p)[0]
        lg = min(5.0, (L - 2 * e) / 6.0)
        xa, xb = e + cl, L - e - cl
        res["Couvercle"] = poches + [
            Part.makeLine(V(xa, yc, H), V(xa + lg, yc, H)),
            Part.makeLine(V(xb - lg, yc, H), V(xb, yc, H)),
        ]
    return res


def _oreille(p, nom, solide):
    """Ajoute la bosse arrondie qui entoure le trou de charnière."""
    if not nom.startswith("Côté"):
        return solide
    L, H, e = p.L, p.H, p.e
    yc, zc, r, R, g = _geometrie_charniere(p)
    x0 = 0.0 if nom == "Côté gauche" else L - e
    disque = Part.makeCylinder(R, e, V(x0, yc, zc), V(1, 0, 0))
    dessus = _box(x0, x0 + e, yc - R - 1, yc + R + 1, H, H + R + 1)
    oreille = disque.common(dessus)
    trou = Part.makeCylinder(r, e + 2, V(x0 - 1, yc, zc), V(1, 0, 0))
    return _nettoie(solide.fuse(oreille).cut(trou))


# ---------------------------------------------------------------- glissière


def prise_glissiere(p):
    """(x, y, rayon) de la prise du couvercle à glissière, ou None."""
    if p.style != "Glissière" or p.prise == "Aucune":
        return None
    r = p.diametre_prise / 2.0
    y = p.e + 4.0 + r
    if r <= 0 or y + r > p.l - p.e - 4.0 or 2 * r > p.L - 4 * p.e:
        raise ErreurBoite(tr("La prise du couvercle est trop grande pour cette boîte."))
    return p.L / 2.0, y, r


def profondeur_prise(p):
    return min(1.0, p.ec / 3.0)


def _boite_glissiere(p):
    """Couvercle plat qui coulisse vers l'avant, entre deux paires de baguettes
    collées contre les côtés ou dans deux rainures gravées ; la face avant
    s'arrête sous le couvercle."""
    L, W, H, e = p.L, p.l, p.H, p.e
    hb, j = p.hauteur_baguette, p.jeu_glissiere
    zc = H - p.h_glissiere()  # dessous du couvercle
    pieces, retraits = _caisse(p, H, p.ef, h_avant=zc)
    bord = e + j
    if p.rainures:
        prof = p.p_rainure()
        bord = e - prof + p.jeu_fond_rainure
        if p.creuser:
            for nom, x in (("Côté gauche", e - prof), ("Côté droit", L - e)):
                retraits[nom].append(_box(x, x + prof, -1.0, W - e, zc, zc + p.ec + j))
    resultat = _coupe_pieces(pieces, retraits)

    couvercle = _box(bord, L - bord, 0, W - e - j, zc, zc + p.ec)
    # Chanfreins d'entrée aux deux coins arrière, qui s'engagent en premier.
    c = min(p.chanfrein_couvercle, 10.0, (W - e) / 4.0, (L - 2 * bord) / 4.0)
    if c > 0.05:
        couvercle = couvercle.cut(_fusion([
            _prisme_chanfrein(V(x, W - e - j, zc), V(sens, 0, 0), V(0, -1, 0),
                              c, V(0, 0, 1), p.ec)
            for x, sens in ((bord, 1.0), (L - bord, -1.0))]))
    prise = prise_glissiere(p)
    if prise and (p.creuser or p.prise == "Trou"):
        x, y, r = prise
        prof = profondeur_prise(p) if p.prise == "Pouce gravé" else p.ec + 1.0
        couvercle = couvercle.cut(
            Part.makeCylinder(r, prof + 1.0, V(x, y, zc + p.ec - prof)))
    resultat.append(("Couvercle", _nettoie(couvercle)))
    if p.rainures:
        return resultat
    for cote, x in (("gauche", e), ("droite", L - 2 * e)):
        resultat.append(("Baguette haute " + cote, _box(x, x + e, 0, W - e, H - hb, H)))
        resultat.append(("Baguette basse " + cote, _box(x, x + e, e, W - e, zc - hb, zc)))
    return resultat


# ---------------------------------------------------------------- deux parties


def ferrures(p):
    """[(nom, x du milieu, entraxe, distance au joint, « Avant »/« Arrière », bas ?)]."""
    if not p.ferrures:
        return []
    res = []
    for cote, x in (("gauche", p.x_charniere()), ("droite", p.L - p.x_charniere())):
        for bas in (True, False):
            res.append(("charnière " + cote, x, p.entraxe_charniere,
                        p.distance_charniere, "Arrière", bas))
    if p.fermoir:
        res.append(("fermoir", p.L / 2.0, p.entraxe_fermoir_bas,
                    p.distance_fermoir_bas, "Avant", True))
        res.append(("fermoir", p.L / 2.0, p.entraxe_fermoir_haut,
                    p.distance_fermoir_haut, "Avant", False))
    return res


def trous_ferrures(p):
    """[(nom de paroi, x, z, « Avant »/« Arrière »)] : deux trous par demi-ferrure."""
    zj = p.h_bas()
    res = []
    for _, x, entraxe, dist, face, bas in ferrures(p):
        z = zj - dist if bas else zj + dist
        ecarts = (-entraxe / 2.0, entraxe / 2.0) if entraxe > 0 else (0.0,)
        for dx in ecarts:
            res.append((face + (" bas" if bas else " haut"), x + dx, z, face))
    return res


def _boite_deux_parties(p):
    """Deux caisses de même contour, posées bord à bord ; la bordure collée dans
    le bas dépasse dans le haut, ou des ferrures du commerce relient les deux."""
    L, W, H, e = p.L, p.l, p.H, p.e
    zj = p.h_bas()
    zb = hauteur_fond(p.fond, e)

    pieces = {}
    retraits = {}
    bas, rb = _caisse(p, zj, p.ef)
    for nom, s in bas.items():
        n = nom if nom == "Fond" else nom + " bas"
        pieces[n], retraits[n] = s, rb[nom]
    # Le haut est une caisse retournée (demi-tour autour de X) : son avant
    # passe derrière.
    haut, rh = _caisse(p, p.h_haut(), p.ec)
    echange = {"Fond": "Dessus", "Avant": "Arrière haut", "Arrière": "Avant haut"}
    for nom, s in _coupe_pieces(haut, rh):
        s = s.copy()
        s.rotate(V(0, W / 2.0, H / 2.0), V(1, 0, 0), 180)
        n = echange.get(nom, nom + " haut")
        pieces[n], retraits[n] = s, []
    for nom, x, z, face in trous_ferrures(p):
        y = -1.0 if face == "Avant" else W - e - 1.0
        retraits[nom].append(
            Part.makeCylinder(p.trou_ferrure / 2.0, e + 2, V(x, y, z), V(0, 1, 0)))
    resultat = _coupe_pieces(pieces, retraits)

    if p.bordure:
        jb = max(0.05, p.jeu)  # aux bouts des bandes seulement
        z1 = zj + p.d_bordure()
        z0 = zb + p.ef
        if p.descente_bordure > 0:
            z0 = max(z0, zj - p.descente_bordure)
        resultat += [
            ("Bordure avant", _box(e + jb, L - e - jb, e, 2 * e, z0, z1)),
            ("Bordure arrière", _box(e + jb, L - e - jb, W - 2 * e, W - e, z0, z1)),
            ("Bordure gauche", _box(e, 2 * e, 2 * e + jb, W - 2 * e - jb, z0, z1)),
            ("Bordure droite", _box(L - 2 * e, L - e, 2 * e + jb, W - 2 * e - jb, z0, z1)),
        ]
    if p.ferrures and p.cales:
        resultat += _cales(p)
    return resultat


def _cales(p):
    """Petites plaques collées derrière les ferrures, pour que les vis tiennent."""
    L, W, H, e = p.L, p.l, p.H, p.e
    zj = p.h_bas()
    zb = hauteur_fond(p.fond, e)
    res = []
    for nom, x, entraxe, dist, face, bas in ferrures(p):
        demi = entraxe / 2.0 + max(4.0, 2 * p.trou_ferrure)
        x0, x1 = max(e, x - demi), min(L - e, x + demi)
        if bas:
            if p.bordure and (p.descente_bordure <= 0 or p.descente_bordure >= 2 * dist):
                continue  # la bordure est déjà derrière
            z1 = zj
            if p.bordure:
                z1 = zj - p.descente_bordure
            z0 = max(zb + p.ef, zj - 2 * dist)
        else:
            z0 = zj + (p.d_bordure() + 0.5 if p.bordure else 0.0)
            z1 = min(H - zb - p.ec, zj + 2 * dist)
        centre = zj - dist if bas else zj + dist
        if not (z0 + 1.0 < centre < z1 - 1.0):
            vis = {"fermoir": "vis du fermoir", "charnière gauche": "vis de la charnière gauche",
                   "charnière droite": "vis de la charnière droite"}[nom]
            if not bas and centre >= z1 - 1.0:
                conseil = tr("augmenter un peu %s") % nom_propriete("HauteurHaut")
            elif p.bordure:
                conseil = tr("réduire la bordure ou éloigner les trous du joint")
            else:
                conseil = tr("éloigner les trous du joint")
            p.avertissements.append(tr("%s mal soutenues par leur cale, %s") % (tr(vis), conseil))
            if z1 - z0 < 3.0:
                continue
        y0 = e if face == "Avant" else W - 2 * e
        res.append(("Cale %s %s" % (nom, "bas" if bas else "haut"),
                    _box(x0, x1, y0, y0 + e, z0, z1)))
    return res


# ---------------------------------------------------------------- mise à plat


def _matrice(rotations):
    m = App.Matrix()
    for axe, angle in rotations:
        getattr(m, "rotate" + axe)(angle)
    return m


# Rotations amenant chaque pièce dans le plan XY (vue de l'extérieur).
ROTATIONS = {
    "Fond": [],
    "Couvercle": [],
    "Avant": [("X", -math.pi / 2)],
    "Arrière": [("Z", math.pi), ("X", -math.pi / 2)],
    "Côté gauche": [("Z", math.pi / 2), ("X", -math.pi / 2)],
    "Côté droit": [("Z", -math.pi / 2), ("X", -math.pi / 2)],
}

RANGEES = [
    ["Fond", "Couvercle", "Dessus"],
    ["Avant", "Arrière"],
    ["Côté gauche", "Côté droit"],
    ["Avant bas", "Arrière bas"],
    ["Côté gauche bas", "Côté droit bas"],
    ["Avant haut", "Arrière haut"],
    ["Côté gauche haut", "Côté droit haut"],
    ["Baguette haute gauche", "Baguette haute droite"],
    ["Baguette basse gauche", "Baguette basse droite"],
    ["Bordure avant", "Bordure arrière"],
    ["Bordure gauche", "Bordure droite"],
    ["Cale charnière gauche bas", "Cale charnière droite bas", "Cale fermoir bas"],
    ["Cale charnière gauche haut", "Cale charnière droite haut", "Cale fermoir haut"],
]


def nom_piece(nom):
    """Nom affiché d'une pièce (« Couvercle » seul désigne aussi un style)."""
    return tr("couvercle").capitalize() if nom == "Couvercle" else tr(nom)


def rotations_piece(nom):
    """Rotations de mise à plat d'une pièce d'après son nom."""
    if nom in ROTATIONS:
        return ROTATIONS[nom]
    if nom.startswith(("Cale", "Bordure avant", "Bordure arrière")):
        return ROTATIONS["Avant"]
    if nom.startswith(("Baguette", "Bordure")):
        return ROTATIONS["Côté gauche" if nom.endswith("gauche") else "Côté droit"]
    for debut in ("Avant", "Arrière", "Côté gauche", "Côté droit"):
        if nom.startswith(debut):
            return ROTATIONS[debut]
    return []


def face_plate(solide, rotations):
    """Face principale d'une pièce, posée à plat en z = 0 et calée sur l'origine."""
    return pose_a_plat(solide, rotations)[0]


def pose_a_plat(solide, rotations):
    """(face posée, matrice, translation) : la même pose sert aux gravures."""
    m = _matrice(rotations)
    s = solide.copy()
    s.transformShape(m)
    candidates = []
    for f in s.Faces:
        try:
            n = f.normalAt(0, 0)
        except Exception:
            continue
        # face du dessus uniquement : normale vers +Z, pour un affichage
        # homogène (une face tournée vers le bas paraît sombre en 3D)
        if abs(n.z - 1.0) < 1e-6:
            candidates.append(f)
    if not candidates:
        raise ErreurBoite(tr("Impossible de mettre une pièce à plat."))
    f = max(candidates, key=lambda x: x.Area).copy()
    bb = f.BoundBox
    t = V(-bb.XMin, -bb.YMin, -bb.ZMin)
    f.translate(t)
    return f, m, t


def compense_kerf(face, kerf):
    """Décale le contour de kerf/2 vers la matière (les trous rétrécissent)."""
    if kerf <= 0:
        return face
    k = kerf / 2.0
    # Contour extérieur et trous décalés séparément : le décalage d'une face
    # entière perd parfois des contours (défaut d'OpenCascade constaté sur un
    # côté percé pour la charnière à vis).
    exterieur = Part.Face(contour(face)).makeOffset2D(k, join=2, fill=False, openResult=False)
    trous = []
    for fil in face.Wires:
        if fil.isSame(contour(face)):
            continue
        # Un trou rond est refait directement : décaler un petit cercle peut
        # faire planter OpenCascade (trous de vis des ferrures).
        if len(fil.Edges) == 1 and isinstance(fil.Edges[0].Curve, Part.Circle):
            cercle = fil.Edges[0].Curve
            if cercle.Radius - k > 0.01:
                trous.append(Part.Face(Part.Wire(Part.Edge(
                    Part.Circle(cercle.Center, V(0, 0, 1), cercle.Radius - k)))))
            continue
        trou = Part.Face(fil)
        try:
            trous.append(trou.makeOffset2D(-k, join=2, fill=False, openResult=False))
        except Exception:
            pass  # trou plus petit que le kerf : il disparaît
    if trous:
        exterieur = exterieur.cut(_fusion(trous))
    faces = exterieur.Faces
    if len(faces) != 1:
        raise ErreurBoite(tr("Compensation du kerf impossible sur une pièce."))
    return faces[0]


def _sans_poches(face, aretes):
    """Rebouche les poches gravées sur la face du dessus : creusées dans le
    solide, elles y font un trou, qui serait découpé au lieu d'être gravé."""
    poches = [a.Curve for a in aretes if a.ShapeType == "Edge" and a.isClosed()]

    def est_poche(fil):
        c = fil.Edges[0].Curve
        return (len(fil.Edges) == 1 and isinstance(c, Part.Circle) and any(
            abs(c.Radius - q.Radius) < 1e-6
            and math.hypot(c.Center.x - q.Center.x, c.Center.y - q.Center.y) < 1e-6
            for q in poches))

    trous = [f for f in face.Wires if not f.isSame(contour(face))]
    if not any(est_poche(f) for f in trous):
        return face
    res = Part.Face(contour(face))
    gardes = [Part.Face(f) for f in trous if not est_poche(f)]
    return res.cut(_fusion(gardes)).Faces[0] if gardes else res


def met_a_plat(pieces, kerf=0.0, espacement=5.0):
    """pieces : [(nom, solide)] -> [(nom, face posée)], rangées deux par deux."""
    return met_a_plat_complet(pieces, kerf, espacement)[0]


def met_a_plat_complet(pieces, kerf=0.0, espacement=5.0, gravures=None):
    """Comme met_a_plat, plus les gravures posées : ([(nom, face)], [(nom, arêtes)])."""
    gravures = gravures or {}
    dico = dict(pieces)
    faces = {}
    graves = {}
    for nom, solide in pieces:
        tourne = nom
        if nom in ("Côté gauche", "Côté droit") and gravures.get(nom):
            # rainures : la face intérieure doit être sur le dessus
            tourne = "Côté droit" if nom == "Côté gauche" else "Côté gauche"
        f, m, t = pose_a_plat(solide, rotations_piece(tourne))
        aretes = []
        for a in gravures.get(nom, []):
            a = a.copy()
            a.transformShape(m)
            a.translate(t)
            a.translate(V(0, 0, -a.BoundBox.ZMin))
            aretes.append(a)
        graves[nom] = aretes
        faces[nom] = compense_kerf(_sans_poches(f, aretes), kerf)

    resultat = []
    res_gravures = []
    y = 0.0
    autres = [n for n in dico if not any(n in r for r in RANGEES)]
    for rangee in RANGEES + [[n] for n in autres]:
        x = 0.0
        hmax = 0.0
        for nom in rangee:
            if nom not in faces:
                continue
            f = faces[nom].copy()
            bb = f.BoundBox
            dep = V(x - bb.XMin, y - bb.YMin, 0)
            f.translate(dep)
            resultat.append((nom, f))
            for a in graves.get(nom, []):
                a.translate(dep)
                res_gravures.append((nom, a))
            x += bb.XLength + espacement
            hmax = max(hmax, bb.YLength)
        if hmax > 0:
            y += hmax + espacement
    return resultat, res_gravures


def planches(p, pieces, gravures=None, avec_kerf=True, espacement=5.0):
    """Mise à plat, une planche par épaisseur et par kerf.

    [(épaisseur, libellé, [(nom, face)], [(nom, arête)])], posées l'une
    au-dessus de l'autre ; libellé : « parois », « fond-couvercle »...
    """
    groupes = {}
    for nom, solide in pieces:
        ep, kerf, libelle = p.planche(nom)
        g = groupes.setdefault((round(ep, 3), round(kerf, 4)), ([], []))
        g[0].append((nom, solide))
        if libelle not in g[1]:
            g[1].append(libelle)
    res = []
    y = 0.0
    # la planche des parois d'abord
    ordre = sorted(groupes.items(), key=lambda kv: "parois" not in kv[1][1])
    for (ep, kerf), (liste, libelles) in ordre:
        faces, traits = met_a_plat_complet(
            liste, kerf if avec_kerf else 0.0, espacement, gravures)
        for _, forme in faces + traits:
            forme.translate(V(0, y, 0))
        res.append((ep, "-".join(libelles), faces, traits))
        y = max(f.BoundBox.YMax for _, f in faces) + 4 * espacement
    return res


# ---------------------------------------------------------------- pièce test


def jeux_test(jeu_min, pas, nombre):
    """Jeux des créneaux de la pièce test, du plus serré au plus libre."""
    return [jeu_min + i * pas for i in range(max(1, int(nombre)))]


def piece_test(e, largeur, jeu_min, pas, nombre=5, kerf=0.0, espacement=5.0,
               diametres=(), jeux_aimant=(), jeux_rainure=(), e_couvercle=0.0):
    """Pièces plates pour régler le serrage : ([(nom, face)], [contours à graver]).

    - « Créneaux » : `nombre` créneaux ouverts, de jeu jeu_min, jeu_min + pas,
      ... ; le créneau n° i est repéré par i petits trous (1 = le plus serré).
    - « Tenon » : un tenon de largeur exacte, à essayer dans chaque créneau.
    - « Aimants » : une rangée de poches par diamètre d'aimant, une poche par
      jeu ; le petit trou marque le côté du premier jeu.
    - « Rainures » : une rainure de glissière par jeu, à essayer avec le bord
      d'une chute ; le petit trou marque la première.
    """
    w = largeur
    jeux = jeux_test(jeu_min, pas, nombre)
    n = len(jeux)
    marge = max(7.0, w * 0.75)
    pas_x = w + 2 * marge
    larg_a = n * pas_x
    haut_a = e + max(12.0, 2 * e)
    a = Part.makePlane(larg_a, haut_a)
    trous = []
    ecart = min(2.2, (pas_x - 3.0) / max(1, n))
    for i, j in enumerate(jeux):
        xc = (i + 0.5) * pas_x
        lw = w + j
        trous.append(Part.makePlane(lw, e + 1, V(xc - lw / 2, haut_a - e, 0)))
        for k in range(i + 1):
            cx = xc + (k - i / 2.0) * ecart
            trous.append(Part.Face(Part.Wire(Part.makeCircle(0.6, V(cx, (haut_a - e) / 2.0, 0)))))
    a = a.cut(_fusion(trous))
    a = _nettoie(a)
    a = a.Faces[0] if a.ShapeType != "Face" else a

    larg_b = w + 2 * marge
    haut_b = max(12.0, 2 * e)
    pts = [
        V(0, 0, 0), V(larg_b, 0, 0), V(larg_b, haut_b, 0),
        V(marge + w, haut_b, 0), V(marge + w, haut_b + e, 0),
        V(marge, haut_b + e, 0), V(marge, haut_b, 0), V(0, haut_b, 0), V(0, 0, 0),
    ]
    b = Part.Face(Part.makePolygon(pts))

    a = compense_kerf(a, kerf)
    b = compense_kerf(b, kerf)
    bb = a.BoundBox
    a.translate(V(-bb.XMin, -bb.YMin, 0))
    bb2 = b.BoundBox
    b.translate(V(-bb2.XMin, a.BoundBox.YMax + espacement - bb2.YMin, 0))
    pieces = [("Créneaux", a), ("Tenon", b)]
    poches = []
    diametres = [x for x in diametres if x > 0]
    if diametres and jeux_aimant:
        bord = 3.0
        cellule = max(diametres) + max(0.0, max(jeux_aimant)) + bord
        x0 = b.BoundBox.XMax + espacement
        y0 = b.BoundBox.YMin
        gauche = bord + 2.0  # place du trou repère
        c = Part.makePlane(gauche + len(jeux_aimant) * cellule + bord,
                           len(diametres) * cellule + bord)
        c = c.cut(Part.Face(Part.Wire(Part.makeCircle(0.6, V(2.5, bord, 0))))).Faces[0]
        c = compense_kerf(c, kerf)
        dep = V(x0 - c.BoundBox.XMin, y0 - c.BoundBox.YMin, 0)
        c.translate(dep)
        pieces.append(("Aimants", c))
        for j, diam in enumerate(diametres):
            for i, jeu in enumerate(jeux_aimant):
                centre = V(gauche + (i + 0.5) * cellule,
                           bord / 2.0 + (j + 0.5) * cellule, 0) + dep
                if diam + jeu > 0:
                    poches.append(Part.Edge(Part.Circle(centre, V(0, 0, 1), (diam + jeu) / 2.0)))
    jeux_rainure = [j for j in jeux_rainure if j > -0.5]
    if jeux_rainure:
        ep = e_couvercle if e_couvercle > 0 else e
        bois = 6.0  # entre deux rainures
        larg = 30.0
        haut = bois + sum(ep + j + bois for j in jeux_rainure)
        c = Part.makePlane(larg, haut)
        c = c.cut(Part.Face(Part.Wire(Part.makeCircle(0.6, V(3.0, bois / 2.0, 0))))).Faces[0]
        c = compense_kerf(c, kerf)
        dep = V(max(f.BoundBox.XMax for _, f in pieces) + espacement - c.BoundBox.XMin,
                -c.BoundBox.YMin, 0)
        c.translate(dep)
        pieces.append(("Rainures", c))
        y = bois
        for j in jeux_rainure:
            poches.append(rectangle(V(-DEBORD, y, 0) + dep, V(larg + 2 * DEBORD, 0, 0),
                                    V(0, ep + j, 0)))
            y += ep + j + bois
    return pieces, poches
