# Configuration

Une fenêtre regroupe tous les réglages de la Pointeuse. Elle s'ouvre par le menu de
l'icône → **Configuration…**, ou par le bouton **⚙** de l'en-tête du panneau.

- À gauche, le menu des pages. Elle s'ouvre toujours sur **Général**.
- Une page modifiée porte un **●** dans le menu.
- **OK** enregistre et ferme. **Appliquer** enregistre sans fermer. **Annuler** (ou ✕)
  ferme ; s'il y a des modifications, la fenêtre demande confirmation.
- Rien n'est écrit avant OK ou Appliquer. Si une valeur est refusée, la page concernée
  s'affiche, le champ est surligné en rouge, un message explique pourquoi, et **rien**
  n'est enregistré.
- Après l'enregistrement, le panneau, le suivi et la sauvegarde prennent les nouveaux
  réglages tout de suite, sans redémarrer.

La fenêtre écrit dans `pointeuse_config.toml`. Ce fichier reste modifiable à la main ;
ses commentaires sont conservés.

---

## Les pages

| Page | Contenu |
|---|---|
| **Général** | « Lancer la Pointeuse à l'ouverture de session » (grisé hors exécutable) ; vue Journée : montrer ou non le journal du poste |
| **Clients et projets** | Arbre client → projet, filtre, masquer, ajouter, renommer, supprimer ; tâches du projet ; statut de suivi ; ⚡ créer un bouton rapide |
| **Tâches communes** | Tâches proposées dans tous les projets |
| **Boutons rapides** | Les boutons de l'onglet Pointer (8 au plus), avec aperçu |
| **Pause automatique** | Fréquence de sauvegarde, détection de veille, absence longue, durée du journal (0 = pas de journal) |
| **Suivi** | Une note par jour ou par semaine ; rappel au Stop (voir [suivi_projets.md](suivi_projets.md)) |
| **Sauvegarde et plusieurs PC** | Dossier de sauvegarde, dossier externe, état de la sauvegarde, « Sauvegarder maintenant » (voir [multi_postes.md](multi_postes.md)) |
| **Fichiers** | Le dossier `data/` et chaque fichier (dont `pointeuse_photos.jsonl` et le dossier `photos/`), avec un bouton pour les ouvrir |
| **À propos** | Version, code source, licences, conditions d'utilisation en entreprise |

---

## Clients et projets

- **Afficher les masqués** montre aussi les clients et projets masqués, avec la mention
  « (masqué) ». Un projet terminé dans le suivi porte la mention « (terminé) ».
- **Visible dans les listes** : décochée, le client ou le projet disparaît des listes de
  pointage. L'historique n'est pas touché.
- **Renommer, supprimer** : seulement pour un client ou un projet **jamais pointé**
  (aucune ligne dans le CSV, aucune note de suivi). Un nom déjà pointé est grisé et le
  bouton **Supprimer** devient **Masquer** : on le masque et on en crée un nouveau.
  L'historique garde l'ancien nom ; le CSV, le suivi et les sauvegardes ne sont jamais
  réécrits.
- Un nom utilisé par un bouton rapide ne peut pas être supprimé : retirer d'abord le
  bouton. Un renommage est reporté sur les boutons rapides.
- Majuscules et espaces autour ne comptent pas pour repérer un doublon. `PAUSE` ne peut
  pas être un client, `visible` ne peut pas être un projet.
- **⚡ Créer un bouton rapide** : crée un bouton à partir du client, du projet et de la
  tâche sélectionnés, puis affiche la page Boutons rapides. Un bouton identique déjà
  présent est sélectionné au lieu d'être recréé.
- **Suivi…** ouvre la fenêtre Suivi des projets sur le projet choisi.

## Boutons rapides

- Le client est obligatoire ; une tâche demande un projet.
- Texte du bouton vide : le bouton affiche « client – projet – tâche ».
- L'aperçu montre les boutons tels qu'ils apparaîtront dans l'onglet Pointer.

## Sauvegarde et plusieurs PC

- Le dossier de sauvegarde ne peut pas être dans `data/`, ni être le dossier externe
  lui-même (il doit en être un sous-dossier).
- Le nom du dossier de sauvegarde est le nom du poste ; la page l'affiche, ainsi que les
  PC trouvés dans le dossier externe.
- Pour information : nombre de photos et taille du dossier `photos/`.

---

## Le fichier a été modifié à côté

Si `pointeuse_config.toml` a été modifié à la main pendant que la fenêtre était ouverte :

- sans modification en cours dans la fenêtre, elle reprend simplement le fichier ;
- sinon, elle demande : **Recharger** (vos changements sont perdus), **Écraser** (vos
  changements sont écrits par-dessus le fichier modifié ; les autres modifications à la
  main sont gardées) ou **Annuler**.

## Fichier de config illisible

La fenêtre s'ouvre en lecture seule, avec le message d'erreur et un bouton **Ouvrir la
config** pour corriger le fichier. OK et Appliquer sont grisés. Une fois le fichier
corrigé, rouvrir la Configuration.
