# Pointeuse

_Dernière mise à jour : 2026-12-07_

## Présentation

Petit utilitaire de pointage : une icône horloge dans la zone de notification
ouvre un panneau pour choisir le client et le projet, mettre en pause ou
insérer une plage horaire passée sur un autre projet. Tout est consigné en CSV.

## Stack technique

- Python 3.12+ (venv `.venv/`)
- UI + icône de notification : PySide6 (Qt 6) — voir `docs/adr/001-toolkit-ui.md`
- Stockage : fichier CSV local
- Packaging : PyInstaller, dossier portable zippé (« onedir ») par OS, pas d'installateur — voir `docs/adr/002-executable-et-ci.md`
- Intégration continue : GitHub Actions (`.github/workflows/ci.yml`) — tests Linux + Windows, construction des deux exécutables, release sur tag `v*`

## Développement

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -e ".[dev]"
.venv/bin/python -m pytest
.venv/bin/python -m pointeuse      # lance l'appli (fichiers dans data/)

# exécutable de l'OS courant → dist/Pointeuse/ + dist/Pointeuse-<version>-<os>-<machine>.zip
.venv/bin/python -m pip install -e ".[build]"
.venv/bin/python outils/construire.py
.venv/bin/python outils/essai_executable.py   # lance l'exécutable 5 s, vérifie qu'il démarre
```

## Structure des dossiers

| Dossier | Contenu |
|---------|---------|
| `src/pointeuse/` | Code de l'application |
| `tests/` | Tests unitaires (pytest) |
| `src/pointeuse/lecteur/` | Lecteur de bilan HTML/JS (menu « Bilan », hors ligne — ADR 003) |
| `outils/` | Construction de l'exécutable, essai de lancement |
| `licences/` | Licences livrées avec l'exécutable (LGPL / GPL v3, composants tiers) |
| `.github/workflows/` | GitHub Actions : tests, construction, release |
| `assets/` | Icônes (horloge), ressources UI |
| `data/` | Données de travail du poste : config, CSV, journaux (non commité) |
| `data_extern/` | Dossier externe par défaut, lu par le bilan : un sous-dossier par autre PC (non commité) |
| `bilan.html`, `bilan/` | Bilan généré au menu « Bilan », à côté de `data/` (ADR 007, non commité) |
| `docs/cdc/` | Cahiers des charges et spécifications |
| `docs/adr/` | Décisions d'architecture |
| `docs/user/` | Doc utilisateur (modules IMPLÉMENTÉ uniquement) |
| `docs/reviews/` | Relectures de code |
| `docs/images/` | Captures d'écran du `README.md` (noms fictifs) |
| `docs/veille_dependances.md` | Libs / projets de référence repris + veille amont |
| `.claude/` | `settings.json`, `checklist.md` ; règles importées en copie locale, hors dépôt |

## État d'avancement

- [x] Initialisation du projet
- [x] CDC principal (`docs/cdc/pointeuse.md`, statut IMPLÉMENTÉ)
- [x] ADR 001 — choix du toolkit UI (PySide6)
- [x] ADR 002 — exécutable « onedir » + GitHub Actions
- [x] Étape 1 — config TOML au format compact (`config.py`, 42 tests)
- [x] Étapes 2 et 3 — moteur, CSV, sauvegarde et reprise (`journal.py`, `moteur.py`)
- [x] Étape 4 — icône + onglet « Pointer » + fenêtre d'absence (15 tests hors écran)
- [x] Étape 5 — onglet « Insérer / Journée » (`onglet_journee.py`) : insertion avec découpage, journée et totaux
- [x] Étape 6 — pause automatique (`absence.py`) : relevé d'horloge de secours, D-Bus sous Linux, messages de session sous Windows
- [x] Étape 7 — exécutable portable (`outils/construire.py`), lancement à l'ouverture de session (`demarrage_auto.py`), CI GitHub Actions
- [x] Étape 8 — absence longue sans question, journal des événements (`evenements.py`), moments non pointés dans la vue Journée
- [x] Bilan : fusion de plusieurs fichiers autour d'un PC principal (`lecteur/fusion.js`, CDC `fusion.md`) ; pauses du principal tranchées (elles cèdent au travail du secondaire)
- [x] Onglet « Pointer » : Modifier, Stop, Repas, boutons rapides `[[raccourcis]]` (CDC `onglet_pointer.md`)
- [x] Onglet « À propos » : version, lien du dépôt GitHub, licences, présentation T-Elec — 220 tests au total (devenu une page de la Configuration)
- [x] Version 0.1.0 publiée (première version diffusée : tout ce qui précède, README illustré)
- [x] Validation sur poste réel Linux et Windows (2026-11-18) : CDC `pointeuse.md`, `onglet_pointer.md`, `fusion.md` passés IMPLÉMENTÉ ; doc utilisateur dans `docs/user/`
- [x] Suivi des projets : statut, priorité, notes par jour ou semaine (`suivi.py`, `fenetre_suivi.py`, `lecteur/suivi.js`, CDC `suivi_projets.md`, ADR 004)
- [x] Plusieurs PC : données dans `data/`, sauvegarde automatique, bilan sur les sauvegardes des autres PC (`copie_externe.py`, CDC `multi_postes.md`, ADR 005)
- [x] Version 1.1.0 (2026-11-20) : CDC `suivi_projets.md` et `multi_postes.md` passés IMPLÉMENTÉ ; doc utilisateur `suivi_projets.md` et `multi_postes.md`
- [x] Photos des projets : ajout (fichier, glisser-déposer, Ctrl+V), date et légende modifiables, sauvegarde incrémentale, galerie et visionneuse dans le bilan (`photos.py`, `zone_photos.py`, `lecteur/photos.js`, CDC `suivi_photos.md`, ADR 006)
- [x] Fenêtre « Configuration » : tous les réglages par page, À propos déplacé, conditions d'utilisation en entreprise (CDC `configuration.md`, page `UTILISATION_EN_ENTREPRISE.md`)
- [x] Version 1.2.0 (2026-12-07) : CDC `configuration.md` et `suivi_photos.md` passés IMPLÉMENTÉ (validés sur Linux) ; doc utilisateur `configuration.md`, `suivi_projets.md` (photos)

## Déploiement

Télécharger le zip de l'OS dans les releases GitHub (ou les artefacts d'un run Actions), le dézipper où l'on veut (`Documents/`, `C:\pointeuse\`) et lancer `Pointeuse` (`Pointeuse.exe`) dans le dossier `Pointeuse/` (livré avec `data/` et `data_extern/` vides) : le CSV et la config sont créés dans `data/` à côté (sauvegarde optionnelle et bilan multi-PC : section `[donnees]`, CDC `multi_postes.md`, ADR 005).
Menu de l'icône → Configuration… → Général → « Lancer la Pointeuse à l'ouverture de session » pour le démarrage automatique.
Linux : si Qt réclame `libxcb-cursor0`, l'installer (`sudo apt install libxcb-cursor0`).
Windows : exécutable non signé, SmartScreen peut avertir au premier lancement.

Ne jamais livrer le contenu de `data/` (le zip contient le dossier, vide).

### Publier une version

Le tag déclenche tout : tests Linux + Windows, construction des deux zip, release GitHub
avec les zip attachés. **Ne pas créer la release à la main** sur GitHub (si elle existe déjà,
la CI y ajoute seulement les zip).

Le tag s'écrit **`v` + la version complète** de `src/pointeuse/__init__.py` :
`v1.2.0`, `v1.2.0rc1` — pas `V1.2`. La casse est ignorée (`V1.2.0` vaut `v1.2.0`), mais
le numéro doit être exactement celui du code : la version doit être passée à `1.2.0`
**avant** de poser le tag `v1.2.0`. Un tag qui ne correspond pas fait échouer le job
« publier » avec la commande à taper.

1. **Pré-version de test** (« release candidate ») :
   - `__version__ = "1.2.0rc1"` dans `src/pointeuse/__init__.py` (affiché « Pointeuse V1.2 RC1 ») ;
   - `VERSION.md` : section de la version, notée « pré-version 1.2.0rc1, en test » ;
   - commit, push, puis `git tag v1.2.0rc1 && git push origin v1.2.0rc1` ;
   - la release est marquée **Pre-release** automatiquement (pas proposée comme « Latest ») ;
   - à tester sur les postes ; correction → `1.2.0rc2`, tag `v1.2.0rc2`, etc.
2. **Version finale**, une fois la pré-version validée :
   - `__version__ = "1.2.0"`, `VERSION.md` : `## [1.2.0] - AAAA-MM-JJ` ;
   - commit, push, puis `git tag v1.2.0 && git push origin v1.2.0` → release normale.
3. Suivre le run : onglet **Actions** du dépôt (ou `gh run watch`). Environ 5 min.

Tag erroné déjà poussé : `git push --delete origin <tag> && git tag -d <tag>`
(et `gh release delete <tag>` si une release a été créée).
Pré-versions : format PEP 440 (`a1`, `b1`, `rc1` collés à la version), le zip s'appelle
`Pointeuse-1.2.0rc1-<os>-<machine>.zip`.

## Règles de travail

Ce projet suit les règles définies dans `pilot/IA/` :
- `regles_tout_projet_dev.md`
- `regles_charte_graphique.md`
