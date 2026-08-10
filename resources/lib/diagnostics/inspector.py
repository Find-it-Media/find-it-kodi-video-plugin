"""Structured diagnostic summaries."""

from ..manifest.capabilities import CapabilityAnalyzer
from ..util.security import redact_url


def manifest_summary(result) -> dict:
    summary = CapabilityAnalyzer(result.manifest).summary()
    return {
        "Name": result.manifest.name,
        "ID": result.manifest.id,
        "Version": result.manifest.version,
        "Description": result.manifest.description,
        "Base URL": redact_url(result.base_url + "/manifest.json") if result.base_url else "Multiple configured manifests",
        "Media Types": summary.media_types,
        "Resources": summary.resources,
        "Catalogue Count": summary.catalog_count,
        "Searchable Catalogue Count": summary.searchable_count,
        "Paginated Catalogue Count": summary.paginated_count,
        "Filter-enabled Catalogue Count": summary.filter_enabled_count,
        "Cache": "stale" if result.stale else "cached" if result.from_cache else "network",
        "Last Refresh": result.fetched_at,
    }


def catalog_summary(catalog) -> dict:
    return {
        "Manifest": catalog.source_name,
        "Name": catalog.name,
        "ID": catalog.id,
        "Type": catalog.type,
        "Provider": catalog.provider,
        "Category": catalog.category,
        "Order": catalog.display_order,
        "Page Size": catalog.page_size,
        "Show In Home": catalog.show_in_home,
        "Extras": [
            {
                "name": item.name,
                "required": item.required,
                "default": item.default,
                "options": item.options,
            }
            for item in catalog.extra
        ],
    }


def metadata_summary(item, memberships=None) -> dict:
    def safe(value):
        return redact_url(value) if value else None

    return {
        "Internal Item Key": item.canonical_id,
        "Upstream ID": item.upstream_id,
        "External IDs": item.ids,
        "Type": item.type,
        "Title": item.title,
        "Catalogue Memberships": list(memberships or []),
        "Artwork": {
            "poster": safe(item.artwork.poster),
            "background": safe(item.artwork.background),
            "landscape": safe(item.artwork.landscape),
            "logo": safe(item.artwork.logo),
        },
    }
