"""Photos des projets : pointeuse_photos.jsonl et dossier photos/ (CDC suivi_photos.md, ADR 006).

Une photo est une petite note : une image, une date et une heure, une légende, rattachées à
un projet. L'image est recopiée telle quelle dans photos/AAAA-MM/, sous un nom unique qui ne
change jamais ; le journal pointeuse_photos.jsonl (ajout seul, comme le suivi) en donne la
date, la légende et le projet. Pour un même fichier, la dernière ligne l'emporte : corriger
ou retirer une photo, c'est écrire une nouvelle ligne. La Pointeuse ne supprime jamais une
image. Les règles de lecture sont aussi codées dans lecteur/photos.js : les garder alignées.
"""

import hashlib
import json
import os
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path

from pointeuse import settings
from pointeuse.suivi import ajouter_ligne, lire_lignes

CHAMPS_TEXTE = ("horodatage", "fichier", "client", "projet", "date_photo", "legende")
# Marques de format en tête de fichier (« ftyp » + marque) : photos HEIF / HEIC (iPhone).
MARQUES_HEIC = (b"heic", b"heix", b"heim", b"heis", b"hevc", b"hevx", b"mif1", b"msf1")


class FormatRefuse(ValueError):
    """Le fichier n'est pas une image JPEG, PNG, GIF ou WebP."""


@dataclass(frozen=True)
class Photo:
    horodatage: datetime     # écriture de la ligne
    fichier: str             # chemin relatif au dossier photos/ du poste, avec « / »
    client: str
    projet: str
    date_photo: datetime     # date et heure affichées (à la minute), modifiables
    legende: str = ""
    retiree: bool = False    # masquée partout ; le fichier reste sur le disque
    poste: str = ""          # nom du poste (dossier externe), rempli par le bilan ; vide en local

    @property
    def cle_projet(self) -> tuple[str, str]:
        return (self.client, self.projet)


# ─── Fichiers image ──────────────────────────────────────────────────────────

def format_image(donnees: bytes) -> str:
    """Extension à écrire (« jpg », « png »…) d'après le contenu, pas d'après le nom.
    FormatRefuse si ce n'est pas un format affiché par les navigateurs."""
    if donnees.startswith(b"\xff\xd8\xff"):
        return "jpg"
    if donnees.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png"
    if donnees[:6] in (b"GIF87a", b"GIF89a"):
        return "gif"
    if donnees[:4] == b"RIFF" and donnees[8:12] == b"WEBP":
        return "webp"
    if donnees[4:8] == b"ftyp" and donnees[8:12] in MARQUES_HEIC:
        raise FormatRefuse("photo iPhone (HEIC) non prise en charge : l'exporter en JPEG")
    formats = ", ".join(settings.FORMATS_PHOTO.values())
    raise FormatRefuse(f"format non pris en charge ({formats} attendu)")


def nom_photo(moment: datetime, donnees: bytes, extension: str) -> str:
    """« 2026-12/20261207-101530_3fa2c91b.jpg » : mois d'ajout / date d'ajout + empreinte du contenu."""
    empreinte = hashlib.sha256(donnees).hexdigest()[:settings.LONGUEUR_EMPREINTE_PHOTO]
    return (f"{moment.strftime(settings.FORMAT_SOUS_DOSSIER_PHOTOS)}/"
            f"{moment.strftime(settings.FORMAT_NOM_PHOTO)}_{empreinte}.{extension}")


def chemin_valide(fichier: str) -> bool:
    """Chemin relatif au dossier photos/, sans sortie possible : ni « .. », ni chemin absolu,
    ni lecteur Windows, ni « \\ »."""
    if not fichier or fichier.startswith("/") or "\\" in fichier or ":" in fichier:
        return False
    return all(morceau not in ("", ".", "..") for morceau in fichier.split("/"))


# ─── Lecture ─────────────────────────────────────────────────────────────────

def _lire_moment(texte: str, format_attendu: str, champ: str) -> datetime:
    """strptime accepte « 2026-12-7 9:05 » : le texte relu doit être identique (même règle
    stricte que lecteur/photos.js)."""
    try:
        moment = datetime.strptime(texte, format_attendu)
    except ValueError:
        moment = None
    if moment is None or moment.strftime(format_attendu) != texte:
        raise ValueError(f"{champ} illisible : {texte!r}")
    return moment


def _photo_depuis_objet(objet, poste: str) -> tuple[Photo, list[str]]:
    """Convertit un objet JSON en photo. ValueError (raison lisible) si la ligne est refusée."""
    if not isinstance(objet, dict):
        raise ValueError("ce n'est pas un objet JSON")
    if objet.get("v") != settings.VERSION_LIGNE_PHOTO:
        raise ValueError(f"version de format inconnue : {objet.get('v')!r}")
    for champ in CHAMPS_TEXTE:
        if not isinstance(objet.get(champ), str):
            raise ValueError(f"champ « {champ} » manquant ou non textuel")
    retiree = objet.get("retiree", False)
    if not isinstance(retiree, bool):
        raise ValueError("champ « retiree » non booléen")
    if not chemin_valide(objet["fichier"]):
        raise ValueError(f"chemin de photo refusé : {objet['fichier']!r}")
    if not objet["client"].strip() or not objet["projet"].strip():
        raise ValueError("client ou projet vide")
    horodatage = _lire_moment(objet["horodatage"], settings.FORMAT_HORODATAGE_SUIVI, "horodatage")
    date_photo = _lire_moment(objet["date_photo"], settings.FORMAT_DATE_PHOTO, "date_photo")
    photo = Photo(horodatage=horodatage, fichier=objet["fichier"], client=objet["client"],
                  projet=objet["projet"], date_photo=date_photo, legende=objet["legende"],
                  retiree=retiree, poste=poste)
    return photo, []


def lire_contenu(contenu: bytes, poste: str = "") -> tuple[list[Photo], list[str]]:
    """Lignes lisibles du journal, dans l'ordre du fichier, et avertissements « ligne N : raison »."""
    return lire_lignes(contenu, lambda objet: _photo_depuis_objet(objet, poste))


# ─── Écriture ────────────────────────────────────────────────────────────────

def ligne_json(photo: Photo) -> str:
    """Ligne JSON d'une photo (sans le \\n final), champs dans l'ordre de l'ADR 006."""
    legende = " ".join(photo.legende.split())   # une ligne : retours et tabulations remplacés
    objet = {
        "v": settings.VERSION_LIGNE_PHOTO,
        "horodatage": photo.horodatage.strftime(settings.FORMAT_HORODATAGE_SUIVI),
        "fichier": photo.fichier,
        "client": photo.client,
        "projet": photo.projet,
        "date_photo": photo.date_photo.strftime(settings.FORMAT_DATE_PHOTO),
        "legende": legende,
        "retiree": photo.retiree,
    }
    return json.dumps(objet, ensure_ascii=False)


def verifier_photo(photo: Photo) -> None:
    """ValueError si la ligne serait refusée à la relecture."""
    if not chemin_valide(photo.fichier):
        raise ValueError(f"chemin de photo refusé : {photo.fichier!r}")
    if not photo.client.strip() or not photo.projet.strip():
        raise ValueError("client et projet obligatoires")


# ─── Règles de lecture (ADR 006) ─────────────────────────────────────────────

def photos_retenues(photos: list[Photo]) -> list[Photo]:
    """Dernière ligne de chaque photo, par (poste, fichier), sans les photos retirées ; triées
    par date de la photo. L'ordre du fichier départage : il n'y a pas de tri sur l'horodatage,
    une ligne écrite plus loin dans le fichier est toujours la plus récente."""
    dernieres: dict[tuple[str, str], Photo] = {}
    for photo in photos:
        dernieres[(photo.poste, photo.fichier)] = photo
    gardees = [photo for photo in dernieres.values() if not photo.retiree]
    return sorted(gardees, key=lambda p: (p.date_photo, p.fichier))


def photos_du_projet(photos: list[Photo], client: str, projet: str, debut: date, fin: date) -> list[Photo]:
    """Photos retenues du projet dont la date est entre debut et fin (inclus)."""
    return [photo for photo in photos_retenues(photos)
            if photo.cle_projet == (client, projet) and debut <= photo.date_photo.date() <= fin]


def photos_par_jour(photos: list[Photo], client: str, projet: str) -> dict[date, int]:
    """Nombre de photos retenues du projet, par jour (historique de la fenêtre Suivi)."""
    nombre: dict[date, int] = {}
    for photo in photos_retenues(photos):
        if photo.cle_projet == (client, projet):
            jour = photo.date_photo.date()
            nombre[jour] = nombre.get(jour, 0) + 1
    return nombre


# ─── Journal et dossier d'un poste ───────────────────────────────────────────

def volume_photos(dossier: Path) -> tuple[int, int]:
    """(nombre d'images, taille totale en octets) du dossier photos/, retirées comprises (le
    fichier reste). Temporaires d'une écriture interrompue ignorés ; (0, 0) si illisible."""
    nombre = 0
    octets = 0
    try:
        for image in dossier.rglob("*"):
            if image.is_file() and not image.name.endswith(settings.SUFFIXE_COPIE_TEMPORAIRE):
                nombre += 1
                octets += image.stat().st_size
    except OSError:
        return 0, 0
    return nombre, octets


class JournalPhotos:
    """pointeuse_photos.jsonl et dossier photos/ d'un poste (dans data/)."""

    def __init__(self, donnees: Path):
        self.chemin = Path(donnees) / settings.NOM_FICHIER_PHOTOS
        self.dossier = Path(donnees) / settings.NOM_DOSSIER_PHOTOS

    def lire(self) -> tuple[list[Photo], list[str]]:
        """Lignes et avertissements. Fichier absent : aucune photo. Illisible : un avertissement."""
        if not self.chemin.exists():
            return [], []
        try:
            contenu = self.chemin.read_bytes()
        except OSError as erreur:
            return [], [f"lecture impossible de {self.chemin.name} : {erreur}"]
        return lire_contenu(contenu)

    def chemin_image(self, fichier: str) -> Path:
        return self.dossier / fichier

    def enregistrer_image(self, donnees: bytes, moment: datetime) -> str:
        """Écrit l'image telle quelle dans photos/ et rend son chemin relatif.

        FormatRefuse si le format n'est pas accepté, OSError si l'écriture échoue. Écriture sûre :
        fichier temporaire puis renommage ; une image déjà présente sous ce nom n'est pas réécrite."""
        relatif = nom_photo(moment, donnees, format_image(donnees))
        destination = self.chemin_image(relatif)
        if destination.is_file() and destination.stat().st_size == len(donnees):
            return relatif
        destination.parent.mkdir(parents=True, exist_ok=True)
        temporaire = destination.with_name(destination.name + settings.SUFFIXE_COPIE_TEMPORAIRE)
        try:
            with open(temporaire, "wb") as fichier:
                fichier.write(donnees)
                fichier.flush()
                os.fsync(fichier.fileno())
            os.replace(temporaire, destination)
        finally:
            temporaire.unlink(missing_ok=True)
        return relatif

    def ajouter(self, photo: Photo) -> None:
        """Ajoute la ligne de la photo en fin de journal. L'image doit déjà être écrite.
        ValueError si la ligne est invalide, OSError si l'écriture échoue."""
        verifier_photo(photo)
        ajouter_ligne(self.chemin, ligne_json(photo))
