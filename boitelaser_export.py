# -*- coding: utf-8 -*-
# SPDX-License-Identifier: LGPL-2.1-or-later
# Copyright (C) 2026 Cutty6343
"""Export SVG et DXF des pièces à plat (traits rouges de découpe, en mm).

Les droites et les arcs sont écrits tels quels ; toute autre courbe est
discrétisée finement.
"""

import json
import math
import os
import uuid
import zipfile

from boitelaser_langue import tr

TOL = 1e-6


def _p(v):
    return (v.x, v.y)


def _segments_fil(fil):
    """Liste de segments orientés et enchaînés d'un fil fermé.

    Chaque élément : ("ligne", a, b) | ("arc", a, b, centre, rayon, grand, ccw)
    | ("cercle", centre, rayon) | ("poly", [points]).
    """
    aretes = fil.OrderedEdges
    if len(aretes) == 1 and aretes[0].isClosed() and _type(aretes[0]) == "cercle":
        c = aretes[0].Curve
        return [("cercle", _p(c.Center), c.Radius)]

    # point de départ : extrémité de la 1re arête non partagée avec la 2e
    e0 = aretes[0]
    debut = e0.Vertexes[0].Point
    if len(aretes) > 1:
        pts1 = [v.Point for v in aretes[1].Vertexes]
        if any((debut - q).Length < 1e-4 for q in pts1):
            debut = e0.Vertexes[-1].Point

    res = []
    courant = debut
    for ar in aretes:
        a = ar.Vertexes[0].Point
        b = ar.Vertexes[-1].Point
        inverse = (a - courant).Length > 1e-4
        if inverse:
            a, b = b, a
        t = _type(ar)
        if t == "ligne":
            res.append(("ligne", _p(a), _p(b)))
        elif t == "cercle":
            c = ar.Curve
            m = ar.valueAt((ar.FirstParameter + ar.LastParameter) / 2.0)
            croix = (m.x - a.x) * (b.y - m.y) - (m.y - a.y) * (b.x - m.x)
            ouverture = abs(ar.LastParameter - ar.FirstParameter)
            res.append(
                ("arc", _p(a), _p(b), _p(c.Center), c.Radius, ouverture > math.pi, croix > 0)
            )
        else:
            pts = ar.discretize(Deflection=0.005)
            if inverse:
                pts = list(reversed(pts))
            res.append(("poly", [_p(q) for q in pts]))
        courant = b
    return res


def _type(arete):
    nom = type(arete.Curve).__name__
    if nom in ("Line", "LineSegment"):
        return "ligne"
    if nom == "Circle":
        return "cercle"
    return "autre"


def _faces(forme):
    return list(forme.Faces)


def _fils_isoles(forme):
    """Fils hors faces : contours des poches rectangulaires (rainures)."""
    des_faces = {f.hashCode() for face in forme.Faces for f in face.Wires}
    return [f for f in forme.Wires if f.hashCode() not in des_faces]


def _aretes_isolees(forme):
    """Arêtes hors faces et hors fils isolés : les gravures."""
    pris = {a.hashCode() for f in forme.Faces for a in f.Edges}
    pris |= {a.hashCode() for f in _fils_isoles(forme) for a in f.Edges}
    return [a for a in forme.Edges if a.hashCode() not in pris]


def _poches_gravure(forme):
    """Cercles isolés, à graver en plein : [((cx, cy), rayon)]."""
    return [(_p(a.Curve.Center), a.Curve.Radius)
            for a in _aretes_isolees(forme) if a.isClosed()]


def _poches_polygones(forme):
    """Contours isolés à graver en plein : [[points, sans répéter le premier]]."""
    return [[_p(v.Point) for v in f.OrderedVertexes] for f in _fils_isoles(forme)]


def _traits_gravure(forme):
    """Arêtes isolées ouvertes : traits à graver, en listes de points."""
    traits = []
    for a in _aretes_isolees(forme):
        if a.isClosed():
            continue
        if _type(a) == "ligne":
            pts = [a.Vertexes[0].Point, a.Vertexes[-1].Point]
        else:
            pts = a.discretize(Deflection=0.005)
        traits.append([_p(q) for q in pts])
    return traits


# ------------------------------------------------------------------- SVG


def ecrit_svg(forme, chemin, marge=2.0):
    bb = forme.BoundBox
    x0, y1 = bb.XMin - marge, bb.YMax + marge
    w = bb.XLength + 2 * marge
    h = bb.YLength + 2 * marge

    def X(x):
        return "%.4f" % (x - x0)

    def Y(y):
        return "%.4f" % (y1 - y)

    chemins = []
    for face in _faces(forme):
        for fil in face.Wires:
            d = []
            for s in _segments_fil(fil):
                if s[0] == "cercle":
                    (cx, cy), r = s[1], s[2]
                    chemins.append(
                        '<circle cx="%s" cy="%s" r="%.4f"/>' % (X(cx), Y(cy), r)
                    )
                    continue
                if not d:
                    debut = s[1] if s[0] != "poly" else s[1][0]
                    d.append("M %s %s" % (X(debut[0]), Y(debut[1])))
                if s[0] == "ligne":
                    d.append("L %s %s" % (X(s[2][0]), Y(s[2][1])))
                elif s[0] == "arc":
                    _, a, b, c, r, grand, ccw = s
                    # Y inversé : un arc trigonométrique s'affiche dans le sens 0 de SVG
                    d.append(
                        "A %.4f %.4f 0 %d %d %s %s"
                        % (r, r, 1 if grand else 0, 0 if ccw else 1, X(b[0]), Y(b[1]))
                    )
                else:
                    for q in s[1][1:]:
                        d.append("L %s %s" % (X(q[0]), Y(q[1])))
            if d:
                chemins.append('<path d="%s Z"/>' % " ".join(d))

    svg = [
        '<?xml version="1.0" encoding="UTF-8" standalone="no"?>',
        '<svg xmlns="http://www.w3.org/2000/svg" version="1.1" '
        'width="%.3fmm" height="%.3fmm" viewBox="0 0 %.3f %.3f">' % (w, h, w, h),
        '<g fill="none" stroke="#ff0000" stroke-width="0.1">',
    ]
    svg += chemins
    svg += ["</g>"]
    traits = _traits_gravure(forme)
    if traits:
        svg.append('<g fill="none" stroke="#0000ff" stroke-width="0.1">')
        for t in traits:
            svg.append('<path d="M %s"/>' % " L ".join("%s %s" % (X(q[0]), Y(q[1])) for q in t))
        svg.append("</g>")
    poches = _poches_gravure(forme)
    polygones = _poches_polygones(forme)
    if poches or polygones:
        svg.append('<g fill="#000000" stroke="none">')
        for c, r in poches:
            svg.append('<circle cx="%s" cy="%s" r="%.4f"/>' % (X(c[0]), Y(c[1]), r))
        for pts in polygones:
            svg.append('<path d="M %s Z"/>' % " L ".join("%s %s" % (X(q[0]), Y(q[1])) for q in pts))
        svg.append("</g>")
    svg += ["</svg>", ""]
    with open(chemin, "w", encoding="utf-8") as f:
        f.write("\n".join(svg))


# ------------------------------------------------------------------- DXF


def ecrit_dxf(forme, chemin):
    """DXF R12 minimal (LINE, ARC, CIRCLE), unités mm, calque DECOUPE."""
    ents = []

    def ligne(a, b):
        ents.extend(
            ["0", "LINE", "8", "DECOUPE", "62", "1",
             "10", "%.6f" % a[0], "20", "%.6f" % a[1], "30", "0.0",
             "11", "%.6f" % b[0], "21", "%.6f" % b[1], "31", "0.0"]
        )

    for face in _faces(forme):
        for fil in face.Wires:
            for s in _segments_fil(fil):
                if s[0] == "ligne":
                    ligne(s[1], s[2])
                elif s[0] == "cercle":
                    (cx, cy), r = s[1], s[2]
                    ents.extend(
                        ["0", "CIRCLE", "8", "DECOUPE", "62", "1",
                         "10", "%.6f" % cx, "20", "%.6f" % cy, "30", "0.0",
                         "40", "%.6f" % r]
                    )
                elif s[0] == "arc":
                    _, a, b, c, r, grand, ccw = s
                    if not ccw:
                        a, b = b, a
                    a0 = math.degrees(math.atan2(a[1] - c[1], a[0] - c[0])) % 360
                    a1 = math.degrees(math.atan2(b[1] - c[1], b[0] - c[0])) % 360
                    ents.extend(
                        ["0", "ARC", "8", "DECOUPE", "62", "1",
                         "10", "%.6f" % c[0], "20", "%.6f" % c[1], "30", "0.0",
                         "40", "%.6f" % r, "50", "%.6f" % a0, "51", "%.6f" % a1]
                    )
                else:
                    pts = s[1]
                    for i in range(len(pts) - 1):
                        ligne(pts[i], pts[i + 1])

    for t in _traits_gravure(forme):
        for i in range(len(t) - 1):
            ents.extend(
                ["0", "LINE", "8", "GRAVURE", "62", "5",
                 "10", "%.6f" % t[i][0], "20", "%.6f" % t[i][1], "30", "0.0",
                 "11", "%.6f" % t[i + 1][0], "21", "%.6f" % t[i + 1][1], "31", "0.0"]
            )

    for c, r in _poches_gravure(forme):
        ents.extend(
            ["0", "CIRCLE", "8", "POCHE", "62", "3",
             "10", "%.6f" % c[0], "20", "%.6f" % c[1], "30", "0.0", "40", "%.6f" % r])
    for pts in _poches_polygones(forme):
        for a, b in zip(pts, pts[1:] + pts[:1]):
            ents.extend(
                ["0", "LINE", "8", "POCHE", "62", "3",
                 "10", "%.6f" % a[0], "20", "%.6f" % a[1], "30", "0.0",
                 "11", "%.6f" % b[0], "21", "%.6f" % b[1], "31", "0.0"])

    bb = forme.BoundBox
    lignes = [
        "0", "SECTION", "2", "HEADER",
        "9", "$ACADVER", "1", "AC1009",
        "9", "$INSUNITS", "70", "4",
        "9", "$EXTMIN", "10", "%.6f" % bb.XMin, "20", "%.6f" % bb.YMin,
        "9", "$EXTMAX", "10", "%.6f" % bb.XMax, "20", "%.6f" % bb.YMax,
        "0", "ENDSEC",
        "0", "SECTION", "2", "TABLES",
        "0", "TABLE", "2", "LAYER", "70", "3",
        "0", "LAYER", "2", "DECOUPE", "70", "0", "62", "1", "6", "CONTINUOUS",
        "0", "LAYER", "2", "GRAVURE", "70", "0", "62", "5", "6", "CONTINUOUS",
        "0", "LAYER", "2", "POCHE", "70", "0", "62", "3", "6", "CONTINUOUS",
        "0", "ENDTAB",
        "0", "ENDSEC",
        "0", "SECTION", "2", "ENTITIES",
    ] + ents + ["0", "ENDSEC", "0", "EOF", ""]
    with open(chemin, "w", encoding="ascii") as f:
        f.write("\n".join(lignes))


# ------------------------------------------------------------- Bambu Suite
#
# Le .lac de Bambu Suite n'est pas documenté. Relevé sur des projets réels
# (FileVersion 01.05.00.00) : archive ZIP contenant
#   2D/entry.json, 2D/2dmodel.json (objets dessinés),
#   Metadata2D/project_settings.json (traitement de chaque objet),
#   Metadata2D/*.config (machine, matériau, réglages de procédé).
# Dans path_data : « M x y », « L x y », « C fin c1 c2 » (fin en premier),
# axe Y vers le bas. On recopie tout d'un projet modèle de l'utilisateur et
# on ne remplace que le dessin et la liste des traitements.

DOSSIER_BAMBU = os.path.join(
    os.environ.get("LOCALAPPDATA", os.path.expanduser("~")), "Bambu Suite", "projects"
)


class ErreurExport(Exception):
    pass


def cherche_modele_lac():
    """Projet Bambu Suite le plus récent comportant une découpe laser au trait."""
    candidats = []
    for racine, _, fichiers in os.walk(DOSSIER_BAMBU):
        for nom in fichiers:
            if nom.lower().endswith(".lac"):
                p = os.path.join(racine, nom)
                candidats.append((os.path.getmtime(p), p))
    for _, p in sorted(candidats, reverse=True):
        try:
            with zipfile.ZipFile(p) as z:
                reglages = z.read("Metadata2D/project_settings.json").decode("utf-8")
                if "LaserLineCut" in reglages and "2D/2dmodel.json" in z.namelist():
                    return p
        except Exception:
            continue
    return None


def _piece_dessous(cadres, pts):
    """Indice de la pièce qui porte une gravure (points), ou None.

    On compare le milieu de la gravure : une rainure déborde un peu du bord.
    """
    cx = (min(q[0] for q in pts) + max(q[0] for q in pts)) / 2.0
    cy = (min(q[1] for q in pts) + max(q[1] for q in pts)) / 2.0
    for i, b in enumerate(cadres):
        if b.XMin <= cx <= b.XMax and b.YMin <= cy <= b.YMax:
            return i
    return None


def _arc_en_beziers(a, b, c, r, ccw):
    """Arc (repère Y vers le haut) -> liste de (c1, c2, fin) cubiques."""
    a0 = math.atan2(a[1] - c[1], a[0] - c[0])
    a1 = math.atan2(b[1] - c[1], b[0] - c[0])
    s = 1.0 if ccw else -1.0
    balayage = ((a1 - a0) * s) % (2 * math.pi)
    if balayage < 1e-9:
        balayage = 2 * math.pi
    n = max(1, int(math.ceil(balayage / (math.pi / 2) - 1e-9)))
    th = balayage / n
    k = 4.0 / 3.0 * math.tan(th / 4.0) * r
    res = []
    ang = a0
    for _ in range(n):
        ang2 = ang + s * th
        p0 = (c[0] + r * math.cos(ang), c[1] + r * math.sin(ang))
        p3 = (c[0] + r * math.cos(ang2), c[1] + r * math.sin(ang2))
        c1 = (p0[0] - s * k * math.sin(ang), p0[1] + s * k * math.cos(ang))
        c2 = (p3[0] + s * k * math.sin(ang2), p3[1] - s * k * math.cos(ang2))
        res.append((c1, c2, p3))
        ang = ang2
    return res


def _path_data_lac(face, x0, y1):
    def pt(p):
        return "%.6f %.6f" % (p[0] - x0, y1 - p[1])

    morceaux = []
    for fil in face.Wires:
        for s in _segments_fil(fil):
            if s[0] == "cercle":
                (cx, cy), r = s[1], s[2]
                debut = (cx + r, cy)
                morceaux.append("M " + pt(debut))
                for c1, c2, fin in _arc_en_beziers(debut, debut, (cx, cy), r, True):
                    morceaux.append("C %s %s %s" % (pt(fin), pt(c1), pt(c2)))
                continue
            if s[0] == "poly":
                pts = s[1]
                if not morceaux or morceaux[-1] == "Z":
                    morceaux.append("M " + pt(pts[0]))
                for q in pts[1:]:
                    morceaux.append("L " + pt(q))
                continue
            a = s[1]
            if not morceaux or morceaux[-1] == "Z":
                morceaux.append("M " + pt(a))
            if s[0] == "ligne":
                morceaux.append("L " + pt(s[2]))
            else:
                _, a, b, c, r, grand, ccw = s
                for c1, c2, fin in _arc_en_beziers(a, b, c, r, ccw):
                    morceaux.append("C %s %s %s" % (pt(fin), pt(c1), pt(c2)))
        morceaux.append("Z")
    return " ".join(m for m in morceaux if m != "Z")


def ecrit_lac(forme, chemin, modele=None, nom=None, reglages_poches=None):
    """Écrit un projet Bambu Suite : chaque pièce en « LaserLineCut ».

    reglages_poches : un dictionnaire par poche (max_power, speed,
    number_of_passes) ; ce qui manque reste au réglage du matériau. Les cercles
    d'abord, puis les rainures.
    """
    nom = nom or tr("Boite")
    modele = modele or cherche_modele_lac()
    if not modele or not os.path.isfile(modele):
        raise ErreurExport(
            tr("Aucun projet Bambu Suite avec une découpe laser n'a été trouvé "
               "pour servir de modèle. Ouvre Bambu Suite, importe un SVG, mets-le "
               "en découpe avec ton matériau, puis enregistre le projet.")
        )
    bb = forme.BoundBox
    x0, y1 = bb.XMin, bb.YMax

    with zipfile.ZipFile(modele) as z:
        contenus = {n: z.read(n) for n in z.namelist()}
    entree = json.loads(contenus["2D/entry.json"].decode("utf-8"))
    reglages = json.loads(contenus["Metadata2D/project_settings.json"].decode("utf-8"))
    version = entree.get("FileVersion", "01.05.00.00")

    ident = 1000
    objets = []
    composants = []
    traitements = []
    cadres = [face.BoundBox for face in forme.Faces]
    par_piece = {i: [] for i in range(len(cadres))}  # découpe, puis gravures

    def range_objet(piece):
        """Range le dernier objet créé avec sa pièce, ou seul à défaut."""
        c = {"obj_id": ident, "transform": "1 0 0 1 0 0"}
        (composants if piece is None else par_piece[piece]).append(c)

    for i, face in enumerate(forme.Faces):
        ident += 1
        objets.append({
            "color": "255 0 0 255",
            "flags": ["FreeAspectRatio"],
            "is_closed": True,
            "name": "%s %d" % (nom, i + 1),
            "obj_id": ident,
            "path_data": _path_data_lac(face, x0, y1),
            "type": "PathObject",
            "uuid": str(uuid.uuid4()),
        })
        range_objet(i)
        traitements.append({"obj_id": ident, "process_type": "LaserLineCut"})
    # un objet par pièce pour ses traits, afin de le grouper avec elle
    traits_de = {}
    for t in _traits_gravure(forme):
        traits_de.setdefault(_piece_dessous(cadres, t), []).append(t)
    for piece, traits in traits_de.items():
        ident += 1
        d = " ".join(
            "M " + " L ".join("%.6f %.6f" % (q[0] - x0, y1 - q[1]) for q in t) for t in traits)
        objets.append({
            "color": "0 0 255 255",
            "flags": ["FreeAspectRatio"],
            "is_closed": False,
            "name": tr("%s gravure") % nom,
            "obj_id": ident,
            "path_data": d,
            "type": "PathObject",
            "uuid": str(uuid.uuid4()),
        })
        range_objet(piece)
        traitements.append({"obj_id": ident, "process_type": "LaserLineEngrave"})
    # une poche = un objet, pour pouvoir régler ses passes séparément
    def pt(q):
        return "%.6f %.6f" % (q[0] - x0, y1 - q[1])

    traces = []
    for c, r in _poches_gravure(forme):
        debut = (c[0] + r, c[1])
        d = ["M " + pt(debut)]
        for c1, c2, fin in _arc_en_beziers(debut, debut, c, r, True):
            d.append("C %s %s %s" % (pt(fin), pt(c1), pt(c2)))
        traces.append((tr("poche"), d, _piece_dessous(cadres, [c])))
    for pts in _poches_polygones(forme):
        traces.append((tr("rainure"), ["M " + pt(pts[0])] + ["L " + pt(q) for q in pts[1:] + pts[:1]],
                       _piece_dessous(cadres, pts)))
    for i, (genre, d, piece) in enumerate(traces):
        ident += 1
        objets.append({
            "color": "33 150 243 255",
            "flags": ["FreeAspectRatio"],
            "is_closed": True,
            "name": "%s %s %d" % (nom, genre, i + 1),
            "obj_id": ident,
            "path_data": " ".join(d),
            "type": "PathObject",
            "uuid": str(uuid.uuid4()),
        })
        range_objet(piece)
        traitement = {"obj_id": ident, "process_type": "LaserFillEngrave"}
        if reglages_poches and i < len(reglages_poches) and reglages_poches[i]:
            traitement["LaserFillEngrave"] = dict(reglages_poches[i])
        traitements.append(traitement)
    # Une pièce et ses gravures forment un groupe (« ModelGroup », comme avec
    # Grouper dans Bambu Suite) : elles se déplacent ensemble.
    pieces = []
    for i, liste in par_piece.items():
        if len(liste) == 1:
            pieces += liste
            continue
        ident += 1
        objets.append({
            "components": liste,
            "flags": ["FreeAspectRatio"],
            "name": tr("%s %d avec gravures") % (nom, i + 1),
            "obj_id": ident,
            "path_data": "",
            "type": "ModelGroup",
            "uuid": str(uuid.uuid4()),
        })
        pieces.append({"obj_id": ident, "transform": "1 0 0 1 0 0"})
    composants = pieces + composants
    ident += 1
    groupe = ident
    objets.append({
        "components": composants,
        "flags": ["FreeAspectRatio"],
        "name": nom,
        "obj_id": groupe,
        "type": "AttachedGroup",
        "uuid": str(uuid.uuid4()),
    })
    place = {"obj_id": groupe, "transform": "1 0 0 1 10 10"}
    modele2d = {
        "Application": entree.get("Application", "Bambu Suite"),
        "FileVersion": version,
        "canvas_list": [{
            "components": [place],
            "index": 1,
            "name": "",
            "obj_list": objets,
            "type_count": {},
        }],
    }

    toile = reglages["canvas_settings"][0]
    lot = toile["making_batch_list"][0]
    plateau = lot["making_plate_list"][0]
    plateau["components"] = [dict(place)]
    lot["making_plate_list"] = [plateau]
    # objets laissés hors du plateau dans le projet modèle : ils n'existent pas
    # ici, et Bambu Suite avertit à l'ouverture qu'il ne les trouve pas
    lot.pop("unarranged_list", None)
    toile["making_batch_list"] = [lot]
    toile["object_settings"] = traitements
    reglages["canvas_settings"] = [toile]

    contenus["2D/2dmodel.json"] = json.dumps(modele2d, indent=4, ensure_ascii=False).encode("utf-8")
    contenus["Metadata2D/project_settings.json"] = json.dumps(
        reglages, indent=4, ensure_ascii=False).encode("utf-8")
    with zipfile.ZipFile(chemin, "w", zipfile.ZIP_DEFLATED) as z:
        for n, data in contenus.items():
            z.writestr(n, data)
    return modele, lot.get("material_name", "")


def exporte(forme, chemin, modele_lac=None, reglages_poches=None):
    ext = chemin.lower()
    if ext.endswith(".dxf"):
        ecrit_dxf(forme, chemin)
    elif ext.endswith(".lac"):
        return ecrit_lac(forme, chemin, modele_lac, reglages_poches=reglages_poches)
    else:
        ecrit_svg(forme, chemin)
