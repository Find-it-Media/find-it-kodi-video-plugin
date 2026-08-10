"""Optional playback provider contract."""

from abc import ABC, abstractmethod


class PlaybackProvider(ABC):
    @abstractmethod
    def can_play(self, media_item, episode=None) -> bool:
        raise NotImplementedError

    @abstractmethod
    def resolve(self, media_item, episode=None):
        raise NotImplementedError
