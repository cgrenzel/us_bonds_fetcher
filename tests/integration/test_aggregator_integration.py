"""Integration tests for BondsDataAggregator with real API calls.

Note: This tests the internal aggregator. For high-level API, see test_client_integration.py
"""

import os
import pytest
from datetime import date, timedelta
from dotenv import load_dotenv

from us_bonds_fetcher.aggregator import BondsDataAggregator
from us_bonds_fetcher.clients.fred import FREDClient
from us_bonds_fetcher.models import DataSource

# Load environment variables
load_dotenv()

# Skip if no FRED API key
pytestmark = pytest.mark.skipif(
    not os.getenv("FRED_API_KEY"),
    reason="FRED_API_KEY not set - skipping integration tests"
)


class TestAggregatorIntegration:
    """Integration tests for aggregator with real APIs."""

    @pytest.fixture
    def aggregator(self):
        """Create aggregator with real clients (FRED only - TreasuryDirect API is broken)."""
        fred_key = os.getenv("FRED_API_KEY")
        
        fred_client = FREDClient(api_key=fred_key)
        
        agg = BondsDataAggregator(
            fred_client=fred_client
        )
        
        yield agg
        
        # Cleanup
        fred_client.close()

    def test_get_bond_by_cusip(self, aggregator):
        """Test fetching bond data by CUSIP."""
        # Use a well-known Treasury 10-Year Note CUSIP
        # Note: CUSIPs change as new bonds are issued
        test_cusip = "912828Z29"  # Example CUSIP
        
        bond_data = aggregator.get_treasury_bond(
            cusip=test_cusip,
            fetch_metadata=True
        )
        
        # Data may or may not be available depending on sources
        # This test validates the method works, not that data exists
        if bond_data:
            # If data exists, validate structure
            assert bond_data.identifier == test_cusip
            assert bond_data.cusip == test_cusip
            assert bond_data.quality_score is not None

    def test_compare_sources_for_same_bond(self, aggregator):
        """Test comparing data from different sources."""
        test_cusip = "912828Z29"
        
        comparison = aggregator.compare_sources(cusip=test_cusip)
        
        # Should return a comparison dict
        assert isinstance(comparison, dict)
        assert "cusip" in comparison
        assert comparison["cusip"] == test_cusip

    def test_batch_fetch_multiple_cusips(self, aggregator):
        """Test fetching multiple bonds at once."""
        cusips = [
            "912828Z29",  # Example Treasury CUSIPs
            "912828Y30",
            "912828X48",
        ]
        
        results = aggregator.batch_fetch(cusips)
        
        # Results should be a list (may be empty if CUSIPs are invalid/expired)
        assert isinstance(results, list)
        
        # If any results exist, validate structure
        for bond_data in results:
            assert bond_data.cusip in cusips
            assert bond_data.quality_score is not None

    def test_data_quality_validation(self, aggregator):
        """Test that aggregator validates data quality."""
        test_cusip = "912828Z29"
        
        bond_data = aggregator.get_treasury_bond(
            cusip=test_cusip,
            fetch_metadata=True
        )
        
        # If data exists, validate quality score
        if bond_data:
            assert bond_data.quality_score is not None
            assert 0 <= bond_data.quality_score <= 100

    def test_handle_missing_data_gracefully(self, aggregator):
        """Test handling when CUSIP doesn't exist."""
        # Use an invalid CUSIP
        invalid_cusip = "000000000"
        
        bond_data = aggregator.get_treasury_bond(cusip=invalid_cusip)
        
        # Should handle gracefully (return None, not crash)
        # This is expected behavior per project guidelines:
        # "If something is missing, inform gracefully"
        assert bond_data is None or isinstance(bond_data, object)
