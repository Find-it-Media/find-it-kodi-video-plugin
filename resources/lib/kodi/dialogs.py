"""Kodi dialog and notification adapters."""


def notification(message: str, heading: str = "Find It") -> None:
    import xbmcgui

    xbmcgui.Dialog().notification(heading, message)


def error(message: str) -> None:
    import xbmcgui

    xbmcgui.Dialog().ok("Find It", message)


def confirm(message: str) -> bool:
    import xbmcgui

    return bool(xbmcgui.Dialog().yesno("Find It", message))


def prompt(heading: str, default: str = ""):
    import xbmcgui

    value = xbmcgui.Dialog().input(heading, defaultt=default)
    return value.strip() if value else ""


def select(heading: str, options):
    import xbmcgui

    return xbmcgui.Dialog().select(heading, list(options))


def text_viewer(heading: str, text: str) -> None:
    import xbmcgui

    xbmcgui.Dialog().textviewer(heading, text)


def media_information(item, play_url: str = "", browse_url: str = "") -> bool:
    import xbmcgui

    from .listitems import media_item

    return bool(xbmcgui.Dialog().info(media_item(item, play_url, browse_url)))


def episode_information(episode, show_title: str = "", play_url: str = "", fallback_artwork=None) -> bool:
    import xbmcgui

    from .listitems import episode_item

    return bool(
        xbmcgui.Dialog().info(
            episode_item(episode, show_title, play_url, fallback_artwork)
        )
    )
