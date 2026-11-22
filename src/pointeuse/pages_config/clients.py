"""Page « Clients et projets » de la Configuration : arbre client → projet, masquer, ajouter,
supprimer ou renommer ce qui n'a jamais été pointé, tâches du projet, ⚡ bouton rapide.

Toute la page travaille sur une copie de travail (ClientEdite / ProjetEdite) ; rien n'est écrit
avant OK ou Appliquer. Le CSV, le suivi et les sauvegardes ne sont jamais réécrits : un nom déjà
pointé ne se renomme pas et ne se supprime pas (il se masque).
"""

from dataclasses import dataclass, field

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QBrush, QColor
from PySide6.QtWidgets import (QCheckBox, QHBoxLayout, QLabel, QLineEdit, QMessageBox, QPushButton, QTreeWidget,
                               QTreeWidgetItem, QVBoxLayout, QWidget)

from pointeuse import settings
from pointeuse.config import Raccourci, nettoyer_taches, verifier_nom_client, verifier_nom_projet
from pointeuse.pages_config.base import ErreurPage, ListeEditable, PageConfig, marquer_erreur, titre_section
from pointeuse.suivi import dernier_pointage, etats_actuels, libelle_statut, statut_affiche

INFO_DEJA_POINTE = ("Déjà pointé : masquer ce {quoi} et en créer un nouveau. L'historique garde l'ancien nom.")


def _cle(texte: str) -> str:
    return texte.strip().casefold()


@dataclass
class ProjetEdite:
    nom: str
    origine: str | None            # nom dans le fichier ; None = projet ajouté dans la fenêtre
    visible: bool = True
    taches: list[str] = field(default_factory=list)
    supprime: bool = False
    nom_propage: str = ""          # dernier nom transmis à la page Boutons rapides

    def etat(self) -> tuple:
        return (self.nom.strip(), self.origine, self.visible, tuple(t.strip() for t in self.taches), self.supprime)


@dataclass
class ClientEdite:
    nom: str
    origine: str | None
    visible: bool = True
    projets: list[ProjetEdite] = field(default_factory=list)
    supprime: bool = False
    nom_propage: str = ""          # dernier nom transmis à la page Boutons rapides

    def etat(self) -> tuple:
        return (self.nom.strip(), self.origine, self.visible, self.supprime,
                tuple(projet.etat() for projet in self.projets))


class PageClients(PageConfig):
    titre = "Clients et projets"
    icone = "▣"

    bouton_rapide_demande = Signal(object)   # Raccourci : la fenêtre bascule sur « Boutons rapides »
    suivi_demande = Signal(str, str)         # client, projet : ouvrir la fenêtre Suivi

    def __init__(self, contexte, parent=None):
        super().__init__(contexte, parent)
        self.page_boutons = None                 # PageBoutons : renommages suivis, suppression refusée
        self.clients: list[ClientEdite] = []
        self._initial: tuple = ()
        self._initial_visible: dict[tuple[str, str], bool] = {}   # (client, projet ou "") d'origine
        self._initial_taches: dict[tuple[str, str], list[str]] = {}
        self._clients_pointes: set[str] = set()
        self._projets_pointes: set[tuple[str, str]] = set()
        self._etats_suivi: dict = {}
        self._lignes: list = []
        self._remplissage = False

        # ─── Arbre ───
        self.filtre = QLineEdit()
        self.filtre.setPlaceholderText("🔍 Filtrer…")
        self.filtre.setClearButtonEnabled(True)
        self.filtre.textChanged.connect(self._remplir_arbre)
        self.afficher_masques = QCheckBox("Afficher les masqués")
        self.afficher_masques.toggled.connect(self._remplir_arbre)
        ligne_filtre = QHBoxLayout()
        ligne_filtre.addWidget(self.filtre, 1)
        ligne_filtre.addWidget(self.afficher_masques)

        self.arbre = QTreeWidget()
        self.arbre.setHeaderHidden(True)
        self.arbre.currentItemChanged.connect(self._selection)
        self.bouton_client = QPushButton("+ Client")
        self.bouton_projet = QPushButton("+ Projet")
        self.bouton_supprimer = QPushButton("Supprimer")
        self.bouton_client.clicked.connect(self.ajouter_client)
        self.bouton_projet.clicked.connect(self.ajouter_projet)
        self.bouton_supprimer.clicked.connect(self.supprimer_ou_masquer)
        ligne_actions = QHBoxLayout()
        for bouton in (self.bouton_client, self.bouton_projet, self.bouton_supprimer):
            ligne_actions.addWidget(bouton)
        ligne_actions.addStretch()
        gauche = QVBoxLayout()
        gauche.addWidget(self.arbre, 1)
        gauche.addLayout(ligne_actions)

        # ─── Détail ───
        self.type_element = QLabel(objectName="titre_section")
        self.ligne_client = QLabel()
        self.ligne_client.setProperty("etiquette", True)
        self.nom = QLineEdit()
        self.nom.textEdited.connect(self._nom_saisi)
        self.nom.editingFinished.connect(self.propager_renommages)
        self.visible = QCheckBox("Visible dans les listes")
        self.visible.toggled.connect(self._visible_change)
        self.titre_taches = QLabel("Tâches du projet")
        self.titre_taches.setProperty("etiquette", True)
        self.taches = ListeEditable("nouvelle tâche")
        self.taches.modifiee.connect(self._taches_modifiees)
        self.suivi = QLabel(wordWrap=True)
        self.suivi.setProperty("etiquette", True)
        self.bouton_suivi = QPushButton("Suivi…")
        self.bouton_suivi.clicked.connect(self._ouvrir_suivi)
        ligne_suivi = QHBoxLayout()
        ligne_suivi.addWidget(self.suivi, 1)
        ligne_suivi.addWidget(self.bouton_suivi)
        self.bouton_rapide = QPushButton("⚡ Créer un bouton rapide")
        self.bouton_rapide.clicked.connect(self._creer_bouton_rapide)

        self.detail = QWidget()
        droite = QVBoxLayout(self.detail)
        droite.setContentsMargins(0, 0, 0, 0)
        droite.addWidget(self.type_element)
        droite.addWidget(self.ligne_client)
        droite.addWidget(self.nom)
        droite.addWidget(self.visible)
        droite.addWidget(self.titre_taches)
        droite.addWidget(self.taches, 1)
        droite.addLayout(ligne_suivi)
        droite.addWidget(self.bouton_rapide)

        colonnes = QHBoxLayout()
        colonnes.setSpacing(16)
        colonnes.addLayout(gauche, 1)
        colonnes.addWidget(self.detail, 1)

        disposition = QVBoxLayout(self)
        disposition.setContentsMargins(0, 0, 0, 0)
        disposition.setSpacing(8)
        disposition.addLayout(ligne_filtre)
        disposition.addLayout(colonnes, 1)

    # ─── Chargement ──────────────────────────────────────────────────────────

    def charger(self) -> None:
        config = self.config
        self.clients = []
        self._initial_visible = {}
        self._initial_taches = {}
        visibles = config.clients()
        for nom_client in config.clients(inclure_masques=True):
            client = ClientEdite(nom=nom_client, origine=nom_client, visible=nom_client in visibles,
                                 nom_propage=nom_client)
            self._initial_visible[(nom_client, "")] = client.visible
            projets_visibles = config.projets(nom_client)
            for nom_projet in config.projets(nom_client, inclure_masques=True):
                taches = config.taches_projet(nom_client, nom_projet)
                client.projets.append(ProjetEdite(nom=nom_projet, origine=nom_projet,
                                                  visible=nom_projet in projets_visibles, taches=taches,
                                                  nom_propage=nom_projet))
                self._initial_visible[(nom_client, nom_projet)] = nom_projet in projets_visibles
                self._initial_taches[(nom_client, nom_projet)] = taches
            self.clients.append(client)
        self._initial = self._etat()
        self._lire_historique()
        self._remplir_arbre()

    def _lire_historique(self) -> None:
        """Noms déjà pointés (CSV, lignes en attente, tâche en cours, notes de suivi) et statuts de suivi."""
        moteur = self.contexte.moteur
        try:
            lignes = moteur.journal.lire()
        except OSError:
            lignes = []
        lignes = lignes + list(moteur.en_attente)
        self._lignes = lignes
        noms = [(ligne.client, ligne.projet) for ligne in lignes]
        if moteur.ligne_ouverte is not None:
            noms.append((moteur.ligne_ouverte.client, moteur.ligne_ouverte.projet))
        notes = []
        if self.contexte.journal_suivi is not None:
            try:
                notes, _erreurs = self.contexte.journal_suivi.lire()
            except OSError:
                notes = []
        noms += [(note.client, note.projet) for note in notes]
        self._clients_pointes = {_cle(client) for client, _projet in noms}
        self._projets_pointes = {(_cle(client), _cle(projet)) for client, projet in noms if projet}
        self._etats_suivi = {(_cle(c), _cle(p)): etat for (c, p), etat in etats_actuels(notes).items()}

    def _etat(self) -> tuple:
        return tuple(client.etat() for client in self.clients)

    def est_modifiee(self) -> bool:
        return self._etat() != self._initial

    # ─── Déjà pointé ? ───────────────────────────────────────────────────────

    def client_pointe(self, client: ClientEdite) -> bool:
        return client.origine is not None and _cle(client.origine) in self._clients_pointes

    def projet_pointe(self, client: ClientEdite, projet: ProjetEdite) -> bool:
        if client.origine is None or projet.origine is None:
            return False
        return (_cle(client.origine), _cle(projet.origine)) in self._projets_pointes

    def _statut(self, client: ClientEdite, projet: ProjetEdite):
        """(statut affiché, note) du suivi, sous le nom d'origine du projet."""
        if client.origine is None or projet.origine is None:
            return None, None
        etat = self._etats_suivi.get((_cle(client.origine), _cle(projet.origine)))
        if etat is None:
            return None, None
        return statut_affiche(etat, dernier_pointage(self._lignes, etat.client, etat.projet)), etat

    # ─── Arbre ───────────────────────────────────────────────────────────────

    def _selectionne(self) -> tuple[ClientEdite | None, ProjetEdite | None]:
        element = self.arbre.currentItem()
        if element is None:
            return None, None
        rang_client, rang_projet = element.data(0, Qt.UserRole)
        client = self.clients[rang_client]
        if rang_projet < 0:
            return client, None
        return client, client.projets[rang_projet]

    def _texte(self, client: ClientEdite, projet: ProjetEdite | None) -> str:
        if projet is None:
            texte = client.nom.strip() or "(sans nom)"
            if not client.visible:
                texte += "   (masqué)"
            return texte
        texte = projet.nom.strip() or "(sans nom)"
        statut, _note = self._statut(client, projet)
        if statut == settings.STATUT_TERMINE:
            texte += "   (terminé)"
        if not projet.visible:
            texte += "   (masqué)"
        return texte

    def _habiller(self, element: QTreeWidgetItem, client: ClientEdite, projet: ProjetEdite | None) -> None:
        element.setText(0, self._texte(client, projet))
        visible = client.visible
        if projet is not None:
            visible = projet.visible
        if visible:
            element.setForeground(0, QBrush())
        else:
            element.setForeground(0, QBrush(QColor(settings.COULEUR_GRIS)))

    def _remplir_arbre(self, *_, selection: tuple[int, int] | None = None) -> None:
        if selection is None:
            selection = (-1, -1)
            element = self.arbre.currentItem()
            if element is not None:
                selection = element.data(0, Qt.UserRole)
        filtre = _cle(self.filtre.text())
        masques = self.afficher_masques.isChecked()
        self.arbre.blockSignals(True)
        self.arbre.clear()
        a_selectionner = None
        for rang_client, client in enumerate(self.clients):
            if client.supprime:
                continue
            client_choisi = selection == (rang_client, -1)
            client_affichable = masques or client.visible
            projets = []
            for rang_projet, projet in enumerate(client.projets):
                if projet.supprime:
                    continue
                choisi = selection == (rang_client, rang_projet)
                correspond = not filtre or filtre in _cle(projet.nom) or filtre in _cle(client.nom)
                if choisi or (client_affichable and (masques or projet.visible) and correspond):
                    projets.append((rang_projet, projet, choisi))
            client_correspond = client_affichable and (not filtre or filtre in _cle(client.nom))
            if not (client_choisi or projets or client_correspond):
                continue
            element_client = QTreeWidgetItem()
            element_client.setData(0, Qt.UserRole, (rang_client, -1))
            self._habiller(element_client, client, None)
            self.arbre.addTopLevelItem(element_client)
            if client_choisi:
                a_selectionner = element_client
            for rang_projet, projet, choisi in projets:
                element_projet = QTreeWidgetItem(element_client)
                element_projet.setData(0, Qt.UserRole, (rang_client, rang_projet))
                self._habiller(element_projet, client, projet)
                if choisi:
                    a_selectionner = element_projet
            element_client.setExpanded(True)
        self.arbre.blockSignals(False)
        if a_selectionner is None and self.arbre.topLevelItemCount() > 0:
            a_selectionner = self.arbre.topLevelItem(0)
        self.arbre.setCurrentItem(a_selectionner)
        self._selection()

    def _element_courant_a_jour(self) -> None:
        element = self.arbre.currentItem()
        client, projet = self._selectionne()
        if element is not None:
            self._habiller(element, client, projet)

    # ─── Détail ──────────────────────────────────────────────────────────────

    def _selection(self, *_) -> None:
        self.propager_renommages()
        client, projet = self._selectionne()
        self._remplissage = True
        self.detail.setEnabled(client is not None)
        marquer_erreur(self.nom, False)
        marquer_erreur(self.taches.liste, False)
        est_projet = projet is not None
        self.ligne_client.setVisible(est_projet)
        self.titre_taches.setVisible(est_projet)
        self.taches.setVisible(est_projet)
        self.suivi.setVisible(est_projet)
        self.bouton_suivi.setVisible(est_projet)
        self.bouton_projet.setEnabled(client is not None)
        if client is None:
            self.type_element.setText("")
            self.nom.clear()
            self._remplissage = False
            self._etat_boutons(None, None)
            return
        if est_projet:
            self.type_element.setText("Projet")
            self.ligne_client.setText(f"Client : {client.nom}")
            self.nom.setText(projet.nom)
            self.visible.setChecked(projet.visible)
            self.taches.remplir(projet.taches)
            statut, note = self._statut(client, projet)
            if note is None:
                self.suivi.setText("Suivi : pas encore de note.")
            else:
                self.suivi.setText(f"Suivi : {libelle_statut(statut)}, priorité {note.priorite}")
            self.bouton_suivi.setEnabled(projet.origine is not None and client.origine is not None)
            pointe = self.projet_pointe(client, projet)
            quoi = "projet"
        else:
            self.type_element.setText("Client")
            self.nom.setText(client.nom)
            self.visible.setChecked(client.visible)
            pointe = self.client_pointe(client)
            quoi = "client"
        self.nom.setEnabled(not pointe)
        self.nom.setToolTip("")
        if pointe:
            self.nom.setToolTip(INFO_DEJA_POINTE.format(quoi=quoi))
        self._remplissage = False
        self._etat_boutons(client, projet)

    def _etat_boutons(self, client: ClientEdite | None, projet: ProjetEdite | None) -> None:
        self.bouton_supprimer.setEnabled(client is not None)
        self.bouton_supprimer.setText("Supprimer")
        self.bouton_supprimer.setToolTip("")
        if client is not None:
            if projet is None:
                pointe = self.client_pointe(client)
            else:
                pointe = self.projet_pointe(client, projet)
            if pointe:
                self.bouton_supprimer.setText("Masquer")
                self.bouton_supprimer.setToolTip("Déjà pointé : l'historique doit rester rattaché à ce nom.")
                visible = client.visible
                if projet is not None:
                    visible = projet.visible
                self.bouton_supprimer.setEnabled(visible)
        self.bouton_rapide.setEnabled(client is not None)
        self.bouton_rapide.setToolTip("")
        if self.page_boutons is not None and not self.page_boutons.peut_ajouter():
            self.bouton_rapide.setToolTip(f"{settings.NOMBRE_MAX_RACCOURCIS} boutons au plus")

    def _nom_saisi(self, texte: str) -> None:
        client, projet = self._selectionne()
        if self._remplissage or client is None:
            return
        if projet is None:
            client.nom = texte
        else:
            projet.nom = texte
        marquer_erreur(self.nom, False)
        self._element_courant_a_jour()
        self._signaler()

    def _visible_change(self, visible: bool) -> None:
        client, projet = self._selectionne()
        if self._remplissage or client is None:
            return
        if projet is None:
            client.visible = visible
        else:
            projet.visible = visible
        self._element_courant_a_jour()
        self._etat_boutons(client, projet)
        self._signaler()

    def _taches_modifiees(self) -> None:
        client, projet = self._selectionne()
        if self._remplissage or projet is None:
            return
        projet.taches = self.taches.valeurs()
        marquer_erreur(self.taches.liste, False)
        self._signaler()

    def propager_renommages(self) -> None:
        """Les boutons rapides suivent un client ou un projet renommé (fin de saisie du nom)."""
        if self.page_boutons is None:
            return
        for client in self.clients:
            nom = client.nom.strip()
            if nom and nom != client.nom_propage:
                if client.nom_propage:
                    self.page_boutons.renommer(client.nom_propage, nom)
                client.nom_propage = nom
            for projet in client.projets:
                nom_projet = projet.nom.strip()
                if nom_projet and nom_projet != projet.nom_propage:
                    if projet.nom_propage:
                        self.page_boutons.renommer(client.nom_propage, client.nom_propage,
                                                   projet.nom_propage, nom_projet)
                    projet.nom_propage = nom_projet

    # ─── Actions ─────────────────────────────────────────────────────────────

    def _nom_libre(self, base: str, existants: list[str]) -> str:
        cles = {_cle(nom) for nom in existants}
        nom = base
        numero = 2
        while _cle(nom) in cles:
            nom = f"{base} {numero}"
            numero += 1
        return nom

    def ajouter_client(self) -> None:
        nom = self._nom_libre("Nouveau client", [c.nom for c in self.clients if not c.supprime])
        self.clients.append(ClientEdite(nom=nom, origine=None, nom_propage=nom))
        self._remplir_arbre(selection=(len(self.clients) - 1, -1))
        self._editer_nom()
        self._signaler()

    def ajouter_projet(self) -> None:
        client, _projet = self._selectionne()
        if client is None:
            return
        rang_client = self.clients.index(client)
        nom = self._nom_libre("Nouveau projet", [p.nom for p in client.projets if not p.supprime])
        client.projets.append(ProjetEdite(nom=nom, origine=None, nom_propage=nom))
        self._remplir_arbre(selection=(rang_client, len(client.projets) - 1))
        self._editer_nom()
        self._signaler()

    def _editer_nom(self) -> None:
        self.nom.setFocus()
        self.nom.selectAll()

    def supprimer_ou_masquer(self) -> None:
        client, projet = self._selectionne()
        if client is None:
            return
        if projet is None:
            pointe = self.client_pointe(client)
        else:
            pointe = self.projet_pointe(client, projet)
        if pointe:
            self.visible.setChecked(False)   # → _visible_change
            return
        nom_projet = ""
        if projet is not None:
            nom_projet = projet.nom
        if self.page_boutons is not None and self.page_boutons.utilise(client.nom, nom_projet):
            QMessageBox.information(self, settings.NOM_APPLICATION,
                                    "Un bouton rapide utilise ce nom : retirez d'abord le bouton "
                                    "(page « Boutons rapides »).")
            return
        if projet is None:
            client.supprime = True
        else:
            projet.supprime = True
        self._remplir_arbre(selection=(-1, -1))
        self._signaler()

    def _creer_bouton_rapide(self) -> None:
        client, projet = self._selectionne()
        if client is None:
            return
        nom_projet = ""
        tache = ""
        if projet is not None:
            nom_projet = projet.nom.strip()
            rang = self.taches.liste.currentRow()
            if rang >= 0:
                tache = self.taches.valeurs()[rang].strip()
        self.bouton_rapide_demande.emit(Raccourci(client=client.nom.strip(), projet=nom_projet, tache=tache))

    def _ouvrir_suivi(self) -> None:
        client, projet = self._selectionne()
        if client is None or projet is None or client.origine is None or projet.origine is None:
            return
        self.suivi_demande.emit(client.origine, projet.origine)

    # ─── Enregistrement ──────────────────────────────────────────────────────

    def _selectionner(self, client: ClientEdite, projet: ProjetEdite | None = None) -> None:
        rang_projet = -1
        if projet is not None:
            rang_projet = client.projets.index(projet)
        self._remplir_arbre(selection=(self.clients.index(client), rang_projet))

    def valider(self) -> None:
        self.propager_renommages()
        clients_vus: set[str] = set()
        for client in self.clients:
            if client.supprime:
                continue
            try:
                nom = verifier_nom_client(client.nom)
            except ValueError as erreur:
                self._selectionner(client)
                raise ErreurPage(str(erreur), self.nom) from erreur
            if _cle(nom) in clients_vus:
                self._selectionner(client)
                raise ErreurPage(f"Le client « {nom} » existe déjà.", self.nom)
            clients_vus.add(_cle(nom))
            projets_vus: set[str] = set()
            for projet in client.projets:
                if projet.supprime:
                    continue
                try:
                    nom_projet = verifier_nom_projet(projet.nom)
                except ValueError as erreur:
                    self._selectionner(client, projet)
                    raise ErreurPage(str(erreur), self.nom) from erreur
                if _cle(nom_projet) in projets_vus:
                    self._selectionner(client, projet)
                    raise ErreurPage(f"Le projet « {nom_projet} » existe déjà chez {nom}.", self.nom)
                projets_vus.add(_cle(nom_projet))
                try:
                    nettoyer_taches(projet.taches)
                except ValueError as erreur:
                    self._selectionner(client, projet)
                    raise ErreurPage(f"{nom_projet} : {erreur}", self.taches.liste) from erreur

    def appliquer(self) -> None:
        """Ordre : suppressions, renommages, ajouts, visibilité, tâches (Config, dans le lot)."""
        config = self.config
        for client in self.clients:
            if client.origine is None:
                continue
            if client.supprime:
                config.supprimer_client(client.origine)
                continue
            for projet in client.projets:
                if projet.supprime and projet.origine is not None:
                    config.supprimer_projet(client.origine, projet.origine)

        for client in self.clients:
            if client.supprime or client.origine is None:
                continue
            nom_client = client.origine
            if client.nom.strip() != client.origine:
                nom_client = config.renommer_client(client.origine, client.nom.strip())
            for projet in client.projets:
                if not projet.supprime and projet.origine is not None and projet.nom.strip() != projet.origine:
                    config.renommer_projet(nom_client, projet.origine, projet.nom.strip())

        for client in self.clients:
            if client.supprime:
                continue
            nom_client = client.nom.strip()
            if client.origine is None:
                config.ajouter(nom_client, "", projet_obligatoire=False)
            for projet in client.projets:
                if not projet.supprime and projet.origine is None:
                    config.ajouter(nom_client, projet.nom.strip())

        for client in self.clients:
            if client.supprime:
                continue
            nom_client = client.nom.strip()
            if client.visible != self._initial_visible.get((client.origine, ""), True):
                config.definir_visible(nom_client, None, client.visible)
            for projet in client.projets:
                if projet.supprime:
                    continue
                cle = (client.origine, projet.origine)
                if projet.visible != self._initial_visible.get(cle, True):
                    config.definir_visible(nom_client, projet.nom.strip(), projet.visible)
                taches = [tache.strip() for tache in projet.taches]
                if taches != self._initial_taches.get(cle, []):
                    config.definir_taches_projet(nom_client, projet.nom.strip(), taches)
