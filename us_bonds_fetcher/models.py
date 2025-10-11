"""
Data models for US bonds data using Pydantic for validation.
"""

from datetime import date as date_type, datetime
from decimal import Decimal
from enum import Enum
from typing import Optional, Dict, Any, List

from pydantic import BaseModel, Field, field_validator, ConfigDict


class BondType(str, Enum):
    """Types of bonds."""
    
    TREASURY_BILL = "treasury_bill"
    TREASURY_NOTE = "treasury_note"
    TREASURY_BOND = "treasury_bond"
    TIPS = "tips"  # Treasury Inflation-Protected Securities
    FRN = "frn"  # Floating Rate Notes
    CORPORATE = "corporate"
    MUNICIPAL = "municipal"
    AGENCY = "agency"


class DataSource(str, Enum):
    """Data source providers."""
    
    FRED = "fred"
    TREASURY_DIRECT = "treasury_direct"
    OPENFIGI = "openfigi"
    FINRA = "finra"
    ALPHA_VANTAGE = "alpha_vantage"


class DataQuality(str, Enum):
    """Data quality levels."""
    
    HIGH = "high"  # Official source, verified
    MEDIUM = "medium"  # Secondary source, cross-validated
    LOW = "low"  # Unverified or single source
    UNKNOWN = "unknown"


class TreasuryYield(BaseModel):
    """Treasury yield/rate data from FRED or similar sources."""
    
    model_config = ConfigDict(str_strip_whitespace=True, validate_assignment=True)
    
    date: date_type = Field(..., description="Date of the yield observation")
    maturity: str = Field(..., description="Maturity period (e.g., '1M', '3M', '1Y', '10Y', '30Y')")
    yield_value: Decimal = Field(..., description="Yield value as percentage", ge=0)
    source: DataSource = Field(default=DataSource.FRED, description="Data source")
    quality: DataQuality = Field(default=DataQuality.HIGH, description="Data quality assessment")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Additional metadata")
    
    @field_validator("yield_value", mode="before")
    @classmethod
    def validate_yield(cls, v: Any) -> Decimal:
        """Validate yield value is reasonable."""
        if isinstance(v, str):
            v = Decimal(v)
        elif isinstance(v, (int, float)):
            v = Decimal(str(v))
        
        if v < 0 or v > 100:
            raise ValueError(f"Yield value {v} is out of reasonable range (0-100%)")
        
        return v


class TreasurySecurity(BaseModel):
    """Individual Treasury security details."""
    
    model_config = ConfigDict(str_strip_whitespace=True, validate_assignment=True)
    
    cusip: str = Field(..., description="CUSIP identifier", min_length=9, max_length=9)
    issue_date: date_type = Field(..., description="Issue date")
    maturity_date: date_type = Field(..., description="Maturity date")
    security_type: BondType = Field(..., description="Type of security")
    interest_rate: Optional[Decimal] = Field(None, description="Coupon rate as percentage", ge=0)
    price: Optional[Decimal] = Field(None, description="Price (percentage of par)", ge=0)
    yield_value: Optional[Decimal] = Field(None, description="Yield to maturity", ge=0)
    face_value: Optional[Decimal] = Field(None, description="Face value in USD", gt=0)
    source: DataSource = Field(default=DataSource.TREASURY_DIRECT)
    quality: DataQuality = Field(default=DataQuality.HIGH)
    metadata: Dict[str, Any] = Field(default_factory=dict)
    
    @field_validator("cusip")
    @classmethod
    def validate_cusip(cls, v: str) -> str:
        """Validate CUSIP format."""
        if not v.isalnum():
            raise ValueError("CUSIP must be alphanumeric")
        return v.upper()
    
    @field_validator("maturity_date")
    @classmethod
    def validate_maturity(cls, v: date_type, info: Any) -> date_type:
        """Validate maturity date is after issue date."""
        if "issue_date" in info.data and v <= info.data["issue_date"]:
            raise ValueError("Maturity date must be after issue date")
        return v


class BondMetadata(BaseModel):
    """Bond metadata from identifier services like OpenFIGI."""
    
    model_config = ConfigDict(str_strip_whitespace=True, validate_assignment=True)
    
    figi: Optional[str] = Field(None, description="Financial Instrument Global Identifier")
    cusip: Optional[str] = Field(None, description="CUSIP identifier")
    isin: Optional[str] = Field(None, description="ISIN identifier")
    ticker: Optional[str] = Field(None, description="Ticker symbol")
    name: Optional[str] = Field(None, description="Security name")
    issuer: Optional[str] = Field(None, description="Issuer name")
    security_type: Optional[BondType] = Field(None, description="Security type")
    maturity_date: Optional[date_type] = Field(None, description="Maturity date")
    coupon_rate: Optional[Decimal] = Field(None, description="Coupon rate", ge=0)
    source: DataSource = Field(default=DataSource.OPENFIGI)
    metadata: Dict[str, Any] = Field(default_factory=dict)


class BondData(BaseModel):
    """Aggregated bond data from multiple sources."""
    
    model_config = ConfigDict(str_strip_whitespace=True, validate_assignment=True)
    
    identifier: str = Field(..., description="Primary identifier (CUSIP, ISIN, or FIGI)")
    bond_type: BondType = Field(..., description="Type of bond")
    
    # Identifier mappings
    cusip: Optional[str] = None
    isin: Optional[str] = None
    figi: Optional[str] = None
    
    # Basic information
    name: Optional[str] = None
    issuer: Optional[str] = None
    
    # Dates
    issue_date: Optional[date_type] = None
    maturity_date: Optional[date_type] = None
    
    # Rates and prices
    coupon_rate: Optional[Decimal] = Field(None, ge=0)
    yield_to_maturity: Optional[Decimal] = Field(None, ge=0)
    price: Optional[Decimal] = Field(None, ge=0)
    
    # Data quality tracking
    sources: List[DataSource] = Field(default_factory=list, description="Data sources used")
    quality_score: float = Field(default=0.0, ge=0.0, le=1.0, description="Overall quality score")
    last_updated: datetime = Field(default_factory=datetime.now)
    
    # Raw data from each source
    source_data: Dict[str, Dict[str, Any]] = Field(
        default_factory=dict,
        description="Raw data from each source for transparency"
    )
    
    metadata: Dict[str, Any] = Field(default_factory=dict)


class ValidationResult(BaseModel):
    """Result of data validation."""
    
    model_config = ConfigDict(str_strip_whitespace=True)
    
    is_valid: bool = Field(..., description="Whether validation passed")
    quality_score: float = Field(..., ge=0.0, le=1.0, description="Quality score 0-1")
    issues: List[str] = Field(default_factory=list, description="List of validation issues")
    warnings: List[str] = Field(default_factory=list, description="Non-critical warnings")
    checks_performed: List[str] = Field(default_factory=list, description="Validation checks performed")
    metadata: Dict[str, Any] = Field(default_factory=dict)
