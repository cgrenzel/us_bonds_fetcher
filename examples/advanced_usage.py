"""
Advanced usage examples for US Bonds Fetcher library.
"""

import os
from datetime import date, timedelta
from decimal import Decimal
from dotenv import load_dotenv

from us_bonds_fetcher import (
    FREDClient,
    TreasuryDirectClient,
    OpenFIGIClient,
    BondsDataAggregator,
)
from us_bonds_fetcher.validation import DataValidator


def example_yield_curve_analysis() -> None:
    """Example: Analyze yield curve shape and inversion."""
    print("=" * 60)
    print("Example 1: Yield Curve Analysis")
    print("=" * 60)
    
    load_dotenv()
    fred_api_key = os.getenv("FRED_API_KEY")
    
    if not fred_api_key:
        print("Error: FRED_API_KEY required")
        return
    
    fred = FREDClient(api_key=fred_api_key)
    
    try:
        # Get current yield curve
        yield_curve = fred.get_yield_curve()
        
        # Sort by maturity
        maturity_order = ["1M", "3M", "6M", "1Y", "2Y", "3Y", "5Y", "7Y", "10Y", "20Y", "30Y"]
        sorted_yields = sorted(yield_curve, key=lambda y: maturity_order.index(y.maturity))
        
        print(f"\nYield Curve (as of {sorted_yields[0].date}):")
        print("-" * 40)
        
        for yield_data in sorted_yields:
            bar_length = int(float(yield_data.yield_value) * 5)
            bar = "█" * bar_length
            print(f"{yield_data.maturity:4s}: {yield_data.yield_value:6.2f}% {bar}")
        
        # Check for inversion
        print("\nYield Curve Analysis:")
        print("-" * 40)
        
        # Get specific maturities
        yield_dict = {y.maturity: y.yield_value for y in sorted_yields}
        
        if "2Y" in yield_dict and "10Y" in yield_dict:
            spread_2_10 = yield_dict["10Y"] - yield_dict["2Y"]
            print(f"2Y-10Y Spread: {spread_2_10:+.2f}%")
            
            if spread_2_10 < 0:
                print("  ⚠️  INVERTED - Potential recession indicator")
            else:
                print("  ✓ Normal upward slope")
        
        if "3M" in yield_dict and "10Y" in yield_dict:
            spread_3m_10 = yield_dict["10Y"] - yield_dict["3M"]
            print(f"3M-10Y Spread: {spread_3m_10:+.2f}%")
        
        print("\n✓ Yield curve analysis complete")
        
    except Exception as e:
        print(f"\n✗ Error: {e}")
    finally:
        fred.close()


def example_data_validation() -> None:
    """Example: Validate data quality."""
    print("\n" + "=" * 60)
    print("Example 2: Data Quality Validation")
    print("=" * 60)
    
    load_dotenv()
    fred_api_key = os.getenv("FRED_API_KEY")
    
    if not fred_api_key:
        print("Error: FRED_API_KEY required")
        return
    
    fred = FREDClient(api_key=fred_api_key)
    validator = DataValidator()
    
    try:
        # Get recent yield data
        yields = fred.get_treasury_yield("10Y", days=30)
        
        print(f"\nValidating {len(yields)} yield observations...")
        print("-" * 40)
        
        valid_count = 0
        warning_count = 0
        
        for yield_data in yields[-5:]:  # Check last 5
            result = validator.validate_treasury_yield(yield_data, historical_data=yields[:-1])
            
            status = "✓" if result.is_valid else "✗"
            print(f"\n{status} {yield_data.date}: {yield_data.yield_value}%")
            print(f"   Quality Score: {result.quality_score:.2f}")
            
            if result.warnings:
                print(f"   Warnings:")
                for warning in result.warnings:
                    print(f"     - {warning}")
                warning_count += 1
            
            if result.is_valid:
                valid_count += 1
        
        print("\n" + "-" * 40)
        print(f"Valid: {valid_count}/5")
        print(f"Warnings: {warning_count}")
        
        print("\n✓ Data validation complete")
        
    except Exception as e:
        print(f"\n✗ Error: {e}")
    finally:
        fred.close()


def example_source_comparison() -> None:
    """Example: Compare data from multiple sources."""
    print("\n" + "=" * 60)
    print("Example 3: Cross-Source Data Comparison")
    print("=" * 60)
    
    load_dotenv()
    fred_api_key = os.getenv("FRED_API_KEY")
    figi_api_key = os.getenv("OPENFIGI_API_KEY")
    
    if not fred_api_key:
        print("Error: FRED_API_KEY required")
        return
    
    fred = FREDClient(api_key=fred_api_key)
    treasury = TreasuryDirectClient()
    figi = OpenFIGIClient(api_key=figi_api_key)
    
    aggregator = BondsDataAggregator(
        fred_client=fred,
        treasury_client=treasury,
        figi_client=figi,
    )
    
    try:
        # Example CUSIP
        cusip = "91282CHU0"
        
        print(f"\nComparing data sources for: {cusip}")
        print("-" * 40)
        
        comparison = aggregator.compare_sources(cusip)
        
        print(f"\nData Sources Available:")
        for source in comparison["sources"]:
            print(f"  • {source}")
        
        if comparison["consensus"]:
            print(f"\nConsensus Data:")
            for field, value in comparison["consensus"].items():
                print(f"  {field}: {value}")
        
        if comparison["conflicts"]:
            print(f"\n⚠️  Conflicts Found:")
            for conflict in comparison["conflicts"]:
                print(f"  {conflict['field']}:")
                for source, value in conflict["values"].items():
                    print(f"    {source}: {value}")
        else:
            print(f"\n✓ No conflicts - Data is consistent across sources")
        
        print("\n✓ Source comparison complete")
        
    except Exception as e:
        print(f"\n✗ Error: {e}")
    finally:
        fred.close()
        treasury.close()
        figi.close()


def example_batch_processing() -> None:
    """Example: Batch fetch multiple bonds."""
    print("\n" + "=" * 60)
    print("Example 4: Batch Processing")
    print("=" * 60)
    
    load_dotenv()
    fred_api_key = os.getenv("FRED_API_KEY")
    
    if not fred_api_key:
        print("Error: FRED_API_KEY required")
        return
    
    fred = FREDClient(api_key=fred_api_key)
    treasury = TreasuryDirectClient()
    
    aggregator = BondsDataAggregator(
        fred_client=fred,
        treasury_client=treasury,
    )
    
    try:
        # Example CUSIPs (use recent ones)
        cusips = [
            "91282CHU0",
            "91282CHP0",
            "91282CHN5",
        ]
        
        print(f"\nBatch fetching {len(cusips)} bonds...")
        print("-" * 40)
        
        bonds = aggregator.batch_fetch(cusips)
        
        print(f"\nResults:")
        print(f"{'CUSIP':<12} {'Type':<15} {'Quality':<10} {'Sources'}")
        print("-" * 60)
        
        for bond in bonds:
            sources_str = ", ".join(s.value for s in bond.sources)
            print(
                f"{bond.cusip:<12} "
                f"{bond.bond_type.value:<15} "
                f"{bond.quality_score:<10.2f} "
                f"{sources_str}"
            )
        
        print(f"\n✓ Fetched {len(bonds)}/{len(cusips)} bonds successfully")
        
    except Exception as e:
        print(f"\n✗ Error: {e}")
    finally:
        fred.close()
        treasury.close()


def example_time_series_analysis() -> None:
    """Example: Analyze yield time series."""
    print("\n" + "=" * 60)
    print("Example 5: Time Series Analysis")
    print("=" * 60)
    
    load_dotenv()
    fred_api_key = os.getenv("FRED_API_KEY")
    
    if not fred_api_key:
        print("Error: FRED_API_KEY required")
        return
    
    fred = FREDClient(api_key=fred_api_key)
    
    try:
        # Get 3 months of data
        end_date = date.today()
        start_date = end_date - timedelta(days=90)
        
        yields = fred.get_treasury_yield("10Y", start_date, end_date)
        
        if not yields:
            print("No data available")
            return
        
        # Calculate statistics
        values = [float(y.yield_value) for y in yields]
        
        mean_yield = sum(values) / len(values)
        min_yield = min(values)
        max_yield = max(values)
        
        # Calculate volatility (standard deviation)
        variance = sum((v - mean_yield) ** 2 for v in values) / len(values)
        volatility = variance ** 0.5
        
        # Calculate trend
        first_value = values[0]
        last_value = values[-1]
        change = last_value - first_value
        change_pct = (change / first_value) * 100
        
        print(f"\n10-Year Treasury Analysis ({start_date} to {end_date}):")
        print("-" * 40)
        print(f"Observations:     {len(yields)}")
        print(f"Current Yield:    {last_value:.2f}%")
        print(f"Mean Yield:       {mean_yield:.2f}%")
        print(f"Range:            {min_yield:.2f}% - {max_yield:.2f}%")
        print(f"Volatility:       {volatility:.2f}%")
        print(f"90-Day Change:    {change:+.2f}% ({change_pct:+.1f}%)")
        
        # Trend indicator
        if abs(change) < 0.1:
            trend = "Stable"
        elif change > 0:
            trend = "Rising"
        else:
            trend = "Falling"
        
        print(f"Trend:            {trend}")
        
        # Show recent movement
        print(f"\nRecent Movement (Last 5 Days):")
        print("-" * 40)
        for yield_data in yields[-5:]:
            print(f"{yield_data.date}: {yield_data.yield_value:6.2f}%")
        
        print("\n✓ Time series analysis complete")
        
    except Exception as e:
        print(f"\n✗ Error: {e}")
    finally:
        fred.close()


def main() -> None:
    """Run all advanced examples."""
    print("\n")
    print("*" * 60)
    print("*" + " " * 58 + "*")
    print("*  US Bonds Fetcher - Advanced Usage Examples" + " " * 13 + "*")
    print("*" + " " * 58 + "*")
    print("*" * 60)
    
    # Run examples
    example_yield_curve_analysis()
    example_data_validation()
    example_source_comparison()
    example_batch_processing()
    example_time_series_analysis()
    
    print("\n" + "=" * 60)
    print("All advanced examples completed!")
    print("=" * 60 + "\n")


if __name__ == "__main__":
    main()
