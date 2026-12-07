# ADR — Bilan dans le dossier du logiciel, photos en chemins relatifs

**Date :** 2026-12-07
**Statut :** ACCEPTÉ

---

## Contexte

Jusqu'à la 1.2.0 (pré-diffusion), le menu « Bilan » écrivait la page dans `data/bilan/index.html`
(ADR 003, ADR 005). Les photos (ADR 006) y étaient lues :

- pour ce PC, par `../photos/` (relatif) ;
- pour les autres PC, par une adresse `file://` absolue construite en Python
  (`Path.resolve().as_uri()`) vers `data_extern/<PC>/photos/`.

Retour de test de la 1.2 sur Windows : **les photos ne s'affichent pas dans le bilan**.
La cause exacte n'a pas été reproduite sous Linux ; la piste la plus probable est l'adresse
`file://` absolue (lettre de lecteur, `resolve()` qui transforme un lecteur réseau en
chemin `\\serveur\partage`, que les navigateurs traitent différemment d'un fichier local).

Remarque de MP : avec la page à la racine, à côté de `data/` et `data_extern/`, tout se lit
directement.

---

## Options envisagées

| Option | Avantages | Inconvénients |
|--------|-----------|---------------|
| Garder `data/bilan/`, corriger l'adresse `file://` | Rien ne bouge pour l'utilisateur | Chemins `../../data_extern/…` peu lisibles ; dépend toujours des adresses absolues |
| **`bilan.html` à la racine du logiciel, fichiers de la page dans `bilan/`** | `data/photos/…` et `data_extern/<PC>/photos/…` en relatif : ni lecteur, ni partage réseau, ni encodage `file://` ; la page se trouve d'un coup d'œil à côté de l'exécutable | Un fichier et un dossier de plus à la racine |
| `bilan/index.html` à la racine | Un seul élément à la racine | Chemins en `../data/…` ; « index.html » moins parlant |

---

## Décision

**Choix : `<dossier du logiciel>/bilan.html` + `<dossier du logiciel>/bilan/`.**

- `bilan.html` : la page (le marqueur et les adresses des scripts sont réécrits en
  `bilan/<fichier>?v=…`, le logo en `bilan/logo.png`).
- `bilan/` : `pointeuse.css`, `fusion.js`, `suivi.js`, `photos.js`, `pointeuse.js`, `logo.png`,
  `pointeuse_donnees_tmp.js`.
- Adresse du dossier `photos/` d'un poste (`bilan.adresse_photos`) : **relative à `bilan.html`**
  quand le dossier est sous le dossier du logiciel (`data/photos/`,
  `data_extern/atelier/photos/`, chaque morceau encodé pour l'URL) ; sinon (dossier externe
  sur un autre disque, NAS) adresse `file://` absolue, comme avant.
- L'ancien `data/bilan/` est effacé au premier clic sur « Bilan » (seulement les fichiers que
  la Pointeuse y écrivait ; le dossier n'est retiré que s'il est vide).
- Structure de `window.POINTEUSE_CSV` inchangée : `VERSION_DONNEES_BILAN` reste à 4 (seule
  la base des adresses relatives change, la page et les données étant écrites ensemble).
- Format du CSV et des journaux inchangés.

---

## Conséquences

- La Pointeuse écrit maintenant dans le dossier du logiciel (`bilan.html`, `bilan/`), en plus
  du verrou : ce dossier était déjà vérifié inscriptible au démarrage (ADR 005).
- En développement (`python -m pointeuse`), `bilan.html` et `bilan/` apparaissent à la racine
  du dépôt : ignorés par `.gitignore`.
- Un dossier externe hors du dossier du logiciel garde une adresse `file://` absolue : si
  le problème Windows persiste dans ce cas, il faudra le traiter à part (à vérifier sur la
  pré-version 1.2.0rc1).
- Remplace, pour l'emplacement de la page et les adresses des photos, ce que disaient
  l'ADR 003 (« `<dossier du programme>/bilan/` »), l'ADR 005 (`data/bilan/`) et l'ADR 006
  (`../photos/`).
