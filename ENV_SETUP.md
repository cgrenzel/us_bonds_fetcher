# Environment Configuration Guide

This document explains how to configure API keys for the US Bonds Fetcher library using environment variables.

## Quick Setup

1. **Copy the example file:**
   ```bash
   copy .env.example .env
   ```

2. **Edit `.env` and add your API keys:**
   ```bash
   FRED_API_KEY=your_actual_fred_api_key
   OPENFIGI_API_KEY=your_actual_openfigi_api_key
   ```

3. **Start using the library:**
   ```python
   from us_bonds_fetcher import BondsFetcher
   
   # API keys are automatically loaded from .env
   fetcher = BondsFetcher()
   yields = fetcher.get_treasury_yield("10Y")
   ```

## How It Works

The library uses `python-dotenv` to automatically load environment variables from a `.env` file in your project root. When you create a `BondsFetcher` instance, it:

1. Loads variables from `.env` file using `load_dotenv()`
2. Reads `FRED_API_KEY` from environment
3. Reads `OPENFIGI_API_KEY` from environment (optional)
4. Initializes the appropriate clients based on available keys

## API Keys

### FRED API Key (Required)

**Purpose:** Access Federal Reserve Economic Data for Treasury yields

**Get your key:**
1. Visit: https://fred.stlouisfed.org/docs/api/api_key.html
2. Sign up for a free account
3. Request an API key (instant approval)

**Rate Limits:**
- Without key: No access
- With key: Unlimited (fair use policy)

### OpenFIGI API Key (Optional)

**Purpose:** Enhanced bond metadata and CUSIP lookups

**Get your key:**
1. Visit: https://www.openfigi.com/api
2. Fill out the registration form
3. Verify your email
4. Receive your API key

**Rate Limits:**
- Without key: 5 requests/minute
- With key: 25 requests/minute

## Security Best Practices

### ✅ DO:
- Store API keys in `.env` file
- Add `.env` to `.gitignore` (already done)
- Use `.env.example` as a template for others
- Keep your API keys private and secure

### ❌ DON'T:
- Commit `.env` to version control
- Share your `.env` file
- Hardcode API keys in your code
- Push API keys to GitHub

## File Structure

```
us_bonds_fetcher/
├── .env                 # Your API keys (NEVER commit this!)
├── .env.example         # Template file (safe to commit)
├── .gitignore          # Contains .env entry
└── us_bonds_fetcher/
    └── client.py       # Loads .env automatically
```

## Troubleshooting

### API keys not loading?

**Check that `.env` is in the project root:**
```bash
dir .env
```

**Verify the format:**
```bash
FRED_API_KEY=your_key_here
OPENFIGI_API_KEY=your_key_here
```

**Test loading manually:**
```python
from dotenv import load_dotenv
import os

load_dotenv()
print(os.getenv('FRED_API_KEY'))
print(os.getenv('OPENFIGI_API_KEY'))
```

### Still not working?

1. **Ensure `python-dotenv` is installed:**
   ```bash
   pip install python-dotenv
   ```

2. **Check for spaces around `=` sign (remove them):**
   ```bash
   # ❌ Wrong
   FRED_API_KEY = your_key_here
   
   # ✅ Correct
   FRED_API_KEY=your_key_here
   ```

3. **Verify the file is named exactly `.env` (not `.env.txt`)**

## Alternative: System Environment Variables

You can also set environment variables at the system level instead of using `.env`:

### Windows (PowerShell):
```powershell
# Temporary (current session)
$env:FRED_API_KEY = "your_key_here"
$env:OPENFIGI_API_KEY = "your_key_here"

# Permanent (user level)
[System.Environment]::SetEnvironmentVariable('FRED_API_KEY', 'your_key_here', 'User')
[System.Environment]::SetEnvironmentVariable('OPENFIGI_API_KEY', 'your_key_here', 'User')
```

### Linux/Mac (bash):
```bash
# Temporary (current session)
export FRED_API_KEY="your_key_here"
export OPENFIGI_API_KEY="your_key_here"

# Permanent (add to ~/.bashrc or ~/.zshrc)
echo 'export FRED_API_KEY="your_key_here"' >> ~/.bashrc
echo 'export OPENFIGI_API_KEY="your_key_here"' >> ~/.bashrc
```

## Verification

Run this script to verify your setup:

```python
from us_bonds_fetcher import BondsFetcher

fetcher = BondsFetcher()

# Check which clients are initialized
if fetcher._fred_client:
    print("✅ FRED client initialized")
else:
    print("❌ FRED client not initialized - check FRED_API_KEY")

if fetcher._figi_client:
    print("✅ OpenFIGI client initialized")
else:
    print("⚠️  OpenFIGI client not initialized - this is optional")

# Test a simple API call
try:
    from datetime import date, timedelta
    end = date.today()
    start = end - timedelta(days=7)
    yields = fetcher.get_treasury_yield("10Y", start_date=start, end_date=end)
    print(f"✅ Successfully fetched {len(yields)} yield records")
except Exception as e:
    print(f"❌ Error: {e}")
```

## Need Help?

- Check the main [README.md](README.md) for library usage
- Review [CONTRIBUTING.md](CONTRIBUTING.md) for development setup
- Open an issue on GitHub if you encounter problems
