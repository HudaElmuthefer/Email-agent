import logging
import os
import threading
import time
import winsound

logger = logging.getLogger(__name__)

ALERT_TITLE = "تنبيه: مرفق مكرر - E-Mail AI AGENT"

# A short system WAV, repeated, for the beep-beep pulses. Deliberately not
# winsound.Beep()/MessageBeep()/SystemSounds (verified on the target machine:
# all three play nothing there - MessageBeep and SystemSounds share the same
# underlying API - while PlaySound() of an actual file is audible), and not
# winsound.Beep() specifically because that one drives the old PC-speaker
# path rather than the sound card.
_ALARM_WAV = os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Media", "chimes.wav")

# NOTIFYICONDATA's info/title fields are fixed-size WCHAR buffers
# (see pystray/_util/win32.py: szInfo[256], szInfoTitle[64]); a longer
# string doesn't get silently truncated, it raises inside ctypes.
_MAX_MESSAGE_CHARS = 255
_MAX_TITLE_CHARS = 63

_icon = None


def set_icon(icon) -> None:
    """Registers the app's running tray icon (see main.build_tray_icon) so
    notify() can raise alerts through it. Must be called once that icon's
    message loop is running, since a Shell_NotifyIcon notification is shown
    through a live tray icon rather than drawn by the program itself -
    Windows owns both the toast and its sound."""
    global _icon
    _icon = icon


def _truncate(text: str, limit: int) -> str:
    if len(text) <= limit:
        return text
    return text[: limit - 1].rstrip() + "…"


def _play_alarm():
    """Audible beep-beep pulses, on top of the Windows notification itself:
    the notification's own sound plays once and can be missed if the user
    isn't next to the PC, so this repeats until it's hard to miss."""
    for _ in range(5):
        try:
            winsound.PlaySound(_ALARM_WAV, winsound.SND_FILENAME | winsound.SND_SYNC)
        except RuntimeError:
            logger.exception("Could not play duplicate-alert alarm sound")
            break
        time.sleep(0.15)


def _show(text: str):
    _play_alarm()
    if _icon is None:
        logger.warning("Duplicate alert dropped: tray icon not ready yet: %s", text)
        return
    try:
        _icon.notify(_truncate(text, _MAX_MESSAGE_CHARS), _truncate(ALERT_TITLE, _MAX_TITLE_CHARS))
    except Exception:
        logger.exception("Could not show duplicate attachment notification")


def notify(text: str) -> None:
    """Raises the beep-beep alarm and a native Windows notification (Action
    Center toast, with Windows' own notification sound) for a duplicate
    attachment/letter. The full text is always kept in the log; only the
    toast itself is limited to what Windows' notification area can hold.
    Runs on its own thread so the scan can keep going immediately."""
    threading.Thread(target=_show, args=(text,), daemon=True).start()
