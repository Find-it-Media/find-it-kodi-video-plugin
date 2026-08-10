"""Kodi entry point for Find It."""

from resources.lib.router import Router


if __name__ == "__main__":
    Router().dispatch()
