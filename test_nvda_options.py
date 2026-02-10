"""Test script to check NVDA options chain and verify tier assignments."""

from src.data.options_analysis import evaluate_options
from src.data.institutional_options import InstitutionalOptionsStandard, Tier
from src.data.yahoo_client import YahooClient
import pandas as pd

def test_nvda_options():
    """Test NVDA options to see what tiers are assigned."""
    print("Fetching NVDA options data...")
    print("=" * 80)

    # Get current NVDA price dynamically
    try:
        yh = YahooClient("NVDA")
        info = yh.info()
        # Try to get current price from info - it could be 'currentPrice', 'regularMarketPrice', 'price', etc.
        current_price = (
            info.get("currentPrice") or
            info.get("regularMarketPrice") or
            info.get("price") or
            info.get("previousClose") or
            0.0
        )

        if current_price == 0.0:
            print("WARNING: Could not fetch current price, using 186.0 as fallback")
            current_price = 186.0
        else:
            print(f"Fetched current price: ${current_price:.2f}")
    except Exception as e:
        print(f"WARNING: Error fetching current price ({e}), using 186.0 as fallback")
        current_price = 186.0

    print(f"Using current price: ${current_price:.2f}\n")

    result = evaluate_options("NVDA", current_price, None)

    if "error" in result:
        print(f"Error: {result['error']}")
        return

    print(f"\nCurrent Price: ${result.get('current_price', 0):.2f}")
    print(f"Strike Range: {result.get('strike_range', 'N/A')}")
    print(f"Strike Range %: {result.get('strike_range_pct', 'N/A')}")
    print("\n" + "=" * 80)

    # Collect all options and their tiers
    all_options = []
    tier_counts = {}

    expirations = result.get("expirations", {})

    # Show what expirations we have
    print(f"\nExpirations Found: {len(expirations)}")
    print("-" * 40)
    for exp_key, exp_data in expirations.items():
        if "options" in exp_data:
            count = len(exp_data["options"])
            expiry_date = exp_data.get("expiration", exp_key)
            print(f"  {exp_key}: {count} options (expiry: {expiry_date})")
        elif "error" in exp_data:
            print(f"  {exp_key}: ERROR - {exp_data.get('error', 'Unknown error')}")
        else:
            print(f"  {exp_key}: 0 options")

    print("\n" + "=" * 80)

    for exp_key, exp_data in expirations.items():
        if "options" in exp_data:
            for option in exp_data["options"]:
                all_options.append(option)
                tier = option.get("tier_key", "UNKNOWN")
                tier_counts[tier] = tier_counts.get(tier, 0) + 1

    print(f"\nTotal Options Found: {len(all_options)}")
    print("\nTier Distribution:")
    print("-" * 40)
    for tier in ["A", "A_MINUS", "B_PLUS", "B", "B_MINUS"]:
        count = tier_counts.get(tier, 0)
        percentage = (count / len(all_options) * 100) if all_options else 0
        tier_display = {"A": "A", "A_MINUS": "A-", "B_PLUS": "B+", "B": "B", "B_MINUS": "B-"}.get(tier, tier)
        print(f"  {tier_display:4s}: {count:3d} options ({percentage:5.1f}%)")

    if len(all_options) == 0:
        print("\nWARNING: No options found! This could mean:")
        print("   - All options were filtered out as ungraded")
        print("   - No options match the strike range")
        print("   - There was an error fetching options")
        return

    # Show sample options from each tier
    print("\n" + "=" * 80)
    print("Sample Options by Tier:")
    print("=" * 80)

    for tier in ["A", "A_MINUS", "B_PLUS", "B", "B_MINUS"]:
        tier_options = [opt for opt in all_options if opt.get("tier_key") == tier]
        if tier_options:
            tier_display = {"A": "A", "A_MINUS": "A-", "B_PLUS": "B+", "B": "B", "B_MINUS": "B-"}.get(tier, tier)
            print(f"\n{tier_display} Tier ({len(tier_options)} options):")
            print("-" * 80)
            # Show first 3 options from this tier
            for i, opt in enumerate(tier_options[:3], 1):
                strike = opt.get("strike", 0)
                spread = opt.get("spread_pct", 0)
                volume = opt.get("volume", 0)
                oi = opt.get("openInterest", 0)
                distance = opt.get("distance_pct", 0)
                bid = opt.get("bid", 0)
                ask = opt.get("ask", 0)
                expiry = opt.get("expiration", "N/A")

                print(f"  {i}. Strike: ${strike:.0f}, Distance: {distance:+.1f}%")
                print(f"     Spread: {spread:.2f}%, Volume: {volume:,}, OI: {oi:,}")
                print(f"     Bid: ${bid:.2f}, Ask: ${ask:.2f}, Expiry: {expiry}")
                if i < min(3, len(tier_options)):
                    print()

    # Check what's happening with options that aren't showing up
    print("\n" + "=" * 80)
    print("Checking why other expirations have 0 options:")
    print("=" * 80)

    standard = InstitutionalOptionsStandard()
    now = pd.Timestamp.now().normalize()

    # Check a few expirations with 0 options to see if they have options in the raw data
    # but they're being filtered out
    for exp_key, exp_data in list(expirations.items())[:5]:
        if exp_data.get("count", 0) == 0 and "error" not in exp_data:
            expiry_date = exp_data.get("expiration", exp_key)
            try:
                exp_date = pd.to_datetime(expiry_date)
                dte = max((exp_date - now).days, 0)
                print(f"\n  Expiration: {expiry_date} (DTE: {dte})")
                print(f"  This expiration shows 0 options - they may be filtered as ungraded")
            except:
                pass

    # Check for any issues
    print("\n" + "=" * 80)
    print("Diagnostic Information:")
    print("=" * 80)

    if len(tier_counts) == 1 and "A" in tier_counts:
        print("\nWARNING: Only A tier options found!")
        print("   This could mean:")
        print("   1. All options genuinely meet A tier criteria")
        print("   2. Lower tier options are being incorrectly graded as A tier")
        print("   3. Lower tier options are being filtered out")

        # Show some statistics
        if all_options:
            spreads = [opt.get("spread_pct", 0) for opt in all_options]
            volumes = [opt.get("volume", 0) for opt in all_options]
            ois = [opt.get("openInterest", 0) for opt in all_options]
            distances = [opt.get("distance_pct", 0) for opt in all_options]

            print(f"\n   Statistics:")
            print(f"   - Spread range: {min(spreads):.2f}% - {max(spreads):.2f}%")
            print(f"   - Volume range: {min(volumes):,} - {max(volumes):,}")
            print(f"   - OI range: {min(ois):,} - {max(ois):,}")
            print(f"   - Distance range: {min(distances):.2f}% - {max(distances):.2f}%")

            print(f"\n   A Tier Requirements:")
            print(f"   - Spread: 0.0% - 5.0%")
            print(f"   - Volume: >= 500")
            print(f"   - OI: >= 1000")
            print(f"   - Distance: <= 5.0%")

            # Check if any options should be lower tier
            print(f"\n   Checking if options should be lower tiers:")
            for opt in all_options:
                strike = opt.get("strike", 0)
                spread = opt.get("spread_pct", 0)
                volume = opt.get("volume", 0)
                oi = opt.get("openInterest", 0)
                distance = opt.get("distance_pct", 0)

                # Check what tier it SHOULD be
                if spread > 5.0:
                    print(f"     Strike ${strike:.0f}: Spread {spread:.2f}% > 5.0% - Should not be A tier!")
                if volume < 500:
                    print(f"     Strike ${strike:.0f}: Volume {volume:,} < 500 - Should not be A tier!")
                if oi < 1000:
                    print(f"     Strike ${strike:.0f}: OI {oi:,} < 1000 - Should not be A tier!")
                if distance > 5.0:
                    print(f"     Strike ${strike:.0f}: Distance {distance:.2f}% > 5.0% - Should not be A tier!")
    else:
        print("\nOK: Multiple tiers found - grading appears to be working correctly!")

if __name__ == "__main__":
    try:
        test_nvda_options()
    except Exception as e:
        print(f"\nERROR: Error running test: {e}")
        import traceback
        traceback.print_exc()
