"""
FRED (Federal Reserve Economic Data) API client for Treasury yields and rates.
"""

import logging
from datetime import date, datetime, timedelta
from typing import List, Optional, Dict, Any
from decimal import Decimal

from us_bonds_fetcher.base_client import BaseAPIClient, APIError
from us_bonds_fetcher.models import TreasuryYield, DataSource, DataQuality


logger = logging.getLogger(__name__)


# FRED series IDs for Treasury yields
TREASURY_SERIES = {
    "1M": "DGS1MO",  # 1-Month Treasury
    "3M": "DGS3MO",  # 3-Month Treasury
    "6M": "DGS6MO",  # 6-Month Treasury
    "1Y": "DGS1",    # 1-Year Treasury
    "2Y": "DGS2",    # 2-Year Treasury
    "3Y": "DGS3",    # 3-Year Treasury
    "5Y": "DGS5",    # 5-Year Treasury
    "7Y": "DGS7",    # 7-Year Treasury
    "10Y": "DGS10",  # 10-Year Treasury
    "20Y": "DGS20",  # 20-Year Treasury
    "30Y": "DGS30",  # 30-Year Treasury
}


class FREDClient(BaseAPIClient):
    """Client for FRED API to fetch Treasury yield data."""
    
    def __init__(self, api_key: str, **kwargs: Any) -> None:
        """
        Initialize FRED API client.
        
        Args:
            api_key: FRED API key (get from https://fred.stlouisfed.org/docs/api/api_key.html)
            **kwargs: Additional arguments for BaseAPIClient
        """
        if not api_key:
            raise ValueError("FRED API key is required")
        
        super().__init__(api_key=api_key, **kwargs)
        logger.info("Initialized FRED API client")
    
    def _get_base_url(self) -> str:
        """Get FRED API base URL."""
        return "https://api.stlouisfed.org/fred"
    
    def get_series(
        self,
        series_id: str,
        start_date: Optional[date] = None,
        end_date: Optional[date] = None,
    ) -> List[Dict[str, Any]]:
        """
        Get time series data from FRED.
        
        Args:
            series_id: FRED series ID
            start_date: Start date for data
            end_date: End date for data
            
        Returns:
            List of observations with date and value
            
        Raises:
            APIError: On API errors
        """
        params: Dict[str, Any] = {
            "series_id": series_id,
            "api_key": self.api_key,
            "file_type": "json",
        }
        
        if start_date:
            params["observation_start"] = start_date.isoformat()
        if end_date:
            params["observation_end"] = end_date.isoformat()
        
        response = self._get("series/observations", params=params)
        data = response.json()
        
        # Check for FRED API error response
        if "error_code" in data:
            raise APIError(
                f"FRED API error {data['error_code']}: "
                f"{data.get('error_message', 'Unknown error')}"
            )
        
        if "observations" not in data:
            raise APIError(f"Invalid response from FRED API for series {series_id}")
        
        return data["observations"]
    
    def get_treasury_yield(
        self,
        maturity: str,
        start_date: Optional[date] = None,
        end_date: Optional[date] = None,
    ) -> List[TreasuryYield]:
        """
        Get Treasury yield data for a specific maturity.
        
        Args:
            maturity: Maturity period (e.g., '1M', '3M', '1Y', '10Y', '30Y')
            start_date: Start date for data
            end_date: End date for data
            
        Returns:
            List of TreasuryYield objects
            
        Raises:
            ValueError: If maturity is not supported
            APIError: On API errors
        """
        if maturity not in TREASURY_SERIES:
            raise ValueError(
                f"Unsupported maturity '{maturity}'. "
                f"Supported: {', '.join(TREASURY_SERIES.keys())}"
            )
        
        series_id = TREASURY_SERIES[maturity]
        observations = self.get_series(series_id, start_date, end_date)
        
        yields = []
        for obs in observations:
            # Skip missing values (FRED uses '.' for missing data)
            value = obs.get("value")
            if value == "." or value is None or value == "":
                logger.debug(f"Skipping missing value for date {obs.get('date')}")
                continue
            
            try:
                yield_obj = TreasuryYield(
                    date=datetime.strptime(obs["date"], "%Y-%m-%d").date(),
                    maturity=maturity,
                    yield_value=Decimal(value),
                    source=DataSource.FRED,
                    quality=DataQuality.HIGH,
                    metadata={
                        "series_id": series_id,
                        "realtime_start": obs.get("realtime_start"),
                        "realtime_end": obs.get("realtime_end"),
                    },
                )
                yields.append(yield_obj)
            except (ValueError, KeyError) as e:
                logger.warning(f"Failed to parse observation {obs}: {e}")
                continue
        
        logger.info(f"Retrieved {len(yields)} yield observations for {maturity}")
        return yields
    
    def get_yield_curve(
        self,
        observation_date: Optional[date] = None,
        maturities: Optional[List[str]] = None,
    ) -> List[TreasuryYield]:
        """
        Get yield curve data for a specific date.
        
        Args:
            observation_date: Date for yield curve (defaults to latest available)
            maturities: List of maturities to fetch (defaults to all)
            
        Returns:
            List of TreasuryYield objects for all maturities
        """
        if maturities is None:
            maturities = list(TREASURY_SERIES.keys())
        
        if observation_date is None:
            observation_date = date.today()
        
        # Fetch data for a small window around the target date
        start_date = observation_date - timedelta(days=7)
        end_date = observation_date + timedelta(days=1)
        
        all_yields = []
        for maturity in maturities:
            try:
                yields = self.get_treasury_yield(maturity, start_date, end_date)
                # Get the closest date to target
                if yields:
                    closest = min(yields, key=lambda y: abs((y.date - observation_date).days))
                    all_yields.append(closest)
            except APIError as e:
                logger.warning(f"Failed to fetch {maturity} yield: {e}")
                continue
        
        logger.info(f"Retrieved yield curve with {len(all_yields)} maturities")
        return all_yields
    
    def get_latest_yields(self, maturities: Optional[List[str]] = None) -> List[TreasuryYield]:
        """
        Get the latest available yields for specified maturities.
        
        Args:
            maturities: List of maturities to fetch (defaults to all)
            
        Returns:
            List of TreasuryYield objects with latest data
        """
        return self.get_yield_curve(observation_date=None, maturities=maturities)
