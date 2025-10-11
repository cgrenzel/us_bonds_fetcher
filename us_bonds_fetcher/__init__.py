"""
US Bonds Fetcher - A Python library for fetching US bonds data with quality focus.

Main API:
    BondsFetcher - High-level client for all bond data operations

Data Models:
    BondData - Comprehensive bond information
    TreasuryYield - Treasury yield data point
    BondMetadata - Bond metadata and identifiers
"""

__version__ = "0.1.0"

# High-level API (recommended)
from us_bonds_fetcher.client import BondsFetcher

# Data models
from us_bonds_fetcher.models import (
    BondData,
    TreasuryYield,
    TreasurySecurity,
    BondMetadata,
)

# Export main API
__all__ = [
    # Main client
    "BondsFetcher",
    
    # Data models
    "BondData",
    "TreasuryYield",
    "TreasurySecurity",
    "BondMetadata",
]

# Internal implementation (not recommended for direct use)
# from us_bonds_fetcher.clients.fred import FREDClient
# from us_bonds_fetcher.clients.treasury_direct import TreasuryDirectClient
# from us_bonds_fetcher.clients.openfigi import OpenFIGIClient
# from us_bonds_fetcher.aggregator import BondsDataAggregator
