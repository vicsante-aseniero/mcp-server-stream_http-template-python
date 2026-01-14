"""Pytest fixtures for MCP Weather Service tests."""

import pytest
import httpx
from unittest.mock import AsyncMock, Mock

from mcp_server.cache import Cache
from mcp_server.weather import WeatherClient, WeatherFormatter, Weather


@pytest.fixture
def sample_alerts_response():
    """Sample NWS alerts API response."""
    return {
        "features": [
            {
                "properties": {
                    "event": "Winter Storm Warning",
                    "areaDesc": "Northern California",
                    "severity": "Severe",
                    "status": "Actual",
                    "headline": "Heavy snow expected",
                }
            },
            {
                "properties": {
                    "event": "Flood Watch",
                    "areaDesc": "Central Valley",
                    "severity": "Moderate",
                    "status": "Actual",
                    "headline": "Possible flooding in low-lying areas",
                }
            },
        ]
    }


@pytest.fixture
def sample_points_response():
    """Sample NWS points API response."""
    return {
        "properties": {
            "forecast": "https://api.weather.gov/gridpoints/OKX/32,34/forecast",
            "forecastHourly": "https://api.weather.gov/gridpoints/OKX/32,34/forecast/hourly",
        }
    }


@pytest.fixture
def sample_forecast_response():
    """Sample NWS forecast API response."""
    return {
        "properties": {
            "periods": [
                {
                    "name": "Tonight",
                    "temperature": 45,
                    "temperatureUnit": "F",
                    "windSpeed": "5 mph",
                    "windDirection": "SW",
                    "shortForecast": "Partly Cloudy",
                },
                {
                    "name": "Tuesday",
                    "temperature": 62,
                    "temperatureUnit": "F",
                    "windSpeed": "10 mph",
                    "windDirection": "W",
                    "shortForecast": "Sunny",
                },
            ]
        }
    }


@pytest.fixture
def mock_httpx_client(sample_alerts_response, sample_points_response, sample_forecast_response):
    """Mock httpx.AsyncClient for testing."""
    mock_client = AsyncMock(spec=httpx.AsyncClient)
    
    async def mock_get(url):
        """Mock get method that returns different responses based on URL."""
        mock_response = Mock()
        mock_response.status_code = 200
        
        if "/alerts/" in url:
            mock_response.json.return_value = sample_alerts_response
        elif "/points/" in url:
            mock_response.json.return_value = sample_points_response
        elif "/forecast" in url:
            mock_response.json.return_value = sample_forecast_response
        else:
            mock_response.json.return_value = {}
        
        mock_response.raise_for_status = Mock()
        return mock_response
    
    mock_client.get = mock_get
    return mock_client


@pytest.fixture
def weather_client(mock_httpx_client):
    """WeatherClient instance with mocked HTTP client."""
    return WeatherClient(client=mock_httpx_client)


@pytest.fixture
def weather_formatter():
    """WeatherFormatter instance."""
    return WeatherFormatter()


@pytest.fixture
def cache():
    """Cache instance for testing."""
    return Cache[str](default_ttl=300)


@pytest.fixture
def weather_service(weather_client, cache, weather_formatter):
    """Weather service instance with mocked dependencies."""
    return Weather(client=weather_client, cache=cache, formatter=weather_formatter)
