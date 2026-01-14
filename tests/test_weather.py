"""Tests for the weather module."""

import pytest
from unittest.mock import Mock, AsyncMock
import httpx

from mcp_server.weather import Weather, WeatherClient, WeatherFormatter
from mcp_server.exceptions import (
    WeatherAPIError,
    WeatherNotFoundError,
    WeatherRateLimitError,
)


class TestWeatherFormatter:
    """Tests for WeatherFormatter class."""

    def test_format_alerts_with_data(self, sample_alerts_response):
        """Test formatting alerts with valid data."""
        formatter = WeatherFormatter()
        result = formatter.format_alerts(sample_alerts_response["features"])
        
        assert "Winter Storm Warning" in result
        assert "Flood Watch" in result
        assert "Northern California" in result
        assert "Severe" in result

    def test_format_alerts_empty(self):
        """Test formatting with no alerts."""
        formatter = WeatherFormatter()
        result = formatter.format_alerts([])
        assert result == "No active alerts found."

    def test_format_forecast_with_data(self, sample_forecast_response):
        """Test formatting forecast with valid data."""
        formatter = WeatherFormatter()
        periods = sample_forecast_response["properties"]["periods"]
        result = formatter.format_forecast(periods)
        
        assert "Tonight" in result
        assert "Tuesday" in result
        assert "45°F" in result
        assert "Partly Cloudy" in result

    def test_format_forecast_empty(self):
        """Test formatting with no forecast data."""
        formatter = WeatherFormatter()
        result = formatter.format_forecast([])
        assert result == "No forecast data available."


class TestWeatherClient:
    """Tests for WeatherClient class."""

    async def test_get_success(self, mock_httpx_client):
        """Test successful GET request."""
        client = WeatherClient(client=mock_httpx_client)
        result = await client.get("https://api.weather.gov/alerts/active?area=CA")
        assert "features" in result

    async def test_get_404_raises_not_found(self):
        """Test that 404 raises WeatherNotFoundError."""
        mock_client = AsyncMock(spec=httpx.AsyncClient)
        mock_response = Mock()
        mock_response.status_code = 404
        mock_client.get.return_value = mock_response
        
        client = WeatherClient(client=mock_client)
        
        with pytest.raises(WeatherNotFoundError):
            await client.get("https://api.weather.gov/points/0,0")

    async def test_get_429_raises_rate_limit(self):
        """Test that 429 raises WeatherRateLimitError."""
        mock_client = AsyncMock(spec=httpx.AsyncClient)
        mock_response = Mock()
        mock_response.status_code = 429
        mock_client.get.return_value = mock_response
        
        client = WeatherClient(client=mock_client)
        
        with pytest.raises(WeatherRateLimitError):
            await client.get("https://api.weather.gov/alerts/active?area=CA")

    async def test_get_http_error_raises_api_error(self):
        """Test that HTTP errors raise WeatherAPIError."""
        mock_client = AsyncMock(spec=httpx.AsyncClient)
        mock_response = Mock()
        mock_response.status_code = 500
        mock_response.raise_for_status.side_effect = httpx.HTTPStatusError(
            "Server error", request=Mock(), response=mock_response
        )
        mock_client.get.return_value = mock_response
        
        client = WeatherClient(client=mock_client)
        
        with pytest.raises(WeatherAPIError):
            await client.get("https://api.weather.gov/alerts/active?area=CA")


class TestWeatherService:
    """Tests for Weather service class."""

    async def test_get_alerts_success(self, weather_service):
        """Test getting alerts successfully."""
        result = await weather_service.get_alerts("CA")
        
        assert "Winter Storm Warning" in result
        assert "Flood Watch" in result
        assert weather_service.cache.size() == 1

    async def test_get_alerts_cache_hit(self, weather_service):
        """Test that cached alerts are returned."""
        # First call - cache miss
        result1 = await weather_service.get_alerts("TX")
        
        # Second call - cache hit
        result2 = await weather_service.get_alerts("TX")
        
        assert result1 == result2
        # Verify cache was used (only one entry)
        assert weather_service.cache.size() == 1

    async def test_get_forecast_success(self, weather_service):
        """Test getting forecast successfully."""
        result = await weather_service.get_forecast("39.7456", "-97.0892")
        
        assert "Tonight" in result
        assert "45°F" in result
        assert weather_service.cache.size() == 1

    async def test_get_forecast_cache_hit(self, weather_service):
        """Test that cached forecast is returned."""
        # First call - cache miss
        result1 = await weather_service.get_forecast("39.7456", "-97.0892")
        
        # Second call - cache hit
        result2 = await weather_service.get_forecast("39.7456", "-97.0892")
        
        assert result1 == result2
        # Verify cache was used
        assert weather_service.cache.size() == 1

    async def test_get_alerts_handles_not_found(self):
        """Test that get_alerts handles not found errors gracefully."""
        mock_client = AsyncMock(spec=httpx.AsyncClient)
        mock_response = Mock()
        mock_response.status_code = 404
        mock_client.get.return_value = mock_response
        
        weather_client = WeatherClient(client=mock_client)
        weather = Weather(client=weather_client)
        
        result = await weather.get_alerts("ZZ")
        assert "No alerts found" in result

    async def test_get_forecast_handles_rate_limit(self):
        """Test that get_forecast handles rate limit errors gracefully."""
        mock_client = AsyncMock(spec=httpx.AsyncClient)
        mock_response = Mock()
        mock_response.status_code = 429
        mock_client.get.return_value = mock_response
        
        weather_client = WeatherClient(client=mock_client)
        weather = Weather(client=weather_client)
        
        result = await weather.get_forecast("0", "0")
        assert "Rate limit" in result
