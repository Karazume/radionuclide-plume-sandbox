"""Domain-specific exceptions."""


class PlumeSandboxError(Exception):
    """Base class for errors raised by plume_sandbox."""


class UnsupportedInputError(PlumeSandboxError, ValueError):
    """An input is invalid, or outside what the cited model formulation supports."""


class UnverifiedSourceError(PlumeSandboxError, LookupError):
    """A calculation needs a scientific value that has no verified source in this package."""
