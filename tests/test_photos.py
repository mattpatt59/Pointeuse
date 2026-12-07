"""Photos des projets (CDC suivi_photos.md, ADR 006) : lecture et écriture de
pointeuse_photos.jsonl, dossier photos/. Le jeu d'exemple tests/donnees/photos_exemple.jsonl
est aussi lu par lecteur/photos.js (tests/test_bilan_photos.py) : mêmes résultats attendus."""

from datetime import date, datetime
from pathlib import Path

import pytest

from pointeuse import settings
from pointeuse.photos import (FormatRefuse, JournalPhotos, Photo, chemin_valide, format_image, ligne_json,
                              lire_contenu, nom_photo, photos_du_projet, photos_par_jour, photos_retenues)

EXEMPLE = Path(__file__).parent / "donnees" / "photos_exemple.jsonl"

PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 32
JPEG = b"\xff\xd8\xff\xe0" + b"\x00" * 32
GIF = b"GIF89a" + b"\x00" * 32
WEBP = b"RIFF\x24\x00\x00\x00WEBPVP8 " + b"\x00" * 32
HEIC = b"\x00\x00\x00\x18ftypheic" + b"\x00" * 32

AVERTISSEMENTS_EXEMPLE = [
    "ligne 6 : JSON invalide, ignorée",
    "ligne 7 : version de format inconnue : 2, ignorée",
    "ligne 8 : chemin de photo refusé : '../../secret.png', ignorée",
    "ligne 9 : date_photo illisible : '2026-12-7 12:00', ignorée",
    "ligne 10 : client ou projet vide, ignorée",
]


def photo(fichier="2026-12/a.png", date_photo="2026-12-07 10:00", legende="", retiree=False,
          projet="Armoire ligne 2", poste="", horodatage="2026-12-07 10:00:00"):
    return Photo(horodatage=datetime.fromisoformat(horodatage), fichier=fichier, client="Alpha Industrie",
                 projet=projet, date_photo=datetime.fromisoformat(date_photo), legende=legende,
                 retiree=retiree, poste=poste)


# ─── Format des images ───────────────────────────────────────────────────────

@pytest.mark.parametrize("donnees, extension", [(PNG, "png"), (JPEG, "jpg"), (GIF, "gif"), (WEBP, "webp")])
def test_format_detecte_par_le_contenu(donnees, extension):
    assert format_image(donnees) == extension


def test_heic_refuse_avec_conseil():
    with pytest.raises(FormatRefuse, match="HEIC.*JPEG"):
        format_image(HEIC)


@pytest.mark.parametrize("donnees", [b"", b"%PDF-1.7 ...", b"BM" + b"\x00" * 40])
def test_autres_formats_refuses(donnees):
    with pytest.raises(FormatRefuse, match="non pris en charge"):
        format_image(donnees)


def test_nom_photo_mois_date_empreinte():
    nom = nom_photo(datetime(2026, 12, 7, 10, 15, 30), PNG, "png")
    assert nom.startswith("2026-12/20261207-101530_")
    assert nom.endswith(".png")
    assert len(nom.split("_")[1]) == settings.LONGUEUR_EMPREINTE_PHOTO + len(".png")


@pytest.mark.parametrize("fichier, attendu", [
    ("2026-12/a.png", True), ("a.png", True),
    ("", False), ("/etc/a.png", False), ("../a.png", False), ("2026-12/../../a.png", False),
    ("2026-12//a.png", False), ("./a.png", False), ("C:/a.png", False), ("2026-12\\a.png", False),
])
def test_chemin_valide(fichier, attendu):
    assert chemin_valide(fichier) is attendu


# ─── Lecture ─────────────────────────────────────────────────────────────────

def test_lecture_exemple_commun():
    photos, avertissements = lire_contenu(EXEMPLE.read_bytes())
    assert avertissements == AVERTISSEMENTS_EXEMPLE
    assert len(photos) == 6
    assert photos[-1].retiree is False          # champ absent : non retirée
    assert photos[-1].legende == 'Banc monté "v2"'


def test_retenues_derniere_ligne_par_fichier_sans_retirees():
    photos, _ = lire_contenu(EXEMPLE.read_bytes())
    retenues = photos_retenues(photos)
    assert [(p.date_photo.strftime("%Y-%m-%d %H:%M"), p.legende) for p in retenues] == [
        ("2026-12-06 17:30", "Bornier avant câblage"),     # date corrigée : passe en tête
        ("2026-12-07 10:15", "Capture du synoptique"),
        ("2026-12-08 09:00", 'Banc monté "v2"'),
    ]


def test_retenues_par_poste():
    """Même nom de fichier sur deux postes : deux photos distinctes."""
    a = photo(poste="PC1")
    b = photo(poste="PC2", legende="autre")
    assert len(photos_retenues([a, b])) == 2


def test_photos_du_projet_et_par_jour():
    photos, _ = lire_contenu(EXEMPLE.read_bytes())
    du_7 = photos_du_projet(photos, "Alpha Industrie", "Armoire ligne 2", date(2026, 12, 7), date(2026, 12, 7))
    assert [p.legende for p in du_7] == ["Capture du synoptique"]
    assert photos_par_jour(photos, "Alpha Industrie", "Armoire ligne 2") == {
        date(2026, 12, 6): 1, date(2026, 12, 7): 1}


def test_bom_tolere():
    photos, avertissements = lire_contenu(b"\xef\xbb\xbf" + ligne_json(photo()).encode() + b"\n")
    assert len(photos) == 1 and avertissements == []


# ─── Écriture ────────────────────────────────────────────────────────────────

def test_ligne_json_ordre_des_champs_et_legende_sur_une_ligne():
    ligne = ligne_json(photo(legende="deux\nlignes\tici"))
    assert ligne == ('{"v": 1, "horodatage": "2026-12-07 10:00:00", "fichier": "2026-12/a.png", '
                     '"client": "Alpha Industrie", "projet": "Armoire ligne 2", '
                     '"date_photo": "2026-12-07 10:00", "legende": "deux lignes ici", "retiree": false}')


def test_ecriture_image_puis_ligne_relue(tmp_path):
    journal = JournalPhotos(tmp_path)
    assert journal.lire() == ([], [])
    relatif = journal.enregistrer_image(JPEG, datetime(2026, 12, 7, 10, 15, 30))
    assert journal.chemin_image(relatif).read_bytes() == JPEG        # original conservé
    assert not list(journal.dossier.rglob("*" + settings.SUFFIXE_COPIE_TEMPORAIRE))
    journal.ajouter(photo(fichier=relatif, legende="Bornier"))
    journal.ajouter(photo(fichier=relatif, legende="Bornier", retiree=True))
    photos, avertissements = journal.lire()
    assert avertissements == [] and len(photos) == 2
    assert photos_retenues(photos) == []


def test_meme_image_meme_seconde_pas_reecrite(tmp_path):
    journal = JournalPhotos(tmp_path)
    moment = datetime(2026, 12, 7, 10, 15, 30)
    premier = journal.enregistrer_image(PNG, moment)
    assert journal.enregistrer_image(PNG, moment) == premier
    assert len(list(journal.dossier.rglob("*.png"))) == 1


def test_format_refuse_rien_ecrit(tmp_path):
    journal = JournalPhotos(tmp_path)
    with pytest.raises(FormatRefuse):
        journal.enregistrer_image(HEIC, datetime(2026, 12, 7))
    assert not journal.dossier.exists()


def test_ligne_invalide_refusee_a_l_ecriture(tmp_path):
    journal = JournalPhotos(tmp_path)
    with pytest.raises(ValueError):
        journal.ajouter(photo(fichier="../a.png"))
    with pytest.raises(ValueError):
        journal.ajouter(photo(projet=" "))
    assert not journal.chemin.exists()
