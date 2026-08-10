"""Expected application exception hierarchy."""


class FindItError(Exception):
    """Base class for expected Find It failures."""


class ConfigurationError(FindItError):
    """Configuration is absent or invalid."""


class ManifestError(FindItError):
    """A manifest operation failed."""


class ManifestValidationError(ManifestError):
    """Manifest JSON is structurally invalid."""


class TransportError(FindItError):
    """A transport operation failed."""


class HttpStatusError(TransportError):
    """A remote endpoint returned an unacceptable status."""


class JsonDecodeError(TransportError):
    """A remote endpoint did not return valid JSON."""


class CatalogError(FindItError):
    """A catalogue operation failed."""


class MetadataError(FindItError):
    """A metadata operation failed."""


class StreamError(FindItError):
    """A stream response could not be fetched or used safely."""


class CacheError(FindItError):
    """A cache operation failed."""


class TraktError(FindItError):
    """Trakt authentication or scrobbling failed."""

    def __init__(self, message: str, code: str = ""):
        super().__init__(message)
        self.code = code
