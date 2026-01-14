"""
Weather service module for interacting with the National Weather Service API.

This module follows SOLID principles:
- Single Responsibility: Each class has one clear purpose
- Open/Closed: Extensible through composition
- Liskov Substitution: Interface-based design
- Interface Segregation: Minimal, focused interfaces
- Dependency Inversion: Depends on abstractions (httpx.AsyncClient)
"""

import httpx
import logging
from typing import Any

from .cache import Cache
from .exceptions import (
    WeatherAPIError,
    WeatherNotFoundError,
    WeatherRateLimitError,
)

# Constants
NWS_API_BASE = "https://api.weather.gov"
USER_AGENT = "mcp-weather-service/0.2.0"
CACHE_TTL = 300  # 5 minutes


class WeatherClient:
    """
    Repository pattern: Handles HTTP communication with NWS API.
    
    Responsibility: Make HTTP requests and handle HTTP-level errors.
    """

    def __init__(self, client: httpx.AsyncClient | None = None):
        """
        Initialize the weather client.

        Args:
            client: Optional httpx client for dependency injection (useful for testing)
        """
        self.client = client or httpx.AsyncClient(
            headers={"User-Agent": USER_AGENT}, timeout=30.0
        )
        self.logger = logging.getLogger("weather.client")

    async def get(self, url: str) -> dict[str, Any]:
        """
        Make a GET request to the specified URL.

        Args:
            url: The URL to request

        Returns:
            JSON response as a dictionary

        Raises:
            WeatherNotFoundError: If the resource is not found (404)
            WeatherRateLimitError: If rate limit is exceeded (429)
            WeatherAPIError: For other API errors
        """
        self.logger.info(f"Making request to: {url}")
        try:
            response = await self.client.get(url)

            # Handle specific status codes
            if response.status_code == 404:
                raise WeatherNotFoundError(f"Resource not found: {url}")
            elif response.status_code == 429:
                raise WeatherRateLimitError("Rate limit exceeded. Please try again later.")
            
            response.raise_for_status()
            return response.json()

        except httpx.HTTPStatusError as e:
            self.logger.error(f"HTTP error {e.response.status_code}: {url}")
            raise WeatherAPIError(
                f"API request failed with status {e.response.status_code}",
                status_code=e.response.status_code,
            )
        except httpx.RequestError as e:
            self.logger.error(f"Request error: {e}")
            raise WeatherAPIError(f"Network request failed: {str(e)}")

    async def close(self):
        """Close the HTTP client."""
        await self.client.aclose()


class WeatherFormatter:
    """
    Strategy pattern: Formats raw API responses into human-readable text.
    
    Responsibility: Transform data structures into user-friendly output.
    """

    @staticmethod
    def format_alerts(alerts: list[dict[str, Any]]) -> str:
        """
        Format weather alerts into readable text.

        Args:
            alerts: List of alert feature objects from NWS API

        Returns:
            Formatted alert text
        """
        if not alerts:
            return "No active alerts found."

        result = []
        for alert in alerts:
            props = alert.get("properties", {})
            result.append(
                f"Event: {props.get('event', 'Unknown')}\n"
                f"Area: {props.get('areaDesc', 'Unknown')}\n"
                f"Severity: {props.get('severity', 'Unknown')}\n"
                f"Status: {props.get('status', 'Unknown')}\n"
                f"Headline: {props.get('headline', 'No headline')}\n"
                "---"
            )
        return "\n".join(result)

    @staticmethod
    def format_forecast(periods: list[dict[str, Any]]) -> str:
        """
        Format forecast periods into readable text.

        Args:
            periods: List of forecast period objects from NWS API

        Returns:
            Formatted forecast text
        """
        if not periods:
            return "No forecast data available."

        result = []
        for period in periods:
            result.append(
                f"Name: {period.get('name', 'Unknown')}\n"
                f"Temperature: {period.get('temperature', 'N/A')}°"
                f"{period.get('temperatureUnit', 'F')}\n"
                f"Wind: {period.get('windSpeed', 'N/A')} "
                f"{period.get('windDirection', '')}\n"
                f"Forecast: {period.get('shortForecast', 'No forecast available')}\n"
                "---"
            )
        return "\n".join(result)


class Weather:
    """
    Main weather service orchestrating client, cache, and formatter.
    
    This class demonstrates:
    - Dependency Injection (client, cache, formatter)
    - Single Responsibility (coordinates between components)
    - Open/Closed Principle (extend through composition)
    """

    def __init__(
        self,
        client: WeatherClient | None = None,
        cache: Cache[str] | None = None,
        formatter: WeatherFormatter | None = None,
    ):
        """
        Initialize the weather service.

        Args:
            client: Optional WeatherClient for dependency injection
            cache: Optional Cache for dependency injection
            formatter: Optional WeatherFormatter for dependency injection
        """
        self.client = client or WeatherClient()
        self.cache = cache or Cache[str](default_ttl=CACHE_TTL)
        self.formatter = formatter or WeatherFormatter()
        self.logger = logging.getLogger("weather")

    async def get_alerts(self, state: str) -> str:
        """
        Get weather alerts for a US state.

        Args:
            state: Two-letter US state code (e.g., "CA", "TX")

        Returns:
            Formatted alert text

        Raises:
            WeatherAPIError: If the API request fails
        """
        self.logger.info(f"Fetching alerts for state: {state}")

        # Check cache first
        cache_key = f"alerts:{state.upper()}"
        cached_result = self.cache.get(cache_key)
        if cached_result is not None:
            self.logger.info(f"Cache hit for {cache_key}")
            return cached_result

        # Fetch from API
        url = f"{NWS_API_BASE}/alerts/active?area={state.upper()}"
        try:
            data = await self.client.get(url)
            features = data.get("features", [])
            result = self.formatter.format_alerts(features)

            # Cache the result
            self.cache.set(cache_key, result)
            return result

        except WeatherNotFoundError:
            return f"No alerts found for state: {state}"
        except WeatherRateLimitError as e:
            return str(e)
        except WeatherAPIError as e:
            self.logger.error(f"Failed to fetch alerts: {e}")
            return f"Error fetching alerts: {str(e)}"

    async def get_forecast(self, latitude: str, longitude: str) -> str:
        """
        Get weather forecast for specific coordinates.

        Args:
            latitude: Latitude in decimal format
            longitude: Longitude in decimal format

        Returns:
            Formatted forecast text

        Raises:
            WeatherAPIError: If the API request fails
        """
        self.logger.info(f"Fetching forecast for coordinates: {latitude}, {longitude}")

        # Check cache first
        cache_key = f"forecast:{latitude}:{longitude}"
        cached_result = self.cache.get(cache_key)
        if cached_result is not None:
            self.logger.info(f"Cache hit for {cache_key}")
            return cached_result

        try:
            # Get points data first
            points_url = f"{NWS_API_BASE}/points/{latitude},{longitude}"
            points_data = await self.client.get(points_url)

            properties = points_data.get("properties", {})
            forecast_url = properties.get("forecast")

            if not forecast_url:
                return "No forecast URL found for these coordinates."

            # Get forecast data
            forecast_data = await self.client.get(forecast_url)
            periods = forecast_data.get("properties", {}).get("periods", [])
            result = self.formatter.format_forecast(periods)

            # Cache the result
            self.cache.set(cache_key, result)
            return result

        except WeatherNotFoundError:
            return f"No forecast found for coordinates: {latitude}, {longitude}"
        except WeatherRateLimitError as e:
            return str(e)
        except WeatherAPIError as e:
            self.logger.error(f"Failed to fetch forecast: {e}")
            return f"Error fetching forecast: {str(e)}"

    async def close(self):
        """Clean up resources."""
        await self.client.close()
