"""Unit tests for the high-level BondsFetcher API."""

import os
import pytest
from datetime import date
from unittest.mock import Mock, patch, MagicMock

from us_bonds_fetcher import BondsFetcher
from us_bonds_fetcher.models import TreasuryYield, BondData, BondMetadata, DataSource, BondType


class TestBondsFetcher:
    """Tests for the high-level BondsFetcher client."""

    def test_initialization_auto_configure(self):
        """Test auto-configuration from environment variables."""
        with patch.dict(os.environ, {"FRED_API_KEY": "test_key"}):
            fetcher = BondsFetcher()
            
            # Should have initialized FRED client
            assert fetcher._fred_client is not None
            assert fetcher._aggregator is not None
            
            fetcher.close()

    def test_initialization_with_keys(self):
        """Test initialization with explicit API keys."""
        fetcher = BondsFetcher(
            fred_api_key="test_fred_key",
            openfigi_api_key="test_figi_key"
        )
        
        # Should have initialized clients
        assert fetcher._fred_client is not None
        assert fetcher._figi_client is not None
        
        fetcher.close()

    def test_initialization_no_keys(self):
        """Test initialization without API keys."""
        with patch.dict(os.environ, {}, clear=True):
            fetcher = BondsFetcher(auto_configure=False)
            
            # Should still initialize but without clients
            assert fetcher._fred_client is None
            assert fetcher._aggregator is not None
            
            fetcher.close()

    @patch("us_bonds_fetcher.client.FREDClient")
    def test_get_treasury_yield(self, mock_fred_class):
        """Test getting Treasury yield data."""
        # Setup mock
        mock_fred = Mock()
        mock_yield = TreasuryYield(
            date=date.today(),
            yield_value=4.5,
            maturity="10Y",
            source=DataSource.FRED
        )
        mock_fred.get_treasury_yield.return_value = [mock_yield]
        mock_fred_class.return_value = mock_fred
        
        # Test
        fetcher = BondsFetcher(fred_api_key="test_key")
        yields = fetcher.get_treasury_yield("10Y")
        
        # Verify
        assert len(yields) == 1
        assert yields[0].yield_value == 4.5
        assert yields[0].maturity == "10Y"
        
        mock_fred.get_treasury_yield.assert_called_once()
        fetcher.close()

    def test_get_treasury_yield_no_client(self):
        """Test getting yield data without FRED client raises error."""
        fetcher = BondsFetcher(auto_configure=False)
        
        with pytest.raises(RuntimeError, match="No data sources available"):
            fetcher.get_treasury_yield("10Y")
        
        fetcher.close()

    @patch("us_bonds_fetcher.client.FREDClient")
    def test_get_yield_curve(self, mock_fred_class):
        """Test getting yield curve."""
        # Setup mock
        mock_fred = Mock()
        
        def mock_get_yield(maturity, **kwargs):
            return [TreasuryYield(
                date=date.today(),
                yield_value=float(maturity[:-1]),  # Simple mock: "10Y" -> 10.0
                maturity=maturity,
                source=DataSource.FRED
            )]
        
        mock_fred.get_treasury_yield.side_effect = mock_get_yield
        mock_fred_class.return_value = mock_fred
        
        # Test
        fetcher = BondsFetcher(fred_api_key="test_key")
        curve = fetcher.get_yield_curve(maturities=["2Y", "10Y", "30Y"])
        
        # Verify
        assert len(curve) == 3
        assert "2Y" in curve
        assert "10Y" in curve
        assert "30Y" in curve
        assert curve["10Y"].yield_value == 10.0
        
        fetcher.close()

    @patch("us_bonds_fetcher.client.BondsDataAggregator")
    def test_get_bond(self, mock_agg_class):
        """Test getting bond data by CUSIP."""
        # Setup mock
        mock_agg = Mock()
        mock_bond = BondData(
            identifier="912828Z29",
            cusip="912828Z29",
            bond_type=BondType.TREASURY_NOTE,
            sources=[DataSource.FRED],
            quality_score=0.85  # Should be 0-1, not 0-100
        )
        mock_agg.get_treasury_bond.return_value = mock_bond
        mock_agg_class.return_value = mock_agg
        
        # Test
        fetcher = BondsFetcher(fred_api_key="test_key")
        bond = fetcher.get_bond("912828Z29")
        
        # Verify
        assert bond is not None
        assert bond.cusip == "912828Z29"
        assert bond.quality_score == 0.85
        
        mock_agg.get_treasury_bond.assert_called_once_with(
            cusip="912828Z29",
            fetch_metadata=True
        )
        fetcher.close()

    @patch("us_bonds_fetcher.client.BondsDataAggregator")
    def test_get_bonds_batch(self, mock_agg_class):
        """Test getting multiple bonds."""
        # Setup mock
        mock_agg = Mock()
        mock_bonds = [
            BondData(
                identifier=f"91282{i}Z29",
                cusip=f"91282{i}Z29",
                bond_type=BondType.TREASURY_NOTE,
                sources=[DataSource.FRED],
                quality_score=0.8 + (i * 0.01)  # 0.8, 0.81, 0.82
            )
            for i in range(3)
        ]
        mock_agg.batch_fetch.return_value = mock_bonds
        mock_agg_class.return_value = mock_agg
        
        # Test
        fetcher = BondsFetcher(fred_api_key="test_key")
        cusips = ["912820Z29", "912821Z29", "912822Z29"]
        bonds = fetcher.get_bonds(cusips)
        
        # Verify
        assert len(bonds) == 3
        assert all(isinstance(b, BondData) for b in bonds)
        
        mock_agg.batch_fetch.assert_called_once_with(cusips)
        fetcher.close()

    @patch("us_bonds_fetcher.client.OpenFIGIClient")
    def test_search_bond_by_identifier(self, mock_figi_class):
        """Test searching for bond by identifier."""
        # Setup mock
        mock_figi = Mock()
        mock_metadata = BondMetadata(
            figi="BBG000123456",
            cusip="912828Z29"
        )
        mock_figi.map_identifiers.return_value = [mock_metadata]
        mock_figi_class.return_value = mock_figi
        
        # Test
        fetcher = BondsFetcher(openfigi_api_key="test_key")
        metadata = fetcher.search_bond_by_identifier("ID_CUSIP", "912828Z29")
        
        # Verify
        assert metadata is not None
        assert metadata.figi == "BBG000123456"
        assert metadata.cusip == "912828Z29"
        
        mock_figi.map_identifiers.assert_called_once_with(
            id_type="ID_CUSIP",
            id_value="912828Z29"
        )
        fetcher.close()

    @patch("us_bonds_fetcher.client.BondsDataAggregator")
    def test_compare_data_sources(self, mock_agg_class):
        """Test comparing data from different sources."""
        # Setup mock
        mock_agg = Mock()
        mock_comparison = {
            "cusip": "912828Z29",
            "sources": {DataSource.FRED: {"yield": 4.5}},
            "conflicts": []
        }
        mock_agg.compare_sources.return_value = mock_comparison
        mock_agg_class.return_value = mock_agg
        
        # Test
        fetcher = BondsFetcher(fred_api_key="test_key")
        comparison = fetcher.compare_data_sources("912828Z29")
        
        # Verify
        assert "cusip" in comparison
        assert comparison["cusip"] == "912828Z29"
        
        mock_agg.compare_sources.assert_called_once_with(cusip="912828Z29")
        fetcher.close()

    def test_context_manager(self):
        """Test using BondsFetcher as context manager."""
        with patch.dict(os.environ, {"FRED_API_KEY": "test_key"}):
            with BondsFetcher() as fetcher:
                assert fetcher is not None
                assert fetcher._aggregator is not None
            
            # Should have called close
            assert True  # If we get here, context manager worked

    @patch("us_bonds_fetcher.client.FREDClient")
    @patch("us_bonds_fetcher.client.OpenFIGIClient")
    def test_close_closes_all_clients(self, mock_figi_class, mock_fred_class):
        """Test that close() closes all backend clients."""
        # Setup mocks
        mock_fred = Mock()
        mock_figi = Mock()
        mock_fred_class.return_value = mock_fred
        mock_figi_class.return_value = mock_figi
        
        # Test
        fetcher = BondsFetcher(fred_api_key="test_key", openfigi_api_key="test_key")
        fetcher.close()
        
        # Verify all clients closed
        mock_fred.close.assert_called_once()
        mock_figi.close.assert_called_once()
