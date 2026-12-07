"""Pages simples de la Configuration : Général, Pause automatique, Suivi des projets, Fichiers."""

import sys
from pathlib import Path

from PySide6.QtWidgets import (QButtonGroup, QCheckBox, QGridLayout, QHBoxLayout, QLabel, QMessageBox, QPushButton,
                               QRadioButton, QSpinBox, QVBoxLayout)

from pointeuse import demarrage_auto, settings
from pointeuse.chemins import est_executable
from pointeuse.pages_config.base import PageConfig, aide, ouvrir_fichier, titre_section


def _disposition(page) -> QVBoxLayout:
    disposition = QVBoxLayout(page)
    disposition.setContentsMargins(0, 0, 0, 0)
    disposition.setSpacing(8)
    return disposition


# ─── 1. Général ──────────────────────────────────────────────────────────────

class PageGeneral(PageConfig):
    titre = "Général"
    icone = "⚙"

    def __init__(self, contexte, parent=None):
        super().__init__(contexte, parent)
        self._demarrage_initial = False
        self._journal_initial = True

        self.demarrage = QCheckBox("Lancer la Pointeuse à l'ouverture de session")
        self.demarrage.toggled.connect(self._signaler)
        self.aide_demarrage = aide("Disponible avec l'exécutable seulement (pas en développement).")
        self.afficher_journal = QCheckBox("Vue Journée : montrer les événements du poste et les moments non pointés")
        self.afficher_journal.toggled.connect(self._signaler)

        disposition = _disposition(self)
        disposition.addWidget(titre_section("Démarrage"))
        disposition.addWidget(self.demarrage)
        disposition.addWidget(self.aide_demarrage)
        disposition.addSpacing(8)
        disposition.addWidget(titre_section("Affichage"))
        disposition.addWidget(self.afficher_journal)
        disposition.addWidget(aide("Aussi modifiable par la case « Masquer le journal » de l'onglet "
                                   "« Insérer / Journée »."))
        disposition.addStretch()

    @staticmethod
    def demarrage_disponible() -> bool:
        return est_executable()

    def charger(self) -> None:
        self._chargement = True
        disponible = self.demarrage_disponible()
        self._demarrage_initial = disponible and demarrage_auto.est_active()
        self.demarrage.setChecked(self._demarrage_initial)
        self.demarrage.setEnabled(disponible)
        self.aide_demarrage.setVisible(not disponible)
        self._journal_initial = bool(self.config.reglage("afficher_journal"))
        self.afficher_journal.setChecked(self._journal_initial)
        self._chargement = False

    def est_modifiee(self) -> bool:
        return (self.demarrage.isChecked() != self._demarrage_initial
                or self.afficher_journal.isChecked() != self._journal_initial)

    def appliquer(self) -> None:
        if self.afficher_journal.isChecked() != self._journal_initial:
            self.config.modifier_reglage("afficher_journal", self.afficher_journal.isChecked())

    def apres_enregistrement(self) -> None:
        if self.demarrage.isChecked() == self._demarrage_initial:
            return
        try:
            if self.demarrage.isChecked():
                demarrage_auto.activer(Path(sys.executable))
            else:
                demarrage_auto.desactiver()
        except OSError as erreur:
            QMessageBox.warning(self, settings.NOM_APPLICATION, f"Réglage du démarrage impossible : {erreur}")


# ─── 5. Pause automatique ────────────────────────────────────────────────────

class PagePause(PageConfig):
    titre = "Pause automatique"
    icone = "⏸"

    # (réglage, texte avant, unité, aide)
    LIGNES = (
        ("sauvegarde_min", "Sauvegarde de la ligne en cours toutes les", "min", ""),
        ("detection_absence_min", "Un saut d'horloge de plus de", "min", "= une veille (PC endormi)"),
        ("absence_longue_h", "Absence d'au moins", "h",
         "(ou changement de jour) : pas de question au retour, la tâche est arrêtée à l'heure du départ"),
        ("retention_journal_jours", "Garder le journal des événements", "jours", "0 = pas de journal"),
    )

    def __init__(self, contexte, parent=None):
        super().__init__(contexte, parent)
        self._initial: dict[str, int] = {}
        self.champs: dict[str, QSpinBox] = {}
        grille = QGridLayout()
        grille.setHorizontalSpacing(10)
        for rang, (nom, texte, unite, explication) in enumerate(self.LIGNES):
            minimum = 1
            if nom in settings.REGLAGES_ZERO_PERMIS:
                minimum = 0
            champ = QSpinBox(minimum=minimum, maximum=settings.MAX_REGLAGES[nom])
            champ.valueChanged.connect(self._signaler)
            self.champs[nom] = champ
            grille.addWidget(QLabel(texte), rang * 2, 0)
            grille.addWidget(champ, rang * 2, 1)
            grille.addWidget(QLabel(unite), rang * 2, 2)
            if explication:
                grille.addWidget(aide(explication), rang * 2 + 1, 0, 1, 3)
        grille.setColumnStretch(3, 1)

        disposition = _disposition(self)
        disposition.addWidget(titre_section("Pause automatique et journal"))
        disposition.addLayout(grille)
        disposition.addStretch()

    def charger(self) -> None:
        self._chargement = True
        for nom, champ in self.champs.items():
            valeur = self.config.reglage(nom)
            self._initial[nom] = valeur
            champ.setValue(valeur)
        self._chargement = False

    def valeurs(self) -> dict[str, int]:
        return {nom: champ.value() for nom, champ in self.champs.items()}

    def est_modifiee(self) -> bool:
        return self.valeurs() != self._initial

    def appliquer(self) -> None:
        for nom, valeur in self.valeurs().items():
            if valeur != self._initial[nom]:
                self.config.modifier_reglage(nom, valeur)


# ─── 6. Suivi des projets ────────────────────────────────────────────────────

class PageSuivi(PageConfig):
    titre = "Suivi"
    icone = "✎"

    def __init__(self, contexte, parent=None):
        super().__init__(contexte, parent)
        self._initial = (settings.PERIODE_JOUR, True)
        self.jour = QRadioButton("jour")
        self.semaine = QRadioButton("semaine")
        self.groupe = QButtonGroup(self)
        self.groupe.addButton(self.jour)
        self.groupe.addButton(self.semaine)
        self.jour.toggled.connect(self._signaler)
        self.rappel = QCheckBox("Au Stop, proposer la note du projet arrêté s'il n'en a pas encore sur la période")
        self.rappel.toggled.connect(self._signaler)

        ligne = QHBoxLayout()
        ligne.addWidget(QLabel("Une note par"))
        ligne.addWidget(self.jour)
        ligne.addWidget(self.semaine)
        ligne.addStretch()

        disposition = _disposition(self)
        disposition.addWidget(titre_section("Suivi des projets"))
        disposition.addLayout(ligne)
        disposition.addWidget(self.rappel)
        disposition.addStretch()

    def charger(self) -> None:
        self._chargement = True
        self._initial = (self.config.reglage_suivi("periode_note"), bool(self.config.reglage_suivi("rappel_au_stop")))
        self.semaine.setChecked(self._initial[0] == settings.PERIODE_SEMAINE)
        self.jour.setChecked(self._initial[0] != settings.PERIODE_SEMAINE)
        self.rappel.setChecked(self._initial[1])
        self._chargement = False

    def valeurs(self) -> tuple[str, bool]:
        periode = settings.PERIODE_JOUR
        if self.semaine.isChecked():
            periode = settings.PERIODE_SEMAINE
        return periode, self.rappel.isChecked()

    def est_modifiee(self) -> bool:
        return self.valeurs() != self._initial

    def appliquer(self) -> None:
        periode, rappel = self.valeurs()
        if periode != self._initial[0]:
            self.config.modifier_reglage_suivi("periode_note", periode)
        if rappel != self._initial[1]:
            self.config.modifier_reglage_suivi("rappel_au_stop", rappel)


# ─── 8. Fichiers ─────────────────────────────────────────────────────────────

class PageFichiers(PageConfig):
    titre = "Fichiers"
    icone = "🗎"

    PREMIERE_TACHE = "à la première tâche terminée"
    PREMIERE_PHOTO = "au premier ajout de photo"
    FICHIERS = (   # (libellé, nom dans data/, quand il est créé : message s'il manque)
        ("Pointages", settings.NOM_FICHIER_CSV, PREMIERE_TACHE),
        ("Configuration", settings.NOM_FICHIER_CONFIG, PREMIERE_TACHE),
        ("Journal du poste", settings.NOM_FICHIER_EVENEMENTS, PREMIERE_TACHE),
        ("Suivi des projets", settings.NOM_FICHIER_SUIVI, PREMIERE_TACHE),
        ("Photos des projets", settings.NOM_FICHIER_PHOTOS, PREMIERE_PHOTO),
        ("Dossier des photos", settings.NOM_DOSSIER_PHOTOS, PREMIERE_PHOTO),
    )

    def __init__(self, contexte, parent=None):
        super().__init__(contexte, parent)
        grille = QGridLayout()
        grille.setHorizontalSpacing(12)
        self.chemin_donnees = QLabel(wordWrap=True)
        self.boutons: dict[str, QPushButton] = {}
        bouton = QPushButton("Ouvrir le dossier")
        bouton.clicked.connect(lambda: ouvrir_fichier(self, self.contexte.donnees))
        self.boutons["dossier"] = bouton
        grille.addWidget(QLabel("Dossier des données"), 0, 0)
        grille.addWidget(self.chemin_donnees, 0, 1)
        grille.addWidget(bouton, 0, 2)
        for rang, (libelle, nom, cree) in enumerate(self.FICHIERS, start=1):
            bouton = QPushButton("Ouvrir")
            bouton.clicked.connect(lambda _=False, n=nom, c=cree: ouvrir_fichier(self, self.contexte.donnees / n, c))
            self.boutons[nom] = bouton
            affiche = nom
            if nom == settings.NOM_DOSSIER_PHOTOS:
                affiche = nom + "/"
            grille.addWidget(QLabel(libelle), rang, 0)
            grille.addWidget(QLabel(f"<code>{affiche}</code>"), rang, 1)
            grille.addWidget(bouton, rang, 2)
        grille.setColumnStretch(1, 1)

        info = QLabel("ⓘ Le fichier de config peut toujours se modifier à la main : la Pointeuse le relit "
                      "automatiquement.", objectName="info", wordWrap=True)

        disposition = _disposition(self)
        disposition.addWidget(titre_section("Fichiers"))
        disposition.addLayout(grille)
        disposition.addSpacing(8)
        disposition.addWidget(info)
        disposition.addStretch()

    def charger(self) -> None:
        self.chemin_donnees.setText(str(self.contexte.donnees))

    def lecture_seule(self, active: bool) -> None:
        """Config illisible : les fichiers restent accessibles (pour la corriger)."""
