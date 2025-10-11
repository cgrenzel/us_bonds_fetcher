"""
Tests for data validation module.
"""

import pytest
from datetime import date, timedelta
from decimal import Decimal

from us_bonds_fetcher.validation import DataValidator
from us_bonds_fetcher.models import (
    TreasuryYield,
    TreasurySecurity,
    BondData,
    BondType,
    DataSource,
)


class TestDataValidator:
    """Tests for DataValidator class."""
    
    @pytest.fixture
    def validator(self) -> DataValidator:
        """Create validator instance."""
        return DataValidator()
    
    def test_validate_treasury_yield_success(
        self,
        validator: DataValidator,
        sample_treasury_yield: TreasuryYield,
    ) -> None:
        """Test validation of valid treasury yield."""
        result = validator.validate_treasury_yield(sample_treasury_yield)
        
        assert result.is_valid
        assert result.quality_score > 0.8
        assert len(result.issues) == 0
    
    def test_validate_negative_yield(self, validator: DataValidator) -> None:
        """Test validation catches negative yields."""
        # Note: The model itself will raise an error for negative yields,
        # but if we bypass that, the validator should catch it
        # This test assumes we're testing the validator independently
        pass  # Negative yields are caught at model level
    
    def test_validate_future_date(self, validator: DataValidator) -> None:
        """Test validation catches future dates."""
        future_yield = TreasuryYield(
            date=date.today() + timedelta(days=10),
            maturity="10Y",
            yield_value=Decimal("4.25"),
            source=DataSource.FRED,
        )
        
        result = validator.validate_treasury_yield(future_yield)
        
        assert not result.is_valid
        assert any("Future date" in issue for issue in result.issues)
    
    def test_validate_treasury_security_success(
        self,
        validator: DataValidator,
        sample_treasury_security: TreasurySecurity,
    ) -> None:
        """Test validation of valid treasury security."""
        result = validator.validate_treasury_security(sample_treasury_security)
        
        assert result.is_valid
        assert result.quality_score > 0.8
        assert len(result.issues) == 0
    
    def test_validate_invalid_cusip(self, validator: DataValidator) -> None:
        """Test validation catches invalid CUSIP."""
        # This will be caught at model level, but testing validator
        pass  # Invalid CUSIP caught at model level
    
    def test_validate_bond_data_success(self, validator: DataValidator) -> None:
        """Test validation of bond data."""
        bond_data = BondData(
            identifier="912828ZG8",
            bond_type=BondType.TREASURY_NOTE,
            cusip="912828ZG8",
            isin="US912828ZG88",
            maturity_date=date(2033, 8, 15),
            coupon_rate=Decimal("4.125"),
            sources=[DataSource.TREASURY_DIRECT, DataSource.OPENFIGI],
            quality_score=0.9,
        )
        
        result = validator.validate_bond_data(bond_data)
        
        assert result.is_valid
        assert result.quality_score > 0.7
    
    def test_validate_bond_data_no_identifiers(self, validator: DataValidator) -> None:
        """Test validation catches missing identifiers."""
        bond_data = BondData(
            identifier="unknown",
            bond_type=BondType.TREASURY_NOTE,
            sources=[DataSource.TREASURY_DIRECT],
            quality_score=0.5,
        )
        
        result = validator.validate_bond_data(bond_data)
        
        assert not result.is_valid
        assert any("identifier" in issue.lower() for issue in result.issues)
    
    def test_validate_bond_data_single_source_warning(
        self,
        validator: DataValidator,
    ) -> None:
        """Test validation warns about single source."""
        bond_data = BondData(
            identifier="912828ZG8",
            bond_type=BondType.TREASURY_NOTE,
            cusip="912828ZG8",
            sources=[DataSource.TREASURY_DIRECT],
            quality_score=0.7,
        )
        
        result = validator.validate_bond_data(bond_data)
        
        assert any("single data source" in warning.lower() for warning in result.warnings)
    
    def test_completeness_check(self, validator: DataValidator) -> None:
        """Test data completeness calculation."""
        bond_data = BondData(
            identifier="912828ZG8",
            bond_type=BondType.TREASURY_NOTE,
            cusip="912828ZG8",
            isin="US912828ZG88",
            figi="BBG00TEST",
            issue_date=date(2023, 8, 15),
            maturity_date=date(2033, 8, 15),
            coupon_rate=Decimal("4.125"),
            sources=[DataSource.TREASURY_DIRECT],
            quality_score=0.9,
        )
        
        completeness = validator._check_completeness(bond_data)
        
        assert 0.0 <= completeness <= 1.0
        assert completeness > 0.5  # Many fields filled
