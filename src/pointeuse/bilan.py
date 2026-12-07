"""Bilan dans le navigateur (menu de l'icône « Bilan », ADR 003).

Le lecteur HTML/JS (dossier lecteur/, hors ligne) est copié dans le dossier du logiciel :
bilan.html à côté de data/ et data_extern/, ses scripts et le CSV converti en script dans
bilan/ (ADR 007) :
bilan/pointeuse_donnees_tmp.js → window.POINTEUSE_CSV = {version, nom, texte, suivi, photos,
dossier_photos, postes, note}, où suivi vaut {nom, texte} (contenu brut du
pointeuse_suivi.jsonl, lu par lecteur/suivi.js, ADR 004) ou null s'il n'y a pas encore de
note ; photos de même pour pointeuse_photos.jsonl (lecteur/photos.js, ADR 006), et
dossier_photos l'adresse du dossier photos/ (« data/photos/ » pour ce poste).
Plusieurs PC (ADR 005) : postes = [{poste, csv, suivi, photos, dossier_photos}] lus dans
<dossier externe>/*/ (sauf le poste courant, déjà lu en local), csv, suivi et photos valant
{nom, texte} ou null, dossier_photos relatif à bilan.html (« data_extern/<PC>/photos/ »),
ou adresse file:// si le dossier externe est ailleurs ; note = texte à afficher si le
dossier externe est injoignable (vide sinon).
Les images ne sont pas recopiées : la page les charge sur place.
Une page ouverte en file:// ne peut pas lire un fichier par elle-même, mais peut charger
un <script> voisin : c'est ce qui fait passer les données, sans réseau.
"""

import json
import shutil
import time
from pathlib import Path
from urllib.parse import quote

from pointeuse import settings
from pointeuse.chemins import est_dans

DOSSIER_LECTEUR = Path(__file__).resolve().parent / "lecteur"
FICHIERS_LECTEUR = ("pointeuse.css", "fusion.js", "suivi.js", "photos.js", "pointeuse.js", "logo.png")


class CsvAbsent(Exception):
    """Le CSV n'existe pas encore (aucune tâche terminée)."""


def _fichier(chemin: Path) -> dict | None:
    """{nom, texte} d'un fichier de données, None s'il n'existe pas.
    errors="replace" : un octet illisible devient U+FFFD, que la page signale."""
    if not chemin.is_file():
        return None
    return {"nom": chemin.name, "texte": chemin.read_text(encoding="utf-8-sig", errors="replace")}


def adresse_photos(dossier: Path, base: Path) -> str:
    """Adresse du dossier photos/ d'un poste vue depuis bilan.html (dans base), terminée par « / ».

    Relative si le dossier est sous base (« data/photos/ », « data_extern/atelier/photos/ ») :
    ni lecteur, ni partage réseau, ni adresse file:// à écrire juste (ADR 007). Sinon, adresse
    file:// absolue (dossier externe sur un autre disque)."""
    photos = dossier / settings.NOM_DOSSIER_PHOTOS
    if est_dans(photos, base):
        relatif = photos.resolve().relative_to(base.resolve())
        return "".join(quote(morceau) + "/" for morceau in relatif.parts)
    return photos.resolve().as_uri() + "/"


def lire_postes(externe: Path | None, poste: str, base: Path) -> tuple[list[dict], str]:
    """(postes, note) : un poste par sous-dossier du dossier externe, sauf `poste` (ce PC).
    base : dossier de bilan.html, pour les adresses des photos.

    Un dossier sans pointeuse.csv, ni journal de suivi, ni journal de photos est ignoré. Un dossier externe absent ou
    illisible n'empêche pas le bilan : seul ce poste est affiché, avec une note."""
    if externe is None:
        return [], ""
    if not externe.is_dir():
        return [], f"Dossier externe introuvable ({externe}) : seul ce poste est affiché."
    postes = []
    try:
        sous_dossiers = sorted(externe.iterdir(), key=lambda chemin: chemin.name.casefold())
        for dossier in sous_dossiers:
            if not dossier.is_dir() or dossier.name.casefold() == poste.casefold():
                continue
            csv = _fichier(dossier / settings.NOM_FICHIER_CSV)
            suivi = _fichier(dossier / settings.NOM_FICHIER_SUIVI)
            photos = _fichier(dossier / settings.NOM_FICHIER_PHOTOS)
            if csv is None and suivi is None and photos is None:
                continue
            postes.append({"poste": dossier.name, "csv": csv, "suivi": suivi, "photos": photos,
                           "dossier_photos": adresse_photos(dossier, base)})
    except OSError as erreur:
        return postes, f"Dossier externe illisible ({externe}) : {erreur}"
    return postes, ""


def _nom_texte(fichier: tuple[str, str] | None) -> dict | None:
    if fichier is None:
        return None
    return {"nom": fichier[0], "texte": fichier[1]}


def script_donnees(nom: str, texte: str, suivi: tuple[str, str] | None = None,
                   postes: list[dict] | None = None, note: str = "",
                   photos: tuple[str, str] | None = None, dossier_photos: str = "") -> str:
    """Contenu de pointeuse_donnees_tmp.js. json.dumps échappe tout (guillemets, retours,
    U+2028…) : le texte du CSV ne peut pas sortir de la chaîne. suivi, photos = (nom, texte)
    des journaux ; dossier_photos = adresse du dossier photos/ de ce poste."""
    if postes is None:
        postes = []
    donnees = {"version": settings.VERSION_DONNEES_BILAN, "nom": nom, "texte": texte,
               "suivi": _nom_texte(suivi), "photos": _nom_texte(photos), "dossier_photos": dossier_photos,
               "postes": postes, "note": note}
    return ("// Généré par la Pointeuse (menu « Bilan ») — copie du CSV, réécrite à chaque ouverture.\n"
            f"window.POINTEUSE_CSV = {json.dumps(donnees, ensure_ascii=True)};\n")


def retirer_ancien_bilan(dossier_donnees: Path) -> None:
    """Efface data/bilan/ des versions précédentes (le bilan est maintenant dans le dossier du
    logiciel, ADR 007) : seulement les fichiers que la Pointeuse y écrivait, puis le dossier s'il
    est vide. Un échec est sans conséquence (le dossier reste, inutilisé)."""
    ancien = dossier_donnees / settings.NOM_DOSSIER_BILAN
    if not ancien.is_dir():
        return
    try:
        for nom in (*FICHIERS_LECTEUR, settings.NOM_FICHIER_DONNEES_BILAN, "index.html"):
            (ancien / nom).unlink(missing_ok=True)
        if not any(ancien.iterdir()):
            ancien.rmdir()
    except OSError:
        pass


def preparer_bilan(chemin_csv: Path, dossier_page: Path, chemin_suivi: Path | None = None,
                   externe: Path | None = None, poste: str = "", chemin_photos: Path | None = None) -> Path:
    """Écrit bilan.html et le dossier bilan/ dans dossier_page (le dossier du logiciel, à côté de
    data/ et data_extern/, ADR 007) et renvoie le chemin de bilan.html.

    chemin_suivi : pointeuse_suivi.jsonl, transmis brut s'il existe (les règles de lecture sont
    appliquées par la page : lignes abîmées signalées là-bas, pas ici).
    externe, poste : dossier externe et nom de ce poste ; les autres postes y sont lus (ADR 005).
    chemin_photos : pointeuse_photos.jsonl, transmis brut s'il existe ; son dossier photos/ est à
    côté (ADR 006).
    Lève CsvAbsent si le CSV n'existe pas, OSError si l'écriture échoue."""
    if not chemin_csv.exists():
        raise CsvAbsent(chemin_csv)
    texte = chemin_csv.read_text(encoding="utf-8-sig", errors="replace")
    suivi = None
    if chemin_suivi is not None and chemin_suivi.exists():
        # errors="replace" : un octet illisible devient U+FFFD, que la page signale (« encodage illisible »).
        suivi = (chemin_suivi.name, chemin_suivi.read_text(encoding="utf-8-sig", errors="replace"))
    photos = None
    dossier_photos = ""
    if chemin_photos is not None and chemin_photos.exists():
        photos = (chemin_photos.name, chemin_photos.read_text(encoding="utf-8-sig", errors="replace"))
        dossier_photos = adresse_photos(chemin_photos.parent, dossier_page)
    postes, note = lire_postes(externe, poste, dossier_page)

    dossier = dossier_page / settings.NOM_DOSSIER_BILAN
    dossier.mkdir(parents=True, exist_ok=True)
    for nom in FICHIERS_LECTEUR:
        shutil.copyfile(DOSSIER_LECTEUR / nom, dossier / nom)
    (dossier / settings.NOM_FICHIER_DONNEES_BILAN).write_text(
        script_donnees(chemin_csv.name, texte, suivi, postes, note, photos, dossier_photos), encoding="utf-8")

    page = (DOSSIER_LECTEUR / "index.html").read_text(encoding="utf-8")
    balise = f'<script src="{settings.NOM_FICHIER_DONNEES_BILAN}"></script>'
    page = page.replace(settings.MARQUEUR_DONNEES_BILAN, balise)
    # Fichiers de la page dans bilan/, la page à côté de data/.
    # « ?v=… » change à chaque clic sur « Bilan » : le navigateur ne peut pas resservir de son cache
    # des données ou un script d'une génération précédente (vu sous Firefox : ancienne priorité affichée).
    jeton = time.time_ns()
    for nom in (*FICHIERS_LECTEUR, settings.NOM_FICHIER_DONNEES_BILAN):
        suffixe = ""
        if nom.endswith((".js", ".css")):
            suffixe = f"?v={jeton}"
        page = page.replace(f'"{nom}"', f'"{settings.NOM_DOSSIER_BILAN}/{nom}{suffixe}"')
    chemin_page = dossier_page / settings.NOM_PAGE_BILAN
    chemin_page.write_text(page, encoding="utf-8")
    return chemin_page
