# ADR — Photos des projets : `pointeuse_photos.jsonl` et dossier `photos/`

**Date :** 2026-12-07
**Statut :** ACCEPTÉ (MP 2026-12-07)

---

## Contexte

Le CDC `suivi_photos.md` permet d'ajouter des photos à un projet, sans limite de nombre :
surtout des captures d'écran, et quelques photos. Chaque photo a une date et une heure,
et une légende. Les photos s'affichent dans la fenêtre Suivi et dans le bilan (vue
« Suivi des projets »), y compris celles des autres PC.

Contraintes :
- plusieurs PC non reliés (ADR 005) : chaque poste écrit dans son `data/`, recopié à sens
  unique dans son dossier de sauvegarde ; le bilan lit les autres postes dans le dossier
  externe, avec un sous-dossier par PC ;
- une sauvegarde = un dossier = un zip (demande MP) : les photos doivent être dans le
  dossier du poste ;
- une photo est rattachée à un **projet** et à une **date**, pas à la note d'une période ;
- corriger la légende ou la date doit rester possible ;
- `pointeuse_suivi.jsonl` (ADR 004) ne doit pas changer.

---

## Options envisagées

| Option | Avantages | Inconvénients |
|--------|-----------|---------------|
| Photos citées dans les notes de `pointeuse_suivi.jsonl` | Pas de nouveau fichier | Change le format ADR 004 ; une photo serait liée à une période, pas à une date ; corriger une légende = réécrire la note |
| Images intégrées au journal (base64) | Un seul fichier | Journal énorme, illisible ; recopié en entier à chaque sauvegarde |
| Métadonnées dans l'image (EXIF, nom de fichier) | Pas de journal | Pas d'EXIF dans un PNG de capture ; légende et projet dans le nom : renommer casse les liens |
| **Images dans `photos/`, journal JSON Lines à part** | Même modèle que l'ADR 004 (ajout seul, dernière ligne gagnante) ; images intactes ; dossier du poste autonome | Un fichier de données et un dossier de plus |

---

## Décision

**Choix : images dans `photos/`, journal `pointeuse_photos.jsonl` en JSON Lines.**

### Dossier `photos/`

- Dans le dossier des données du poste (`data/`), à côté de `pointeuse.csv`.
- Un sous-dossier par **mois d'ajout** : `photos/AAAA-MM/`.
- Nom : `AAAAMMJJ-HHMMSS_<8 premiers caractères du SHA-256 du contenu>.<ext>`, date de
  l'ajout. Le nom est l'identifiant de la photo : il ne change jamais.
- **Original conservé** octet pour octet (EXIF compris). Une image collée depuis le
  presse-papiers est enregistrée en PNG.
- Formats : JPEG, PNG, GIF, WebP, reconnus **par leur contenu** (premiers octets), pas par
  l'extension. L'extension écrite est `jpg`, `png`, `gif` ou `webp`. HEIC/HEIF refusé avec
  le conseil « l'exporter en JPEG ».
- Écriture sûre : fichier temporaire puis renommage. Une image déjà présente sous le même
  nom (même seconde, même contenu) n'est pas réécrite.
- **La Pointeuse ne supprime jamais une image.**

### Fichier `pointeuse_photos.jsonl`

Mêmes règles de fichier que l'ADR 004 : UTF-8 sans BOM (BOM toléré à la lecture), une
ligne = un objet JSON terminé par `\n`, ajout seul avec `flush` + `fsync`, `\n` ajouté si
le fichier n'en a pas à la fin.

```json
{"v": 1, "horodatage": "2026-12-07 10:16:02", "fichier": "2026-12/20261207-101530_3fa2c91b.png", "client": "Alpha Industrie", "projet": "Armoire ligne 2", "date_photo": "2026-12-07 10:15", "legende": "Bornier X2 avant reprise", "retiree": false}
```

| Champ | Type | Contenu |
|-------|------|---------|
| `v` | entier | Version du format de la ligne : `1` |
| `horodatage` | texte | Écriture de la ligne, `AAAA-MM-JJ HH:MM:SS` (heure locale) |
| `fichier` | texte | Chemin relatif au dossier `photos/` **du poste**, séparateur `/` |
| `client`, `projet` | texte | Projet de la photo, comme dans `pointeuse.csv` (non vides) |
| `date_photo` | texte | Date et heure affichées, `AAAA-MM-JJ HH:MM`, modifiables |
| `legende` | texte | Une ligne (retours et tabulations remplacés par des espaces), peut être vide |
| `retiree` | booléen | `true` : photo masquée partout. Absent = `false` |

- Le poste n'est pas dans la ligne : c'est le nom du dossier du poste (ADR 005).
- Ordre d'écriture : **l'image d'abord, la ligne ensuite**. Une ligne ne cite jamais une
  image absente sur le poste qui l'a écrite.

### Règles de lecture

1. Lire les lignes valides dans l'ordre du fichier.
2. **Photo** = la dernière ligne pour (poste, `fichier`). C'est l'ordre du fichier qui
   départage, pas l'horodatage.
3. `retiree: true` → la photo n'est affichée nulle part.
4. Une photo s'affiche dans toute période qui contient sa `date_photo` (jour inclus).
5. Ligne refusée, ignorée avec l'avertissement « ligne N : raison, ignorée » : JSON
   invalide, `v` inconnu, champ manquant ou de mauvais type, client ou projet vide, date
   mal formée (format strict : `2026-12-7` est refusé), **chemin dangereux** (vide, absolu,
   `..`, `.`, `//`, `\`, `:`). Le bilan construit l'adresse de l'image à partir de ce
   chemin : il ne doit jamais sortir du dossier `photos/` du poste.
6. Clés inconnues : ignorées.
7. Image absente ou illisible : la photo reste listée, avec la mention « photo absente ».

### Transmission au bilan

- `bilan.py` ajoute le contenu brut de chaque `pointeuse_photos.jsonl` aux données
  locales (`pointeuse_donnees_tmp.js`), avec l'adresse du dossier `photos/` du poste
  (`../photos/` pour le poste local, `file:///…/photos/` pour les autres).
  **Remplacé par l'ADR 007** : adresses relatives à `bilan.html` (`data/photos/`,
  `data_extern/<PC>/photos/`), `file://` seulement pour un dossier externe hors du dossier du logiciel.
- Les images ne sont pas recopiées dans `bilan/` : la page les charge sur place.
- Changement de structure de `window.POINTEUSE_CSV` → `VERSION_DONNEES_BILAN` passe à `4`.
- Mêmes règles de lecture codées deux fois (`photos.py`, `lecteur/photos.js`), testées
  sur le même jeu `tests/donnees/photos_exemple.jsonl`. Le lecteur JSON Lines est commun
  avec le suivi (`suivi.lire_lignes`, `suiviLireLignes`).

---

## Conséquences

- Nouveau fichier et nouveau dossier par poste, recopiés dans le dossier de sauvegarde.
  Le dossier `photos/` est recopié **avant** le journal et **seulement les fichiers
  nouveaux ou de taille différente** : les images ne changent jamais, inutile de tout
  recopier à chaque sauvegarde. Ainsi, dans le dossier de sauvegarde aussi, une ligne ne
  cite pas une image pas encore copiée.
- Le dossier du poste se zippe et se dézippe tel quel dans le dossier externe d'un autre
  PC : le bilan y trouve les photos sans rien à fusionner.
- Photos de téléphone : EXIF, donc position GPS, conservés
  (`UTILISATION_EN_ENTREPRISE.md`).
- Volume : moins de 2 Go par an dans le pire cas (CDC) ; pas de purge prévue. Retirer une
  photo ne libère pas de place (le fichier reste).
- `pointeuse_suivi.jsonl`, `pointeuse.csv` et `pointeuse_config.toml` ne changent pas. Une
  ancienne Pointeuse ignore le nouveau fichier.
- Constantes (noms, formats de date et de nom, formats acceptés, version `v`) dans
  `settings.py`.
- Évolution du format : nouveau champ facultatif → `v` inchangé ; changement de sens d'un
  champ → `v` incrémenté + mise à jour de cet ADR.
