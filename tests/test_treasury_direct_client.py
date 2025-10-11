"""
Unit tests for TreasuryDirect API client.
"""

import pytest
from datetime import date, datetime
from decimal import Decimal
from typing import Dict, Any
from unittest.mock import Mock, patch, MagicMock

from us_bonds_fetcher.clients.treasury_direct import TreasuryDirectClient
from us_bonds_fetcher.models import (
    TreasurySecurity,
    BondType,
    DataSource,
    DataQuality,
)
from us_bonds_fetcher.base_client import APIError


class TestTreasuryDirectClient:
    """Test suite for TreasuryDirectClient."""
    
    def test_initialization(self):
        """Test client initialization without API key."""
        client = TreasuryDirectClient()
        
        assert client is not None
        assert client.api_key is None
    
    def test_initialization_with_timeout(self):
        """Test client initialization with custom timeout."""
        client = TreasuryDirectClient(timeout=60)
        
        assert client is not None
        assert client.timeout == 60
    
    def test_base_url(self):
        """Test base URL configuration."""
        client = TreasuryDirectClient()
        
        assert client._get_base_url() == "https://www.treasurydirect.gov/TA_WS"
    
    def test_parse_security_type_bill(self):
        """Test parsing Bill security type."""
        client = TreasuryDirectClient()
        
        result = client._parse_security_type("Bill")
        assert result == BondType.TREASURY_BILL
        
        result = client._parse_security_type("Treasury Bill")
        assert result == BondType.TREASURY_BILL
    
    def test_parse_security_type_note(self):
        """Test parsing Note security type."""
        client = TreasuryDirectClient()
        
        result = client._parse_security_type("Note")
        assert result == BondType.TREASURY_NOTE
        
        result = client._parse_security_type("Treasury Note")
        assert result == BondType.TREASURY_NOTE
    
    def test_parse_security_type_bond(self):
        """Test parsing Bond security type."""
        client = TreasuryDirectClient()
        
        result = client._parse_security_type("Bond")
        assert result == BondType.TREASURY_BOND
        
        result = client._parse_security_type("Treasury Bond")
        assert result == BondType.TREASURY_BOND
    
    def test_parse_security_type_tips(self):
        """Test parsing TIPS security type."""
        client = TreasuryDirectClient()
        
        result = client._parse_security_type("TIPS")
        assert result == BondType.TIPS
        
        result = client._parse_security_type("Treasury TIPS")
        assert result == BondType.TIPS
    
    def test_parse_security_type_frn(self):
        """Test parsing FRN security type."""
        client = TreasuryDirectClient()
        
        result = client._parse_security_type("FRN")
        assert result == BondType.FRN
        
        # "Floating Rate Note" contains "Note" so it matches Note first
        result = client._parse_security_type("Treasury FRN")
        assert result == BondType.FRN
    
    def test_parse_security_type_unknown_defaults_to_note(self):
        """Test unknown security type defaults to Note."""
        client = TreasuryDirectClient()
        
        result = client._parse_security_type("Unknown Type")
        assert result == BondType.TREASURY_NOTE
        
        result = client._parse_security_type("")
        assert result == BondType.TREASURY_NOTE
    
    def test_parse_security_valid(self):
        """Test parsing valid security data."""
        client = TreasuryDirectClient()
        
        sec_data = {
            "cusip": "912828ZG8",
            "issueDate": "2023-08-15",
            "maturityDate": "2033-08-15",
            "securityType": "Note",
            "interestRate": "4.125",
            "price": "99.50",
        }
        
        security = client._parse_security(sec_data)
        
        assert security is not None
        assert security.cusip == "912828ZG8"
        assert security.issue_date == date(2023, 8, 15)
        assert security.maturity_date == date(2033, 8, 15)
        assert security.security_type == BondType.TREASURY_NOTE
        assert security.interest_rate == Decimal("4.125")
        assert security.price == Decimal("99.50")
        assert security.source == DataSource.TREASURY_DIRECT
        assert security.quality == DataQuality.HIGH
    
    def test_parse_security_alternative_field_names(self):
        """Test parsing security with alternative field names."""
        client = TreasuryDirectClient()
        
        sec_data = {
            "CUSIP": "912828ZG8",
            "IssueDate": "2023-08-15",
            "MaturityDate": "2033-08-15",
            "SecurityType": "Bond",
            "InterestRate": "5.00",
            "Price": "100.00",
        }
        
        security = client._parse_security(sec_data)
        
        assert security is not None
        assert security.cusip == "912828ZG8"
        assert security.security_type == BondType.TREASURY_BOND
        assert security.interest_rate == Decimal("5.00")
    
    def test_parse_security_invalid_cusip_length(self):
        """Test parsing security with invalid CUSIP length returns None."""
        client = TreasuryDirectClient()
        
        sec_data = {
            "cusip": "12345",  # Too short
            "issueDate": "2023-08-15",
            "maturityDate": "2033-08-15",
            "securityType": "Note",
        }
        
        security = client._parse_security(sec_data)
        assert security is None
    
    def test_parse_security_missing_cusip(self):
        """Test parsing security without CUSIP returns None."""
        client = TreasuryDirectClient()
        
        sec_data = {
            "issueDate": "2023-08-15",
            "maturityDate": "2033-08-15",
            "securityType": "Note",
        }
        
        security = client._parse_security(sec_data)
        assert security is None
    
    def test_parse_security_missing_dates(self):
        """Test parsing security without dates returns None."""
        client = TreasuryDirectClient()
        
        sec_data = {
            "cusip": "912828ZG8",
            "securityType": "Note",
        }
        
        security = client._parse_security(sec_data)
        assert security is None
    
    def test_parse_security_invalid_date_format(self):
        """Test parsing security with invalid date format returns None."""
        client = TreasuryDirectClient()
        
        sec_data = {
            "cusip": "912828ZG8",
            "issueDate": "invalid-date",
            "maturityDate": "2033-08-15",
            "securityType": "Note",
        }
        
        security = client._parse_security(sec_data)
        assert security is None
    
    def test_parse_security_without_interest_rate(self):
        """Test parsing security without interest rate."""
        client = TreasuryDirectClient()
        
        sec_data = {
            "cusip": "912828ZG8",
            "issueDate": "2023-08-15",
            "maturityDate": "2033-08-15",
            "securityType": "Bill",
        }
        
        security = client._parse_security(sec_data)
        
        assert security is not None
        assert security.interest_rate is None
    
    def test_parse_security_without_price(self):
        """Test parsing security without price."""
        client = TreasuryDirectClient()
        
        sec_data = {
            "cusip": "912828ZG8",
            "issueDate": "2023-08-15",
            "maturityDate": "2033-08-15",
            "securityType": "Note",
            "interestRate": "4.125",
        }
        
        security = client._parse_security(sec_data)
        
        assert security is not None
        assert security.price is None
    
    def test_parse_security_invalid_interest_rate(self):
        """Test parsing security with invalid interest rate."""
        client = TreasuryDirectClient()
        
        sec_data = {
            "cusip": "912828ZG8",
            "issueDate": "2023-08-15",
            "maturityDate": "2033-08-15",
            "securityType": "Note",
            "interestRate": "invalid",
        }
        
        security = client._parse_security(sec_data)
        
        assert security is not None
        assert security.interest_rate is None
    
    def test_parse_security_invalid_price(self):
        """Test parsing security with invalid price."""
        client = TreasuryDirectClient()
        
        sec_data = {
            "cusip": "912828ZG8",
            "issueDate": "2023-08-15",
            "maturityDate": "2033-08-15",
            "securityType": "Note",
            "price": "invalid",
        }
        
        security = client._parse_security(sec_data)
        
        assert security is not None
        assert security.price is None
    
    def test_parse_securities_response_with_security_list(self):
        """Test parsing response with SecurityList structure."""
        client = TreasuryDirectClient()
        
        data = {
            "SecurityList": {
                "Security": [
                    {
                        "cusip": "912828ZG8",
                        "issueDate": "2023-08-15",
                        "maturityDate": "2033-08-15",
                        "securityType": "Note",
                        "interestRate": "4.125",
                    },
                    {
                        "cusip": "912828AB1",
                        "issueDate": "2024-01-15",
                        "maturityDate": "2034-01-15",
                        "securityType": "Bond",
                        "interestRate": "5.00",
                    },
                ]
            }
        }
        
        securities = client._parse_securities_response(data)
        
        assert len(securities) == 2
        assert securities[0].cusip == "912828ZG8"
        assert securities[1].cusip == "912828AB1"
    
    def test_parse_securities_response_with_security_key(self):
        """Test parsing response with security key structure."""
        client = TreasuryDirectClient()
        
        data = {
            "security": [
                {
                    "cusip": "912828ZG8",
                    "issueDate": "2023-08-15",
                    "maturityDate": "2033-08-15",
                    "securityType": "Note",
                }
            ]
        }
        
        securities = client._parse_securities_response(data)
        
        assert len(securities) == 1
        assert securities[0].cusip == "912828ZG8"
    
    def test_parse_securities_response_single_security(self):
        """Test parsing response with single security (not in list)."""
        client = TreasuryDirectClient()
        
        data = {
            "security": {
                "cusip": "912828ZG8",
                "issueDate": "2023-08-15",
                "maturityDate": "2033-08-15",
                "securityType": "Note",
            }
        }
        
        securities = client._parse_securities_response(data)
        
        assert len(securities) == 1
        assert securities[0].cusip == "912828ZG8"
    
    def test_parse_securities_response_empty_list(self):
        """Test parsing response with empty security list."""
        client = TreasuryDirectClient()
        
        data = {
            "SecurityList": {
                "Security": []
            }
        }
        
        securities = client._parse_securities_response(data)
        
        assert len(securities) == 0
    
    def test_parse_securities_response_invalid_security_skipped(self):
        """Test that invalid securities are skipped during parsing."""
        client = TreasuryDirectClient()
        
        data = {
            "SecurityList": {
                "Security": [
                    {
                        "cusip": "912828ZG8",
                        "issueDate": "2023-08-15",
                        "maturityDate": "2033-08-15",
                        "securityType": "Note",
                    },
                    {
                        "cusip": "123",  # Invalid CUSIP
                        "issueDate": "2024-01-15",
                        "maturityDate": "2034-01-15",
                    },
                ]
            }
        }
        
        securities = client._parse_securities_response(data)
        
        assert len(securities) == 1
        assert securities[0].cusip == "912828ZG8"
    
    @patch('us_bonds_fetcher.clients.treasury_direct.TreasuryDirectClient._get')
    def test_get_securities_json_response(self, mock_get):
        """Test get_securities with JSON response."""
        client = TreasuryDirectClient()
        
        mock_response = Mock()
        mock_response.headers = {"content-type": "application/json"}
        mock_response.json.return_value = {
            "SecurityList": {
                "Security": [
                    {
                        "cusip": "912828ZG8",
                        "issueDate": "2023-08-15",
                        "maturityDate": "2033-08-15",
                        "securityType": "Note",
                        "interestRate": "4.125",
                    }
                ]
            }
        }
        mock_get.return_value = mock_response
        
        securities = client.get_securities(days=365)
        
        assert len(securities) == 1
        assert securities[0].cusip == "912828ZG8"
        mock_get.assert_called_once_with("securities", params={"format": "json", "days": 365})
    
    @patch('us_bonds_fetcher.clients.treasury_direct.TreasuryDirectClient._get')
    @patch('us_bonds_fetcher.clients.treasury_direct.xmltodict.parse')
    def test_get_securities_xml_response(self, mock_xmltodict, mock_get):
        """Test get_securities with XML response."""
        client = TreasuryDirectClient()
        
        mock_response = Mock()
        mock_response.headers = {"content-type": "application/xml"}
        mock_response.content = b"<xml>data</xml>"
        mock_get.return_value = mock_response
        
        mock_xmltodict.return_value = {
            "SecurityList": {
                "Security": [
                    {
                        "cusip": "912828ZG8",
                        "issueDate": "2023-08-15",
                        "maturityDate": "2033-08-15",
                        "securityType": "Note",
                    }
                ]
            }
        }
        
        securities = client.get_securities(days=365)
        
        assert len(securities) == 1
        assert securities[0].cusip == "912828ZG8"
        mock_xmltodict.assert_called_once_with(b"<xml>data</xml>")
    
    @patch('us_bonds_fetcher.clients.treasury_direct.TreasuryDirectClient._get')
    def test_get_securities_with_security_type_filter(self, mock_get):
        """Test get_securities with security type filter."""
        client = TreasuryDirectClient()
        
        mock_response = Mock()
        mock_response.headers = {"content-type": "application/json"}
        mock_response.json.return_value = {"SecurityList": {"Security": []}}
        mock_get.return_value = mock_response
        
        client.get_securities(security_type="Note", days=180)
        
        mock_get.assert_called_once_with(
            "securities",
            params={"format": "json", "days": 180, "type": "Note"}
        )
    
    @patch('us_bonds_fetcher.clients.treasury_direct.TreasuryDirectClient._get')
    def test_get_securities_with_issue_date_filter(self, mock_get):
        """Test get_securities with issue date filter."""
        client = TreasuryDirectClient()
        
        mock_response = Mock()
        mock_response.headers = {"content-type": "application/json"}
        mock_response.json.return_value = {
            "SecurityList": {
                "Security": [
                    {
                        "cusip": "912828ZG8",
                        "issueDate": "2023-08-15",
                        "maturityDate": "2033-08-15",
                        "securityType": "Note",
                    },
                    {
                        "cusip": "912828AB1",
                        "issueDate": "2024-01-15",
                        "maturityDate": "2034-01-15",
                        "securityType": "Note",
                    },
                ]
            }
        }
        mock_get.return_value = mock_response
        
        issue_date = date(2023, 8, 15)
        securities = client.get_securities(issue_date=issue_date)
        
        assert len(securities) == 1
        assert securities[0].cusip == "912828ZG8"
        assert securities[0].issue_date == issue_date
    
    @patch('us_bonds_fetcher.clients.treasury_direct.TreasuryDirectClient._get')
    def test_get_securities_with_maturity_date_filter(self, mock_get):
        """Test get_securities with maturity date filter."""
        client = TreasuryDirectClient()
        
        mock_response = Mock()
        mock_response.headers = {"content-type": "application/json"}
        mock_response.json.return_value = {
            "SecurityList": {
                "Security": [
                    {
                        "cusip": "912828ZG8",
                        "issueDate": "2023-08-15",
                        "maturityDate": "2033-08-15",
                        "securityType": "Note",
                    },
                    {
                        "cusip": "912828AB1",
                        "issueDate": "2023-08-15",
                        "maturityDate": "2034-01-15",
                        "securityType": "Note",
                    },
                ]
            }
        }
        mock_get.return_value = mock_response
        
        maturity_date = date(2033, 8, 15)
        securities = client.get_securities(maturity_date=maturity_date)
        
        assert len(securities) == 1
        assert securities[0].cusip == "912828ZG8"
        assert securities[0].maturity_date == maturity_date
    
    @patch('us_bonds_fetcher.clients.treasury_direct.TreasuryDirectClient._get')
    def test_get_securities_api_error(self, mock_get):
        """Test get_securities handles API errors."""
        client = TreasuryDirectClient()
        
        mock_get.side_effect = Exception("API connection failed")
        
        with pytest.raises(APIError, match="Failed to fetch Treasury securities"):
            client.get_securities()
    
    @patch('us_bonds_fetcher.clients.treasury_direct.TreasuryDirectClient.get_securities')
    def test_get_security_by_cusip_found(self, mock_get_securities):
        """Test get_security_by_cusip when security is found."""
        client = TreasuryDirectClient()
        
        mock_securities = [
            TreasurySecurity(
                cusip="912828ZG8",
                issue_date=date(2023, 8, 15),
                maturity_date=date(2033, 8, 15),
                security_type=BondType.TREASURY_NOTE,
                source=DataSource.TREASURY_DIRECT,
                quality=DataQuality.HIGH,
            ),
            TreasurySecurity(
                cusip="912828AB1",
                issue_date=date(2024, 1, 15),
                maturity_date=date(2034, 1, 15),
                security_type=BondType.TREASURY_BOND,
                source=DataSource.TREASURY_DIRECT,
                quality=DataQuality.HIGH,
            ),
        ]
        mock_get_securities.return_value = mock_securities
        
        security = client.get_security_by_cusip("912828ZG8")
        
        assert security is not None
        assert security.cusip == "912828ZG8"
        mock_get_securities.assert_called_once_with(days=730)
    
    @patch('us_bonds_fetcher.clients.treasury_direct.TreasuryDirectClient.get_securities')
    def test_get_security_by_cusip_not_found(self, mock_get_securities):
        """Test get_security_by_cusip when security is not found."""
        client = TreasuryDirectClient()
        
        mock_securities = [
            TreasurySecurity(
                cusip="912828AB1",
                issue_date=date(2024, 1, 15),
                maturity_date=date(2034, 1, 15),
                security_type=BondType.TREASURY_BOND,
                source=DataSource.TREASURY_DIRECT,
                quality=DataQuality.HIGH,
            ),
        ]
        mock_get_securities.return_value = mock_securities
        
        security = client.get_security_by_cusip("912828ZG8")
        
        assert security is None
    
    @patch('us_bonds_fetcher.clients.treasury_direct.TreasuryDirectClient.get_securities')
    def test_get_security_by_cusip_case_insensitive(self, mock_get_securities):
        """Test get_security_by_cusip is case insensitive."""
        client = TreasuryDirectClient()
        
        mock_securities = [
            TreasurySecurity(
                cusip="912828ZG8",
                issue_date=date(2023, 8, 15),
                maturity_date=date(2033, 8, 15),
                security_type=BondType.TREASURY_NOTE,
                source=DataSource.TREASURY_DIRECT,
                quality=DataQuality.HIGH,
            ),
        ]
        mock_get_securities.return_value = mock_securities
        
        security = client.get_security_by_cusip("912828zg8")
        
        assert security is not None
        assert security.cusip == "912828ZG8"
    
    @patch('us_bonds_fetcher.clients.treasury_direct.TreasuryDirectClient.get_securities')
    def test_get_security_by_cusip_empty_list(self, mock_get_securities):
        """Test get_security_by_cusip with empty securities list."""
        client = TreasuryDirectClient()
        
        mock_get_securities.return_value = []
        
        security = client.get_security_by_cusip("912828ZG8")
        
        assert security is None
