"""Pages « Tâches communes » et « Boutons rapides » de la Configuration."""

from dataclasses import replace

from PySide6.QtWidgets import (QFormLayout, QGridLayout, QHBoxLayout, QLabel, QLineEdit, QListWidget, QPushButton,
                               QVBoxLayout, QWidget)

from pointeuse import settings
from pointeuse.config import Raccourci, nettoyer_taches
from pointeuse.formulaire import FormulaireTache
from pointeuse.pages_config.base import ErreurPage, ListeEditable, PageConfig, aide, marquer_erreur, titre_section
from pointeuse.panneau import bouton_raccourci


def _disposition(page) -> QVBoxLayout:
    disposition = QVBoxLayout(page)
    disposition.setContentsMargins(0, 0, 0, 0)
    disposition.setSpacing(8)
    return disposition


def _cle(texte: str) -> str:
    return texte.strip().casefold()


# ─── 3. Tâches communes ──────────────────────────────────────────────────────

class PageTachesCommunes(PageConfig):
    titre = "Tâches communes"
    icone = "☰"

    def __init__(self, contexte, parent=None):
        super().__init__(contexte, parent)
        self._initial: list[str] = []
        self.liste = ListeEditable("nouvelle tâche")
        self.liste.modifiee.connect(self._saisie)

        disposition = _disposition(self)
        disposition.addWidget(titre_section("Tâches communes"))
        disposition.addWidget(aide("Proposées dans tous les projets, en plus des tâches du projet."))
        disposition.addWidget(self.liste, 1)

    def _saisie(self) -> None:
        marquer_erreur(self.liste.liste, False)
        self._signaler()

    def charger(self) -> None:
        self._initial = self.config.taches_communes()
        self.liste.remplir(self._initial)
        marquer_erreur(self.liste.liste, False)

    def valeurs(self) -> list[str]:
        return [tache.strip() for tache in self.liste.valeurs()]

    def est_modifiee(self) -> bool:
        return self.valeurs() != self._initial

    def valider(self) -> None:
        try:
            nettoyer_taches(self.liste.valeurs())
        except ValueError as erreur:
            raise ErreurPage(f"Tâches communes : {erreur}", self.liste.liste) from erreur

    def appliquer(self) -> None:
        self.config.definir_taches_communes(self.liste.valeurs())


# ─── 4. Boutons rapides ──────────────────────────────────────────────────────

class PageBoutons(PageConfig):
    titre = "Boutons rapides"
    icone = "⚡"

    def __init__(self, contexte, parent=None):
        super().__init__(contexte, parent)
        self._initial: list[Raccourci] = []
        self.boutons: list[Raccourci] = []   # copie de travail
        self._remplissage = False

        self.liste = QListWidget()
        self.liste.currentRowChanged.connect(self._selection)
        self.bouton_ajouter = QPushButton("+")
        self.bouton_retirer = QPushButton("−")
        self.bouton_monter = QPushButton("↑")
        self.bouton_descendre = QPushButton("↓")
        self.bouton_ajouter.clicked.connect(self.ajouter)
        self.bouton_retirer.clicked.connect(self.retirer)
        self.bouton_monter.clicked.connect(lambda: self.deplacer(-1))
        self.bouton_descendre.clicked.connect(lambda: self.deplacer(1))
        self.compteur = QLabel()
        ligne_boutons = QHBoxLayout()
        for bouton in (self.bouton_ajouter, self.bouton_retirer, self.bouton_monter, self.bouton_descendre):
            bouton.setObjectName("petit")
            ligne_boutons.addWidget(bouton)
        ligne_boutons.addStretch()
        ligne_boutons.addWidget(self.compteur)
        gauche = QVBoxLayout()
        gauche.addWidget(self.liste, 1)
        gauche.addLayout(ligne_boutons)

        self.nom = QLineEdit()
        self.nom.textChanged.connect(self._saisie)
        self.formulaire = FormulaireTache(self.config)
        self.formulaire.afficher_masques = True   # un bouton peut viser un projet masqué
        for liste in (self.formulaire.client, self.formulaire.projet, self.formulaire.tache):
            liste.currentTextChanged.connect(self._saisie)
        self.formulaire.description.textChanged.connect(self._saisie)
        champ_nom = QFormLayout()
        champ_nom.setContentsMargins(0, 0, 0, 0)
        champ_nom.setHorizontalSpacing(14)
        etiquette = QLabel("Texte du bouton")
        etiquette.setProperty("etiquette", True)
        champ_nom.addRow(etiquette, self.nom)
        self.detail = QWidget()
        disposition_detail = QVBoxLayout(self.detail)
        disposition_detail.setContentsMargins(0, 0, 0, 0)
        disposition_detail.addLayout(champ_nom)
        disposition_detail.addWidget(self.formulaire)

        self.apercu = QGridLayout()
        self.apercu.setSpacing(8)
        self._boutons_apercu: list[QPushButton] = []
        droite = QVBoxLayout()
        droite.addWidget(self.detail)
        droite.addWidget(aide("Client obligatoire ; pas de tâche sans projet. Projet vide : il se choisit "
                              "au moment de pointer (bouton Modifier)."))
        droite.addSpacing(8)
        droite.addWidget(QLabel("Aperçu :"))
        droite.addLayout(self.apercu)
        droite.addStretch()

        colonnes = QHBoxLayout()
        colonnes.setSpacing(16)
        colonnes.addLayout(gauche, 1)
        colonnes.addLayout(droite, 1)

        disposition = _disposition(self)
        disposition.addWidget(titre_section(f"Boutons rapides (onglet « Pointer », "
                                            f"{settings.NOMBRE_MAX_RACCOURCIS} au plus)"))
        disposition.addLayout(colonnes, 1)

    # ─── Copie de travail ────────────────────────────────────────────────────

    def charger(self) -> None:
        self._initial = self.config.raccourcis()
        self.boutons = list(self._initial)
        self.formulaire.recharger()
        self._afficher_liste(0)

    def est_modifiee(self) -> bool:
        return self.boutons != self._initial

    def peut_ajouter(self) -> bool:
        return len(self.boutons) < settings.NOMBRE_MAX_RACCOURCIS

    def ajouter(self) -> None:
        if not self.peut_ajouter():
            return
        self.boutons.append(Raccourci(client=""))
        self._afficher_liste(len(self.boutons) - 1)
        self.formulaire.client.setFocus()
        self._signaler()

    def ajouter_ou_selectionner(self, raccourci: Raccourci) -> bool:
        """⚡ de la page Clients : sélectionne le bouton identique, sinon en crée un. Faux si 8 boutons déjà."""
        cible = (_cle(raccourci.client), _cle(raccourci.projet), _cle(raccourci.tache))
        for rang, existant in enumerate(self.boutons):
            if (_cle(existant.client), _cle(existant.projet), _cle(existant.tache)) == cible:
                self._afficher_liste(rang)
                return True
        if not self.peut_ajouter():
            return False
        self.boutons.append(raccourci)
        self._afficher_liste(len(self.boutons) - 1)
        self._signaler()
        return True

    def retirer(self) -> None:
        rang = self.liste.currentRow()
        if rang < 0:
            return
        del self.boutons[rang]
        self._afficher_liste(min(rang, len(self.boutons) - 1))
        self._signaler()

    def deplacer(self, sens: int) -> None:
        rang = self.liste.currentRow()
        cible = rang + sens
        if rang < 0 or not 0 <= cible < len(self.boutons):
            return
        self.boutons[rang], self.boutons[cible] = self.boutons[cible], self.boutons[rang]
        self._afficher_liste(cible)
        self._signaler()

    def renommer(self, client: str, nouveau_client: str, projet: str = "", nouveau_projet: str = "") -> None:
        """Renommage fait dans la page Clients et projets : les boutons suivent."""
        for rang, bouton in enumerate(self.boutons):
            if _cle(bouton.client) != _cle(client):
                continue
            if not projet:
                self.boutons[rang] = replace(bouton, client=nouveau_client)
            elif _cle(bouton.projet) == _cle(projet):
                self.boutons[rang] = replace(bouton, projet=nouveau_projet)
        self._afficher_liste(self.liste.currentRow())

    def utilise(self, client: str, projet: str = "") -> bool:
        """Un bouton vise ce client (ou ce projet) : il ne peut pas être supprimé."""
        for bouton in self.boutons:
            if _cle(bouton.client) == _cle(client) and (not projet or _cle(bouton.projet) == _cle(projet)):
                return True
        return False

    # ─── Affichage ───────────────────────────────────────────────────────────

    def _afficher_liste(self, rang: int) -> None:
        self.liste.blockSignals(True)
        self.liste.clear()
        for numero, bouton in enumerate(self.boutons, start=1):
            self.liste.addItem(f"{numero}  {bouton.libelle or '(nouveau bouton)'}")
        self.liste.blockSignals(False)
        if self.boutons:
            self.liste.setCurrentRow(max(rang, 0))
        self._selection(self.liste.currentRow())
        self._afficher_apercu()

    def _selection(self, rang: int) -> None:
        self._remplissage = True
        self.detail.setEnabled(rang >= 0)
        if rang >= 0:
            bouton = self.boutons[rang]
            self.nom.setText(bouton.nom)
            self.formulaire.remplir(bouton.client, bouton.projet, bouton.tache, bouton.description)
        else:
            self.nom.clear()
            self.formulaire.remplir("", "", "", "")
        self._remplissage = False
        self._placeholder_nom()
        for champ in (self.formulaire.client, self.formulaire.tache):
            marquer_erreur(champ, False)
        self._etat_boutons()

    def _saisie(self, *_) -> None:
        rang = self.liste.currentRow()
        if self._remplissage or rang < 0:
            return
        client, projet, tache, description = self.formulaire.valeurs()
        if tache is None:
            tache = ""
        self.boutons[rang] = Raccourci(client=client, projet=projet, tache=tache, description=description,
                                       nom=self.nom.text().strip())
        for champ in (self.formulaire.client, self.formulaire.tache):
            marquer_erreur(champ, False)
        self.liste.item(rang).setText(f"{rang + 1}  {self.boutons[rang].libelle or '(nouveau bouton)'}")
        self._placeholder_nom()
        self._afficher_apercu()
        self._signaler()

    def _placeholder_nom(self) -> None:
        rang = self.liste.currentRow()
        texte = ""
        if rang >= 0:
            texte = replace(self.boutons[rang], nom="").libelle
        self.nom.setPlaceholderText(texte)

    def _afficher_apercu(self) -> None:
        for bouton in self._boutons_apercu:
            self.apercu.removeWidget(bouton)
            bouton.deleteLater()
        self._boutons_apercu = []
        colonnes = settings.COLONNES_RACCOURCIS
        for rang, raccourci in enumerate(self.boutons):
            bouton = bouton_raccourci(raccourci)
            bouton.setFixedWidth(settings.LARGEUR_PANNEAU_PX // colonnes - 16)
            bouton.clicked.connect(lambda _=False, r=rang: self._afficher_liste(r))
            self.apercu.addWidget(bouton, rang // colonnes, rang % colonnes)
            self._boutons_apercu.append(bouton)

    def _etat_boutons(self) -> None:
        rang = self.liste.currentRow()
        self.bouton_ajouter.setEnabled(self.peut_ajouter())
        self.bouton_ajouter.setToolTip("Ajouter")
        if not self.peut_ajouter():
            self.bouton_ajouter.setToolTip(f"{settings.NOMBRE_MAX_RACCOURCIS} boutons au plus")
        self.bouton_retirer.setEnabled(rang >= 0)
        self.bouton_monter.setEnabled(rang > 0)
        self.bouton_descendre.setEnabled(0 <= rang < len(self.boutons) - 1)
        self.compteur.setText(f"{len(self.boutons)} / {settings.NOMBRE_MAX_RACCOURCIS}")

    # ─── Enregistrement ──────────────────────────────────────────────────────

    def valider(self) -> None:
        if len(self.boutons) > settings.NOMBRE_MAX_RACCOURCIS:
            raise ErreurPage(f"{settings.NOMBRE_MAX_RACCOURCIS} boutons rapides au plus.", self.liste)
        for rang, bouton in enumerate(self.boutons):
            if not bouton.client.strip():
                self._afficher_liste(rang)
                raise ErreurPage(f"Bouton {rang + 1} : le client est obligatoire.", self.formulaire.client)
            if bouton.tache.strip() and not bouton.projet.strip():
                self._afficher_liste(rang)
                raise ErreurPage(f"Bouton {rang + 1} : pas de tâche sans projet.", self.formulaire.tache)

    def appliquer(self) -> None:
        self.config.definir_raccourcis(self.boutons)
