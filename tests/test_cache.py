"""Tests for the caching module."""

import time
import pytest

from mcp_server.cache import Cache, CacheEntry


class TestCacheEntry:
    """Tests for CacheEntry class."""

    def test_cache_entry_creation(self):
        """Test creating a cache entry."""
        entry = CacheEntry("test_value", ttl=60)
        assert entry.value == "test_value"
        assert entry.expires_at > time.time()

    def test_cache_entry_not_expired(self):
        """Test that a fresh entry is not expired."""
        entry = CacheEntry("test_value", ttl=60)
        assert not entry.is_expired()

    def test_cache_entry_expired(self):
        """Test that an expired entry is detected."""
        entry = CacheEntry("test_value", ttl=0)
        time.sleep(0.1)  # Wait a bit
        assert entry.is_expired()


class TestCache:
    """Tests for Cache class."""

    def test_cache_initialization(self):
        """Test cache initialization."""
        cache = Cache[str](default_ttl=300)
        assert cache.size() == 0

    def test_cache_set_and_get(self):
        """Test setting and getting cache values."""
        cache = Cache[str]()
        cache.set("key1", "value1")
        assert cache.get("key1") == "value1"
        assert cache.size() == 1

    def test_cache_get_nonexistent(self):
        """Test getting a non-existent key."""
        cache = Cache[str]()
        assert cache.get("nonexistent") is None


    def test_cache_custom_ttl(self):
        """Test setting cache entry with custom TTL."""
        cache = Cache[str](default_ttl=300)
        cache.set("key1", "value1", ttl=1)
        assert cache.get("key1") == "value1"
        time.sleep(1.1)
        assert cache.get("key1") is None

    def test_cache_clear(self):
        """Test clearing the cache."""
        cache = Cache[str]()
        cache.set("key1", "value1")
        cache.set("key2", "value2")
        assert cache.size() == 2
        
        cache.clear()
        assert cache.size() == 0
        assert cache.get("key1") is None
        assert cache.get("key2") is None

    def test_cache_type_safety(self):
        """Test that cache works with different types."""
        int_cache = Cache[int]()
        int_cache.set("number", 42)
        assert int_cache.get("number") == 42

        dict_cache = Cache[dict]()
        data = {"name": "test"}
        dict_cache.set("data", data)
        assert dict_cache.get("data") == data
