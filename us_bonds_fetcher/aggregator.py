"""
Data aggregator to combine and complement data from multiple sources.
"""

import logging
from datetime import datetime
from typing import List, Optional, Dict, Any
from decimal import Decimal

from us_bonds_fetcher.models import (
    BondData,
    TreasuryYield,
    TreasurySecurity,
    BondMetadata,
    BondType,
    DataSource,
)
from us_bonds_fetcher.validation import DataValidator
from us_bonds_fetcher.clients.fred import FREDClient
from us_bonds_fetcher.clients.treasury_direct import TreasuryDirectClient
from us_bonds_fetcher.clients.openfigi import OpenFIGIClient


logger = logging.getLogger(__name__)


class BondsDataAggregator:
    """
    Aggregator to combine bond data from multiple sources with quality checks.
    """
    
    def __init__(
        self,
        fred_client: Optional[FREDClient] = None,
        treasury_client: Optional[TreasuryDirectClient] = None,
        figi_client: Optional[OpenFIGIClient] = None,
    ) -> None:
        """
        Initialize data aggregator.
        
        Args:
            fred_client: FRED API client
            treasury_client: TreasuryDirect API client
            figi_client: OpenFIGI API client
        """
        self.fred_client = fred_client
        self.treasury_client = treasury_client
        self.figi_client = figi_client
        self.validator = DataValidator()
        
        logger.info("Initialized BondsDataAggregator")
    
    def get_treasury_bond(
        self,
        cusip: str,
        fetch_metadata: bool = True,
    ) -> Optional[BondData]:
        """
        Get comprehensive Treasury bond data from multiple sources.
        
        Args:
            cusip: CUSIP identifier
            fetch_metadata: Whether to fetch metadata from OpenFIGI
            
        Returns:
            Aggregated BondData or None if not found
        """
        sources_data: Dict[str, Dict[str, Any]] = {}
        bond_data_dict: Dict[str, Any] = {
            "identifier": cusip,
            "cusip": cusip,
            "bond_type": BondType.TREASURY_NOTE,
            "sources": [],
            "source_data": {},
        }
        
        # 1. Get data from TreasuryDirect
        if self.treasury_client:
            try:
                security = self.treasury_client.get_security_by_cusip(cusip)
                if security:
                    bond_data_dict["bond_type"] = security.security_type
                    bond_data_dict["issue_date"] = security.issue_date
                    bond_data_dict["maturity_date"] = security.maturity_date
                    bond_data_dict["coupon_rate"] = security.interest_rate
                    bond_data_dict["price"] = security.price
                    bond_data_dict["yield_to_maturity"] = security.yield_value
                    bond_data_dict["sources"].append(DataSource.TREASURY_DIRECT)
                    bond_data_dict["source_data"]["treasury_direct"] = security.model_dump()
                    
                    logger.info(f"Retrieved TreasuryDirect data for {cusip}")
            except Exception as e:
                logger.warning(f"Failed to fetch TreasuryDirect data for {cusip}: {e}")
        
        # 2. Get metadata from OpenFIGI
        if self.figi_client and fetch_metadata:
            try:
                metadata_list = self.figi_client.get_by_cusip(cusip)
                if metadata_list:
                    metadata = metadata_list[0]  # Take first result
                    bond_data_dict["figi"] = metadata.figi
                    bond_data_dict["isin"] = metadata.isin
                    bond_data_dict["name"] = metadata.name
                    bond_data_dict["issuer"] = metadata.issuer
                    
                    # Complement missing data
                    if not bond_data_dict.get("maturity_date") and metadata.maturity_date:
                        bond_data_dict["maturity_date"] = metadata.maturity_date
                    if not bond_data_dict.get("coupon_rate") and metadata.coupon_rate:
                        bond_data_dict["coupon_rate"] = metadata.coupon_rate
                    
                    bond_data_dict["sources"].append(DataSource.OPENFIGI)
                    bond_data_dict["source_data"]["openfigi"] = metadata.model_dump()
                    
                    logger.info(f"Retrieved OpenFIGI metadata for {cusip}")
            except Exception as e:
                logger.warning(f"Failed to fetch OpenFIGI data for {cusip}: {e}")
        
        # If no data found, return None
        if not bond_data_dict["sources"]:
            logger.warning(f"No data found for {cusip}")
            return None
        
        # Calculate quality score based on data sources and completeness
        quality_score = self._calculate_quality_score(bond_data_dict)
        bond_data_dict["quality_score"] = quality_score
        bond_data_dict["last_updated"] = datetime.now()
        
        # Create BondData object
        bond_data = BondData(**bond_data_dict)
        
        # Validate
        validation = self.validator.validate_bond_data(bond_data)
        if not validation.is_valid:
            logger.warning(f"Validation issues for {cusip}: {validation.issues}")
        
        bond_data.quality_score = validation.quality_score
        
        return bond_data
    
    def get_yield_curve(
        self,
        observation_date: Optional[Any] = None,
        validate: bool = True,
    ) -> List[TreasuryYield]:
        """
        Get validated yield curve data.
        
        Args:
            observation_date: Date for yield curve (defaults to latest)
            validate: Whether to validate data quality
            
        Returns:
            List of validated TreasuryYield objects
        """
        if not self.fred_client:
            raise ValueError("FRED client required for yield curve data")
        
        yields = self.fred_client.get_yield_curve(observation_date=observation_date)
        
        if validate:
            validated_yields = []
            for yield_data in yields:
                validation = self.validator.validate_treasury_yield(yield_data)
                
                if validation.is_valid:
                    validated_yields.append(yield_data)
                else:
                    logger.warning(
                        f"Skipping invalid yield for {yield_data.maturity}: {validation.issues}"
                    )
            
            logger.info(f"Validated {len(validated_yields)}/{len(yields)} yields")
            return validated_yields
        
        return yields
    
    def compare_sources(
        self,
        cusip: str,
    ) -> Dict[str, Any]:
        """
        Compare data from different sources for a bond.
        
        Args:
            cusip: CUSIP identifier
            
        Returns:
            Dictionary with comparison results
        """
        comparison: Dict[str, Any] = {
            "cusip": cusip,
            "sources": {},
            "conflicts": [],
            "consensus": {},
        }
        
        # Collect data from all sources
        if self.treasury_client:
            try:
                security = self.treasury_client.get_security_by_cusip(cusip)
                if security:
                    comparison["sources"]["treasury_direct"] = security.model_dump()
            except Exception as e:
                logger.warning(f"TreasuryDirect error: {e}")
        
        if self.figi_client:
            try:
                metadata_list = self.figi_client.get_by_cusip(cusip)
                if metadata_list:
                    comparison["sources"]["openfigi"] = metadata_list[0].model_dump()
            except Exception as e:
                logger.warning(f"OpenFIGI error: {e}")
        
        # Find conflicts and consensus
        if len(comparison["sources"]) > 1:
            # Compare maturity dates
            maturity_dates = {}
            for source, data in comparison["sources"].items():
                if "maturity_date" in data and data["maturity_date"]:
                    maturity_dates[source] = data["maturity_date"]
            
            if len(set(maturity_dates.values())) > 1:
                comparison["conflicts"].append({
                    "field": "maturity_date",
                    "values": maturity_dates,
                })
            elif maturity_dates:
                comparison["consensus"]["maturity_date"] = list(maturity_dates.values())[0]
            
            # Compare coupon rates
            coupon_rates = {}
            for source, data in comparison["sources"].items():
                rate_field = data.get("interest_rate") or data.get("coupon_rate")
                if rate_field:
                    coupon_rates[source] = rate_field
            
            if coupon_rates:
                values = list(coupon_rates.values())
                # Check if all values are within 0.01% (tolerance for rounding)
                if max(values) - min(values) <= 0.01:
                    comparison["consensus"]["coupon_rate"] = sum(values) / len(values)
                else:
                    comparison["conflicts"].append({
                        "field": "coupon_rate",
                        "values": coupon_rates,
                    })
        
        return comparison
    
    def _calculate_quality_score(self, bond_data_dict: Dict[str, Any]) -> float:
        """
        Calculate quality score based on available data.
        
        Args:
            bond_data_dict: Dictionary with bond data
            
        Returns:
            Quality score between 0.0 and 1.0
        """
        score = 0.0
        
        # Base score for number of sources
        num_sources = len(bond_data_dict.get("sources", []))
        score += min(num_sources * 0.25, 0.5)
        
        # Score for key identifiers
        if bond_data_dict.get("cusip"):
            score += 0.1
        if bond_data_dict.get("isin"):
            score += 0.05
        if bond_data_dict.get("figi"):
            score += 0.05
        
        # Score for important fields
        important_fields = ["issue_date", "maturity_date", "coupon_rate"]
        present_fields = sum(1 for f in important_fields if bond_data_dict.get(f))
        score += (present_fields / len(important_fields)) * 0.3
        
        return min(score, 1.0)
    
    def batch_fetch(
        self,
        cusips: List[str],
        max_workers: int = 5,
    ) -> List[BondData]:
        """
        Fetch data for multiple bonds efficiently.
        
        Args:
            cusips: List of CUSIP identifiers
            max_workers: Maximum concurrent fetches (not implemented yet)
            
        Returns:
            List of BondData objects
        """
        results = []
        
        for cusip in cusips:
            try:
                bond_data = self.get_treasury_bond(cusip)
                if bond_data:
                    results.append(bond_data)
            except Exception as e:
                logger.error(f"Failed to fetch data for {cusip}: {e}")
                continue
        
        logger.info(f"Fetched data for {len(results)}/{len(cusips)} bonds")
        return results
