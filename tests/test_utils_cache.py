"""
Tests for DataCache utility.
"""

import pytest
import time
import threading
from src.utils.cache import DataCache


class TestDataCache:
    """Test DataCache class."""
    
    def test_cache_set_and_get(self):
        """Test basic cache set and get operations."""
        cache = DataCache(ttl_seconds=3600)
        
        cache.set('AAPL', '1y', {'price': 150.0})
        result = cache.get('AAPL', '1y')
        
        assert result == {'price': 150.0}
    
    def test_cache_get_nonexistent(self):
        """Test getting non-existent cache entry."""
        cache = DataCache(ttl_seconds=3600)
        
        result = cache.get('INVALID', '1y')
        
        assert result is None
    
    def test_cache_expiration(self):
        """Test TTL-based expiration."""
        cache = DataCache(ttl_seconds=1)  # 1 second TTL
        
        cache.set('AAPL', '1y', {'price': 150.0})
        assert cache.get('AAPL', '1y') == {'price': 150.0}
        
        # Wait for expiration
        time.sleep(1.1)
        assert cache.get('AAPL', '1y') is None
    
    def test_cache_key_formatting(self):
        """Test cache key formatting."""
        cache = DataCache(ttl_seconds=3600)
        
        # Keys should be uppercase
        cache.set('aapl', '1y', {'price': 150.0})
        result = cache.get('AAPL', '1y')  # Different case
        
        assert result == {'price': 150.0}
    
    def test_cache_clear(self):
        """Test cache clearing."""
        cache = DataCache(ttl_seconds=3600)
        
        cache.set('AAPL', '1y', {'price': 150.0})
        cache.set('MSFT', '1y', {'price': 300.0})
        
        assert cache.size() == 2
        
        cache.clear()
        
        assert cache.size() == 0
        assert cache.get('AAPL', '1y') is None
        assert cache.get('MSFT', '1y') is None
    
    def test_cache_size(self):
        """Test cache size tracking."""
        cache = DataCache(ttl_seconds=3600)
        
        assert cache.size() == 0
        
        cache.set('AAPL', '1y', {'price': 150.0})
        assert cache.size() == 1
        
        cache.set('MSFT', '1y', {'price': 300.0})
        assert cache.size() == 2
        
        cache.set('AAPL', '6m', {'price': 155.0})  # Different period
        assert cache.size() == 3
    
    def test_cache_thread_safety(self):
        """Test thread safety of cache operations."""
        cache = DataCache(ttl_seconds=3600)
        results = []
        
        def set_cache(symbol, period, value):
            cache.set(symbol, period, value)
            results.append(cache.get(symbol, period))
        
        threads = []
        for i in range(10):
            t = threading.Thread(target=set_cache, args=(f'SYMBOL{i}', '1y', {'value': i}))
            threads.append(t)
            t.start()
        
        for t in threads:
            t.join()
        
        # All should succeed
        assert len(results) == 10
        assert all(r is not None for r in results)
    
    def test_cache_overwrite(self):
        """Test that setting same key overwrites value."""
        cache = DataCache(ttl_seconds=3600)
        
        cache.set('AAPL', '1y', {'price': 150.0})
        cache.set('AAPL', '1y', {'price': 155.0})
        
        result = cache.get('AAPL', '1y')
        
        assert result == {'price': 155.0}
        assert cache.size() == 1

