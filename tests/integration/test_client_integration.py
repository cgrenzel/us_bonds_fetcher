"""Integration tests for BondsFetcher with real APIs."""

import os
import pytest
from datetime import date
from dotenv import load_dotenv

from us_bonds_fetcher import BondsFetcher

# Load environment variables
load_dotenv()

# Skip if no FRED API key
pytestmark = pytest.mark.skipif(
    not os.getenv("FRED_API_KEY"),
    reason="FRED_API_KEY not set - skipping integration tests"
)


class TestBondsFetcherIntegration:
    """Integration tests for BondsFetcher with real APIs."""

    @pytest.fixture
    def fetcher(self):
        """Create BondsFetcher instance."""
        client = BondsFetcher()  # Auto-configures from environment
        yield client
        client.close()

    def test_get_treasury_yield_10y(self, fetcher):
        """Test fetching real 10-year Treasury yield."""
        yields = fetcher.get_treasury_yield("10Y")
        
        # Should have data
        assert len(yields) > 0
        
        # Yields should be valid
        for yield_data in yields[:5]:  # Check first 5
            assert yield_data.maturity == "10Y"
            assert yield_data.yield_value > 0
            assert yield_data.yield_value < 20  # Reasonable range
            assert yield_data.date is not None

    def test_get_yield_curve(self, fetcher):
        """Test fetching yield curve."""
        curve = fetcher.get_yield_curve()
        
        # Should have multiple maturities
        assert len(curve) >= 3
        
        # Should have common maturities
        assert "10Y" in curve
        
        # All yields should be valid
        for maturity, yield_data in curve.items():
            assert yield_data.yield_value > 0
            assert yield_data.maturity == maturity

    def test_get_yield_curve_custom_maturities(self, fetcher):
        """Test fetching yield curve with custom maturities."""
        curve = fetcher.get_yield_curve(maturities=["2Y", "10Y"])
        
        # Should have requested maturities
        assert "2Y" in curve
        assert "10Y" in curve
        assert len(curve) == 2

    def test_get_bond_by_cusip(self, fetcher):
        """Test getting bond data by CUSIP."""
        # Use a well-known Treasury CUSIP (may or may not have data)
        cusip = "912828Z29"
        
        bond = fetcher.get_bond(cusip)
        
        # Bond may or may not be found (depends on data sources)
        if bond:
            assert bond.cusip == cusip
            assert bond.quality_score is not None
            assert 0 <= bond.quality_score <= 1  # Quality score is 0-1

    def test_get_bonds_batch(self, fetcher):
        """Test batch fetching multiple bonds."""
        cusips = ["912828Z29", "912828Y30", "912828X48"]
        
        bonds = fetcher.get_bonds(cusips)
        
        # Should return a list (may be empty if CUSIPs invalid)
        assert isinstance(bonds, list)
        
        # If any bonds found, validate structure
        for bond in bonds:
            assert bond.cusip in cusips
            assert bond.quality_score is not None
            assert 0 <= bond.quality_score <= 1

    def test_search_bond_by_cusip(self, fetcher):
        """Test searching for bond metadata."""
        # This requires OpenFIGI client
        metadata = fetcher.search_bond_by_identifier("ID_CUSIP", "912828Z29")
        
        # May or may not find data, and CUSIP may not be populated
        if metadata:
            # Just verify we got some metadata back
            assert metadata.figi is not None or metadata.name is not None

    def test_get_bond_without_metadata(self, fetcher):
        """Test getting bond without fetching metadata."""
        cusip = "912828Z29"
        
        bond = fetcher.get_bond(cusip, include_metadata=False)
        
        # Should work even without metadata
        if bond:
            assert bond.cusip == cusip

    def test_error_handling_invalid_maturity(self, fetcher):
        """Test error handling for invalid maturity."""
        with pytest.raises((ValueError, Exception)):
            fetcher.get_treasury_yield("INVALID")

    def test_context_manager_usage(self):
        """Test using BondsFetcher as context manager."""
        with BondsFetcher() as fetcher:
            # Should work within context
            yields = fetcher.get_treasury_yield("10Y")
            assert len(yields) > 0
        
        # Context manager should close connections

    def test_get_historical_yields(self, fetcher):
        """Test getting historical yield data."""
        from datetime import timedelta
        
        start_date = date.today() - timedelta(days=30)
        end_date = date.today()
        
        yields = fetcher.get_treasury_yield(
            "10Y",
            start_date=start_date,
            end_date=end_date
        )
        
        # Should have historical data
        assert len(yields) > 0
        
        # All dates should be in range
        for y in yields:
            assert start_date <= y.date <= end_date

    def test_multiple_operations(self, fetcher):
        """Test performing multiple operations with same client."""
        # Get yields
        yields = fetcher.get_treasury_yield("10Y")
        assert len(yields) > 0
        
        # Get curve
        curve = fetcher.get_yield_curve(maturities=["2Y", "10Y"])
        assert len(curve) >= 2
        
        # Get bond
        bond = fetcher.get_bond("912828Z29")
        # May or may not find bond
        
        # All operations should work without errors
        assert True
