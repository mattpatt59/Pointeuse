# CDC — Photos dans le suivi des projets

**Date demande :** 2026-12-07
**Date création :** 2026-12-07
**Statut :** IMPLÉMENTÉ

---

## Contexte

Le suivi des projets (CDC `suivi_projets.md`, ADR 004) enregistre, par projet et par
période, un statut, une priorité et une note texte. MP veut pouvoir **ajouter des photos
à un projet, sans limite de nombre** : surtout des captures d'écran, et quelques photos
(câblage d'une armoire, défaut constaté, tableau blanc…). Chaque photo a une **date et
heure** et une **légende**. Volume attendu : **5 photos par semaine au plus**.

Contraintes existantes à respecter :
- **plusieurs PC non reliés** (CDC `multi_postes.md`, ADR 005) : chaque poste travaille
  dans son `data/`, recopié à sens unique dans son dossier de sauvegarde. Le bilan lit les
  autres postes dans le dossier externe, avec **un sous-dossier par PC** ;
- les journaux sont en **ajout seul** : corriger, c'est écrire une nouvelle version de la
  ligne ;
- le pointage ne dépend jamais du réseau ;
- pas de base de données.

---

## Rangement : un dossier par PC, qui contient tout

C'est la structure de l'ADR 005, à laquelle s'ajoutent le dossier `photos/` et son
journal. **Une sauvegarde = un dossier = un zip.**

```
save/                                   ← dossier externe
  pc_MP1/                               ← dossier de sauvegarde du PC « pc_MP1 »
    pointeuse.csv
    pointeuse_config.toml
    pointeuse_journal.csv
    pointeuse_suivi.jsonl
    pointeuse_photos.jsonl              ← nouveau : une ligne par photo (date, légende…)
    photos/                             ← nouveau
      2026-12/
        20261207-101530_3fa2c91b.png
        20261205-163002_c1e9d4f0.jpg
  pc_MP2/
    …                                   ← même contenu, pour l'autre PC
```

Dans `data/` du PC, on trouve le même contenu (plus `bilan/`, régénéré, qui n'est pas
sauvegardé).

**Fusion de X PC** : il n'y a rien à fusionner sur le disque.
- Chaque PC n'écrit que dans son propre dossier : deux PC ne peuvent jamais écrire le
  même fichier.
- Le bilan sait déjà de quel PC vient chaque ligne. Une photo de `pc_MP2` est cherchée
  dans `save/pc_MP2/photos/`.
- **Copie à la main** : zipper `save/pc_MP1/`, le dézipper dans le dossier externe du PC
  principal (le dossier garde son nom `pc_MP1/`). Le bilan le lit au prochain affichage,
  photos comprises. Rien d'autre à faire.

---

## Les photos sur le disque

- **Original conservé** : la photo est recopiée telle quelle, octet pour octet, sans
  réduction ni retrait des métadonnées.
  - ⚠ Une photo de téléphone garde donc son EXIF, **y compris la position GPS**.
    `UTILISATION_EN_ENTREPRISE.md` (« Ce que le logiciel enregistre ») le mentionne.
  - Une image collée par **Ctrl+V** (capture d'écran) n'a pas de fichier d'origine : elle
    est enregistrée en **PNG**, sans perte, pour garder le texte net.
- **Formats acceptés** : JPEG, PNG, GIF, WebP, c'est-à-dire ceux qu'un navigateur
  affiche. Le fichier doit aussi être lisible par Qt (contrôle à l'ajout).
  **HEIC refusé** (pas d'iPhone) : message « Format non pris en charge : exporter la
  photo en JPEG ». Les autres fichiers sélectionnés sont ajoutés.
- **Nom unique, jamais modifié** : `AAAAMMJJ-HHMMSS_<8 premiers caractères du SHA-256 du
  contenu>.<ext>`. La date du nom est celle de l'ajout. Le nom sert d'identifiant : il ne
  change pas si on corrige ensuite la date ou la légende.
- **Un sous-dossier par mois d'ajout** (`photos/AAAA-MM/`), pour ne jamais avoir des
  milliers de fichiers dans un seul dossier.
- **La Pointeuse ne supprime jamais une photo.** Retirer une photo la masque (voir le
  format) ; le fichier reste dans `photos/`.
- **Volume** : 5 photos par semaine, d'environ 0,3 Mo (capture) à 8 Mo (photo), soit
  moins de 2 Go par an dans le pire cas. Ça reste acceptable pour un drive ou un zip.

---

## Format — `pointeuse_photos.jsonl` (nouveau fichier)

Une photo est rattachée à un **projet** et à une **date et heure**, pas à la note de la
période : elle s'affiche dans toute période sélectionnée qui contient sa date. D'où un
journal à part, sur le modèle de l'ADR 004 (JSON Lines, UTF-8, ajout seul).

```json
{"v": 1, "horodatage": "2026-12-07 10:16:02", "fichier": "2026-12/20261207-101530_3fa2c91b.png", "client": "Alpha Industrie", "projet": "Armoire ligne 2", "date_photo": "2026-12-07 10:15", "legende": "Bornier X2 avant reprise", "retiree": false}
```

| Clé | Contenu |
|---|---|
| `v` | 1 |
| `horodatage` | moment d'écriture de la ligne (comme le suivi) |
| `fichier` | chemin relatif au dossier `photos/` **du poste**, avec `/`. Un chemin qui contient `..` ou commence par `/` est ignoré, avec un avertissement |
| `client`, `projet` | le projet auquel la photo appartient |
| `date_photo` | date et heure affichées, `AAAA-MM-JJ HH:MM`, modifiable |
| `legende` | texte libre, une ligne, peut être vide |
| `retiree` | `true` : photo masquée partout (le fichier reste sur le disque) |

- **Règle de lecture** : pour un même `fichier`, la **dernière ligne** l'emporte (même
  règle que l'ADR 004). Corriger la légende ou la date, ou retirer la photo, c'est écrire
  une nouvelle ligne complète.
- **Clés inconnues tolérées**, ligne illisible ignorée avec un avertissement, `v` ≠ 1
  ignoré : mêmes règles que l'ADR 004.
- **Ordre d'écriture** : le fichier photo d'abord (fichier temporaire, puis
  `os.replace`), la ligne du journal ensuite. Une ligne ne cite donc jamais une photo
  absente sur ce poste.
- `pointeuse_suivi.jsonl` **ne change pas**. Une ancienne Pointeuse ignore simplement le
  nouveau fichier.
- Nouveau contrat de fichier : **ADR 006** et une note dans `VERSION.md`.

---

## Ajouter une photo — fenêtre Suivi

La fenêtre Suivi, sur un projet et une période, affiche sous la note la zone **Photos** :
les photos du projet dont la `date_photo` tombe dans la période affichée, triées par date.

```
│  Photos (2)                                          [📷 Ajouter…]   │
│  ┌──────┐  07/12/2026 10:15  [Bornier X2 avant reprise         ]  ✕  │
│  │ img  │                                                            │
│  └──────┘                                                            │
│  ┌──────┐  07/12/2026 14:02  [Capture du rapport de test        ]  ✕  │
│  │ img  │                                                            │
│  └──────┘                                                            │
│                                                       [Enregistrer]  │
```

- **Ajouter** : bouton **📷 Ajouter…** (plusieurs fichiers à la fois), **glisser-déposer**
  sur la zone, ou **Ctrl+V** d'une image du presse-papiers.
- **Chaque photo est une petite note** : une image, une date, une heure et une légende.
- **Date et heure** d'une nouvelle photo : celles de l'**enregistrement**, même si la
  fenêtre affiche une période passée. Un clic sur la date permet de la corriger avant ou
  après l'enregistrement.
  - Une photo enregistrée en regardant une période passée quitte donc la zone, puisque
    sa date n'est plus dans la période affichée. Un message le signale : « Photo datée du
    07/12/2026 : elle apparaît dans la période du 07/12/2026. »
- **Légende** : champ d'une ligne à côté de la miniature.
- **✕** retire la photo, après confirmation.
- **Clic sur la miniature** : ouvre la photo dans la visionneuse du système.
- **Enregistrer** écrit en une fois la note et les photos ajoutées ou modifiées. Avant
  Enregistrer, rien n'est écrit : fermer sans enregistrer ne laisse aucun fichier
  orphelin.
  - Tant qu'une photo n'est pas enregistrée, sa date affiche « à l'enregistrement ».
  - Si l'écriture échoue (disque plein…) : message, la fenêtre reste ouverte avec la
    saisie, comme pour la note (ADR 004).
- **Historique** : une période qui a des photos affiche « 📷 n ».
- **Miniatures** : calculées à l'affichage, en mémoire (`QImageReader` avec une taille
  réduite). Aucun fichier de miniature n'est créé.

---

## Sauvegarde (`copie_externe.py`)

- `pointeuse_photos.jsonl` rejoint `FICHIERS_COPIES`. Sa signature change à chaque ajout
  ou correction de photo, ce qui déclenche la copie comme aujourd'hui.
- Le dossier `photos/` est recopié **de façon incrémentale** : seuls les fichiers absents
  de la destination, ou de taille différente, sont copiés (fichier temporaire, puis
  `os.replace`). Une photo ne change jamais, il est inutile de la recopier.
- **Ordre** : les photos d'abord, `pointeuse_photos.jsonl` ensuite. Un PC qui lit la
  sauvegarde ne voit donc jamais une ligne dont la photo n'est pas encore arrivée.
- **Rien n'est supprimé** dans la sauvegarde.
- **Copie dans le fil de l'interface**, à la suite, comme aujourd'hui : avec 5 photos par
  semaine, une copie ne transfère que quelques fichiers.
- **Garde-fou** inchangé : si le CSV sauvegardé est plus grand que le local, toute la
  sauvegarde est suspendue, photos comprises.
- **Échec partiel** (drive plein au milieu) : état « échec » et nouvel essai comme
  aujourd'hui. Les photos déjà copiées ne sont pas recopiées.

---

## Bilan

- **Lecture des postes** (`bilan.lire_postes`) : chaque sous-dossier fournit aussi
  `pointeuse_photos.jsonl` et l'adresse de son dossier `photos/`. Un dossier qui n'a que
  des photos est lu, lui aussi.
- **Données du bilan** : `VERSION_DONNEES_BILAN` passe à **4**. Chaque source reçoit le
  texte de son journal de photos et l'adresse de son dossier de photos :
  - ce PC : `../photos/`, relatif à `data/bilan/index.html` ;
  - autre PC : adresse `file://` absolue de `save/pc_MP2/photos/`.
  - *(2026-12-07, retour de test Windows : photos non affichées → ADR 007 : `bilan.html` à la
    racine du logiciel, adresses relatives `data/photos/`, `data_extern/<PC>/photos/`.)*
- **Affichage** (vue « Suivi des projets » uniquement) : sous chaque projet, les photos dont la
  `date_photo` est **dans la période sélectionnée**, triées par date, avec la date, l'heure
  et la légende sous chaque miniature (`<img loading="lazy">`). Le poste est indiqué
  comme pour les notes.
  - Un clic ouvre la photo en grand, en surimpression : ← → pour passer à la suivante,
    Échap pour fermer.
  - **Photo introuvable** (fichier supprimé à la main, zip incomplet) : un cadre gris
    « photo absente » avec la légende, sans erreur.
- **Impression** : les miniatures font partie du bilan imprimé, avec date et légende,
  plusieurs par ligne, sans coupure de page au milieu d'une photo.
- **Lecteur seul** (« Lire un CSV », CDC `fusion.md`) : pas de dossier de photos connu,
  les photos ne sont pas affichées. Elles le sont dans le bilan de la Pointeuse.

---

## Configuration

- Page **Fichiers** : deux lignes ajoutées, `pointeuse_photos.jsonl` et le dossier
  `photos/`, avec leur bouton Ouvrir.
- Page **Sauvegarde et plusieurs PC** : nombre de photos et taille totale, pour
  information.
- Aucun nouveau réglage dans `pointeuse_config.toml`.

---

## Planning

- [x] Step 1 — ADR 006 (journal `pointeuse_photos.jsonl`, dossier `photos/`, nommage).
  `photos.py` : contrôle du format, nom unique, écriture sûre, lecture du journal
  (dernière ligne, chemins refusés, avertissements). Lecture équivalente dans
  `lecteur/photos.js`. Tests sur un `tests/donnees/photos_exemple.jsonl`.
- [x] Step 2 — Fenêtre Suivi : zone Photos (Ajouter…, glisser-déposer, Ctrl+V,
  miniatures, date, légende, ✕, ouverture), écriture à l'enregistrement, « 📷 n » dans
  l'historique.
- [x] Step 3 — Sauvegarde : `pointeuse_photos.jsonl` dans `FICHIERS_COPIES`, copie
  incrémentale de `photos/` avant le journal, tests d'échec partiel.
- [x] Step 4 — Bilan : `lire_postes`, données version 4, miniatures par période,
  visionneuse, photo absente, impression.
- [x] Step 5 — Configuration (pages Fichiers et Sauvegarde), `UTILISATION_EN_ENTREPRISE.md`
  (photos et GPS), doc utilisateur (`suivi_projets.md`, `multi_postes.md`),
  `VERSION.md`.

---

## Présentation technique

### Structures / types

- `Photo(fichier, client, projet, date_photo, legende, retiree, horodatage)` dans
  `photos.py`.
- Constantes dans `settings.py` : `NOM_FICHIER_PHOTOS = "pointeuse_photos.jsonl"`,
  `NOM_DOSSIER_PHOTOS = "photos"`, `FORMAT_NOM_PHOTO`, `FORMAT_SOUS_DOSSIER_PHOTOS`,
  `FORMATS_PHOTO`, `LONGUEUR_EMPREINTE_PHOTO = 8`, `TAILLE_MINIATURE_PX`.

### Fichiers impactés

| Fichier | Action | Note |
|---------|--------|------|
| `docs/adr/006-photos-suivi.md` | créer | journal, dossier, nommage, bilan |
| `src/pointeuse/photos.py` | créer | ajout, nom unique, écriture sûre, lecture du journal |
| `src/pointeuse/fenetre_suivi.py` | modifier | zone Photos, historique |
| `src/pointeuse/copie_externe.py` | modifier | copie incrémentale de `photos/`, ordre |
| `src/pointeuse/bilan.py` | modifier | photos par poste, données version 4 |
| `src/pointeuse/lecteur/photos.js` | créer | lecture du journal (mêmes règles que Python) |
| `src/pointeuse/lecteur/pointeuse.js`, `suivi.js`, `index.html`, CSS | modifier | miniatures, visionneuse, impression |
| `src/pointeuse/pages_config/reglages.py`, `sauvegarde.py` | modifier | lignes Photos |
| `src/pointeuse/settings.py` | modifier | constantes ci-dessus |
| `UTILISATION_EN_ENTREPRISE.md` | modifier | photos conservées avec leur EXIF (GPS) |
| `tests/test_photos.py`, `test_bilan_photos.py`, `test_copie_externe.py`, `test_bilan.py`, `test_bilan_suivi.py` | créer / modifier | |
| `docs/user/suivi_projets.md`, `multi_postes.md`, `configuration.md` | modifier | au passage IMPLÉMENTÉ |

---

## Intégration

### Point d'appel

Fenêtre Suivi, zone « Photos » du projet et de la période affichés.

### Dépendances

CDC `suivi_projets.md` (ADR 004), CDC `multi_postes.md` (ADR 005). Aucune dépendance
externe (HEIC refusé).

### Impact sur l'existant

- `pointeuse.csv`, `pointeuse_suivi.jsonl` : inchangés.
- Nouveau fichier `pointeuse_photos.jsonl` et nouveau dossier `photos/`, dans `data/` et
  dans la sauvegarde.
- Données du bilan : version 3 → 4 (Python et JS, test existant).

---

## Décisions prises

- [x] **Rangement** : un dossier par PC qui contient tout (fichiers + `photos/`), comme
  l'ADR 005. Une sauvegarde = un dossier = un zip — MP, 2026-12-07.
- [x] **Lien photo ↔ PC** : la photo est cherchée dans le dossier du PC qui l'a ajoutée ;
  pas de fusion sur disque — MP, 2026-12-07.
- [x] **Copie à la main** : MP zippe le dossier d'un PC et le dézippe dans le dossier
  externe du PC principal. Pas de contrôle particulier des liens `file://` — MP,
  2026-12-07.
- [x] **Q1 — Rattachement** : à un projet, avec une date, une heure et une légende,
  indépendamment de la note. La photo s'affiche dans la période sélectionnée qui contient
  sa date. D'où le journal à part `pointeuse_photos.jsonl` — MP, 2026-12-07.
- [x] **Q2 — Taille** : original conservé tel quel (pas de réduction, EXIF gardé) —
  MP, 2026-12-07.
- [x] **Q3 — HEIC** : refusé, pas d'iPhone. Surtout des captures d'écran et quelques
  photos — MP, 2026-12-07.
- [x] **Q4 — Impression** : les photos font partie du bilan imprimé — MP, 2026-12-07.
- [x] **Q5 — Copie** : à la suite, dans le fil de l'interface. 5 photos par semaine au
  plus, pas de fil à part — MP, 2026-12-07.
- [x] **Q6 — Légende** : dès la V1 — MP, 2026-12-07.
- [x] **Photo = petite note** : image + date + heure + légende, datée par défaut de
  l'enregistrement — MP, 2026-12-07.
- [x] **Coller une image** (Ctrl+V) : retenu, enregistrée en PNG — MP, 2026-12-07.
- [x] **Q7 — Date par défaut** : la date et l'heure en cours, même sur une période passée,
  modifiable. Un bilan sur un mois retrouve ainsi les photos à leur vraie date — MP,
  2026-12-07.
- [x] **Q8 — Où dans le bilan** : vue « Suivi des projets » uniquement — MP, 2026-12-07.

---

## Notes

- Une photo retirée reste dans `data/photos/` et dans la sauvegarde. Un nettoyage
  « photos retirées » pourrait venir plus tard, toujours à la demande et jamais
  automatique.
- Même logique que les pointages : l'historique d'un projet n'est jamais réécrit.
