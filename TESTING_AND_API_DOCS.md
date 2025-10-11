# Test Coverage & API Documentation

**Last Updated:** October 11, 2025

This document contains information about API limitations, test coverage improvements, and best practices for the us_bonds_fetcher library.

---

## Table of Contents

1. [Test Coverage Summary](#test-coverage-summary)
2. [API Limitations & Best Practices](#api-limitations--best-practices)
3. [Recent Improvements](#recent-improvements)
4. [Future Work](#future-work)

---

## Test Coverage Summary

### Current Status

**Overall Coverage:** 66% (unit tests only)
- **Total Statements:** 858
- **Missing:** 289
- **Tests Passing:** 83/83 unit tests ✅

### Module Breakdown

| Module | Coverage | Status |
|--------|----------|--------|
| `__init__.py` | 100% | ✅ Excellent |
| `models.py` | 99% | ✅ Excellent |
| `clients/treasury_direct.py` | **97%** | ✅ Excellent (improved from 18%) |
| `validation.py` | 67% | ⚠️ Needs improvement |
| `client.py` (main) | 69% | ⚠️ Needs improvement |
| `aggregator.py` | 59% | ⚠️ Needs improvement |
| `clients/fred.py` | 59% | ⚠️ Needs improvement |
| `base_client.py` | 56% | ⚠️ Needs improvement |
| `clients/openfigi.py` | 22% | 🔴 Needs significant work |

### Running Tests

```bash
# Run all unit tests
python -m pytest tests/ --ignore=tests/integration/ -v

# Run with coverage report
python -m pytest tests/ --ignore=tests/integration/ --cov=us_bonds_fetcher --cov-report=term-missing

# Run with multiple CPUs
python -m pytest tests/ -n auto -v
```

---

## API Limitations & Best Practices

### OpenFIGI API

#### Rate Limits
- **Requests:** 25 per minute (with or without API key)
- **Batch Size:** 
  - Without API key: 10 jobs per request
  - With API key: 100 jobs per request

#### HTTP Status Codes
| Code | Meaning | Action |
|------|---------|--------|
| 200 | Success | Continue |
| 400 | Bad Request | Check payload format |
| 401 | Unauthorized | Verify API key |
| 413 | Payload Too Large | Reduce batch size |
| 429 | Too Many Requests | Wait and retry |
| 500 | Server Error | Retry with backoff |

#### Best Practices
1. Use API key for higher batch limits
2. Implement conservative rate limiting (20 req/min recommended)
3. Validate batch size before sending requests
4. Handle multiple FIGI matches appropriately
5. Log warnings for "No identifier found" errors

#### Example Usage
```python
from us_bonds_fetcher.clients.openfigi import OpenFIGIClient

client = OpenFIGIClient(api_key="your_key")

# Single mapping
metadata = client.get_by_cusip("912810RG3")

# Bulk mapping (respects API limits)
jobs = [
    {"idType": "ID_CUSIP", "idValue": "912810RG3"},
    {"idType": "ID_CUSIP", "idValue": "912810RH1"},
]
results = client.bulk_map(jobs)  # Validates batch size automatically
```

### FRED API

#### Rate Limits
- **Not publicly documented** - enforced via HTTP 429
- Recommended: Implement exponential backoff on 429 errors

#### Error Handling
```json
{
  "error_code": 400,
  "error_message": "Bad Request. Variable api_key is not registered."
}
```

#### Missing Data
FRED uses `"."` (period) to indicate missing values:
```json
{
  "observations": [
    {"date": "2025-01-01", "value": "4.5"},
    {"date": "2025-01-02", "value": "."},  // Missing - filtered out
    {"date": "2025-01-03", "value": "4.6"}
  ]
}
```

#### Best Practices
1. **Always provide API key** (required for all requests)
2. Handle missing values (`.`, `null`, empty string)
3. Implement retry logic for 429 errors
4. Parse error responses before raising exceptions
5. Use date filters to limit response size

#### Example Usage
```python
from us_bonds_fetcher.clients.fred import FREDClient

client = FREDClient(api_key="your_fred_api_key")

# Get treasury yields
yields = client.get_treasury_yield("10Y", start_date=date(2024, 1, 1))

# Get yield curve
curve = client.get_yield_curve()
```

### TreasuryDirect API

#### Status
⚠️ **API may be unreliable** - experiencing 404 errors as of October 2025

#### Characteristics
- No API key required
- Returns XML or JSON
- No documented rate limits
- Limited official documentation

#### Best Practices
1. Implement robust error handling
2. Have fallback data sources
3. Parse both XML and JSON responses
4. Validate CUSIP format before lookup
5. Handle missing or malformed fields gracefully

---

## Recent Improvements

### October 2025 Updates

#### 1. TreasuryDirect Client Testing
- **Coverage improved: 18% → 97%**
- Added 40 comprehensive unit tests
- Covers XML/JSON parsing, CUSIP lookup, error handling

#### 2. API Client Enhancements

**OpenFIGI:**
- Added batch size validation (10 without key, 100 with key)
- Improved rate limiting (conservative 20/min)
- Enhanced error messages with actionable guidance
- Added logging for multiple FIGI matches

**FRED:**
- Robust missing value handling (`.`, `null`, empty)
- Error response parsing before exceptions
- Better logging for skipped data points

#### 3. Documentation
- Comprehensive API limitations documented
- Best practices for each API
- Error handling patterns
- Testing strategies

---

## Future Work

### High Priority

1. **Validation Module** (67% → 85% target)
   - Outlier detection tests
   - Batch validation scenarios
   - Quality score edge cases

2. **Aggregator Module** (59% → 80% target)
   - Data merging from multiple sources
   - Source comparison logic
   - Conflict resolution
   - Partial data handling

3. **OpenFIGI Client** (22% → 85% target)
   - Unit tests for bulk mapping
   - Error scenario tests (413, 429)
   - Rate limit header parsing
   - Response edge cases

### Medium Priority

4. **Main Client** (69% → 85% target)
   - Initialization edge cases
   - Batch operation errors
   - Resource cleanup

5. **FRED Client** (59% → 85% target)
   - Additional method coverage
   - Error response scenarios

6. **Base Client** (56% → 85% target)
   - Retry exhaustion tests
   - HTTP error code handling
   - Network timeout scenarios

### Overall Goal
**Target: 85%+ overall test coverage**

---

## Testing Best Practices

### Unit Tests
- Mock all external API calls
- Test all error codes (400, 401, 404, 413, 429, 500, 503)
- Validate input parameters
- Test edge cases (null, empty, malformed data)
- Use descriptive test names

### Integration Tests
- Use `pytest.mark.integration` for real API tests
- Add delays between tests (3-5 seconds) to avoid rate limits
- Skip tests when APIs are unavailable
- Use real credentials from environment variables
- Limit to smoke tests only

### Example Test Pattern
```python
import pytest
from unittest.mock import Mock, patch

class TestOpenFIGIClient:
    @pytest.fixture
    def mock_response(self):
        """Mock successful API response."""
        response = Mock()
        response.status_code = 200
        response.json.return_value = [
            {"data": [{"figi": "BBG000BLNNH6", "name": "Test Bond"}]}
        ]
        return response
    
    def test_batch_size_validation_without_key(self):
        """Test batch size limit without API key."""
        client = OpenFIGIClient()  # No API key
        jobs = [{"idType": "ID_CUSIP", "idValue": f"CUSIP{i:04d}"} 
                for i in range(11)]
        
        with pytest.raises(ValueError, match="Too many jobs.*Max is 10"):
            client.bulk_map(jobs)
    
    @patch('requests.Session.post')
    def test_handles_missing_values(self, mock_post, mock_response):
        """Test handling of missing data."""
        mock_post.return_value = mock_response
        # ... test implementation
```

---

## Additional Resources

### API Documentation
- **OpenFIGI:** https://www.openfigi.com/api/documentation
- **FRED:** https://fred.stlouisfed.org/docs/api/fred/
- **TreasuryDirect:** https://www.treasurydirect.gov/

### Getting API Keys
- **OpenFIGI:** https://www.openfigi.com/user/profile/api-key (optional)
- **FRED:** https://fred.stlouisfed.org/docs/api/api_key.html (required)

### Related Files
- `pyproject.toml` - Test configuration
- `requirements-dev.txt` - Testing dependencies
- `tests/conftest.py` - Shared test fixtures
- `.env.example` - API key configuration template

---

## Support

For issues or questions:
1. Check this documentation first
2. Review test examples in `tests/` directory
3. Consult API documentation links above
4. Check error messages for actionable guidance

---

**Note:** This document is maintained as part of the project's development process. Update it when making significant changes to APIs, tests, or best practices.
