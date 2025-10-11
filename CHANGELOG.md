# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.1.0] - 2025-10-11

### Added
- Initial release of US Bonds Fetcher library
- FRED API client for Treasury yields and rates
- TreasuryDirect API client for individual securities
- OpenFIGI API client for bond identifier mapping
- Data quality validation layer
- Multi-source data aggregator
- Comprehensive test suite
- Usage examples and documentation
- Support for all major Treasury maturities (1M to 30Y)
- Automatic retry logic and rate limiting
- Cross-source data validation and quality scoring
- Type-safe Pydantic models

### Features
- **Data Sources**: FRED, TreasuryDirect, OpenFIGI
- **Data Quality**: Validation, outlier detection, cross-verification
- **Data Aggregation**: Merge and complement from multiple sources
- **Robust**: Retry logic, rate limiting, error handling
- **Type-Safe**: Full Pydantic validation
- **Well-Tested**: Comprehensive pytest suite

[0.1.0]: https://github.com/cgrenzel/us_bonds_fetcher/releases/tag/v0.1.0
