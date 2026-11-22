"""Fenêtre « Configuration » (CDC configuration.md) : menu de pages à gauche, page à droite,
Annuler / Appliquer / OK en bas.

Les pages travaillent sur une copie de travail. OK ou Appliquer valide toutes les pages, puis
les écrit dans un seul lot de modifications (Config.modifications) : une seule écriture, rien
d'écrit si une valeur est refusée.
"""

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (QHBoxLayout, QLabel, QListWidget, QListWidgetItem, QMessageBox, QPushButton,
                               QStackedWidget, QVBoxLayout, QWidget)

from pointeuse import settings
from pointeuse.affichage import titre_application
from pointeuse.config import ConfigInvalide, Raccourci
from pointeuse.pages_config.a_propos import PageAPropos
from pointeuse.pages_config.base import Contexte, ErreurPage, PageConfig, marquer_erreur, ouvrir_fichier
from pointeuse.pages_config.clients import PageClients
from pointeuse.pages_config.reglages import PageFichiers, PageGeneral, PagePause, PageSuivi
from pointeuse.pages_config.sauvegarde import PageSauvegarde
from pointeuse.pages_config.taches import PageBoutons, PageTachesCommunes

# Réponses à « le fichier a été modifié à côté »
RECHARGER = "recharger"
ECRASER = "ecraser"
ANNULER = "annuler"


class FenetreConfig(QWidget):

    enregistree = Signal()            # config écrite : le panneau, le suivi et la sauvegarde rechargent
    sauvegarde_demandee = Signal()    # « Sauvegarder maintenant » (page Sauvegarde)
    suivi_demande = Signal(str, str)  # « Suivi… » (page Clients et projets)

    def __init__(self, contexte: Contexte, parent=None):
        super().__init__(parent, Qt.Window)
        self.contexte = contexte
        self.setObjectName("fenetre_config")
        self.setAttribute(Qt.WA_StyledBackground, True)
        self.setWindowTitle(f"{titre_application()} — Configuration")
        self.resize(settings.LARGEUR_FENETRE_CONFIG_PX, settings.HAUTEUR_FENETRE_CONFIG_PX)
        self._signature = None
        self.en_lecture_seule = False

        # Ordre du menu = ordre d'écriture : Clients avant Boutons rapides (un bouton peut viser
        # un client renommé ou ajouté dans la page Clients).
        self.general = PageGeneral(contexte)
        self.clients = PageClients(contexte)
        self.taches = PageTachesCommunes(contexte)
        self.boutons = PageBoutons(contexte)
        self.pause = PagePause(contexte)
        self.suivi = PageSuivi(contexte)
        self.sauvegarde = PageSauvegarde(contexte)
        self.fichiers = PageFichiers(contexte)
        self.a_propos = PageAPropos(contexte)
        self.pages: list[PageConfig] = [self.general, self.clients, self.taches, self.boutons, self.pause,
                                        self.suivi, self.sauvegarde, self.fichiers, self.a_propos]
        self.clients.page_boutons = self.boutons
        self.clients.bouton_rapide_demande.connect(self._bouton_rapide)
        self.clients.suivi_demande.connect(self.suivi_demande)
        self.sauvegarde.sauvegarde_demandee.connect(self.sauvegarde_demandee)

        # ─── Menu de gauche (charte §F, variante A) ───
        self.menu = QListWidget(objectName="menu_config")
        self.menu.setFixedWidth(settings.LARGEUR_MENU_CONFIG_PX)
        self.menu.setFocusPolicy(Qt.NoFocus)
        self.pile = QStackedWidget()
        for page in self.pages:
            self.menu.addItem(QListWidgetItem(self._libelle_menu(page, False)))
            self.pile.addWidget(page)
            page.modifiee.connect(self._marquer_modifications)
        self.menu.currentRowChanged.connect(self._changer_page)

        self.titre = QLabel(objectName="titre_page")
        self.alerte = QLabel(objectName="alerte", wordWrap=True)
        self.alerte.hide()
        self.bouton_ouvrir_config = QPushButton("Ouvrir la config")
        self.bouton_ouvrir_config.clicked.connect(lambda: ouvrir_fichier(self, self.contexte.config.chemin))
        self.bouton_ouvrir_config.hide()
        self.bouton_annuler = QPushButton("Annuler")
        self.bouton_appliquer = QPushButton("Appliquer")
        self.bouton_ok = QPushButton("OK", objectName="primaire")
        self.bouton_annuler.clicked.connect(self.close)
        self.bouton_appliquer.clicked.connect(self.enregistrer)
        self.bouton_ok.clicked.connect(self._ok)

        droite = QVBoxLayout()
        droite.setContentsMargins(20, 16, 20, 0)
        droite.setSpacing(10)
        droite.addWidget(self.titre)
        droite.addWidget(self.pile, 1)
        corps = QHBoxLayout()
        corps.setContentsMargins(0, 0, 0, 0)
        corps.setSpacing(0)
        corps.addWidget(self.menu)
        corps.addLayout(droite, 1)

        ligne_alerte = QHBoxLayout()
        ligne_alerte.addWidget(self.alerte, 1)
        ligne_alerte.addWidget(self.bouton_ouvrir_config)
        boutons = QHBoxLayout()
        boutons.addStretch()
        boutons.addWidget(self.bouton_annuler)
        boutons.addWidget(self.bouton_appliquer)
        boutons.addWidget(self.bouton_ok)
        bas = QVBoxLayout()
        bas.setContentsMargins(20, 8, 20, 14)
        bas.addLayout(ligne_alerte)
        bas.addLayout(boutons)

        disposition = QVBoxLayout(self)
        disposition.setContentsMargins(0, 0, 0, 0)
        disposition.setSpacing(0)
        disposition.addLayout(corps, 1)
        disposition.addLayout(bas)

    # ─── Ouverture / chargement ──────────────────────────────────────────────

    def ouvrir(self) -> None:
        """Une seule fenêtre : déjà ouverte, elle revient au premier plan sans perdre la saisie."""
        if not self.isVisible():
            self.charger()
            self.menu.setCurrentRow(0)   # toujours sur « Général » (CDC Q6)
        self.show()
        self.raise_()
        self.activateWindow()

    def charger(self) -> None:
        """Relit la config et remplit toutes les pages ; config illisible : lecture seule."""
        config = self.contexte.config
        self._masquer_alerte()
        try:
            # Relecture complète, pas recharger_si_modifie : une erreur déjà signalée par la
            # vérification périodique ne se relève pas (même signature), la fenêtre doit la voir.
            config.charger()
            erreur = None
        except ConfigInvalide as exception:
            erreur = exception
        self.en_lecture_seule = erreur is not None
        if erreur is None:
            for page in self.pages:
                page.charger()
        else:
            self.fichiers.charger()
        for page in self.pages:
            page.lecture_seule(self.en_lecture_seule)
        self.bouton_appliquer.setEnabled(not self.en_lecture_seule)
        self.bouton_ok.setEnabled(not self.en_lecture_seule)
        self.bouton_ouvrir_config.setVisible(self.en_lecture_seule)
        if erreur is not None:
            self._afficher_alerte(f"Fichier de config illisible : {erreur}\n"
                                  "Corrigez-le, puis rouvrez la Configuration.")
        self._signature = config.signature
        self._marquer_modifications()

    # ─── Menu ────────────────────────────────────────────────────────────────

    @staticmethod
    def _libelle_menu(page: PageConfig, modifiee: bool) -> str:
        texte = f"{page.icone}   {page.titre}"
        if modifiee:
            texte += f"  {settings.MARQUE_PAGE_MODIFIEE}"
        return texte

    def _changer_page(self, rang: int) -> None:
        if rang < 0:
            return
        self.pile.setCurrentIndex(rang)
        self.titre.setText(self.pages[rang].titre)

    def afficher_page(self, page: PageConfig) -> None:
        self.menu.setCurrentRow(self.pages.index(page))

    def pages_modifiees(self) -> list[PageConfig]:
        if self.en_lecture_seule:
            return []
        return [page for page in self.pages if page.est_modifiee()]

    def _marquer_modifications(self) -> None:
        modifiees = self.pages_modifiees()
        for rang, page in enumerate(self.pages):
            self.menu.item(rang).setText(self._libelle_menu(page, page in modifiees))

    def _bouton_rapide(self, raccourci: Raccourci) -> None:
        if self.boutons.ajouter_ou_selectionner(raccourci):
            self.afficher_page(self.boutons)
        else:
            self._afficher_alerte(f"{settings.NOMBRE_MAX_RACCOURCIS} boutons rapides au plus : "
                                  "retirez-en un dans la page « Boutons rapides ».")

    # ─── Alerte ──────────────────────────────────────────────────────────────

    def _afficher_alerte(self, texte: str) -> None:
        self.alerte.setText(texte)
        self.alerte.show()

    def _masquer_alerte(self) -> None:
        self.alerte.hide()
        self.alerte.clear()

    # ─── Enregistrement ──────────────────────────────────────────────────────

    def _ok(self) -> None:
        if self.enregistrer():
            self.hide()

    def demander_conflit(self) -> str:
        """Fichier modifié à la main depuis l'ouverture : Recharger / Écraser / Annuler."""
        boite = QMessageBox(QMessageBox.Warning, settings.NOM_APPLICATION,
                            "Le fichier de config a été modifié à côté depuis l'ouverture de la fenêtre.",
                            parent=self)
        recharger = boite.addButton("Recharger (vos changements sont perdus)", QMessageBox.DestructiveRole)
        ecraser = boite.addButton("Écraser", QMessageBox.AcceptRole)
        boite.addButton("Annuler", QMessageBox.RejectRole)
        boite.exec()
        if boite.clickedButton() is recharger:
            return RECHARGER
        if boite.clickedButton() is ecraser:
            return ECRASER
        return ANNULER

    def enregistrer(self) -> bool:
        """Valide toutes les pages et écrit les changements. Vrai si tout est enregistré."""
        if self.en_lecture_seule:
            return False
        self._masquer_alerte()
        config = self.contexte.config
        modifiees = self.pages_modifiees()

        if config.modifie_depuis(self._signature):
            if not modifiees:
                self.charger()   # rien en cours : on prend la version du fichier sans rien demander
                return True
            reponse = self.demander_conflit()
            if reponse == RECHARGER:
                self.charger()
                return False
            if reponse == ANNULER:
                return False

        for page in self.pages:
            try:
                page.valider()
            except ErreurPage as erreur:
                self.afficher_page(page)
                if erreur.champ is not None:
                    marquer_erreur(erreur.champ, True)
                self._afficher_alerte(str(erreur))
                return False

        modifiees = self.pages_modifiees()   # valider() peut propager un renommage aux boutons rapides
        try:
            with config.modifications():
                for page in modifiees:
                    page.appliquer()
        except ConfigInvalide as erreur:
            self._afficher_alerte(f"Rien n'a été enregistré : {erreur}")
            return False
        except ValueError as erreur:
            self._afficher_alerte(f"Rien n'a été enregistré : {erreur}")
            return False
        except OSError as erreur:
            self._afficher_alerte(f"Écriture impossible, rien n'a été enregistré : {erreur}")
            return False

        for page in modifiees:
            page.apres_enregistrement()
        self.charger()
        self.enregistree.emit()
        return True

    def closeEvent(self, evenement) -> None:
        """Annuler ou ✕ : confirmation s'il y a des modifications ; la fenêtre est masquée, pas détruite."""
        if self.pages_modifiees():
            reponse = QMessageBox.question(self, settings.NOM_APPLICATION,
                                           "Fermer sans enregistrer les modifications ?")
            if reponse != QMessageBox.Yes:
                evenement.ignore()
                return
        evenement.ignore()
        self.hide()
