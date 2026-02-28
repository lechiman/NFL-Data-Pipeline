"""Data provider interfaces and implementations."""

try:
    from worker.providers.base import BaseProvider
    from worker.providers.espn_provider import ESPNProvider
    from worker.providers.mock_provider import MockProvider
    from worker.providers.nextgen_nfldata_provider import NextGenNFLDataProvider
    from worker.providers.pfr_provider import PFRProvider
except ModuleNotFoundError:
    from providers.base import BaseProvider
    from providers.espn_provider import ESPNProvider
    from providers.mock_provider import MockProvider
    from providers.nextgen_nfldata_provider import NextGenNFLDataProvider
    from providers.pfr_provider import PFRProvider

__all__ = [
    "BaseProvider",
    "ESPNProvider",
    "PFRProvider",
    "MockProvider",
    "NextGenNFLDataProvider",
]
