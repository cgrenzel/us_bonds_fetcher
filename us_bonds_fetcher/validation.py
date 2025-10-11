"""
Data quality validation module for bond data.
"""

import logging
from datetime import date, datetime, timedelta
from typing import List, Optional, Dict, Any
from decimal import Decimal

from us_bonds_fetcher.models import (
    BondData,
    TreasuryYield,
    TreasurySecurity,
    ValidationResult,
    DataQuality,
)


logger = logging.getLogger(__name__)


class DataValidator:
    """Validator for bond data quality checks."""
    
    def __init__(self) -> None:
        """Initialize data validator."""
        self.checks_registry: Dict[str, Any] = {
            "completeness": self._check_completeness,
            "consistency": self._check_consistency,
            "outliers": self._check_outliers,
            "recency": self._check_recency,
            "cross_validation": self._check_cross_validation,
        }
    
    def validate_treasury_yield(
        self,
        yield_data: TreasuryYield,
        historical_data: Optional[List[TreasuryYield]] = None,
    ) -> ValidationResult:
        """
        Validate Treasury yield data.
        
        Args:
            yield_data: Yield data to validate
            historical_data: Historical yields for comparison
            
        Returns:
            ValidationResult with quality assessment
        """
        issues = []
        warnings = []
        checks = []
        
        # Check 1: Value range
        checks.append("value_range")
        if yield_data.yield_value < 0:
            issues.append(f"Negative yield value: {yield_data.yield_value}")
        elif yield_data.yield_value > 20:
            warnings.append(f"Unusually high yield: {yield_data.yield_value}%")
        
        # Check 2: Date validity
        checks.append("date_validity")
        today = date.today()
        if yield_data.date > today:
            issues.append(f"Future date: {yield_data.date}")
        elif yield_data.date < today - timedelta(days=365 * 10):
            warnings.append(f"Very old data: {yield_data.date}")
        
        # Check 3: Outlier detection with historical data
        if historical_data:
            checks.append("outlier_detection")
            recent_data = [
                y for y in historical_data
                if abs((y.date - yield_data.date).days) <= 30
            ]
            
            if recent_data:
                values = [float(y.yield_value) for y in recent_data]
                mean = sum(values) / len(values)
                std_dev = (sum((x - mean) ** 2 for x in values) / len(values)) ** 0.5
                
                current_value = float(yield_data.yield_value)
                if abs(current_value - mean) > 3 * std_dev:
                    warnings.append(
                        f"Potential outlier: {current_value}% vs mean {mean:.2f}% ± {std_dev:.2f}%"
                    )
        
        # Calculate quality score
        quality_score = 1.0
        quality_score -= len(issues) * 0.3  # Critical issues
        quality_score -= len(warnings) * 0.1  # Warnings
        quality_score = max(0.0, min(1.0, quality_score))
        
        return ValidationResult(
            is_valid=len(issues) == 0,
            quality_score=quality_score,
            issues=issues,
            warnings=warnings,
            checks_performed=checks,
        )
    
    def validate_treasury_security(
        self,
        security: TreasurySecurity,
    ) -> ValidationResult:
        """
        Validate Treasury security data.
        
        Args:
            security: Security to validate
            
        Returns:
            ValidationResult with quality assessment
        """
        issues = []
        warnings = []
        checks = []
        
        # Check 1: CUSIP format
        checks.append("cusip_format")
        if len(security.cusip) != 9:
            issues.append(f"Invalid CUSIP length: {len(security.cusip)}")
        elif not security.cusip.isalnum():
            issues.append(f"Invalid CUSIP format: {security.cusip}")
        
        # Check 2: Date logic
        checks.append("date_logic")
        if security.maturity_date <= security.issue_date:
            issues.append(
                f"Maturity date ({security.maturity_date}) must be after issue date ({security.issue_date})"
            )
        
        today = date.today()
        if security.issue_date > today:
            issues.append(f"Future issue date: {security.issue_date}")
        
        # Check 3: Interest rate validity
        if security.interest_rate is not None:
            checks.append("interest_rate_validity")
            if security.interest_rate < 0:
                issues.append(f"Negative interest rate: {security.interest_rate}")
            elif security.interest_rate > 20:
                warnings.append(f"Unusually high interest rate: {security.interest_rate}%")
        
        # Check 4: Price validity
        if security.price is not None:
            checks.append("price_validity")
            if security.price <= 0:
                issues.append(f"Invalid price: {security.price}")
            elif security.price < 50 or security.price > 150:
                warnings.append(f"Price far from par: {security.price}")
        
        # Calculate quality score
        quality_score = 1.0
        quality_score -= len(issues) * 0.3
        quality_score -= len(warnings) * 0.1
        quality_score = max(0.0, min(1.0, quality_score))
        
        return ValidationResult(
            is_valid=len(issues) == 0,
            quality_score=quality_score,
            issues=issues,
            warnings=warnings,
            checks_performed=checks,
        )
    
    def validate_bond_data(
        self,
        bond_data: BondData,
    ) -> ValidationResult:
        """
        Validate aggregated bond data.
        
        Args:
            bond_data: Aggregated bond data to validate
            
        Returns:
            ValidationResult with quality assessment
        """
        issues = []
        warnings = []
        checks = []
        
        # Check 1: Identifier presence
        checks.append("identifier_completeness")
        identifiers = [bond_data.cusip, bond_data.isin, bond_data.figi]
        if not any(identifiers):
            issues.append("No valid identifiers (CUSIP, ISIN, or FIGI)")
        
        # Check 2: Data source diversity
        checks.append("source_diversity")
        if len(bond_data.sources) == 0:
            issues.append("No data sources")
        elif len(bond_data.sources) == 1:
            warnings.append("Single data source - consider cross-validation")
        
        # Check 3: Date consistency
        if bond_data.issue_date and bond_data.maturity_date:
            checks.append("date_consistency")
            if bond_data.maturity_date <= bond_data.issue_date:
                issues.append("Maturity date must be after issue date")
        
        # Check 4: Rate/yield consistency
        if bond_data.coupon_rate is not None and bond_data.yield_to_maturity is not None:
            checks.append("rate_yield_consistency")
            rate_diff = abs(float(bond_data.coupon_rate - bond_data.yield_to_maturity))
            if rate_diff > 10:
                warnings.append(
                    f"Large difference between coupon ({bond_data.coupon_rate}%) "
                    f"and yield ({bond_data.yield_to_maturity}%)"
                )
        
        # Check 5: Data recency
        checks.append("data_recency")
        age_days = (datetime.now() - bond_data.last_updated).days
        if age_days > 7:
            warnings.append(f"Data is {age_days} days old")
        
        # Calculate quality score
        quality_score = bond_data.quality_score
        quality_score -= len(issues) * 0.2
        quality_score -= len(warnings) * 0.05
        quality_score = max(0.0, min(1.0, quality_score))
        
        return ValidationResult(
            is_valid=len(issues) == 0,
            quality_score=quality_score,
            issues=issues,
            warnings=warnings,
            checks_performed=checks,
        )
    
    def _check_completeness(self, data: Any) -> float:
        """Check data completeness (percentage of non-null fields)."""
        if not hasattr(data, "model_dump"):
            return 0.0
        
        fields = data.model_dump()
        total_fields = len(fields)
        non_null_fields = sum(1 for v in fields.values() if v is not None)
        
        return non_null_fields / total_fields if total_fields > 0 else 0.0
    
    def _check_consistency(self, data: Any) -> bool:
        """Check internal data consistency."""
        # Implement specific consistency checks based on data type
        return True
    
    def _check_outliers(self, value: float, historical: List[float]) -> bool:
        """Check if value is an outlier compared to historical data."""
        if not historical:
            return False
        
        mean = sum(historical) / len(historical)
        std_dev = (sum((x - mean) ** 2 for x in historical) / len(historical)) ** 0.5
        
        return abs(value - mean) > 3 * std_dev
    
    def _check_recency(self, timestamp: datetime, max_age_days: int = 7) -> bool:
        """Check if data is recent enough."""
        age = datetime.now() - timestamp
        return age.days <= max_age_days
    
    def _check_cross_validation(
        self,
        value: Any,
        other_values: List[Any],
        tolerance: float = 0.1,
    ) -> bool:
        """Check if value agrees with other sources within tolerance."""
        if not other_values:
            return True
        
        # For numeric values
        if isinstance(value, (int, float, Decimal)):
            value_float = float(value)
            others_float = [float(v) for v in other_values if v is not None]
            
            if not others_float:
                return True
            
            mean_other = sum(others_float) / len(others_float)
            relative_diff = abs(value_float - mean_other) / max(abs(mean_other), 0.01)
            
            return relative_diff <= tolerance
        
        # For non-numeric, check equality
        return value in other_values
