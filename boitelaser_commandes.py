# -*- coding: utf-8 -*-
# SPDX-License-Identifier: LGPL-2.1-or-later
# Copyright (C) 2026 Cutty6343
"""Commandes (barre d'outils et menu) de l'atelier Leezerd."""

import os
import re

import FreeCAD as App
import FreeCADGui as Gui

import boitelaser_objets as objets
import boitelaser_export as export
import boitelaser_langue as langue
import boitelaser_prefs as prefs
from boitelaser_langue import tr


def _type(obj):
    return getattr(getattr(obj, "Proxy", None), "Type", "")


def _selection(types):
    for o in Gui.Selection.getSelection():
        if _type(o) in types:
            return o
    doc = App.ActiveDocument
    if doc:
        trouves = [o for o in doc.Objects if _type(o) in types]
        if len(trouves) == 1:
            return trouves[0]
    return None


def _message(texte):
    from PySide import QtGui
    QtGui.QMessageBox.information(Gui.getMainWindow(), "Leezerd", texte)


class CmdNouvelleBoite:
    style = "Ouverte"

    def GetResources(self):
        return {
            "Pixmap": objets.icone("boite"),
            "MenuText": tr("Nouvelle boîte ouverte"),
            "ToolTip": tr("Crée une boîte à créneaux sans couvercle. Pour changer ensuite : "
                       "propriété Style dans l'onglet Données"),
        }

    def Activated(self):
        doc = App.ActiveDocument or App.newDocument(tr("Boite"))
        doc.openTransaction(tr("Nouvelle boîte"))
        obj = objets.cree_boite(doc)
        if obj.Style != tr(self.style):
            obj.Style = tr(self.style)
            doc.recompute()
        doc.commitTransaction()
        Gui.Selection.clearSelection()
        Gui.Selection.addSelection(obj)
        Gui.ActiveDocument.ActiveView.viewIsometric()
        Gui.SendMsgToActiveView("ViewFit")

    def IsActive(self):
        return True


class CmdNouvelleBoiteCouvercle(CmdNouvelleBoite):
    style = "Couvercle"

    def GetResources(self):
        return {
            "Pixmap": objets.icone("boite_couvercle"),
            "MenuText": tr("Nouvelle boîte à couvercle"),
            "ToolTip": tr("Crée une boîte à créneaux avec couvercle à charnière. Pour changer ensuite : "
                       "propriété Style dans l'onglet Données"),
        }


class CmdNouvelleBoiteGlissiere(CmdNouvelleBoite):
    style = "Glissière"

    def GetResources(self):
        return {
            "Pixmap": objets.icone("boite_glissiere"),
            "MenuText": tr("Nouvelle boîte à glissière"),
            "ToolTip": tr("Crée une boîte à couvercle coulissant, comme un plumier. Pour changer "
                       "ensuite : propriété Style dans l'onglet Données"),
        }


class CmdNouvelleBoiteDeuxParties(CmdNouvelleBoite):
    style = "Deux parties"

    def GetResources(self):
        return {
            "Pixmap": objets.icone("boite_deux_parties"),
            "MenuText": tr("Nouvelle boîte en deux parties"),
            "ToolTip": tr("Crée un coffret : un bas et un haut, avec bordure intérieure ou charnières "
                       "et fermoir du commerce (propriété Assemblage)"),
        }


class CmdMettreAPlat:
    def GetResources(self):
        return {
            "Pixmap": objets.icone("aplat"),
            "MenuText": tr("Mettre à plat"),
            "ToolTip": tr("Pose les pièces de la boîte sélectionnée à plat, kerf compris"),
        }

    def Activated(self):
        boite = _selection(("BoiteLaser",))
        if boite is None:
            _message(tr("Sélectionne d'abord une boîte."))
            return
        doc = boite.Document
        doc.openTransaction(tr("Mettre à plat"))
        objets.cree_a_plat(boite)
        doc.commitTransaction()
        Gui.SendMsgToActiveView("ViewFit")

    def IsActive(self):
        return App.ActiveDocument is not None


class CmdMontage:
    def GetResources(self):
        return {
            "Pixmap": objets.icone("montage"),
            "MenuText": tr("Coffret monté avec ferrures"),
            "ToolTip": tr("Montre le bas et le haut d'une boîte en deux parties avec leurs charnières "
                          "et leur fermoir, en deux objets à ouvrir ou à relier dans Assembly"),
        }

    @staticmethod
    def boite_a_ferrures():
        """La boîte choisie si elle a des ferrures ; sinon un message et None."""
        import boitelaser_core as core
        boite = _selection(("BoiteLaser",))
        if boite is None:
            _message(tr("Sélectionne d'abord une boîte."))
            return None
        if not core.Params.depuis_objet(boite).ferrures:
            _message(tr("Il faut une boîte de style « Deux parties » avec des charnières extérieures."))
            return None
        return boite

    def Activated(self):
        import boitelaser_montage as montage
        boite = self.boite_a_ferrures()
        if boite is None:
            return
        doc = boite.Document
        doc.openTransaction(tr("Coffret monté avec ferrures"))
        bas, haut = montage.cree_montage(boite)
        boite.ViewObject.Visibility = False
        bas.ViewObject.Visibility = haut.ViewObject.Visibility = True
        doc.commitTransaction()
        Gui.Selection.clearSelection()
        Gui.Selection.addSelection(haut)  # sa propriété Ouverture est sous les yeux
        Gui.SendMsgToActiveView("ViewFit")

    def IsActive(self):
        return App.ActiveDocument is not None


class CmdAssemblage:
    def GetResources(self):
        return {
            "Pixmap": objets.icone("assemblage"),
            "MenuText": tr("Coffret articulé dans Assembly"),
            "ToolTip": tr("Crée un assemblage FreeCAD : le bas est fixe, le haut tourne sur ses "
                          "charnières et s'ouvre à la souris"),
        }

    def Activated(self):
        import boitelaser_core as core
        import boitelaser_montage as montage
        boite = CmdMontage.boite_a_ferrures()
        if boite is None:
            return
        doc = boite.Document
        doc.openTransaction(tr("Coffret articulé dans Assembly"))
        try:
            montage.cree_assemblage(boite)
        except (ImportError, core.ErreurBoite) as err:
            doc.abortTransaction()
            _message(tr("Assemblage impossible : %s") % err)
            return
        doc.commitTransaction()
        Gui.SendMsgToActiveView("ViewFit")

    def IsActive(self):
        return App.ActiveDocument is not None


class CmdExporter:
    def GetResources(self):
        return {
            "Pixmap": objets.icone("export"),
            "MenuText": tr("Exporter DXF / SVG / LAC"),
            "ToolTip": tr("Exporte les pièces à plat (ou la pièce test) pour la découpe laser : DXF, SVG ou projet Bambu Suite (.lac)"),
        }

    def Activated(self):
        from PySide import QtGui
        obj = _selection(("BoiteLaserAPlat", "BoiteLaserPieceTest", "BoiteLaser"))
        if obj is None:
            _message(tr("Sélectionne une boîte, sa mise à plat ou une pièce test."))
            return
        if _type(obj) == "BoiteLaser":
            liees = [o for o in obj.InList if _type(o) == "BoiteLaserAPlat"]
            if liees:
                obj = liees[0]
            else:
                obj = objets.cree_a_plat(obj)
        # après une mise à jour de l'atelier, FreeCAD croit les formes à jour
        for o in (getattr(obj, "Source", None), obj):
            if o is not None:
                o.touch()
        obj.Document.recompute()
        if obj.Shape.isNull() or not obj.Shape.Faces:
            _message(tr("Rien à exporter : vérifie le champ « %s » de la boîte.") % langue.nom_propriete("Etat"))
            return
        prefs = App.ParamGet("User parameter:BaseApp/Preferences/Mod/BoiteLaser")
        dossier = prefs.GetString("DernierDossier", os.path.expanduser("~"))
        ext = prefs.GetString("DernierFormat", ".svg")
        filtres = {".svg": "SVG (*.svg)", ".dxf": "DXF (*.dxf)", ".lac": "Bambu Suite (*.lac)"}
        if ext not in filtres:
            ext = ".svg"
        titre = tr("Exporter pour la découpe laser")
        source = getattr(obj, "Source", None)
        if source is not None and getattr(source, "TailleInterieure", ""):
            titre = tr("Exporter : INTÉRIEUR %s, extérieur %s") % (
                source.TailleInterieure, source.TailleExterieure)
        nom_defaut = os.path.join(dossier, obj.Label.replace(" ", "_") + ext)
        chemin, filtre = QtGui.QFileDialog.getSaveFileName(
            Gui.getMainWindow(), titre, nom_defaut,
            ";;".join(filtres.values()), filtres[ext],
        )
        if not chemin:
            return
        if os.path.splitext(chemin)[1].lower() not in (".svg", ".dxf", ".lac"):
            chemin += ".lac" if "lac" in filtre else ".dxf" if "dxf" in filtre else ".svg"
        base, ext = os.path.splitext(chemin)
        fichiers = [("", obj.Shape, objets.reglages_poches(obj))]
        if _type(obj) == "BoiteLaserAPlat" and source is not None:
            fichiers = obj.Proxy.fichiers(obj)
        chemins = [base + suffixe + ext for suffixe, _, _ in fichiers]
        if len(chemins) > 1:
            # la fenêtre de fichier n'a pas pu demander confirmation pour ces noms
            existants = [os.path.basename(c) for c in chemins if os.path.exists(c)]
            if existants and QtGui.QMessageBox.question(
                    Gui.getMainWindow(), "Leezerd",
                    tr("Remplacer ces fichiers ?") + "\n\n" + "\n".join(existants),
                    QtGui.QMessageBox.Yes | QtGui.QMessageBox.No) != QtGui.QMessageBox.Yes:
                return
        try:
            for c, (_, forme, poches) in zip(chemins, fichiers):
                info = export.exporte(forme, c, reglages_poches=poches)
        except export.ErreurExport as err:
            _message(str(err))
            return
        prefs.SetString("DernierDossier", os.path.dirname(chemin))
        prefs.SetString("DernierFormat", os.path.splitext(chemin)[1].lower())
        for c in chemins:
            App.Console.PrintMessage(tr("Leezerd : exporté vers %s") % c + "\n")
        if len(chemins) > 1:
            _message(tr("Plusieurs planches, donc un fichier chacune :") + "\n\n"
                     + "\n".join(os.path.basename(c) for c in chemins)
                     + ("\n\n" + tr("Dans Bambu Suite, choisis le matériau de chaque planche.")
                        if ext.lower() == ".lac" else ""))
        if info:
            modele, materiau = info
            App.Console.PrintMessage(
                tr("Leezerd : réglages Bambu Suite repris de %s (matériau : %s)")
                % (modele, materiau or tr("non précisé")) + "\n"
            )

    def IsActive(self):
        return App.ActiveDocument is not None


class CmdPieceTest:
    def GetResources(self):
        return {
            "Pixmap": objets.icone("test"),
            "MenuText": tr("Pièce test de serrage / poches / rainures"),
            "ToolTip": tr("Un tenon, une série de créneaux des poches d'aimants et des rainures de glissière, pour régler kerf, jeux et profondeur de gravure"),
        }

    def Activated(self):
        doc = App.ActiveDocument or App.newDocument(tr("Boite"))
        boite = _selection(("BoiteLaser",))
        doc.openTransaction(tr("Pièce test"))
        objets.cree_piece_test(doc, boite)
        doc.commitTransaction()
        Gui.SendMsgToActiveView("ViewFit")

    def IsActive(self):
        return True


def _actualise_toutes_les_listes():
    for doc in App.listDocuments().values():
        for o in doc.Objects:
            if _type(o) == "BoiteLaser":
                o.Proxy._sans_effet(o, prefs.actualise_liste)


class CmdEnregistrerDefaut:
    def GetResources(self):
        return {
            "Pixmap": objets.icone("defaut"),
            "MenuText": tr("Enregistrer comme défaut"),
            "ToolTip": tr("Les réglages de la boîte sélectionnée deviennent ceux de chaque nouvelle boîte "
                       "(gardés dans les préférences de FreeCAD)"),
        }

    def Activated(self):
        boite = _selection(("BoiteLaser",))
        if boite is None:
            _message(tr("Sélectionne d'abord une boîte."))
            return
        prefs.enregistre_defauts(boite)
        _message(tr("Les réglages de « %s » seront ceux des prochaines boîtes.") % boite.Label)

    def IsActive(self):
        return App.ActiveDocument is not None


class CmdOublierDefaut:
    def GetResources(self):
        return {
            "MenuText": tr("Rétablir les défauts d'origine"),
            "ToolTip": tr("Oublie les réglages enregistrés comme défaut (les matériaux sont gardés)"),
        }

    def Activated(self):
        prefs.oublie_defauts()
        _message(tr("Les nouvelles boîtes reprendront les réglages d'origine."))

    def IsActive(self):
        return True


class CmdEnregistrerMateriau:
    def GetResources(self):
        return {
            "Pixmap": objets.icone("materiau"),
            "MenuText": tr("Enregistrer le matériau…"),
            "ToolTip": tr("Garde l'épaisseur, le kerf, les jeux et le chanfrein de la boîte sélectionnée "
                       "sous un nom de matériau, à choisir ensuite dans la propriété Materiau"),
        }

    def Activated(self):
        from PySide import QtGui
        boite = _selection(("BoiteLaser",))
        if boite is None:
            _message(tr("Sélectionne d'abord une boîte."))
            return
        actuel = boite.Materiau if boite.Materiau != tr(prefs.AUCUN) else ""
        nom, ok = QtGui.QInputDialog.getText(
            Gui.getMainWindow(), tr("Enregistrer le matériau"),
            tr("Nom du matériau (par ex. Peuplier 4 mm) :"), text=actuel)
        nom = (nom or "").strip()
        if not ok or not nom or nom in (prefs.AUCUN, tr(prefs.AUCUN)):
            return
        prefs.enregistre_materiau(nom, boite)
        _actualise_toutes_les_listes()
        boite.Proxy._sans_effet(boite, lambda o: setattr(o, "Materiau", nom))
        _message(tr("Matériau « %s » enregistré.") % nom)

    def IsActive(self):
        return App.ActiveDocument is not None


class CmdSupprimerMateriau:
    def GetResources(self):
        return {
            "MenuText": tr("Supprimer un matériau…"),
            "ToolTip": tr("Retire un matériau de la liste"),
        }

    def Activated(self):
        from PySide import QtGui
        noms = sorted(prefs.materiaux(), key=str.lower)
        if not noms:
            _message(tr("Aucun matériau enregistré."))
            return
        nom, ok = QtGui.QInputDialog.getItem(
            Gui.getMainWindow(), tr("Supprimer un matériau"), tr("Matériau :"), noms, 0, False)
        if ok and nom:
            prefs.supprime_materiau(nom)
            _actualise_toutes_les_listes()

    def IsActive(self):
        return True


class CmdModeEmploi:
    def GetResources(self):
        return {
            "MenuText": tr("Mode d'emploi"),
            "ToolTip": tr("Ouvre le mode d'emploi de Leezerd dans une fenêtre"),
        }

    def Activated(self):
        from PySide import QtCore, QtGui
        nom = "LISEZMOI.md" if langue.LANGUE == langue.SOURCE else "README.md"
        with open(os.path.join(objets.DOSSIER, nom), encoding="utf-8") as f:
            texte = f.read()
        # l'éditeur de Qt n'affiche pas les balises HTML du fichier
        balise = r'<img src="([^"]+)" width="(\d+)" alt="([^"]*)">'
        images = re.findall(balise, texte)
        fenetre = QtGui.QDialog(Gui.getMainWindow())
        fenetre.setAttribute(QtCore.Qt.WA_DeleteOnClose)
        fenetre.setWindowTitle(tr("Mode d'emploi") + " - Leezerd")
        vue = QtGui.QTextBrowser(fenetre)
        vue.setOpenLinks(False)
        if hasattr(vue, "setMarkdown"):
            vue.setMarkdown(re.sub(balise, r"![\3](\1)", texte))
        else:  # Qt avant 5.14 (FreeCAD 0.19) : texte simple, sans images
            vue.setPlainText(re.sub(balise + r"\n*", "", texte))
            images = []
        for chemin, largeur, _ in images:
            image = QtGui.QImage(os.path.join(objets.DOSSIER, *chemin.split("/")))
            vue.document().addResource(
                QtGui.QTextDocument.ImageResource, QtCore.QUrl(chemin),
                image.scaledToWidth(int(largeur), QtCore.Qt.SmoothTransformation))
        cadre = QtGui.QVBoxLayout(fenetre)
        cadre.setContentsMargins(0, 0, 0, 0)
        cadre.addWidget(vue)
        fenetre.resize(900, 750)
        fenetre.show()  # sans bloquer FreeCAD : on peut lire en travaillant

    def IsActive(self):
        return True


class CmdLangue:
    def GetResources(self):
        return {
            "MenuText": "Langue / Language…",
            "ToolTip": tr("Langue des textes de Leezerd, au prochain démarrage de FreeCAD"),
        }

    def Activated(self):
        from PySide import QtGui
        codes = [""] + langue.disponibles()
        noms = [tr("Comme FreeCAD")] + [langue.NOMS.get(c, c) for c in codes[1:]]
        actuel = langue.choix_enregistre()
        nom, ok = QtGui.QInputDialog.getItem(
            Gui.getMainWindow(), "Langue / Language", tr("Langue de Leezerd :"), noms,
            codes.index(actuel) if actuel in codes else 0, False)
        if ok and nom:
            langue.enregistre_choix(codes[noms.index(nom)])
            _message(tr("Redémarre FreeCAD pour changer la langue."))

    def IsActive(self):
        return True


COMMANDES = [
    ("BoiteLaser_Nouvelle", CmdNouvelleBoite()),
    ("BoiteLaser_NouvelleCouvercle", CmdNouvelleBoiteCouvercle()),
    ("BoiteLaser_NouvelleGlissiere", CmdNouvelleBoiteGlissiere()),
    ("BoiteLaser_NouvelleDeuxParties", CmdNouvelleBoiteDeuxParties()),
    ("BoiteLaser_APlat", CmdMettreAPlat()),
    ("BoiteLaser_Montage", CmdMontage()),
    ("BoiteLaser_Assemblage", CmdAssemblage()),
    ("BoiteLaser_Exporter", CmdExporter()),
    ("BoiteLaser_PieceTest", CmdPieceTest()),
    ("BoiteLaser_EnregistrerDefaut", CmdEnregistrerDefaut()),
    ("BoiteLaser_EnregistrerMateriau", CmdEnregistrerMateriau()),
]
SEULEMENT_MENU = [
    ("BoiteLaser_OublierDefaut", CmdOublierDefaut()),
    ("BoiteLaser_SupprimerMateriau", CmdSupprimerMateriau()),
    ("BoiteLaser_Langue", CmdLangue()),
    ("BoiteLaser_ModeEmploi", CmdModeEmploi()),
]

for _nom, _cmd in COMMANDES + SEULEMENT_MENU:
    Gui.addCommand(_nom, _cmd)

NOMS = [n for n, _ in COMMANDES]
NOMS_MENU = NOMS + ["Separator"] + [n for n, _ in SEULEMENT_MENU]
