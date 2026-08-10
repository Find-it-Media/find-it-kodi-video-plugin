"""Kodi directory rendering functions."""

from typing import Iterable

from .contextmenus import add_menu
from .listitems import folder_item


class Directory:
    def __init__(self, handle: int, preferred_view_mode=None):
        self.handle = handle
        self.count = 0
        self.content_type = "videos"
        self.preferred_view_mode = preferred_view_mode
        # Estuary only exposes its Wall view for recognised content types.
        # Default every Find It directory to videos; media routes replace this
        # with their more specific content type before the listing is closed.
        import xbmcplugin

        xbmcplugin.setContent(self.handle, self.content_type)

    def add(self, url: str, item, folder: bool = True, context=()) -> None:
        import xbmcplugin

        add_menu(item, context)
        xbmcplugin.addDirectoryItem(self.handle, url, item, isFolder=folder)
        self.count += 1

    def folder(self, label: str, url: str, context=(), artwork=None) -> None:
        self.add(url, folder_item(label, artwork), True, context)

    def playable(self, label: str, url: str, context=()) -> None:
        item = folder_item(label)
        item.setProperty("IsPlayable", "true")
        self.add(url, item, False, context)

    def message(self, label: str) -> None:
        item = folder_item(label)
        item.setProperty("IsPlayable", "false")
        self.add("", item, False)

    def content(self, value: str) -> None:
        import xbmcplugin

        self.content_type = value
        xbmcplugin.setContent(self.handle, value)

    def finish(self, succeeded: bool = True, update_listing: bool = False) -> None:
        import xbmcplugin

        # Re-assert the content type immediately before committing the
        # directory. Some Kodi skins initialise the list control after the
        # plugin starts and can otherwise discard an early setContent call.
        xbmcplugin.setContent(self.handle, self.content_type)
        xbmcplugin.endOfDirectory(self.handle, succeeded=succeeded, updateListing=update_listing)
        if self.preferred_view_mode:
            import xbmc

            # endOfDirectory queues the container update. Give Kodi a moment
            # to expose the new controls, then synchronously select Wall.
            xbmc.sleep(100)
            xbmc.executebuiltin(
                "Container.SetViewMode({})".format(self.preferred_view_mode),
                True,
            )
