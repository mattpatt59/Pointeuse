"""Zone « Photos » de la fenêtre Suivi (CDC suivi_photos.md, ADR 006).

Affiche les photos d'un projet dont la date tombe dans la période choisie : miniature,
date et heure, légende, ✕. On ajoute des photos par le bouton, par glisser-déposer ou par
Ctrl+V. Rien n'est écrit avant enregistrer() : la fenêtre Suivi l'appelle avec la note.
Une photo nouvelle prend la date et l'heure de l'enregistrement, sauf si on l'a corrigée.
"""

from dataclasses import replace
from datetime import date, datetime
from pathlib import Path

from PySide6.QtCore import QBuffer, QByteArray, QDateTime, QIODevice, QSize, Qt, QUrl, Signal
from PySide6.QtGui import QDesktopServices, QImage, QImageReader, QPixmap
from PySide6.QtWidgets import (QDateTimeEdit, QFileDialog, QHBoxLayout, QLabel, QLineEdit, QMessageBox,
                               QPushButton, QScrollArea, QToolButton, QVBoxLayout, QWidget)

from pointeuse import settings
from pointeuse.photos import FormatRefuse, JournalPhotos, Photo, format_image, photos_du_projet

FORMAT_DATE_HEURE_QT = settings.FORMAT_DATE_QT + " HH:mm"
FILTRE_IMAGES = "Images (*.jpg *.jpeg *.png *.gif *.webp);;Tous les fichiers (*)"
# Fichier déposé ou collé dans la note : traité comme une photo (HEIC compris, pour le message).
EXTENSIONS_IMAGES = (".jpg", ".jpeg", ".png", ".gif", ".webp", ".heic", ".heif")


def image_en_png(image: QImage) -> bytes:
    """Image du presse-papiers → octets PNG (sans perte, texte net)."""
    tampon = QBuffer()
    tampon.open(QIODevice.WriteOnly)
    image.save(tampon, settings.FORMAT_PHOTO_COLLEE.upper())
    return bytes(tampon.data())


def controler_image(donnees: bytes) -> None:
    """FormatRefuse si l'image n'est pas acceptée (format, ou contenu illisible par Qt)."""
    format_image(donnees)
    if QImage.fromData(QByteArray(donnees)).isNull():
        raise FormatRefuse("image illisible")


def _miniature(lecteur: QImageReader) -> QPixmap | None:
    """Miniature calculée en mémoire, rapport largeur / hauteur conservé ; None si illisible."""
    lecteur.setAutoTransform(True)   # photo de téléphone : orientation EXIF
    taille = lecteur.size()
    if taille.isValid() and not taille.isEmpty():
        lecteur.setScaledSize(taille.scaled(settings.TAILLE_MINIATURE_PX, settings.TAILLE_MINIATURE_PX,
                                            Qt.KeepAspectRatio))
    image = lecteur.read()
    if image.isNull():
        return None
    return QPixmap.fromImage(image)


class LignePhoto(QWidget):
    """Une photo : miniature, date (« à l'enregistrement » tant qu'elle est nouvelle), légende, ✕."""

    modifiee = Signal()
    retrait_demande = Signal(object)

    def __init__(self, journal: JournalPhotos, photo: Photo | None = None, donnees: bytes | None = None,
                 parent=None):
        super().__init__(parent)
        self.journal = journal
        self.photo = photo           # dernière version enregistrée ; None : photo nouvelle
        self.donnees = donnees       # octets d'une photo nouvelle, écrits à l'enregistrement

        self.miniature = QToolButton(objectName="miniature_photo", autoRaise=True)
        self.miniature.setFixedSize(settings.TAILLE_MINIATURE_PX + 8, settings.TAILLE_MINIATURE_PX + 8)
        self.miniature.setIconSize(QSize(settings.TAILLE_MINIATURE_PX, settings.TAILLE_MINIATURE_PX))
        self.miniature.clicked.connect(self.ouvrir)
        self.date = QDateTimeEdit(calendarPopup=True, displayFormat=FORMAT_DATE_HEURE_QT)
        self.date_a_enregistrer = QPushButton(settings.DATE_PHOTO_A_ENREGISTRER, objectName="petit", flat=True)
        self.date_a_enregistrer.setToolTip("Date et heure de l'enregistrement. Cliquer pour la choisir.")
        self.date_a_enregistrer.clicked.connect(self._choisir_date)
        self.legende = QLineEdit(placeholderText="Légende")
        self.bouton_retirer = QPushButton("✕", objectName="petit")
        self.bouton_retirer.setToolTip("Retirer la photo")
        self.bouton_retirer.clicked.connect(lambda: self.retrait_demande.emit(self))

        disposition = QHBoxLayout(self)
        disposition.setContentsMargins(0, 0, 0, 0)
        for widget in (self.miniature, self.date, self.date_a_enregistrer):
            disposition.addWidget(widget)
        disposition.addWidget(self.legende, 1)
        disposition.addWidget(self.bouton_retirer)
        self._afficher()
        self.date.dateTimeChanged.connect(lambda *_: self.modifiee.emit())
        self.legende.textChanged.connect(lambda *_: self.modifiee.emit())

    def _afficher(self) -> None:
        tampon = QBuffer()   # gardé jusqu'à la fin : le lecteur ne le possède pas
        if self.photo is None:
            self.date.hide()
            self.date_a_enregistrer.show()
            tampon.setData(QByteArray(self.donnees))
            lecteur = QImageReader(tampon)
            self.miniature.setToolTip("Photo pas encore enregistrée")
        else:
            self.date_a_enregistrer.hide()
            self.date.show()
            self.date.setDateTime(QDateTime(self.photo.date_photo))
            self.legende.setText(self.photo.legende)
            lecteur = QImageReader(str(self.journal.chemin_image(self.photo.fichier)))
            self.miniature.setToolTip("Ouvrir la photo")
        pixmap = _miniature(lecteur)
        if pixmap is None:
            self.miniature.setText("photo\nabsente")
        else:
            self.miniature.setIcon(pixmap)

    def _choisir_date(self) -> None:
        self.date_a_enregistrer.hide()
        self.date.setDateTime(QDateTime.currentDateTime())
        self.date.show()
        self.date.setFocus()
        self.modifiee.emit()

    def marquer_enregistree(self, photo: Photo) -> None:
        """La ligne de la photo vient d'être écrite : elle devient la version enregistrée."""
        self.photo = photo
        self.donnees = None
        self.blockSignals(True)
        self.date_a_enregistrer.hide()
        self.date.setDateTime(QDateTime(photo.date_photo))
        self.date.show()
        self.legende.setText(photo.legende)
        self.miniature.setToolTip("Ouvrir la photo")
        self.blockSignals(False)

    @property
    def date_choisie(self) -> datetime | None:
        """Date et heure saisies, à la minute ; None : celles de l'enregistrement."""
        if self.date.isHidden():
            return None
        return self.date.dateTime().toPython().replace(second=0, microsecond=0)

    @property
    def a_enregistrer(self) -> bool:
        if self.photo is None:
            return True
        legende = " ".join(self.legende.text().split())
        return self.date_choisie != self.photo.date_photo or legende != self.photo.legende

    def ouvrir(self) -> None:
        """Ouvre la photo enregistrée dans la visionneuse du système."""
        if self.photo is not None:
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.journal.chemin_image(self.photo.fichier))))


class ZonePhotos(QWidget):
    """Photos du projet et de la période affichés, avec les ajouts et corrections en attente."""

    modifiee = Signal()

    def __init__(self, journal: JournalPhotos, horloge=datetime.now, parent=None):
        super().__init__(parent)
        self.journal = journal
        self.horloge = horloge
        self.retirees: list[Photo] = []   # photos enregistrées retirées, écrites à l'enregistrement
        self.setAcceptDrops(True)

        self.titre = QLabel("Photos", objectName="titre_section")
        self.bouton_ajouter = QPushButton("📷 Ajouter…", objectName="petit")
        self.bouton_ajouter.setToolTip("Ajouter des photos. Aussi : glisser-déposer, ou Ctrl+V d'une capture.")
        self.bouton_ajouter.clicked.connect(self.choisir_fichiers)
        entete = QHBoxLayout()
        entete.addWidget(self.titre, 1)
        entete.addWidget(self.bouton_ajouter)

        self.vide = QLabel("Aucune photo sur la période. Glisser une image ici, ou Ctrl+V.")
        self.vide.setProperty("etiquette", True)
        self.lignes_widget = QWidget()
        self.lignes = QVBoxLayout(self.lignes_widget)
        self.lignes.setContentsMargins(0, 0, 0, 0)
        self.lignes.addWidget(self.vide)
        self.lignes.addStretch()
        defilement = QScrollArea(widgetResizable=True)
        defilement.setWidget(self.lignes_widget)
        defilement.setMaximumHeight(settings.HAUTEUR_ZONE_PHOTOS_PX)
        # Au moins une ligne entière visible, même fenêtre réduite (miniature + cadre).
        defilement.setMinimumHeight(settings.TAILLE_MINIATURE_PX + 8 + 2 * defilement.frameWidth() + 4)
        self.info = QLabel(objectName="info", wordWrap=True)
        self.info.hide()

        disposition = QVBoxLayout(self)
        disposition.setContentsMargins(0, 0, 0, 0)
        disposition.addLayout(entete)
        disposition.addWidget(defilement)
        disposition.addWidget(self.info)

    # ─── Affichage ───────────────────────────────────────────────────────────

    def lignes_photos(self) -> list[LignePhoto]:
        return [self.lignes.itemAt(i).widget() for i in range(self.lignes.count())
                if isinstance(self.lignes.itemAt(i).widget(), LignePhoto)]

    @property
    def a_enregistrer(self) -> bool:
        return bool(self.retirees) or any(ligne.a_enregistrer for ligne in self.lignes_photos())

    def afficher(self, photos: list[Photo], client: str, projet: str, debut: date, fin: date) -> None:
        """Remplace les lignes par les photos enregistrées du projet sur la période."""
        self.retirees = []
        for ligne in self.lignes_photos():
            ligne.setParent(None)
            ligne.deleteLater()
        for photo in photos_du_projet(photos, client, projet, debut, fin):
            self._ajouter_ligne(LignePhoto(self.journal, photo=photo))
        self._mettre_a_jour_titre()

    def _ajouter_ligne(self, ligne: LignePhoto) -> None:
        ligne.modifiee.connect(self.modifiee)
        ligne.retrait_demande.connect(self._retirer)
        self.lignes.insertWidget(self.lignes.count() - 1, ligne)   # avant l'espace final
        self._mettre_a_jour_titre()

    def _mettre_a_jour_titre(self) -> None:
        nombre = len(self.lignes_photos())
        self.titre.setText(f"Photos ({nombre})")
        self.vide.setVisible(nombre == 0)

    def message(self, texte: str) -> None:
        self.info.setText(texte)
        self.info.setVisible(bool(texte))

    # ─── Ajout ───────────────────────────────────────────────────────────────

    def ajouter_donnees(self, donnees: bytes) -> None:
        """Ajoute une photo nouvelle. FormatRefuse si l'image n'est pas acceptée."""
        controler_image(donnees)
        self._ajouter_ligne(LignePhoto(self.journal, donnees=donnees))
        self.modifiee.emit()

    def ajouter_fichiers(self, chemins: list[Path]) -> None:
        """Ajoute les fichiers acceptés ; un seul message pour ceux qui sont refusés."""
        refuses = []
        for chemin in chemins:
            try:
                self.ajouter_donnees(Path(chemin).read_bytes())
            except (OSError, FormatRefuse) as erreur:
                refuses.append(f"{Path(chemin).name} : {erreur}")
        if refuses:
            QMessageBox.warning(self, settings.NOM_APPLICATION, "Photo(s) non ajoutée(s) :\n" + "\n".join(refuses))

    def ajouter_image(self, image: QImage) -> None:
        """Image collée (Ctrl+V) : enregistrée en PNG."""
        if image.isNull():
            return
        self.ajouter_donnees(image_en_png(image))

    def choisir_fichiers(self) -> None:
        chemins, _ = QFileDialog.getOpenFileNames(self, "Ajouter des photos", "", FILTRE_IMAGES)
        self.ajouter_fichiers([Path(chemin) for chemin in chemins])

    def accepte(self, mime) -> bool:
        if mime.hasImage():
            return True
        return mime.hasUrls() and any(url.isLocalFile() for url in mime.urls())

    @staticmethod
    def contient_images(mime) -> bool:
        """Image, ou fichiers image locaux : à ajouter aux photos plutôt qu'au texte de la note."""
        if mime.hasImage():
            return True
        fichiers = [url for url in mime.urls() if url.isLocalFile()]
        return bool(fichiers) and all(Path(url.toLocalFile()).suffix.lower() in EXTENSIONS_IMAGES
                                      for url in fichiers)

    def deposer(self, mime) -> None:
        """Fichiers déposés en priorité (originaux), sinon l'image elle-même."""
        fichiers = [Path(url.toLocalFile()) for url in mime.urls() if url.isLocalFile()]
        if fichiers:
            self.ajouter_fichiers(fichiers)
        elif mime.hasImage():
            self.ajouter_image(QImage(mime.imageData()))

    def dragEnterEvent(self, evenement) -> None:
        if self.isEnabled() and self.accepte(evenement.mimeData()):
            evenement.acceptProposedAction()

    def dropEvent(self, evenement) -> None:
        self.deposer(evenement.mimeData())
        evenement.acceptProposedAction()

    # ─── Retrait ─────────────────────────────────────────────────────────────

    def _retirer(self, ligne: LignePhoto) -> None:
        if ligne.photo is not None:
            reponse = QMessageBox.question(self, settings.NOM_APPLICATION,
                                           "Retirer cette photo du suivi ?\n"
                                           "Le fichier reste dans le dossier photos.")
            if reponse != QMessageBox.Yes:
                return
            self.retirees.append(ligne.photo)
        ligne.setParent(None)
        ligne.deleteLater()
        self._mettre_a_jour_titre()
        self.modifiee.emit()

    # ─── Enregistrement ──────────────────────────────────────────────────────

    def enregistrer(self, client: str, projet: str) -> list[Photo]:
        """Écrit les photos nouvelles, corrigées et retirées ; rend les lignes écrites.

        Image d'abord, ligne du journal ensuite (ADR 006). OSError / ValueError en cas d'échec :
        ce qui est déjà écrit est marqué comme enregistré, le reste reste en attente."""
        ecrites = []
        while self.retirees:
            photo = replace(self.retirees[0], horodatage=self.horloge().replace(microsecond=0), retiree=True)
            self.journal.ajouter(photo)
            ecrites.append(photo)
            self.retirees.pop(0)
        for ligne in self.lignes_photos():
            if not ligne.a_enregistrer:
                continue
            moment = self.horloge().replace(microsecond=0)
            date_photo = ligne.date_choisie or moment.replace(second=0)
            legende = " ".join(ligne.legende.text().split())
            if ligne.photo is None:
                fichier = self.journal.enregistrer_image(ligne.donnees, moment)
                photo = Photo(horodatage=moment, fichier=fichier, client=client, projet=projet,
                              date_photo=date_photo, legende=legende)
            else:
                photo = replace(ligne.photo, horodatage=moment, date_photo=date_photo, legende=legende)
            self.journal.ajouter(photo)
            ecrites.append(photo)
            ligne.marquer_enregistree(photo)
        return ecrites
