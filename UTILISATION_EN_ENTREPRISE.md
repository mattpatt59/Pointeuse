# Utilisation en entreprise

La Pointeuse a été créée pour un usage personnel : suivre son propre temps par client
et par projet. C'est un logiciel libre ([licence MIT](LICENSE)) : chacun peut l'utiliser,
le modifier et le redistribuer.

## Usage personnel

Aucune donnée n'est transmise. Tout est enregistré sur votre poste, dans le dossier
`data/`, et dans le dossier de sauvegarde si vous en choisissez un. Si ce dossier est
sur un partage réseau, les personnes qui y ont accès peuvent lire vos pointages.

## En entreprise : renseignez-vous **avant**

Dans chaque pays, la loi encadre la surveillance des salariés. Si un employeur impose ou
déploie la Pointeuse, il devient responsable des données qu'elle enregistre.

Exemple en France :

- le **RGPD** s'applique : les pointages sont des données personnelles ;
- **chaque salarié doit être informé avant** la mise en place d'un dispositif qui
  recueille des informations sur lui
  ([Code du travail, art. L1222-4](https://www.legifrance.gouv.fr/codes/article_lc/LEGIARTI000006900861)) ;
- le **CSE doit être consulté** sur les moyens de contrôle de l'activité des salariés,
  avant leur mise en place
  ([Code du travail, art. L2312-38](https://www.legifrance.gouv.fr/codes/article_lc/LEGIARTI000035610275)) ;
- la **CNIL** publie des fiches sur le sujet :
  [le contrôle de l'activité des personnes employées](https://www.cnil.fr/fr/controle-de-lactivite-des-personnes-employees),
  [l'accès aux locaux et le contrôle des horaires](https://www.cnil.fr/fr/acces-locaux-controle-des-horaires-au-travail).

Cette page n'est pas un conseil juridique.

## Ce que le logiciel enregistre

- les pointages : client, projet, tâche, description, heures de début et de fin ;
- les notes de suivi des projets ;
- les photos ajoutées au suivi, **telles quelles** : une photo de téléphone garde ses
  métadonnées (EXIF), dont souvent la **position GPS** et le modèle de l'appareil. Les
  captures d'écran peuvent montrer d'autres fenêtres ouvertes ;
- si le journal est activé : démarrage et arrêt de la Pointeuse, veille, réveil,
  verrouillage et déverrouillage du poste. Le journal se désactive dans
  Configuration → Pause automatique (« Garder le journal des événements » à 0).

## Garantie

La Pointeuse est fournie « telle quelle », sans garantie (licence MIT). Elle n'a pas
été conçue comme un outil de contrôle du temps de travail.
