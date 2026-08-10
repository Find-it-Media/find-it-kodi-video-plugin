"""Context-menu command helpers."""


def run_plugin(label: str, url: str):
    return (label, "RunPlugin({})".format(url))


def container_update(label: str, url: str):
    return (label, "Container.Update({})".format(url))


def play_media(label: str, url: str):
    return (label, "PlayMedia({})".format(url))


def add_menu(item, entries) -> None:
    if entries:
        item.addContextMenuItems(list(entries), replaceItems=False)
