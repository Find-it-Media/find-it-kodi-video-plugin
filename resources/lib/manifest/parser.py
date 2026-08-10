"""Tolerant Stremio manifest normalisation."""

from typing import Any, Mapping

from ..exceptions import ManifestValidationError
from ..discovery.grouping import infer_category, infer_provider
from ..models.manifest import CatalogDefinition, CatalogExtra, Manifest, ResourceCapability
from ..util.text import integer, optional_text, text_list


def _require_mapping(payload: Any, label: str) -> Mapping[str, Any]:
    if not isinstance(payload, Mapping):
        raise ManifestValidationError("{} must be a JSON object".format(label))
    return payload


def _resource(value: Any, manifest_types: list) -> ResourceCapability:
    if isinstance(value, str) and value.strip():
        return ResourceCapability(name=value.strip(), types=list(manifest_types), raw=value)
    raw = _require_mapping(value, "Manifest resource")
    name = optional_text(raw.get("name"))
    if not name:
        raise ManifestValidationError("Manifest resource is missing a name")
    return ResourceCapability(
        name=name,
        types=text_list(raw.get("types")) or list(manifest_types),
        id_prefixes=text_list(raw.get("idPrefixes")),
        raw=dict(raw),
    )


def _extra(value: Any) -> CatalogExtra:
    raw = _require_mapping(value, "Catalogue extra")
    name = optional_text(raw.get("name"))
    if not name:
        raise ManifestValidationError("Catalogue extra is missing a name")
    required = bool(raw.get("isRequired", raw.get("required", False)))
    return CatalogExtra(
        name=name,
        options=text_list(raw.get("options")),
        required=required,
        default=optional_text(raw.get("default")),
        options_limit=integer(raw.get("optionsLimit")),
        raw=dict(raw),
    )


def _catalog(value: Any, order: int) -> CatalogDefinition:
    raw = _require_mapping(value, "Catalogue")
    catalog_id = optional_text(raw.get("id"))
    media_type = optional_text(raw.get("type"))
    if not catalog_id or not media_type:
        raise ManifestValidationError("Catalogue must include string id and type")
    name = optional_text(raw.get("name")) or catalog_id
    hints = raw.get("behaviorHints") if isinstance(raw.get("behaviorHints"), Mapping) else {}
    show_in_home = raw.get("showInHome", hints.get("showInHome"))
    if show_in_home is not None:
        show_in_home = bool(show_in_home)
    extras = []
    for extra_value in raw.get("extra") or []:
        try:
            extras.append(_extra(extra_value))
        except ManifestValidationError:
            # Unknown malformed optional extras do not invalidate the catalogue.
            continue
    return CatalogDefinition(
        id=catalog_id,
        type=media_type,
        name=name,
        extra=extras,
        page_size=integer(raw.get("pageSize")),
        show_in_home=show_in_home,
        display_order=order,
        provider=infer_provider(catalog_id, name),
        category=infer_category(catalog_id, name, [item.name for item in extras]),
        raw=dict(raw),
    )


def parse_manifest(payload: Any) -> Manifest:
    raw = _require_mapping(payload, "Manifest")
    manifest_id = optional_text(raw.get("id"))
    name = optional_text(raw.get("name"))
    if not manifest_id or not name:
        raise ManifestValidationError("Manifest must include string id and name")
    types = text_list(raw.get("types"))
    resources = []
    for value in raw.get("resources") or []:
        try:
            resources.append(_resource(value, types))
        except ManifestValidationError:
            continue
    catalogs = []
    for order, value in enumerate(raw.get("catalogs") or []):
        try:
            catalogs.append(_catalog(value, order))
        except ManifestValidationError:
            continue
    if catalogs and not any(resource.name == "catalog" for resource in resources):
        # Real-world manifests occasionally omit the redundant resource entry.
        resources.append(ResourceCapability("catalog", types=list(types), raw="inferred"))
    if not types:
        types = list(dict.fromkeys(catalog.type for catalog in catalogs))
    return Manifest(
        id=manifest_id,
        name=name,
        version=optional_text(raw.get("version")),
        description=optional_text(raw.get("description")),
        logo=optional_text(raw.get("logo")),
        background=optional_text(raw.get("background")),
        types=types,
        resources=resources,
        catalogs=catalogs,
        raw=dict(raw),
    )
