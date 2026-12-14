"""Détection des absences : veille, session verrouillée (CDC étape 6).

Trois sources, qui alimentent toutes DetecteurAbsence.signaler(raison, actif) :
- secours, sur les deux OS : un relevé d'horloge toutes les 30 s. Un saut de plus
  de detection_absence_min veut dire que le PC dormait (les minuteurs Qt s'arrêtent
  pendant la veille) ;
- Linux : D-Bus — org.freedesktop.login1 (veille), org.gnome.ScreenSaver (verrouillage) ;
- Windows : messages WM_WTSSESSION_CHANGE (verrouillage) et WM_POWERBROADCAST (veille),
  reçus par une fenêtre invisible (ctypes, aucune dépendance).

L'absence commence quand la première raison devient active et se termine quand
toutes sont retombées. Le détecteur ne décide rien : l'Application transmet au moteur.

Dernière activité (ticket #2) : le verrouillage automatique arrive après N minutes sans
clavier ni souris. Au début d'une absence, le détecteur relève donc aussi l'heure de la
dernière action de l'utilisateur (GNOME : org.gnome.Mutter.IdleMonitor ; Windows :
GetLastInputInfo) : c'est elle qui sert de début à la pause. Verrouillage à la main :
la dernière action est l'appui sur les touches, les deux heures sont confondues.
"""

import sys
import time
from datetime import datetime, timedelta
from typing import Callable

from PySide6.QtCore import QObject, QTimer, Signal, Slot, SLOT

from pointeuse import evenements, settings

RAISON_VERROU = "verrouillage"
RAISON_VEILLE = "veille"

# (raison, actif) → nature de l'événement noté dans le journal des événements
NATURES = {
    (RAISON_VERROU, True): evenements.VERROUILLAGE,
    (RAISON_VERROU, False): evenements.DEVERROUILLAGE,
    (RAISON_VEILLE, True): evenements.VEILLE,
    (RAISON_VEILLE, False): evenements.REVEIL,
}


class DetecteurAbsence(QObject):
    """Émet absence_commencee(debut, derniere_activite) puis absence_terminee(fin), en datetime local.

    debut : verrouillage / veille signalé par l'OS ; derniere_activite : dernière action
    clavier / souris avant lui, ou None si l'OS ne la donne pas.

    Émet aussi evenement(nature, moment) pour chaque verrouillage / déverrouillage /
    veille / réveil, même pendant la fenêtre « retour d'absence » (journal des événements).
    """

    absence_commencee = Signal(object, object)
    absence_terminee = Signal(object)
    evenement = Signal(str, object)

    def __init__(self, seuil_min: Callable[[], int], horloge: Callable[[], datetime] = datetime.now,
                 epoque: Callable[[], float] = time.time,
                 inactivite_s: Callable[[], float | None] = lambda: None, parent=None):
        super().__init__(parent)
        self.seuil_min = seuil_min      # fonction : le réglage peut changer à chaud
        self.horloge = horloge
        self.epoque = epoque            # secondes UTC : pas de faux saut au changement d'heure
        self.inactivite_s = inactivite_s   # secondes sans clavier ni souris, None si inconnu
        self.raisons: set[str] = set()
        self.suspendu = False           # vrai pendant la fenêtre « retour d'absence »
        self._dernier_releve: tuple[float, datetime] | None = None
        self._activite_au_releve: datetime | None = None   # dernière activité vue au dernier relevé
        self.minuteur = QTimer(self, interval=settings.RELEVE_HORLOGE_S * 1000)
        self.minuteur.timeout.connect(self.relever)

    def demarrer(self) -> None:
        self.relever()
        self.minuteur.start()

    @property
    def en_absence(self) -> bool:
        return len(self.raisons) > 0

    # ─── Sources ─────────────────────────────────────────────────────────────

    def signaler(self, raison: str, actif: bool) -> None:
        """Appelé par les sources OS : verrouillage / veille qui commence ou finit."""
        maintenant = self.horloge()
        if (raison, actif) in NATURES:
            self.evenement.emit(NATURES[(raison, actif)], maintenant)
        if self.suspendu:
            return
        if actif:
            deja = self.en_absence
            self.raisons.add(raison)
            if not deja:
                self.absence_commencee.emit(maintenant, self.derniere_activite(maintenant))
        elif raison in self.raisons:
            self.raisons.discard(raison)
            if not self.en_absence:
                self.absence_terminee.emit(maintenant)
        self._dernier_releve = (self.epoque(), maintenant)

    def relever(self) -> None:
        """Solution de secours : un trou dans les relevés = le PC dormait."""
        epoque, maintenant = self.epoque(), self.horloge()
        precedent = self._dernier_releve
        activite_avant = self._activite_au_releve
        self._dernier_releve = (epoque, maintenant)
        self._activite_au_releve = None
        if precedent is None or self.suspendu or self.en_absence:
            return   # une absence signalée par l'OS est déjà en cours : on attend sa fin
        if epoque - precedent[0] >= self.seuil_min() * 60:
            self.evenement.emit(evenements.VEILLE, precedent[1])
            self.evenement.emit(evenements.REVEIL, maintenant)
            self.absence_commencee.emit(precedent[1], activite_avant)
            self.absence_terminee.emit(maintenant)
            return
        # Relevé normal : on garde la dernière activité, au cas où le PC s'endorme d'ici le suivant.
        self._activite_au_releve = self.derniere_activite(maintenant)

    def derniere_activite(self, maintenant: datetime) -> datetime | None:
        """Heure de la dernière action clavier / souris, ou None si l'OS ne la donne pas."""
        try:
            secondes = self.inactivite_s()
        except (OSError, ValueError, TypeError, AttributeError):   # API absente ou réponse illisible
            return None
        if secondes is None or secondes < 0:
            return None
        return maintenant - timedelta(seconds=secondes)

    def suspendre(self, suspendu: bool) -> None:
        """Pendant la fenêtre « retour d'absence », le temps compte déjà dans l'absence."""
        self.suspendu = suspendu
        self.raisons.clear()
        self._dernier_releve = (self.epoque(), self.horloge())


# ─── Linux : D-Bus ───────────────────────────────────────────────────────────

class SourceDBus(QObject):
    """Veille (login1, bus système) et verrouillage (GNOME, bus de session)."""

    def __init__(self, detecteur: DetecteurAbsence, parent=None):
        super().__init__(parent)
        self.detecteur = detecteur
        self.connectee = False
        try:
            from PySide6.QtDBus import QDBusConnection
        except ImportError:
            return
        session = QDBusConnection.sessionBus()
        systeme = QDBusConnection.systemBus()
        verrou = session.isConnected() and session.connect(
            "org.gnome.ScreenSaver", "/org/gnome/ScreenSaver", "org.gnome.ScreenSaver",
            "ActiveChanged", self, SLOT("verrouillage(bool)"))
        veille = systeme.isConnected() and systeme.connect(
            "org.freedesktop.login1", "/org/freedesktop/login1", "org.freedesktop.login1.Manager",
            "PrepareForSleep", self, SLOT("veille(bool)"))
        self.connectee = bool(verrou or veille)

    @Slot(bool)
    def verrouillage(self, actif: bool) -> None:
        self.detecteur.signaler(RAISON_VERROU, actif)

    @Slot(bool)
    def veille(self, actif: bool) -> None:
        self.detecteur.signaler(RAISON_VEILLE, actif)


# ─── Windows : messages de session et d'alimentation ─────────────────────────

WM_WTSSESSION_CHANGE = 0x02B1
WTS_SESSION_LOCK = 0x7
WTS_SESSION_UNLOCK = 0x8
WM_POWERBROADCAST = 0x0218
PBT_APMSUSPEND = 0x4
PBT_APMRESUMESUSPEND = 0x7
PBT_APMRESUMEAUTOMATIC = 0x12
NOTIFY_FOR_THIS_SESSION = 0


def traduire_message_windows(message: int, wparam: int) -> tuple[str, bool] | None:
    """(raison, actif) pour un message Windows qui nous intéresse, sinon None."""
    if message == WM_WTSSESSION_CHANGE:
        if wparam == WTS_SESSION_LOCK:
            return RAISON_VERROU, True
        if wparam == WTS_SESSION_UNLOCK:
            return RAISON_VERROU, False
    if message == WM_POWERBROADCAST:
        if wparam == PBT_APMSUSPEND:
            return RAISON_VEILLE, True
        if wparam in (PBT_APMRESUMESUSPEND, PBT_APMRESUMEAUTOMATIC):
            return RAISON_VEILLE, False
    return None


def creer_source_windows(detecteur: DetecteurAbsence):
    """Fenêtre invisible abonnée aux notifications de session. None si indisponible."""
    import ctypes
    from ctypes import wintypes

    from PySide6.QtWidgets import QWidget

    class FenetreWindows(QWidget):
        def nativeEvent(self, type_evenement, message):
            try:
                msg = wintypes.MSG.from_address(int(message))
                evenement = traduire_message_windows(msg.message, msg.wParam)
                if evenement is not None:
                    detecteur.signaler(*evenement)
            except (ValueError, TypeError, OSError):
                pass   # message illisible : la solution de secours reste active
            return False, 0

    fenetre = FenetreWindows()
    try:
        ok = ctypes.windll.wtsapi32.WTSRegisterSessionNotification(
            wintypes.HWND(int(fenetre.winId())), NOTIFY_FOR_THIS_SESSION)
    except (AttributeError, OSError):
        ok = False
    if not ok:
        fenetre.deleteLater()
        return None
    return fenetre


# ─── Inactivité : temps depuis la dernière action clavier / souris ───────────

def _inactivite_gnome() -> float | None:
    """GNOME (X11 ou Wayland) : org.gnome.Mutter.IdleMonitor.GetIdletime, en ms."""
    from PySide6.QtDBus import QDBusConnection, QDBusInterface, QDBusMessage

    session = QDBusConnection.sessionBus()
    if not session.isConnected():
        return None
    moniteur = QDBusInterface("org.gnome.Mutter.IdleMonitor", "/org/gnome/Mutter/IdleMonitor/Core",
                              "org.gnome.Mutter.IdleMonitor", session)
    reponse = moniteur.call("GetIdletime")
    if reponse.type() != QDBusMessage.ReplyMessage or not reponse.arguments():
        return None
    return int(reponse.arguments()[0]) / 1000


def _inactivite_windows() -> float | None:
    """Windows : GetLastInputInfo, comparé à GetTickCount (ms, reboucle tous les 49 jours)."""
    import ctypes
    from ctypes import wintypes

    class LASTINPUTINFO(ctypes.Structure):
        _fields_ = [("cbSize", wintypes.UINT), ("dwTime", wintypes.DWORD)]

    info = LASTINPUTINFO()
    info.cbSize = ctypes.sizeof(LASTINPUTINFO)
    if not ctypes.windll.user32.GetLastInputInfo(ctypes.byref(info)):
        return None
    ecart = (ctypes.windll.kernel32.GetTickCount() - info.dwTime) & 0xFFFFFFFF
    return ecart / 1000


def creer_mesure_inactivite() -> Callable[[], float | None]:
    """Fonction qui rend les secondes d'inactivité de l'utilisateur, ou None si l'OS ne sait pas."""
    if sys.platform.startswith("linux"):
        try:
            import PySide6.QtDBus  # noqa: F401
        except ImportError:
            return lambda: None
        return _inactivite_gnome
    if sys.platform == "win32":
        return _inactivite_windows
    return lambda: None


def creer_sources(detecteur: DetecteurAbsence) -> list:
    """Sources propres à l'OS ; la solution de secours (relever) marche dans tous les cas."""
    sources = []
    if sys.platform.startswith("linux"):
        source = SourceDBus(detecteur)
        if source.connectee:
            sources.append(source)
    elif sys.platform == "win32":
        source = creer_source_windows(detecteur)
        if source is not None:
            sources.append(source)
    return sources
