# US Bonds Fetcher

> **A Python library for fetching US Treasury bonds and yield data from multiple free APIs with automatic data aggregation and quality validation.**

[![Python 3.8+](https://img.shields.io/badge/python-3.8+-blue.svg)](https://www.python.org/downloads/)
[![Tests](https://img.shields.io/badge/tests-83%20passing-success.svg)](https://github.com/cgrenzel/us_bonds_fetcher)
[![Coverage](https://img.shields.io/badge/coverage-66%25-yellow.svg)](https://github.com/cgrenzel/us_bonds_fetcher)

---

## 🚀 Quick Start

```python
from us_bonds_fetcher import BondsFetcher

# Auto-loads API keys from .env file
fetcher = BondsFetcher()

# Get 10-year Treasury yields
yields = fetcher.get_treasury_yield("10Y")
print(f"Current 10Y yield: {yields[0].yield_value}%")

# Get yield curve
curve = fetcher.get_yield_curve()

# Get bond by CUSIP with metadata
bond = fetcher.get_bond("912828YK0", include_metadata=True)
```

---

## 📚 Documentation Structure

| Document | Purpose | Audience |
|----------|---------|----------|
| **[README.md](#)** (this file) | Installation, quick start, API reference | End users |
| **[AI_DEVELOPMENT_GUIDE.md](AI_DEVELOPMENT_GUIDE.md)** | Code patterns, testing, development workflow | AI assistants, developers |
| **[TESTING_AND_API_DOCS.md](TESTING_AND_API_DOCS.md)** | API limitations, rate limits, best practices | Developers, integrators |
| **[examples/](examples/)** | Working code examples | All users |

---

## 📦 Installation

### From GitHub (Recommended)

```bash
pip install git+https://github.com/cgrenzel/us_bonds_fetcher.git
```

### For Development

```bash
git clone https://github.com/cgrenzel/us_bonds_fetcher.git
cd us_bonds_fetcher
pip install -e .
pip install -r requirements-dev.txt
```

---

## ⚙️ Configuration

### 1. Get API Keys

**Required:**
- **FRED API Key**: [Get it here](https://fred.stlouisfed.org/docs/api/api_key.html) (free, instant)

**Optional (improves rate limits):**
- **OpenFIGI API Key**: [Get it here](https://www.openfigi.com/api) (free)

### 2. Create `.env` File

```bash
# Copy example
cp .env.example .env

# Edit .env and add your keys
FRED_API_KEY=your_fred_api_key_here
OPENFIGI_API_KEY=your_openfigi_api_key_here  # Optional
```

The library automatically loads these on import.

---

## 🎯 Core Features

### ✨ What It Does

- **Unified Interface**: Single client for all bond data operations
- **Multi-Source Aggregation**: Combines data from FRED, OpenFIGI, TreasuryDirect
- **Auto-Configuration**: Loads API keys from environment automatically
- **Data Validation**: Built-in quality scoring and outlier detection
- **Type Safety**: Pydantic models with automatic validation
- **Production Ready**: Retry logic, rate limiting, error handling
- **Well Tested**: 83 unit tests, 66% coverage (97% for critical paths)

### 📊 Data Sources

| Source | Data Type | API Key | Rate Limit |
|--------|-----------|---------|------------|
| **FRED** | Treasury yields, rates | Required (Free) | Undocumented |
| **OpenFIGI** | Bond metadata, identifiers | Optional (Free) | 5/min (no key)<br>20/min (with key) |
| **TreasuryDirect** | Individual securities | Not Required | None documented |

### 🔑 Supported Operations

```python
# Treasury Yields
yields = fetcher.get_treasury_yield("10Y", start_date, end_date)

# Yield Curve
curve = fetcher.get_yield_curve(maturities=["2Y", "10Y", "30Y"])

# Bond Data (single)
bond = fetcher.get_bond("912828YK0", include_metadata=True)

# Bond Data (batch)
bonds = fetcher.get_bonds(["CUSIP1", "CUSIP2", "CUSIP3"])

# Search by Identifier
bond = fetcher.search_bond_by_identifier("isin", "US912828YK09")

# Compare Data Sources
comparison = fetcher.compare_data_sources("912828YK0")
```

---

## 📖 Usage Examples

### Example 1: Get Current 10-Year Treasury Yield

```python
from us_bonds_fetcher import BondsFetcher

fetcher = BondsFetcher()
yields = fetcher.get_treasury_yield("10Y")

# Latest yield
latest = yields[0]
print(f"10-Year Treasury: {latest.yield_value}%")
print(f"Date: {latest.date}")
print(f"Source: {latest.source}")
```

**Output:**
```
10-Year Treasury: 4.25%
Date: 2025-10-11
Source: FRED
```

### Example 2: Plot Historical Yield Curve

```python
from us_bonds_fetcher import BondsFetcher
from datetime import date, timedelta

fetcher = BondsFetcher()

# Get yields for past 30 days
end_date = date.today()
start_date = end_date - timedelta(days=30)

yields = fetcher.get_treasury_yield(
    "10Y",
    start_date=start_date,
    end_date=end_date
)

for y in yields:
    print(f"{y.date}: {y.yield_value}%")
```

### Example 3: Get Complete Yield Curve

```python
from us_bonds_fetcher import BondsFetcher

fetcher = BondsFetcher()

# Get all maturities
curve = fetcher.get_yield_curve()

# Print curve
for point in curve:
    print(f"{point.maturity:4s}: {point.yield_value:6.2f}%")
```

**Output:**
```
1M  :   5.31%
3M  :   5.25%
6M  :   5.15%
1Y  :   4.95%
2Y  :   4.52%
10Y :   4.25%
30Y :   4.45%
```

### Example 4: Get Bond with Metadata

```python
from us_bonds_fetcher import BondsFetcher

fetcher = BondsFetcher()
bond = fetcher.get_bond("912828YK0", include_metadata=True)

print(f"CUSIP: {bond.cusip}")
print(f"Quality Score: {bond.quality_score}")
print(f"Data Sources: {bond.sources}")

if bond.metadata:
    print(f"Name: {bond.metadata.name}")
    print(f"FIGI: {bond.metadata.figi}")
    print(f"Issuer: {bond.metadata.issuer}")
```

### Example 5: Batch Fetch Bonds

```python
from us_bonds_fetcher import BondsFetcher

fetcher = BondsFetcher()

cusips = ["912828YK0", "912828Z29", "912828ZG8"]
bonds = fetcher.get_bonds(cusips, include_metadata=True)

for bond in bonds:
    print(f"{bond.cusip}: Quality {bond.quality_score:.2f}")
    if bond.metadata:
        print(f"  → {bond.metadata.name}")
```

### Example 6: Context Manager (Auto-Cleanup)

```python
from us_bonds_fetcher import BondsFetcher

# Automatically closes connections
with BondsFetcher() as fetcher:
    yields = fetcher.get_treasury_yield("10Y")
    curve = fetcher.get_yield_curve()
    # ... more operations
# Connections closed automatically
```

---

## 🔧 API Reference

### BondsFetcher Class

```python
class BondsFetcher:
    """Main client for fetching US bond data."""
    
    def __init__(
        self,
        fred_api_key: Optional[str] = None,
        openfigi_api_key: Optional[str] = None,
        auto_configure: bool = True
    ):
        """
        Initialize BondsFetcher.
        
        Args:
            fred_api_key: FRED API key (defaults to env FRED_API_KEY)
            openfigi_api_key: OpenFIGI API key (defaults to env OPENFIGI_API_KEY)
            auto_configure: Auto-load keys from environment (default: True)
        """
```

### Methods

#### `get_treasury_yield(maturity, start_date=None, end_date=None)`

Get Treasury yield data for a specific maturity.

**Parameters:**
- `maturity` (str): Maturity period - `"1M"`, `"3M"`, `"6M"`, `"1Y"`, `"2Y"`, `"3Y"`, `"5Y"`, `"7Y"`, `"10Y"`, `"20Y"`, `"30Y"`
- `start_date` (date, optional): Start date for historical data
- `end_date` (date, optional): End date for historical data

**Returns:** `List[TreasuryYield]`

**Example:**
```python
yields = fetcher.get_treasury_yield("10Y")
yields = fetcher.get_treasury_yield("10Y", start_date=date(2024, 1, 1))
```

---

#### `get_yield_curve(maturities=None, as_of_date=None)`

Get the Treasury yield curve for all or specific maturities.

**Parameters:**
- `maturities` (List[str], optional): List of maturities (default: all)
- `as_of_date` (date, optional): Specific date (default: most recent)

**Returns:** `List[TreasuryYield]`

**Example:**
```python
curve = fetcher.get_yield_curve()
curve = fetcher.get_yield_curve(maturities=["2Y", "10Y", "30Y"])
```

---

#### `get_bond(cusip, include_metadata=True)`

Fetch comprehensive bond data for a specific CUSIP.

**Parameters:**
- `cusip` (str): 9-character CUSIP identifier
- `include_metadata` (bool): Fetch metadata from OpenFIGI (default: True)

**Returns:** `Optional[BondData]`

**Example:**
```python
bond = fetcher.get_bond("912828YK0")
bond = fetcher.get_bond("912828YK0", include_metadata=False)
```

---

#### `get_bonds(cusips, include_metadata=True)`

Batch fetch multiple bonds efficiently.

**Parameters:**
- `cusips` (List[str]): List of CUSIP identifiers
- `include_metadata` (bool): Fetch metadata for each bond (default: True)

**Returns:** `List[BondData]`

**Example:**
```python
bonds = fetcher.get_bonds(["912828YK0", "912828Z29"])
```

---

#### `search_bond_by_identifier(id_type, id_value)`

Search for a bond using various identifier types.

**Parameters:**
- `id_type` (str): Type of identifier - `"cusip"`, `"isin"`, `"figi"`
- `id_value` (str): The identifier value

**Returns:** `Optional[BondData]`

**Example:**
```python
bond = fetcher.search_bond_by_identifier("isin", "US912828YK09")
bond = fetcher.search_bond_by_identifier("figi", "BBG00YLD8SG3")
```

---

#### `compare_data_sources(cusip)`

Compare bond data from different sources for quality analysis.

**Parameters:**
- `cusip` (str): 9-character CUSIP identifier

**Returns:** `Dict[str, BondData]`

**Example:**
```python
comparison = fetcher.compare_data_sources("912828YK0")
for source, data in comparison.items():
    print(f"{source}: Quality {data.quality_score:.2f}")
```

---

## 📐 Data Models

All models use Pydantic for type safety and validation.

### TreasuryYield

```python
class TreasuryYield(BaseModel):
    maturity: str              # e.g., "10Y", "2Y"
    yield_value: Decimal       # Yield percentage
    date: date                 # Observation date
    source: DataSource         # Data source enum
    quality: DataQuality       # Quality level enum
    metadata: Optional[Dict]   # Additional data
```

### BondData

```python
class BondData(BaseModel):
    cusip: str                      # 9-character CUSIP
    isin: Optional[str]             # ISIN identifier
    quality_score: float            # 0-1 quality score
    sources: List[DataSource]       # Data sources used
    metadata: Optional[BondMetadata]  # Bond metadata
    price: Optional[Decimal]        # Bond price
    yield_value: Optional[Decimal]  # Yield to maturity
    issue_date: Optional[date]      # Issue date
    maturity_date: Optional[date]   # Maturity date
```

### BondMetadata

```python
class BondMetadata(BaseModel):
    figi: Optional[str]           # FIGI identifier
    name: Optional[str]           # Bond name
    ticker: Optional[str]         # Ticker symbol
    issuer: Optional[str]         # Issuer name
    security_type: Optional[BondType]  # Security type enum
    coupon_rate: Optional[Decimal]     # Coupon rate
```

---

## 🧪 Testing

```bash
# Run all unit tests
pytest tests/ --ignore=tests/integration/ -v

# Run with coverage
pytest tests/ --ignore=tests/integration/ --cov=us_bonds_fetcher --cov-report=html

# Run integration tests (uses real APIs)
pytest tests/integration/ -v

# Parallel execution
pytest tests/ -n auto
```

**Current Test Status:**
- **83 unit tests** passing
- **66% overall coverage**
- **97% coverage** for TreasuryDirect client
- **99% coverage** for data models

---

## 🚨 Error Handling

```python
from us_bonds_fetcher import BondsFetcher
from us_bonds_fetcher.base_client import APIError

fetcher = BondsFetcher()

try:
    yields = fetcher.get_treasury_yield("INVALID")
except ValueError as e:
    print(f"Invalid input: {e}")

try:
    bond = fetcher.get_bond("INVALID")
except APIError as e:
    print(f"API error: {e}")

# Check if client is available
if fetcher._fred_client:
    yields = fetcher.get_treasury_yield("10Y")
else:
    print("FRED client not configured")
```

---

## 📁 Project Structure

```
us_bonds_fetcher/
├── us_bonds_fetcher/          # Main package
│   ├── __init__.py            # Public API exports
│   ├── client.py              # BondsFetcher main client
│   ├── models.py              # Pydantic data models
│   ├── base_client.py         # Base HTTP client
│   ├── validation.py          # Data validators
│   ├── aggregator.py          # Data aggregation logic
│   └── clients/               # API-specific clients
│       ├── fred.py            # FRED API
│       ├── openfigi.py        # OpenFIGI API
│       └── treasury_direct.py # TreasuryDirect API
├── tests/                     # Test suite
├── examples/                  # Usage examples
├── AI_DEVELOPMENT_GUIDE.md    # For AI/developers
├── TESTING_AND_API_DOCS.md    # API limitations
└── README.md                  # This file
```

---

## ⚡ Performance & Best Practices

### Rate Limits

See [TESTING_AND_API_DOCS.md](TESTING_AND_API_DOCS.md) for detailed information.

- **FRED**: Undocumented limit (returns HTTP 429)
- **OpenFIGI**: 20/min with API key (conservative), 5/min without
- **TreasuryDirect**: No documented limits

### Best Practices

```python
# ✅ Good: Use batch operations
bonds = fetcher.get_bonds(["CUSIP1", "CUSIP2", "CUSIP3"])

# ❌ Bad: Individual requests
for cusip in cusips:
    bond = fetcher.get_bond(cusip)

# ✅ Good: Use context manager
with BondsFetcher() as fetcher:
    data = fetcher.get_treasury_yield("10Y")

# ✅ Good: Check before using optional clients
if fetcher._openfigi_client:
    metadata = fetcher.get_bond("CUSIP", include_metadata=True)
```

---

## 🔍 Troubleshooting

### "No FRED client configured"

**Solution:**
1. Check `.env` file exists in project root
2. Verify `FRED_API_KEY` is set
3. Test: `python -c "import os; from dotenv import load_dotenv; load_dotenv(); print(os.getenv('FRED_API_KEY'))"`

### Rate Limit Errors

**Solution:**
1. Get an OpenFIGI API key to increase limits
2. Add delays between requests
3. Use batch operations

### Empty/Missing Data

**Solution:**
1. Check `bond.sources` to see which sources returned data
2. Use `compare_data_sources()` to see data from each source
3. Some bonds may not have all fields populated

---

## 🔗 Resources

- **FRED API**: https://fred.stlouisfed.org/docs/api/
- **OpenFIGI API**: https://www.openfigi.com/api
- **TreasuryDirect**: https://www.treasurydirect.gov/

---

## 📝 License

This project is licensed under the MIT License.

---

## ⚠️ Disclaimer

This library is for informational purposes only. Data should not be used as the sole basis for investment decisions. Always verify with official sources and consult financial professionals.

---

## 🤖 For AI Development

See **[AI_DEVELOPMENT_GUIDE.md](AI_DEVELOPMENT_GUIDE.md)** for:
- Code patterns and templates
- Testing guidelines
- Common development tasks
- Error handling patterns
- Development workflow

---

**Version**: 1.0.0  
**Python**: ≥ 3.8  
**Last Updated**: October 11, 2025
