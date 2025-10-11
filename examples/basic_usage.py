"""
Basic usage examples for US Bonds Fetcher library.
"""

import os
from datetime import date, timedelta
from dotenv import load_dotenv

from us_bonds_fetcher import (
    FREDClient,
    TreasuryDirectClient,
    OpenFIGIClient,
    BondsDataAggregator,
)


def example_fred_latest_yields() -> None:
    """Example: Get latest Treasury yields from FRED."""
    print("=" * 60)
    print("Example 1: Latest Treasury Yields")
    print("=" * 60)
    
    # Load API key from environment
    load_dotenv()
    fred_api_key = os.getenv("FRED_API_KEY")
    
    if not fred_api_key:
        print("Error: FRED_API_KEY not found in environment")
        return
    
    # Initialize client
    fred = FREDClient(api_key=fred_api_key)
    
    try:
        # Get latest yields for all maturities
        yields = fred.get_latest_yields()
        
        print(f"\nLatest Treasury Yields (as of {yields[0].date}):")
        print("-" * 40)
        
        # Sort by maturity
        maturity_order = ["1M", "3M", "6M", "1Y", "2Y", "3Y", "5Y", "7Y", "10Y", "20Y", "30Y"]
        sorted_yields = sorted(yields, key=lambda y: maturity_order.index(y.maturity))
        
        for yield_data in sorted_yields:
            print(f"{yield_data.maturity:4s}: {yield_data.yield_value:6.2f}%")
        
        print("\n✓ Successfully fetched yield data from FRED")
        
    except Exception as e:
        print(f"\n✗ Error: {e}")
    finally:
        fred.close()


def example_fred_historical_yields() -> None:
    """Example: Get historical Treasury yields."""
    print("\n" + "=" * 60)
    print("Example 2: Historical 10-Year Treasury Yields")
    print("=" * 60)
    
    load_dotenv()
    fred_api_key = os.getenv("FRED_API_KEY")
    
    if not fred_api_key:
        print("Error: FRED_API_KEY not found in environment")
        return
    
    fred = FREDClient(api_key=fred_api_key)
    
    try:
        # Get last 30 days of 10-year yields
        end_date = date.today()
        start_date = end_date - timedelta(days=30)
        
        yields = fred.get_treasury_yield("10Y", start_date, end_date)
        
        print(f"\n10-Year Treasury Yields ({start_date} to {end_date}):")
        print("-" * 40)
        
        # Show last 10 observations
        for yield_data in yields[-10:]:
            print(f"{yield_data.date}: {yield_data.yield_value:6.2f}%")
        
        print(f"\n✓ Retrieved {len(yields)} observations")
        
    except Exception as e:
        print(f"\n✗ Error: {e}")
    finally:
        fred.close()


def example_treasury_security() -> None:
    """Example: Get Treasury security by CUSIP."""
    print("\n" + "=" * 60)
    print("Example 3: Treasury Security Details")
    print("=" * 60)
    
    # TreasuryDirect doesn't require API key
    treasury = TreasuryDirectClient()
    
    try:
        # Example CUSIP (10-year Treasury Note)
        cusip = "91282CHU0"  # Use a recent CUSIP
        
        print(f"\nSearching for security: {cusip}")
        print("-" * 40)
        
        security = treasury.get_security_by_cusip(cusip)
        
        if security:
            print(f"CUSIP:        {security.cusip}")
            print(f"Type:         {security.security_type.value}")
            print(f"Issue Date:   {security.issue_date}")
            print(f"Maturity:     {security.maturity_date}")
            if security.interest_rate:
                print(f"Coupon:       {security.interest_rate}%")
            if security.price:
                print(f"Price:        {security.price}")
            
            print("\n✓ Successfully retrieved security data")
        else:
            print(f"\n✗ Security {cusip} not found")
            print("Note: Try using a more recent CUSIP or fetch recent securities")
        
    except Exception as e:
        print(f"\n✗ Error: {e}")
    finally:
        treasury.close()


def example_openfigi_lookup() -> None:
    """Example: Look up bond metadata with OpenFIGI."""
    print("\n" + "=" * 60)
    print("Example 4: Bond Identifier Lookup")
    print("=" * 60)
    
    load_dotenv()
    figi_api_key = os.getenv("OPENFIGI_API_KEY")
    
    # OpenFIGI works without API key but with lower rate limits
    figi = OpenFIGIClient(api_key=figi_api_key)
    
    try:
        # Example CUSIP
        cusip = "912828ZG8"
        
        print(f"\nLooking up CUSIP: {cusip}")
        print("-" * 40)
        
        metadata_list = figi.get_by_cusip(cusip)
        
        if metadata_list:
            for metadata in metadata_list[:1]:  # Show first result
                print(f"FIGI:         {metadata.figi}")
                print(f"CUSIP:        {metadata.cusip}")
                print(f"ISIN:         {metadata.isin}")
                print(f"Name:         {metadata.name}")
                print(f"Issuer:       {metadata.issuer}")
                if metadata.maturity_date:
                    print(f"Maturity:     {metadata.maturity_date}")
                if metadata.coupon_rate:
                    print(f"Coupon:       {metadata.coupon_rate}%")
            
            print(f"\n✓ Found {len(metadata_list)} result(s)")
        else:
            print(f"\n✗ No metadata found for {cusip}")
        
    except Exception as e:
        print(f"\n✗ Error: {e}")
    finally:
        figi.close()


def example_aggregated_data() -> None:
    """Example: Get aggregated bond data from multiple sources."""
    print("\n" + "=" * 60)
    print("Example 5: Aggregated Bond Data")
    print("=" * 60)
    
    load_dotenv()
    fred_api_key = os.getenv("FRED_API_KEY")
    figi_api_key = os.getenv("OPENFIGI_API_KEY")
    
    if not fred_api_key:
        print("Error: FRED_API_KEY required for aggregator")
        return
    
    # Initialize clients
    fred = FREDClient(api_key=fred_api_key)
    treasury = TreasuryDirectClient()
    figi = OpenFIGIClient(api_key=figi_api_key)
    
    # Create aggregator
    aggregator = BondsDataAggregator(
        fred_client=fred,
        treasury_client=treasury,
        figi_client=figi,
    )
    
    try:
        # Example CUSIP
        cusip = "91282CHU0"
        
        print(f"\nFetching comprehensive data for: {cusip}")
        print("-" * 40)
        
        bond_data = aggregator.get_treasury_bond(cusip, fetch_metadata=True)
        
        if bond_data:
            print(f"Identifier:   {bond_data.identifier}")
            print(f"Type:         {bond_data.bond_type.value}")
            print(f"CUSIP:        {bond_data.cusip}")
            if bond_data.isin:
                print(f"ISIN:         {bond_data.isin}")
            if bond_data.figi:
                print(f"FIGI:         {bond_data.figi}")
            if bond_data.maturity_date:
                print(f"Maturity:     {bond_data.maturity_date}")
            if bond_data.coupon_rate:
                print(f"Coupon:       {bond_data.coupon_rate}%")
            
            print(f"\nData Quality:")
            print(f"  Sources:      {', '.join(s.value for s in bond_data.sources)}")
            print(f"  Quality Score: {bond_data.quality_score:.2f}")
            print(f"  Last Updated: {bond_data.last_updated}")
            
            print("\n✓ Successfully aggregated data from multiple sources")
        else:
            print(f"\n✗ No data found for {cusip}")
        
    except Exception as e:
        print(f"\n✗ Error: {e}")
    finally:
        fred.close()
        treasury.close()
        figi.close()


def main() -> None:
    """Run all examples."""
    print("\n")
    print("*" * 60)
    print("*" + " " * 58 + "*")
    print("*  US Bonds Fetcher - Basic Usage Examples" + " " * 16 + "*")
    print("*" + " " * 58 + "*")
    print("*" * 60)
    
    # Run examples
    example_fred_latest_yields()
    example_fred_historical_yields()
    example_treasury_security()
    example_openfigi_lookup()
    example_aggregated_data()
    
    print("\n" + "=" * 60)
    print("All examples completed!")
    print("=" * 60 + "\n")


if __name__ == "__main__":
    main()
