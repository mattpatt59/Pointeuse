"""Fichier de configuration pointeuse_config.toml (CDC « pointeuse_config.toml »).

- Lecture, avec création d'un fichier par défaut au premier lancement.
- Ajout automatique des clients / projets / tâches saisis librement.
- Relecture à chaud quand le fichier est modifié à la main.
- Modifications faites depuis la fenêtre Configuration (CDC configuration.md) : réglages,
  clients / projets (masquer, renommer, supprimer), tâches, boutons rapides. Plusieurs
  modifications se regroupent dans un lot (`with config.modifications():`) : une seule
  écriture à la fin, rien d'écrit si le résultat est invalide.

L'écriture passe par tomlkit, qui conserve les commentaires et la mise en forme
de l'utilisateur. Les noms sont comparés sans tenir compte de la casse ni des
espaces autour (« alpha » = « Alpha ») pour ne pas créer de doublons.
"""

import os
from contextlib import contextmanager, nullcontext
from dataclasses import dataclass
from pathlib import Path

import tomlkit
from tomlkit.exceptions import TOMLKitError
from tomlkit.items import Comment, InlineTable, KeyType, SingleKey, Table, Whitespace

from pointeuse import settings

CONFIG_DEFAUT = """\
# pointeuse_config.toml
#
# Ce fichier se modifie à la main, l'appli le relit automatiquement.
# - Un client, un projet ou une tâche tapé dans l'appli est ajouté ici tout seul.
# - Un client = une section [clients."Nom du client"],
#   un projet = une ligne "Nom du projet" = { taches = [...] }.
# - visible = false : masque un client ou un projet fini (visible par défaut).
#   Case « Afficher les projets masqués » pour le revoir. On peut toujours
#   pointer dessus en tapant son nom : il reste masqué.
# - La tâche est facultative au pointage.

[reglages]
sauvegarde_min = 5          # fréquence de sauvegarde de la ligne en cours
detection_absence_min = 2   # saut d'horloge considéré comme une veille
absence_longue_h = 4        # absence plus longue (ou nuit) : pas de question au retour
retention_journal_jours = 90  # journal des événements : durée de conservation (0 = pas de journal)
afficher_journal = true     # vue Journée : événements et moments non pointés

# Suivi des projets (menu « Suivi… ») : une note par projet et par période.
[suivi]
periode_note = "jour"     # "jour" ou "semaine" : une note par jour ou par semaine
rappel_au_stop = true     # au Stop, proposer la note du projet arrêté s'il n'en a pas

# Sauvegarde des données
[donnees]
dossier_de_sauvegarde = ""        # vide = fonctionnement sans sauvegarde automatique
dossier_externe = "data_extern"   # bilan : un sous-dossier par autre PC (ex. "Z:/pointeuse")

[clients."Perso"]
"administratif" = { taches = [] }

[clients."Client A"]
"26-01-Projet" = { taches = ["Routage"] }

# Tâches proposées dans tous les projets (facultatif, peut rester vide).
[taches_communes]
liste = ["réunion", "administratif"]

# Boutons rapides de l'onglet « Pointer » (facultatif) : un clic démarre la tâche.
# client obligatoire ; projet, tache, description facultatifs (pas de tâche sans projet) ;
# nom = texte du bouton (par défaut « client – projet – tâche »). 8 boutons au plus.
[[raccourcis]]
nom = "Administratif"
client = "Perso"
projet = "administratif"

[[raccourcis]]
nom = "26-01_routage"
client = "Client A"
projet = "26-01-Projet"
tache = "Routage"
"""

# Clé qui masque un client ou un projet (true par défaut). Dans un client, elle côtoie
# les projets : « visible » ne peut donc pas servir de nom de projet.
CLE_VISIBLE = "visible"
CLES_PROJET = ("taches", CLE_VISIBLE)
CLES_RACCOURCI = ("nom", "client", "projet", "tache", "description")


@dataclass(frozen=True)
class Raccourci:
    """Bouton rapide de l'onglet « Pointer » ([[raccourcis]] du fichier de config)."""
    client: str
    projet: str = ""
    tache: str = ""
    description: str = ""
    nom: str = ""

    @property
    def libelle(self) -> str:
        """Texte du bouton : le nom donné, sinon « client – projet – tâche »."""
        if self.nom:
            return self.nom
        return " – ".join(t for t in (self.client, self.projet, self.tache) if t)


class ConfigInvalide(Exception):
    """Le fichier de config ne peut pas être lu (syntaxe ou structure)."""


class NomReserve(ValueError):
    """Nom réservé : client PAUSE, projet « visible »."""


class NomInvalide(ValueError):
    """Nom vide ou déjà utilisé (renommage, liste de tâches)."""


class ElementInconnu(ValueError):
    """Client ou projet absent du fichier de config."""


def _cle(nom: str) -> str:
    """Clé de comparaison d'un nom : sans espaces autour, sans casse."""
    return nom.strip().casefold()


def _trouver(table, nom: str):
    """Nom exact (tel qu'écrit dans le fichier) de l'entrée client / projet correspondante, sinon None.

    La clé « visible » d'un client n'est pas un projet : seules les valeurs de type table comptent.
    """
    for cle, valeur in table.items():
        if isinstance(valeur, dict) and _cle(str(cle)) == _cle(nom):
            return str(cle)
    return None


def _deplacer_commentaires_finaux(source, cible) -> None:
    """Déplace les commentaires et lignes vides de fin de `source` à la fin de `cible`.

    tomlkit rattache les commentaires placés avant une section (ex. « # Tâches
    proposées… » au-dessus de [taches_communes]) à la fin de la table précédente.
    Sans ce déplacement, un bloc ajouté s'intercalerait entre le commentaire et la
    section qu'il décrit.
    """
    for element in _retirer_fin(source):
        cible.value.append(None, element)


def _retirer_fin(table) -> list:
    """Retire et retourne les commentaires / lignes vides de fin de la table."""
    corps = table.value.body
    fin = []
    while corps and corps[-1][0] is None and isinstance(corps[-1][1], (Whitespace, Comment)):
        fin.insert(0, corps.pop()[1])
    return fin


def _ajouter_en_fin(table, cle: str, valeur) -> None:
    """Ajoute cle = valeur en fin de table, avant ses commentaires de fin (ils décrivent la section suivante)."""
    fin = _retirer_fin(table)
    table.append(cle, valeur)
    for element in fin:
        table.value.append(None, element)


def verifier_nom_client(nom: str) -> str:
    """Nom de client nettoyé (espaces autour retirés) ; lève NomInvalide / NomReserve."""
    nom = nom.strip()
    if not nom:
        raise NomInvalide("Le nom du client ne peut pas être vide.")
    if _cle(nom) == _cle(settings.CLIENT_PAUSE):
        raise NomReserve(f"« {settings.CLIENT_PAUSE} » est réservé aux pauses.")
    return nom


def verifier_nom_projet(nom: str) -> str:
    """Nom de projet nettoyé ; lève NomInvalide / NomReserve."""
    nom = nom.strip()
    if not nom:
        raise NomInvalide("Le nom du projet ne peut pas être vide.")
    if _cle(nom) == CLE_VISIBLE:
        raise NomReserve(f"« {CLE_VISIBLE} » ne peut pas être un nom de projet.")
    return nom


def nettoyer_taches(taches: list[str]) -> list[str]:
    """Liste de tâches sans espaces autour ; lève NomInvalide si une tâche est vide ou en double."""
    propres = []
    for tache in taches:
        tache = tache.strip()
        if not tache:
            raise NomInvalide("Une tâche a un nom vide.")
        if any(_cle(tache) == _cle(existante) for existante in propres):
            raise NomInvalide(f"La tâche « {tache} » est en double.")
        propres.append(tache)
    return propres


def _cles_avec_remplacement(objet: dict, ancien: str, nouveau: str) -> list[str]:
    """Clés du dict de base de l'objet, `ancien` remplacé par `nouveau` à la même place."""
    cles = []
    for cle in dict.keys(objet):
        if cle == ancien:
            cles.append(nouveau)
        else:
            cles.append(cle)
    return cles


def _reordonner_dict(objet: dict, cles: list[str], nouveau: str, valeur) -> None:
    """Réécrit le dict de base de l'objet dans l'ordre `cles`, avec `valeur` pour `nouveau`."""
    valeurs = dict(dict.items(objet))
    valeurs[nouveau] = valeur
    dict.clear(objet)
    for cle in cles:
        dict.__setitem__(objet, cle, valeurs[cle])


def _renommer_cle(table, ancien: str, nouveau: str) -> None:
    """Renomme une entrée de la table sur place : même position, même commentaire de fin de ligne.

    Pour une section ([clients."A"], [clients."A"."P"]), l'en-tête affiché est recalculé,
    ainsi que celui des sous-sections.
    """
    valeur = table[ancien]
    cles_table = _cles_avec_remplacement(table, ancien, nouveau)
    cles_conteneur = _cles_avec_remplacement(table.value, ancien, nouveau)
    table.value._replace(ancien, SingleKey(nouveau, KeyType.Basic), valeur)
    # La table et son conteneur gardent aussi chacun un dict de leurs clés, que _replace
    # met mal à jour (tomlkit 0.15 : clé perdue pour une table en ligne, ordre changé
    # pour une section) : on les recalcule en gardant la place de l'entrée.
    _reordonner_dict(table, cles_table, nouveau, valeur)
    _reordonner_dict(table.value, cles_conteneur, nouveau, valeur.value)
    if isinstance(valeur, Table):
        valeur.name = nouveau
        valeur.invalidate_display_name()
        for sous_valeur in valeur.values():
            if isinstance(sous_valeur, Table):
                sous_valeur.invalidate_display_name()


def _ligne_projet(taches: list[str], visible: bool) -> InlineTable:
    """Valeur d'un projet sur une ligne : { taches = ["a", "b"] }, avec visible = false si masqué.

    Construite en texte puis relue, pour obtenir la même mise en forme qu'à la main
    (espaces dans les accolades, guillemets doubles).
    """
    parties = ["taches = [" + ", ".join(tomlkit.string(t).as_string() for t in taches) + "]"]
    if not visible:
        parties.append(f"{CLE_VISIBLE} = false")
    return tomlkit.parse("x = { " + ", ".join(parties) + " }\n")["x"]


def _verifier_structure(donnees: dict) -> None:
    """Lève ConfigInvalide avec un message lisible si la structure est incorrecte."""
    reglages = donnees.get("reglages", {})
    if not isinstance(reglages, dict):
        raise ConfigInvalide("[reglages] doit être une section.")
    for nom, defaut in settings.REGLAGES_DEFAUT.items():
        if nom not in reglages:
            continue
        valeur = reglages[nom]
        if isinstance(defaut, bool):
            if not isinstance(valeur, bool):
                raise ConfigInvalide(f"[reglages] {nom} doit valoir true ou false.")
        elif nom in settings.REGLAGES_ZERO_PERMIS:
            if isinstance(valeur, bool) or not isinstance(valeur, int) or valeur < 0:
                raise ConfigInvalide(f"[reglages] {nom} doit être un nombre entier (0 ou plus).")
        elif isinstance(valeur, bool) or not isinstance(valeur, int) or valeur <= 0:
            raise ConfigInvalide(f"[reglages] {nom} doit être un nombre entier positif.")

    _verifier_suivi(donnees.get("suivi", {}))
    _verifier_donnees(donnees.get("donnees", {}))

    clients = donnees.get("clients", {})
    if not isinstance(clients, dict):
        raise ConfigInvalide('Les clients doivent être déclarés avec [clients."Nom du client"].')
    for nom_client, client in clients.items():
        if not isinstance(client, dict):
            raise ConfigInvalide(f"Client « {nom_client} » : à déclarer avec [clients.\"{nom_client}\"].")
        if not nom_client.strip():
            raise ConfigInvalide("Un client a un nom vide.")
        if _cle(nom_client) == _cle(settings.CLIENT_PAUSE):
            raise ConfigInvalide(f"« {settings.CLIENT_PAUSE} » est réservé aux pauses : renommez ce client.")
        for nom_projet, projet in client.items():
            if nom_projet == CLE_VISIBLE:
                if not isinstance(projet, bool):
                    raise ConfigInvalide(f"Client « {nom_client} » : visible doit valoir true ou false "
                                         f"(« visible » ne peut pas être un nom de projet).")
                continue
            if not isinstance(projet, dict):
                raise ConfigInvalide(f"Client « {nom_client} », projet « {nom_projet} » : écrire "
                                     f"\"{nom_projet}\" = {{ taches = [...] }}.")
            if not nom_projet.strip():
                raise ConfigInvalide(f"Client « {nom_client} » : un projet a un nom vide.")
            inconnues = [cle for cle in projet if cle not in CLES_PROJET]
            if inconnues:
                raise ConfigInvalide(f"Projet « {nom_projet} » : clé inconnue « {inconnues[0]} » "
                                     f"(autorisées : taches, visible).")
            if not isinstance(projet.get(CLE_VISIBLE, True), bool):
                raise ConfigInvalide(f"Projet « {nom_projet} » : visible doit valoir true ou false.")
            taches = projet.get("taches", [])
            if not isinstance(taches, list) or not all(isinstance(t, str) for t in taches):
                raise ConfigInvalide(f"Projet « {nom_projet} » : taches doit être une liste de textes.")

    communes = donnees.get("taches_communes", {})
    if not isinstance(communes, dict):
        raise ConfigInvalide("[taches_communes] doit être une section.")
    liste = communes.get("liste", [])
    if not isinstance(liste, list) or not all(isinstance(t, str) for t in liste):
        raise ConfigInvalide("[taches_communes] liste doit être une liste de textes.")

    _verifier_raccourcis(donnees.get("raccourcis", []))


def _verifier_suivi(suivi) -> None:
    """Section [suivi] (CDC suivi_projets.md) : facultative, chaque clé aussi."""
    if not isinstance(suivi, dict):
        raise ConfigInvalide("[suivi] doit être une section.")
    inconnues = [cle for cle in suivi if cle not in settings.SUIVI_DEFAUT]
    if inconnues:
        raise ConfigInvalide(f"[suivi] : clé inconnue « {inconnues[0]} » "
                             f"(autorisées : {', '.join(settings.SUIVI_DEFAUT)}).")
    if "periode_note" in suivi and suivi["periode_note"] not in settings.PERIODES_NOTE:
        raise ConfigInvalide(f"[suivi] periode_note doit valoir "
                             f"{' ou '.join(repr(p) for p in settings.PERIODES_NOTE)}.")
    if "rappel_au_stop" in suivi and not isinstance(suivi["rappel_au_stop"], bool):
        raise ConfigInvalide("[suivi] rappel_au_stop doit valoir true ou false.")


def _verifier_donnees(donnees) -> None:
    """Section [donnees] (CDC multi_postes.md) : facultative, chaque clé aussi, textes
    (vides permis : pas de sauvegarde / data_extern)."""
    if not isinstance(donnees, dict):
        raise ConfigInvalide("[donnees] doit être une section.")
    inconnues = [cle for cle in donnees if cle not in settings.DONNEES_DEFAUT]
    if inconnues:
        raise ConfigInvalide(f"[donnees] : clé inconnue « {inconnues[0]} » "
                             f"(autorisées : {', '.join(settings.DONNEES_DEFAUT)}).")
    for cle in settings.DONNEES_DEFAUT:
        if cle in donnees and not isinstance(donnees[cle], str):
            raise ConfigInvalide(f'[donnees] {cle} doit être un texte entre guillemets.')


def _verifier_raccourcis(raccourcis) -> None:
    """Boutons rapides [[raccourcis]] : client obligatoire, le reste facultatif (textes)."""
    if not isinstance(raccourcis, list) or not all(isinstance(r, dict) for r in raccourcis):
        raise ConfigInvalide("Boutons rapides : écrire [[raccourcis]] (deux crochets), un bloc par bouton.")
    if len(raccourcis) > settings.NOMBRE_MAX_RACCOURCIS:
        raise ConfigInvalide(f"Boutons rapides : {settings.NOMBRE_MAX_RACCOURCIS} [[raccourcis]] au maximum "
                             f"({len(raccourcis)} déclarés).")
    for numero, raccourci in enumerate(raccourcis, start=1):
        nom = f"Bouton rapide n° {numero}"
        inconnues = [cle for cle in raccourci if cle not in CLES_RACCOURCI]
        if inconnues:
            raise ConfigInvalide(f"{nom} : clé inconnue « {inconnues[0]} » "
                                 f"(autorisées : {', '.join(CLES_RACCOURCI)}).")
        for cle, valeur in raccourci.items():
            if not isinstance(valeur, str):
                raise ConfigInvalide(f"{nom} : {cle} doit être un texte entre guillemets.")
        if not raccourci.get("client", "").strip():
            raise ConfigInvalide(f"{nom} : client obligatoire.")
        if _cle(raccourci["client"]) == _cle(settings.CLIENT_PAUSE):
            raise ConfigInvalide(f"{nom} : « {settings.CLIENT_PAUSE} » est réservé aux pauses.")
        if _cle(raccourci.get("projet", "")) == CLE_VISIBLE:
            raise ConfigInvalide(f"{nom} : « {CLE_VISIBLE} » ne peut pas être un nom de projet.")
        if raccourci.get("tache", "").strip() and not raccourci.get("projet", "").strip():
            raise ConfigInvalide(f"{nom} : une tâche demande un projet.")


class Config:
    """Accès au fichier pointeuse_config.toml."""

    def __init__(self, chemin: Path):
        self.chemin = Path(chemin)
        self._doc = None          # document tomlkit (conserve commentaires et mise en forme)
        self._donnees = {}        # copie en types Python simples, pour la lecture
        self._signature = None    # (date de modif, taille) du fichier au dernier chargement
        self._lot = None          # texte du fichier à l'ouverture d'un lot de modifications, sinon None
        self.charger()

    # ─── Chargement ──────────────────────────────────────────────────────────

    def charger(self) -> None:
        """Lit le fichier (le crée s'il n'existe pas). Lève ConfigInvalide si illisible."""
        if not self.chemin.exists():
            self.chemin.parent.mkdir(parents=True, exist_ok=True)
            self._ecrire_texte(CONFIG_DEFAUT)

        signature = self._lire_signature()
        # Signature mémorisée même en cas d'erreur : on ne re-signale pas la même
        # erreur à chaque vérification, seulement à la prochaine modification.
        self._signature = signature

        # utf-8-sig : tolère le BOM ajouté par certains éditeurs Windows.
        texte = self.chemin.read_text(encoding="utf-8-sig")
        try:
            doc = tomlkit.parse(texte)
        except TOMLKitError as erreur:
            raise ConfigInvalide(f"Erreur de syntaxe dans {self.chemin.name} : {erreur}") from erreur
        donnees = doc.unwrap()
        _verifier_structure(donnees)

        self._doc = doc
        self._donnees = donnees

    def recharger_si_modifie(self) -> bool:
        """Relit le fichier s'il a changé depuis le dernier chargement.

        Retourne True si la config a été rechargée. En cas d'erreur, lève
        ConfigInvalide et garde la dernière config valide en mémoire.
        Pendant un lot de modifications, ne relit rien (les modifications en cours seraient perdues).
        """
        if self._lot is not None:
            return False
        if not self.chemin.exists():
            # Fichier supprimé pendant que l'appli tourne : on le réécrit.
            self._sauvegarder()
            return False
        if self._lire_signature() == self._signature:
            return False
        self.charger()
        return True

    # ─── Lecture ─────────────────────────────────────────────────────────────

    def reglage(self, nom: str) -> int | bool:
        """Valeur d'un réglage de [reglages], ou sa valeur par défaut."""
        reglages = self._donnees.get("reglages", {})
        if nom in reglages:
            return reglages[nom]
        return settings.REGLAGES_DEFAUT[nom]

    def reglage_suivi(self, nom: str) -> str | bool:
        """Valeur d'un réglage de [suivi], ou sa valeur par défaut."""
        suivi = self._donnees.get("suivi", {})
        if nom in suivi:
            return suivi[nom]
        return settings.SUIVI_DEFAUT[nom]

    def reglage_donnees(self, nom: str) -> str:
        """Valeur d'un réglage de [donnees] (dossier_de_sauvegarde, dossier_externe), ou sa valeur par défaut."""
        donnees = self._donnees.get("donnees", {})
        if nom in donnees:
            return str(donnees[nom])
        return settings.DONNEES_DEFAUT[nom]

    def clients(self, inclure_masques: bool = False) -> list[str]:
        """Noms des clients, dans l'ordre du fichier."""
        noms = []
        for nom, client in self._donnees.get("clients", {}).items():
            if inclure_masques or client.get(CLE_VISIBLE, True):
                noms.append(nom)
        return noms

    def projets(self, client: str, inclure_masques: bool = False) -> list[str]:
        """Noms des projets d'un client, dans l'ordre du fichier."""
        clients = self._donnees.get("clients", {})
        nom_client = _trouver(clients, client)
        if nom_client is None:
            return []
        noms = []
        for nom, projet in clients[nom_client].items():
            if isinstance(projet, dict) and (inclure_masques or projet.get(CLE_VISIBLE, True)):
                noms.append(nom)
        return noms

    def taches_projet(self, client: str, projet: str) -> list[str]:
        """Tâches propres au projet."""
        clients = self._donnees.get("clients", {})
        nom_client = _trouver(clients, client)
        if nom_client is None:
            return []
        nom_projet = _trouver(clients[nom_client], projet)
        if nom_projet is None:
            return []
        return list(clients[nom_client][nom_projet].get("taches", []))

    def taches_communes(self) -> list[str]:
        """Tâches proposées dans tous les projets."""
        return list(self._donnees.get("taches_communes", {}).get("liste", []))

    def raccourcis(self) -> list[Raccourci]:
        """Boutons rapides, dans l'ordre du fichier."""
        liste = []
        for r in self._donnees.get("raccourcis", []):
            liste.append(Raccourci(**{cle: r.get(cle, "").strip() for cle in CLES_RACCOURCI}))
        return liste

    # ─── Écriture ────────────────────────────────────────────────────────────

    @contextmanager
    def modifications(self):
        """Lot de modifications : une seule écriture à la fin, rien d'écrit en cas d'erreur.

            with config.modifications():
                config.modifier_reglage("sauvegarde_min", 10)
                config.definir_visible("Client A", "Projet", False)

        Une modification manuelle récente est relue à l'ouverture du lot. À la fermeture, le
        résultat est vérifié comme un fichier relu (ConfigInvalide sinon) ; en cas d'erreur,
        la config en mémoire revient à son état d'avant le lot et le fichier n'est pas touché.
        Le fichier n'est réécrit que si quelque chose a changé.
        """
        if self._lot is not None:
            raise RuntimeError("Un lot de modifications est déjà ouvert.")
        self.recharger_si_modifie()
        avant = tomlkit.dumps(self._doc)
        donnees_avant = self._donnees
        self._lot = avant
        try:
            yield self
            _verifier_structure(self._doc.unwrap())
        except BaseException:
            self._doc = tomlkit.parse(avant)
            self._donnees = donnees_avant
            raise
        finally:
            self._lot = None
        if tomlkit.dumps(self._doc) != avant:
            self._sauvegarder()

    def _modification(self):
        """Lot courant s'il y en a un, sinon un lot pour cette seule modification."""
        if self._lot is not None:
            return nullcontext()
        return self.modifications()

    def modifier_reglage(self, nom: str, valeur: int | bool) -> None:
        """Écrit un réglage dans [reglages] (ex. case « Masquer le journal », fenêtre Configuration).

        Commentaires et mise en forme conservés ; la ligne est ajoutée en fin de section
        si elle n'existe pas. Lève ConfigInvalide si la valeur est refusée, ou si le fichier
        modifié à la main est illisible.
        """
        if nom not in settings.REGLAGES_DEFAUT:
            raise KeyError(nom)
        self._ecrire_cle("reglages", nom, valeur)

    def modifier_reglage_suivi(self, nom: str, valeur: str | bool) -> None:
        """Écrit un réglage dans [suivi] (periode_note, rappel_au_stop)."""
        if nom not in settings.SUIVI_DEFAUT:
            raise KeyError(nom)
        self._ecrire_cle("suivi", nom, valeur)

    def modifier_donnees(self, nom: str, valeur: str) -> None:
        """Écrit un réglage dans [donnees] (dossier_de_sauvegarde, dossier_externe) ; "" permis."""
        if nom not in settings.DONNEES_DEFAUT:
            raise KeyError(nom)
        self._ecrire_cle("donnees", nom, valeur.strip())

    def _ecrire_cle(self, section: str, nom: str, valeur) -> None:
        """cle = valeur dans [section], créée en fin de fichier si elle manque."""
        with self._modification():
            if section not in self._doc:
                self._doc.append(section, tomlkit.table())
            table = self._doc[section]
            if nom in table:
                actuelle = table.unwrap()[nom]
                # type comparé aussi : True == 1 en Python
                if type(actuelle) is type(valeur) and actuelle == valeur:
                    return
                table[nom] = valeur
            else:
                _ajouter_en_fin(table, nom, valeur)
            self._sauvegarder()

    # ─── Clients, projets, tâches (fenêtre Configuration) ───────────────────

    def _client(self, client: str):
        """(table des clients, nom exact du client) ; lève ElementInconnu."""
        clients = self._doc.get("clients")
        nom = None
        if clients is not None:
            nom = _trouver(clients, client)
        if nom is None:
            raise ElementInconnu(f"Client « {client} » introuvable dans la config.")
        return clients, nom

    def _projet(self, client: str, projet: str):
        """(table du client, nom exact du projet) ; lève ElementInconnu."""
        clients, nom_client = self._client(client)
        table_client = clients[nom_client]
        nom = _trouver(table_client, projet)
        if nom is None:
            raise ElementInconnu(f"Projet « {projet} » introuvable chez « {nom_client} ».")
        return table_client, nom

    def definir_visible(self, client: str, projet: str | None = None, visible: bool = True) -> None:
        """Masque (visible = false) ou ré-affiche un client, ou un projet si `projet` est donné.

        Ré-afficher retire la clé (visible par défaut) plutôt que d'écrire visible = true.
        """
        with self._modification():
            if projet is None:
                clients, nom_client = self._client(client)
                table_client = clients[nom_client]
                if visible:
                    if CLE_VISIBLE in table_client:
                        del table_client[CLE_VISIBLE]
                elif CLE_VISIBLE in table_client:
                    table_client[CLE_VISIBLE] = False
                else:
                    _ajouter_en_fin(table_client, CLE_VISIBLE, False)
            else:
                table_client, nom_projet = self._projet(client, projet)
                taches = [str(t) for t in table_client[nom_projet].get("taches", [])]
                self._reecrire_projet(table_client, nom_projet, taches, visible)
            self._sauvegarder()

    def definir_taches_projet(self, client: str, projet: str, taches: list[str]) -> None:
        """Remplace la liste des tâches du projet (ajout, retrait, renommage, ordre).

        Lève NomInvalide si une tâche est vide ou en double. Les tâches déjà pointées
        restent dans le CSV : la liste ne sert qu'à les proposer.
        """
        taches = nettoyer_taches(taches)
        with self._modification():
            table_client, nom_projet = self._projet(client, projet)
            visible = bool(table_client[nom_projet].get(CLE_VISIBLE, True))
            self._reecrire_projet(table_client, nom_projet, taches, visible)
            self._sauvegarder()

    def definir_taches_communes(self, taches: list[str]) -> None:
        """Remplace [taches_communes] liste ; lève NomInvalide si une tâche est vide ou en double."""
        taches = nettoyer_taches(taches)
        with self._modification():
            if "taches_communes" not in self._doc:
                self._doc.append("taches_communes", tomlkit.table())
            table = self._doc["taches_communes"]
            if "liste" in table:
                table["liste"] = taches   # le commentaire de fin de ligne est conservé
            else:
                _ajouter_en_fin(table, "liste", taches)
            self._sauvegarder()

    def renommer_client(self, ancien: str, nouveau: str) -> str:
        """Renomme un client dans la config ; retourne le nom écrit.

        Ne touche ni au CSV ni au suivi : à n'appeler que pour un client jamais pointé
        (règle de la fenêtre Configuration, CDC configuration.md Q1). Un simple
        changement de casse est permis ; un nom déjà pris lève NomInvalide.
        """
        nouveau = verifier_nom_client(nouveau)
        with self._modification():
            clients, nom = self._client(ancien)
            existant = _trouver(clients, nouveau)
            if existant is not None and existant != nom:
                raise NomInvalide(f"Le client « {existant} » existe déjà.")
            if nouveau != nom:
                _renommer_cle(clients, nom, nouveau)
                self._sauvegarder()
        return nouveau

    def renommer_projet(self, client: str, ancien: str, nouveau: str) -> str:
        """Renomme un projet dans la config ; retourne le nom écrit. Mêmes règles que renommer_client."""
        nouveau = verifier_nom_projet(nouveau)
        with self._modification():
            table_client, nom = self._projet(client, ancien)
            existant = _trouver(table_client, nouveau)
            if existant is not None and existant != nom:
                raise NomInvalide(f"Le projet « {existant} » existe déjà chez ce client.")
            if nouveau != nom:
                _renommer_cle(table_client, nom, nouveau)
                self._sauvegarder()
        return nouveau

    def supprimer_client(self, client: str) -> None:
        """Retire un client et ses projets de la config.

        Ne touche ni au CSV ni au suivi : à n'appeler que pour un client jamais pointé
        (sinon le masquer). Les commentaires de fin de sa section, qui décrivent la section
        suivante, passent à la section précédente.
        """
        with self._modification():
            clients, nom = self._client(client)
            commentaires = _retirer_fin(clients[nom])
            precedente = self._section_avant_client(nom)
            del clients[nom]
            if precedente is not None:
                fin_precedente = _retirer_fin(precedente)
                if not any(isinstance(element, Comment) for element in fin_precedente):
                    fin_precedente = []   # lignes vides seules : celles du client retiré suffisent
                for element in fin_precedente + commentaires:
                    precedente.value.append(None, element)
            self._sauvegarder()

    def supprimer_projet(self, client: str, projet: str) -> None:
        """Retire un projet de la config (même règle : jamais pointé, sinon le masquer)."""
        with self._modification():
            table_client, nom = self._projet(client, projet)
            del table_client[nom]
            self._sauvegarder()

    def _section_avant_client(self, nom_client: str):
        """Section qui précède [clients."nom"] dans le fichier : le client d'avant, sinon la
        section d'avant [clients] ; None s'il n'y en a pas."""
        precedente = None
        for nom, valeur in self._doc["clients"].items():
            if nom == nom_client:
                break
            if isinstance(valeur, Table):
                precedente = valeur
        if precedente is not None:
            return precedente
        for cle, valeur in self._doc.body:
            if cle is not None and str(cle.key) == "clients":
                break
            if isinstance(valeur, Table):
                precedente = valeur
        return precedente

    # ─── Boutons rapides (fenêtre Configuration) ────────────────────────────

    def definir_raccourcis(self, raccourcis: list[Raccourci]) -> list[Raccourci]:
        """Remplace tous les boutons rapides [[raccourcis]], dans l'ordre donné.

        Un client, un projet ou une tâche inconnu est ajouté comme une saisie (Config.ajouter) ;
        les noms sont écrits avec la casse du fichier. Les règles (client obligatoire, pas de
        tâche sans projet, 8 au plus) sont vérifiées à la fin du lot : ConfigInvalide.
        Retourne les boutons tels qu'écrits.
        """
        with self._modification():
            ecrits = []
            for raccourci in raccourcis:
                client = raccourci.client.strip()
                projet = raccourci.projet.strip()
                tache = raccourci.tache.strip()
                if client:
                    client, projet, tache_ecrite = self.ajouter(client, projet, tache or None,
                                                                projet_obligatoire=False)
                    if projet:
                        tache = tache_ecrite or ""
                ecrits.append(Raccourci(client=client, projet=projet, tache=tache,
                                        description=raccourci.description.strip(),
                                        nom=raccourci.nom.strip()))

            tableau = tomlkit.aot()
            for raccourci in ecrits:
                table = tomlkit.table()
                for cle in CLES_RACCOURCI:
                    valeur = getattr(raccourci, cle)
                    if valeur or cle == "client":
                        table.append(cle, valeur)
                tableau.append(table)
            if "raccourcis" in self._doc:
                if ecrits:
                    self._doc["raccourcis"] = tableau
                else:
                    del self._doc["raccourcis"]
            elif ecrits:
                self._doc.append("raccourcis", tableau)
            self._sauvegarder()
        return ecrits

    def ajouter(self, client: str, projet: str, tache: str | None = None,
                projet_obligatoire: bool = True) -> tuple[str, str, str | None]:
        """Enregistre client / projet / tâche s'ils n'existent pas encore.

        projet_obligatoire = False : un projet vide est accepté (bouton rapide « client seul »,
        bouton Modifier) ; seul le client est alors enregistré, sans tâche.

        - Un client ou un projet masqué (visible = false) reste masqué : on peut
          pointer dessus exceptionnellement sans le faire réapparaître (MP 2026-11-17).
        - Une tâche déjà présente dans le projet ou dans les tâches communes
          n'est pas recopiée ; une tâche nouvelle est ajoutée au projet.

        Retourne les noms tels qu'écrits dans le fichier (casse existante conservée),
        avec tache = None si aucune tâche n'est donnée.
        """
        client = client.strip()
        projet = projet.strip()
        if tache is not None:
            tache = tache.strip()
        if tache == "":
            tache = None
        if not client:
            raise ValueError("Le client est obligatoire.")
        if not projet and projet_obligatoire:
            raise ValueError("Le client et le projet sont obligatoires.")
        if _cle(client) == _cle(settings.CLIENT_PAUSE):
            raise NomReserve(f"« {settings.CLIENT_PAUSE} » est réservé aux pauses.")
        if _cle(projet) == CLE_VISIBLE:
            raise NomReserve(f"« {CLE_VISIBLE} » ne peut pas être un nom de projet.")

        # Prendre en compte une modification manuelle récente avant d'écrire,
        # pour ne pas l'écraser avec l'ancienne version en mémoire.
        self.recharger_si_modifie()

        modifie = False
        if "clients" not in self._doc:
            self._doc.append("clients", tomlkit.table(is_super_table=True))
        clients = self._doc["clients"]

        nom_client = _trouver(clients, client)
        if nom_client is None:
            table_client = tomlkit.table()
            table_client.trivia.indent = "\n"   # ligne vide avant [clients."..."]
            precedent = None
            for valeur in clients.values():
                precedent = valeur
            clients.append(SingleKey(client, KeyType.Basic), table_client)
            if precedent is not None:
                _deplacer_commentaires_finaux(precedent, table_client)
            nom_client = client
            modifie = True
        table_client = clients[nom_client]

        if not projet:
            if modifie:
                self._sauvegarder()
            return nom_client, "", None

        nom_projet = _trouver(table_client, projet)
        if nom_projet is None:
            # Nouvelle ligne après le dernier projet, avant les commentaires de fin du client.
            fin = _retirer_fin(table_client)
            table_client.append(SingleKey(projet, KeyType.Basic), _ligne_projet([], True))
            for element in fin:
                table_client.value.append(None, element)
            nom_projet = projet
            modifie = True
        valeur_projet = table_client[nom_projet]
        taches = [str(t) for t in valeur_projet.get("taches", [])]
        visible = bool(valeur_projet.get(CLE_VISIBLE, True))

        nom_tache = None
        if tache is not None:
            for existante in taches + self.taches_communes():
                if nom_tache is None and _cle(existante) == _cle(tache):
                    nom_tache = existante
            if nom_tache is None:
                nom_tache = tache
                taches.append(tache)
                modifie = True

        if taches != [str(t) for t in valeur_projet.get("taches", [])]:
            self._reecrire_projet(table_client, nom_projet, taches, visible)
            modifie = True

        if modifie:
            self._sauvegarder()
        return nom_client, nom_projet, nom_tache

    @staticmethod
    def _reecrire_projet(table_client, nom_projet: str, taches: list[str], visible: bool) -> None:
        """Remplace la ligne du projet (tâches à jour) en gardant visible et le commentaire de fin de ligne."""
        ancienne = table_client[nom_projet]
        if not isinstance(ancienne, InlineTable):
            # Projet écrit à la main en section [clients."A"."P"] : modification sur place.
            ancienne["taches"] = taches
            if visible:
                if CLE_VISIBLE in ancienne:
                    del ancienne[CLE_VISIBLE]
            else:
                ancienne[CLE_VISIBLE] = False
            return
        nouvelle = _ligne_projet(taches, visible)
        nouvelle.trivia.comment_ws = ancienne.trivia.comment_ws
        nouvelle.trivia.comment = ancienne.trivia.comment
        nouvelle.trivia.trail = ancienne.trivia.trail
        table_client[nom_projet] = nouvelle

    # ─── Interne ─────────────────────────────────────────────────────────────

    @property
    def signature(self):
        """Signature (date de modif, taille) du fichier au dernier chargement ou à la dernière écriture."""
        return self._signature

    def modifie_depuis(self, signature) -> bool:
        """Vrai si le fichier sur le disque n'a plus cette signature (modifié à côté de l'appli)."""
        return self._lire_signature() != signature

    def _lire_signature(self):
        try:
            etat = self.chemin.stat()
        except FileNotFoundError:
            return None
        return (etat.st_mtime_ns, etat.st_size)

    def _sauvegarder(self) -> None:
        """Écrit le fichier ; pendant un lot, met seulement à jour la lecture (écriture à la fin du lot)."""
        if self._lot is not None:
            self._donnees = self._doc.unwrap()
            return
        self._ecrire_texte(tomlkit.dumps(self._doc))
        self._donnees = self._doc.unwrap()
        self._signature = self._lire_signature()

    def _ecrire_texte(self, texte: str) -> None:
        """Écriture atomique : fichier temporaire puis remplacement."""
        temporaire = self.chemin.with_name(self.chemin.name + ".tmp")
        temporaire.write_text(texte, encoding="utf-8")
        os.replace(temporaire, self.chemin)
