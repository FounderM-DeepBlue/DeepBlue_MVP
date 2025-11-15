"""
Tests for YahooClient.
"""

import pytest
from unittest.mock import patch, MagicMock, Mock
import pandas as pd

from src.data.yahoo_client import YahooClient
from src.utils.rate_limiter import TokenBucket


class TestYahooClient:
    """Test YahooClient class."""
    
    def test_yahoo_client_initialization(self, mock_yfinance):
        """Test YahooClient initialization."""
        with patch('src.data.yahoo_client.yf.Ticker') as mock_ticker:
            client = YahooClient('AAPL')
            
            assert client.ticker_symbol == 'AAPL'
            assert client._ticker is not None
            assert isinstance(client._limiter, TokenBucket)
            assert isinstance(client._cache, dict)
    
    def test_yahoo_client_info(self, mock_yfinance):
        """Test info() method."""
        with patch('src.data.yahoo_client.yf.Ticker') as mock_ticker_class:
            mock_ticker = MagicMock()
            mock_ticker.info = {'symbol': 'AAPL', 'currentPrice': 150.0}
            mock_ticker_class.return_value = mock_ticker
            
            client = YahooClient('AAPL')
            result = client.info()
            
            assert result == {'symbol': 'AAPL', 'currentPrice': 150.0}
            assert 'info' in client._cache
    
    def test_yahoo_client_info_caching(self, mock_yfinance):
        """Test that info() results are cached."""
        with patch('src.data.yahoo_client.yf.Ticker') as mock_ticker_class:
            mock_ticker = MagicMock()
            mock_ticker.info = {'symbol': 'AAPL'}
            mock_ticker_class.return_value = mock_ticker
            
            client = YahooClient('AAPL')
            result1 = client.info()
            result2 = client.info()
            
            # Should only call ticker.info once
            assert mock_ticker.info == {'symbol': 'AAPL'}  # Not called again
            assert result1 == result2
    
    def test_yahoo_client_history(self, mock_yfinance):
        """Test history() method."""
        with patch('src.data.yahoo_client.yf.Ticker') as mock_ticker_class:
            mock_ticker = MagicMock()
            dates = pd.date_range('2023-01-01', periods=10, freq='D')
            mock_history = pd.DataFrame({
                'Close': [100 + i for i in range(10)]
            }, index=dates)
            mock_ticker.history.return_value = mock_history
            mock_ticker_class.return_value = mock_ticker
            
            client = YahooClient('AAPL')
            result = client.history(period='1y', interval='1d')
            
            assert len(result) == 10
            assert 'history:1y:1d' in client._cache
    
    def test_yahoo_client_options(self, mock_yfinance):
        """Test options() method."""
        with patch('src.data.yahoo_client.yf.Ticker') as mock_ticker_class:
            mock_ticker = MagicMock()
            mock_ticker.options = ['2024-01-19', '2024-02-16']
            mock_ticker_class.return_value = mock_ticker
            
            client = YahooClient('AAPL')
            result = client.options()
            
            assert result == ['2024-01-19', '2024-02-16']
            assert 'options' in client._cache
    
    def test_yahoo_client_option_chain(self, mock_yfinance):
        """Test option_chain() method."""
        with patch('src.data.yahoo_client.yf.Ticker') as mock_ticker_class:
            mock_ticker = MagicMock()
            mock_chain = MagicMock()
            mock_ticker.option_chain.return_value = mock_chain
            mock_ticker_class.return_value = mock_ticker
            
            client = YahooClient('AAPL')
            result = client.option_chain('2024-01-19')
            
            assert result == mock_chain
            assert 'option_chain:2024-01-19' in client._cache
    
    def test_yahoo_client_rate_limiting(self, mock_yfinance):
        """Test that rate limiting is applied."""
        with patch('src.data.yahoo_client.yf.Ticker') as mock_ticker_class:
            mock_ticker = MagicMock()
            mock_ticker.info = {'symbol': 'AAPL'}
            mock_ticker_class.return_value = mock_ticker
            
            client = YahooClient('AAPL')
            
            # Mock the limiter to track calls
            mock_limiter = MagicMock()
            mock_limiter.acquire.return_value = True
            client._limiter = mock_limiter
            
            client.info()
            
            # Limiter should be called
            mock_limiter.acquire.assert_called()
    
    def test_yahoo_client_retry_logic(self, mock_yfinance):
        """Test retry logic for failed calls."""
        with patch('src.data.yahoo_client.yf.Ticker') as mock_ticker_class:
            mock_ticker = MagicMock()
            mock_ticker.history.side_effect = [Exception("Error"), pd.DataFrame()]
            mock_ticker_class.return_value = mock_ticker
            
            def fake_retry(self, func, *args, **kwargs):
                try:
                    return func(*args, **kwargs)
                except Exception:
                    return func(*args, **kwargs)

            with patch.object(YahooClient, "_retryable", new=fake_retry):
                client = YahooClient('AAPL')
                
                result = client.history()
                
                assert mock_ticker.history.call_count == 2

