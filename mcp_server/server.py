"""
MCP Weather Service Server using Streamable HTTP Transport.

This server demonstrates:
- FastMCP with Streamable HTTP (production-recommended transport)
- Stateless mode with JSON responses for optimal scalability
- Dependency injection for testability
- Structured logging
- Health check endpoint
- CORS configuration for browser clients
"""

import logging
import contextlib
from typing import Annotated

from mcp.server.fastmcp import FastMCP
from starlette.applications import Starlette
from starlette.middleware.cors import CORSMiddleware
from starlette.routing import Mount, Route
from starlette.responses import JSONResponse
from starlette.requests import Request
import uvicorn

from .weather import Weather

# Initialize logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger("mcp-server")

# Create weather service (will be injected into tools)
weather_service = Weather()

# Create MCP Server with Streamable HTTP transport
# Note: Using default configuration (stateful) for proper MCP Inspector compatibility
# The stateless_http and json_response options can cause routing issues with some clients
mcp = FastMCP(name="mcp-weather-service")


@mcp.tool()
async def get_alerts(state: Annotated[str, "Two-letter US state code (e.g., CA, TX)"]) -> str:
    """
    Get weather alerts for a US state.
    
    Args:
        state: Two-letter US state code (e.g., "CA", "TX", "NY")
    
    Returns:
        Formatted weather alerts or a message if no alerts are found
    
    Example:
        get_alerts("CA") -> Returns active weather alerts for California
    """
    logger.info(f"Tool called: get_alerts(state={state})")
    return await weather_service.get_alerts(state)


@mcp.tool()
async def get_forecast(
    latitude: Annotated[str, "Latitude in decimal format"],
    longitude: Annotated[str, "Longitude in decimal format"]
) -> str:
    """
    Get weather forecast for specific coordinates.
    
    Args:
        latitude: Latitude in decimal format (e.g., "39.7456")
        longitude: Longitude in decimal format (e.g., "-97.0892")
    
    Returns:
        Formatted weather forecast for the location
    
    Example:
        get_forecast("39.7456", "-97.0892") -> Returns forecast for Kansas
    """
    logger.info(f"Tool called: get_forecast(lat={latitude}, lon={longitude})")
    return await weather_service.get_forecast(latitude, longitude)


# Health check endpoint
async def health_check(request: Request) -> JSONResponse:
    """Health check endpoint for monitoring."""
    return JSONResponse({
        "status": "healthy",
        "service": "mcp-weather-service",
        "version": "0.2.0",
        "transport": "streamable-http"
    })


# Create lifespan context manager to run the session manager
@contextlib.asynccontextmanager
async def lifespan(app: Starlette):
    """Manage application lifespan."""
    logger.info("Starting MCP Weather Service...")
    async with mcp.session_manager.run():
        yield
    logger.info("Shutting down MCP Weather Service...")
    await weather_service.close()


# Configure FastMCP to mount at root of the /mcp path
# This ensures the endpoint is accessible at /mcp instead of /mcp/mcp
mcp.settings.streamable_http_path = "/"

# Create Starlette app with MCP server mounted
# The MCP endpoint will be at /mcp (root within the mount)
starlette_app = Starlette(
    routes=[
        Route("/health", health_check, methods=["GET"]),
        Mount("/mcp", app=mcp.streamable_http_app()),
    ],
    lifespan=lifespan,
    debug=True,
)

# Wrap with CORS middleware for browser-based clients
# Important: Must expose Mcp-Session-Id header for browser clients
app = CORSMiddleware(
    starlette_app,
    allow_origins=["*"],  # Configure appropriately for production
    allow_methods=["GET", "POST", "DELETE"],  # MCP streamable HTTP methods
    allow_headers=["*"],
    expose_headers=["Mcp-Session-Id"],  # Required for session management
)


def run():
    """Run the server."""
    logger.info("Starting server on http://0.0.0.0:8000")
    logger.info("MCP endpoint: http://localhost:8000/mcp")
    logger.info("Health check: http://localhost:8000/health")
    uvicorn.run(app, host="0.0.0.0", port=8000)


if __name__ == "__main__":
    run()
