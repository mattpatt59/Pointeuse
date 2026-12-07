"""Fenêtre « Configuration » (CDC configuration.md), sans écran : plateforme Qt « offscreen »."""

import os
import shutil
from datetime import datetime
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication, QMessageBox  # noqa: E402

from pointeuse import __version__, settings  # noqa: E402
from pointeuse.config import Config, Raccourci  # noqa: E402
from pointeuse.fenetre_config import ANNULER, ECRASER, RECHARGER, FenetreConfig  # noqa: E402
from pointeuse.journal import Journal, Ligne  # noqa: E402
from pointeuse.moteur import Moteur  # noqa: E402
from pointeuse.panneau import bouton_raccourci  # noqa: E402
from pointeuse.pages_config.base import Contexte  # noqa: E402
from pointeuse.suivi import JournalSuivi, NoteSuivi  # noqa: E402

EXEMPLE = Path(__file__).resolve().parents[1] / "docs" / "exemples" / "pointeuse_config.toml"
ALPHA = "Alpha Industrie"
BETA = "Bêta Automatismes"


@pytest.fixture(scope="module")
def qapp():
    return QApplication.instance() or QApplication([])


@pytest.fixture
def data(tmp_path):
    dossier = tmp_path / "data"
    dossier.mkdir()
    shutil.copy(EXEMPLE, dossier / settings.NOM_FICHIER_CONFIG)
    return dossier


@pytest.fixture
def moteur(data):
    return Moteur(Config(data / settings.NOM_FICHIER_CONFIG), Journal(data / settings.NOM_FICHIER_CSV),
                  data / settings.NOM_FICHIER_EN_COURS, lambda: datetime(2026, 11, 22, 10, 0))


@pytest.fixture
def fenetre(qapp, moteur, data, tmp_path):
    f = FenetreConfig(Contexte(moteur, JournalSuivi(data / settings.NOM_FICHIER_SUIVI), None, tmp_path))
    f.ouvrir()
    yield f
    f.charger()   # plus de modification en cours : fermeture sans question
    f.hide()
    f.deleteLater()


def texte_config(data) -> str:
    return (data / settings.NOM_FICHIER_CONFIG).read_text(encoding="utf-8")


def libelles_menu(fenetre) -> list[str]:
    return [fenetre.menu.item(rang).text() for rang in range(fenetre.menu.count())]


def pointer(moteur, client, projet):
    moteur.journal.ajouter([Ligne(datetime(2026, 11, 20, 9, 0), datetime(2026, 11, 20, 10, 0), client, projet)])


# ─── Fenêtre ─────────────────────────────────────────────────────────────────

def test_ouverture_sur_general_sans_modification(fenetre):
    titres = [page.titre for page in fenetre.pages]
    assert titres == ["Général", "Clients et projets", "Tâches communes", "Boutons rapides", "Pause automatique",
                      "Suivi", "Sauvegarde et plusieurs PC", "Fichiers", "À propos"]
    assert fenetre.menu.currentRow() == 0
    assert fenetre.titre.text() == "Général"
    assert fenetre.pages_modifiees() == []
    assert not any(settings.MARQUE_PAGE_MODIFIEE in texte for texte in libelles_menu(fenetre))


def test_rouvrir_revient_sur_general(fenetre):
    fenetre.afficher_page(fenetre.pause)
    fenetre.hide()
    fenetre.ouvrir()
    assert fenetre.menu.currentRow() == 0


def test_page_modifiee_marquee_puis_enregistree(fenetre, data):
    avant = texte_config(data)
    enregistrements = []
    fenetre.enregistree.connect(lambda: enregistrements.append(True))
    fenetre.pause.champs["sauvegarde_min"].setValue(10)
    assert fenetre.pages_modifiees() == [fenetre.pause]
    assert libelles_menu(fenetre)[4].endswith(settings.MARQUE_PAGE_MODIFIEE)
    assert texte_config(data) == avant   # rien d'écrit avant Appliquer

    assert fenetre.enregistrer()
    texte = texte_config(data)
    assert "sauvegarde_min = 10" in texte
    assert "# fréquence de sauvegarde de la ligne en cours" in texte   # commentaire conservé
    assert fenetre.pages_modifiees() == []
    assert enregistrements == [True]
    assert not libelles_menu(fenetre)[4].endswith(settings.MARQUE_PAGE_MODIFIEE)


def test_ok_enregistre_et_ferme(fenetre, data):
    fenetre.suivi.semaine.setChecked(True)
    fenetre.bouton_ok.click()
    assert not fenetre.isVisible()
    assert 'periode_note = "semaine"' in texte_config(data)


def test_fermer_avec_modifications_demande_confirmation(fenetre, monkeypatch):
    fenetre.general.afficher_journal.setChecked(False)
    monkeypatch.setattr(QMessageBox, "question", lambda *args: QMessageBox.No)
    fenetre.close()
    assert fenetre.isVisible()
    monkeypatch.setattr(QMessageBox, "question", lambda *args: QMessageBox.Yes)
    fenetre.close()
    assert not fenetre.isVisible()


def test_valeur_refusee_rien_n_est_ecrit(fenetre, data):
    avant = texte_config(data)
    fenetre.pause.champs["sauvegarde_min"].setValue(7)
    fenetre.taches.liste.remplir(["réunion", "Réunion"])
    fenetre.taches.liste.modifiee.emit()
    assert not fenetre.enregistrer()
    assert texte_config(data) == avant
    assert fenetre.pile.currentWidget() is fenetre.taches
    assert fenetre.taches.liste.liste.property("erreur") is True
    assert "en double" in fenetre.alerte.text()


def test_general_afficher_journal(fenetre, moteur):
    fenetre.general.afficher_journal.setChecked(False)
    assert fenetre.enregistrer()
    assert moteur.config.reglage("afficher_journal") is False


def test_demarrage_grise_en_developpement(fenetre):
    assert not fenetre.general.demarrage.isEnabled()
    assert not fenetre.general.aide_demarrage.isHidden()


# ─── Conflit, config illisible ───────────────────────────────────────────────

def modifier_a_la_main(data, ancien: str, nouveau: str) -> None:
    chemin = data / settings.NOM_FICHIER_CONFIG
    texte = chemin.read_text(encoding="utf-8").replace(ancien, nouveau)
    chemin.write_text(texte, encoding="utf-8")


def test_fichier_modifie_a_cote_sans_saisie_recharge(fenetre, data):
    modifier_a_la_main(data, "absence_longue_h = 4 ", "absence_longue_h = 12")
    assert fenetre.enregistrer()
    assert fenetre.pause.champs["absence_longue_h"].value() == 12


@pytest.mark.parametrize("reponse", [RECHARGER, ECRASER, ANNULER])
def test_fichier_modifie_a_cote_pendant_la_saisie(fenetre, data, monkeypatch, reponse):
    fenetre.pause.champs["sauvegarde_min"].setValue(9)
    modifier_a_la_main(data, "absence_longue_h = 4 ", "absence_longue_h = 12")
    monkeypatch.setattr(fenetre, "demander_conflit", lambda: reponse)
    resultat = fenetre.enregistrer()
    texte = texte_config(data)
    assert "absence_longue_h = 12" in texte   # la modification à la main n'est jamais perdue
    if reponse == ECRASER:
        assert resultat and "sauvegarde_min = 9" in texte
    else:
        assert not resultat and "sauvegarde_min = 9" not in texte
    if reponse == RECHARGER:
        assert fenetre.pause.champs["sauvegarde_min"].value() == 5


def test_config_illisible_lecture_seule(qapp, fenetre, data):
    modifier_a_la_main(data, "[reglages]", "[reglages")
    fenetre.hide()
    fenetre.ouvrir()
    assert fenetre.en_lecture_seule
    assert not fenetre.bouton_ok.isEnabled() and not fenetre.bouton_appliquer.isEnabled()
    assert not fenetre.alerte.isHidden() and "illisible" in fenetre.alerte.text()
    assert not fenetre.bouton_ouvrir_config.isHidden()
    assert not fenetre.pause.isEnabled()
    assert fenetre.fichiers.isEnabled()   # les fichiers restent accessibles pour corriger
    assert not fenetre.enregistrer()
    modifier_a_la_main(data, "[reglages", "[reglages]")


# ─── Tâches communes, boutons rapides ────────────────────────────────────────

def test_taches_communes(fenetre, moteur):
    fenetre.taches.liste.remplir(["réunion", "  veille  "])
    fenetre.taches.liste.modifiee.emit()
    assert fenetre.enregistrer()
    assert moteur.config.taches_communes() == ["réunion", "veille"]


def test_boutons_rapides_ajout_et_apercu(fenetre, moteur):
    page = fenetre.boutons
    page.ajouter()
    page.formulaire.client.setCurrentText(ALPHA)
    page.formulaire.projet.setCurrentText("Armoire ligne 2")
    page.formulaire.tache.setCurrentText("câblage")
    assert page.nom.placeholderText() == f"{ALPHA} – Armoire ligne 2 – câblage"
    page.nom.setText("Câblage Alpha")
    assert len(page._boutons_apercu) == 1
    # Texte coupé « … » selon la police du système (plus large sous Windows) : même coupe que le panneau.
    assert page._boutons_apercu[0].text() == bouton_raccourci(Raccourci(nom="Câblage Alpha", client=ALPHA,
                                                                         projet="Armoire ligne 2", tache="câblage")).text()
    assert "Câblage Alpha".startswith(page._boutons_apercu[0].text().removesuffix("…"))
    assert page.compteur.text() == f"1 / {settings.NOMBRE_MAX_RACCOURCIS}"
    assert fenetre.enregistrer()
    assert moteur.config.raccourcis() == [Raccourci(client=ALPHA, projet="Armoire ligne 2", tache="câblage",
                                                    nom="Câblage Alpha")]


def test_boutons_rapides_tache_sans_projet_refusee(fenetre, data):
    avant = texte_config(data)
    page = fenetre.boutons
    page.ajouter()
    page.formulaire.client.setCurrentText("Nouveau client")
    page.formulaire.projet.setCurrentText("")
    page.formulaire.tache.setCurrentText("dev")
    assert not fenetre.enregistrer()
    assert "pas de tâche sans projet" in fenetre.alerte.text()
    assert texte_config(data) == avant


def test_boutons_rapides_huit_au_plus(fenetre):
    page = fenetre.boutons
    for _ in range(settings.NOMBRE_MAX_RACCOURCIS + 2):
        page.ajouter()
    assert len(page.boutons) == settings.NOMBRE_MAX_RACCOURCIS
    assert not page.bouton_ajouter.isEnabled()


# ─── Clients et projets ──────────────────────────────────────────────────────

def selectionner(page, client, projet=None):
    for rang_client, edite in enumerate(page.clients):
        if edite.nom == client:
            rang_projet = -1
            if projet is not None:
                rang_projet = [p.nom for p in edite.projets].index(projet)
            page._remplir_arbre(selection=(rang_client, rang_projet))
            return
    raise AssertionError(client)


def test_clients_masquer_un_projet(fenetre, moteur):
    page = fenetre.clients
    selectionner(page, BETA, "Firmware passerelle")
    page.visible.setChecked(False)
    assert fenetre.pages_modifiees() == [page]
    assert fenetre.enregistrer()
    assert moteur.config.projets(BETA) == ["Carte capteur v2"]
    assert "Firmware passerelle" in moteur.config.projets(BETA, inclure_masques=True)


def test_clients_masques_caches_dans_l_arbre(fenetre):
    page = fenetre.clients
    textes = [page.arbre.topLevelItem(0).child(i).text(0) for i in range(page.arbre.topLevelItem(0).childCount())]
    assert textes == ["Armoire ligne 2"]
    page.afficher_masques.setChecked(True)
    textes = [page.arbre.topLevelItem(0).child(i).text(0) for i in range(page.arbre.topLevelItem(0).childCount())]
    assert textes == ["Armoire ligne 2", "Rétrofit presse   (masqué)"]


def test_clients_filtre(fenetre):
    page = fenetre.clients
    page.filtre.setText("capteur")
    # L'élément sélectionné (Alpha, premier client) reste affiché : le détail ne perd pas sa cible
    textes = {page.arbre.topLevelItem(i).text(0): page.arbre.topLevelItem(i).childCount()
              for i in range(page.arbre.topLevelItemCount())}
    assert textes == {ALPHA: 0, BETA: 1}


def test_clients_ajouter_client_et_projet(fenetre, moteur):
    page = fenetre.clients
    page.ajouter_client()
    page.nom.setText("Delta Test")
    page.nom.textEdited.emit("Delta Test")
    page.ajouter_projet()
    page.nom.textEdited.emit("Projet test")
    page.taches.remplir(["étude"])
    page.taches.modifiee.emit()
    assert fenetre.enregistrer()
    assert "Delta Test" in moteur.config.clients()
    assert moteur.config.projets("Delta Test") == ["Projet test"]
    assert moteur.config.taches_projet("Delta Test", "Projet test") == ["étude"]


def test_clients_renommer_jamais_pointe(fenetre, moteur):
    page = fenetre.clients
    selectionner(page, "Gamma Énergie", "Supervision serres")
    assert page.nom.isEnabled()
    page.nom.textEdited.emit("Supervision serres v2")
    assert fenetre.enregistrer()
    assert moteur.config.projets("Gamma Énergie") == ["Supervision serres v2"]
    assert moteur.config.taches_projet("Gamma Énergie", "Supervision serres v2") == [
        "interface web", "base de données", "déploiement"]


def test_clients_deja_pointe_ni_renomme_ni_supprime(qapp, moteur, data, tmp_path):
    pointer(moteur, ALPHA, "Armoire ligne 2")
    f = FenetreConfig(Contexte(moteur, None, None, tmp_path))
    f.ouvrir()
    page = f.clients
    selectionner(page, ALPHA, "Armoire ligne 2")
    assert not page.nom.isEnabled()
    assert "Déjà pointé" in page.nom.toolTip()
    assert page.bouton_supprimer.text() == "Masquer"
    page.supprimer_ou_masquer()
    assert f.enregistrer()
    assert "Armoire ligne 2" in moteur.config.projets(ALPHA, inclure_masques=True)
    assert "Armoire ligne 2" not in moteur.config.projets(ALPHA)
    f.hide()
    f.deleteLater()


def test_clients_note_de_suivi_compte_comme_pointe(qapp, moteur, data, tmp_path):
    journal_suivi = JournalSuivi(data / settings.NOM_FICHIER_SUIVI)
    journal_suivi.ajouter(NoteSuivi(datetime(2026, 11, 20, 9, 0), "2026-11-20", "Gamma Énergie",
                                    "Supervision serres", settings.STATUT_TERMINE, 1, "fini"))
    f = FenetreConfig(Contexte(moteur, journal_suivi, None, tmp_path))
    f.ouvrir()
    page = f.clients
    selectionner(page, "Gamma Énergie", "Supervision serres")
    assert not page.nom.isEnabled()
    assert "(terminé)" in page.arbre.currentItem().text(0)
    assert "priorité 1" in page.suivi.text()
    f.hide()
    f.deleteLater()


def test_clients_supprimer_jamais_pointe(fenetre, moteur):
    page = fenetre.clients
    selectionner(page, BETA, "Firmware passerelle")
    assert page.bouton_supprimer.text() == "Supprimer"
    page.supprimer_ou_masquer()
    selectionner(page, "Gamma Énergie")
    page.supprimer_ou_masquer()
    assert fenetre.enregistrer()
    assert moteur.config.projets(BETA, inclure_masques=True) == ["Carte capteur v2"]
    assert "Gamma Énergie" not in moteur.config.clients(inclure_masques=True)


def test_clients_nom_en_double_refuse(fenetre, data):
    avant = texte_config(data)
    page = fenetre.clients
    selectionner(page, "Gamma Énergie")
    page.nom.textEdited.emit("bêta automatismes")
    assert not fenetre.enregistrer()
    assert "existe déjà" in fenetre.alerte.text()
    assert page.nom.property("erreur") is True
    assert texte_config(data) == avant


def test_bouton_rapide_depuis_clients(fenetre, moteur):
    page = fenetre.clients
    selectionner(page, BETA, "Carte capteur v2")
    page.taches.liste.setCurrentRow(1)
    page.bouton_rapide.click()
    assert fenetre.pile.currentWidget() is fenetre.boutons
    assert fenetre.boutons.boutons == [Raccourci(client=BETA, projet="Carte capteur v2", tache="routage")]
    # Déjà présent : sélectionné, pas de doublon
    fenetre.afficher_page(page)
    page.bouton_rapide.click()
    assert len(fenetre.boutons.boutons) == 1
    assert fenetre.enregistrer()
    assert moteur.config.raccourcis()[0].tache == "routage"


def test_renommage_suivi_par_les_boutons_rapides(fenetre, moteur):
    fenetre.boutons.ajouter_ou_selectionner(Raccourci(client="Gamma Énergie", projet="Supervision serres"))
    page = fenetre.clients
    selectionner(page, "Gamma Énergie")
    page.nom.textEdited.emit("Gamma Renouvelable")
    selectionner(page, "Gamma Renouvelable", "Supervision serres")
    page.nom.textEdited.emit("Serres 2")
    assert fenetre.enregistrer()
    assert moteur.config.raccourcis() == [Raccourci(client="Gamma Renouvelable", projet="Serres 2")]


def test_supprimer_refuse_si_bouton_rapide(fenetre, monkeypatch):
    messages = []
    monkeypatch.setattr(QMessageBox, "information", lambda *args: messages.append(args[2]))
    fenetre.boutons.ajouter_ou_selectionner(Raccourci(client="Gamma Énergie"))
    page = fenetre.clients
    selectionner(page, "Gamma Énergie")
    page.supprimer_ou_masquer()
    assert messages and "bouton rapide" in messages[0]
    assert not page.clients[2].supprime


# ─── Sauvegarde ──────────────────────────────────────────────────────────────

def test_sauvegarde_dans_data_refusee(fenetre, data):
    fenetre.sauvegarde.sauvegarde.setText(str(data / "copie"))
    assert not fenetre.enregistrer()
    assert fenetre.pile.currentWidget() is fenetre.sauvegarde
    assert fenetre.sauvegarde.sauvegarde.property("erreur") is True


def test_sauvegarde_egale_au_dossier_externe_refusee(fenetre, tmp_path):
    fenetre.sauvegarde.sauvegarde.setText(str(tmp_path / "Z"))
    fenetre.sauvegarde.externe.setText(str(tmp_path / "Z"))
    assert not fenetre.enregistrer()
    assert "sous-dossier" in fenetre.alerte.text()


def test_sauvegarde_enregistree_et_postes(fenetre, moteur, tmp_path):
    (tmp_path / "Z" / "atelier").mkdir(parents=True)
    fenetre.sauvegarde.externe.setText(str(tmp_path / "Z"))
    fenetre.sauvegarde.sauvegarde.setText(str(tmp_path / "Z" / "bureau"))
    assert "« bureau »" in fenetre.sauvegarde.nom_poste.text()
    assert "atelier" in fenetre.sauvegarde.postes.text()
    assert fenetre.enregistrer()
    assert moteur.config.reglage_donnees("dossier_de_sauvegarde") == str(tmp_path / "Z" / "bureau")


# ─── Fichiers, À propos ──────────────────────────────────────────────────────

def test_page_fichiers(fenetre, data):
    assert fenetre.fichiers.chemin_donnees.text() == str(data)
    assert set(fenetre.fichiers.boutons) == {"dossier", settings.NOM_FICHIER_CSV, settings.NOM_FICHIER_CONFIG,
                                             settings.NOM_FICHIER_EVENEMENTS, settings.NOM_FICHIER_SUIVI,
                                             settings.NOM_FICHIER_PHOTOS, settings.NOM_DOSSIER_PHOTOS}


def test_sauvegarde_nombre_et_taille_des_photos(fenetre, data):
    assert fenetre.sauvegarde.photos.text() == "Photos : aucune pour l'instant."
    dossier = data / settings.NOM_DOSSIER_PHOTOS / "2026-12"
    dossier.mkdir(parents=True)
    (dossier / "a.png").write_bytes(b"x" * 1024 * 1024)
    (dossier / "b.jpg").write_bytes(b"x" * 512 * 1024)
    (dossier / ("c.png" + settings.SUFFIXE_COPIE_TEMPORAIRE)).write_bytes(b"x" * 4096)   # ignoré
    fenetre.sauvegarde.charger()
    assert fenetre.sauvegarde.photos.text() == "Photos : 2 image(s), 1,5 Mo (seules les nouvelles sont recopiées)."


def test_page_a_propos(fenetre):
    page = fenetre.a_propos
    texte = " ".join(bloc.text() for bloc in page.blocs)
    assert f'href="{settings.URL_DEPOT}"' in texte
    assert f'href="{settings.URL_SITE_SOCIETE}"' in texte
    assert __version__ in texte
    assert all(bloc.openExternalLinks() for bloc in page.blocs)
    assert page.logo.pixmap() is not None and not page.logo.pixmap().isNull()
    assert page.conditions.objectName() == "info"
    assert f'href="{settings.URL_CONDITIONS}"' in page.conditions.text()
    assert "Usage personnel : libre." in page.conditions.text()


# ─── Application ─────────────────────────────────────────────────────────────

def test_menu_de_l_icone_et_bouton_engrenage(qapp, moteur):
    from pointeuse.application import Application
    application = Application(qapp, moteur)
    libelles = [action.text() for action in application.menu.actions() if not action.isSeparator()]
    assert libelles == ["Ouvrir", "Suivi des projets…", "Bilan", "Configuration…", "Quitter"]
    application.panneau.bouton_config.click()
    assert application.config.isVisible()
    assert application.config.menu.currentRow() == 0
    application.config.pause.champs["sauvegarde_min"].setValue(11)
    application.config.bouton_ok.click()
    assert moteur.config.reglage("sauvegarde_min") == 11
    application.config.deleteLater()
