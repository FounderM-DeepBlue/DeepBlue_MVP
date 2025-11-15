"""
Property-based tests using Hypothesis.
"""

import pytest
from hypothesis import HealthCheck, given, settings, strategies as st
import pandas as pd
import numpy as np

from src.data.fundamental_analysis import fundamental_score
from src.data.technical_analysis import calculate_indicators, _ensure_float
from src.utils.validators import SymbolValidator

COMMON_SETTINGS = settings(
    deadline=None,
    suppress_health_check=[HealthCheck.too_slow],
    max_examples=25,
)


class TestFundamentalScoreProperties:
    """Property-based tests for fundamental_score."""
    
    @COMMON_SETTINGS
    @given(
        current_price=st.floats(min_value=0.01, max_value=10000),
        high_52=st.floats(min_value=0.01, max_value=10000),
        profit_margin=st.one_of(st.floats(min_value=0, max_value=1), st.none()),
        operating_margin=st.one_of(st.floats(min_value=0, max_value=1), st.none()),
    )
    def test_fundamental_score_always_returns_dict(
        self, current_price, high_52, profit_margin, operating_margin
    ):
        """Property: fundamental_score always returns a dictionary."""
        result = fundamental_score(
            ticker_symbol='TEST',
            current_price=current_price,
            high_52=high_52,
            profit_margin=profit_margin,
            operating_margin=operating_margin,
            quarterly_revenue_growth=None,
            positive_growth_percent=None,
            revenue_to_debt=None,
            ocf_to_debt=None,
            earnings_date=None
        )
        
        assert isinstance(result, dict)
        assert 'overall_score' in result
        assert 'score_breakdown' in result
        assert 'pillars' in result
    
    @COMMON_SETTINGS
    @given(
        current_price=st.floats(min_value=0.01, max_value=10000),
        high_52=st.floats(min_value=0.01, max_value=10000),
    )
    def test_fundamental_score_score_breakdown_format(
        self, current_price, high_52
    ):
        """Property: score_breakdown is always in format 'X/5'."""
        result = fundamental_score(
            ticker_symbol='TEST',
            current_price=current_price,
            high_52=high_52,
            profit_margin=None,
            operating_margin=None,
            quarterly_revenue_growth=None,
            positive_growth_percent=None,
            revenue_to_debt=None,
            ocf_to_debt=None,
            earnings_date=None
        )
        
        breakdown = result['score_breakdown']
        assert '/' in breakdown
        parts = breakdown.split('/')
        assert len(parts) == 2
        assert parts[1] == '5'
        assert 0 <= int(parts[0]) <= 5
    
    @COMMON_SETTINGS
    @given(
        current_price=st.floats(min_value=0.01, max_value=10000),
        high_52=st.floats(min_value=0.01, max_value=10000),
    )
    def test_fundamental_score_overall_score_values(
        self, current_price, high_52
    ):
        """Property: overall_score is always 'PASS' or 'FAIL'."""
        result = fundamental_score(
            ticker_symbol='TEST',
            current_price=current_price,
            high_52=high_52,
            profit_margin=None,
            operating_margin=None,
            quarterly_revenue_growth=None,
            positive_growth_percent=None,
            revenue_to_debt=None,
            ocf_to_debt=None,
            earnings_date=None
        )
        
        assert result['overall_score'] in ['PASS', 'FAIL']


class TestTechnicalAnalysisProperties:
    """Property-based tests for technical analysis."""
    
    @COMMON_SETTINGS
    @given(
        data_length=st.integers(min_value=50, max_value=500),
        price_base=st.floats(min_value=10, max_value=1000),
    )
    def test_calculate_indicators_preserves_data_length(
        self, data_length, price_base
    ):
        """Property: calculate_indicators preserves DataFrame length."""
        dates = pd.date_range('2023-01-01', periods=data_length, freq='D')
        dates = dates[dates.weekday < 5]  # Trading days
        
        df = pd.DataFrame({
            'Open': [price_base + i*0.1 for i in range(len(dates))],
            'High': [price_base + 1 + i*0.1 for i in range(len(dates))],
            'Low': [price_base - 1 + i*0.1 for i in range(len(dates))],
            'Close': [price_base + 0.5 + i*0.1 for i in range(len(dates))],
            'Volume': [1000000 + i*1000 for i in range(len(dates))]
        }, index=dates)
        
        result = calculate_indicators(df)
        
        assert len(result) == len(df)
        assert 'Close' in result.columns
    
    @COMMON_SETTINGS
    @given(
        value=st.one_of(
            st.floats(min_value=-1000, max_value=1000),
            st.integers(min_value=-1000, max_value=1000),
            st.from_regex(r"-?\d+(\.\d+)?", fullmatch=True)
        )
    )
    def test_ensure_float_handles_numeric_inputs(self, value):
        """Property: _ensure_float handles numeric inputs."""
        result = _ensure_float(value)
        assert isinstance(result, float)

    def test_ensure_float_raises_on_invalid_string(self):
        """Invalid strings should raise TypeError."""
        with pytest.raises(TypeError):
            _ensure_float("not-a-number")


class TestValidatorProperties:
    """Property-based tests for validators."""
    
    @COMMON_SETTINGS
    @given(
        symbol=st.text(min_size=1, max_size=20, alphabet=st.characters(
            min_codepoint=ord('A'), max_codepoint=ord('Z'),
            whitelist_categories=('Lu', 'Ll', 'Nd')
        ))
    )
    def test_symbol_validator_consistent(self, symbol):
        """Property: SymbolValidator is consistent (same input = same output)."""
        result1 = SymbolValidator.validate_symbol(symbol)
        result2 = SymbolValidator.validate_symbol(symbol)
        
        assert result1 == result2
    
    @COMMON_SETTINGS
    @given(
        symbol=st.text(min_size=1, max_size=20)
    )
    def test_symbol_validator_case_insensitive(self, symbol):
        """Property: SymbolValidator treats case variations the same."""
        if symbol and symbol.replace('-', '').replace('.', '').isalnum():
            upper_result = SymbolValidator.validate_symbol(symbol.upper())
            lower_result = SymbolValidator.validate_symbol(symbol.lower())
            
            # Both should have same validity
            assert upper_result[0] == lower_result[0]

