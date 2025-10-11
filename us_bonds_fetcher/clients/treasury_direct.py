"""
TreasuryDirect API client for individual Treasury securities and auction data.
"""

import logging
from datetime import date, datetime
from typing import List, Optional, Dict, Any
from decimal import Decimal, InvalidOperation
import xml.etree.ElementTree as ET

import xmltodict

from us_bonds_fetcher.base_client import BaseAPIClient, APIError
from us_bonds_fetcher.models import (
    TreasurySecurity,
    BondType,
    DataSource,
    DataQuality,
)


logger = logging.getLogger(__name__)


class TreasuryDirectClient(BaseAPIClient):
    """Client for TreasuryDirect API to fetch individual Treasury securities."""
    
    def __init__(self, **kwargs: Any) -> None:
        """
        Initialize TreasuryDirect API client.
        
        Note: TreasuryDirect API doesn't require an API key.
        
        Args:
            **kwargs: Additional arguments for BaseAPIClient
        """
        super().__init__(api_key=None, **kwargs)
        logger.info("Initialized TreasuryDirect API client")
    
    def _get_base_url(self) -> str:
        """Get TreasuryDirect API base URL."""
        return "https://www.treasurydirect.gov/TA_WS"
    
    def _parse_security_type(self, type_str: str) -> BondType:
        """Parse security type string to BondType enum."""
        type_map = {
            "Bill": BondType.TREASURY_BILL,
            "Note": BondType.TREASURY_NOTE,
            "Bond": BondType.TREASURY_BOND,
            "TIPS": BondType.TIPS,
            "FRN": BondType.FRN,
        }
        
        for key, value in type_map.items():
            if key.lower() in type_str.lower():
                return value
        
        return BondType.TREASURY_NOTE  # Default
    
    def get_securities(
        self,
        issue_date: Optional[date] = None,
        maturity_date: Optional[date] = None,
        security_type: Optional[str] = None,
        days: int = 365,
    ) -> List[TreasurySecurity]:
        """
        Get Treasury securities from TreasuryDirect.
        
        Args:
            issue_date: Filter by issue date
            maturity_date: Filter by maturity date
            security_type: Filter by security type (Bill, Note, Bond, TIPS, FRN)
            days: Number of days back to search (default 365)
            
        Returns:
            List of TreasurySecurity objects
            
        Raises:
            APIError: On API errors
        """
        # TreasuryDirect API uses different endpoints for different queries
        # We'll use the securities endpoint
        params: Dict[str, Any] = {
            "format": "json",
            "days": days,
        }
        
        if security_type:
            params["type"] = security_type
        
        try:
            response = self._get("securities", params=params)
            
            # TreasuryDirect returns XML, so we need to handle it
            if "xml" in response.headers.get("content-type", "").lower():
                data = xmltodict.parse(response.content)
            else:
                data = response.json()
            
            securities = self._parse_securities_response(data)
            
            # Apply additional filters
            if issue_date:
                securities = [s for s in securities if s.issue_date == issue_date]
            if maturity_date:
                securities = [s for s in securities if s.maturity_date == maturity_date]
            
            logger.info(f"Retrieved {len(securities)} Treasury securities")
            return securities
            
        except Exception as e:
            logger.error(f"Failed to fetch Treasury securities: {e}")
            raise APIError(f"Failed to fetch Treasury securities: {e}") from e
    
    def _parse_securities_response(self, data: Dict[str, Any]) -> List[TreasurySecurity]:
        """Parse securities response data."""
        securities = []
        
        # Handle different response structures
        security_list = []
        if isinstance(data, dict):
            if "SecurityList" in data:
                security_list = data["SecurityList"].get("Security", [])
            elif "security" in data:
                security_list = data["security"]
                if not isinstance(security_list, list):
                    security_list = [security_list]
        
        for sec_data in security_list:
            try:
                security = self._parse_security(sec_data)
                if security:
                    securities.append(security)
            except Exception as e:
                logger.warning(f"Failed to parse security: {e}")
                continue
        
        return securities
    
    def _parse_security(self, sec_data: Dict[str, Any]) -> Optional[TreasurySecurity]:
        """Parse individual security data."""
        try:
            # Extract fields (field names may vary)
            cusip = sec_data.get("cusip") or sec_data.get("CUSIP", "")
            if not cusip or len(cusip) != 9:
                return None
            
            issue_date_str = sec_data.get("issueDate") or sec_data.get("IssueDate", "")
            maturity_date_str = sec_data.get("maturityDate") or sec_data.get("MaturityDate", "")
            
            if not issue_date_str or not maturity_date_str:
                return None
            
            # Parse dates
            issue_date = datetime.strptime(issue_date_str, "%Y-%m-%d").date()
            maturity_date = datetime.strptime(maturity_date_str, "%Y-%m-%d").date()
            
            # Get security type
            type_str = sec_data.get("securityType") or sec_data.get("SecurityType", "Note")
            security_type = self._parse_security_type(type_str)
            
            # Get interest rate if available
            interest_rate = None
            rate_str = sec_data.get("interestRate") or sec_data.get("InterestRate")
            if rate_str:
                try:
                    interest_rate = Decimal(str(rate_str))
                except (ValueError, TypeError, InvalidOperation):
                    pass
            
            # Get price if available
            price = None
            price_str = sec_data.get("price") or sec_data.get("Price")
            if price_str:
                try:
                    price = Decimal(str(price_str))
                except (ValueError, TypeError, InvalidOperation):
                    pass
            
            return TreasurySecurity(
                cusip=cusip,
                issue_date=issue_date,
                maturity_date=maturity_date,
                security_type=security_type,
                interest_rate=interest_rate,
                price=price,
                source=DataSource.TREASURY_DIRECT,
                quality=DataQuality.HIGH,
                metadata=sec_data,
            )
            
        except Exception as e:
            logger.debug(f"Failed to parse security data: {e}")
            return None
    
    def get_security_by_cusip(self, cusip: str) -> Optional[TreasurySecurity]:
        """
        Get a specific Treasury security by CUSIP.
        
        Args:
            cusip: CUSIP identifier
            
        Returns:
            TreasurySecurity object or None if not found
        """
        # Fetch recent securities and filter
        securities = self.get_securities(days=730)  # Search last 2 years
        
        for security in securities:
            if security.cusip == cusip.upper():
                return security
        
        return None
