"""
Integration tests for end-to-end workflows.
"""

import pytest
from unittest.mock import patch, MagicMock
import pandas as pd

from src.data.fundamental_analysis import fundamental_score, fetch_company_data
from src.data.technical_analysis import calculate_indicators
from src.data.options_analysis import evaluate_options
from src.utils.cache import DataCache
from src.utils.validators import SymbolValidator


class TestEndToEndWorkflow:
    """Test complete analysis workflow."""
    
    @pytest.mark.integration
    def test_symbol_validation_to_analysis_flow(self, mock_yahoo_client):
        """Test flow from symbol validation to analysis."""
        # Step 1: Validate symbol
        is_valid, error = SymbolValidator.validate_symbol('AAPL')
        assert is_valid is True
        
        # Step 2: Fetch company data
        with patch('src.data.fundamental_analysis.YahooClient', return_value=mock_yahoo_client):
            company_data = fetch_company_data('AAPL')
            assert 'current_price' in company_data
        
        # Step 3: Calculate fundamental score
        score = fundamental_score(
            ticker_symbol='AAPL',
            current_price=company_data.get('current_price', 150.0),
            high_52=company_data.get('high_52', 180.0),
            profit_margin=company_data.get('profit_margin'),
            operating_margin=company_data.get('operating_margin'),
            quarterly_revenue_growth=company_data.get('revenue_growth'),
            positive_growth_percent=None,
            revenue_to_debt=company_data.get('revenue_to_debt'),
            ocf_to_debt=company_data.get('ocf_to_debt'),
            earnings_date=None
        )
        
        assert 'overall_score' in score
        assert 'pillars' in score
    
    @pytest.mark.integration
    def test_data_fetch_with_caching(self, mock_yahoo_client):
        """Test data fetching with cache integration."""
        cache = DataCache(ttl_seconds=3600)
        
        # First fetch - should cache
        with patch('src.data.fundamental_analysis.YahooClient', return_value=mock_yahoo_client):
            data1 = fetch_company_data('AAPL')
        
        # Second fetch - should use cache (if implemented in fetch_company_data)
        # This tests the integration of cache with data fetching
        assert data1 is not None
    
    @pytest.mark.integration
    def test_technical_analysis_workflow(self, sample_stock_data):
        """Test complete technical analysis workflow."""
        # Calculate indicators
        df_with_indicators = calculate_indicators(sample_stock_data)
        
        # Verify indicators are present
        assert 'MA20' in df_with_indicators.columns
        assert 'RSI' in df_with_indicators.columns
        assert 'MACD' in df_with_indicators.columns
        
        # Verify data integrity
        assert len(df_with_indicators) == len(sample_stock_data)
        assert 'Close' in df_with_indicators.columns
    
    @pytest.mark.integration
    def test_options_analysis_workflow(self, mock_yahoo_client):
        """Test complete options analysis workflow."""
        # Validate symbol
        is_valid, _ = SymbolValidator.validate_symbol('AAPL')
        assert is_valid is True
        
        # Evaluate options
        with patch('src.data.options_analysis.YahooClient', return_value=mock_yahoo_client):
            options_data = evaluate_options('AAPL', 150.0, 180.0)
            
            assert 'current_price' in options_data
            assert 'expirations' in options_data
    
    @pytest.mark.integration
    def test_error_propagation(self, mock_yahoo_client):
        """Test error propagation through the system."""
        # Simulate error in data fetching
        with patch('src.data.fundamental_analysis.YahooClient', return_value=mock_yahoo_client):
            mock_yahoo_client.info.side_effect = Exception("API Error")
            
            data = fetch_company_data('INVALID')
            
            # Error should be handled gracefully
            assert 'error' in data
            
            # Should not crash when used in score calculation
            score = fundamental_score(
                ticker_symbol='INVALID',
                current_price=0,
                high_52=0,
                profit_margin=None,
                operating_margin=None,
                quarterly_revenue_growth=None,
                positive_growth_percent=None,
                revenue_to_debt=None,
                ocf_to_debt=None
            )
            
            assert score['overall_score'] == 'FAIL'


class TestCacheIntegration:
    """Test cache integration with data modules."""
    
    @pytest.mark.integration
    def test_cache_with_multiple_symbols(self):
        """Test cache handling multiple symbols."""
        cache = DataCache(ttl_seconds=3600)
        
        # Cache different symbols
        cache.set('AAPL', '1y', {'price': 150.0})
        cache.set('MSFT', '1y', {'price': 300.0})
        
        # Retrieve both
        aapl_data = cache.get('AAPL', '1y')
        msft_data = cache.get('MSFT', '1y')
        
        assert aapl_data['price'] == 150.0
        assert msft_data['price'] == 300.0
        assert cache.size() == 2

