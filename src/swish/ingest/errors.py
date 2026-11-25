class IngestError(Exception):
    """Base class for ingestion failures."""


class FetchError(IngestError):
    """A request failed in a way that retrying will not fix (e.g. HTTP 400/404)."""


class RetryableError(IngestError):
    """A transient failure: timeout, connection reset, HTTP 429 or 5xx."""


class BlockedError(IngestError):
    """The source refused us (HTTP 403, a challenge page, or a non-JSON body where JSON was
    expected). We stop. We never rotate proxies, spoof fingerprints or solve challenges."""


class CircuitOpenError(IngestError):
    """Too many consecutive failures; the source is paused for a cooldown period."""


class SourceNotApprovedError(IngestError):
    """The source's terms review (docs/sources/<key>.md) is not marked ``status: approved``."""


class SchemaDriftError(IngestError):
    """A response no longer matches the structure the parser expects."""
