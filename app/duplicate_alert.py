import array
import io
import logging
import os
import threading
import time
import wave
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

# chimes.wav is mastered very quietly (peak ~6% of full scale, RMS ~288 vs
# ~1900 for Windows' own Alarm01.wav), so it's boosted in memory before
# playing. 6x (~+15.5 dB) brings it to the level of the stock Windows alarms;
# samples are clipped, so raising this further only adds distortion.
_ALARM_GAIN = 6
_alarm_bytes = None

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


def _load_alarm() -> bytes:
    """Returns chimes.wav as an in-memory WAV with _ALARM_GAIN applied."""
    global _alarm_bytes
    if _alarm_bytes is None:
        with wave.open(_ALARM_WAV, "rb") as src:
            params = src.getparams()
            frames = src.readframes(src.getnframes())
        if params.sampwidth == 2:
            samples = array.array("h", frames)
            for i, s in enumerate(samples):
                samples[i] = max(-32768, min(32767, s * _ALARM_GAIN))
            frames = samples.tobytes()
        buf = io.BytesIO()
        with wave.open(buf, "wb") as dst:
            dst.setparams(params)
            dst.writeframes(frames)
        _alarm_bytes = buf.getvalue()
    return _alarm_bytes


def _play_alarm():
    """Audible beep-beep pulses, on top of the Windows notification itself:
    the notification's own sound plays once and can be missed if the user
    isn't next to the PC, so this repeats until it's hard to miss."""
    for _ in range(5):
        try:
            # No SND_ASYNC flag = synchronous (winsound has no SND_SYNC constant).
            winsound.PlaySound(_load_alarm(), winsound.SND_MEMORY)
        except Exception:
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
