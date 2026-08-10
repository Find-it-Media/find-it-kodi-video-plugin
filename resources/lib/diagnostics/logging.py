"""Central logger that redacts endpoints and sensitive headers."""

import logging
from typing import Mapping

from ..util.security import redact_headers, redact_url


class SafeLogger:
    def __init__(self, name: str = "plugin.video.findit", debug: bool = False):
        self._logger = logging.getLogger(name)
        self._debug = debug

    def debug(self, message: str, *args: object) -> None:
        if self._debug:
            self._emit(logging.DEBUG, message, *args)

    def info(self, message: str, *args: object) -> None:
        self._emit(logging.INFO, message, *args)

    def warning(self, message: str, *args: object) -> None:
        self._emit(logging.WARNING, message, *args)

    def error(self, message: str, *args: object, **kwargs: object) -> None:
        self._emit(logging.ERROR, message, *args)

    def request(self, url: str, headers: Mapping[str, object] = None) -> None:
        self.debug("GET %s headers=%s", redact_url(url), redact_headers(headers or {}))

    def _emit(self, level: int, message: str, *args: object) -> None:
        rendered = message % args if args else message
        try:
            import xbmc

            kodi_level = {
                logging.DEBUG: xbmc.LOGDEBUG,
                logging.INFO: xbmc.LOGINFO,
                logging.WARNING: xbmc.LOGWARNING,
                logging.ERROR: xbmc.LOGERROR,
            }[level]
            xbmc.log("[Find It] " + rendered, kodi_level)
        except (ImportError, AttributeError):
            self._logger.log(level, rendered)
