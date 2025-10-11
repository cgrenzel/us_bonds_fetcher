"""
Pytest configuration and shared fixtures.
"""

import pytest
from datetime import date, datetime
from decimal import Decimal
from typing import Any, Dict

from us_bonds_fetcher.models import (
    TreasuryYield,
    TreasurySecurity,
    BondMetadata,
    BondType,
    DataSource,
    DataQuality,
)


@pytest.fixture
def sample_treasury_yield() -> TreasuryYield:
    """Fixture providing sample Treasury yield data."""
    return TreasuryYield(
        date=date(2025, 10, 10),
        maturity="10Y",
        yield_value=Decimal("4.25"),
        source=DataSource.FRED,
        quality=DataQuality.HIGH,
        metadata={"series_id": "DGS10"},
    )


@pytest.fixture
def sample_treasury_security() -> TreasurySecurity:
    """Fixture providing sample Treasury security."""
    return TreasurySecurity(
        cusip="912828ZG8",
        issue_date=date(2023, 8, 15),
        maturity_date=date(2033, 8, 15),
        security_type=BondType.TREASURY_NOTE,
        interest_rate=Decimal("4.125"),
        price=Decimal("99.50"),
        yield_value=Decimal("4.18"),
        source=DataSource.TREASURY_DIRECT,
        quality=DataQuality.HIGH,
    )


@pytest.fixture
def sample_bond_metadata() -> BondMetadata:
    """Fixture providing sample bond metadata."""
    return BondMetadata(
        figi="BBG00TESTFIGI",
        cusip="912828ZG8",
        isin="US912828ZG88",
        name="United States Treasury Note 4.125% 15-Aug-2033",
        issuer="United States Treasury",
        security_type=BondType.TREASURY_NOTE,
        maturity_date=date(2033, 8, 15),
        coupon_rate=Decimal("4.125"),
        source=DataSource.OPENFIGI,
    )


@pytest.fixture
def mock_fred_response() -> Dict[str, Any]:
    """Mock FRED API response."""
    return {
        "observations": [
            {"date": "2025-10-08", "value": "4.20"},
            {"date": "2025-10-09", "value": "4.23"},
            {"date": "2025-10-10", "value": "4.25"},
        ]
    }


@pytest.fixture
def mock_treasury_response() -> Dict[str, Any]:
    """Mock TreasuryDirect API response."""
    return {
        "SecurityList": {
            "Security": [
                {
                    "cusip": "912828ZG8",
                    "issueDate": "2023-08-15",
                    "maturityDate": "2033-08-15",
                    "securityType": "Note",
                    "interestRate": "4.125",
                    "price": "99.50",
                }
            ]
        }
    }


@pytest.fixture
def mock_openfigi_response() -> list[Dict[str, Any]]:
    """Mock OpenFIGI API response."""
    return [
        {
            "data": [
                {
                    "figi": "BBG00TESTFIGI",
                    "compositeFIGI": "912828ZG8",
                    "securityDescription": "United States Treasury Note",
                    "name": "United States Treasury Note 4.125% 15-Aug-2033",
                    "issuerName": "United States Treasury",
                    "maturity": "2033-08-15",
                    "coupon": "4.125",
                }
            ]
        }
    ]
