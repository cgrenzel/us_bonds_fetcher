"""
Tests for data models.
"""

import pytest
from datetime import date
from decimal import Decimal

from us_bonds_fetcher.models import (
    TreasuryYield,
    TreasurySecurity,
    BondMetadata,
    BondData,
    BondType,
    DataSource,
    DataQuality,
    ValidationResult,
)


class TestTreasuryYield:
    """Tests for TreasuryYield model."""
    
    def test_valid_treasury_yield(self, sample_treasury_yield: TreasuryYield) -> None:
        """Test valid treasury yield creation."""
        assert sample_treasury_yield.maturity == "10Y"
        assert sample_treasury_yield.yield_value == Decimal("4.25")
        assert sample_treasury_yield.source == DataSource.FRED
    
    def test_negative_yield_raises_error(self) -> None:
        """Test that negative yields raise validation error."""
        with pytest.raises(ValueError, match="out of reasonable range"):
            TreasuryYield(
                date=date(2025, 10, 10),
                maturity="10Y",
                yield_value=Decimal("-1.0"),
                source=DataSource.FRED,
            )
    
    def test_excessive_yield_raises_error(self) -> None:
        """Test that excessive yields raise validation error."""
        with pytest.raises(ValueError, match="out of reasonable range"):
            TreasuryYield(
                date=date(2025, 10, 10),
                maturity="10Y",
                yield_value=Decimal("150.0"),
                source=DataSource.FRED,
            )
    
    def test_string_yield_conversion(self) -> None:
        """Test automatic conversion of string yield values."""
        yield_obj = TreasuryYield(
            date=date(2025, 10, 10),
            maturity="10Y",
            yield_value="4.25",
            source=DataSource.FRED,
        )
        assert isinstance(yield_obj.yield_value, Decimal)
        assert yield_obj.yield_value == Decimal("4.25")


class TestTreasurySecurity:
    """Tests for TreasurySecurity model."""
    
    def test_valid_treasury_security(self, sample_treasury_security: TreasurySecurity) -> None:
        """Test valid treasury security creation."""
        assert sample_treasury_security.cusip == "912828ZG8"
        assert sample_treasury_security.security_type == BondType.TREASURY_NOTE
        assert sample_treasury_security.maturity_date > sample_treasury_security.issue_date
    
    def test_invalid_cusip_length_raises_error(self) -> None:
        """Test that invalid CUSIP length raises error."""
        with pytest.raises(ValueError):
            TreasurySecurity(
                cusip="12345",  # Too short
                issue_date=date(2023, 1, 1),
                maturity_date=date(2033, 1, 1),
                security_type=BondType.TREASURY_NOTE,
            )
    
    def test_maturity_before_issue_raises_error(self) -> None:
        """Test that maturity before issue date raises error."""
        with pytest.raises(ValueError, match="after issue date"):
            TreasurySecurity(
                cusip="912828ZG8",
                issue_date=date(2033, 1, 1),
                maturity_date=date(2023, 1, 1),  # Before issue date
                security_type=BondType.TREASURY_NOTE,
            )
    
    def test_cusip_uppercase_conversion(self) -> None:
        """Test CUSIP is converted to uppercase."""
        security = TreasurySecurity(
            cusip="912828zg8",  # lowercase
            issue_date=date(2023, 1, 1),
            maturity_date=date(2033, 1, 1),
            security_type=BondType.TREASURY_NOTE,
        )
        assert security.cusip == "912828ZG8"


class TestBondMetadata:
    """Tests for BondMetadata model."""
    
    def test_valid_bond_metadata(self, sample_bond_metadata: BondMetadata) -> None:
        """Test valid bond metadata creation."""
        assert sample_bond_metadata.figi == "BBG00TESTFIGI"
        assert sample_bond_metadata.cusip == "912828ZG8"
        assert sample_bond_metadata.security_type == BondType.TREASURY_NOTE
    
    def test_optional_fields(self) -> None:
        """Test that all fields are optional."""
        metadata = BondMetadata(source=DataSource.OPENFIGI)
        assert metadata.figi is None
        assert metadata.cusip is None
        assert metadata.security_type is None


class TestBondData:
    """Tests for BondData model."""
    
    def test_valid_bond_data(self) -> None:
        """Test valid bond data creation."""
        bond_data = BondData(
            identifier="912828ZG8",
            bond_type=BondType.TREASURY_NOTE,
            cusip="912828ZG8",
            maturity_date=date(2033, 8, 15),
            coupon_rate=Decimal("4.125"),
            sources=[DataSource.TREASURY_DIRECT],
            quality_score=0.9,
        )
        assert bond_data.identifier == "912828ZG8"
        assert bond_data.bond_type == BondType.TREASURY_NOTE
        assert len(bond_data.sources) == 1
    
    def test_quality_score_bounds(self) -> None:
        """Test quality score is bounded between 0 and 1."""
        with pytest.raises(ValueError):
            BondData(
                identifier="test",
                bond_type=BondType.TREASURY_NOTE,
                quality_score=1.5,  # Too high
            )
        
        with pytest.raises(ValueError):
            BondData(
                identifier="test",
                bond_type=BondType.TREASURY_NOTE,
                quality_score=-0.1,  # Too low
            )


class TestValidationResult:
    """Tests for ValidationResult model."""
    
    def test_valid_result(self) -> None:
        """Test valid validation result."""
        result = ValidationResult(
            is_valid=True,
            quality_score=0.95,
            issues=[],
            warnings=["Minor warning"],
            checks_performed=["completeness", "consistency"],
        )
        assert result.is_valid
        assert result.quality_score == 0.95
        assert len(result.warnings) == 1
    
    def test_invalid_result_with_issues(self) -> None:
        """Test invalid validation result with issues."""
        result = ValidationResult(
            is_valid=False,
            quality_score=0.5,
            issues=["Missing CUSIP", "Invalid date"],
            warnings=[],
            checks_performed=["identifier_check", "date_check"],
        )
        assert not result.is_valid
        assert len(result.issues) == 2
