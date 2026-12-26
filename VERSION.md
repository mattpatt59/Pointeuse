# Version

## [Non publié]

## [1.2.0] - 2026-12-26

La release « V1.2 » créée à la main le 2026-12-07 (sans exécutable) n'est pas la 1.2.0 : la
1.2.0 est sortie le 2026-12-26 après validation de la dernière pré-version (1.2.0rc1 le 2026-12-07, 1.2.0rc2 le 2026-12-14).

### Corrigé (1.2.0rc2, retours de test de la 1.2.0rc1)
- Onglet « Insérer / Journée » : le message « Le client et le projet sont obligatoires » (et les autres messages du panneau) s'ouvrait derrière le panneau, impossible à fermer ; les messages restent maintenant au premier plan (ticket #1)
- Absence : parti sans verrouiller, l'écran se verrouille seul N minutes plus tard ; la question « qu'avez-vous fait ? » partait du verrouillage. Elle part maintenant de la dernière action clavier / souris (GNOME : Mutter IdleMonitor, Windows : GetLastInputInfo) ; écran verrouillé seul puis déverrouillé aussitôt : pas de question (ticket #2)

### Ajouté (1.2.0rc2)
- Onglet « Insérer / Journée » : boutons **Pause** et **Repas** pour insérer une pause sur la plage, sans client ni projet (ticket #1)

### Modifié
- GitHub Actions : le tag de version est accepté en `V` majuscule comme en `v` minuscule (`V1.2.0` vaut `v1.2.0`) ; le numéro doit toujours être celui de `src/pointeuse/__init__.py`

### Modifié (1.2.0rc2)
- GitHub Actions : sur un tag, les artefacts du run portent le nom du tag (`pointeuse-v1.2.0rc1-Linux`, `pointeuse-v1.2.0rc1-Windows`) ; hors tag, nom inchangé (`pointeuse-Linux`)

### Corrigé (retours de test de la 1.2)
- Bilan sous Windows : photos des projets non affichées. Le bilan est maintenant écrit **à côté de l'exécutable** (`bilan.html` + dossier `bilan/`) et lit les photos par des chemins relatifs `data/photos/…` et `data_extern/<PC>/photos/…` (plus d'adresse `file://` absolue, sauf dossier externe hors du dossier de la Pointeuse). L'ancien `data/bilan/` est effacé au premier clic sur « Bilan » (ADR 007)
- Zip livré : dossiers `data/` et `data_extern/` déjà créés (vides), contrôlés par l'essai de la CI
- Release : un tag poussé crée la release avec les zip, à condition qu'il s'écrive `v` + version complète (`v1.2.0`) ; le tag `V1.2` ne déclenchait rien. Un tag qui ne correspond pas à la version du code fait maintenant échouer le job « publier » avec la commande à taper (casse ignorée : `V1.2.0` vaut `v1.2.0`) ; une release créée à la main reçoit les zip

### Ajouté
- Pré-versions de test : version `1.2.0rc1` (affichée « Pointeuse V1.2 RC1 »), tag `v1.2.0rc1` → release GitHub marquée **Pre-release**. Procédure dans `docs/readme.md`, « Publier une version »
- Configuration, écriture depuis l'appli (préparation de la fenêtre « Configuration ») : lot de modifications `Config.modifications()` (une seule écriture, résultat vérifié, rien d'écrit en cas d'erreur), réglages `[suivi]` et `[donnees]`, masquer / ré-afficher, renommer, supprimer un client ou un projet, tâches d'un projet et tâches communes, boutons rapides. Commentaires et mise en forme du fichier conservés (CDC configuration.md étape 1)
- Fenêtre « Configuration » (menu de l'icône → Configuration…, bouton ⚙ de l'en-tête du panneau) : pages Général, Clients et projets, Tâches communes, Boutons rapides (avec aperçu), Pause automatique, Suivi, Sauvegarde et plusieurs PC, Fichiers, À propos. OK / Appliquer / Annuler, page modifiée marquée ●, rien d'écrit si une valeur est refusée ; un client ou un projet déjà pointé ne se renomme ni ne se supprime (Masquer) ; ⚡ créer un bouton rapide depuis un projet ; fichier modifié à la main pendant la saisie : Recharger / Écraser / Annuler ; config illisible : lecture seule (CDC configuration.md étapes 2 à 8)
- Conditions d'utilisation : page `UTILISATION_EN_ENTREPRISE.md` (usage personnel libre, en entreprise se renseigner avant : RGPD, information des salariés, CSE, CNIL), livrée dans le zip, liée depuis la bannière de la page À propos, le pied de page du bilan et le README (CDC configuration.md étape 9)
- Photos des projets : dans la fenêtre Suivi, zone **Photos** (📷 Ajouter…, glisser-déposer, Ctrl+V d'une capture) ; date et heure modifiables, légende, ✕ pour retirer ; nombre de photos par période dans l'historique. Formats JPEG, PNG, GIF, WebP (HEIC refusé), original conservé. **Nouveau fichier de données `pointeuse_photos.jsonl` + dossier `photos/AAAA-MM/`** dans `data/`, `pointeuse.csv` et `pointeuse_suivi.jsonl` inchangés (ADR 006, CDC suivi_photos.md étapes 1-2)
- Sauvegarde : `pointeuse_photos.jsonl` et le dossier `photos/` recopiés (images nouvelles seulement, avant le journal, rien supprimé) (CDC suivi_photos.md étape 3)
- Bilan, vue « Suivi des projets » : miniatures des photos de la période sous chaque projet (date, légende, poste), visionneuse ← → Échap, « photo absente » si le fichier manque, photos imprimées ; photos des autres postes lues dans leur dossier, sans copie. Données du bilan en version 4 (CDC suivi_photos.md étape 4)
- Configuration : page Fichiers (`pointeuse_photos.jsonl`, dossier `photos/`), page Sauvegarde (nombre et taille des photos) ; `UTILISATION_EN_ENTREPRISE.md` signale que les photos gardent leurs métadonnées (GPS) (CDC suivi_photos.md étape 5)

### Modifié
- Menu de l'icône : Ouvrir, Suivi des projets…, Bilan, Configuration…, Quitter. « Ouvrir le CSV » et « Ouvrir la config » passent dans la page Fichiers, « Lancer à l'ouverture de session » dans la page Général
- Panneau : deux onglets (Pointer, Insérer / Journée) ; l'onglet « À propos » devient une page de la Configuration

## [1.1.0] - 2026-11-20

### Ajouté
- Journal de suivi des projets `pointeuse_suivi.jsonl` (statut, priorité, note par jour ou par semaine) : lecture / écriture et règles de lecture (`suivi.py`), Nouveau fichier de données, `pointeuse.csv` inchangé (CDC suivi_projets.md étapes 1-2, ADR 004)
- Fenêtre « Suivi des projets » (menu de l'icône, bouton « Suivi… » de l'onglet Pointer) : projets triés par priorité, message précédent, note de la période avec statut et priorité, historique temps + notes ; section `[suivi]` dans `pointeuse_config.toml` (`periode_note` = jour / semaine, `rappel_au_stop`) (CDC suivi_projets.md étape 3)
- Bilan : vue « Suivi des projets » : par projet (trié par priorité) le statut en cours puis l'historique jour par jour (temps + notes, note de semaine en tête de sa semaine), sur la période du bilan ou « depuis le … », onglets « Temps | Suivi des projets » en tête du bilan, priorité et statut aussi dans la Répartition de la vue Temps ; bouton « Imprimer », un projet par page. Le bilan reçoit `pointeuse_suivi.jsonl` (données du bilan en version 2) ; dans le lecteur seul, le jsonl se lit avec « Lire un CSV » (CDC suivi_projets.md étape 6)
- Onglet Pointer : les projets `terminé` dans le suivi sont cachés des listes (comme un projet masqué, la case « Afficher les projets masqués » les ré-affiche) ; un projet `terminé ?` reste visible (CDC suivi_projets.md étape 4)
- Rappel au Stop : à l'arrêt d'une tâche, la fenêtre Suivi s'ouvre sur le projet s'il n'a pas encore de note sur la période ; désactivable par `rappel_au_stop = false` dans `[suivi]` (CDC suivi_projets.md étape 5)
- Bilan, suivi de plusieurs PC : chaque `pointeuse_suivi.jsonl` chargé reçoit un nom de poste (`local` pour celui de la Pointeuse, nom du fichier s'il est parlant, sinon `PC 2`, `PC 3`…) ; les notes des deux postes sur la même période s'affichent côte à côte (avant, deux fichiers du même nom se cachaient l'un l'autre) ; une note lue deux fois n'est comptée qu'une fois (CDC suivi_projets.md étape 7)
- Plusieurs PC : section `[donnees]` de `pointeuse_config.toml` (`dossier_de_sauvegarde`, `dossier_externe`). Si `dossier_de_sauvegarde` est rempli, après chaque enregistrement `pointeuse.csv`, la config, le journal et `pointeuse_suivi.jsonl` y sont recopiés ; le nom de ce dossier est le nom du poste (écriture sûre, pas de copie si le CSV sauvegardé est plus grand que le local) ; en cas d'échec, nouvel essai après 1, 2, 4… min (1 h au plus), notification unique et info-bulle « Sauvegarde en attente depuis HH:MM ». Le bilan lit en plus les autres postes de `dossier_externe` (un sous-dossier par PC : CSV fusionnés, notes de suivi), ce PC s'appelant « local » et restant le PC principal ; données du bilan en version 3 (CDC multi_postes.md, ADR 005)
- Doc utilisateur `docs/user/` : guide général (`pointeuse.md`), onglet Pointer, fusion des CSV de plusieurs PC, suivi des projets (`suivi_projets.md`), plusieurs PC et sauvegarde (`multi_postes.md`)

### Modifié
- **Emplacement des données** : config, CSV et journaux sont lus et écrits dans `data/`, à côté de l'exécutable (avant : directement à côté). **Depuis la V0.1, déplacer à la main** `pointeuse.csv`, `pointeuse_config.toml`, `pointeuse_journal.csv`, `pointeuse_en_cours.json` (et `pointeuse_suivi.jsonl` s'il existe) dans `data/`, Pointeuse fermée, avant de lancer la nouvelle version : pas de reprise automatique. Le verrou `pointeuse.lock` reste à côté de l'exécutable (ADR 005)
- GitHub Actions : actions passées en Node.js 24 (`checkout@v7`, `setup-python@v7`, `upload-artifact@v7`, `download-artifact@v8`), Node.js 20 étant déprécié sur les runners
- Bilan, période « Tout le fichier » : inclut aussi les jours des notes de suivi (une note écrite après le dernier pointage était ignorée : priorité et statut à 0 / sans note)
- Bilan : les scripts et la feuille de style de la page sont appelés avec un jeton `?v=…` renouvelé à chaque clic sur « Bilan », pour que le navigateur ne ressorte pas d'anciennes données de son cache

## [0.1.0] - 2026-11-17

Première version diffusée (les tags `v0.1.0` et `V0.1.1` précédents n'ont été distribués à personne et sont remplacés).

### Ajouté
- Initialisation du projet (arborescence, règles, templates) — 2026-11-17
- Licence MIT — 2026-11-17
- Lecture / écriture de `pointeuse_config.toml` : création par défaut, ajout automatique des saisies, relecture à chaud (CDC étape 1)
- Moteur de pointage sans interface : démarrer / pause / reprendre, écriture de `pointeuse.csv`, file d'attente si le fichier est bloqué (CDC étape 2)
- Sauvegarde de sécurité `pointeuse_en_cours.json` et reprise après plantage (CDC étape 3)
- Interface : icône horloge dans la zone de notification, onglet « Pointer », fenêtre « retour d'absence » après plantage, alerte si le CSV est bloqué (CDC étape 4)
- Onglet « Insérer / Journée » : insertion d'une tâche à heures fixes qui découpe ce qu'elle recouvre (CSV et tâche en cours, confirmation si une ligne est remplacée) ; lignes du jour choisi et totaux travaillé / pause (CDC étape 5)
- Pause automatique en cas de veille ou de session verrouillée : la tâche est coupée à l'heure du départ, puis la fenêtre « retour d'absence » demande ce qu'on a fait. Détection par D-Bus (Linux), messages de session (Windows) et, en secours, relevé d'horloge toutes les 30 s (CDC étape 6)
- Exécutable portable Windows et Linux (dossier zippé, PyInstaller), avec les licences LGPL de Qt / PySide6 ; option « Lancer à l'ouverture de session » dans le menu de l'icône (CDC étape 7, ADR 002)
- Version affichée dans l'en-tête et le titre du panneau : « Pointeuse V0.1 » (le numéro de correctif n'apparaît que s'il n'est pas nul) ; version définie à un seul endroit, `src/pointeuse/__init__.py`
- GitHub Actions : tests Linux + Windows, construction des deux exécutables, release automatique sur tag `v*`
- Menu de l'icône « Bilan » : ouvre dans le navigateur le bilan du CSV (temps par client / projet / tâche, graphe, export), fichier déjà chargé. Le lecteur HTML/JS est livré avec l'appli (`src/pointeuse/lecteur/`, licence MIT) et copié dans `bilan/` à côté du CSV avec les données en `pointeuse_donnees_tmp.js` : rien n'est envoyé, fonctionne hors connexion (ADR 003)
- Journal des événements du poste `pointeuse_journal.csv` (démarrage / arrêt de la Pointeuse, verrouillage / déverrouillage, veille / réveil), conservé `retention_journal_jours` jours (90 par défaut, 0 = pas de journal), purgé au démarrage. Fichier à part : `pointeuse.csv` et le bilan ne changent pas (CDC étape 8)
- Onglet « Pointer » sur deux lignes : **Modifier** (corrige la tâche en cours sans la couper) / Démarrer, puis Pause / **Stop** (fin de journée, sans pause) / **Repas** (pause décrite « Repas ») ; **boutons rapides** `[[raccourcis]]` déclarés dans `pointeuse_config.toml` — un clic démarre, client seul accepté (projet en rouge, à compléter avec Modifier) (CDC onglet_pointer.md)
- Vue Journée : événements du poste en gris et moments « non pointés » (PC utilisé, rien de pointé) en orange ; un clic remplit la plage à insérer. Case « Masquer le journal », mémorisée dans la config (`afficher_journal`) (CDC étape 8)
- Onglet « À propos » : version, lien du dépôt https://github.com/mattpatt59/Pointeuse, licence MIT et mention Qt / PySide6 LGPL, présentation de T-Elec et lien vers t-elec.fr
- Fichier de config créé au premier lancement : deux boutons rapides d'exemple, « Administratif » (Perso / administratif) et « 26-01_routage » (Client A / 26-01-Projet / Routage)
- `README.md` de présentation avec captures d'écran (`docs/images/`)

### Modifié
- Dépendance `PySide6` remplacée par `PySide6-Essentials` (modules utilisés seulement : exécutable plus léger)
- `pointeuse_config.toml` : format compact `[clients."Nom"]` + un projet par ligne `"Projet" = { taches = [...] }` (remplace `[[clients]]` / `[[clients.projets]]`). La clé `actif` devient `visible` (true par défaut) ; case « Afficher les projets masqués ». Un projet masqué reste utilisable en tapant son nom, sans réapparaître. Fichier existant à convertir une fois à la main — voir `docs/exemples/pointeuse_config.toml`
- `LICENCES_TIERS.md` : le code source n'est plus « disponible sur demande » mais public, lien vers https://github.com/mattpatt59/Pointeuse
- Absence longue (changement de jour, ou au moins `absence_longue_h` = 4 h) : plus de question au retour, la tâche ou la pause en cours est clôturée à l'heure du départ et rien ne redémarre ; même règle après un plantage (CDC étape 8)
- Bilan avec plusieurs fichiers (plusieurs PC) : ils ne sont plus additionnés mais **fusionnés** autour d'un PC principal (choisi d'un clic) — un temps du secondaire qui chevauche le principal est retiré, une pause du principal laisse la place au travail du secondaire. Bandeau « temps retirés du PC secondaire » avec le détail et l'export `fusion_rapport.csv` ; bouton « Ajouter un autre PC » ; téléchargement de `pointeuse_fusion.csv` (format de `pointeuse.csv`, fichiers d'origine non modifiés) (CDC fusion.md)

### Corrigé
- Listes Client / Projet / Tâche : flèche « ⌄ » invisible (masquée par la feuille de style) → chevron vert sur fond vert clair, liste dépliée aux couleurs de la charte
- Linux : plantage au lancement sous Ubuntu 24.04 / GNOME 46 (thème Qt « gtk3 ») → thème Qt « gnome » forcé
