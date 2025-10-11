"""
OpenFIGI API client for bond identifier mapping and metadata.
"""

import logging
from typing import List, Optional, Dict, Any
from decimal import Decimal
from datetime import datetime, date

from us_bonds_fetcher.base_client import BaseAPIClient, APIError
from us_bonds_fetcher.models import BondMetadata, BondType, DataSource


logger = logging.getLogger(__name__)


class OpenFIGIClient(BaseAPIClient):
    """Client for OpenFIGI API to map bond identifiers and get metadata."""
    
    def __init__(self, api_key: Optional[str] = None, **kwargs: Any) -> None:
        """
        Initialize OpenFIGI API client.
        
        Args:
            api_key: Optional OpenFIGI API key (increases rate limits)
            **kwargs: Additional arguments for BaseAPIClient
            
        Note: 
            API key is optional but recommended for higher rate limits.
            Rate limits: 25 requests/minute (with or without key)
            Batch size: 10 jobs/request without key, 100 with key
        """
        # OpenFIGI allows unauthenticated requests with lower limits
        # Use 20/60 to leave buffer and avoid rate limits (docs say 25/min)
        super().__init__(api_key=api_key, rate_limit_calls=20, rate_limit_period=60, **kwargs)
        logger.info(f"Initialized OpenFIGI API client (API key: {'present' if api_key else 'absent'})")
    
    def _get_base_url(self) -> str:
        """Get OpenFIGI API base URL."""
        return "https://api.openfigi.com/v3"
    
    def _get_default_headers(self) -> Dict[str, str]:
        """Get default headers including API key if provided."""
        headers = super()._get_default_headers()
        headers["Content-Type"] = "application/json"
        
        if self.api_key:
            headers["X-OPENFIGI-APIKEY"] = self.api_key
        
        return headers
    
    def map_identifiers(
        self,
        id_type: str,
        id_value: str,
        exchange_code: Optional[str] = None,
    ) -> List[BondMetadata]:
        """
        Map bond identifier to FIGI and get metadata.
        
        Args:
            id_type: Type of identifier (ID_ISIN, ID_CUSIP, TICKER, etc.)
            id_value: Identifier value
            exchange_code: Optional exchange code for filtering
            
        Returns:
            List of BondMetadata objects
            
        Raises:
            APIError: On API errors
        """
        request_body = [
            {
                "idType": id_type,
                "idValue": id_value,
            }
        ]
        
        if exchange_code:
            request_body[0]["exchCode"] = exchange_code
        
        try:
            response = self._post("mapping", data=request_body)
            results = response.json()
            
            metadata_list = []
            for result in results:
                if "error" in result:
                    logger.warning(
                        f"OpenFIGI mapping error for {id_type}={id_value}: {result['error']}"
                    )
                    continue
                
                if "data" in result:
                    data_items = result["data"]
                    # Log when multiple matches found
                    if len(data_items) > 1:
                        logger.warning(
                            f"Multiple matches ({len(data_items)}) found for "
                            f"{id_type}={id_value}. Returning all matches."
                        )
                    
                    for item in data_items:
                        metadata = self._parse_figi_data(item)
                        if metadata:
                            metadata_list.append(metadata)
            
            logger.info(f"Mapped {id_type}={id_value} to {len(metadata_list)} results")
            return metadata_list
            
        except Exception as e:
            logger.error(f"Failed to map identifier {id_type}={id_value}: {e}")
            raise APIError(f"Failed to map identifier: {e}") from e
    
    def get_by_cusip(self, cusip: str) -> List[BondMetadata]:
        """
        Get bond metadata by CUSIP.
        
        Args:
            cusip: CUSIP identifier
            
        Returns:
            List of BondMetadata objects
        """
        return self.map_identifiers("ID_CUSIP", cusip)
    
    def get_by_isin(self, isin: str) -> List[BondMetadata]:
        """
        Get bond metadata by ISIN.
        
        Args:
            isin: ISIN identifier
            
        Returns:
            List of BondMetadata objects
        """
        return self.map_identifiers("ID_ISIN", isin)
    
    def get_by_figi(self, figi: str) -> List[BondMetadata]:
        """
        Get bond metadata by FIGI.
        
        Args:
            figi: FIGI identifier
            
        Returns:
            List of BondMetadata objects
        """
        return self.map_identifiers("ID_BB_GLOBAL", figi)
    
    def _parse_figi_data(self, data: Dict[str, Any]) -> Optional[BondMetadata]:
        """Parse OpenFIGI response data to BondMetadata."""
        try:
            # Determine if this is a bond
            security_type = data.get("securityType2", "")
            security_desc = data.get("securityDescription", "")
            
            # Filter to bonds only
            if not any(
                term in security_type.lower() or term in security_desc.lower()
                for term in ["bond", "note", "bill", "treasury", "debt"]
            ):
                return None
            
            # Parse bond type
            bond_type = None
            if "treasury" in security_desc.lower():
                if "bill" in security_desc.lower():
                    bond_type = BondType.TREASURY_BILL
                elif "note" in security_desc.lower():
                    bond_type = BondType.TREASURY_NOTE
                elif "bond" in security_desc.lower():
                    bond_type = BondType.TREASURY_BOND
                elif "tips" in security_desc.lower():
                    bond_type = BondType.TIPS
            
            # Parse maturity date
            maturity_date = None
            maturity_str = data.get("maturity")
            if maturity_str:
                try:
                    maturity_date = datetime.strptime(maturity_str, "%Y-%m-%d").date()
                except ValueError:
                    pass
            
            # Parse coupon rate
            coupon_rate = None
            coupon_str = data.get("coupon")
            if coupon_str:
                try:
                    coupon_rate = Decimal(str(coupon_str))
                except (ValueError, TypeError):
                    pass
            
            return BondMetadata(
                figi=data.get("figi"),
                cusip=data.get("compositeFIGI"),  # OpenFIGI sometimes returns composite FIGI
                isin=data.get("marketSector"),
                ticker=data.get("ticker"),
                name=data.get("name") or security_desc,
                issuer=data.get("issuerName"),
                security_type=bond_type,
                maturity_date=maturity_date,
                coupon_rate=coupon_rate,
                source=DataSource.OPENFIGI,
                metadata=data,
            )
            
        except Exception as e:
            logger.debug(f"Failed to parse FIGI data: {e}")
            return None
    
    def bulk_map(
        self,
        identifiers: List[Dict[str, str]]
    ) -> List[List[BondMetadata]]:
        """
        Map multiple identifiers in bulk.
        
        Args:
            identifiers: List of identifier dicts with 'idType' and 'idValue' keys
            
        Returns:
            List of lists of BondMetadata objects (one list per identifier)
            
        Raises:
            ValueError: If batch size exceeds limits
            APIError: On API errors
            
        Note: 
            OpenFIGI limits batch sizes to:
            - 10 jobs without API key
            - 100 jobs with API key
            Returns HTTP 413 if limit exceeded.
        """
        max_jobs = 100 if self.api_key else 10
        
        if len(identifiers) > max_jobs:
            raise ValueError(
                f"Too many jobs ({len(identifiers)}). Max is {max_jobs} "
                f"({'with' if self.api_key else 'without'} API key)"
            )
        
        try:
            response = self._post("mapping", data=identifiers)
            results = response.json()
            
            all_metadata = []
            for result in results:
                metadata_list = []
                
                if "error" in result:
                    logger.warning(f"OpenFIGI mapping error: {result['error']}")
                elif "data" in result:
                    for item in result["data"]:
                        metadata = self._parse_figi_data(item)
                        if metadata:
                            metadata_list.append(metadata)
                
                all_metadata.append(metadata_list)
            
            logger.info(f"Bulk mapped {len(identifiers)} identifiers")
            return all_metadata
            
        except Exception as e:
            logger.error(f"Failed to bulk map identifiers: {e}")
            raise APIError(f"Failed to bulk map identifiers: {e}") from e
