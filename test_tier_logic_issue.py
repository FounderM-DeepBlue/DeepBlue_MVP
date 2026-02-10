"""Test to find the tier logic issue."""

from src.data.institutional_options import InstitutionalOptionsStandard

def test_issue():
    """Test the specific issue."""
    standard = InstitutionalOptionsStandard()

    # An option that should match A_MINUS but doesn't match A tier
    # A tier requires: OI >= 1000, Volume >= 500
    # A_MINUS requires: Spread 5.0-6.0%, OI 500-1000, Volume 100-500
    # Problem: If spread < 5.0%, it can't match A_MINUS even if OI/Volume don't meet A tier!

    test_cases = [
        # This should match A_MINUS but spread is too low
        ("Spread 4.5%, OI 800, Vol 400", 4.5, 800, 400, 3.0),
        # This should match A_MINUS - spread is in range
        ("Spread 5.5%, OI 800, Vol 400", 5.5, 800, 400, 3.0),
        # This should match A_MINUS - OI too low for A
        ("Spread 5.2%, OI 750, Vol 400", 5.2, 750, 400, 3.0),
        # This should match A_MINUS - volume too low for A
        ("Spread 5.2%, OI 800, Vol 300", 5.2, 800, 300, 3.0),
    ]

    print("Testing tier logic:\n")

    for name, spread, oi, volume, distance in test_cases:
        result = standard.evaluate_option(
            dte=45,
            spread_pct=spread,
            volume=volume,
            open_interest=oi,
            distance_pct=distance,
            is_spx=False,
        )

        tier = result["tier_key"] if result else "None (ungraded)"
        print(f"{name}:")
        print(f"  Result: {tier}")
        if result:
            print(f"  Tier details: {result['tier']}")
        print()

    print("\nThe Issue:")
    print("A_MINUS requires spread between 5.0-6.0%")
    print("But if an option has:")
    print("  - Spread < 5.0% (like 4.5%)")
    print("  - OI < 1000 (doesn't meet A tier)")
    print("  - Volume < 500 (doesn't meet A tier)")
    print("It will be ungraded even though it might be close to A tier quality!")

if __name__ == "__main__":
    test_issue()
