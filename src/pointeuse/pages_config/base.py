"""Base des pages de la fenêtre « Configuration » (CDC configuration.md) et petits widgets communs.

Chaque page travaille sur une copie de travail : ses champs. `charger()` les remplit depuis
la config, `est_modifiee()` les compare à ce qui a été chargé, `valider()` les contrôle et
`appliquer()` les écrit, dans le lot de modifications ouvert par la fenêtre
(Config.modifications) : une seule écriture pour toutes les pages, rien d'écrit en cas d'erreur.
"""

from dataclasses import dataclass
from pathlib import Path

from PySide6.QtCore import Qt, QUrl, Signal
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (QHBoxLayout, QLabel, QListWidget, QListWidgetItem, QMessageBox, QPushButton,
                               QVBoxLayout, QWidget)

from pointeuse import settings
from pointeuse.config import Config
from pointeuse.copie_externe import CopieExterne
from pointeuse.moteur import Moteur
from pointeuse.suivi import JournalSuivi


@dataclass
class Contexte:
    """Ce dont les pages ont besoin, en plus de la config."""
    moteur: Moteur                       # config, CSV, ligne en cours (savoir si un nom est déjà pointé)
    journal_suivi: JournalSuivi | None   # statut des projets, affiché en lecture seule
    copie: CopieExterne | None           # état de la sauvegarde ; None : pas de sauvegarde (tests)
    logiciel: Path                       # dossier du logiciel : base des chemins relatifs de [donnees]

    @property
    def config(self) -> Config:
        return self.moteur.config

    @property
    def donnees(self) -> Path:
        """Dossier data/ : celui du fichier de config."""
        return self.moteur.config.chemin.parent


class ErreurPage(Exception):
    """Valeur refusée par valider() : message affiché, champ surligné en rouge."""

    def __init__(self, message: str, champ: QWidget | None = None):
        super().__init__(message)
        self.champ = champ


def titre_section(texte: str) -> QLabel:
    return QLabel(texte, objectName="titre_section")


def aide(texte: str) -> QLabel:
    """Texte explicatif gris, sous un réglage."""
    label = QLabel(texte, wordWrap=True)
    label.setProperty("etiquette", True)
    return label


def marquer_erreur(champ: QWidget, en_erreur: bool) -> None:
    """Champ surligné en rouge (COULEUR_ROUGE_CLAIR) tant que sa valeur est refusée."""
    champ.setProperty("erreur", en_erreur)
    champ.style().unpolish(champ)
    champ.style().polish(champ)


def ouvrir_fichier(parent: QWidget, chemin: Path, cree: str = "à la première tâche terminée") -> None:
    """Ouvre un fichier ou un dossier avec le programme du système. cree : quand il apparaît."""
    if not chemin.exists():
        QMessageBox.information(parent, settings.NOM_APPLICATION,
                                f"{chemin.name} n'existe pas encore (il est créé {cree}).")
        return
    QDesktopServices.openUrl(QUrl.fromLocalFile(str(chemin)))


class PageConfig(QWidget):
    """Une page du menu de gauche."""

    titre = ""
    icone = ""
    modifiee = Signal()   # saisie de l'utilisateur : la fenêtre met à jour le « ● » du menu

    def __init__(self, contexte: Contexte, parent=None):
        super().__init__(parent)
        self.contexte = contexte
        self._chargement = False   # remplissage par le programme : ne compte pas comme une saisie

    @property
    def config(self) -> Config:
        return self.contexte.config

    def _signaler(self, *_) -> None:
        if not self._chargement:
            self.modifiee.emit()

    # ─── À redéfinir ─────────────────────────────────────────────────────────

    def charger(self) -> None:
        """Remplit les champs depuis la config (appelé à l'ouverture et après un enregistrement)."""

    def est_modifiee(self) -> bool:
        return False

    def valider(self) -> None:
        """Lève ErreurPage si une valeur est refusée."""

    def appliquer(self) -> None:
        """Écrit les changements dans la config (dans le lot de modifications de la fenêtre)."""

    def apres_enregistrement(self) -> None:
        """Ce qui n'est pas dans le fichier de config (démarrage automatique), après l'écriture."""

    def lecture_seule(self, active: bool) -> None:
        """Config illisible : rien ne peut être modifié."""
        self.setEnabled(not active)


class ListeEditable(QWidget):
    """Liste de textes modifiables sur place, avec + − ↑ ↓ (tâches communes, tâches d'un projet)."""

    modifiee = Signal()

    def __init__(self, texte_nouveau: str, parent=None):
        super().__init__(parent)
        self.texte_nouveau = texte_nouveau
        self.liste = QListWidget()
        self.liste.itemChanged.connect(lambda *_: self.modifiee.emit())
        self.liste.currentRowChanged.connect(self._etat_boutons)

        self.bouton_ajouter = QPushButton("+")
        self.bouton_retirer = QPushButton("−")
        self.bouton_monter = QPushButton("↑")
        self.bouton_descendre = QPushButton("↓")
        self.bouton_ajouter.setToolTip("Ajouter")
        self.bouton_retirer.setToolTip("Retirer")
        self.bouton_monter.setToolTip("Monter")
        self.bouton_descendre.setToolTip("Descendre")
        self.bouton_ajouter.clicked.connect(self.ajouter)
        self.bouton_retirer.clicked.connect(self.retirer)
        self.bouton_monter.clicked.connect(lambda: self.deplacer(-1))
        self.bouton_descendre.clicked.connect(lambda: self.deplacer(1))
        self.boutons = QHBoxLayout()
        for bouton in (self.bouton_ajouter, self.bouton_retirer, self.bouton_monter, self.bouton_descendre):
            bouton.setObjectName("petit")
            self.boutons.addWidget(bouton)
        self.boutons.addStretch()

        disposition = QVBoxLayout(self)
        disposition.setContentsMargins(0, 0, 0, 0)
        disposition.addWidget(self.liste, 1)
        disposition.addLayout(self.boutons)
        self._etat_boutons()

    def valeurs(self) -> list[str]:
        return [self.liste.item(rang).text() for rang in range(self.liste.count())]

    def remplir(self, valeurs: list[str]) -> None:
        self.liste.blockSignals(True)
        self.liste.clear()
        for valeur in valeurs:
            self._nouvel_element(valeur)
        self.liste.blockSignals(False)
        self._etat_boutons()

    def _nouvel_element(self, texte: str) -> QListWidgetItem:
        element = QListWidgetItem(texte)
        element.setFlags(element.flags() | Qt.ItemIsEditable)
        self.liste.addItem(element)
        return element

    def ajouter(self) -> None:
        self.liste.blockSignals(True)
        element = self._nouvel_element(self.texte_nouveau)
        self.liste.blockSignals(False)
        self.liste.setCurrentItem(element)
        self.liste.editItem(element)
        self.modifiee.emit()

    def retirer(self) -> None:
        rang = self.liste.currentRow()
        if rang < 0:
            return
        self.liste.takeItem(rang)
        self._etat_boutons()
        self.modifiee.emit()

    def deplacer(self, sens: int) -> None:
        rang = self.liste.currentRow()
        cible = rang + sens
        if rang < 0 or not 0 <= cible < self.liste.count():
            return
        self.liste.blockSignals(True)
        element = self.liste.takeItem(rang)
        self.liste.insertItem(cible, element)
        self.liste.blockSignals(False)
        self.liste.setCurrentRow(cible)
        self.modifiee.emit()

    def _etat_boutons(self, *_) -> None:
        rang = self.liste.currentRow()
        self.bouton_retirer.setEnabled(rang >= 0)
        self.bouton_monter.setEnabled(rang > 0)
        self.bouton_descendre.setEnabled(0 <= rang < self.liste.count() - 1)
