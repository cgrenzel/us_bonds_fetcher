"""
Tests for FRED API client.
"""

import pytest
from datetime import date
from decimal import Decimal
from unittest.mock import Mock, patch

from us_bonds_fetcher.clients.fred import FREDClient, TREASURY_SERIES
from us_bonds_fetcher.models import TreasuryYield, DataSource


class TestFREDClient:
    """Tests for FREDClient."""
    
    def test_initialization_requires_api_key(self) -> None:
        """Test that API key is required."""
        with pytest.raises(ValueError, match="API key is required"):
            FREDClient(api_key="")
    
    def test_initialization_with_api_key(self) -> None:
        """Test successful initialization with API key."""
        client = FREDClient(api_key="test_key")
        assert client.api_key == "test_key"
        client.close()
    
    def test_base_url(self) -> None:
        """Test base URL is correct."""
        client = FREDClient(api_key="test_key")
        assert client._get_base_url() == "https://api.stlouisfed.org/fred"
        client.close()
    
    @patch("us_bonds_fetcher.clients.fred.FREDClient._get")
    def test_get_series(self, mock_get: Mock, mock_fred_response: dict) -> None:
        """Test get_series method."""
        # Setup mock
        mock_response = Mock()
        mock_response.json.return_value = mock_fred_response
        mock_get.return_value = mock_response
        
        # Test
        client = FREDClient(api_key="test_key")
        observations = client.get_series("DGS10")
        
        assert len(observations) == 3
        assert observations[0]["date"] == "2025-10-08"
        
        client.close()
    
    @patch("us_bonds_fetcher.clients.fred.FREDClient._get")
    def test_get_treasury_yield(self, mock_get: Mock, mock_fred_response: dict) -> None:
        """Test get_treasury_yield method."""
        # Setup mock
        mock_response = Mock()
        mock_response.json.return_value = mock_fred_response
        mock_get.return_value = mock_response
        
        # Test
        client = FREDClient(api_key="test_key")
        yields = client.get_treasury_yield("10Y")
        
        assert len(yields) == 3
        assert all(isinstance(y, TreasuryYield) for y in yields)
        assert yields[0].maturity == "10Y"
        assert yields[0].source == DataSource.FRED
        
        client.close()
    
    def test_get_treasury_yield_invalid_maturity(self) -> None:
        """Test that invalid maturity raises error."""
        client = FREDClient(api_key="test_key")
        
        with pytest.raises(ValueError, match="Unsupported maturity"):
            client.get_treasury_yield("99Y")
        
        client.close()
    
    def test_supported_maturities(self) -> None:
        """Test all supported maturities are defined."""
        expected = ["1M", "3M", "6M", "1Y", "2Y", "3Y", "5Y", "7Y", "10Y", "20Y", "30Y"]
        
        for maturity in expected:
            assert maturity in TREASURY_SERIES
            assert TREASURY_SERIES[maturity].startswith("DGS")
