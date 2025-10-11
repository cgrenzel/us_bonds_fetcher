"""Integration tests for FRED API client with real API calls."""

import os
import pytest
from datetime import date, timedelta
from dotenv import load_dotenv

from us_bonds_fetcher.clients.fred import FREDClient
from us_bonds_fetcher.models import DataSource

# Load environment variables
load_dotenv()

# Skip all tests in this module if no API key
pytestmark = pytest.mark.skipif(
    not os.getenv("FRED_API_KEY"),
    reason="FRED_API_KEY not set - skipping integration tests"
)


class TestFREDIntegration:
    """Integration tests for FRED client with real API."""

    @pytest.fixture
    def client(self):
        """Create FRED client with real API key."""
        api_key = os.getenv("FRED_API_KEY")
        client = FREDClient(api_key=api_key)
        yield client
        client.close()

    def test_get_10_year_treasury_yield(self, client):
        """Test fetching real 10-year Treasury yield data."""
        end_date = date.today()
        start_date = end_date - timedelta(days=30)
        
        yields = client.get_treasury_yield("10Y", start_date, end_date)
        
        # Verify we got data
        assert len(yields) > 0, "Should return at least some yield data"
        
        # Verify data structure
        for y in yields:
            assert y.maturity == "10Y"
            assert y.source == DataSource.FRED
            assert y.yield_value > 0, f"Yield should be positive, got {y.yield_value}"
            assert y.yield_value < 20, f"Yield should be reasonable, got {y.yield_value}"
            assert start_date <= y.date <= end_date

    def test_get_latest_yields_all_maturities(self, client):
        """Test fetching latest yields for all maturities."""
        yields = client.get_latest_yields()
        
        # Should have data for multiple maturities
        assert len(yields) > 0, "Should return yields for at least one maturity"
        
        # All should be recent
        today = date.today()
        for y in yields:
            assert y.source == DataSource.FRED
            assert y.yield_value > 0
            # Data should be recent (within last 30 days)
            assert (today - y.date).days <= 30, f"Data too old: {y.date}"

    def test_get_yield_curve(self, client):
        """Test fetching yield curve data."""
        target_date = date.today() - timedelta(days=1)
        
        curve = client.get_yield_curve(target_date)
        
        # Should have multiple points
        assert len(curve) >= 3, "Yield curve should have multiple maturities"
        
        # Verify all from same date (or very close)
        dates = [y.date for y in curve]
        assert len(set(dates)) <= 3, "All yields should be from similar dates"
        
        # Verify different maturities
        maturities = [y.maturity for y in curve]
        assert len(set(maturities)) > 1, "Should have different maturities"

    def test_get_short_term_rate(self, client):
        """Test fetching 3-month Treasury bill rate."""
        end_date = date.today()
        start_date = end_date - timedelta(days=7)
        
        yields = client.get_treasury_yield("3M", start_date, end_date)
        
        assert len(yields) > 0
        for y in yields:
            assert y.maturity == "3M"
            assert 0 < y.yield_value < 10  # Reasonable range for T-bills

    def test_error_handling_invalid_dates(self, client):
        """Test that client handles invalid date ranges."""
        # Future dates should either return empty or raise error
        future_start = date.today() + timedelta(days=30)
        future_end = date.today() + timedelta(days=60)
        
        yields = client.get_treasury_yield("10Y", future_start, future_end)
        
        # Should return empty list, not crash
        assert isinstance(yields, list)
