"""
Tests for aggregator module.
"""

import pytest
from datetime import date
from decimal import Decimal
from unittest.mock import Mock, patch

from us_bonds_fetcher.aggregator import BondsDataAggregator
from us_bonds_fetcher.models import (
    BondData,
    TreasurySecurity,
    BondMetadata,
    BondType,
    DataSource,
)


class TestBondsDataAggregator:
    """Tests for BondsDataAggregator."""
    
    def test_initialization(self) -> None:
        """Test aggregator initialization."""
        aggregator = BondsDataAggregator()
        
        assert aggregator.fred_client is None
        assert aggregator.treasury_client is None
        assert aggregator.figi_client is None
        assert aggregator.validator is not None
    
    def test_initialization_with_clients(self) -> None:
        """Test aggregator with client instances."""
        fred_mock = Mock()
        treasury_mock = Mock()
        figi_mock = Mock()
        
        aggregator = BondsDataAggregator(
            fred_client=fred_mock,
            treasury_client=treasury_mock,
            figi_client=figi_mock,
        )
        
        assert aggregator.fred_client == fred_mock
        assert aggregator.treasury_client == treasury_mock
        assert aggregator.figi_client == figi_mock
    
    def test_get_treasury_bond_no_clients(self) -> None:
        """Test that no data is returned without clients."""
        aggregator = BondsDataAggregator()
        
        bond_data = aggregator.get_treasury_bond("912828ZG8")
        
        assert bond_data is None
    
    def test_get_treasury_bond_with_treasury_client(
        self,
        sample_treasury_security: TreasurySecurity,
    ) -> None:
        """Test getting bond data with treasury client."""
        # Mock treasury client
        treasury_mock = Mock()
        treasury_mock.get_security_by_cusip.return_value = sample_treasury_security
        
        aggregator = BondsDataAggregator(treasury_client=treasury_mock)
        
        bond_data = aggregator.get_treasury_bond("912828ZG8")
        
        assert bond_data is not None
        assert bond_data.cusip == "912828ZG8"
        assert DataSource.TREASURY_DIRECT in bond_data.sources
        assert bond_data.quality_score > 0
    
    def test_get_treasury_bond_complementary_data(
        self,
        sample_treasury_security: TreasurySecurity,
        sample_bond_metadata: BondMetadata,
    ) -> None:
        """Test that data is complemented from multiple sources."""
        # Mock clients
        treasury_mock = Mock()
        treasury_mock.get_security_by_cusip.return_value = sample_treasury_security
        
        figi_mock = Mock()
        figi_mock.get_by_cusip.return_value = [sample_bond_metadata]
        
        aggregator = BondsDataAggregator(
            treasury_client=treasury_mock,
            figi_client=figi_mock,
        )
        
        bond_data = aggregator.get_treasury_bond("912828ZG8")
        
        assert bond_data is not None
        assert DataSource.TREASURY_DIRECT in bond_data.sources
        assert DataSource.OPENFIGI in bond_data.sources
        assert bond_data.figi is not None
        assert bond_data.isin is not None
    
    def test_calculate_quality_score(self) -> None:
        """Test quality score calculation."""
        aggregator = BondsDataAggregator()
        
        # Minimal data
        data_dict = {
            "sources": [DataSource.TREASURY_DIRECT],
            "cusip": "912828ZG8",
        }
        score = aggregator._calculate_quality_score(data_dict)
        assert 0.0 <= score <= 1.0
        
        # More complete data
        complete_data = {
            "sources": [DataSource.TREASURY_DIRECT, DataSource.OPENFIGI],
            "cusip": "912828ZG8",
            "isin": "US912828ZG88",
            "figi": "BBG00TEST",
            "issue_date": date(2023, 1, 1),
            "maturity_date": date(2033, 1, 1),
            "coupon_rate": Decimal("4.0"),
        }
        complete_score = aggregator._calculate_quality_score(complete_data)
        assert complete_score > score
    
    def test_batch_fetch(self) -> None:
        """Test batch fetching."""
        # Mock treasury client
        treasury_mock = Mock()
        
        def mock_get_security(cusip: str) -> TreasurySecurity:
            return TreasurySecurity(
                cusip=cusip,
                issue_date=date(2023, 1, 1),
                maturity_date=date(2033, 1, 1),
                security_type=BondType.TREASURY_NOTE,
            )
        
        treasury_mock.get_security_by_cusip.side_effect = mock_get_security
        
        aggregator = BondsDataAggregator(treasury_client=treasury_mock)
        
        # Use valid 9-character CUSIPs
        cusips = ["CUSIP0001", "CUSIP0002", "CUSIP0003"]
        bonds = aggregator.batch_fetch(cusips)
        
        assert len(bonds) == 3
        assert all(isinstance(b, BondData) for b in bonds)
