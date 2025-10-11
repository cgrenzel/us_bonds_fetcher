# AI Development Guide for us_bonds_fetcher

> **Purpose**: This document provides AI assistants with structured information for developing with the us_bonds_fetcher library, including code patterns, common tasks, testing strategies, and troubleshooting workflows.

---

## Table of Contents

1. [Quick Reference](#quick-reference)
2. [Code Patterns & Templates](#code-patterns--templates)
3. [Common Development Tasks](#common-development-tasks)
4. [Testing Guidelines](#testing-guidelines)
5. [API Client Implementations](#api-client-implementations)
6. [Error Handling Patterns](#error-handling-patterns)
7. [Data Models Reference](#data-models-reference)
8. [Development Workflow](#development-workflow)

---

## Quick Reference

### Project Structure
```
us_bonds_fetcher/
├── us_bonds_fetcher/          # Main package
│   ├── client.py              # Main API (BondsFetcher)
│   ├── models.py              # Pydantic models
│   ├── base_client.py         # Base HTTP client with retries
│   ├── validation.py          # Data quality validation
│   ├── aggregator.py          # Multi-source data aggregation
│   └── clients/               # API-specific clients
│       ├── fred.py            # FRED (yields) - 59% coverage
│       ├── openfigi.py        # OpenFIGI (metadata) - 22% coverage
│       └── treasury_direct.py # TreasuryDirect (securities) - 97% coverage
├── tests/                     # Test suite (83 passing unit tests)
│   ├── test_*.py             # Unit tests
│   └── integration/          # Integration tests
├── TESTING_AND_API_DOCS.md   # API limitations & best practices
└── README.md                  # User-facing documentation
```

### Key Files for AI Development

| File | Purpose | When to Modify |
|------|---------|---------------|
| `us_bonds_fetcher/client.py` | Main user API | Adding new high-level methods |
| `us_bonds_fetcher/models.py` | Data models | Adding/modifying data structures |
| `us_bonds_fetcher/clients/*.py` | API clients | Implementing new data sources |
| `us_bonds_fetcher/validation.py` | Data quality | Adding validation rules |
| `tests/test_*.py` | Unit tests | Testing new features |
| `TESTING_AND_API_DOCS.md` | API docs | Documenting API limitations |

### Important Constraints

```python
# API Rate Limits (see TESTING_AND_API_DOCS.md)
OPENFIGI_RATE_LIMIT = 20  # requests per minute (conservative)
OPENFIGI_BATCH_SIZE_NO_KEY = 10  # jobs per request
OPENFIGI_BATCH_SIZE_WITH_KEY = 100  # jobs per request
FRED_RATE_LIMIT = "undocumented"  # returns 429 when exceeded

# Data Validation
CUSIP_LENGTH = 9  # characters
YIELD_MIN = -5.0  # percent
YIELD_MAX = 30.0  # percent

# Supported Maturities
TREASURY_MATURITIES = ["1M", "3M", "6M", "1Y", "2Y", "3Y", "5Y", "7Y", "10Y", "20Y", "30Y"]
```

---

## Code Patterns & Templates

### 1. Adding a New API Client

```python
# File: us_bonds_fetcher/clients/new_source.py

from typing import List, Optional, Dict, Any
import logging
from us_bonds_fetcher.base_client import BaseAPIClient, APIError
from us_bonds_fetcher.models import BondData, DataSource

logger = logging.getLogger(__name__)

class NewSourceClient(BaseAPIClient):
    """Client for NewSource API."""
    
    def __init__(self, api_key: Optional[str] = None, **kwargs: Any) -> None:
        """
        Initialize NewSource API client.
        
        Args:
            api_key: API key (required/optional)
            **kwargs: Additional arguments for BaseAPIClient
        """
        if api_key is None:
            raise ValueError("NewSource API key is required")
        
        # Set rate limits based on API documentation
        super().__init__(
            api_key=api_key,
            rate_limit_calls=20,  # requests per period
            rate_limit_period=60,  # period in seconds
            **kwargs
        )
        logger.info("Initialized NewSource API client")
    
    def _get_base_url(self) -> str:
        """Get NewSource API base URL."""
        return "https://api.newsource.com/v1"
    
    def _get_default_headers(self) -> Dict[str, str]:
        """Get default headers including API key."""
        headers = super()._get_default_headers()
        headers["Authorization"] = f"Bearer {self.api_key}"
        headers["Content-Type"] = "application/json"
        return headers
    
    def get_bond_data(self, cusip: str) -> Optional[BondData]:
        """
        Fetch bond data by CUSIP.
        
        Args:
            cusip: 9-character CUSIP identifier
            
        Returns:
            BondData object or None if not found
            
        Raises:
            ValueError: If CUSIP format is invalid
            APIError: On API errors
        """
        # Validate input
        if len(cusip) != 9:
            raise ValueError(f"Invalid CUSIP length: {len(cusip)} (expected 9)")
        
        cusip = cusip.upper()
        
        try:
            # Make API request
            response = self._get(f"bonds/{cusip}")
            data = response.json()
            
            # Check for API errors
            if "error" in data:
                logger.warning(f"NewSource error for {cusip}: {data['error']}")
                return None
            
            # Parse response
            return self._parse_bond_data(data)
            
        except Exception as e:
            logger.error(f"Failed to fetch bond {cusip}: {e}")
            raise APIError(f"Failed to fetch bond data: {e}") from e
    
    def _parse_bond_data(self, data: Dict[str, Any]) -> BondData:
        """Parse API response to BondData model."""
        return BondData(
            cusip=data["cusip"],
            source=DataSource.NEWSOURCE,
            # ... map other fields
        )
```

### 2. Adding Tests for New Client

```python
# File: tests/test_new_source_client.py

import pytest
from unittest.mock import Mock, patch
from us_bonds_fetcher.clients.new_source import NewSourceClient
from us_bonds_fetcher.base_client import APIError

class TestNewSourceClient:
    """Tests for NewSource API client."""
    
    @pytest.fixture
    def client(self):
        """Create client instance for testing."""
        return NewSourceClient(api_key="test_key")
    
    @pytest.fixture
    def mock_response(self):
        """Mock successful API response."""
        response = Mock()
        response.status_code = 200
        response.json.return_value = {
            "cusip": "912828YK0",
            "name": "Test Bond",
            # ... other fields
        }
        return response
    
    def test_initialization_requires_api_key(self):
        """Test that API key is required."""
        with pytest.raises(ValueError, match="API key is required"):
            NewSourceClient(api_key=None)
    
    def test_initialization_with_api_key(self):
        """Test successful initialization."""
        client = NewSourceClient(api_key="test_key")
        assert client.api_key == "test_key"
        assert client._base_url == "https://api.newsource.com/v1"
    
    @patch('requests.Session.get')
    def test_get_bond_data_success(self, mock_get, client, mock_response):
        """Test successful bond data fetch."""
        mock_get.return_value = mock_response
        
        bond = client.get_bond_data("912828YK0")
        
        assert bond is not None
        assert bond.cusip == "912828YK0"
        mock_get.assert_called_once()
    
    def test_get_bond_data_invalid_cusip(self, client):
        """Test validation of CUSIP length."""
        with pytest.raises(ValueError, match="Invalid CUSIP length"):
            client.get_bond_data("INVALID")
    
    @patch('requests.Session.get')
    def test_get_bond_data_api_error(self, mock_get, client):
        """Test handling of API errors."""
        mock_response = Mock()
        mock_response.status_code = 404
        mock_response.json.return_value = {"error": "Not found"}
        mock_get.return_value = mock_response
        
        bond = client.get_bond_data("912828YK0")
        assert bond is None
```

### 3. Adding a New Method to BondsFetcher

```python
# File: us_bonds_fetcher/client.py

class BondsFetcher:
    # ... existing methods ...
    
    def get_bond_by_new_identifier(
        self,
        identifier_type: str,
        identifier_value: str
    ) -> Optional[BondData]:
        """
        Fetch bond data using a new type of identifier.
        
        Args:
            identifier_type: Type of identifier (e.g., "sedol")
            identifier_value: The identifier value
            
        Returns:
            BondData object or None if not found
            
        Raises:
            ValueError: If identifier_type is not supported
            
        Example:
            >>> fetcher = BondsFetcher()
            >>> bond = fetcher.get_bond_by_new_identifier("sedol", "B1YW440")
            >>> print(bond.cusip)
        """
        # Validate identifier type
        supported_types = ["sedol", "wkn", "valor"]
        if identifier_type not in supported_types:
            raise ValueError(
                f"Unsupported identifier type '{identifier_type}'. "
                f"Supported: {', '.join(supported_types)}"
            )
        
        # Use appropriate client
        if not self._openfigi_client:
            logger.warning("OpenFIGI client not configured")
            return None
        
        try:
            # Map to OpenFIGI identifier type
            id_type_map = {
                "sedol": "ID_SEDOL",
                "wkn": "ID_WERTPAPIER",
                "valor": "ID_SWITZERLAND"
            }
            
            results = self._openfigi_client.map_identifiers(
                id_type=id_type_map[identifier_type],
                id_value=identifier_value
            )
            
            if not results:
                return None
            
            # Get CUSIP from first result
            cusip = results[0].cusip
            if cusip:
                return self.get_bond(cusip)
            
            return None
            
        except Exception as e:
            logger.error(f"Failed to fetch bond by {identifier_type}: {e}")
            return None
```

### 4. Data Model Pattern

```python
# File: us_bonds_fetcher/models.py

from pydantic import BaseModel, Field, validator
from typing import Optional, List
from decimal import Decimal
from datetime import date

class NewDataModel(BaseModel):
    """
    Description of the model.
    
    Attributes:
        required_field: Description of required field
        optional_field: Description of optional field
    """
    
    # Required fields
    required_field: str = Field(..., description="Required string field")
    
    # Optional fields with defaults
    optional_field: Optional[str] = Field(None, description="Optional field")
    
    # Validated fields
    percentage: Decimal = Field(..., ge=0, le=100, description="Percentage 0-100")
    
    # Custom validation
    @validator('required_field')
    def validate_required_field(cls, v):
        """Validate required field format."""
        if not v or len(v) < 3:
            raise ValueError("required_field must be at least 3 characters")
        return v.upper()
    
    class Config:
        """Pydantic model configuration."""
        # Allow arbitrary types (for compatibility)
        arbitrary_types_allowed = True
        # Enable JSON schema generation
        json_schema_extra = {
            "example": {
                "required_field": "ABC",
                "optional_field": "Optional value",
                "percentage": 50.0
            }
        }
```

---

## Common Development Tasks

### Task 1: Add Support for a New Treasury Maturity

**File**: `us_bonds_fetcher/clients/fred.py`

```python
# 1. Add to TREASURY_SERIES dictionary
TREASURY_SERIES = {
    # ... existing entries ...
    "4Y": "DGS4",  # Add new 4-Year Treasury series
}

# 2. Update documentation in get_treasury_yield()
"""
Supported Maturities: 1M, 3M, 6M, 1Y, 2Y, 3Y, 4Y, 5Y, 7Y, 10Y, 20Y, 30Y
"""

# 3. Add test in tests/test_fred_client.py
def test_get_treasury_yield_4y(fred_client, mock_requests):
    """Test 4-year Treasury yield."""
    mock_requests.get.return_value.json.return_value = {
        "observations": [{"date": "2025-10-11", "value": "4.5"}]
    }
    yields = fred_client.get_treasury_yield("4Y")
    assert len(yields) > 0
```

### Task 2: Improve Error Handling for a Specific API Error

**File**: `us_bonds_fetcher/clients/openfigi.py`

```python
def map_identifiers(self, id_type: str, id_value: str) -> List[BondMetadata]:
    """Map bond identifier to FIGI and get metadata."""
    try:
        response = self._post("mapping", data=request_body)
        results = response.json()
        
        # ... existing code ...
        
    except requests.exceptions.HTTPError as e:
        # Add specific handling for 413 Payload Too Large
        if e.response.status_code == 413:
            raise APIError(
                "Request payload too large. "
                "Maximum: 10 jobs without API key, 100 with API key. "
                "Consider batching your requests."
            ) from e
        # Add specific handling for 429 Rate Limit
        elif e.response.status_code == 429:
            retry_after = e.response.headers.get('Retry-After', '60')
            raise APIError(
                f"Rate limit exceeded. Retry after {retry_after} seconds. "
                f"Consider using an API key for higher limits."
            ) from e
        else:
            raise APIError(f"HTTP error: {e}") from e
```

### Task 3: Add Data Validation Rule

**File**: `us_bonds_fetcher/validation.py`

```python
def validate_bond_price(self, price: Optional[float]) -> ValidationResult:
    """
    Validate bond price is reasonable.
    
    Args:
        price: Bond price to validate
        
    Returns:
        ValidationResult with issues and warnings
    """
    issues = []
    warnings = []
    
    if price is None:
        return ValidationResult(is_valid=True, issues=[], warnings=[])
    
    # Price should be positive
    if price <= 0:
        issues.append(f"Bond price must be positive: {price}")
    
    # Typical bond prices are 0-200% of par
    if price < 0.01 or price > 200:
        warnings.append(
            f"Unusual bond price: {price}. "
            f"Expected range: 0.01-200"
        )
    
    return ValidationResult(
        is_valid=len(issues) == 0,
        issues=issues,
        warnings=warnings
    )
```

### Task 4: Add a New Integration Test

**File**: `tests/integration/test_newsource_integration.py`

```python
import pytest
import os
from us_bonds_fetcher.clients.new_source import NewSourceClient

@pytest.mark.integration
class TestNewSourceIntegration:
    """Integration tests for NewSource API."""
    
    @pytest.fixture
    def client(self):
        """Create client with real API key from environment."""
        api_key = os.getenv("NEWSOURCE_API_KEY")
        if not api_key:
            pytest.skip("NEWSOURCE_API_KEY not set")
        return NewSourceClient(api_key=api_key)
    
    def test_get_known_bond(self, client):
        """Test fetching a known bond."""
        # Use a stable, known-good CUSIP
        bond = client.get_bond_data("912828YK0")
        
        assert bond is not None
        assert bond.cusip == "912828YK0"
        assert bond.source == "newsource"
    
    def test_handles_invalid_cusip(self, client):
        """Test handling of invalid CUSIP."""
        bond = client.get_bond_data("INVALID00")
        assert bond is None
```

---

## Testing Guidelines

### Test Coverage Goals

- **Target**: 85%+ overall coverage
- **Critical paths**: 100% coverage
- **New features**: Minimum 80% coverage

### Current Coverage Status

| Module | Coverage | Priority |
|--------|----------|----------|
| `treasury_direct.py` | 97% | ✅ Excellent |
| `models.py` | 99% | ✅ Excellent |
| `validation.py` | 67% | 🔴 High priority |
| `aggregator.py` | 59% | 🔴 High priority |
| `fred.py` | 59% | ⚠️ Medium priority |
| `client.py` | 69% | ⚠️ Medium priority |
| `openfigi.py` | 22% | 🔴 **Urgent** |

### Test Patterns

#### Unit Test Pattern
```python
class TestFeature:
    @pytest.fixture
    def setup_data(self):
        """Provide test data."""
        return {"key": "value"}
    
    @patch('module.dependency')
    def test_success_case(self, mock_dep, setup_data):
        """Test successful operation."""
        mock_dep.return_value = expected_value
        result = function_under_test(setup_data)
        assert result == expected_result
    
    def test_error_case(self):
        """Test error handling."""
        with pytest.raises(ExpectedError, match="error message"):
            function_under_test(invalid_input)
```

#### Integration Test Pattern
```python
@pytest.mark.integration
@pytest.mark.slow
class TestAPIIntegration:
    @pytest.fixture(autouse=True)
    def rate_limit_protection(self):
        """Add delay between tests."""
        yield
        time.sleep(3)  # Respect rate limits
    
    def test_real_api_call(self):
        """Test with real API."""
        if not os.getenv("API_KEY"):
            pytest.skip("API_KEY not set")
        # ... test implementation
```

### Running Tests

```bash
# Fast unit tests only
pytest tests/ --ignore=tests/integration/ -v

# With coverage
pytest tests/ --ignore=tests/integration/ --cov=us_bonds_fetcher --cov-report=html

# Parallel execution
pytest tests/ -n auto -v

# Specific test
pytest tests/test_client.py::TestBondsFetcher::test_get_bond -v

# Integration tests (slow, uses real APIs)
pytest tests/integration/ -v --maxfail=1
```

---

## API Client Implementations

### BaseAPIClient Features

All API clients inherit from `BaseAPIClient` which provides:

1. **Automatic Retries**: Exponential backoff for transient failures
2. **Rate Limiting**: Token bucket algorithm
3. **Session Management**: Persistent HTTP connections
4. **Logging**: Structured logging for debugging
5. **Error Handling**: Consistent exception patterns

```python
from us_bonds_fetcher.base_client import BaseAPIClient

class MyClient(BaseAPIClient):
    def __init__(self, api_key: str, **kwargs):
        super().__init__(
            api_key=api_key,
            rate_limit_calls=20,     # Max requests
            rate_limit_period=60,    # Per period (seconds)
            max_retries=3,           # Retry attempts
            timeout=30,              # Request timeout (seconds)
            **kwargs
        )
```

### HTTP Methods Available

```python
# GET request
response = self._get("endpoint", params={"key": "value"})

# POST request
response = self._post("endpoint", data={"key": "value"})

# PUT request  
response = self._put("endpoint", data={"key": "value"})

# DELETE request
response = self._delete("endpoint")

# All methods return requests.Response object
data = response.json()
```

### Error Handling in Clients

```python
try:
    response = self._get("endpoint")
    data = response.json()
    
    # Check for API-specific errors in response
    if "error" in data:
        logger.warning(f"API error: {data['error']}")
        return None
    
    return self._parse_data(data)
    
except requests.exceptions.HTTPError as e:
    # HTTP errors (4xx, 5xx)
    if e.response.status_code == 404:
        logger.warning("Resource not found")
        return None
    elif e.response.status_code == 429:
        raise APIError("Rate limit exceeded") from e
    else:
        raise APIError(f"HTTP error: {e}") from e
        
except requests.exceptions.Timeout:
    # Timeout errors
    raise APIError("Request timeout")
    
except Exception as e:
    # Unexpected errors
    logger.error(f"Unexpected error: {e}")
    raise APIError(f"Failed to fetch data: {e}") from e
```

---

## Error Handling Patterns

### Exception Hierarchy

```
Exception
└── APIError (base_client.py)
    └── Various API-specific errors
```

### Error Handling Strategy

```python
from us_bonds_fetcher import BondsFetcher
from us_bonds_fetcher.base_client import APIError

fetcher = BondsFetcher()

# Pattern 1: Try-except with specific handling
try:
    bond = fetcher.get_bond("912828YK0")
except ValueError as e:
    # Input validation errors
    print(f"Invalid input: {e}")
except APIError as e:
    # API/network errors
    print(f"API error: {e}")
except Exception as e:
    # Unexpected errors
    print(f"Unexpected error: {e}")

# Pattern 2: Check before using
if fetcher._fred_client:
    yields = fetcher.get_treasury_yield("10Y")
else:
    print("FRED client not available")

# Pattern 3: Defensive return value checking
bond = fetcher.get_bond("CUSIP123")
if bond is None:
    print("Bond not found")
else:
    print(f"Found: {bond.cusip}")
```

---

## Data Models Reference

### All Models (Pydantic BaseModel)

```python
from us_bonds_fetcher.models import (
    TreasuryYield,        # Yield/rate data
    TreasurySecurity,     # Individual security
    BondMetadata,         # Identifier mappings
    BondData,             # Aggregated bond data
    ValidationResult,     # Validation outcomes
    BondType,             # Enum: security types
    DataSource,           # Enum: data sources
    DataQuality,          # Enum: quality levels
)
```

### Model Usage Examples

```python
# Create a TreasuryYield
from decimal import Decimal
from datetime import date

yield_data = TreasuryYield(
    maturity="10Y",
    yield_value=Decimal("4.25"),
    date=date(2025, 10, 11),
    source=DataSource.FRED,
    quality=DataQuality.HIGH
)

# Access model data
print(yield_data.yield_value)  # Decimal('4.25')
print(yield_data.model_dump())  # Dict representation

# Validate on creation
try:
    invalid = TreasuryYield(
        maturity="10Y",
        yield_value=Decimal("-10"),  # Invalid: too low
        date=date(2025, 10, 11)
    )
except ValueError as e:
    print(f"Validation error: {e}")
```

---

## Development Workflow

### 1. Setting Up Development Environment

```bash
# Clone repository
git clone https://github.com/cgrenzel/us_bonds_fetcher.git
cd us_bonds_fetcher

# Create virtual environment
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate

# Install in editable mode with dev dependencies
pip install -e .
pip install -r requirements-dev.txt

# Set up environment variables
cp .env.example .env
# Edit .env to add API keys

# Verify setup
python -c "from us_bonds_fetcher import BondsFetcher; print('OK')"
```

### 2. Making Changes

```bash
# Create feature branch
git checkout -b feature/new-feature

# Make changes to code
# ... edit files ...

# Run tests frequently
pytest tests/ --ignore=tests/integration/ -v

# Check coverage
pytest tests/ --ignore=tests/integration/ --cov=us_bonds_fetcher --cov-report=term

# Format code (if using black)
black us_bonds_fetcher/ tests/

# Lint code (if using flake8)
flake8 us_bonds_fetcher/ tests/
```

### 3. Testing Changes

```bash
# Run specific test file
pytest tests/test_client.py -v

# Run specific test
pytest tests/test_client.py::TestBondsFetcher::test_get_bond -v

# Run with debugging output
pytest tests/test_client.py -v -s

# Run integration tests (careful with rate limits)
pytest tests/integration/test_fred_integration.py -v
```

### 4. Committing Changes

```bash
# Stage changes
git add <files>

# Commit with descriptive message
git commit -m "Add support for new identifier type

- Implement SEDOL identifier lookup
- Add tests for SEDOL validation
- Update documentation"

# Push to remote
git push origin feature/new-feature
```

### 5. Pre-Commit Checklist

- [ ] All unit tests passing
- [ ] Coverage maintained or improved
- [ ] No linting errors
- [ ] Documentation updated (README, docstrings)
- [ ] Examples updated if needed
- [ ] TESTING_AND_API_DOCS.md updated if API changes
- [ ] Commit message is descriptive

---

## Troubleshooting for AI Development

### Issue: "Module not found"

**Diagnosis**:
```bash
python -c "import sys; print('\n'.join(sys.path))"
```

**Solutions**:
1. Install package: `pip install -e .`
2. Check virtual environment is activated
3. Verify PYTHONPATH includes project root

### Issue: "Tests failing after changes"

**Diagnosis**:
```bash
# Run with verbose output
pytest tests/test_file.py -v -s

# Run specific failing test
pytest tests/test_file.py::test_name -v -s
```

**Solutions**:
1. Check if mocks need updating
2. Verify test data matches new schema
3. Check for import errors
4. Review recent changes to shared fixtures

### Issue: "Coverage dropped"

**Diagnosis**:
```bash
# Generate HTML coverage report
pytest tests/ --cov=us_bonds_fetcher --cov-report=html
# Open htmlcov/index.html in browser
```

**Solutions**:
1. Identify uncovered lines in HTML report
2. Add tests for new code paths
3. Add tests for error cases
4. Test edge cases and boundary conditions

### Issue: "Integration tests failing"

**Common Causes**:
1. API keys not set in environment
2. Rate limits exceeded
3. API temporarily unavailable
4. Network connectivity issues

**Solutions**:
```bash
# Check environment variables
python -c "import os; print(os.getenv('FRED_API_KEY'))"

# Run with delays
pytest tests/integration/ -v --tb=short

# Skip integration tests
pytest tests/ --ignore=tests/integration/ -v
```

---

## Quick Command Reference

```bash
# Development
pip install -e .                          # Install editable
pip install -r requirements-dev.txt      # Install dev tools

# Testing
pytest tests/ -v                         # All tests
pytest tests/ --ignore=tests/integration/ -v  # Unit tests only
pytest tests/ -n auto                    # Parallel
pytest tests/ --cov=us_bonds_fetcher --cov-report=html  # Coverage

# Specific tests
pytest tests/test_client.py -v           # One file
pytest tests/test_client.py::TestBondsFetcher::test_get_bond -v  # One test

# Code quality
black us_bonds_fetcher/ tests/           # Format
flake8 us_bonds_fetcher/ tests/          # Lint
mypy us_bonds_fetcher/                   # Type check

# Git
git status                               # Check changes
git add <files>                          # Stage
git commit -m "message"                  # Commit
git push origin <branch>                 # Push
```

---

## Additional Resources

- **README.md**: User-facing documentation and examples
- **TESTING_AND_API_DOCS.md**: API limitations and testing best practices
- **examples/**: Working code examples
- **tests/conftest.py**: Shared test fixtures
- **pyproject.toml**: Project configuration and dependencies

---

**Last Updated**: October 11, 2025  
**For AI Assistants**: This guide is optimized for automated code generation and understanding. Always verify changes with tests and consult TESTING_AND_API_DOCS.md for API-specific constraints.
