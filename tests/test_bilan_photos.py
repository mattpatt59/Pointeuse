"""Photos dans le bilan (CDC suivi_photos.md, ADR 006) : lecture du pointeuse_photos.jsonl
par lecteur/photos.js, exécuté par le moteur JavaScript de Qt.

Le jeu d'exemple est le même que pour photos.py (tests/test_photos.py) : les deux lectures
doivent rester identiques."""

import json

import pytest
from PySide6.QtCore import QCoreApplication
from PySide6.QtQml import QJSEngine

from pointeuse import settings
from pointeuse.bilan import DOSSIER_LECTEUR
from test_photos import AVERTISSEMENTS_EXEMPLE, EXEMPLE


@pytest.fixture(scope="module")
def moteur_js():
    app = QCoreApplication.instance() or QCoreApplication([])   # noqa: F841 — requis par QJSEngine
    moteur = QJSEngine()
    for nom in ("suivi.js", "photos.js"):
        resultat = moteur.evaluate((DOSSIER_LECTEUR / nom).read_text(encoding="utf-8"))
        assert not resultat.isError(), resultat.toString()
    return moteur


def evaluer(moteur_js, expression: str):
    resultat = moteur_js.evaluate(expression)
    assert not resultat.isError(), resultat.toString()
    return json.loads(resultat.toString())


def lire_exemple(moteur_js, apres: str):
    texte = json.dumps(EXEMPLE.read_text(encoding="utf-8"))
    return evaluer(moteur_js, f"(() => {{ const r = photosLire({texte}, 'PC1'); {apres} }})()")


def test_constantes_alignees_sur_settings():
    """« const » de haut niveau : visible seulement dans le script qui la déclare."""
    app = QCoreApplication.instance() or QCoreApplication([])   # noqa: F841
    moteur = QJSEngine()
    source = (DOSSIER_LECTEUR / "photos.js").read_text(encoding="utf-8")
    resultat = moteur.evaluate(source + "\nJSON.stringify(PHOTOS.versionLigne);")
    assert json.loads(resultat.toString()) == settings.VERSION_LIGNE_PHOTO


def test_lecture_exemple_commun(moteur_js):
    lu = lire_exemple(moteur_js, "return JSON.stringify({ n: r.photos.length, a: r.avertissements, "
                                 "poste: r.photos[0].poste, retiree: r.photos[5].retiree });")
    assert lu == {"n": 6, "a": AVERTISSEMENTS_EXEMPLE, "poste": "PC1", "retiree": False}


def test_retenues_comme_python(moteur_js):
    lu = lire_exemple(moteur_js, "return JSON.stringify(photosRetenues(r.photos).map("
                                 "p => photosLibelleDate(p.datePhoto) + ' ' + p.legende));")
    assert lu == ["06/12/2026 17:30 Bornier avant câblage", "07/12/2026 10:15 Capture du synoptique",
                  '08/12/2026 09:00 Banc monté "v2"']


def test_par_projet_dans_la_periode(moteur_js):
    lu = lire_exemple(moteur_js, "const g = photosParProjet(r.photos, new Date(2026, 11, 7), new Date(2026, 11, 8));"
                                 "return JSON.stringify([...g.entries()].map(([c, l]) => [c.split('\\u0001')[1], l.length]));")
    assert lu == [["Armoire ligne 2", 1], ["Banc de test", 1]]


@pytest.mark.parametrize("fichier, attendu", [
    ("2026-12/a.png", True), ("../a.png", False), ("/a.png", False), ("C:/a.png", False),
    ("a\\\\b.png", False), ("2026-12//a.png", False),
])
def test_chemin_valide(moteur_js, fichier, attendu):
    assert evaluer(moteur_js, f"JSON.stringify(photosCheminValide({json.dumps(fichier)}))") is attendu


def test_suivi_bilan_avec_photos(moteur_js):
    """Un projet qui n'a que des photos sur la plage a son bloc ; hors plage ou filtré : rien."""
    lu = lire_exemple(moteur_js, """
        const blocs = suiviBilan([], [], new Date(2026, 11, 7), new Date(2026, 11, 8), {
            photos: photosRetenues(r.photos), garder: client => client !== 'Beta Services' });
        return JSON.stringify(blocs.map(b => [b.projet, b.minutes, b.lignes.length, b.photos.map(p => p.legende)]));""")
    # Photo du 06/12 : hors plage ; Banc de test : client filtré.
    assert lu == [["Armoire ligne 2", 0, 0, ["Capture du synoptique"]]]
