"""Messages (avertissement, question) qui restent au-dessus du panneau.

Le panneau est « toujours au premier plan » (Qt.Tool | Qt.WindowStaysOnTopHint) : une
QMessageBox ordinaire pouvait s'ouvrir derrière lui, invisible et bloquante (ticket #1,
onglet « Insérer / Journée »). Ces messages portent le même drapeau.
"""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QMessageBox, QWidget

from pointeuse import settings


def _boite(parent: QWidget | None, icone, texte: str, boutons) -> QMessageBox:
    boite = QMessageBox(icone, settings.NOM_APPLICATION, texte, boutons, parent)
    boite.setWindowFlag(Qt.WindowStaysOnTopHint, True)
    return boite


def avertir(parent: QWidget | None, texte: str) -> None:
    _boite(parent, QMessageBox.Warning, texte, QMessageBox.Ok).exec()


def demander(parent: QWidget | None, texte: str) -> bool:
    """Question Oui / Non ; vrai si Oui."""
    boite = _boite(parent, QMessageBox.Question, texte, QMessageBox.Yes | QMessageBox.No)
    return boite.exec() == QMessageBox.Yes
