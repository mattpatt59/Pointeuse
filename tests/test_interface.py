"""Tests de l'interface (CDC étape 4), sans écran : plateforme Qt « offscreen »."""

import os
import shutil
from datetime import datetime
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication, QDialog  # noqa: E402

from pointeuse.affichage import duree_texte, texte_info_bulle, texte_statut, version_courte  # noqa: E402
from pointeuse.config import Config  # noqa: E402
from pointeuse.dialogue_absence import DialogueAbsence  # noqa: E402
from pointeuse.evenements import ARRET, DEMARRAGE, DEVERROUILLAGE, VERROUILLAGE, JournalEvenements  # noqa: E402
from pointeuse.journal import Journal  # noqa: E402
from pointeuse.moteur import Absence, LigneOuverte, Moteur  # noqa: E402
from pointeuse.panneau import Panneau  # noqa: E402

EXEMPLE = Path(__file__).resolve().parents[1] / "docs" / "exemples" / "pointeuse_config.toml"


@pytest.fixture(scope="module")
def qapp():
    return QApplication.instance() or QApplication([])


@pytest.fixture
def horloge():
    return {"t": datetime(2026, 11, 17, 9, 0)}


@pytest.fixture
def moteur(tmp_path, horloge):
    shutil.copy(EXEMPLE, tmp_path / "pointeuse_config.toml")
    return Moteur(Config(tmp_path / "pointeuse_config.toml"), Journal(tmp_path / "pointeuse.csv"),
                  tmp_path / "pointeuse_en_cours.json", lambda: horloge["t"])


@pytest.fixture
def pointer(qapp, moteur, horloge):
    panneau = Panneau(moteur, horloge=lambda: horloge["t"])
    yield panneau.pointer   # garder le panneau vivant : sinon Qt détruit l'onglet
    panneau.deleteLater()


# ─── Textes ──────────────────────────────────────────────────────────────────

@pytest.mark.parametrize("minutes, texte", [(0, "0 h 00"), (5, "0 h 05"), (65, "1 h 05"), (-3, "0 h 00")])
def test_duree_texte(minutes, texte):
    assert duree_texte(minutes) == texte


def test_textes_statut_et_info_bulle():
    maintenant = datetime(2026, 11, 17, 11, 17)
    tache = LigneOuverte(datetime(2026, 11, 17, 10, 12), "A", "X", "cdc")
    pause = LigneOuverte(datetime(2026, 11, 17, 11, 0), "PAUSE")
    assert texte_statut(None, maintenant) == "Aucune tâche en cours"
    assert texte_statut(tache, maintenant) == "En cours depuis 10:12"
    assert texte_info_bulle(tache, maintenant) == "A / X / cdc — depuis 10:12 (1 h 05)"
    assert texte_info_bulle(pause, maintenant) == "En pause depuis 11:00 (0 h 17)"
    assert "2 ligne(s) en attente" in texte_info_bulle(None, maintenant, 2)


# ─── Formulaire ──────────────────────────────────────────────────────────────

def test_projets_filtres_par_client(pointer):
    formulaire = pointer.formulaire
    formulaire.client.setCurrentText("Bêta Automatismes")
    projets = [formulaire.projet.itemText(i) for i in range(formulaire.projet.count())]
    assert projets == ["Carte capteur v2", "Firmware passerelle"]
    assert formulaire.projet.currentText() == "Carte capteur v2"


def test_taches_du_projet_puis_communes(pointer):
    formulaire = pointer.formulaire
    formulaire.client.setCurrentText("Gamma Énergie")
    taches = [formulaire.tache.itemText(i) for i in range(formulaire.tache.count())]
    assert taches == ["interface web", "base de données", "déploiement", "",
                      "réunion", "administratif", "support téléphone"]
    assert formulaire.tache.currentText() == ""   # la tâche reste facultative


def test_projets_masques_sur_demande(pointer):
    formulaire = pointer.formulaire
    formulaire.client.setCurrentText("Alpha Industrie")
    assert formulaire.projet.count() == 1
    pointer.masques.setChecked(True)
    assert formulaire.projet.count() == 2


# ─── Onglet « Pointer » ──────────────────────────────────────────────────────

def test_pointer_un_projet_masque(pointer, moteur):
    """Projet masqué tapé à la main : le temps est imputé, il reste hors de la liste et affiché."""
    pointer.formulaire.remplir("Alpha Industrie", "Rétrofit presse", "doc")
    pointer.demarrer()
    assert moteur.ligne_ouverte.projet == "Rétrofit presse"
    formulaire = pointer.formulaire
    projets = [formulaire.projet.itemText(i) for i in range(formulaire.projet.count())]
    assert projets == ["Armoire ligne 2"]
    assert formulaire.projet.currentText() == "Rétrofit presse"
    formulaire.recharger()   # rechargement périodique de la config
    assert formulaire.projet.currentText() == "Rétrofit presse"


def test_demarrer_pause_reprendre(pointer, moteur, horloge):
    pointer.formulaire.remplir("Alpha Industrie", "Armoire ligne 2", "câblage", "bornier")
    pointer.demarrer()
    assert moteur.ligne_ouverte.tache == "câblage"
    assert pointer.bouton_pause.text().endswith("Pause")

    horloge["t"] = datetime(2026, 11, 17, 10, 0)
    pointer.pause_ou_reprendre()
    assert moteur.en_pause
    assert pointer.bouton_pause.text().endswith("Reprendre")

    horloge["t"] = datetime(2026, 11, 17, 10, 10)
    pointer.pause_ou_reprendre()
    assert moteur.ligne_ouverte.client == "Alpha Industrie"
    assert len(moteur.journal.lire()) == 2


def test_nouveau_client_saisi_ajoute_aux_listes(pointer, moteur):
    pointer.formulaire.remplir("Delta Services", "Audit", "visite")
    pointer.demarrer()
    clients = [pointer.formulaire.client.itemText(i) for i in range(pointer.formulaire.client.count())]
    assert "Delta Services" in clients


def test_textes_statut_repas():
    repas = LigneOuverte(datetime(2026, 11, 17, 12, 0), "PAUSE", description="Repas")
    assert texte_statut(repas, datetime(2026, 11, 17, 12, 30)) == "En pause (Repas) depuis 12:00"
    assert texte_info_bulle(repas, datetime(2026, 11, 17, 12, 30)) == "En pause (Repas) depuis 12:00 (0 h 30)"


def test_modifier_la_description_en_cours(pointer, moteur):
    pointer.formulaire.remplir("Alpha Industrie", "Armoire ligne 2")
    pointer.demarrer()
    pointer.formulaire.description.setText("nouvelle")
    pointer._description_modifiee()
    assert moteur.ligne_ouverte.description == "nouvelle"


def test_alerte_si_csv_bloque(pointer, moteur, horloge, tmp_path):
    pointer.formulaire.remplir("Alpha Industrie", "Armoire ligne 2")
    pointer.demarrer()
    moteur.journal.chemin.unlink(missing_ok=True)
    moteur.journal.chemin.mkdir()   # un dossier à la place du CSV : écriture impossible
    horloge["t"] = datetime(2026, 11, 17, 10, 0)
    pointer.pause_ou_reprendre()
    assert moteur.ecriture_bloquee
    assert not pointer.alerte.isHidden()
    assert "1 ligne(s) en attente" in pointer.alerte.text()


# ─── Retour d'absence ────────────────────────────────────────────────────────

def test_dialogue_absence_valeurs(qapp, moteur):
    precedente = LigneOuverte(datetime(2026, 11, 17, 14, 0), "Alpha Industrie", "Armoire ligne 2", "cdc")
    dialogue = DialogueAbsence(moteur.config, Absence(datetime(2026, 11, 17, 16, 55),
                                                      datetime(2026, 11, 17, 17, 10), precedente))
    dialogue.choix_travail.setChecked(True)
    dialogue._valider()
    assert dialogue.result() == QDialog.Accepted
    assert dialogue.travail
    assert dialogue.reprendre   # case cochée par défaut, lue après fermeture
    assert dialogue.formulaire.valeurs()[:2] == ("Alpha Industrie", "Armoire ligne 2")


def test_dialogue_absence_ferme_sans_valider_vaut_pause(qapp, moteur):
    dialogue = DialogueAbsence(moteur.config, Absence(datetime(2026, 11, 17, 16, 55),
                                                      datetime(2026, 11, 17, 17, 10), None))
    dialogue.choix_travail.setChecked(True)
    dialogue.reject()
    assert not dialogue.travail
    assert not dialogue.reprendre


# ─── Onglet « Insérer / Journée » (étape 5) ──────────────────────────────────

from datetime import date  # noqa: E402

from PySide6.QtCore import Qt, QTime  # noqa: E402
from PySide6.QtWidgets import QMessageBox  # noqa: E402

from pointeuse import messages  # noqa: E402
from pointeuse.affichage import minutes_dans_le_jour, texte_plage, totaux_du_jour  # noqa: E402
from pointeuse.journal import Ligne  # noqa: E402

JOUR = date(2026, 11, 17)


def test_texte_plage_et_minuit():
    assert texte_plage(datetime(2026, 11, 17, 8, 30), datetime(2026, 11, 17, 10, 12), JOUR) == "08:30–10:12"
    assert texte_plage(datetime(2026, 11, 17, 13, 30), None, JOUR) == "13:30– …"
    assert texte_plage(datetime(2026, 11, 16, 23, 0), datetime(2026, 11, 17, 1, 0), JOUR) == "16/11 23:00–01:00"
    assert minutes_dans_le_jour(datetime(2026, 11, 16, 23, 0), datetime(2026, 11, 17, 1, 0), JOUR) == 60


def test_totaux_du_jour_ligne_en_cours_comprise():
    lignes = [Ligne(datetime(2026, 11, 16, 23, 30), datetime(2026, 11, 17, 0, 30), "A", "X"),
              Ligne(datetime(2026, 11, 17, 8, 0), datetime(2026, 11, 17, 9, 0), "A", "X"),
              Ligne(datetime(2026, 11, 17, 9, 0), datetime(2026, 11, 17, 9, 15), "PAUSE")]
    ouverte = LigneOuverte(datetime(2026, 11, 17, 9, 15), "A", "X")
    assert totaux_du_jour(lignes, ouverte, datetime(2026, 11, 17, 10, 0, 40), JOUR) == (30 + 60 + 45, 15)


@pytest.fixture
def panneau(qapp, moteur, horloge):
    panneau = Panneau(moteur, horloge=lambda: horloge["t"])
    yield panneau
    panneau.deleteLater()


def test_journee_plage_par_defaut(panneau):
    journee = panneau.journee
    assert journee.jour() == JOUR
    assert journee.plage() == (datetime(2026, 11, 17, 8, 45), datetime(2026, 11, 17, 9, 0))
    assert journee.date.maximumDate().toPython() == JOUR
    assert journee.titre.text() == "Journée du 17/11/2026"


def test_journee_affiche_lignes_et_totaux(panneau, moteur, horloge):
    moteur.demarrer("Alpha Industrie", "Armoire ligne 2", "câblage", "bornier X1")
    horloge["t"] = datetime(2026, 11, 17, 10, 0)
    moteur.pause()
    horloge["t"] = datetime(2026, 11, 17, 10, 20)
    panneau.journee.rafraichir()
    arbre = panneau.journee.lignes
    assert arbre.topLevelItemCount() == 2
    premiere = arbre.topLevelItem(0)
    assert [premiere.text(c) for c in range(3)] == ["09:00–10:00", "Alpha Industrie / Armoire ligne 2 / câblage",
                                                    "1 h 00"]
    assert premiere.toolTip(1) == "Alpha Industrie / Armoire ligne 2 / câblage\nbornier X1"
    assert arbre.topLevelItem(1).text(1) == "Pause  (en cours)"
    assert panneau.journee.totaux.text() == "Travaillé : 1 h 00      Pause : 0 h 20"


def test_inserer_depuis_l_onglet(panneau, moteur, horloge, monkeypatch):
    moteur.demarrer("Alpha Industrie", "Armoire ligne 2")
    horloge["t"] = datetime(2026, 11, 17, 11, 0)
    journee = panneau.journee
    journee.reinitialiser_plage()
    journee.debut.setTime(QTime(10, 0))
    journee.fin.setTime(QTime(10, 30))
    journee.formulaire.remplir("Gamma Énergie", "Supervision serres", "réunion", "point hebdo")
    signaux = []
    journee.etat_change.connect(lambda: signaux.append(1))
    journee.inserer()
    lignes = moteur.journal.lire()
    assert [(l.debut.hour, l.debut.minute, l.client) for l in lignes] == [
        (9, 0, "Alpha Industrie"), (10, 0, "Gamma Énergie")]
    assert moteur.ligne_ouverte.debut == datetime(2026, 11, 17, 10, 30)
    assert signaux == [1]
    assert journee.formulaire.description.text() == ""
    assert journee.lignes.topLevelItemCount() == 3


def test_inserer_demande_confirmation_si_ligne_remplacee(panneau, moteur, horloge, monkeypatch):
    moteur.demarrer("Alpha Industrie", "Armoire ligne 2")
    horloge["t"] = datetime(2026, 11, 17, 9, 30)
    moteur.pause()
    horloge["t"] = datetime(2026, 11, 17, 11, 0)
    journee = panneau.journee
    journee.reinitialiser_plage()
    journee.debut.setTime(QTime(9, 0))
    journee.fin.setTime(QTime(9, 30))
    journee.formulaire.remplir("Gamma Énergie", "Supervision serres")
    questions = []

    def repondre(parent, texte):
        questions.append(texte)
        return False
    monkeypatch.setattr(messages, "demander", repondre)
    journee.inserer()
    assert "Alpha Industrie / Armoire ligne 2 09:00 → 09:30" in questions[0]
    assert moteur.journal.lire()[0].client == "Alpha Industrie"   # refusé : rien n'a changé

    monkeypatch.setattr(messages, "demander", lambda *_: True)
    journee.inserer()
    assert moteur.journal.lire()[0].client == "Gamma Énergie"


def test_inserer_plage_invalide_message(panneau, moteur, monkeypatch):
    journee = panneau.journee
    journee.debut.setTime(QTime(8, 50))
    journee.fin.setTime(QTime(8, 40))
    journee.formulaire.remplir("Gamma Énergie", "Supervision serres")
    avertissements = []
    monkeypatch.setattr(messages, "avertir", lambda parent, texte: avertissements.append(texte))
    journee.inserer()
    assert avertissements == ["L'heure de fin doit être après l'heure de début."]
    assert moteur.journal.lire() == []


def test_inserer_sans_client_message(panneau, moteur, monkeypatch):
    avertissements = []
    monkeypatch.setattr(messages, "avertir", lambda parent, texte: avertissements.append(texte))
    panneau.journee.formulaire.remplir("", "")
    panneau.journee.inserer()
    assert avertissements == ["Le client et le projet sont obligatoires."]


def test_message_au_dessus_du_panneau(panneau):
    """Ticket #1 : le panneau est toujours au premier plan, le message aussi (sinon il passe derrière)."""
    boite = messages._boite(panneau.journee, QMessageBox.Warning, "texte", QMessageBox.Ok)
    assert boite.windowFlags() & Qt.WindowStaysOnTopHint
    boite.deleteLater()


@pytest.mark.parametrize("bouton, description", [("bouton_pause", ""), ("bouton_repas", "Repas")])
def test_inserer_pause_ou_repas(panneau, moteur, horloge, bouton, description):
    """Ticket #1 : Pause / Repas sur la plage, sans client ni projet ; la tâche en cours est découpée."""
    moteur.demarrer("Alpha Industrie", "Armoire ligne 2")
    horloge["t"] = datetime(2026, 11, 17, 13, 0)
    journee = panneau.journee
    journee.reinitialiser_plage()
    journee.debut.setTime(QTime(12, 0))
    journee.fin.setTime(QTime(12, 45))
    journee.formulaire.remplir("", "")
    signaux = []
    journee.etat_change.connect(lambda: signaux.append(1))
    getattr(journee, bouton).click()
    lignes = moteur.journal.lire()
    assert [(l.debut.hour, l.fin.hour, l.fin.minute, l.client, l.description) for l in lignes] == [
        (9, 12, 0, "Alpha Industrie", ""), (12, 12, 45, "PAUSE", description)]
    assert moteur.ligne_ouverte.debut == datetime(2026, 11, 17, 12, 45)
    assert signaux == [1]


@pytest.mark.parametrize("version, texte", [("0.1.0", "V0.1"), ("1.0.0", "V1.0"), ("0.1.2", "V0.1.2"),
                                             ("1.2.0rc1", "V1.2 RC1"), ("1.3.1rc2", "V1.3.1 RC2"), ("2.0.0b1", "V2.0 B1")])
def test_version_courte(version, texte):
    assert version_courte(version) == texte


# ─── Journal des événements dans la vue Journée (étape 8) ────────────────────

@pytest.fixture
def journal_poste(moteur, tmp_path):
    moteur.evenements = JournalEvenements(tmp_path / "pointeuse_journal.csv",
                                          lambda: moteur.config.reglage("retention_journal_jours"))
    for heure, nature in (("07:30", DEMARRAGE), ("08:30", VERROUILLAGE), ("08:40", DEVERROUILLAGE)):
        h, m = heure.split(":")
        moteur.evenements.noter(nature, datetime(2026, 11, 17, int(h), int(m)))
    return moteur.evenements


def textes_journee(panneau) -> list[tuple[str, str]]:
    arbre = panneau.journee.lignes
    return [(arbre.topLevelItem(i).text(0), arbre.topLevelItem(i).text(1)) for i in range(arbre.topLevelItemCount())]


def test_journee_evenements_et_moments_non_pointes(panneau, moteur, horloge, journal_poste):
    moteur.demarrer("Alpha Industrie", "Armoire ligne 2")      # 09:00
    horloge["t"] = datetime(2026, 11, 17, 9, 30)
    panneau.journee.rafraichir()
    assert textes_journee(panneau) == [
        ("07:30", "◦ démarrage de la pointeuse"),
        ("07:30–08:30", "▒ non pointé — cliquer pour insérer"),
        ("08:30", "◦ verrouillage"),
        ("08:40", "◦ déverrouillage"),
        ("08:40–09:00", "▒ non pointé — cliquer pour insérer"),
        ("09:00– …", "Alpha Industrie / Armoire ligne 2  (en cours)"),
    ]


def test_clic_sur_un_moment_non_pointe(panneau, moteur, horloge, journal_poste):
    moteur.demarrer("Alpha Industrie", "Armoire ligne 2")
    horloge["t"] = datetime(2026, 11, 17, 9, 30)
    journee = panneau.journee
    journee.rafraichir()
    trou = journee.lignes.topLevelItem(4)
    journee.lignes.itemClicked.emit(trou, 1)
    assert journee.plage() == (datetime(2026, 11, 17, 8, 40), datetime(2026, 11, 17, 9, 0))
    journee.lignes.itemClicked.emit(journee.lignes.topLevelItem(0), 1)   # un événement : rien ne change
    assert journee.plage() == (datetime(2026, 11, 17, 8, 40), datetime(2026, 11, 17, 9, 0))


def test_masquer_le_journal_enregistre_dans_la_config(panneau, moteur, journal_poste):
    journee = panneau.journee
    journee.rafraichir()
    assert not journee.masquer_journal.isHidden()
    journee.masquer_journal.setChecked(True)
    assert moteur.config.reglage("afficher_journal") is False
    assert "afficher_journal = false" in moteur.config.chemin.read_text(encoding="utf-8")
    assert all(not t.startswith(("◦", "▒")) for _, t in textes_journee(panneau))
    journee.masquer_journal.setChecked(False)
    assert len(textes_journee(panneau)) == 5


def test_case_cachee_sans_journal(panneau, moteur, journal_poste):
    moteur.config.modifier_reglage("retention_journal_jours", 0)
    panneau.journee.rafraichir()
    assert panneau.journee.masquer_journal.isHidden()
    assert textes_journee(panneau) == []


# ─── Onglet Pointer : Modifier, Stop, Repas, boutons rapides (CDC onglet_pointer.md) ─

RACCOURCIS = """
[[raccourcis]]
client = "Alpha Industrie"
projet = "Armoire ligne 2"

[[raccourcis]]
client = "Delta Services"
"""


def ajouter_raccourcis(moteur, texte=RACCOURCIS):
    chemin = moteur.config.chemin
    chemin.write_text(chemin.read_text(encoding="utf-8") + texte, encoding="utf-8")
    etat = chemin.stat()
    os.utime(chemin, ns=(etat.st_atime_ns, etat.st_mtime_ns + 1_000_000_000))
    moteur.config.recharger_si_modifie()


def textes_raccourcis(pointer) -> list[str]:
    return [b.text() for b in pointer.boutons_raccourcis]


def texte_ou_debut(texte: str, libelle: str) -> bool:
    """Le libellé entier, ou son début suivi de « … » : l'endroit de la coupure dépend de la
    police de l'OS (sous Windows, la CI hors écran coupe même « Delta Services »)."""
    if texte == libelle:
        return True
    debut = texte.removesuffix("…")
    return texte.endswith("…") and len(debut) >= 3 and libelle.startswith(debut)


def test_etat_des_boutons(pointer, moteur, horloge):
    assert not pointer.bouton_modifier.isEnabled()
    assert not pointer.bouton_stop.isEnabled()
    assert pointer.bouton_repas.isEnabled()
    assert pointer.titre_raccourcis.isHidden()

    pointer.formulaire.remplir("Alpha Industrie", "Armoire ligne 2")
    pointer.demarrer()
    assert pointer.bouton_modifier.isEnabled()
    assert pointer.bouton_stop.isEnabled()

    horloge["t"] = datetime(2026, 11, 17, 12, 0)
    pointer.repas()
    assert moteur.ligne_ouverte.description == "Repas"
    assert not pointer.bouton_repas.isEnabled()
    assert not pointer.bouton_modifier.isEnabled()
    assert pointer.bouton_pause.text().endswith("Reprendre")
    assert "pause (Repas)" in pointer.statut_texte.text()


def test_stop(pointer, moteur, horloge):
    pointer.formulaire.remplir("Alpha Industrie", "Armoire ligne 2")
    pointer.demarrer()
    horloge["t"] = datetime(2026, 11, 17, 18, 0)
    pointer.stop()
    assert moteur.ligne_ouverte is None
    assert [(l.client, l.duree_min) for l in moteur.journal.lire()] == [("Alpha Industrie", 540)]
    assert pointer.statut_texte.text().endswith("Aucune tâche en cours")
    assert not pointer.bouton_stop.isEnabled()


def test_modifier_la_tache_en_cours(pointer, moteur, horloge):
    pointer.formulaire.remplir("Alpha Industrie", "Armoire ligne 2")
    pointer.demarrer()
    horloge["t"] = datetime(2026, 11, 17, 9, 30)
    pointer.formulaire.remplir("Bêta Automatismes", "Carte capteur v2", "routage", "nappe")
    pointer.modifier()
    ouverte = moteur.ligne_ouverte
    assert (ouverte.debut.hour, ouverte.client, ouverte.tache, ouverte.description) == (
        9, "Bêta Automatismes", "routage", "nappe")
    assert moteur.journal.lire() == []


def test_boutons_rapides_affiches_et_reconstruits(pointer, moteur):
    ajouter_raccourcis(moteur)
    pointer.rafraichir()
    textes = textes_raccourcis(pointer)
    assert texte_ou_debut(textes[0], "Alpha Industrie – Armoire ligne 2")
    assert texte_ou_debut(textes[1], "Delta Services")
    assert "Projet : Armoire ligne 2" in pointer.boutons_raccourcis[0].toolTip()
    assert not pointer.titre_raccourcis.isHidden()
    assert "à compléter" in pointer.boutons_raccourcis[1].toolTip()
    premier = pointer.boutons_raccourcis[0]
    pointer.rafraichir()                       # liste inchangée : mêmes boutons
    assert pointer.boutons_raccourcis[0] is premier


def test_libelle_long_raccourci(pointer, moteur):
    ajouter_raccourcis(moteur, '[[raccourcis]]\nclient = "Alpha Industrie"\nprojet = "' + "x" * 80 + '"\n')
    pointer.rafraichir()
    bouton = pointer.boutons_raccourcis[0]
    assert bouton.text().endswith("…")
    assert "x" * 80 in bouton.toolTip()


def test_bouton_rapide_demarre(pointer, moteur, horloge):
    ajouter_raccourcis(moteur)
    pointer.rafraichir()
    pointer.boutons_raccourcis[0].click()
    assert (moteur.ligne_ouverte.client, moteur.ligne_ouverte.projet) == ("Alpha Industrie", "Armoire ligne 2")
    assert pointer.formulaire.projet.currentText() == "Armoire ligne 2"
    assert pointer.formulaire.projet.property("a_completer") is False

    # Même tâche déjà en cours : la description saisie n'est pas effacée.
    moteur.modifier_description("en cours")
    pointer.boutons_raccourcis[0].click()
    assert moteur.ligne_ouverte.description == "en cours"


def test_bouton_rapide_client_seul_projet_en_rouge(pointer, moteur, horloge):
    ajouter_raccourcis(moteur)
    pointer.rafraichir()
    pointer.boutons_raccourcis[1].click()
    assert (moteur.ligne_ouverte.client, moteur.ligne_ouverte.projet) == ("Delta Services", "")
    assert "Delta Services" in moteur.config.clients()
    assert pointer.formulaire.projet.currentText() == ""
    assert pointer.formulaire.projet.property("a_completer") is True

    pointer.formulaire.projet.setCurrentText("Audit")
    pointer.modifier()
    assert moteur.ligne_ouverte.projet == "Audit"
    assert pointer.formulaire.projet.property("a_completer") is False


# ─── En-tête du panneau (CDC configuration.md) ───────────────────────────────

def test_panneau_deux_onglets_et_bouton_configuration(panneau):
    onglets = [panneau.onglets.tabText(i) for i in range(panneau.onglets.count())]
    assert onglets == ["Pointer", "Insérer / Journée"]   # « À propos » est dans la Configuration
    demandes = []
    panneau.config_demandee.connect(lambda: demandes.append(True))
    panneau.bouton_config.click()
    assert demandes == [True]
