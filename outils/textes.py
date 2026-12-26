# -*- coding: utf-8 -*-
# SPDX-License-Identifier: LGPL-2.1-or-later
# Copyright (C) 2026 Cutty6343
"""Met à jour traductions/textes.csv, puis fabrique les fichiers .qm.

    freecadcmd outils/textes.py

textes.csv a une colonne par langue (séparateur « ; », s'ouvre dans un
tableur) : la colonne fr sert de clé, ne pas la changer. Une langue est
fabriquée dès que toutes ses cases sont remplies ; il faut « lrelease6 » ou
« lrelease » dans le PATH.
"""

import ast
import csv
import os
import re
import shutil
import subprocess
import sys
from xml.sax.saxutils import escape

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TRADUCTIONS = os.path.join(RACINE, "traductions")
CSV = os.path.join(TRADUCTIONS, "textes.csv")
LANGUES = ["en", "de", "es"]
PIECES_ET_PLANCHES = [
    "Fond", "Couvercle", "Dessus", "Avant", "Arrière", "Côté gauche", "Côté droit",
    "Avant bas", "Arrière bas", "Côté gauche bas", "Côté droit bas",
    "Avant haut", "Arrière haut", "Côté gauche haut", "Côté droit haut",
    "Baguette haute gauche", "Baguette haute droite",
    "Baguette basse gauche", "Baguette basse droite",
    "Bordure avant", "Bordure arrière", "Bordure gauche", "Bordure droite",
    "Cale charnière gauche bas", "Cale charnière droite bas", "Cale fermoir bas",
    "Cale charnière gauche haut", "Cale charnière droite haut", "Cale fermoir haut",
    "Barrette", "vis du fermoir", "vis de la charnière gauche", "vis de la charnière droite",
    "L'épaisseur", "L'épaisseur du fond", "L'épaisseur du couvercle",
    "fond", "couvercle", "dessus", "parois", "Personnalisé", "(aucun)",
]


def textes_code():
    """Arguments constants de tr() dans tous les modules."""
    for nom in sorted(os.listdir(RACINE)):
        if not nom.endswith(".py"):
            continue
        with open(os.path.join(RACINE, nom), encoding="utf-8") as f:
            arbre = ast.parse(f.read())
        for n in ast.walk(arbre):
            if isinstance(n, ast.Call) and getattr(n.func, "id", getattr(n.func, "attr", "")) == "tr":
                for a in n.args:
                    if isinstance(a, ast.Constant):
                        yield a.value


def textes_proprietes():
    """Noms, groupes et aides des propriétés, lus sur de vrais objets."""
    import FreeCAD as App
    import boitelaser_langue as langue
    import boitelaser_montage as montage
    import boitelaser_objets as objets
    doc = App.newDocument("textes")
    boite = objets.cree_boite(doc)
    for obj in (boite, objets.cree_a_plat(boite), objets.cree_piece_test(doc),
                *montage.cree_montage(boite)):
        temoin = doc.addObject("Part::FeaturePython", "temoin")
        for prop in obj.PropertiesList:
            if prop not in temoin.PropertiesList:
                yield obj.getGroupOfProperty(prop)
                yield langue._separe(prop)
                yield obj.getDocumentationOfProperty(prop)


def lignes():
    import boitelaser_core as core
    vus = set()
    choix = [c for liste in core.CHOIX.values() for c in liste]
    for contexte, source in (("App::Property", textes_proprietes()),
                             ("Leezerd", choix + PIECES_ET_PLANCHES + list(textes_code()))):
        for t in source:
            if re.search("[A-Za-z]{2}", t) and (contexte, t) not in vus:
                vus.add((contexte, t))
                yield contexte, t


def lit():
    if not os.path.exists(CSV):
        return {}
    with open(CSV, encoding="utf-8-sig", newline="") as f:
        return {(r["contexte"], r["fr"]): r for r in csv.DictReader(f, delimiter=";")}


def ecrit(tout):
    with open(CSV, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["contexte", "fr"] + LANGUES)
        for r in tout:
            w.writerow([r["contexte"], r["fr"]] + [r[la] for la in LANGUES])


def fabrique(langue, tout):
    ts = os.path.join(TRADUCTIONS, "leezerd_%s.ts" % langue)
    with open(ts, "w", encoding="utf-8") as f:
        f.write('<?xml version="1.0" encoding="utf-8"?>\n<!DOCTYPE TS>\n'
                '<TS version="2.1" language="%s" sourcelanguage="fr">\n' % langue)
        for contexte in ("App::Property", "Leezerd"):
            f.write("<context>\n  <name>%s</name>\n" % contexte)
            for r in tout:
                if r["contexte"] == contexte:
                    f.write("  <message>\n    <source>%s</source>\n    <translation>%s</translation>\n"
                            "  </message>\n" % (escape(r["fr"]), escape(r[langue])))
            f.write("</context>\n")
        f.write("</TS>\n")
    outil = shutil.which("lrelease6") or shutil.which("lrelease")
    subprocess.run([outil, "-silent", ts, "-qm", ts[:-3] + ".qm"], check=True)
    os.remove(ts)


def controle(langue, tout):
    """Mêmes %s, %d… dans le même ordre que le français."""
    marques = re.compile(r"%[-+.\d]*[a-z]")
    for r in tout:
        t = r[langue]
        if t and "%," not in t and "% " not in r["fr"] and marques.findall(t) != marques.findall(r["fr"]):
            raise SystemExit("%s : marques différentes dans « %s »" % (langue, r["fr"]))


def principal():
    sys.path.insert(0, RACINE)
    connus = lit()
    tout = []
    for contexte, fr in lignes():
        r = connus.get((contexte, fr), {})
        tout.append(dict({la: r.get(la) or "" for la in LANGUES}, contexte=contexte, fr=fr))
    ecrit(tout)
    for la in LANGUES:
        vides = [r["fr"] for r in tout if not r[la]]
        print("%s : %d textes, %d à traduire" % (la, len(tout), len(vides)))
        controle(la, tout)
        if not vides:
            fabrique(la, tout)


try:
    principal()
except BaseException:
    import traceback
    traceback.print_exc()
finally:
    sys.stdout.flush()
    os._exit(0)
