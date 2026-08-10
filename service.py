"""Background Trakt scrobbler for playback started by Find It."""

import threading
import time

import xbmc

from resources.lib.kodi.settings import Settings
from resources.lib.trakt import PendingPlayback, PlaybackProgress, TokenStore, TraktClient
from resources.lib.trakt.storage import JsonStore


class FindItPlayer(xbmc.Player):
    def __init__(self, settings):
        super().__init__()
        self.settings = settings
        self.session = {}
        self.pending = PendingPlayback(settings.profile_path / "pending-playback.json")
        self.progress = PlaybackProgress(settings.profile_path / "playback-progress.json")

    def _times(self, ended=False):
        if ended:
            return 1.0, 1.0, 100.0
        try:
            total = float(self.getTotalTime())
            position = float(self.getTime())
            percent = (position / total * 100.0) if total > 0 else 0.0
            return position, total, percent
        except (RuntimeError, TypeError, ValueError, ZeroDivisionError):
            return 0.0, 0.0, 0.0

    def _record(self, ended=False):
        if not self.session:
            return
        position, total, _ = self._times(ended)
        self.progress.update(self.session, position, total, completed=ended)

    def _send(self, action, ended=False):
        if not self.session or not self.settings.trakt_scrobble:
            return
        session = dict(self.session)
        _, _, progress = self._times(ended)

        def worker():
            try:
                client = TraktClient(
                    self.settings.trakt_client_id,
                    self.settings.trakt_client_secret,
                    TokenStore(self.settings.profile_path / "trakt-token.json"),
                    self.settings.timeout,
                )
                client.scrobble(action, session, progress)
            except Exception as exc:
                xbmc.log("[Find It] Trakt scrobble failed: {}".format(exc), xbmc.LOGWARNING)

        threading.Thread(target=worker, daemon=True).start()

    def onAVStarted(self):
        self.session = self.pending.consume()
        self._record()
        self._send("start")

    def onPlayBackPaused(self):
        self._record()
        self._send("pause")

    def onPlayBackResumed(self):
        self._record()
        self._send("start")

    def onPlayBackStopped(self):
        self._record()
        self._send("stop")
        self.session = {}

    def onPlayBackEnded(self):
        self._record(ended=True)
        self._send("stop", ended=True)
        self.session = {}


def run():
    settings = Settings()
    settings.profile_path.mkdir(parents=True, exist_ok=True)
    player = FindItPlayer(settings)
    monitor = xbmc.Monitor()
    xbmc.log("[Find It] background service started", xbmc.LOGINFO)
    started = time.monotonic()
    next_library_check = started + 15
    while not monitor.abortRequested():
        if monitor.waitForAbort(1):
            break
        now = time.monotonic()
        if now >= next_library_check:
            next_library_check = now + 300
            if settings.library_auto_movies or settings.library_auto_shows:
                state = JsonStore(settings.profile_path / "library-auto-state.json")
                value = state.load()
                wall_time = int(time.time())
                interval = settings.library_auto_interval_hours * 3600
                if wall_time - int(value.get("last_trigger") or 0) >= interval:
                    state.save({"last_trigger": wall_time})
                    xbmc.log("[Find It] Scheduling automatic library export", xbmc.LOGINFO)
                    xbmc.executebuiltin(
                        "RunPlugin(plugin://plugin.video.findit/?action=library_auto_export&auto=1)"
                    )
    xbmc.log("[Find It] background service stopped", xbmc.LOGINFO)
    del player


if __name__ == "__main__":
    run()
