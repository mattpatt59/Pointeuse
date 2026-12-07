"""Page « Sauvegarde et plusieurs PC » de la Configuration : section [donnees] (CDC multi_postes.md)."""

from pathlib import Path

from PySide6.QtCore import Signal
from PySide6.QtWidgets import QFileDialog, QHBoxLayout, QLabel, QLineEdit, QPushButton, QVBoxLayout

from pointeuse import settings
from pointeuse.chemins import dossier_externe, dossier_sauvegarde, est_dans
from pointeuse.copie_externe import Etat
from pointeuse.pages_config.base import ErreurPage, PageConfig, aide, marquer_erreur, titre_section
from pointeuse.photos import volume_photos


def postes_trouves(dossier: Path) -> list[str]:
    """Sous-dossiers du dossier externe (un par PC), triés ; vide si le dossier n'existe pas."""
    try:
        return sorted(enfant.name for enfant in dossier.iterdir() if enfant.is_dir())
    except OSError:
        return []


def texte_photos(nombre: int, octets: int) -> str:
    """« Photos : 12 image(s), 3,4 Mo. » (pour information : seules les nouvelles sont recopiées)."""
    if nombre == 0:
        return "Photos : aucune pour l'instant."
    taille = f"{octets / settings.OCTETS_PAR_MO:.1f}".replace(".", ",")
    return f"Photos : {nombre} image(s), {taille} Mo (seules les nouvelles sont recopiées)."


class PageSauvegarde(PageConfig):
    titre = "Sauvegarde et plusieurs PC"
    icone = "⇄"

    sauvegarde_demandee = Signal()   # « Sauvegarder maintenant » : l'application lance un essai

    def __init__(self, contexte, parent=None):
        super().__init__(contexte, parent)
        self._initial = ("", "")

        self.sauvegarde = QLineEdit()
        self.sauvegarde.setPlaceholderText("vide = pas de sauvegarde automatique")
        self.sauvegarde.textChanged.connect(self._saisie)
        bouton_parcourir = QPushButton("Parcourir…")
        bouton_parcourir.clicked.connect(lambda: self._parcourir(self.sauvegarde))
        bouton_vider = QPushButton("✕")
        bouton_vider.setObjectName("petit")
        bouton_vider.setToolTip("Pas de sauvegarde automatique")
        bouton_vider.clicked.connect(self.sauvegarde.clear)
        ligne_sauvegarde = QHBoxLayout()
        ligne_sauvegarde.addWidget(self.sauvegarde, 1)
        ligne_sauvegarde.addWidget(bouton_parcourir)
        ligne_sauvegarde.addWidget(bouton_vider)
        self.nom_poste = aide("")
        self.photos = aide("")
        self.etat = QLabel(wordWrap=True)
        self.bouton_maintenant = QPushButton("Sauvegarder maintenant")
        self.bouton_maintenant.clicked.connect(self.sauvegarde_demandee)
        ligne_etat = QHBoxLayout()
        ligne_etat.addWidget(self.etat, 1)
        ligne_etat.addWidget(self.bouton_maintenant)

        self.externe = QLineEdit()
        self.externe.setPlaceholderText(settings.DONNEES_DEFAUT["dossier_externe"])
        self.externe.textChanged.connect(self._saisie)
        bouton_parcourir_externe = QPushButton("Parcourir…")
        bouton_parcourir_externe.clicked.connect(lambda: self._parcourir(self.externe))
        bouton_defaut = QPushButton("↺ défaut")
        bouton_defaut.setToolTip(f"« {settings.DONNEES_DEFAUT['dossier_externe']} », dans le dossier du logiciel")
        bouton_defaut.clicked.connect(lambda: self.externe.setText(settings.DONNEES_DEFAUT["dossier_externe"]))
        ligne_externe = QHBoxLayout()
        ligne_externe.addWidget(self.externe, 1)
        ligne_externe.addWidget(bouton_parcourir_externe)
        ligne_externe.addWidget(bouton_defaut)
        self.postes = aide("")

        disposition = QVBoxLayout(self)
        disposition.setContentsMargins(0, 0, 0, 0)
        disposition.setSpacing(8)
        disposition.addWidget(titre_section("Dossier de sauvegarde"))
        disposition.addWidget(aide("Après chaque enregistrement, data/ (CSV, config, journal, suivi, photos) y "
                                   "est recopié. Chemin absolu, ou relatif au dossier du logiciel."))
        disposition.addLayout(ligne_sauvegarde)
        disposition.addWidget(self.nom_poste)
        disposition.addWidget(self.photos)
        disposition.addLayout(ligne_etat)
        disposition.addSpacing(8)
        disposition.addWidget(titre_section("Dossier externe (lu par le bilan)"))
        disposition.addWidget(aide("Un sous-dossier par autre PC : en général le dossier qui contient les "
                                   "sauvegardes de tous les postes."))
        disposition.addLayout(ligne_externe)
        disposition.addWidget(self.postes)
        disposition.addStretch()

    def _parcourir(self, champ: QLineEdit) -> None:
        depart = champ.text().strip() or str(self.contexte.logiciel)
        choix = QFileDialog.getExistingDirectory(self, settings.NOM_APPLICATION, depart)
        if choix:
            champ.setText(choix)   # chemin absolu

    def _saisie(self, *_) -> None:
        marquer_erreur(self.sauvegarde, False)
        self._afficher_infos()
        self._signaler()

    def charger(self) -> None:
        self._chargement = True
        self._initial = (self.config.reglage_donnees("dossier_de_sauvegarde"),
                         self.config.reglage_donnees("dossier_externe"))
        self.sauvegarde.setText(self._initial[0])
        self.externe.setText(self._initial[1])
        marquer_erreur(self.sauvegarde, False)
        self._chargement = False
        self._afficher_infos()

    def valeurs(self) -> tuple[str, str]:
        return self.sauvegarde.text().strip(), self.externe.text().strip()

    def est_modifiee(self) -> bool:
        return self.valeurs() != tuple(valeur.strip() for valeur in self._initial)

    def valider(self) -> None:
        reglage_sauvegarde, reglage_externe = self.valeurs()
        destination = dossier_sauvegarde(reglage_sauvegarde, self.contexte.logiciel)
        if destination is None:
            return
        if est_dans(destination, self.contexte.donnees):
            raise ErreurPage("Le dossier de sauvegarde ne peut pas être data/ ni un dossier dans data/.",
                             self.sauvegarde)
        externe = dossier_externe(reglage_externe, self.contexte.logiciel)
        if destination.resolve() == externe.resolve():
            raise ErreurPage("Le dossier de sauvegarde doit être un sous-dossier du dossier externe "
                             "(son nom est le nom du poste), pas le dossier externe lui-même.", self.sauvegarde)

    def appliquer(self) -> None:
        sauvegarde, externe = self.valeurs()
        if sauvegarde != self._initial[0].strip():
            self.config.modifier_donnees("dossier_de_sauvegarde", sauvegarde)
        if externe != self._initial[1].strip():
            self.config.modifier_donnees("dossier_externe", externe)

    # ─── Informations (lecture seule) ────────────────────────────────────────

    def _afficher_infos(self) -> None:
        reglage_sauvegarde, reglage_externe = self.valeurs()
        destination = dossier_sauvegarde(reglage_sauvegarde, self.contexte.logiciel)
        if destination is None:
            self.nom_poste.setText("Pas de sauvegarde automatique.")
        else:
            self.nom_poste.setText(f"Nom du poste : « {destination.name} » (nom du dossier).")
        postes = postes_trouves(dossier_externe(reglage_externe, self.contexte.logiciel))
        if postes:
            self.postes.setText("Postes trouvés : " + ", ".join(postes))
        else:
            self.postes.setText("Aucun poste trouvé pour l'instant.")
        self.photos.setText(texte_photos(*volume_photos(self.contexte.donnees / settings.NOM_DOSSIER_PHOTOS)))
        self.afficher_etat()

    def afficher_etat(self) -> None:
        """État de la dernière sauvegarde (CopieExterne), pour le réglage enregistré."""
        copie = self.contexte.copie
        self.bouton_maintenant.setEnabled(copie is not None and copie.dossier_sauvegarde() is not None)
        texte = ""
        if copie is not None:
            if copie.texte_info_bulle():
                texte = "⚠ " + copie.texte_info_bulle()
            elif copie.dernier is not None and copie.dernier.etat == Etat.FAITE:
                texte = "● Dernière sauvegarde réussie."
            elif copie.dossier_sauvegarde() is not None:
                texte = "Pas encore de sauvegarde depuis le lancement."
        self.etat.setText(texte)
