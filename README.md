# US Bonds Fetcher

A Python library for fetching US Treasury bonds and yield data from multiple free APIs with automatic data aggregation and quality validation.

## Overview

US Bonds Fetcher provides a **simple, unified interface** to fetch Treasury bond data from multiple authoritative sources. The library automatically:

- ✅ Loads API keys from `.env` file
- ✅ Aggregates data from multiple sources  
- ✅ Validates data quality
- ✅ Handles rate limiting and retries
- ✅ Provides clean, type-safe models

## Features

- **Simple API**: One client class (`BondsFetcher`) for all operations
- **Auto-Configuration**: Automatically detects API keys from environment
- **Multiple Data Sources**: FRED for yields, OpenFIGI for metadata, TreasuryDirect for securities
- **Data Quality**: Built-in validation, quality scoring, and outlier detection
- **Type-Safe**: Full Pydantic models with validation
- **Production-Ready**: Retry logic, rate limiting, comprehensive error handling
- **Well-Tested**: 74 tests, 69% coverage

## Supported Data Sources

| Source | Coverage | API Key | Rate Limit |
|--------|----------|---------|------------|
| **FRED** | US Treasury yields, rates | Required (Free) | Unlimited |
| **OpenFIGI** | Bond metadata, identifiers | Optional (Free) | 5/min (no key), 25/min (with key) |
| **TreasuryDirect** | Individual securities | Not Required | N/A |

## Installation

### From GitHub (Recommended)

```bash
# Install from main branch
pip install git+https://github.com/cgrenzel/us_bonds_fetcher.git

# Install specific version/tag
pip install git+https://github.com/cgrenzel/us_bonds_fetcher.git@v1.0.0

# Install with SSH
pip install git+ssh://git@github.com/cgrenzel/us_bonds_fetcher.git
```

### Add to requirements.txt

```txt
# US Bonds Fetcher
git+https://github.com/cgrenzel/us_bonds_fetcher.git@main
```

### Local Development

```bash
# Clone repository
git clone https://github.com/cgrenzel/us_bonds_fetcher.git
cd us_bonds_fetcher

# Install in editable mode
pip install -e .

# Install development dependencies
pip install -r requirements-dev.txt
```

## Quick Start

### 1. Get API Keys

**FRED API Key (Required):**
1. Visit: https://fred.stlouisfed.org/docs/api/api_key.html
2. Sign up for free account
3. Request API key (instant approval)

**OpenFIGI API Key (Optional - increases rate limits):**
1. Visit: https://www.openfigi.com/api
2. Fill registration form
3. Verify email
4. Receive API key

### 2. Configure Environment

Create a `.env` file in your project root:

```bash
# Copy example file
cp .env.example .env
```

Add your API keys to `.env`:

```bash
# Required
FRED_API_KEY=your_fred_api_key_here

# Optional (increases rate limits from 5/min to 25/min)
OPENFIGI_API_KEY=your_openfigi_api_key_here
```

**Note:** The `.env` file is automatically loaded when you import the library.

### 3. Basic Usage

```python
from us_bonds_fetcher import BondsFetcher

# Create fetcher (auto-loads API keys from .env)
fetcher = BondsFetcher()

# Get 10-year Treasury yields
yields = fetcher.get_treasury_yield("10Y")
print(f"Current 10Y yield: {yields[0].yield_value}%")

# Get yield curve
curve = fetcher.get_yield_curve()
for yld in curve:
    print(f"{yld.maturity}: {yld.yield_value}%")

# Get bond by CUSIP with metadata
bond = fetcher.get_bond("912828YK0", include_metadata=True)
print(f"Bond: {bond.cusip}")
print(f"Quality Score: {bond.quality_score}")
if bond.metadata:
    print(f"Name: {bond.metadata.name}")
    print(f"FIGI: {bond.metadata.figi}")

# Use context manager (automatically closes connections)
with BondsFetcher() as fetcher:
    yields = fetcher.get_treasury_yield("10Y")
```

## Advanced Usage

### Historical Yield Data

```python
from datetime import date, timedelta
from us_bonds_fetcher import BondsFetcher

fetcher = BondsFetcher()

# Get 10-year yields for the past month
end_date = date.today()
start_date = end_date - timedelta(days=30)

yields = fetcher.get_treasury_yield("10Y", start_date=start_date, end_date=end_date)

for yld in yields:
    print(f"{yld.date}: {yld.yield_value}%")
```

### Custom Yield Curve

```python
from datetime import date
from us_bonds_fetcher import BondsFetcher

fetcher = BondsFetcher()

# Get specific maturities
maturities = ["1M", "3M", "6M", "1Y", "2Y", "5Y", "10Y", "30Y"]
curve = fetcher.get_yield_curve(maturities=maturities, as_of_date=date.today())

for yld in curve:
    print(f"{yld.maturity:4s}: {yld.yield_value:6.2f}%")
```

### Batch Bond Fetching

```python
from us_bonds_fetcher import BondsFetcher

fetcher = BondsFetcher()

# Fetch multiple bonds at once
cusips = ["912828YK0", "912828Z29", "912828ZG8"]
bonds = fetcher.get_bonds(cusips, include_metadata=True)

for bond in bonds:
    print(f"{bond.cusip}: Quality {bond.quality_score:.2f}")
    if bond.metadata:
        print(f"  Name: {bond.metadata.name}")
```

### Search Bond by Identifier

```python
from us_bonds_fetcher import BondsFetcher

fetcher = BondsFetcher()

# Search by CUSIP
bond = fetcher.search_bond_by_identifier("cusip", "912828YK0")

# Search by ISIN
bond = fetcher.search_bond_by_identifier("isin", "US912828YK09")

# Search by FIGI
bond = fetcher.search_bond_by_identifier("figi", "BBG00YLD8SG3")

if bond:
    print(f"Found: {bond.cusip}")
```

### Compare Data Sources

```python
from us_bonds_fetcher import BondsFetcher

fetcher = BondsFetcher()

# Compare data quality from different sources
comparison = fetcher.compare_data_sources("912828YK0")

print(f"Available sources: {list(comparison.keys())}")
for source, data in comparison.items():
    print(f"\n{source}:")
    print(f"  Quality: {data.quality_score:.2f}")
    print(f"  Fields: {len(data.__dict__)} fields populated")
```

### Manual Client Initialization

```python
from us_bonds_fetcher import BondsFetcher

# Initialize with specific API keys (bypasses .env)
fetcher = BondsFetcher(
    fred_api_key="your_fred_key",
    openfigi_api_key="your_openfigi_key",
    auto_configure=False  # Don't load from environment
)

# Or override environment values
fetcher = BondsFetcher(
    fred_api_key="different_fred_key",  # Overrides FRED_API_KEY from .env
    auto_configure=True  # Still loads other keys from .env
)
```

## API Reference

### BondsFetcher

Main client for fetching US bond data. Automatically aggregates data from multiple sources.

#### Initialization

```python
BondsFetcher(
    fred_api_key: Optional[str] = None,
    openfigi_api_key: Optional[str] = None,
    auto_configure: bool = True
)
```

**Parameters:**
- `fred_api_key`: FRED API key (defaults to `FRED_API_KEY` environment variable)
- `openfigi_api_key`: OpenFIGI API key (defaults to `OPENFIGI_API_KEY` environment variable)
- `auto_configure`: Whether to auto-detect API keys from environment (default: `True`)

#### Methods

##### get_treasury_yield()

```python
get_treasury_yield(
    maturity: str,
    start_date: Optional[date] = None,
    end_date: Optional[date] = None
) -> List[TreasuryYield]
```

Fetch Treasury yield data for a specific maturity.

**Parameters:**
- `maturity`: Maturity period (e.g., "10Y", "2Y", "30Y")
- `start_date`: Start date for historical data (optional)
- `end_date`: End date for historical data (optional)

**Returns:** List of `TreasuryYield` objects

**Supported Maturities:** `1M`, `3M`, `6M`, `1Y`, `2Y`, `3Y`, `5Y`, `7Y`, `10Y`, `20Y`, `30Y`

**Example:**
```python
yields = fetcher.get_treasury_yield("10Y")
```

##### get_yield_curve()

```python
get_yield_curve(
    maturities: Optional[List[str]] = None,
    as_of_date: Optional[date] = None
) -> List[TreasuryYield]
```

Get the Treasury yield curve for all or specific maturities.

**Parameters:**
- `maturities`: List of maturities to fetch (default: all maturities)
- `as_of_date`: Specific date for the curve (default: most recent)

**Returns:** List of `TreasuryYield` objects for each maturity

**Example:**
```python
curve = fetcher.get_yield_curve(maturities=["2Y", "10Y", "30Y"])
```

##### get_bond()

```python
get_bond(
    cusip: str,
    include_metadata: bool = True
) -> Optional[BondData]
```

Fetch comprehensive bond data for a specific CUSIP.

**Parameters:**
- `cusip`: 9-character CUSIP identifier
- `include_metadata`: Whether to fetch metadata from OpenFIGI (default: `True`)

**Returns:** `BondData` object or `None` if not found

**Example:**
```python
bond = fetcher.get_bond("912828YK0", include_metadata=True)
```

##### get_bonds()

```python
get_bonds(
    cusips: List[str],
    include_metadata: bool = True
) -> List[BondData]
```

Batch fetch multiple bonds efficiently.

**Parameters:**
- `cusips`: List of CUSIP identifiers
- `include_metadata`: Whether to fetch metadata for each bond

**Returns:** List of `BondData` objects

**Example:**
```python
bonds = fetcher.get_bonds(["912828YK0", "912828Z29"])
```

##### search_bond_by_identifier()

```python
search_bond_by_identifier(
    id_type: str,
    id_value: str
) -> Optional[BondData]
```

Search for a bond using various identifier types.

**Parameters:**
- `id_type`: Type of identifier (`"cusip"`, `"isin"`, `"figi"`)
- `id_value`: The identifier value

**Returns:** `BondData` object or `None` if not found

**Example:**
```python
bond = fetcher.search_bond_by_identifier("isin", "US912828YK09")
```

##### compare_data_sources()

```python
compare_data_sources(
    cusip: str
) -> Dict[str, BondData]
```

Compare bond data from different sources for quality analysis.

**Parameters:**
- `cusip`: 9-character CUSIP identifier

**Returns:** Dictionary mapping source names to `BondData` objects

**Example:**
```python
comparison = fetcher.compare_data_sources("912828YK0")
```

##### Context Manager Support

```python
with BondsFetcher() as fetcher:
    yields = fetcher.get_treasury_yield("10Y")
# Automatically closes all connections
```

## Data Models

All data models use Pydantic for type safety and automatic validation.

### TreasuryYield

Represents Treasury yield/rate data.

```python
class TreasuryYield:
    maturity: str          # e.g., "10Y", "2Y"
    yield_value: float     # Yield percentage (e.g., 4.25)
    date: date            # Observation date
    source: str           # Data source (e.g., "FRED")
```

**Example:**
```python
yield_data = TreasuryYield(
    maturity="10Y",
    yield_value=4.25,
    date=date(2025, 10, 11),
    source="FRED"
)
```

### BondData

Aggregated bond data from multiple sources.

```python
class BondData:
    cusip: str                          # 9-character CUSIP
    isin: Optional[str]                 # ISIN identifier
    quality_score: float                # 0-1 quality score
    sources: List[str]                  # Data sources used
    metadata: Optional[BondMetadata]    # Bond metadata
    price: Optional[float]              # Bond price
    yield_value: Optional[float]        # Yield to maturity
```

**Example:**
```python
bond = fetcher.get_bond("912828YK0")
print(f"Quality: {bond.quality_score:.2f}")  # 0.85
print(f"Sources: {bond.sources}")  # ["FRED", "OpenFIGI"]
```

### BondMetadata

Bond identifier mappings and metadata from OpenFIGI.

```python
class BondMetadata:
    figi: Optional[str]           # Financial Instrument Global Identifier
    name: Optional[str]           # Bond name/description
    ticker: Optional[str]         # Ticker symbol
    exchange_code: Optional[str]  # Exchange code
    security_type: Optional[str]  # Security type
```

### TreasurySecurity

Individual Treasury security details from TreasuryDirect.

```python
class TreasurySecurity:
    cusip: str                    # CUSIP identifier
    security_type: str            # e.g., "Bill", "Note", "Bond"
    issue_date: date             # Issue date
    maturity_date: date          # Maturity date
    interest_rate: Optional[float]  # Coupon rate
```

## Error Handling

The library raises specific exceptions for different error scenarios:

```python
from us_bonds_fetcher import BondsFetcher

fetcher = BondsFetcher()

try:
    # Invalid maturity
    yields = fetcher.get_treasury_yield("99Y")
except ValueError as e:
    print(f"Invalid input: {e}")

try:
    # Network/API error
    bond = fetcher.get_bond("INVALID")
except Exception as e:
    print(f"API error: {e}")

# Check if client is available
if fetcher._fred_client:
    yields = fetcher.get_treasury_yield("10Y")
else:
    print("FRED client not configured")
```

## Testing

### Run Tests

```bash
# Install dev dependencies
pip install -r requirements-dev.txt

# Run all tests with coverage
pytest tests/ -v --cov=us_bonds_fetcher --cov-report=term

# Run specific test file
pytest tests/test_client.py -v

# Run integration tests only
pytest tests/integration/ -v

# Run with parallel execution (faster)
pytest tests/ -n auto
```

### Test Coverage

Current test coverage: **69%** (850 statements, 266 missed)

- `models.py`: 99%
- `fred.py`: 89%
- `base_client.py`: 76%
- `client.py`: 73%
- `openfigi.py`: 71%
- `validation.py`: 67%
- `aggregator.py`: 62%

## Project Structure

```
us_bonds_fetcher/
├── us_bonds_fetcher/
│   ├── __init__.py              # Public API exports
│   ├── client.py                # BondsFetcher main client
│   ├── models.py                # Pydantic data models
│   ├── base_client.py           # Base HTTP client
│   ├── validation.py            # Data validators
│   ├── aggregator.py            # Internal aggregation logic
│   └── clients/
│       ├── __init__.py
│       ├── fred.py              # FRED API client
│       ├── treasury_direct.py   # TreasuryDirect client
│       └── openfigi.py          # OpenFIGI client
├── tests/
│   ├── test_client.py           # BondsFetcher tests
│   ├── test_models.py           # Model validation tests
│   ├── test_validation.py       # Data quality tests
│   ├── test_aggregator.py       # Aggregator tests
│   ├── test_fred_client.py      # FRED client tests
│   └── integration/             # Integration tests
│       ├── test_client_integration.py
│       ├── test_fred_integration.py
│       └── test_openfigi_integration.py
├── examples/
│   ├── basic_usage.py
│   └── advanced_usage.py
├── .env.example                 # Environment variables template
├── pyproject.toml              # Project configuration
├── requirements.txt            # Production dependencies
└── requirements-dev.txt        # Development dependencies
```

## Environment Variables

The library automatically loads API keys from a `.env` file in your project root:

```bash
# Required
FRED_API_KEY=your_fred_api_key_here

# Optional (improves rate limits)
OPENFIGI_API_KEY=your_openfigi_api_key_here
```

See `ENV_SETUP.md` for detailed environment configuration instructions.

## Performance Considerations

### Rate Limits

- **FRED**: Effectively unlimited for typical use
- **OpenFIGI**: 
  - Without API key: 5 requests/minute
  - With API key: 25 requests/minute
- **TreasuryDirect**: No documented limits

### Batch Operations

Use batch methods for better performance:

```python
# ❌ Slow - individual requests
for cusip in cusips:
    bond = fetcher.get_bond(cusip)

# ✅ Fast - batch request
bonds = fetcher.get_bonds(cusips)
```

### Caching

The library does not cache responses. Implement your own caching if needed:

```python
from functools import lru_cache
from us_bonds_fetcher import BondsFetcher

fetcher = BondsFetcher()

@lru_cache(maxsize=128)
def get_cached_bond(cusip: str):
    return fetcher.get_bond(cusip)
```

## Troubleshooting

### Common Issues

**"No FRED client configured"**
- Check that `FRED_API_KEY` is set in `.env` file
- Verify `.env` file is in the project root directory
- Try: `python -c "from dotenv import load_dotenv; import os; load_dotenv(); print(os.getenv('FRED_API_KEY'))"`

**Rate limit errors from OpenFIGI**
- Get an API key to increase limits from 5/min to 25/min
- Implement delays between requests
- Use batch operations when possible

**Empty or missing data**
- Some bonds may not have all fields populated
- Check `bond.sources` to see which sources returned data
- Use `compare_data_sources()` to see data from each source

**Import errors**
- Ensure package is installed: `pip install -e .`
- Check Python version >= 3.8
- Verify all dependencies: `pip install -r requirements.txt`

## Contributing

Contributions are welcome! Please:

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Make your changes
4. Add/update tests
5. Run tests (`pytest tests/ -v`)
6. Commit your changes (`git commit -m 'Add amazing feature'`)
7. Push to branch (`git push origin feature/amazing-feature`)
8. Open a Pull Request

See `CONTRIBUTING.md` for detailed guidelines.

## License

MIT License - see `LICENSE` file for details.

## Changelog

See `CHANGELOG.md` for version history and changes.

## Acknowledgments

Data provided by:
- **Federal Reserve Bank of St. Louis (FRED)** - Treasury yield data
- **US Department of the Treasury (TreasuryDirect)** - Individual security details
- **Bloomberg (OpenFIGI)** - Bond identifier mappings and metadata

## Disclaimer

This library is for informational purposes only. The data provided should not be used as the sole basis for investment decisions. Always verify data with official sources and consult with financial professionals before making investment decisions.

## Support

- **Documentation**: See this README and `ENV_SETUP.md`
- **Issues**: Open an issue on GitHub
- **Examples**: Check the `examples/` directory

## Related Resources

- FRED API Documentation: https://fred.stlouisfed.org/docs/api/
- OpenFIGI API Documentation: https://www.openfigi.com/api
- TreasuryDirect: https://www.treasurydirect.gov/

---

**Version**: 1.0.0  
**Last Updated**: October 2025  
**Python**: >= 3.8
