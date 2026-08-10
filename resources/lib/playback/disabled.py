"""Initial metadata-only playback provider."""

from .base import PlaybackProvider


class DisabledPlaybackProvider(PlaybackProvider):
    def can_play(self, media_item, episode=None) -> bool:
        return False

    def resolve(self, media_item, episode=None):
        return None
