"""Cache expiry policy."""

from dataclasses import dataclass


@dataclass(frozen=True)
class CachePolicy:
    enabled: bool = True
    manifest_ttl: int = 300
    catalog_ttl: int = 1800
    metadata_ttl: int = 86400
    search_ttl: int = 1800
    offline_fallback: bool = True

    def ttl_for(self, kind: str) -> int:
        values = {
            "manifest": self.manifest_ttl,
            "catalog": self.catalog_ttl,
            "metadata": self.metadata_ttl,
            "search": self.search_ttl,
        }
        if kind not in values:
            raise ValueError("Unknown cache kind: {}".format(kind))
        return max(0, int(values[kind]))
