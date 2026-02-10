"""Test tier boundary conditions to find any issues."""

from src.data.institutional_options import InstitutionalOptionsStandard

def test_boundaries():
    """Test options at tier boundaries."""
    standard = InstitutionalOptionsStandard()

    # Test cases that should match different tiers
    test_cases = [
        # Should match A tier
        ("A tier - exact match", 3.0, 1500, 1000, 2.0),
        # Should match A_MINUS (spread too high for A, OI/volume too low for A)
        ("A_MINUS - spread 5.5%", 5.5, 800, 400, 3.0),
        # Should match A_MINUS (OI too low for A)
        ("A_MINUS - OI 800", 4.0, 800, 400, 3.0),
        # Should match A_MINUS (volume too low for A)
        ("A_MINUS - volume 300", 4.0, 1500, 300, 3.0),
        # Should match B_PLUS
        ("B_PLUS - spread 7%", 7.0, 400, 75, 6.0),
        # Should match B tier
        ("B tier - spread 9%", 9.0, 200, 35, 8.0),
        # Should match B_MINUS
        ("B_MINUS - spread 11%", 11.0, 100, 20, 11.0),
        # Should be ungraded (spread too high, everything else too low)
        ("Ungraded - too low quality", 13.0, 50, 10, 15.0),
    ]

    print("Testing tier boundaries:\n")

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
        print(f"  Spread: {spread}%, OI: {oi}, Volume: {volume}, Distance: {distance}%")
        print(f"  Result: {tier}")
        print()

if __name__ == "__main__":
    test_boundaries()
