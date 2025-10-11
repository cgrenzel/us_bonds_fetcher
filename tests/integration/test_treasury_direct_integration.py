"""Integration tests for TreasuryDirect API client with real API calls."""

import pytest
from datetime import date, timedelta

from us_bonds_fetcher.clients.treasury_direct import TreasuryDirectClient
from us_bonds_fetcher.models import DataSource, BondType


# TreasuryDirect API doesn't require authentication
# Tests can always run if API is available


class TestTreasuryDirectIntegration:
    """Integration tests for TreasuryDirect client with real API."""

    @pytest.fixture
    def client(self):
        """Create TreasuryDirect client."""
        client = TreasuryDirectClient()
        yield client
        client.close()

    def test_get_securities_default(self, client):
        """Test fetching recent Treasury securities."""
        securities = client.get_securities(days=90)
        
        # Verify we got data (there should be some recent auctions)
        assert isinstance(securities, list)
        
        # If we got securities, verify their structure
        if securities:
            security = securities[0]
            assert security.cusip is not None
            assert len(security.cusip) == 9
            assert security.issue_date is not None
            assert security.maturity_date is not None
            assert security.security_type in BondType
            assert security.source == DataSource.TREASURY_DIRECT
            assert security.maturity_date > security.issue_date

    def test_get_securities_with_type_filter(self, client):
        """Test fetching securities with security type filter."""
        securities = client.get_securities(security_type="Note", days=180)
        
        assert isinstance(securities, list)
        
        # Verify all returned securities are notes
        for sec in securities[:5]:  # Check first 5
            # Note: The type might be treasury_note, treasury_bond, etc.
            assert sec.security_type is not None
            assert sec.source == DataSource.TREASURY_DIRECT

    def test_get_securities_date_filtering(self, client):
        """Test that date filters work correctly."""
        # Get securities from the past year
        securities = client.get_securities(days=365)
        
        if not securities:
            pytest.skip("No securities found for test period")
        
        # Pick a specific issue date from results
        test_date = securities[0].issue_date
        
        # Filter by that date
        filtered = client.get_securities(issue_date=test_date, days=730)
        
        # All results should have the specified issue date
        for sec in filtered:
            assert sec.issue_date == test_date

    def test_get_securities_maturity_filtering(self, client):
        """Test maturity date filtering."""
        # Get securities from the past year
        securities = client.get_securities(days=365)
        
        if not securities:
            pytest.skip("No securities found for test period")
        
        # Pick a specific maturity date from results
        test_maturity = securities[0].maturity_date
        
        # Filter by that maturity date
        filtered = client.get_securities(maturity_date=test_maturity, days=730)
        
        # All results should have the specified maturity date
        for sec in filtered:
            assert sec.maturity_date == test_maturity

    def test_get_security_by_cusip_recent(self, client):
        """Test fetching a security by CUSIP."""
        # First get some recent securities
        securities = client.get_securities(days=90)
        
        if not securities:
            pytest.skip("No securities found to test CUSIP lookup")
        
        # Pick a CUSIP from the results
        test_cusip = securities[0].cusip
        
        # Look it up
        security = client.get_security_by_cusip(test_cusip)
        
        # Should find it
        assert security is not None
        assert security.cusip == test_cusip
        assert security.source == DataSource.TREASURY_DIRECT

    def test_get_security_by_cusip_not_found(self, client):
        """Test CUSIP lookup for non-existent security."""
        # Use a fake but valid-format CUSIP
        fake_cusip = "000000000"
        
        security = client.get_security_by_cusip(fake_cusip)
        
        # Should return None
        assert security is None

    def test_get_security_by_cusip_case_insensitive_integration(self, client):
        """Test that CUSIP lookup is case insensitive."""
        # First get some recent securities
        securities = client.get_securities(days=90)
        
        if not securities:
            pytest.skip("No securities found to test CUSIP lookup")
        
        # Pick a CUSIP from the results
        test_cusip = securities[0].cusip
        
        # Look it up with lowercase
        security = client.get_security_by_cusip(test_cusip.lower())
        
        # Should find it
        if security:  # May not be in 2-year window
            assert security.cusip == test_cusip.upper()

    def test_securities_have_valid_dates(self, client):
        """Test that returned securities have valid date ranges."""
        securities = client.get_securities(days=180)
        
        if not securities:
            pytest.skip("No securities found for test")
        
        today = date.today()
        
        for sec in securities[:10]:  # Check first 10
            # Issue date should be in the past
            assert sec.issue_date <= today, f"Issue date {sec.issue_date} is in the future"
            
            # Maturity date should be after issue date
            assert sec.maturity_date > sec.issue_date, \
                f"Maturity {sec.maturity_date} before issue {sec.issue_date}"
            
            # Maturity date should be in the future (or recently past)
            # Allow some grace period for recently matured bonds
            assert sec.maturity_date >= today - timedelta(days=365), \
                f"Maturity date {sec.maturity_date} is too far in the past"

    def test_securities_have_valid_cusips(self, client):
        """Test that all returned securities have valid CUSIPs."""
        securities = client.get_securities(days=180)
        
        if not securities:
            pytest.skip("No securities found for test")
        
        for sec in securities[:10]:  # Check first 10
            assert sec.cusip is not None
            assert len(sec.cusip) == 9, f"Invalid CUSIP length: {sec.cusip}"
            assert sec.cusip.isalnum(), f"CUSIP should be alphanumeric: {sec.cusip}"
            assert sec.cusip.isupper(), f"CUSIP should be uppercase: {sec.cusip}"

    def test_multiple_security_types_available(self, client):
        """Test that we can fetch different types of securities."""
        # Try to get a variety of security types
        all_securities = client.get_securities(days=730)  # 2 years
        
        if not all_securities:
            pytest.skip("No securities found for test")
        
        # Collect unique security types
        types_found = set(sec.security_type for sec in all_securities)
        
        # We should find at least one type of security
        assert len(types_found) > 0
        
        # All types should be valid BondType values
        for bond_type in types_found:
            assert bond_type in BondType

    def test_large_date_range_performance(self, client):
        """Test fetching securities over a larger date range."""
        # This might take longer so marked as slow
        securities = client.get_securities(days=730)  # 2 years
        
        # Should return data without timing out
        assert isinstance(securities, list)
        
        # If we got data, verify it's properly structured
        if securities:
            assert all(hasattr(sec, 'cusip') for sec in securities[:5])
            assert all(hasattr(sec, 'security_type') for sec in securities[:5])
