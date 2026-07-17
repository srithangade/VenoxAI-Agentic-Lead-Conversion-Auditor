"""Domain-specific exceptions with safe, user-facing messages."""


class AuditorError(Exception):
    """Base exception for expected application failures."""


class ConfigurationError(AuditorError):
    """Raised when provider configuration is incomplete or invalid."""


class ProviderError(AuditorError):
    """Raised when a model provider cannot complete a request."""


class StructuredOutputError(ProviderError):
    """Raised after structured output cannot be parsed or validated."""


class EvidenceValidationError(AuditorError):
    """Raised when extracted evidence is not grounded in the supplied input."""

