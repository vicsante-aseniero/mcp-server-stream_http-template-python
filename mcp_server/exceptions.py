"""Custom exceptions for the MCP Weather Service."""


class MCPWeatherException(Exception):
    """Base exception for all MCP Weather Service errors."""

    pass


class WeatherAPIError(MCPWeatherException):
    """Raised when the Weather API returns an error."""

    def __init__(self, message: str, status_code: int | None = None):
        super().__init__(message)
        self.status_code = status_code


class WeatherNotFoundError(MCPWeatherException):
    """Raised when weather data is not found (404)."""

    pass


class WeatherRateLimitError(MCPWeatherException):
    """Raised when the Weather API rate limit is exceeded (429)."""

    pass
