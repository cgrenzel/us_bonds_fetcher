"""
High-level client interface for fetching US bond data.

This module provides a clean, user-friendly API that abstracts away
the complexity of multiple data sources and aggregation logic.
"""

import logging
import os
from typing import List, Optional, Dict, Any
from datetime import date, datetime
from dotenv import load_dotenv

from us_bonds_fetcher.models import (
    BondData,
    TreasuryYield,
    BondMetadata,
)
from us_bonds_fetcher.aggregator import BondsDataAggregator
from us_bonds_fetcher.clients.fred import FREDClient
from us_bonds_fetcher.clients.treasury_direct import TreasuryDirectClient
from us_bonds_fetcher.clients.openfigi import OpenFIGIClient

# Load environment variables from .env file
load_dotenv()

logger = logging.getLogger(__name__)


class BondsFetcher:
    """
    Main client for fetching US bond data from multiple sources.
    
    Automatically handles:
    - Multiple data source aggregation
    - Data quality validation
    - Source complementing
    - API key management
    
    Example:
        >>> fetcher = BondsFetcher()
        >>> yield_data = fetcher.get_treasury_yield("10Y")
        >>> bond = fetcher.get_bond("912828Z29")
    """
    
    def __init__(
        self,
        fred_api_key: Optional[str] = None,
        openfigi_api_key: Optional[str] = None,
        auto_configure: bool = True,
    ) -> None:
        """
        Initialize the bonds fetcher.
        
        Args:
            fred_api_key: FRED API key (will try environment if not provided)
            openfigi_api_key: OpenFIGI API key (optional, increases rate limits)
            auto_configure: Auto-detect API keys from environment variables
        """
        self._fred_client: Optional[FREDClient] = None
        self._treasury_client: Optional[TreasuryDirectClient] = None
        self._figi_client: Optional[OpenFIGIClient] = None
        self._aggregator: Optional[BondsDataAggregator] = None
        
        # Auto-detect API keys from environment
        if auto_configure:
            if not fred_api_key:
                fred_api_key = os.getenv("FRED_API_KEY")
            if not openfigi_api_key:
                openfigi_api_key = os.getenv("OPENFIGI_API_KEY")
        
        # Initialize clients based on available API keys
        self._initialize_clients(fred_api_key, openfigi_api_key)
        
        logger.info(
            f"BondsFetcher initialized with "
            f"FRED: {self._fred_client is not None}, "
            f"OpenFIGI: {self._figi_client is not None}"
        )
    
    def _initialize_clients(
        self,
        fred_api_key: Optional[str],
        openfigi_api_key: Optional[str],
    ) -> None:
        """Initialize backend API clients."""
        # FRED client (for yield data)
        if fred_api_key:
            try:
                self._fred_client = FREDClient(api_key=fred_api_key)
                logger.info("FRED client initialized")
            except Exception as e:
                logger.warning(f"Failed to initialize FRED client: {e}")
        
        # OpenFIGI client (for bond metadata)
        try:
            self._figi_client = OpenFIGIClient(api_key=openfigi_api_key)
            logger.info("OpenFIGI client initialized")
        except Exception as e:
            logger.warning(f"Failed to initialize OpenFIGI client: {e}")
        
        # TreasuryDirect client (currently broken, keeping for future)
        # self._treasury_client = TreasuryDirectClient()
        
        # Initialize aggregator with available clients
        self._aggregator = BondsDataAggregator(
            fred_client=self._fred_client,
            treasury_client=self._treasury_client,
            figi_client=self._figi_client,
        )
    
    def get_treasury_yield(
        self,
        maturity: str,
        start_date: Optional[date] = None,
        end_date: Optional[date] = None,
    ) -> List[TreasuryYield]:
        """
        Get Treasury yield data for a specific maturity.
        
        Args:
            maturity: Maturity period (e.g., "3M", "2Y", "10Y", "30Y")
            start_date: Start date for historical data (optional)
            end_date: End date for historical data (optional)
            
        Returns:
            List of TreasuryYield objects, sorted by date (newest first)
            
        Raises:
            ValueError: If maturity is not supported
            RuntimeError: If no data sources are available
            
        Example:
            >>> fetcher = BondsFetcher()
            >>> yields = fetcher.get_treasury_yield("10Y")
            >>> latest = yields[0]
            >>> print(f"10Y yield: {latest.yield_value}%")
        """
        if not self._fred_client:
            raise RuntimeError(
                "No data sources available for yield data. "
                "Please set FRED_API_KEY environment variable."
            )
        
        try:
            yield_data = self._fred_client.get_treasury_yield(
                maturity=maturity,
                start_date=start_date,
                end_date=end_date,
            )
            logger.info(f"Retrieved {len(yield_data)} yield data points for {maturity}")
            return yield_data
        except Exception as e:
            logger.error(f"Failed to get yield data for {maturity}: {e}")
            raise
    
    def get_yield_curve(
        self,
        maturities: Optional[List[str]] = None,
        as_of_date: Optional[date] = None,
    ) -> Dict[str, TreasuryYield]:
        """
        Get the Treasury yield curve for multiple maturities.
        
        Args:
            maturities: List of maturities (defaults to common maturities)
            as_of_date: Date for the curve (defaults to latest)
            
        Returns:
            Dictionary mapping maturity to TreasuryYield
            
        Example:
            >>> fetcher = BondsFetcher()
            >>> curve = fetcher.get_yield_curve()
            >>> print(f"2Y: {curve['2Y'].yield_value}%")
            >>> print(f"10Y: {curve['10Y'].yield_value}%")
        """
        if not self._fred_client:
            raise RuntimeError(
                "No data sources available. "
                "Please set FRED_API_KEY environment variable."
            )
        
        if maturities is None:
            maturities = ["3M", "2Y", "5Y", "10Y", "30Y"]
        
        curve = {}
        for maturity in maturities:
            try:
                yields = self.get_treasury_yield(maturity)
                if yields:
                    # Get yield for specific date or latest
                    if as_of_date:
                        for y in yields:
                            if y.date == as_of_date:
                                curve[maturity] = y
                                break
                    else:
                        curve[maturity] = yields[0]  # Latest
            except Exception as e:
                logger.warning(f"Failed to get yield for {maturity}: {e}")
                continue
        
        logger.info(f"Retrieved yield curve with {len(curve)} maturities")
        return curve
    
    def get_bond(
        self,
        cusip: str,
        include_metadata: bool = True,
    ) -> Optional[BondData]:
        """
        Get comprehensive bond data by CUSIP.
        
        Automatically aggregates data from multiple sources and performs
        quality validation.
        
        Args:
            cusip: 9-character CUSIP identifier
            include_metadata: Whether to fetch additional metadata
            
        Returns:
            BondData object with aggregated information, or None if not found
            
        Example:
            >>> fetcher = BondsFetcher()
            >>> bond = fetcher.get_bond("912828Z29")
            >>> if bond:
            ...     print(f"Quality score: {bond.quality_score}")
            ...     print(f"Sources: {bond.sources}")
        """
        if not self._aggregator:
            logger.error("Aggregator not initialized")
            return None
        
        try:
            bond_data = self._aggregator.get_treasury_bond(
                cusip=cusip,
                fetch_metadata=include_metadata,
            )
            
            if bond_data:
                logger.info(
                    f"Retrieved bond {cusip} with quality score "
                    f"{bond_data.quality_score}"
                )
            else:
                logger.info(f"No data found for bond {cusip}")
            
            return bond_data
        except Exception as e:
            logger.error(f"Failed to get bond data for {cusip}: {e}")
            return None
    
    def get_bonds(
        self,
        cusips: List[str],
        include_metadata: bool = True,
    ) -> List[BondData]:
        """
        Get bond data for multiple CUSIPs efficiently.
        
        Args:
            cusips: List of CUSIP identifiers
            include_metadata: Whether to fetch additional metadata
            
        Returns:
            List of BondData objects (excludes bonds not found)
            
        Example:
            >>> fetcher = BondsFetcher()
            >>> cusips = ["912828Z29", "912828Y30"]
            >>> bonds = fetcher.get_bonds(cusips)
            >>> print(f"Found {len(bonds)} bonds")
        """
        if not self._aggregator:
            logger.error("Aggregator not initialized")
            return []
        
        try:
            bonds = self._aggregator.batch_fetch(cusips)
            logger.info(f"Retrieved {len(bonds)}/{len(cusips)} bonds")
            return bonds
        except Exception as e:
            logger.error(f"Failed to fetch bonds: {e}")
            return []
    
    def search_bond_by_identifier(
        self,
        id_type: str,
        id_value: str,
    ) -> Optional[BondMetadata]:
        """
        Search for bond metadata using various identifier types.
        
        Args:
            id_type: Type of identifier (e.g., "ID_CUSIP", "ID_ISIN", "TICKER")
            id_value: Identifier value
            
        Returns:
            BondMetadata if found, None otherwise
            
        Example:
            >>> fetcher = BondsFetcher()
            >>> metadata = fetcher.search_bond_by_identifier("ID_CUSIP", "912828Z29")
            >>> if metadata:
            ...     print(f"FIGI: {metadata.figi}")
        """
        if not self._figi_client:
            logger.warning("OpenFIGI client not available for searching")
            return None
        
        try:
            results = self._figi_client.map_identifiers(
                id_type=id_type,
                id_value=id_value,
            )
            
            if results:
                logger.info(f"Found {len(results)} results for {id_type}={id_value}")
                return results[0]  # Return first match
            else:
                logger.info(f"No results found for {id_type}={id_value}")
                return None
        except Exception as e:
            logger.error(f"Search failed for {id_type}={id_value}: {e}")
            return None
    
    def compare_data_sources(self, cusip: str) -> Dict[str, Any]:
        """
        Compare data from different sources for quality analysis.
        
        Args:
            cusip: CUSIP identifier
            
        Returns:
            Dictionary with comparison results
            
        Example:
            >>> fetcher = BondsFetcher()
            >>> comparison = fetcher.compare_data_sources("912828Z29")
            >>> print(comparison['conflicts'])
        """
        if not self._aggregator:
            logger.error("Aggregator not initialized")
            return {}
        
        try:
            return self._aggregator.compare_sources(cusip=cusip)
        except Exception as e:
            logger.error(f"Comparison failed for {cusip}: {e}")
            return {}
    
    def close(self) -> None:
        """Close all backend API client connections."""
        if self._fred_client:
            self._fred_client.close()
        if self._treasury_client:
            self._treasury_client.close()
        if self._figi_client:
            self._figi_client.close()
        
        logger.info("BondsFetcher closed")
    
    def __enter__(self):
        """Context manager entry."""
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.close()
        return False
