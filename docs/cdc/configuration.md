# CDC — Fenêtre « Configuration »

**Date demande :** 2026-11-22
**Date création :** 2026-11-22
**Statut :** PARTIELLEMENT IMPLÉMENTÉ

---

## Contexte

Les réglages de la Pointeuse se sont multipliés au fil des versions. Ils sont tous
dans `pointeuse_config.toml`, qu'il faut modifier à la main avec « Ouvrir la config » :

| Section du fichier | Contenu | Modifiable dans l'appli aujourd'hui |
|---|---|---|
| `[reglages]` | sauvegarde, détection d'absence, absence longue, journal | `afficher_journal` seulement (case de la vue Journée) |
| `[suivi]` | période de note, rappel au Stop | non |
| `[donnees]` | dossier de sauvegarde, dossier externe | non |
| `[clients."…"]` | clients, projets, tâches, `visible` | ajout seulement (saisie libre) |
| `[taches_communes]` | tâches proposées partout | non |
| `[[raccourcis]]` | boutons rapides (8 au plus) | non |

S'y ajoutent, dans le menu de l'icône, des entrées qui relèvent du réglage, pas de
l'usage quotidien : « Ouvrir le CSV », « Ouvrir la config », « Lancer à l'ouverture
de session ».

Modifier le TOML à la main pose trois problèmes : il faut connaître le format, une faute
de syntaxe rend la config illisible (`ConfigInvalide`), et il faut savoir que le
réglage existe.

**But :** une fenêtre « Configuration » qui regroupe tous les réglages par thème. Elle
écrit dans le même `pointeuse_config.toml`, sans en changer le format. L'édition à la
main reste possible.

Hors périmètre : pas de nouveau réglage. La fenêtre n'expose que l'existant.

---

## Menu de l'icône — avant / après

```
Avant                                   Après
─────────────────────────────           ─────────────────────────────
Ouvrir                                  Ouvrir
Ouvrir le CSV                           Suivi des projets…
Ouvrir la config                        Bilan
Suivi des projets…                      ─────────────────────────────
Bilan                                   Configuration…
Lancer à l'ouverture de session  ☑      ─────────────────────────────
─────────────────────────────           Quitter
Quitter
```

« Ouvrir le CSV » et « Ouvrir la config » passent dans la page « Fichiers » de la
Configuration. « Lancer à l'ouverture de session » quitte le menu de l'icône et passe en
tête de la page « Général », qui est la première page (décidé, Q6).

**Panneau** (décidé, Q3 et Q4) :
- l'onglet « À propos » quitte le panneau et devient une page de la Configuration ;
- un bouton ⚙ dans l'en-tête du panneau ouvre la Configuration. Il est indispensable
  sous GNOME sans AppIndicator, où il n'y a pas de menu d'icône.

```
┌──────────────────────────────────────┐
│  Pointeuse V1.2                   ⚙  │  ← en-tête dégradé vert, ⚙ blanc
├─[ Pointer ]─[ Insérer / Journée ]────┤
│  …                                   │
```

---

## Disposition générale

Fenêtre unique, non modale. Menu de pages à gauche, page à droite, boutons en bas.

```
┌─ Pointeuse V1.2 — Configuration ───────────────────────────────────────────┐
│ ┌────────────────────┐ ┌─────────────────────────────────────────────────┐ │
│ │  ⚙  Général        │ │  <Titre de la page>                             │ │
│ │  ▣  Clients et     │ │  ─────────────────────────────────────────────  │ │
│ │     projets        │ │                                                 │ │
│ │  ☰  Tâches         │ │                                                 │ │
│ │     communes       │ │          contenu de la page                     │ │
│ │  ⚡ Boutons rapides │ │                                                 │ │
│ │  ⏸  Pause auto     │ │                                                 │ │
│ │  ✎  Suivi          │ │                                                 │ │
│ │  ⇄  Sauvegarde et  │ │                                                 │ │
│ │     plusieurs PC   │ │                                                 │ │
│ │  🗎  Fichiers       │ │                                                 │ │
│ │  ⓘ  À propos       │ │                                                 │ │
│ └────────────────────┘ └─────────────────────────────────────────────────┘ │
│  ⚠ (bandeau d'alerte si besoin)                                            │
│                                     [ Annuler ]  [ Appliquer ]  [  OK  ]   │
└────────────────────────────────────────────────────────────────────────────┘
```

- **Menu de gauche** : charte T-Elec §F, **variante A** (décidé, Q5) : dégradé vert
  signature, page active avec un liseré blanc et un fond `rgba(255,255,255,0.15)`, texte
  blanc. C'est le même dégradé que l'en-tête du panneau et de la fenêtre Suivi, ce qui
  garde toute l'application dans les mêmes couleurs. La variante est à noter dans
  `CLAUDE.md`.
- **Taille** : à peu près 820 × 560 px, redimensionnable. Constantes dans `settings.py`.
- **Boutons** :
  - **OK** enregistre et ferme ;
  - **Appliquer** enregistre et laisse la fenêtre ouverte ;
  - **Annuler** ferme sans rien écrire. S'il y a des modifications, la fenêtre demande
    confirmation.
- **Page modifiée** : un point « ● » s'affiche à côté de son nom dans le menu.
- **Une seule instance** : si la fenêtre est déjà ouverte, « Configuration… » la ramène
  au premier plan.
- **Page d'ouverture** : la fenêtre s'ouvre toujours sur « Général », la première page du
  menu (Q6).

---

## Pages

### 1. Général

C'est la première page, celle qui s'affiche à l'ouverture. « Lancer à l'ouverture de
session » est le premier réglage de la page. C'est aussi le seul endroit où il se trouve,
puisqu'il quitte le menu de l'icône (Q6).

```
  Général
  ──────────────────────────────────────────────
  Démarrage
    ☑ Lancer la Pointeuse à l'ouverture de session
      (exécutable seulement — grisé en développement)

  Affichage
    ☑ Vue Journée : montrer les événements du poste
      et les moments non pointés            [reglages.afficher_journal]
```

`afficher_journal` reste aussi modifiable par la case de la vue Journée. Les deux
endroits écrivent la même clé.

### 2. Clients et projets

C'est la page principale. Elle affiche un arbre Client → Projet → Tâches.

```
  Clients et projets
  ──────────────────────────────────────────────
  [🔍 Filtrer…              ]   ☐ Afficher les masqués

  ┌───────────────────────────────┐  ┌───────────────────────────────┐
  │ ▾ Alpha Industrie             │  │ Projet                        │
  │     Armoire ligne 2           │  │ Client   Alpha Industrie      │
  │     Rétrofit presse   (masqué)│  │ Nom      [Armoire ligne 2   ] │
  │ ▾ Bêta Automatismes           │  │ ☑ Visible dans les listes     │
  │   ► Carte capteur v2          │  │                               │
  │     Firmware passerelle       │  │ Tâches du projet              │
  │ ▸ Gamma Énergie               │  │ ┌───────────────────────────┐ │
  │ ▸ Perso                       │  │ │ cdc                       │ │
  │                               │  │ │ schéma électrique         │ │
  │                               │  │ │ câblage                   │ │
  │                               │  │ └───────────────────────────┘ │
  │                               │  │ [ + ] [ − ] [ ↑ ] [ ↓ ]       │
  └───────────────────────────────┘  │                               │
  [+ Client] [+ Projet] [Supprimer]   │ Suivi : en cours, priorité 2  │
                                      │ (lecture seule → « Suivi… »)  │
                                      └───────────────────────────────┘
```

- **Masquer / afficher** : la case « Visible » écrit `visible = false` (ou retire la clé).
  Cela vaut pour un client comme pour un projet.
- **Ajouter** un client, un projet ou une tâche : mêmes règles que la saisie libre
  (`Config.ajouter`). La casse est ignorée pour détecter les doublons, et les noms réservés
  sont refusés (`PAUSE`, projet `visible`).
- **Supprimer** : possible seulement si **aucune ligne du CSV** ne porte ce
  client / projet. Sinon le bouton propose « Masquer » à la place, car l'historique
  doit rester rattaché à un nom connu de la config.
- **Renommer** (décidé, Q1) : un client ou un projet déjà pointé ne se renomme pas. Le
  champ Nom reste grisé et une bulle explique pourquoi : « Déjà pointé : masquer ce
  projet et en créer un nouveau. L'historique garde l'ancien nom. » Le CSV, le suivi et
  les sauvegardes, y compris celles des autres PC, ne sont jamais réécrits.
  Un client ou un projet jamais pointé peut être renommé, car seule la config le connaît.
  Une tâche peut toujours être renommée, ce qui ne touche que la liste proposée.
- **Statut de suivi** : affiché en lecture seule. Un lien ouvre la fenêtre Suivi sur ce
  projet. Un projet `terminé` reste visible ici, avec la mention « (terminé) ».
- **⚡ Créer un bouton rapide** (demande MP) : un bouton sous le panneau de droite crée un
  bouton rapide à partir du client, du projet ou de la tâche sélectionné(e). La fenêtre
  bascule ensuite sur la page « Boutons rapides », avec le nouveau bouton sélectionné et
  ses champs remplis, prêt à être renommé ou complété.
  - Le bouton est grisé s'il y a déjà 8 boutons rapides (bulle : « 8 boutons au plus »).
  - Si un bouton rapide identique existe déjà, il est sélectionné au lieu d'en créer un
    doublon.
  - La création se fait dans la copie de travail. Rien n'est écrit avant OK ou Appliquer.

```
  │ Suivi : en cours, priorité 2  │
  │ (lecture seule → « Suivi… »)  │
  │ [ ⚡ Créer un bouton rapide ]  │
  └───────────────────────────────┘
```

### 3. Tâches communes

```
  Tâches communes
  ──────────────────────────────────────────────
  Proposées dans tous les projets, en plus des tâches du projet.
  ┌───────────────────────────────┐
  │ réunion                       │
  │ administratif                 │
  │ support téléphone             │
  └───────────────────────────────┘
  [ + ] [ − ] [ ↑ ] [ ↓ ]                  [taches_communes.liste]
```

### 4. Boutons rapides

```
  Boutons rapides (onglet « Pointer », 8 au plus)
  ──────────────────────────────────────────────
  ┌─────────────────────────────────┐   Bouton sélectionné
  │ 1  Administratif                │   Texte du bouton [Administratif     ]
  │ 2  26-01_routage                │   Client   [Perso              ▾]
  │                                 │   Projet   [administratif      ▾]
  │                                 │   Tâche    [—                  ▾]
  └─────────────────────────────────┘   Description [                  ]
  [ + ] [ − ] [ ↑ ] [ ↓ ]    2 / 8
                                        Aperçu :
                                        ┌──────────────┬──────────────┐
                                        │ Administratif│ 26-01_routage│
                                        └──────────────┴──────────────┘
```

- Les listes Client / Projet / Tâche sont celles du formulaire de pointage, avec
  saisie libre. Un client ou un projet inconnu est créé comme une saisie.
- Règles actuelles conservées : le client est obligatoire, et il ne peut pas y avoir de
  tâche sans projet. Le « + » est grisé à 8 boutons (`NOMBRE_MAX_RACCOURCIS`).
- Texte du bouton vide : l'aperçu montre le libellé automatique
  « client – projet – tâche ».
- L'aperçu reprend la grille de l'onglet Pointer (`COLONNES_RACCOURCIS`).

### 5. Pause automatique

```
  Pause automatique et journal
  ──────────────────────────────────────────────
  Sauvegarde de la ligne en cours toutes les   [  5 ] min
  Un saut d'horloge de plus de                 [  2 ] min  = une veille
  Absence d'au moins                           [  4 ] h
      (ou changement de jour) : pas de question au retour,
      la tâche est arrêtée à l'heure du départ
  Garder le journal des événements             [ 90 ] jours
      (0 = pas de journal)
```

Le contrôle des valeurs est celui de `_verifier_structure` : des entiers strictement
positifs, sauf `retention_journal_jours` qui accepte 0 (`REGLAGES_ZERO_PERMIS`).

### 6. Suivi des projets

```
  Suivi des projets
  ──────────────────────────────────────────────
  Une note par    (•) jour   ( ) semaine          [suivi.periode_note]
  ☑ Au Stop, proposer la note du projet arrêté
    s'il n'en a pas encore sur la période         [suivi.rappel_au_stop]
```

### 7. Sauvegarde et plusieurs PC

```
  Sauvegarde et plusieurs PC
  ──────────────────────────────────────────────
  Dossier de sauvegarde
  [Z:/pointeuse/bureau                    ] [Parcourir…] [✕]
    Nom du poste : « bureau » (nom du dossier). Vide = pas de sauvegarde.
    ● Dernière sauvegarde : 14:32            (ou ⚠ en attente depuis 10:05)
    [ Sauvegarder maintenant ]

  Dossier externe (lu par le bilan)
  [data_extern                            ] [Parcourir…] [↺ défaut]
    Postes trouvés : bureau, atelier         (sous-dossiers lus)
```

- Les chemins sont absolus ou relatifs au dossier du logiciel, comme aujourd'hui.
  « Parcourir… » écrit un chemin absolu.
- Le choix d'un dossier de sauvegarde n'est pas accepté s'il est **égal à `data/` ou à
  l'intérieur de `data/`**. Il est aussi refusé s'il est égal au dossier externe lui-même
  plutôt qu'à l'un de ses sous-dossiers. Dans ce cas, un bandeau orange s'affiche.
- L'état de la sauvegarde vient de `CopieExterne`, en lecture seule.

### 8. Fichiers

```
  Fichiers
  ──────────────────────────────────────────────
  Dossier des données   …/Pointeuse/data            [ Ouvrir le dossier ]
  Pointages             pointeuse.csv               [ Ouvrir ]
  Configuration         pointeuse_config.toml       [ Ouvrir ]
  Journal du poste      pointeuse_journal.csv       [ Ouvrir ]
  Suivi des projets     pointeuse_suivi.jsonl       [ Ouvrir ]

  ⓘ Le fichier de config peut toujours se modifier à la main :
    la Pointeuse le relit automatiquement.
```

Cette page remplace « Ouvrir le CSV » et « Ouvrir la config » du menu de l'icône.

### 9. À propos

Contenu actuel de l'onglet « À propos » (`onglet_a_propos.py`), déplacé tel quel, avec en
plus une **bannière « Conditions d'utilisation »** (décidé, Q7).

```
  À propos
  ──────────────────────────────────────────────
  Pointeuse V1.2                     [logo T-Elec]
  https://github.com/mattpatt59/Pointeuse
  Licence MIT — Qt / PySide6 sous LGPL v3

  ┌ ⓘ Conditions d'utilisation ────────────────────────────┐
  │ Usage personnel : libre.                               │
  │ En entreprise : vérifiez les conditions d'utilisation  │
  │ avant de l'utiliser ou de la déployer.                 │
  │ Vos données restent sur ce poste et dans le dossier    │
  │ de sauvegarde que vous choisissez : rien n'est envoyé. │
  │                     Conditions d'utilisation ↗         │
  └────────────────────────────────────────────────────────┘

  T-Elec — Bureau d'études électronique indépendant…
  t-elec.fr
```

- **Bannière** : encadré bleu « info » (charte §E `.al-info`). Le texte est court, sur le
  principe « usage perso libre, en entreprise vérifier les conditions ». Libellé exact
  validé (Q9).
- **Lien « Conditions d'utilisation ↗ »** : il ouvre la page
  `UTILISATION_EN_ENTREPRISE.md` du dépôt sur GitHub (constante `URL_CONDITIONS` dans
  `settings.py`). Comme c'est la page en ligne qui s'ouvre, le texte peut évoluer petit à
  petit sans nouvelle version du logiciel (décidé, MP 2026-11-22).
- **Page `UTILISATION_EN_ENTREPRISE.md`** : à la racine du dépôt, à côté de `LICENSE`.
  - Le `README.md` y renvoie en une ligne, dans sa section « Licence ».
  - **Pied de page du bilan** (demande MP) : le bilan ouvert dans le navigateur
    (`lecteur/index.html`) a déjà un pied de page (« Outil gratuit proposé par T-Elec…
    aucune donnée n'est envoyée… licence MIT »). On y ajoute une ligne avec un lien :

    ```
    Outil gratuit proposé par T-Elec — bureau d'études électronique.
    Votre fichier est lu par votre navigateur : aucune donnée n'est envoyée.
    Pointeuse — logiciel libre, licence MIT.
    Usage personnel libre — en entreprise, à lire avant : Utilisation en entreprise ↗
    ```

    Le lien est la même URL que celle de la bannière. Le pied de page est déjà masqué à
    l'impression : rien ne change sur les bilans imprimés.
  - Une copie est livrée dans le zip (`outils/construire.py`, comme `LICENCES_TIERS.md`)
    pour une lecture hors connexion. Cette copie peut être moins à jour que la page en ligne.
  - Brouillon ci-dessous, à faire évoluer :

> # Utilisation en entreprise
>
> La Pointeuse a été créée pour un usage personnel : suivre son propre temps par client
> et par projet. C'est un logiciel libre (licence MIT) : chacun peut l'utiliser, le
> modifier et le redistribuer.
>
> ## Usage personnel
>
> Aucune donnée n'est transmise. Tout est enregistré sur votre poste, dans le dossier
> `data/`, et dans le dossier de sauvegarde si vous en choisissez un. Si ce dossier est
> sur un partage réseau, les personnes qui y ont accès peuvent lire vos pointages.
>
> ## En entreprise : renseignez-vous **avant**
>
> Dans chaque pays, la loi encadre la surveillance des salariés. Si un employeur impose ou
> déploie la Pointeuse, il devient responsable des données qu'elle enregistre.
>
> Exemple en France :
> - le **RGPD** s'applique : les pointages sont des données personnelles ;
> - **chaque salarié doit être informé avant** la mise en place d'un dispositif qui
>   recueille des informations sur lui (Code du travail, art. L1222-4) ;
> - le **CSE doit être consulté** sur les moyens de contrôle de l'activité des salariés
>   (Code du travail, art. L2312-38) ;
> - la **CNIL** publie des fiches sur la surveillance des salariés et le contrôle des
>   horaires.
>
> ## Ce que le logiciel enregistre
>
> - les pointages : client, projet, tâche, description, heures de début et de fin ;
> - les notes de suivi des projets ;
> - si le journal est activé : démarrage et arrêt de la Pointeuse, veille, réveil,
>   verrouillage et déverrouillage du poste. Le journal se désactive dans
>   Configuration → Pause automatique (« Garder le journal » à 0).
>
> ## Garantie
>
> La Pointeuse est fournie « telle quelle », sans garantie (licence MIT). Elle n'a pas
> été conçue comme un outil de contrôle du temps de travail.

  Articles L1222-4 et L2312-38 vérifiés sur Légifrance et liens officiels (Légifrance,
  CNIL) ajoutés le 2026-11-22. Une relecture juridique reste conseillée. Rappel : la licence MIT
  autorise tout usage, donc la page prévient mais ne peut pas interdire.

---

## Enregistrement et cohérence

- **Écriture** : uniquement par `Config` et `tomlkit`. Les commentaires et la mise en forme
  de l'utilisateur sont conservés, comme pour l'ajout automatique. Le format du fichier
  ne change pas, donc il n'y a pas d'ADR.
- **Validation avant écriture** : toutes les pages sont validées. En cas d'erreur, la page
  fautive est sélectionnée, le champ est surligné en rouge (`COULEUR_ROUGE_CLAIR`) et
  rien n'est écrit.
- **Fichier modifié à la main pendant que la fenêtre est ouverte** : la Configuration
  compare la signature du fichier (`_lire_signature`) avant d'écrire.
  - Si elle a changé : « Le fichier a été modifié à côté. Recharger (vos changements
    sont perdus) / Écraser / Annuler ».
  - Sans modification en cours, la fenêtre se recharge sans rien demander.
- **Config illisible** (`ConfigInvalide`) : la fenêtre s'ouvre en lecture seule avec le
  bandeau « Fichier de config illisible : ligne N… » et le bouton « Ouvrir la config ».
  Elle ne tente pas de réparer.
- **Effet immédiat** : après l'enregistrement, le panneau (listes, boutons rapides), le
  suivi et la sauvegarde rechargent leur configuration par le même chemin que la relecture
  à chaud actuelle. Il n'y a pas besoin de redémarrer.

---

## Planning

- [x] Step 1 — `Config` : méthodes d'écriture manquantes (`modifier_reglage_suivi`,
  `modifier_donnees`, `definir_visible`, `supprimer`, `definir_taches_communes`,
  `definir_raccourcis`) + tests, commentaires du TOML conservés
- [x] Step 2 — Fenêtre vide : menu de pages, boutons OK / Appliquer / Annuler, détection
  de modification, entrée « Configuration… » du menu de l'icône
- [x] Step 3 — Pages simples : Général, Pause automatique, Suivi, Fichiers
- [x] Step 4 — Page Sauvegarde et plusieurs PC (sélecteurs de dossier, état de la copie)
- [x] Step 5 — Pages Tâches communes et Boutons rapides (avec aperçu)
- [x] Step 6 — Page Clients et projets (arbre, masquer, ajouter, supprimer ou renommer si
  jamais pointé, « Créer un bouton rapide »)
- [x] Step 7 — Page À propos (contenu de l'onglet actuel + bannière « Conditions
  d'utilisation » avec lien vers `UTILISATION_EN_ENTREPRISE.md`), même lien dans le pied
  de page du bilan, retrait de l'onglet du panneau, bouton ⚙ dans l'en-tête du panneau
- [x] Step 8 — Conflit avec une modification à la main, config illisible
- [x] Step 9 — Menu de l'icône réorganisé, README / `docs/user/` mis à jour (règle
  `doc-rename` : l'onglet « À propos » et « Ouvrir la config » disparaissent), variante
  de menu A notée dans `CLAUDE.md`, `UTILISATION_EN_ENTREPRISE.md` (+ lien dans le `README.md`, copie dans le zip par
  `outils/construire.py`)

---

## Présentation technique

### Structures / types

Aucun nouveau fichier de données. La fenêtre travaille sur une **copie de travail** des
réglages (dataclass par page), comparée à l'état chargé pour savoir ce qui a changé.
L'écriture ne se fait qu'au moment d'OK ou d'Appliquer.

### Fichiers impactés

| Fichier | Action | Note |
|---------|--------|------|
| `src/pointeuse/fenetre_config.py` | créer | fenêtre + menu de pages |
| `src/pointeuse/pages_config/` | créer | une classe par page (évite un fichier de 1 000 lignes) |
| `src/pointeuse/config.py` | modifier | méthodes d'écriture listées au Step 1 |
| `src/pointeuse/application.py` | modifier | menu de l'icône, ouverture de la fenêtre, rechargements |
| `src/pointeuse/panneau.py` | modifier | bouton ⚙ dans l'en-tête, onglet À propos retiré |
| `src/pointeuse/onglet_a_propos.py` | déplacer | devient `pages_config/a_propos.py`, + encadré usage personnel |
| `src/pointeuse/style.py` | modifier | menu de gauche, champs en erreur |
| `src/pointeuse/settings.py` | modifier | tailles de fenêtre, libellés des pages |
| `tests/test_config.py`, `tests/test_fenetre_config.py` | créer / modifier | hors écran, comme les autres fenêtres |
| `src/pointeuse/lecteur/index.html` | modifier | pied de page : lien « Utilisation en entreprise » |
| `UTILISATION_EN_ENTREPRISE.md` | créer | racine du dépôt, conditions d'utilisation |
| `README.md` | modifier | lien vers `UTILISATION_EN_ENTREPRISE.md` (section Licence) |
| `outils/construire.py` | modifier | copie de `UTILISATION_EN_ENTREPRISE.md` dans le zip |
| `docs/user/configuration.md` | créer | au passage IMPLÉMENTÉ |

---

## Intégration

### Point d'appel

- Menu de l'icône → « Configuration… »
- Bouton ⚙ de l'en-tête du panneau (seul accès sous GNOME sans AppIndicator)

### Dépendances

`Config` (lecture / écriture), `CopieExterne` (état de la sauvegarde), `JournalSuivi`
(statut affiché en lecture seule), `demarrage_auto`, `Journal` (savoir si un
client / projet a déjà été pointé).

### Impact sur l'existant

- Menu de l'icône : « Ouvrir le CSV » et « Ouvrir la config » en moins (et « Lancer à
  l'ouverture de session » en moins, « Configuration… » en plus.
- Panneau : deux onglets (Pointer, Insérer / Journée) au lieu de trois, bouton ⚙ en plus.
- Le format de `pointeuse_config.toml` ne change pas. Le fichier reste modifiable à la main.
- Les doc utilisateur `pointeuse.md` et `multi_postes.md` ne doivent plus renvoyer vers
  « Ouvrir la config » pour les réglages exposés.

---

## Décisions prises

- [x] **Format** : la fenêtre écrit le TOML existant, sans nouveau fichier ni changement de
  format. Raison : le fichier reste la référence, l'édition à la main reste possible, et il
  n'y a ni ADR ni migration.
- [x] **Périmètre** : aucun nouveau réglage. On n'expose que l'existant.
- [x] **Q1 — Renommage** : un client ou un projet déjà pointé ne se renomme pas. On le
  masque et on en crée un nouveau. Le CSV, le suivi et les sauvegardes (y compris celles des
  autres PC) ne sont jamais réécrits — MP, 2026-11-22.
- [x] **Q2 — Enregistrement** : boutons OK / Appliquer / Annuler — MP, 2026-11-22.
- [x] **Q3 — À propos** : l'onglet quitte le panneau et devient une page de la
  Configuration, avec la bannière « Conditions d'utilisation » (Q7) — MP, 2026-11-22.
- [x] **Q4 — Bouton ⚙** dans l'en-tête du panneau — MP, 2026-11-22.
- [x] **Q5 — Couleurs** : variante A (dégradé vert) pour le menu de gauche, la même que
  l'en-tête du panneau et de la fenêtre Suivi. Toute l'application reste dans les mêmes
  couleurs — MP, 2026-11-22.
- [x] **Q6 — « Lancer à l'ouverture de session »** : seulement dans la Configuration, en
  tête de la page « Général », qui est la première page. Retiré du menu de l'icône —
  MP, 2026-11-22.
- [x] **Q7 — Conditions d'utilisation** : une bannière courte dans « À propos » (usage
  perso libre, en entreprise vérifier les conditions), avec un lien vers une section
  page « Utilisation en entreprise » (voir plus bas). Texte encore à faire évoluer —
  MP, 2026-11-22.
- [x] **Q8 bis — Bannière** : uniquement dans « À propos », pas sur la page « Général » —
  MP, 2026-11-22.
- [x] **Page « Utilisation en entreprise »** : les conditions sont dans
  `UTILISATION_EN_ENTREPRISE.md`, à la racine du dépôt, et non dans le README, pour
  pouvoir les faire évoluer petit à petit. La bannière et le README y renvoient — MP,
  2026-11-22.
- [x] **Q9 — Bannière** : le texte de la maquette du §9 est validé — MP, 2026-11-22.
- [x] **Accès aux conditions** : la bannière de « À propos » et le pied de page du bilan
  renvoient tous deux vers `UTILISATION_EN_ENTREPRISE.md` — MP, 2026-11-22.
- [x] **Q8 — Diffusion** : README (b), via un lien vers la page « Utilisation en entreprise ». Pas de fenêtre au premier lancement (a), pas
  d'alerte « partage réseau » (c) — MP, 2026-11-22.
- [x] **Bouton rapide depuis Clients et projets** : « ⚡ Créer un bouton rapide » sur la
  sélection, qui ouvre la page Boutons rapides pour finir le réglage — demande MP,
  2026-11-22.
- [x] **Format du fichier : TOML conservé, pas de JSON** (question MP). Raisons :
  - le TOML accepte les **commentaires**. Le fichier explique lui-même chaque réglage, et
    tomlkit garde ces commentaires et ceux de l'utilisateur à chaque écriture. Le JSON
    n'accepte pas de commentaires ;
  - le TOML est **plus facile à modifier à la main** : pas d'accolades à fermer, pas de
    guillemets sur les clés simples, pas de virgule finale interdite. C'est utile sans
    interface (accès à distance, poste sans zone de notification) et en dépannage ;
  - la fenêtre Configuration ne dépend pas du format, donc le JSON n'apporte rien de plus.
    En revanche, passer au JSON changerait le format, ce qui demande un ADR et une
    conversion des fichiers existants sur chaque PC ;
  - le JSON reste le bon choix là où c'est un programme qui lit, pas une personne : le
    journal de suivi `pointeuse_suivi.jsonl` et les données du bilan.

---

## Notes

- Maquettes ASCII ci-dessus. Une maquette PNG pourra être ajoutée à `docs/maquettes/`
  après validation des questions ouvertes.
