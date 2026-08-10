"""Kodi localisation access with readable fallbacks for development."""

LABEL_IDS = {
    "Discover": 30100,
    "Movies": 30101,
    "TV Shows": 30102,
    "Anime": 30103,
    "Search": 30104,
    "Lists": 30105,
    "Genres": 30106,
    "Years": 30107,
    "Languages": 30108,
    "Providers": 30109,
    "Favourites": 30110,
    "Recently Viewed": 30111,
    "Search History": 30112,
    "Manifest Inspector": 30113,
    "Raw Manifest": 30114,
    "Settings": 30115,
    "Featured": 30116,
    "All Catalogues": 30117,
    "Next Page >": 30118,
    "Specials": 30119,
    "Information": 30120,
    "Trailer": 30121,
    "Appears In Lists": 30122,
    "IDs & Sources": 30123,
    "Raw Metadata": 30124,
    "Seasons": 30125,
    "Search Everything": 30126,
    "Search Movies": 30127,
    "Search TV Shows": 30128,
    "Search Anime": 30129,
    "Play": 30130,
    "Choose Stream": 30131,
    "Filter Catalogue": 30132,
    "Refresh Catalogue": 30133,
    "Browse Seasons": 30134,
    "More Options": 30135,
    "Refresh Metadata": 30136,
    "Add to Find It Favourites": 30137,
    "Remove from Find It Favourites": 30138,
    "Smart Picks": 30139,
    "Most Recommended": 30140,
    "Seen Everywhere": 30141,
    "Catalogue Intersections": 30142,
    "More Like This": 30143,
    "< Previous Page": 30144,
    "Export Favourites": 30145,
    "Import Favourites": 30146,
    "Rename Catalogue": 30147,
    "Reset Catalogue Name": 30148,
    "Pin Catalogue": 30149,
    "Unpin Catalogue": 30150,
    "Cast": 30151,
}


def tr(label: str) -> str:
    import xbmcaddon

    string_id = LABEL_IDS.get(label)
    if not string_id:
        return label
    value = xbmcaddon.Addon().getLocalizedString(string_id)
    return value or label
