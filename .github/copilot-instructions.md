# GitHub Copilot Instructions for us_bonds_fetcher

This library fetches US Treasury bond data from multiple APIs (FRED, OpenFIGI, TreasuryDirect) with data validation and aggregation.

## Project Philosophy

**Data Quality First**: This project prioritizes **data quality and completeness** over performance. Never create artificial/fake data to pass tests - all data must come from real-world sources. When data is unavailable, return `None` or log warnings gracefully so calling code can handle missing data appropriately.

**Multi-Source Aggregation**: Fetch from different APIs and complement each other to achieve the most complete and precise data. The aggregator merges data from multiple sources with quality validation.

**Future-Proof Design**: Handle market changes gracefully (new bonds added, old ones removed). Use flexible data models and validation that adapt to real-world changes.

**Clean Over Compatible**: Don't worry about backwards compatibility - keep code clean, optimized, and idiomatic. This is a private library for personal use.

**Testing Strategy**: 
- **Unit Tests**: Use mocks (`@patch`) for fast, deterministic tests with 85%+ coverage target
- **Integration Tests**: Use real API calls to validate actual behavior (slower, may fail if APIs are down)
- When implementation changes, update tests to match new behavior (as long as code works correctly)

## Architecture

**3-Tier Design:**
1. **API Clients** (`us_bonds_fetcher/clients/*.py`) - Low-level API wrappers inheriting from `BaseAPIClient`
2. **Aggregator** (`us_bonds_fetcher/aggregator.py`) - Multi-source data merging with quality validation
3. **High-Level Client** (`us_bonds_fetcher/client.py`) - User-facing `BondsFetcher` class

**Data Flow:** `BondsFetcher` → `BondsDataAggregator` → Individual API clients → External APIs

## Critical API Constraints

### OpenFIGI
- **Rate Limit:** 25 req/min (use conservative 20/min)
- **Batch Size:** 10 jobs/request (no key) or 100 jobs/request (with key)
- **Validation Required:** Always validate batch size before `bulk_map()` to avoid 413 errors
- **Multiple Matches:** Log warnings when FIGI returns >1 result for CUSIP

### FRED
- **Missing Values:** API returns `"."`, `null`, or `""` for missing data - handle all three
- **Rate Limits:** Undocumented (returns 429 when exceeded)
- **Error Parsing:** Check `response.json().get("error_message")` for detailed errors

### TreasuryDirect
- **Status:** API currently returning 404 errors (may be deprecated)
- **Formats:** Supports both XML and JSON responses

## Code Patterns

### 1. BaseAPIClient Inheritance
All new API clients must:
- Inherit from `BaseAPIClient`
- Implement `_get_base_url()` abstract method
- Set appropriate `rate_limit_calls` and `rate_limit_period`
- Use `self._get()` or `self._post()` (includes retry/rate-limit logic)
- Raise `APIError` subclasses for errors

### 2. Pydantic Models
- All data structures use Pydantic 2.0+ with `ConfigDict(from_attributes=True)`
- Use `Optional[...]` for nullable fields
- Use `Decimal` for precise financial data (yields, prices)
- Implement custom validators with `@field_validator` decorator

### 3. Error Handling
```python
from us_bonds_fetcher.base_client import APIError, RateLimitError, AuthenticationError
# Hierarchy: Exception → APIError → [RateLimitError, AuthenticationError, DataValidationError]
```

### 4. Testing Requirements
- **Target Coverage:** 85% overall
- **Unit Tests:** Mock external APIs with `@patch` for speed and reliability
- **Integration Tests:** Use real API calls in `tests/integration/` (may be slow/flaky)
- **Test Structure:** Arrange-Act-Assert with pytest fixtures
- **Real-World Data:** Integration tests must use actual market data, never fake/artificial data
- **Run Tests:** `pytest tests/ --ignore=tests/integration/ -n auto` (unit only)
- **Coverage Check:** `pytest --cov=us_bonds_fetcher --cov-report=term-missing`
- **Test Maintenance:** When code changes, update tests to match new behavior (don't force old behavior)

## Key Files Reference

| File | Coverage | Priority |
|------|----------|----------|
| `clients/treasury_direct.py` | 97% | ✅ Complete |
| `clients/openfigi.py` | 22% | 🔴 Needs tests |
| `clients/fred.py` | 59% | ⚠️ Needs tests |
| `aggregator.py` | 59% | ⚠️ Needs tests |
| `validation.py` | 67% | ⚠️ Needs tests |
| `client.py` (main) | 69% | ⚠️ Needs tests |

## Common Tasks

### Add New API Client
1. Create `us_bonds_fetcher/clients/new_source.py` inheriting `BaseAPIClient`
2. Implement `_get_base_url()`, data fetching methods, response parsing
3. Create `tests/test_new_source_client.py` with mocked HTTP responses
4. Add to `BondsDataAggregator.__init__()` and `BondsFetcher._initialize_clients()`
5. Update `DataSource` enum in `models.py`

### Add New Data Model
1. Define Pydantic model in `models.py` with type hints
2. Add validators for data quality (CUSIP format, yield ranges, etc.)
3. Create test fixtures in `tests/conftest.py`
4. Write validation tests in `tests/test_models.py`

### Improve Test Coverage
1. Run `pytest --cov=us_bonds_fetcher --cov-report=term-missing` to find gaps
2. Focus on error paths, edge cases, and validation logic
3. Mock external API calls using `@patch('requests.Session.get')`
4. Ensure tests are deterministic (avoid real API calls in unit tests)

## Development Workflow

1. **Before Coding:** Check `AI_DEVELOPMENT_GUIDE.md` for detailed patterns
2. **API Changes:** Update `TESTING_AND_API_DOCS.md` with new limitations
3. **Testing:** Run `pytest -n auto` with multiple CPUs for speed (PowerShell/Windows 10)
4. **Code Style:** Follow PEP8, use type hints, maintain SOLID principles
5. **Documentation:** Update docstrings, examples, and README.md (keep AI-friendly)
6. **Missing Data:** Never fake data - return `None`, log warnings, or raise exceptions gracefully
7. **Quality Over Speed:** Prioritize data accuracy and completeness over performance

## Known Issues & Constraints

- **TreasuryDirect API:** Currently returning 404 errors (may be deprecated) - integration tests skipped
- **OpenFIGI Multiple Matches:** Can return >1 FIGI per CUSIP - always handle as list, log warnings
- **FRED Missing Values:** Inconsistent formats (`.`, `null`, `""`) - check all three cases
- **Private Library:** GitHub repo, used in pip install fashion for personal Python projects only
- **Environment:** Windows 10 with PowerShell - use PowerShell commands in workflows

## See Also

- `AI_DEVELOPMENT_GUIDE.md` - Comprehensive development patterns and examples
- `TESTING_AND_API_DOCS.md` - Detailed API limitations and best practices
- `README.md` - User-facing documentation and quick start
