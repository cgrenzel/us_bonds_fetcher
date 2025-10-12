# AI Development Instructions for us_bonds_fetcher

## Project Overview

**us_bonds_fetcher** is a Python library for fetching US Treasury bonds and yield data from multiple free APIs with automatic data aggregation and quality validation. Focuses on providing accurate, validated bond and yield data for DCF models and cycle analysis.

## Core Principles

1. **Multi-Source Aggregation**: Combine data from FRED, TreasuryDirect, and OpenFIGI
2. **Data Quality Validation**: Validate yields are within reasonable ranges
3. **Rate Limit Awareness**: Respect API rate limits (especially OpenFIGI)
4. **Transparent Sourcing**: Track which API provided each data point
5. **Graceful Degradation**: Try multiple sources, fail gracefully
6. **PEP 8 Compliance**: Clean, consistent code

## Key Features

- Treasury yields for all maturities (1M, 3M, 6M, 1Y, 2Y, 3Y, 5Y, 7Y, 10Y, 20Y, 30Y)
- Yield curve data
- Bond metadata (CUSIP, ISIN, maturity dates)
- Historical yield data
- Multi-source data aggregation

## Architecture

### Data Sources

1. **FRED** (Federal Reserve Economic Data)
   - Treasury yields (primary source)
   - Historical data
   - Series: DGS10, DGS2, DGS30, etc.
   - Coverage: 59%

2. **TreasuryDirect**
   - Securities auctions and details
   - CUSIP and maturity information
   - Coverage: 97%

3. **OpenFIGI**
   - Bond metadata and identifiers
   - ISIN, FIGI codes
   - Coverage: 22%
   - Rate limit: 20 requests/minute (conservative)

### Main Components

1. **BondsFetcher** - Main entry point
2. **BondsDataAggregator** - Combines data from multiple sources
3. **FREDClient** - FRED API client
4. **TreasuryDirectClient** - TreasuryDirect API client
5. **OpenFIGIClient** - OpenFIGI API client
6. **BaseAPIClient** - Base with retry logic

## Development Guidelines

### Unit Standards

- **Yields**: Decimal percentage (4.50 = 4.50%, not 0.045)
- **Spreads**: Basis points as integer (100 = 1%)
- **Prices**: Decimal (100.50 = $100.50 per $100 face value)
- **Amounts**: Integer (millions of USD)

### Adding New Treasury Maturity

1. **Update constants**
   ```python
   # In models.py or constants file
   SUPPORTED_MATURITIES = [
       "1M", "3M", "6M", "1Y", "2Y", "3Y", "5Y", "7Y", "10Y", "20Y", "30Y",
       "15Y"  # New maturity
   ]
   ```

2. **Add FRED series mapping**
   ```python
   # In clients/fred.py
   FRED_SERIES_MAP = {
       "15Y": "DGS15",  # FRED series ID for 15-year
       # ...
   }
   ```

3. **Add tests**
   ```python
   def test_15y_yield():
       fetcher = BondsFetcher()
       yield_data = fetcher.get_treasury_yield("15Y")
       assert yield_data is not None
   ```

### Adding New Data Source

Follow the pattern from existing clients:

```python
# File: clients/new_source.py
from typing import List, Optional
from us_bonds_fetcher.base_client import BaseAPIClient
from us_bonds_fetcher.models import BondData

class NewSourceClient(BaseAPIClient):
    """Client for NewSource API."""
    
    def __init__(self, api_key: Optional[str] = None) -> None:
        super().__init__(
            base_url="https://api.newsource.com/",
            timeout=30,
            max_retries=3
        )
        self.api_key = api_key
    
    def fetch_bond_data(self, cusip: str) -> Optional[BondData]:
        """Fetch bond data by CUSIP."""
        try:
            response = self._make_request(
                endpoint=f"bonds/{cusip}",
                headers={"X-API-Key": self.api_key}
            )
            return self._parse_response(response.json())
        except APIError as e:
            logger.error(f"Failed to fetch from NewSource: {e}")
            return None
```

### Rate Limit Handling

Critical for OpenFIGI:

```python
class OpenFIGIClient(BaseAPIClient):
    def __init__(self, api_key: Optional[str] = None):
        super().__init__(
            base_url="https://api.openfigi.com/v3/",
            rate_limit_delay=3.0,  # Conservative: 20 req/min
        )
        
        # Batch requests when possible
        self.batch_size = 100 if api_key else 10
```

### Data Validation

```python
def validate_yield(yield_value: Decimal) -> bool:
    """Validate yield is within reasonable range."""
    YIELD_MIN = Decimal("-5.0")  # Negative yields possible
    YIELD_MAX = Decimal("30.0")  # Historically high
    
    return YIELD_MIN <= yield_value <= YIELD_MAX

def validate_cusip(cusip: str) -> bool:
    """Validate CUSIP format."""
    return len(cusip) == 9 and cusip.isalnum()
```

### Error Handling Pattern

```python
def fetch_with_fallback(self, identifier: str) -> Optional[BondData]:
    """Try multiple sources with fallback."""
    
    # Try primary source
    try:
        data = self.primary_source.fetch(identifier)
        if data:
            return data
    except APIError as e:
        logger.warning(f"Primary source failed: {e}")
    
    # Try secondary source
    try:
        data = self.secondary_source.fetch(identifier)
        if data:
            logger.info("Used fallback source")
            return data
    except APIError as e:
        logger.warning(f"Secondary source failed: {e}")
    
    # All sources failed
    logger.error(f"All sources failed for {identifier}")
    return None
```

## Testing Patterns

### Unit Tests with Mocks

```python
from unittest.mock import Mock, patch

def test_fred_client_with_mock():
    """Test FRED client with mocked API."""
    with patch("requests.Session.request") as mock_request:
        # Mock successful response
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "observations": [
                {"date": "2025-10-12", "value": "4.50"}
            ]
        }
        mock_request.return_value = mock_response
        
        # Test
        client = FREDClient(api_key="test")
        result = client.get_series("DGS10")
        
        assert result is not None
        assert len(result) > 0
```

### Integration Tests

Mark integration tests to run separately:

```python
import pytest

@pytest.mark.integration
def test_real_fred_api():
    """Test with real FRED API (requires API key)."""
    client = FREDClient(api_key=os.getenv("FRED_API_KEY"))
    yields = client.get_treasury_yield("10Y")
    
    assert yields is not None
    assert len(yields) > 0
    assert validate_yield(yields[0].yield_value)
```

Run integration tests:
```bash
# Skip integration tests
pytest -m "not integration"

# Run only integration tests
pytest -m integration
```

### Test API Rate Limits

```python
def test_rate_limit_handling():
    """Test that rate limits are respected."""
    client = OpenFIGIClient()
    
    start_time = time.time()
    
    # Make multiple requests
    for i in range(5):
        client.fetch_metadata("CUSIP" + str(i))
    
    elapsed = time.time() - start_time
    
    # Should take at least delay * (requests - 1)
    min_time = client.rate_limit_delay * 4
    assert elapsed >= min_time
```

## Common Tasks

### Update API Endpoint

```python
# If API changes URL structure
class FREDClient(BaseAPIClient):
    def __init__(self, api_key: str):
        super().__init__(
            base_url="https://api.stlouisfed.org/fred/",  # Updated URL
            # ...
        )
```

### Add New Bond Field

```python
# In models.py
class BondMetadata(BaseModel):
    # Existing fields...
    
    # New field
    credit_rating: Optional[str] = Field(
        None,
        description="Credit rating (e.g., 'AAA', 'AA+'')"
    )
    
    @field_validator("credit_rating")
    @classmethod
    def validate_rating(cls, v: Optional[str]) -> Optional[str]:
        """Validate credit rating format."""
        if v is None:
            return v
        
        valid_ratings = ["AAA", "AA+", "AA", "AA-", "A+", "A", "A-"]
        if v not in valid_ratings:
            raise ValueError(f"Invalid credit rating: {v}")
        
        return v
```

### Handle API Changes

```python
def _parse_response_v2(self, data: dict) -> BondData:
    """Parse new API response format."""
    
    # Handle version migration
    if "v2" in data:
        # New format
        return self._parse_v2_format(data["v2"])
    else:
        # Old format (deprecated)
        logger.warning("Using deprecated API format")
        return self._parse_v1_format(data)
```

## Best Practices

### 1. Use Data Aggregation

```python
# CORRECT - Use aggregator for best data
from us_bonds_fetcher import BondsFetcher

fetcher = BondsFetcher()
bond = fetcher.get_bond("912828YK0", include_metadata=True)

# Bond.source tells you which API provided data
print(f"Data from: {bond.source}")

# INCORRECT - Calling clients directly
from us_bonds_fetcher.clients.fred import FREDClient
fred = FREDClient(api_key="...")
# Misses data from other sources
```

### 2. Handle Missing API Keys

```python
# CORRECT - Graceful degradation
fetcher = BondsFetcher()  # Works with or without API keys

if fetcher.has_fred_access:
    # FRED is available
    pass
else:
    # Fallback to other sources
    pass

# INCORRECT - Assuming API key exists
fred_client = FREDClient(api_key=None)  # Crashes
```

### 3. Validate Data

```python
# CORRECT - Always validate
yields = fetcher.get_treasury_yield("10Y")

for yield_point in yields:
    if not validate_yield(yield_point.yield_value):
        logger.warning(f"Invalid yield: {yield_point.yield_value}")
        continue  # Skip invalid data
    
    # Use valid data
    process(yield_point)

# INCORRECT - Trust all data
for yield_point in yields:
    process(yield_point)  # May process invalid data
```

### 4. Respect Rate Limits

```python
# CORRECT - Batch requests when possible
client = OpenFIGIClient(api_key="...")
cusips = ["123456789", "234567890", "345678901"]

# Batch request (uses 1 API call)
results = client.batch_lookup(cusips)

# INCORRECT - Individual requests
for cusip in cusips:
    client.lookup(cusip)  # 3 API calls, slower, hits rate limit
```

## Troubleshooting

### FRED API Returns 429 (Rate Limit)

```python
# Add exponential backoff
class FREDClient(BaseAPIClient):
    def fetch_with_retry(self, series_id: str) -> List:
        """Fetch with exponential backoff."""
        for attempt in range(5):
            try:
                return self.fetch_series(series_id)
            except RateLimitError:
                wait_time = 2 ** attempt  # 1, 2, 4, 8, 16 seconds
                logger.info(f"Rate limited, waiting {wait_time}s")
                time.sleep(wait_time)
        
        raise RateLimitError("Exceeded max retries")
```

### TreasuryDirect Returns Empty Data

```python
# Check date range
def fetch_recent_auctions(self):
    """Fetch recent auctions (last 30 days)."""
    end_date = date.today()
    start_date = end_date - timedelta(days=30)
    
    auctions = self.fetch_auctions(start_date, end_date)
    
    if not auctions:
        logger.warning("No auctions in last 30 days, trying 90 days")
        start_date = end_date - timedelta(days=90)
        auctions = self.fetch_auctions(start_date, end_date)
    
    return auctions
```

### OpenFIGI Returns Partial Results

```python
# Handle batch with missing results
def batch_lookup(self, identifiers: List[str]) -> Dict[str, BondMetadata]:
    """Batch lookup with partial results."""
    results = {}
    
    response = self._make_batch_request(identifiers)
    
    for i, identifier in enumerate(identifiers):
        if i < len(response) and response[i]:
            results[identifier] = self._parse(response[i])
        else:
            logger.warning(f"No result for {identifier}")
            # Don't add to results (missing data)
    
    return results
```

## API Documentation

Refer to detailed API docs:

- **TESTING_AND_API_DOCS.md** - API limitations, rate limits, best practices
- **AI_DEVELOPMENT_GUIDE.md** - Code patterns, common tasks
- **README.md** - User-facing examples

## Release Checklist

- [ ] All tests pass (unit + integration)
- [ ] Rate limits respected
- [ ] API documentation updated
- [ ] Coverage >80%
- [ ] Examples work
- [ ] Handles missing API keys gracefully
- [ ] Version bumped
- [ ] CHANGELOG updated

## Resources

- **FRED API Docs**: https://fred.stlouisfed.org/docs/api/
- **TreasuryDirect**: https://www.treasurydirect.gov/
- **OpenFIGI API**: https://www.openfigi.com/api
- **Requests Library**: https://requests.readthedocs.io/
