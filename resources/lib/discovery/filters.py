"""Dynamic filter and cross-catalogue option discovery."""

import re
from dataclasses import dataclass
from typing import Iterable, List, Tuple

from ..models.manifest import CatalogDefinition


YEAR_NAMES = {"year", "release_year", "releaseyear", "released"}
LANGUAGE_NAMES = {"language", "lang", "audio_language", "original_language"}


@dataclass(frozen=True)
class FilterOption:
    name: str
    value: str
    catalogs: Tuple[CatalogDefinition, ...]


def catalog_filter_options(catalog: CatalogDefinition) -> dict:
    return {extra.name: list(extra.options) for extra in catalog.extra if extra.options}


def union_options(
    catalogs: Iterable[CatalogDefinition], extra_names: Iterable[str]
) -> List[FilterOption]:
    accepted = {name.lower() for name in extra_names}
    values = {}
    order = []
    for catalog in catalogs:
        for extra in catalog.extra:
            if extra.name.lower() not in accepted:
                continue
            for option in extra.options:
                key = option.casefold()
                if key not in values:
                    values[key] = [option, []]
                    order.append(key)
                values[key][1].append(catalog)
    return [FilterOption(values[key][0], values[key][0], tuple(values[key][1])) for key in order]


def genre_options(catalogs: Iterable[CatalogDefinition]) -> List[FilterOption]:
    return union_options(catalogs, {"genre"})


def year_options(catalogs: Iterable[CatalogDefinition]) -> List[FilterOption]:
    values = []
    for catalog in catalogs:
        for extra in catalog.extra:
            if not is_year_extra(extra):
                continue
            for option in extra.options:
                existing = next((item for item in values if item[0].casefold() == option.casefold()), None)
                if existing:
                    existing[1].append(catalog)
                else:
                    values.append([option, [catalog]])
    options = [FilterOption(value, value, tuple(matches)) for value, matches in values]
    return sorted(
        [item for item in options if re.fullmatch(r"(?:18|19|20|21)\d{2}", item.value)],
        key=lambda item: int(item.value),
        reverse=True,
    )


def language_options(catalogs: Iterable[CatalogDefinition]) -> List[FilterOption]:
    values = []
    for catalog in catalogs:
        for extra in catalog.extra:
            if not is_language_extra(catalog, extra):
                continue
            for option in extra.options:
                existing = next((item for item in values if item[0].casefold() == option.casefold()), None)
                if existing:
                    existing[1].append(catalog)
                else:
                    values.append([option, [catalog]])
    return [FilterOption(value, value, tuple(matches)) for value, matches in values]


def is_year_extra(extra) -> bool:
    if extra.name.lower() in YEAR_NAMES:
        return True
    return bool(extra.options) and all(
        re.fullmatch(r"(?:18|19|20|21)\d{2}", value) for value in extra.options
    )


def is_language_extra(catalog: CatalogDefinition, extra) -> bool:
    if extra.name.lower() in LANGUAGE_NAMES:
        return True
    signal = "{} {}".format(catalog.id, catalog.name).lower()
    return bool(extra.options) and any(term in signal for term in ("language", "languages", " lang", "lang."))


def matching_extra(catalog: CatalogDefinition, kind: str, value: str):
    for extra in catalog.extra:
        if value not in extra.options:
            continue
        if kind == "genre" and extra.name.lower() == "genre":
            return extra
        if kind == "year" and is_year_extra(extra):
            return extra
        if kind == "language" and is_language_extra(catalog, extra):
            return extra
    return None
