"""Constantes centralisées de l'application (règle commune §F)."""

# ─── Fichiers (créés dans data/, voir chemins.py) ────────────────────────────
NOM_FICHIER_CONFIG = "pointeuse_config.toml"
NOM_FICHIER_CSV = "pointeuse.csv"
NOM_FICHIER_EN_COURS = "pointeuse_en_cours.json"
NOM_FICHIER_EVENEMENTS = "pointeuse_journal.csv"   # journal des événements du poste (evenements.py)
NOM_FICHIER_SUIVI = "pointeuse_suivi.jsonl"        # journal de suivi des projets (suivi.py, ADR 004)
NOM_FICHIER_PHOTOS = "pointeuse_photos.jsonl"      # photos des projets : date, légende (photos.py, ADR 006)
NOM_DOSSIER_PHOTOS = "photos"                      # fichiers des photos, dans data/ (ADR 006)

# Données de travail du poste, dans le dossier du logiciel (CDC multi_postes.md).
# En développement (python -m pointeuse), le dossier du logiciel est la racine du dépôt.
NOM_DOSSIER_DONNEES = "data"

# ─── Sauvegarde et plusieurs PC (CDC multi_postes.md, ADR 005) ──────────────
# Section [donnees] du fichier de config, valeurs par défaut. Chemins absolus, ou relatifs
# au dossier du logiciel.
DONNEES_DEFAUT = {
    "dossier_de_sauvegarde": "",        # copie de data/ ; son nom = nom du poste ; vide = pas de sauvegarde
    "dossier_externe": "data_extern",   # lu par le bilan : un sous-dossier par autre PC ; vide = data_extern
}
# Fichiers recopiés dans le dossier de sauvegarde (pas pointeuse_en_cours.json, pas le verrou).
# Le dossier photos/ est recopié avant eux, seulement les fichiers nouveaux (ADR 006).
FICHIERS_COPIES = (NOM_FICHIER_CSV, NOM_FICHIER_CONFIG, NOM_FICHIER_EVENEMENTS, NOM_FICHIER_SUIVI,
                   NOM_FICHIER_PHOTOS)
COPIE_DELAI_INITIAL_MIN = 1             # premier nouvel essai après un échec de copie
COPIE_DELAI_MAX_MIN = 60                # le délai double à chaque échec, jusqu'à ce plafond
SUFFIXE_COPIE_TEMPORAIRE = ".copie_tmp"  # écriture sûre : temporaire puis renommage
POSTE_LOCAL = "local"                   # nom du poste courant dans le bilan (= SUIVI.posteLocal côté JS)

# ─── Format du CSV (contrat avec le lecteur de bilan : modifier = ADR) ───
COLONNES_CSV = ["date_in", "date_out", "client", "projet", "tache", "description", "duree_min"]
SEPARATEUR_CSV = ";"
ENCODAGE_CSV = "utf-8-sig"        # UTF-8 avec BOM : accents corrects dans Excel FR
FORMAT_DATE_CSV = "%Y-%m-%d %H:%M"

# ─── Journal des événements (aide pour rattraper les oublis, pas un contrat) ─
COLONNES_EVENEMENTS = ["horodatage", "evenement"]
FORMAT_HORODATAGE_EVENEMENT = "%Y-%m-%d %H:%M:%S"
TROU_MIN_AFFICHE_MIN = 5   # vue Journée : un moment actif non pointé plus court n'est pas montré

# ─── Journal de suivi des projets (contrat avec le lecteur de bilan : modifier = ADR 004) ─
ENCODAGE_SUIVI = "utf-8"                 # sans BOM : JSON.parse refuse un BOM en tête de ligne
VERSION_LIGNE_SUIVI = 1                  # champ « v » de chaque ligne
FORMAT_HORODATAGE_SUIVI = "%Y-%m-%d %H:%M:%S"
FORMAT_PERIODE_JOUR = "%Y-%m-%d"         # période « jour » : 2026-11-14
FORMAT_PERIODE_SEMAINE = "{annee}-W{semaine:02d}"   # période « semaine » ISO : 2026-W46
PERIODE_JOUR = "jour"
PERIODE_SEMAINE = "semaine"
PERIODES_NOTE = (PERIODE_JOUR, PERIODE_SEMAINE)
# Codes écrits dans le fichier → libellés affichés (les libellés peuvent changer, pas les codes).
STATUTS_SUIVI = {
    "a_faire": "à faire",
    "en_cours": "en cours",
    "bloque": "bloqué",
    "attente_client": "en attente client",
    "termine": "terminé",
}
STATUT_TERMINE = "termine"
# Statut calculé, jamais écrit : projet terminé sur lequel du temps a été pointé ensuite.
STATUT_TERMINE_A_CONFIRMER = "termine_a_confirmer"
LIBELLE_TERMINE_A_CONFIRMER = "terminé ?"
PRIORITE_MIN = -99                       # le plus urgent
PRIORITE_MAX = 99
PRIORITE_DEFAUT = 0
STATUT_NOUVELLE_NOTE = "en_cours"        # statut proposé pour un projet qui n'a encore aucune note
# Réglages par défaut de la section [suivi] du fichier de config.
SUIVI_DEFAUT = {
    "periode_note": PERIODE_JOUR,        # une note par jour ou par semaine
    "rappel_au_stop": True,              # au Stop : proposer la note du projet arrêté
}
# Fenêtre « Suivi »
LARGEUR_FENETRE_SUIVI_PX = 1100
HAUTEUR_FENETRE_SUIVI_PX = 640
LARGEUR_LISTE_SUIVI_PX = 460
LONGUEUR_EXTRAIT_NOTE = 80               # historique : début de la note affiché (caractères)

# ─── Photos des projets (contrat avec le lecteur de bilan : modifier = ADR 006) ─
VERSION_LIGNE_PHOTO = 1                  # champ « v » de chaque ligne de pointeuse_photos.jsonl
FORMAT_DATE_PHOTO = "%Y-%m-%d %H:%M"     # date et heure affichées de la photo (modifiable)
FORMAT_SOUS_DOSSIER_PHOTOS = "%Y-%m"     # photos/2026-12/ : un sous-dossier par mois d'ajout
FORMAT_NOM_PHOTO = "%Y%m%d-%H%M%S"       # 20261207-101530_<empreinte>.<ext>
LONGUEUR_EMPREINTE_PHOTO = 8             # premiers caractères du SHA-256 du contenu, dans le nom
# Formats acceptés : ceux qu'un navigateur affiche. Clé = extension écrite.
FORMATS_PHOTO = {"jpg": "JPEG", "png": "PNG", "gif": "GIF", "webp": "WebP"}
FORMAT_PHOTO_COLLEE = "png"              # image collée (Ctrl+V) : sans perte, texte net
TAILLE_MINIATURE_PX = 72                 # fenêtre Suivi : côté des miniatures
HAUTEUR_ZONE_PHOTOS_PX = 170             # fenêtre Suivi : hauteur de la zone Photos (défilement au-delà)
OCTETS_PAR_MO = 1024 * 1024              # Configuration > Sauvegarde : taille du dossier photos/ en Mo
DATE_PHOTO_A_ENREGISTRER = "à l'enregistrement"   # date d'une photo pas encore enregistrée

# ─── Pointage ────────────────────────────────────────────────────────────────
# Nom de client réservé aux lignes de pause : interdit pour un vrai client.
CLIENT_PAUSE = "PAUSE"

# ─── Interface ───────────────────────────────────────────────────────────────
NOM_APPLICATION = "Pointeuse"

# ─── Fenêtre « Configuration » (CDC configuration.md) ────────────────────────
LARGEUR_FENETRE_CONFIG_PX = 820
HAUTEUR_FENETRE_CONFIG_PX = 560
LARGEUR_MENU_CONFIG_PX = 200            # menu des pages, à gauche
MARQUE_PAGE_MODIFIEE = "●"              # à côté du nom d'une page modifiée et pas encore enregistrée
# Bornes des réglages numériques (page « Pause automatique ») : le minimum vient de la
# règle du fichier (> 0, ou ≥ 0 pour REGLAGES_ZERO_PERMIS), le maximum évite une faute de frappe.
MAX_REGLAGES = {
    "sauvegarde_min": 120,
    "detection_absence_min": 120,
    "absence_longue_h": 72,
    "retention_journal_jours": 3650,
}

# ─── Page « À propos » de la Configuration ──────────────────────────────────
URL_DEPOT = "https://github.com/mattpatt59/Pointeuse"
# Conditions d'utilisation en entreprise : page du dépôt, lue en ligne pour pouvoir évoluer
# sans nouvelle version (bannière « À propos », pied de page du bilan).
NOM_FICHIER_CONDITIONS = "UTILISATION_EN_ENTREPRISE.md"
URL_CONDITIONS = f"{URL_DEPOT}/blob/main/{NOM_FICHIER_CONDITIONS}"
URL_SITE_SOCIETE = "https://t-elec.fr/"
NOM_SOCIETE = "T-Elec"
PRESENTATION_SOCIETE = ("Bureau d'études électronique indépendant basé à Lille : "
                        "vos produits électroniques, de la conception à la série.")
LICENCE_APPLICATION = "MIT"
HAUTEUR_LOGO_A_PROPOS_PX = 56

# ─── Bilan (menu de l'icône) ────────────────────────────────────────────────
# Lecteur HTML/JS livré avec l'appli (src/pointeuse/lecteur/). Au clic, il est copié dans le dossier du logiciel
# avec les données en .js, puis ouvert dans le navigateur : rien n'est envoyé, fonctionne hors connexion (ADR 003).
# bilan.html à côté de data/ et data_extern/ : les photos s'y lisent par des chemins relatifs (ADR 007).
NOM_PAGE_BILAN = "bilan.html"
NOM_DOSSIER_BILAN = "bilan"            # scripts, feuille de style, logo et données de la page, à côté de bilan.html
NOM_FICHIER_DONNEES_BILAN = "pointeuse_donnees_tmp.js"
MARQUEUR_DONNEES_BILAN = "<!-- POINTEUSE:DONNEES -->"
VERSION_DONNEES_BILAN = 4   # 2 : + suivi des projets (ADR 004) ; 3 : + postes du dossier externe (ADR 005) ; 4 : + photos (ADR 006) ; = DONNEES_LOCALES_VERSION dans lecteur/pointeuse.js
NOM_FICHIER_AUTOSTART = "pointeuse.desktop"   # Linux : ~/.config/autostart/
NOM_FICHIER_VERROU = "pointeuse.lock"   # empêche de lancer deux fois l'appli sur les mêmes fichiers
# Linux : le thème Qt « gtk3 » (choisi par défaut sous GNOME) fait planter l'appli sur Ubuntu 24.04
# (GLib : clé xsettings « antialiasing » absente → arrêt brutal). Le thème « gnome » de Qt n'a pas ce souci.
THEME_QT_LINUX = "gnome"
STYLE_QT = "Fusion"                     # même rendu sous Windows et Linux, base de la feuille de style
POLICE = "Arial"                        # charte T-Elec §D : app Python → Arial / police système
TAILLE_POLICE_PT = 10
LARGEUR_PANNEAU_PX = 400
TAILLE_ICONE_PX = 64
HAUTEUR_JOURNEE_PX = 160               # liste des lignes du jour (onglet « Insérer / Journée »)
LARGEUR_CHAMP_HEURE_PX = 64             # champs « de … à … » de l'onglet « Insérer / Journée »
LARGEUR_FLECHE_LISTE_PX = 26            # zone cliquable « ⌄ » à droite des listes Client / Projet / Tâche
DOSSIER_TEMP_STYLE = "pointeuse_style"  # images de la feuille de style, dans le dossier temporaire du système
MARGE_PANNEAU_PX = 8                    # écart entre l'icône de notification et le panneau (Windows)
RELEVE_HORLOGE_S = 30                   # pause automatique : relevé de secours (un trou = le PC dormait)
RAFRAICHISSEMENT_AFFICHAGE_S = 30       # mise à jour de l'info-bulle et du chrono
VERIFICATION_MIN = 1                    # tick : sauvegarde périodique, réessai du CSV bloqué
DUREE_NOTIFICATION_MS = 8000
DUREE_INSERTION_DEFAUT_MIN = 15         # plage proposée par défaut dans « Insérer » : les 15 dernières minutes
FORMAT_DATE_QT = "dd/MM/yyyy"           # champs date / heure de l'onglet « Insérer / Journée »
FORMAT_HEURE_QT = "HH:mm"
NOMBRE_MAX_RACCOURCIS = 8               # boutons rapides [[raccourcis]] de l'onglet « Pointer »
COLONNES_RACCOURCIS = 2
DESCRIPTION_REPAS = "Repas"             # bouton « Repas » : une pause avec cette description

# Charte T-Elec §C
COULEUR_VERT = "#99CB38"
COULEUR_VERT_FONCE = "#70AD47"
COULEUR_VERT_PROFOND = "#4a7a1a"
COULEUR_VERT_CLAIR = "#f2f9e5"
COULEUR_NOIR = "#1a1a1a"
COULEUR_GRIS = "#6b7280"
COULEUR_BORDURE = "#e5e7eb"
COULEUR_ENTETE_TABLE = "#e8f0e0"         # charte §E Tables
COULEUR_BORDURE_TABLE = "#dde8d0"
COULEUR_BLANC = "#ffffff"
COULEUR_ORANGE = "#fb8c00"
COULEUR_ORANGE_CLAIR = "#fff3e0"
COULEUR_BOUTON_SECONDAIRE = "#546e7a"
COULEUR_ROUGE = "#ef4444"
COULEUR_ROUGE_CLAIR = "#fef2f2"
COULEUR_BLEU = "#1565c0"                  # charte §C info (.al-info)
COULEUR_BLEU_CLAIR = "#e3f2fd"
COULEUR_BOUTON_SUPPRIMER = "#c62828"     # charte §E .btn--del (bouton Stop)

# ─── Réglages par défaut (surchargés par [reglages] du fichier de config) ────
REGLAGES_DEFAUT = {
    "sauvegarde_min": 5,          # fréquence de sauvegarde de la ligne en cours (min)
    "detection_absence_min": 2,   # saut d'horloge considéré comme une veille (min)
    "absence_longue_h": 4,        # absence au moins aussi longue (ou changement de jour) : pas de question (h)
    "retention_journal_jours": 90,  # conservation du journal des événements (jours ; 0 = pas de journal)
    "afficher_journal": True,     # vue Journée : événements et moments non pointés visibles
}
# Réglages entiers qui acceptent 0 (les autres doivent être strictement positifs).
REGLAGES_ZERO_PERMIS = ("retention_journal_jours",)
