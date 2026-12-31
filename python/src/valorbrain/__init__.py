"""ValorBrain memory for Python agents: a small REST client plus framework adapters.

Adapters live in optional submodules so the core has no dependencies. Each one
needs the extra of the same name (install commands in ``python/README.md``):

- ``valorbrain.langchain``: ``ValorBrainRetriever``
- ``valorbrain.langgraph``: ``ValorBrainStore``
- ``valorbrain.crewai``: ``ValorBrainMemory``
"""

from ._version import __version__
from .client import DEFAULT_BASE_URL, ValorBrain
from .errors import (
    APIConnectionError,
    APIStatusError,
    AuthenticationError,
    BadRequestError,
    NotFoundError,
    RateLimitError,
    ServerError,
    ValorBrainError,
)
from .redact import redact

__all__ = [
    "DEFAULT_BASE_URL",
    "APIConnectionError",
    "APIStatusError",
    "AuthenticationError",
    "BadRequestError",
    "NotFoundError",
    "RateLimitError",
    "ServerError",
    "ValorBrain",
    "ValorBrainError",
    "__version__",
    "redact",
]
