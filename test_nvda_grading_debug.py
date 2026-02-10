"""Detailed diagnostic script to check why all NVDA options are graded as A tier."""

from src.data.options_analysis import evaluate_options
from src.data.institutional_options import InstitutionalOptionsStandard, Tier
from src.data.yahoo_client import YahooClient

def test_nvda_grading_logic():
    """Deep dive into NVDA options grading to find the issue."""
    print("=" * 80)
    print("NVDA Options Grading Diagnostic")
    print("=" * 80)

    # Get current price
    try:
        yh = YahooClient("NVDA")
        info = yh.info()
        current_price = (
            info.get("currentPrice") or
            info.get("regularMarketPrice") or
            info.get("price") or
            186.0
        )
        print(f"\nCurrent Price: ${current_price:.2f}\n")
    except Exception as e:
        print(f"Error fetching price: {e}, using 186.0")
        current_price = 186.0

    # Get options data
    result = evaluate_options("NVDA", current_price, None)

    if "error" in result:
        print(f"Error: {result['error']}")
        return

    # Get all options
    all_options = []
    expirations = result.get("expirations", {})
    for exp_key, exp_data in expirations.items():
        if "options" in exp_data:
            all_options.extend(exp_data["options"])

    print(f"Total options found: {len(all_options)}\n")
    print("=" * 80)
    print("Checking each option against tier criteria:")
    print("=" * 80)

    standard = InstitutionalOptionsStandard()

    # A tier requirements
    a_tier_req = {
        "spread": (0.0, 5.0),
        "oi": (1000, float('inf')),
        "volume": (500, float('inf')),
        "distance": 5.0
    }

    # Check each option
    suspect_options = []

    for i, opt in enumerate(all_options[:10], 1):  # Check first 10 options
        strike = opt.get("strike", 0)
        spread = opt.get("spread_pct", 0)
        volume = opt.get("volume", 0)
        oi = opt.get("openInterest", 0)
        distance = opt.get("distance_pct", 0)
        tier = opt.get("tier_key", "UNKNOWN")

        print(f"\nOption {i}:")
        print(f"  Strike: ${strike:.0f}, Distance: {distance:.2f}%")
        print(f"  Spread: {spread:.2f}%, Volume: {volume:,}, OI: {oi:,}")
        print(f"  Assigned Tier: {tier}")

        # Check A tier criteria
        spread_ok = a_tier_req["spread"][0] <= spread <= a_tier_req["spread"][1]
        oi_ok = oi >= a_tier_req["oi"][0]
        volume_ok = volume >= a_tier_req["volume"][0]
        distance_ok = distance <= a_tier_req["distance"]

        print(f"  A Tier Check:")
        print(f"    Spread {spread:.2f}% in [0-5]%: {spread_ok} {'[OK]' if spread_ok else '[FAIL]'}")
        print(f"    OI {oi:,} >= 1000: {oi_ok} {'[OK]' if oi_ok else '[FAIL]'}")
        print(f"    Volume {volume:,} >= 500: {volume_ok} {'[OK]' if volume_ok else '[FAIL]'}")
        print(f"    Distance {distance:.2f}% <= 5.0%: {distance_ok} {'[OK]' if distance_ok else '[FAIL]'}")

        all_meet_a = spread_ok and oi_ok and volume_ok and distance_ok
        print(f"  All A Tier criteria met: {all_meet_a}")

        # Check what tier it SHOULD be by manually evaluating
        manual_eval = standard.evaluate_option(
            dte=opt.get("dte", 45),
            spread_pct=spread,
            volume=volume,
            open_interest=oi,
            distance_pct=distance,
            is_spx=False,
        )

        if manual_eval:
            expected_tier = manual_eval["tier_key"]
            print(f"  Manual evaluation tier: {expected_tier}")
            if expected_tier != tier:
                print(f"  *** MISMATCH! Expected {expected_tier}, got {tier} ***")
                suspect_options.append((i, opt, expected_tier, tier))
        else:
            print(f"  Manual evaluation: None (ungraded)")
            if tier != "UNKNOWN":
                print(f"  *** ISSUE! Should be ungraded but got {tier} ***")
                suspect_options.append((i, opt, None, tier))

    print("\n" + "=" * 80)
    print("Checking lower tier thresholds:")
    print("=" * 80)

    # Show tier thresholds
    print("\nTier Thresholds:")
    for tier_enum, threshold in standard.tier_thresholds:
        print(f"\n{tier_enum.name}:")
        print(f"  Spread: {threshold.spread_range[0]:.1f}% - {threshold.spread_range[1]:.1f}%")
        print(f"  OI: {threshold.oi_range[0]:,} - {threshold.oi_range[1]:,}" if threshold.oi_range[1] != float('inf') else f"  OI: {threshold.oi_range[0]:,} - inf")
        print(f"  Volume: {threshold.volume_range[0]:,} - {threshold.volume_range[1]:,}" if threshold.volume_range[1] != float('inf') else f"  Volume: {threshold.volume_range[0]:,} - inf")
        print(f"  Distance: <= {threshold.distance_pct:.1f}%")

    # Find options that might qualify for lower tiers
    print("\n" + "=" * 80)
    print("Searching for options that might be lower tiers:")
    print("=" * 80)

    lower_tier_candidates = []

    for opt in all_options:
        spread = opt.get("spread_pct", 0)
        volume = opt.get("volume", 0)
        oi = opt.get("openInterest", 0)
        distance = opt.get("distance_pct", 0)

        # Check each tier from lowest to highest
        for tier_enum, threshold in reversed(standard.tier_thresholds):
            max_spread = threshold.spread_range[1]

            spread_match = threshold.spread_range[0] <= spread <= max_spread
            oi_match = oi >= threshold.oi_range[0] and (threshold.oi_range[1] == float('inf') or oi <= threshold.oi_range[1])
            volume_match = volume >= threshold.volume_range[0] and (threshold.volume_range[1] == float('inf') or volume <= threshold.volume_range[1])
            distance_match = distance <= threshold.distance_pct

            if spread_match and oi_match and volume_match and distance_match:
                current_tier = opt.get("tier_key", "UNKNOWN")
                if tier_enum.name != current_tier:
                    lower_tier_candidates.append((opt, tier_enum.name, current_tier))
                break

    if lower_tier_candidates:
        print(f"\nFound {len(lower_tier_candidates)} options that might be lower tiers:")
        for opt, expected_tier, current_tier in lower_tier_candidates[:5]:
            print(f"\n  Strike ${opt.get('strike', 0):.0f}:")
            print(f"    Spread: {opt.get('spread_pct', 0):.2f}%")
            print(f"    Volume: {opt.get('volume', 0):,}")
            print(f"    OI: {opt.get('openInterest', 0):,}")
            print(f"    Distance: {opt.get('distance_pct', 0):.2f}%")
            print(f"    Current: {current_tier}, Should be: {expected_tier}")
    else:
        print("\nNo lower tier candidates found - all options correctly graded as A tier")

    print("\n" + "=" * 80)
    print("Statistics:")
    print("=" * 80)

    spreads = [opt.get("spread_pct", 0) for opt in all_options]
    volumes = [opt.get("volume", 0) for opt in all_options]
    ois = [opt.get("openInterest", 0) for opt in all_options]
    distances = [opt.get("distance_pct", 0) for opt in all_options]

    print(f"\nSpread: min={min(spreads):.2f}%, max={max(spreads):.2f}%, avg={sum(spreads)/len(spreads):.2f}%")
    print(f"Volume: min={min(volumes):,}, max={max(volumes):,}, avg={sum(volumes)/len(volumes):,.0f}")
    print(f"OI: min={min(ois):,}, max={max(ois):,}, avg={sum(ois)/len(ois):,.0f}")
    print(f"Distance: min={min(distances):.2f}%, max={max(distances):.2f}%, avg={sum(distances)/len(distances):.2f}%")

    # Check if any options exceed A tier limits
    print(f"\nOptions exceeding A tier limits:")
    exceeded = {
        "spread": [opt for opt in all_options if opt.get("spread_pct", 0) > 5.0],
        "volume": [opt for opt in all_options if opt.get("volume", 0) < 500],
        "oi": [opt for opt in all_options if opt.get("openInterest", 0) < 1000],
        "distance": [opt for opt in all_options if opt.get("distance_pct", 0) > 5.0],
    }

    for limit_name, opts in exceeded.items():
        if opts:
            print(f"  {limit_name}: {len(opts)} options")
            for opt in opts[:3]:
                val = opt.get("spread_pct" if limit_name == "spread" else
                             "volume" if limit_name == "volume" else
                             "openInterest" if limit_name == "oi" else
                             "distance_pct", 0)
                print(f"    Strike ${opt.get('strike', 0):.0f}: {val}")
        else:
            print(f"  {limit_name}: None")

    if not any(exceeded.values()):
        print("\nConclusion: All options genuinely meet A tier criteria - grading is correct!")

if __name__ == "__main__":
    try:
        test_nvda_grading_logic()
    except Exception as e:
        print(f"\nERROR: {e}")
        import traceback
        traceback.print_exc()
